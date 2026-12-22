"""H112's C interface and private driver, frozen into each exercise definition.

The packed operation is provided. Grade how the learner uses it, including the
effect of each result lane, independently of CPU features or elapsed time.
"""

INTERFACE = """\
/* A GCC vector of two signed 64-bit lanes. Pair addition is lane by lane. */
typedef long long Pair __attribute__((vector_size(16)));
typedef struct { Pair pair[4]; } Group;

/* Multiply width corresponding entries of the current x and y, from first.
   The first width/2 pairs hold the products in order. Unused pairs are zero. */
Group products(int first, int width);
"""

STARTER = """\
long long solve(int n, int width, const int x[], const int y[]) {
    Pair sums = {0, 0};
    int i = 0;
    for (; i + width <= n; i += width) {
        Group g = products(i, width);
        sums += g.pair[0];  /* Try every active pair. */
    }

    long long total = sums[0] + sums[1];
    /* Add the remaining entries one at a time. */
    (void)x;
    (void)y;
    return total;
}
"""

DRIVER = r"""
#include <stdio.h>
enum { DOT_LIMIT = 128, DOT_PADDING = 8 };
static struct {
    int n, width, x[DOT_LIMIT + DOT_PADDING], y[DOT_LIMIT + DOT_PADDING];
    int seen[DOT_LIMIT], probe;
    const char *problem;
} dot_check;

Group products(int first, int width) {
    Group result = {0};
    if (width != dot_check.width) {
        dot_check.problem = "Pass the requested width to products.";
    } else if (first < 0 || first > dot_check.n - width || first % width != 0) {
        dot_check.problem = "Start at a group boundary and keep the short tail scalar.";
    } else if (dot_check.seen[first]) {
        dot_check.problem = "Process each full group only once.";
    } else {
        dot_check.seen[first] = 1;
        for (int j = 0; j < width; j += 2) {
            int i = first + j;
            Pair a = {dot_check.x[i], dot_check.x[i+1]};
            Pair b = {dot_check.y[i], dot_check.y[i+1]};
            result.pair[j/2] = a * b;
        }
        int lane = dot_check.probe - first;
        if (lane >= 0 && lane < width) result.pair[lane/2][lane%2] += 1;
    }
    return result;
}

int main(void) {
    if (scanf("%d%d", &dot_check.n, &dot_check.width) != 2) return 2;
    int n = dot_check.n, width = dot_check.width;
    if (n < 0 || n > DOT_LIMIT || (width != 2 && width != 4 && width != 8)) return 2;
    for (int i = 0; i < n; ++i) {
        if (scanf("%d%d", &dot_check.x[i], &dot_check.y[i]) != 2) return 2;
        if (dot_check.x[i] < -100000 || dot_check.x[i] > 100000 ||
            dot_check.y[i] < -100000 || dot_check.y[i] > 100000) return 2;
    }

    /* Keep one extra group's storage even at the limit so common off-by-one
       errors can be diagnosed without reading outside the driver arrays.
       Probe -2 uses nonzero padding, -1 clears it. Then vary each lane. */
    int stop = n - n % width;
    long long baseline = 0;
    for (int probe = -2; probe < stop; ++probe) {
        if (probe < 0) {
            for (int i = n; i < DOT_LIMIT + DOT_PADDING; ++i) {
                dot_check.x[i] = probe == -2 ? 2 : 0;
                dot_check.y[i] = probe == -2 ? 3 : 0;
            }
        }
        dot_check.probe = probe;
        memset(dot_check.seen, 0, sizeof dot_check.seen);
        long long value = solve(n, width, dot_check.x, dot_check.y);
        if (probe == -2) {
            baseline = value;
            printf("%lld\n", baseline);
        }
        if (dot_check.problem) {
            puts(dot_check.problem);
            return 0;
        }
        for (int i = 0; i < stop; i += width) {
            if (!dot_check.seen[i]) {
                printf("Missing vector group. Use products(%d, %d) for entries %d through %d.\n",
                       i, width, i, i+width-1);
                return 0;
            }
        }
        if (probe == -1 && value != baseline) {
            printf("Check the scalar tail. Changing data outside the input changed "
                   "the sum. Stop before index %d.\n", n);
            return 0;
        }
        /* Unsigned subtraction also handles a wrong answer near LLONG_MAX. */
        if (probe >= 0 && (unsigned long long)value - (unsigned long long)baseline != 1) {
            printf("Check group %d, lane %d. Adding one to that packed product "
                   "must add one to the returned sum.\n", probe/width, probe%width);
            return 0;
        }
    }
    return 0;
}
"""
