#include <assert.h>
#include <stdlib.h>
#include <string.h>
static int fail_next;
static size_t bytes;
static void *live;
static void *move_block(void *old, size_t n) {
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
int main(void) {
    struct archive a = {0};
    clear(&a);
    destroy(&a);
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
