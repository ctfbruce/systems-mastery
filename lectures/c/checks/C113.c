#include "answer.c"
#include <assert.h>
int main(void) {
    for (unsigned n = 0; n <= 27; ++n) {
        FILE *in = tmpfile();
        assert(in);
        for (unsigned i = 0; i < n; ++i)
            assert(fputc((int)i, in) != EOF);
        rewind(in);
        unsigned char b[9];
        for (unsigned i = 0; i < n / 9; ++i) {
            assert(next_record(in, b) == RECORD);
            for (unsigned j = 0; j < 9; ++j)
                assert(b[j] == i * 9 + j);
        }
        memset(b, 77, sizeof b);
        assert(next_record(in, b) == (n % 9 ? TAIL : END));
        for (size_t i = 0; i < sizeof b; ++i)
            assert(b[i] == 77);
        assert(fclose(in) == 0);
    }
    FILE *bad = fopen(".", "rb");
    assert(bad);
    unsigned char out[9];
    memset(out, 7, sizeof out);
    assert(next_record(bad, out) == IO_ERROR);
    for (size_t i = 0; i < sizeof out; ++i)
        assert(out[i] == 7);
    assert(fclose(bad) == 0);
}
