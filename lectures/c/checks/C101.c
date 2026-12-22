#include "answer.c"
#include <stdio.h>

int main(void) {
    for (int k = 1; k <= 100; ++k)
        for (int n = 0; n <= k; ++n)
            for (int d = -100; d <= 100; ++d) {
                int actual = fits(n, d, k);
                int expected = d < 0 ? -d <= n : d <= k - n;
                if (actual != expected) {
                    fprintf(stderr, "fits(%d, %d, %d) returned %d, expected %d\n",
                            n, d, k, actual, expected);
                    return 1;
                }
            }
}
