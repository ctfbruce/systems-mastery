#include <assert.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
static int fail_next;
static int impossible_growth;
static size_t bytes;
static void *live;
static void *move_block(void *old, size_t n) {
    assert(!impossible_growth && "doubling the element count would overflow the byte count");
    assert(old == live && n > bytes);
    if (fail_next) {
        fail_next = 0;
        return NULL;
    }
    void *p = malloc(n);
    assert(p);
    if (old)
        memcpy(p, old, bytes);
    free(old);
    bytes = n;
    return live = p;
}
static void release(void *p) {
    assert(!p || p == live);
    if (p) {
        bytes = 0;
        live = NULL;
    }
    free(p);
}
#define realloc move_block
#define free release
#include "answer.c"
#undef free
#undef realloc

/* This is a capacity-only probe. The impossible doubling must be rejected
   before calling realloc or accessing any element. Use real storage for
   the live prefix, then restore its real descriptor before cleanup. */
static void check_size_limit(void) {
    struct archive a = {0};
    assert(push(&a, 17));
    struct archive original = a;
    size_t limit = SIZE_MAX / sizeof *a.data;
    impossible_growth = 1;
    for (size_t cap = limit / 2 + 1; cap <= limit / 2 + 2; ++cap) {
        a.cap = a.len = cap;
        assert(!push(&a, 42));
        assert(a.data == original.data && a.cap == cap && a.len == cap);
        assert(a.data[0] == 17);
    }
    impossible_growth = 0;
    destroy(&original);
    assert(!live);
}

int main(void) {
    check_size_limit();
    struct archive a = {0};
    clear(&a);
    destroy(&a);
    fail_next = 1;
    assert(!push(&a, 12));
    assert(!a.data && !a.len && !a.cap && !live);
    for (unsigned i = 0; i < 1000; ++i) {
        if (i == 4) {
            fail_next = 1;
            unsigned *before = a.data;
            assert(!push(&a, 99));
            assert(a.len == 4 && a.cap == 4 && a.data == before);
            for (unsigned j = 0; j < i; ++j)
                assert(a.data[j] == j);
        }
        assert(push(&a, i));
        assert(a.len == i + 1 && a.len <= a.cap);
        size_t expected = 4;
        while (expected < a.len)
            expected *= 2;
        assert(a.cap == expected && bytes == expected * sizeof *a.data);
        for (unsigned j = 0; j <= i; ++j)
            assert(a.data[j] == j);
    }
    unsigned *before = a.data;
    clear(&a);
    assert(!a.len && a.data == before && a.cap >= 1000);
    assert(push(&a, 42) && a.data[0] == 42);
    destroy(&a);
    assert(!a.data && !a.cap && !a.len && !live);
    destroy(&a);
}
