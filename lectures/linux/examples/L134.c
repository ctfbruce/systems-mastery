/* Feed a fixed stream through every possible partition, using no sockets. */
#include "probe.h"
#include <string.h>

struct parser {
    unsigned need, used, complete;
    unsigned char payload[8];
};

static int feed(struct parser *p, const unsigned char *data, size_t n)
{
    for (size_t i = 0; i < n; ++i) {
        if (!p->need) {
            p->need = data[i];
            if (!p->need || p->need > sizeof p->payload) return -1;
            p->used = 0;
            continue;
        }
        p->payload[p->used++] = data[i];
        if (p->used == p->need) {
            const char *expected[] = { "CAT", "OK" };
            CHECK(p->complete < 2);
            CHECK(strlen(expected[p->complete]) == p->used);
            CHECK(!memcmp(expected[p->complete], p->payload, p->used));
            ++p->complete;
            p->need = 0;
        }
    }
    return 0;
}

int main(void)
{
    const unsigned char stream[] = {3, 'C', 'A', 'T', 2, 'O', 'K', 4, 'X', 'Y'};
    unsigned partitions = 1u << (sizeof stream-1);
    for (unsigned mask = 0; mask < partitions; ++mask) {
        struct parser p = {0};
        size_t start = 0;
        for (size_t i = 0; i < sizeof stream; ++i) {
            if (i+1 == sizeof stream || (mask & (1u << i))) {
                CHECK(feed(&p, stream+start, i+1-start) == 0);
                start = i+1;
            }
        }
        CHECK(p.complete == 2 && p.need == 4 && p.used == 2);
    }
    struct parser bad = {0};
    CHECK(feed(&bad, (unsigned char[]){9}, 1) == -1);
    printf("partitions=%u complete=2 truncated=1\n", partitions);
}
