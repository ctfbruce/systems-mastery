#include "answer.c"
#include <assert.h>
int main(void) {
    for (size_t w = 0; w < 5; ++w)
        for (size_t h = 0; h < 5; ++h)
            for (size_t b = 0; b < 4; ++b)
                for (size_t s = 0; s < 14; ++s)
                    for (size_t a = 0; a < 60; ++a) {
                        bool ok = w && h && b && w*b <= s && (h-1)*s + w*b <= a;
                        assert(fits_image(w,h,b,s,a) == ok);
                    }
    size_t m = SIZE_MAX;
    assert(fits_image(m,1,1,m,m));
    assert(fits_image(1,m,1,1,m));
    assert(!fits_image(1,2,1,m,m));
    assert(!fits_image(1,m,1,2,m));
    assert(!fits_image(m/9+1,1,9,m,m));
    assert(fits_image(m/9,1,9,m,m));
}
