#include "answer.c"
#include <assert.h>
#include <string.h>
int main(void) {
    unsigned char b[] = {7,4,3,2,1,1,0,1,0,1,99};
    struct event e = {8,9,REMOVE,11};
    for (size_t n = 0; n <= 10; ++n) {
        if (n == 9)
            continue;
        assert(!decode(b + 1, n, &e));
        assert(e.seq == 8 && e.channel == 9 && e.kind == REMOVE && e.units == 11);
    }
    assert(decode(b + 1, 9, &e));
    assert(e.seq == 16909060 && e.channel == 1 && e.kind == ADD && e.units == 256);
    b[7] = 9;
    assert(!decode(b + 1, 9, &e));
    assert(e.kind == ADD);
    const unsigned char fixture[] = {0,0,0,128,2,1,2,3,0};
    encode(b + 1, (struct event){2147483648u,258,REMOVE,3});
    assert(b[0] == 7 && b[10] == 99 && memcmp(b + 1, fixture, 9) == 0);
    assert(decode(fixture, 9, &e));
    assert(e.seq == 2147483648u && e.channel == 258 && e.kind == REMOVE && e.units == 3);
}
