#include "answer.c"
#include <assert.h>
int main(void) {
    struct step a[3] = {0};
    struct step b[3] = {0};
    assert(divergence(a, 0, b, 0) == SIZE_MAX);
    assert(divergence(a, 3, b, 3) == SIZE_MAX);
    assert(divergence(a, 2, b, 3) == 2);
    assert(divergence(a, 3, b, 0) == 0);
    b[1].balance[3] = 2;
    assert(divergence(a, 3, b, 3) == 1);
    a[0].accepted = true;
    assert(divergence(a, 3, b, 3) == 0);
    for (size_t index = 0; index < 3; ++index) {
        for (size_t channel = 0; channel < 4; ++channel) {
            b[0] = a[0];
            b[1] = a[1];
            b[2] = a[2];
            b[index].balance[channel] = 7;
            assert(divergence(a, 3, b, 3) == index);
            assert(divergence(a, index, b, index) == SIZE_MAX);
            assert(divergence(b, 3, a, index + 1) == index);
        }
    }
}
