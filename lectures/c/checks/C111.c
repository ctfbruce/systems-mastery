#include "answer.c"
#include <assert.h>
#include <stdio.h>
int main(void) {
    unsigned char b[] = {4,3,2,1,0,0,0,5,1,17};
    for (unsigned k = 0; k < 256; ++k) {
        b[6] = (unsigned char)k;
        for (size_t size = 0; size <= sizeof b; ++size) {
            uint16_t n = 91;
            bool valid = size == 9 && (k == 1 || k == 2);
            bool ok = read_units(b, size, &n);
            if (ok != valid || n != (valid ? 261 : 91))
                fprintf(stderr, "read_units kind %u, length %zu: old output 91, new %u\n",
                        k, size, (unsigned)n);
            assert(ok == valid);
            assert(n == (valid ? 261 : 91));
        }
    }
    b[6] = 2;
    b[7] = b[8] = 255;
    uint16_t n = 91;
    assert(read_units(b,9,&n) && n == 65535);
    b[7] = b[8] = 0;
    assert(read_units(b,9,&n) && n == 0);
}
