// Compiled with GCC -finstrument-functions. Only learner calls consume the budget.
// A cache hit is still a call. This does not count loop iterations or prove big-O.
#include <stdio.h>
#include <stdlib.h>

static int calls_left;
#define UNCOUNTED __attribute__((no_instrument_function))

UNCOUNTED void __cyg_profile_func_enter(void *fn, void *caller) {
    (void)fn;
    (void)caller;
    if (--calls_left < 0) {
        fputs("Exceeded 8(n+1) function calls. Count how often the same landing "
              "is expanded. Which answers could you reuse?\n", stderr);
        exit(EXIT_FAILURE);
    }
}

UNCOUNTED void __cyg_profile_func_exit(void *fn, void *caller) {
    (void)fn;
    (void)caller;
}

UNCOUNTED int main(void) {
    int n;
    if (scanf("%d", &n) != 1 || n < 0 || n > 20) {
        fputs("Supply one target in the range 0 through 20.\n", stderr);
        return 1;
    }
    calls_left = 8 * (n + 1);
    int answer = solve(n);
    printf("%d\n", answer);
    return 0;
}
