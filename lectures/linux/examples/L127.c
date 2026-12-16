/* Completion-accounting model. No ring creation or kernel async I/O. */
#include "probe.h"
#include <errno.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>

enum { SLOTS = 2, CHUNK = 4 };
struct slot {
    unsigned generation;
    size_t origin, have;
    bool live;
    unsigned char bytes[CHUNK];
};
static struct slot slots[SLOTS];
static unsigned char output[2 * CHUNK];
static int live, admitted, completed;

static unsigned admit(int i, size_t off)
{
    struct slot *s = &slots[i];
    CHECK(!s->live && off <= sizeof output - CHUNK);
    s->live = true;
    ++s->generation;
    s->origin = off;
    s->have = 0;
    ++admitted;
    CHECK(++live <= SLOTS);
    return s->generation * SLOTS + (unsigned)i;
}

/* A positive short operation is followed by another operation for its suffix.
 * The new operation must receive a fresh ID even within the same logical read. */
static int result(unsigned id, int bytes, const char *payload)
{
    struct slot *s = &slots[id % SLOTS];
    if (!s->live || s->generation != id / SLOTS) return -ESTALE;
    if (bytes > 0) {
        CHECK((size_t)bytes <= CHUNK - s->have);
        memcpy(s->bytes + s->have, payload, (size_t)bytes);
        s->have += (size_t)bytes;
        if (s->have < CHUNK) {
            ++s->generation;
            return 1;
        }
    }
    if (bytes >= 0) memcpy(output + s->origin, s->bytes, s->have);
    s->live = false;
    --live;
    ++completed;
    return bytes < 0 ? bytes : 0;
}

int main(void)
{
    unsigned a = admit(0, 0), b = admit(1, 4);
    CHECK(result(b, 2, "EF") == 1);
    CHECK(result(b + SLOTS, 0, NULL) == 0);
    CHECK(result(a, 4, "ABCD") == 0);
    CHECK(memcmp(output, "ABCDEF", 6) == 0);
    unsigned c = admit(0, 0);
    CHECK(result(a, 1, "Z") == -ESTALE && live == 1);
    CHECK(result(c, -EIO, NULL) == -EIO);
    CHECK(memcmp(output, "ABCDEF", 6) == 0);
    CHECK(admitted == completed && !live);
    printf("logical reads=%d complete=%d live=%d prefix=%.6s\n",
           admitted, completed, live, (char *)output);
    return 0;
}
