#include "answer.c"
#include <assert.h>

int main(void) {
    for (int k = 1; k <= 100; ++k)
        for (int n = 0; n <= k; ++n)
            for (int d = -100; d <= 100; ++d)
                assert(fits(n, d, k) == (d < 0 ? -d <= n : d <= k - n));
}
