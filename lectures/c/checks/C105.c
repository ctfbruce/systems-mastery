#include "answer.c"
#include <assert.h>
#include <string.h>
int main(void) {
    char a[8] = "abc";
    a[7] = '!';
    size_t n = 3;
    char old[8];
    memcpy(old, a, sizeof a);
    assert(!append(a, 7, &n, "x\0z", 3));
    assert(!append(a, 7, &n, "long", 4));
    assert(n == 3 && memcmp(old, a, 8) == 0);
    assert(append(a, 7, &n, a, 3));
    assert(strcmp(a, "abcabc") == 0 && n == 6);
    assert(append(a, 7, &n, a, 0));
    assert(!append(a, 7, &n, a, 1));
    assert(a[6] == 0 && a[7] == '!');
    n = 0;
    a[0] = 0;
    assert(append(a, 1, &n, a, 0));
}
