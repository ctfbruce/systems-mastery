/* 16 model pages. No physical allocation or memory pressure. */
#include "probe.h"
enum { TOP = 4, N = 1 << TOP, EMPTY = -1 };
static int free_at[N], held_at[N];

static void verify(void)
{
    int cover[N] = {0};
    for (int i = 0; i < N; ++i) {
        CHECK(free_at[i] < 0 || held_at[i] < 0);
        int o = free_at[i] < 0 ? held_at[i] : free_at[i];
        if (o == EMPTY) continue;
        CHECK(o >= 0 && o <= TOP);
        int n = 1 << o;
        CHECK(i % n == 0 && i + n <= N);
        for (int j = 0; j < n; ++j) CHECK(++cover[i+j] == 1);
        if (free_at[i] != EMPTY && o < TOP)
            CHECK(free_at[i ^ n] != o);
    }
    for (int i = 0; i < N; ++i) CHECK(cover[i] == 1);
}

static int take(int request)
{
    if (request <= 0 || request > N) return EMPTY;
    int target = 0;
    while ((1 << target) < request) ++target;
    for (int o = target; o <= TOP; ++o) {
        for (int i = 0; i < N; ++i) {
            if (free_at[i] != o) continue;
            free_at[i] = EMPTY;
            while (o > target) {
                --o;
                free_at[i + (1 << o)] = o;
            }
            held_at[i] = target;
            verify();
            return i;
        }
    }
    return EMPTY;
}

static void release(int i)
{
    CHECK(i >= 0 && i < N && held_at[i] >= 0);
    int o = held_at[i];
    held_at[i] = EMPTY;
    while (o < TOP) {
        int buddy = i ^ (1 << o);
        if (free_at[buddy] != o) break;
        free_at[buddy] = EMPTY;
        if (buddy < i) i = buddy;
        ++o;
    }
    free_at[i] = o;
    verify();
}

int main(void)
{
    for (int i = 0; i < N; ++i) free_at[i] = held_at[i] = EMPTY;
    free_at[0] = TOP;
    verify();
    CHECK(take(3) == 0 && held_at[0] == 2);
    release(0);
    for (int i = 0; i < N; ++i) CHECK(take(1) == i);
    release(1);
    release(2);
    CHECK(take(2) == EMPTY);
    puts("pages 1 and 2 available, order 1 fails");
    release(0);
    CHECK(take(2) == 0);
    release(0);
    for (int i = 3; i < N; ++i) release(i);
    CHECK(free_at[0] == TOP);
    puts("all 16 pages recovered as one order-4 block");
}
