struct route {
    unsigned long long count;
    int cost, length, landings[101];
};
#include "answer.c"
#include <stdio.h>

static int check_one(int n, const int toll[], unsigned long long count, int minimum) {
    struct route r = cross(toll, n);
    if (r.cost != minimum || r.count != count) {
        printf("Expected %llu routes and cost %d, got %llu and %d.\n", count, minimum, r.count, r.cost);
        return 0;
    }
    if (r.length < 0 || r.length > n + 1 || (r.length > 0) != (count > 0)) {
        printf("Impossible route length %d with %llu routes.\n", r.length, count);
        return 0;
    }
    if (!count) return 1;
    if (r.landings[0] != 0 || r.landings[r.length - 1] != n) {
        puts("Include both endpoints.");
        return 0;
    }
    int paid = 0;
    for (int i = 1; i < r.length; ++i) {
        int k = r.landings[i];
        if (k < 0 || k > n || toll[k] < 0) {
            printf("Bad landing %d at position %d.\n", k, i);
            return 0;
        }
        int jump = k - r.landings[i - 1];
        if (jump != 1 && jump != 3) {
            printf("Jump of %d at position %d.\n", jump, i);
            return 0;
        }
        paid += toll[k];
    }
    if (paid != minimum) {
        printf("Route costs %d, not %d.\n", paid, minimum);
        return 0;
    }
    return 1;
}

// Independent small-case oracle. Enumerate complete legal jump sequences.
static void visit(int i, int n, const int toll[], int paid,
                  unsigned long long *count, int *best) {
    if (i > n || toll[i] < 0) return;
    if (i) paid += toll[i];
    if (i == n) {
        ++*count;
        if (*best < 0 || paid < *best) *best = paid;
        return;
    }
    visit(i + 1, n, toll, paid, count, best);
    visit(i + 3, n, toll, paid, count, best);
}

int main(void) {
    int n, toll[101] = {0};
    if (scanf("%d", &n) != 1) return 1;
    if (n == -1) {
        for (int end = 0; end <= 9; ++end) {
            for (int mask = 0; mask < (1 << (end + 1)); ++mask) {
                for (int priced = 0; priced < 2; ++priced) {
                    for (int i = 0; i <= end; ++i)
                        toll[i] = (mask >> i & 1) ? -1 : priced * ((7 * i + 3) % 11);
                    unsigned long long count = 0;
                    int best = -1;
                    visit(0, end, toll, 0, &count, &best);
                    if (!check_one(end, toll, count, best)) {
                        printf("Replay input: %d", end);
                        for (int i = 0; i <= end; ++i) printf(" %d", toll[i]);
                        putchar('\n');
                        return 0;
                    }
                }
            }
        }
        puts("4092 staircases checked");
        return 0;
    }
    if (n == -2) {
        // The open-staircase count also follows by choosing positions for long jumps.
        for (int i = 0; i <= 100; ++i) toll[i] = 100;
        if (check_one(100, toll, 24382819596721629ULL, 3400)) puts("Long crossing checked");
        return 0;
    }
    if (n < 0 || n > 12) return 1;
    for (int i = 0; i <= n; ++i)
        if (scanf("%d", &toll[i]) != 1 || toll[i] < -1 || toll[i] > 100) return 1;
    unsigned long long count = 0;
    int best = -1;
    visit(0, n, toll, 0, &count, &best);
    if (check_one(n, toll, count, best)) printf("%llu %d\n", count, best);
}
