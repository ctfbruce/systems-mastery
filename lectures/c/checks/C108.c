#include <assert.h>
#include <stdlib.h>
#include <stdint.h>
static unsigned calls, outstanding, fail_at;
static void *acquire(size_t n, size_t s) {
    assert(n && s && n <= SIZE_MAX/s);
    if (++calls == fail_at)
        return NULL;
    void *p = calloc(n, s);
    assert(p);
    ++outstanding;
    return p;
}
static void release(void *p) {
    if (p) {
        assert(outstanding);
        --outstanding;
        free(p);
    }
}
#define calloc acquire
#define free release
#include "answer.c"
#undef calloc
#undef free
int main(void) {
    struct table t = {0};
    size_t sizes[] = {4,0,7,1};
    for (fail_at = 1; fail_at <= 4; ++fail_at) {
        calls = 0;
        assert(!make(&t, sizes, 4));
        assert(!outstanding && !t.rows && !t.count);
    }
    fail_at = 0;
    assert(make(&t, sizes, 4));
    assert(t.count == 4 && t.rows[1] == NULL && outstanding == 4);
    for (size_t i = 0; i < 4; ++i)
        for (size_t j = 0; j < sizes[i]; ++j)
            assert(t.rows[i][j] == 0);
    drop(&t);
    assert(!outstanding && !t.rows && !t.count);
    assert(make(&t, sizes, 0));
    drop(&t);
    sizes[3] = SIZE_MAX;
    assert(!make(&t, sizes, 4));
    assert(!outstanding);
}
