#include "wire.h"
#include "wire.h"
#include <stdio.h>

int main(void) {
    unsigned char bytes[9] = {4,3,2,1,1,0,99,0,1};
    uint16_t result = 91;
    for (int i = 0; i < 2; ++i) {
        bool ok = read_units(bytes, sizeof bytes, &result);
        printf("%u %u %d %u\n", sequence(), calls, ok, (unsigned)result);
        bytes[KIND_AT] = 1;
    }
}
