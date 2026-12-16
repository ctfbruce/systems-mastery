#include "answer.c"
#include <assert.h>
#include <limits.h>
int main(void) {
    struct slot a[5] = {0};
    assert(put(a,2,8) && put(a,7,9) && put(a,12,10));
    assert(remove_key(a,2));
    assert(locate(a,12) == 4);
    assert(put(a,12,100) && a[4].value == 100);
    assert(put(a,17,4) && put(a,22,5) && put(a,27,6));
    assert(locate(a,32) == -1 && !put(a,32,7));
    assert(put(a,27,88));
    int updated = locate(a,27);
    assert(updated >= 0 && updated < 5 && a[updated].value == 88);
    const unsigned expected[] = {9, 100, 4, 5, 88};
    for (unsigned k = 7; k <= 27; k += 5) {
        int slot = locate(a, k);
        assert(slot >= 0 && slot < 5 && a[slot].value == expected[(k - 7) / 5]);
    }
    for (unsigned k = 7; k <= 27; k += 5)
        assert(remove_key(a,k));
    assert(!remove_key(a,12));
    assert(locate(a,0) == -1);
    assert(put(a,0,1) && put(a,UINT_MAX,2));
    int i = locate(a,UINT_MAX);
    assert(i >= 0 && i < 5 && a[i].value == 2);
}
