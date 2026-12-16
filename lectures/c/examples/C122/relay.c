/* A small inherited program. The simulated transport accepts at most two bytes
   per turn. A zero allowance models a temporary stall. */
#include <stdio.h>
#include <string.h>

static char pending[10];
static size_t left;

static void drain(size_t allowance) {
    size_t n = left < allowance ? left : allowance;
    if (n) {
        fwrite(pending, 1, n, stdout);
        left -= n;
    }
}

int main(int argc, char **argv) {
    if (argc != 2 || strlen(argv[1]) > 9) {
        fprintf(stderr, "usage: relay MESSAGE\n");
        return 2;
    }
    memcpy(pending, argv[1], strlen(argv[1]));
    left = strlen(argv[1]);
    if (left <= 2) {
        drain(left);
    } else {
        drain(2);
        drain(0);
        while (left)
            drain(2);
    }
    return 0;
}
