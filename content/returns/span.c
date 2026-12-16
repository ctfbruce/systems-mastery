#include <stdint.h>
#include "answer.c"

#include <inttypes.h>
#include <stdio.h>
int main(void) {
    uint64_t start;
    unsigned bytes, line;
    if (scanf("%" SCNu64 "%u%u", &start, &bytes, &line) == 3) {
        if ((line != 32 && line != 64 && line != 128) || bytes > 4096
            || (bytes && start > UINT64_MAX - (bytes - 1))) return 1;
        printf("%u\n", touched(start, bytes, line));
        return 0;
    }
    char mode[8];
    if (scanf("%7s",mode) != 1 || mode[0] != 's') return 1;
    for (line = 32; line <= 128; line *= 2)
        for (unsigned offset = 0; offset < line; ++offset) {
            unsigned expected = 0;
            for (bytes = 0; bytes <= 4096; ++bytes) {
                if (bytes == 1 || (bytes && (offset + bytes - 1) % line == 0)) ++expected;
                start = (UINT64_C(1) << 60) + offset;
                if (touched(start, bytes, line) != expected) {
                    printf("Counterexample %" PRIu64 " %u %u\n",start,bytes,line);
                    return 0;
                }
            }
        }
    puts("ok");
}
