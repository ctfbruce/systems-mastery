#include "answer.c"
#include <assert.h>
int main(void) {
    unsigned char wire[18] = {0};
    for (size_t n = 0; n <= 18; ++n)
        for (size_t room = 0; room <= 2; ++room)
            for (unsigned k = 0; k <= 255; ++k) {
                unsigned char dst[3] = {99,88,77};
                wire[6] = (unsigned char)k;
                Status want = n < 9 ? TRUNCATED : k < 1 || k > 2 ? BAD_KIND :
                              room == 0 ? NO_ROOM : OK;
                assert(first_kind(wire, n, dst, room) == want);
                assert(dst[0] == (want == OK ? k : 99));
                assert(dst[1] == 88 && dst[2] == 77);
            }
}
