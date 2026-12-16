#include "answer.c"
#include <assert.h>
#include <stdint.h>
int main(void) {
    for (size_t n = 0; n < 10; ++n)
        for (size_t at = 0; at <= n + 1; ++at)
            for (size_t count = 0; count <= n + 1; ++count) {
                unsigned char a[11];
                for (size_t i = 0; i < sizeof a; ++i)
                    a[i] = (unsigned char)i;
                size_t m = n;
                bool ok = at + count <= n;
                assert(erase(a, &m, at, count) == ok);
                assert(m == (ok ? n-count : n));
                for (size_t i = 0; i < m; ++i)
                    assert(a[i] == (ok && i >= at ? i + count : i));
                assert(a[n] == n);
            }
    unsigned char guard[] = {42};
    size_t n = 1;
    assert(!erase(guard, &n, 1, SIZE_MAX));
    assert(!erase(guard, &n, SIZE_MAX, 2));
    assert(n == 1 && guard[0] == 42);
}
