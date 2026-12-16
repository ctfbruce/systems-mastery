#include "answer.c"
#include <assert.h>
#include <stdio.h>
#include <string.h>

/* Never use our decoder as the encoder's oracle. A shared mistake would pass. */
static void check_wire(const unsigned char wire[9], struct event want) {
    unsigned char b[11];
    memset(b, 0x55, sizeof b);
    encode(b + 1, want);
    assert(b[0] == 0x55 && b[10] == 0x55);
    for (size_t i = 0; i < 9; ++i) {
        if (b[i + 1] != wire[i])
            fprintf(stderr, "encode kind %u, offset %zu: expected %u, got %u\n",
                    (unsigned)want.kind, i, (unsigned)wire[i], (unsigned)b[i + 1]);
        assert(b[i + 1] == wire[i]);
    }
    memcpy(b + 1, wire, 9);
    struct event got = {0};
    assert(decode(b + 1, 9, &got));
    assert(got.seq == want.seq && got.channel == want.channel);
    assert(got.kind == want.kind && got.units == want.units);
}

int main(void) {
    const unsigned char add[] = {4,3,2,1,1,0,1,0,1};
    const unsigned char remove[] = {0,0,0,128,2,1,2,3,0};
    const unsigned char high[] = {255,255,255,255,255,255,1,255,255};
    check_wire(add, (struct event){16909060,1,ADD,256});
    check_wire(remove, (struct event){2147483648u,258,REMOVE,3});
    check_wire(high, (struct event){UINT32_MAX,UINT16_MAX,ADD,UINT16_MAX});

    unsigned char b[10] = {4,3,2,1,1,0,1,0,1,99};
    for (unsigned k = 0; k < 256; ++k) {
        b[6] = (unsigned char)k;
        for (size_t n = 0; n <= sizeof b; ++n) {
            if (n == 9 && (k == 1 || k == 2))
                continue;
            struct event e = {8,9,REMOVE,11};
            bool ok = decode(b, n, &e);
            if (ok)
                fprintf(stderr, "decode accepted kind %u, length %zu\n", k, n);
            assert(!ok);
            assert(e.seq == 8 && e.channel == 9 && e.kind == REMOVE && e.units == 11);
        }
    }
}
