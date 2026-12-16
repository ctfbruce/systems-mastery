#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
struct tape { uint32_t *data; size_t len, cap; };
uint32_t *resize_samples(uint32_t *old, size_t bytes);
#include "answer.c"

#include <assert.h>
#include <stdio.h>
#include <string.h>

static uint32_t old_store[64], new_store[128];
static size_t length, request;
static unsigned calls;
static bool fail;

uint32_t *resize_samples(uint32_t *old, size_t bytes) {
    assert(++calls == 1 && request && bytes == request && old == old_store);
    if (fail) return NULL;
    memcpy(new_store, old_store, length * sizeof *old_store);
    memset(old_store, 0, sizeof old_store);
    return new_store;
}

static uint32_t sample(size_t i, bool display) {
    static const uint32_t input[] = {0, UINT32_MAX, 21, 21, 0x80000000, 128, 3, 99, 0x12345678, 2};
    return display ? (uint32_t)i + 10 : input[i % (sizeof input / sizeof input[0])];
}

static int trial(size_t len, size_t cap, size_t first, size_t count, bool refuse, bool display) {
    struct tape t = {cap ? old_store : NULL, len, cap};
    for (size_t i = 0; i < len; ++i) t.data[i] = sample(i,display);
    memset(new_store, 0, sizeof new_store);
    length = len;
    fail = refuse;
    calls = 0;
    bool valid = first <= len && count <= len - first;
    bool grow = valid && len + count > cap;
    request = grow ? (len + count) * sizeof *t.data : 0;
    bool ok = echo(&t, first, count);
    bool expected = valid && !(grow && refuse);
    if (ok != expected || calls != (unsigned)grow || t.len != (expected ? len + count : len)
        || t.cap != (grow && expected ? len + count : cap)
        || t.data != (grow && expected ? new_store : cap ? old_store : NULL)) return 1;
    if (display) printf("%d %zu %zu", ok, t.len, t.cap);
    for (size_t i = 0; i < t.len; ++i) {
        size_t index = i < len ? i : first + count - 1 - (i - len);
        if (t.data[i] != sample(index,display)) return 1;
        if (display) printf(" %u", t.data[i]);
    }
    if (display) puts("");
    return 0;
}

int main(void) {
    size_t n, cap, first, count;
    unsigned refuse;
    if (scanf("%zu%zu%zu%zu%u", &n, &cap, &first, &count, &refuse) == 5) {
        if (n > cap || cap > 64 || refuse > 1) return 1;
        if (trial(n, cap, first, count, refuse, true)) puts("Tape contract failed");
        return 0;
    }
    char mode[10];
    if (scanf("%9s", mode) != 1) return 1;
    if (!strcmp(mode, "limits")) {
        size_t last = SIZE_MAX / sizeof(uint32_t);
        struct tape t = {old_store, last, last};
        if (echo(&t, 0, 1) || t.data != old_store || t.cap != last || t.len != last || calls ||
            trial(5, 8, 2, SIZE_MAX, false, false) || trial(5, 5, SIZE_MAX, 1, false, false))
        {
            puts("Overflow or modification on failure");
            return 0;
        }
    } else if (!strcmp(mode, "sweep")) {
        for (n = 0; n <= 10; n++)
            for (cap = n; cap <= 2*n+1; cap++)
                for (first = 0; first <= n+1; first++)
                    for (count = 0; count <= n+1; count++)
                        for (refuse = 0; refuse <= 1; refuse++)
                            if (trial(n,cap,first,count,refuse,false)) {
                                printf("Counterexample %zu %zu %zu %zu %u\n",n,cap,first,count,refuse);
                                return 0;
                            }
    } else return 1;
    puts("ok");
}
