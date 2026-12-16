#include "answer.c"
#include <assert.h>
#include <stdint.h>
#include <stdlib.h>
int main(void) {
    struct arena a = {malloc(128),128,0};
    assert(a.base);
    for (size_t off = 0; off <= 128; ++off)
        for (size_t al = 1; al <= _Alignof(max_align_t); al *= 2)
            for (size_t size = 1; size <= 16; ++size) {
                a.used = off;
                size_t start = off;
                while (start % al)
                    ++start;
                void *p = reserve(&a, size, al);
                if (start + size > 128)
                    assert(!p && a.used == off);
                else {
                    assert(p == a.base + start && a.used == start + size);
                    assert((uintptr_t)p % al == 0);
                }
            }
    a.used = 1;
    assert(!reserve(&a,0,1) && !reserve(&a,2,0) && !reserve(&a,2,3));
    assert(!reserve(&a,1,2 * _Alignof(max_align_t)) && a.used == 1);
    assert(!reserve(&a,SIZE_MAX,2) && !reserve(&a,1,SIZE_MAX) && a.used == 1);
    a.cap = 16;
    assert(reserve(&a,6,4) == a.base + 4);
    assert(!reserve(&a,7,2) && a.used == 10);
    assert(reserve(&a,6,2) == a.base + 10);
    free(a.base);
}
