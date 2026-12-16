#include "answer.c"
#include <assert.h>
int main(void) {
    unsigned char b[] = {4,3,2,1,0,0,99,0,1};
    uint16_t n = 91;
    assert(!read_units(b,9,&n) && n == 91);
    b[6] = 1;
    assert(!read_units(b,8,&n) && n == 91);
    assert(read_units(b,9,&n) && n == 256);
    b[6] = 2;
    b[7] = b[8] = 255;
    assert(read_units(b,9,&n) && n == 65535);
}
