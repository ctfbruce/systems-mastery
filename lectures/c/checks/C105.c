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
    assert(n == 3 && memcmp(old, a, 8) == 0);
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

    /* Consume a span lacking a terminator, then an interior slice. */
    const char letters[] = {'B','C','D','E'};
    assert(append(a, 7, &n, letters, sizeof letters));
    assert(n == 4 && memcmp(a, "BCDE", 5) == 0);
    assert(append(a, 7, &n, a + 1, 2));
    assert(n == 6 && memcmp(a, "BCDECD", 7) == 0 && a[7] == '!');

    /* The source starts in spare storage and overlaps the write range. */
    char overlap[8] = {'A',0,'x','y','z','w',0,'!'};
    n = 1;
    assert(append(overlap, 7, &n, overlap + 2, 4));
    assert(n == 5 && memcmp(overlap, "Axyzw", 6) == 0 && overlap[7] == '!');
}
