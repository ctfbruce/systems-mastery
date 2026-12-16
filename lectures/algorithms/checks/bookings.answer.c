#include <stdlib.h>

struct slot { int id, ready; };

static int by_ready(const void *a, const void *b) {
    const struct slot *x = a, *y = b;
    if (x->ready == y->ready) return x->id - y->id;
    return x->ready - y->ready;
}

struct plan schedule(const struct job jobs[], int n) {
    struct slot order[60] = {0};
    for (int i = 0; i < n; ++i)
        order[i] = (struct slot){i, jobs[i].end + jobs[i].clean};
    qsort(order, n, sizeof *order, by_ready);

    int best[61] = {0}, prev[61], take[61];
    unsigned long long ways[61] = {1};
    for (int i = 1; i <= n; ++i) {
        struct job last = jobs[order[i - 1].id];
        int lo = 0, hi = i - 1;
        while (lo < hi) {
            int mid = lo + (hi - lo) / 2;
            if (order[mid].ready <= last.start) lo = mid + 1;
            else hi = mid;
        }
        int yes = best[lo] + last.reward, no = best[i - 1];
        take[i] = yes > no;
        prev[i] = take[i] ? lo : i - 1;
        best[i] = take[i] ? yes : no;
        ways[i] = (yes >= no ? ways[lo] : 0) + (no >= yes ? ways[i - 1] : 0);
    }

    struct plan p = {.score = best[n], .ways = ways[n]};
    for (int i = n; i; i = prev[i])
        if (take[i]) p.ids[p.length++] = order[i - 1].id;
    for (int l = 0, r = p.length - 1; l < r; ++l, --r) {
        int t = p.ids[l];
        p.ids[l] = p.ids[r];
        p.ids[r] = t;
    }
    return p;
}
