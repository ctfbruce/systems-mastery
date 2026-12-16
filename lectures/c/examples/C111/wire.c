#include "wire.h"

unsigned calls;

unsigned sequence(void) {
    static unsigned next;
    return ++next;
}

static uint16_t read_pair(const unsigned char *p) {
    return (uint16_t)(p[0] + 256u * p[1]);
}

bool read_units(const unsigned char *src, size_t size, uint16_t *out) {
    ++calls;
    if (size != 9)
        return false;
    *out = read_pair(src + KIND_AT);
    return src[KIND_AT] == 1 || src[KIND_AT] == 2;
}
