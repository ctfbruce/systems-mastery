#define _GNU_SOURCE
#include "probe.h"
#include <stddef.h>
#include <stdint.h>
#include <sys/mman.h>

struct arena {
    unsigned char *base;
    size_t used;
    size_t capacity;
};

static void *reserve(struct arena *a, size_t n)
{
    const size_t align = _Alignof(max_align_t);
    CHECK(a->used <= a->capacity);
    size_t padding = (align - a->used % align) % align;
    size_t left = a->capacity - a->used;
    if (!n || padding > left || n > left - padding) return NULL;
    size_t start = a->used + padding;
    a->used = start + n;
    return a->base + start;
}

int main(void)
{
    const size_t alignment = _Alignof(max_align_t);
    const size_t cap = 8 * alignment;
    void *base = mmap(NULL, cap, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    CHECK(base != MAP_FAILED && (uintptr_t)base % alignment == 0);
    struct arena a = { base, 0, cap };
    size_t sizes[] = {1, alignment + 1, alignment};
    unsigned char *objects[3];
    size_t requested = 0;
    for (size_t i = 0; i < 3; ++i) {
        objects[i] = reserve(&a, sizes[i]);
        CHECK(objects[i] && (uintptr_t)objects[i] % alignment == 0);
        requested += sizes[i];
        objects[i][sizes[i]-1] = (unsigned char)(i+1);
    }
    size_t old = a.used;
    CHECK(!reserve(&a, 0) && !reserve(&a, SIZE_MAX) && !reserve(&a, cap));
    CHECK(a.used == old);
    for (size_t i = 0; i < 3; ++i) CHECK(objects[i][sizes[i]-1] == i+1);
    printf("alignment=%zu requested=%zu occupied=%zu tail=%zu\n",
           alignment, requested, a.used, cap - a.used);
    CHECK(reserve(&a, cap-a.used) && a.used == cap && !reserve(&a, 1));
    CHECK(munmap(base, cap) == 0);
}
