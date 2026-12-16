#include "answer.c"
#include <assert.h>
#include <stdint.h>
int main(void) {
    struct pending a = {3,0}, b = {5,0};
    assert(advance(&a,2) && advance(&b,2));
    assert(advance(&a,0) && a.sent == 2);
    assert(!advance(&a,2) && a.sent == 2);
    assert(advance(&b,3) && b.sent == 5 && b.total == 5);
    assert(advance(&a,1) && a.sent == 3 && a.total == 3);
    assert(!advance(&a,SIZE_MAX) && a.sent == 3);
    struct pending invalid = {1,2};
    assert(!advance(&invalid,0) && invalid.sent == 2 && invalid.total == 1);
    struct pending edge = {SIZE_MAX,SIZE_MAX - 1};
    assert(!advance(&edge, 2) && edge.sent == SIZE_MAX - 1 && edge.total == SIZE_MAX);
    assert(advance(&edge, 1) && edge.sent == SIZE_MAX && edge.total == SIZE_MAX);
    assert(advance(&edge, 0) && edge.sent == SIZE_MAX && edge.total == SIZE_MAX);
    struct pending empty = {0,0};
    assert(advance(&empty, 0) && !empty.sent && !empty.total);
    assert(!advance(&empty, 1) && !empty.sent && !empty.total);
}
