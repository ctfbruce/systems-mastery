#include <assert.h>
#include <stdlib.h>
#include <stdint.h>
static unsigned calls, live, fail;
static void *acquire(size_t n) {
    assert(n);
    if (++calls == fail)
        return NULL;
    void *p = malloc(n);
    assert(p);
    ++live;
    return p;
}
static void release(void *p) {
    if (p) {
        assert(live);
        --live;
        free(p);
    }
}
#define malloc acquire
#define free release
#include "answer.c"
#undef malloc
#undef free
int main(void) {
    for (fail = 1; fail <= 2; ++fail) {
        calls = 0;
        assert(!archive_new(3) && !live);
    }
    calls = fail = 0;
    assert(!archive_new(0) && !archive_new(SIZE_MAX) && !calls);
    Archive *a = archive_new(2), *b = NULL;
    assert(a && live == 2);
    unsigned copy = 99;
    assert(archive_copy(a,0,&copy) == MISSING && copy == 99);
    assert(archive_put(a,7) == STORED && archive_put(a,42) == STORED);
    assert(archive_put(a,0) == FULL && *archive_view(a,0) == 7);
    assert(archive_copy(a,1,&copy) == STORED);
    archive_move(&b,&a);
    assert(!a && *archive_view(b,1) == 42 && !archive_view(b,2));
    archive_drop(a);
    archive_drop(b);
    assert(copy == 42 && !live);
}
