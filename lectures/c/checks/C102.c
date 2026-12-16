#include "answer.c"
#include <assert.h>
#include <string.h>

int main(void) {
    unsigned char line[256] = {0};
    unsigned char original[256];
    size_t starts[258], lengths[258];
    for (size_t n = 0; n <= 9; ++n) {
        for (unsigned mask = 0; mask < (1u << n); ++mask) {
            size_t want = 1;
            for (size_t i = 0; i < n; ++i) {
                line[i] = (mask >> i) & 1u ? ',' : 0;
                want += line[i] == ',';
            }
            memcpy(original, line, sizeof line);
            for (size_t cap = 0; cap <= n + 1; ++cap) {
                starts[cap] = lengths[cap] = 999;
                size_t got = split(line, n, ',', starts, lengths, cap);
                assert(got == (want <= cap ? want : 0));
                assert(starts[cap] == 999 && lengths[cap] == 999);
                assert(memcmp(line, original, sizeof line) == 0);
                size_t gap = 0;
                for (size_t i = 0; i < got; ++i) {
                    assert(starts[i] == gap);
                    while (gap < n && line[gap] != ',')
                        ++gap;
                    assert(lengths[i] == gap - starts[i]);
                    ++gap;
                }
                if (got)
                    assert(gap == n + 1);
            }
        }
    }
    memset(line, '\t', sizeof line);
    assert(split(line, 256, '\t', starts, lengths, 257) == 257);
    assert(starts[256] == 256 && lengths[256] == 0);
    const unsigned char binary[] = {255, ',', 0, 'A', 0};
    assert(split(binary, 5, 0, starts, lengths, 3) == 3);
    assert(starts[0] == 0 && lengths[0] == 2);
    assert(starts[1] == 3 && lengths[1] == 1);
    assert(starts[2] == 5 && lengths[2] == 0);
    assert(split(binary, 5, 255, starts, lengths, 2) == 2);
    assert(starts[0] == 0 && lengths[0] == 0);
    assert(starts[1] == 1 && lengths[1] == 4);
}
