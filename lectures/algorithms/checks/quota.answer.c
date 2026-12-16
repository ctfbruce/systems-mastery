#include <stdlib.h>

struct slot { int id, ready; };

static int by_ready(const void *a, const void *b) {
    const struct slot *x = a, *y = b;
    if (x->ready == y->ready) return x->id - y->id;
    return x->ready - y->ready;
}

struct plan transmit(const struct job jobs[], int n, int k) {
    struct slot order[60] = {0};
    for (int i = 0; i < n; ++i)
        order[i] = (struct slot){i, jobs[i].end + jobs[i].clean};
    qsort(order, n, sizeof *order, by_ready);

    int prev[61];
    for (int i = 1; i <= n; ++i) {
        int start = jobs[order[i - 1].id].start;
        int lo = 0, hi = i - 1;
        while (lo < hi) {
            int mid = lo + (hi - lo) / 2;
            if (order[mid].ready <= start) lo = mid + 1;
            else hi = mid;
        }
        prev[i] = lo;
    }

    int best[61][61] = {0}, take[61][61] = {0};
    unsigned long long ways[61][61] = {0};
    ways[0][0] = 1;
    for (int i = 1; i <= n; ++i) {
        int j = prev[i];
        for (int b = 0; b <= k; ++b) {
            best[i][b] = best[i - 1][b];
            ways[i][b] = ways[i - 1][b];
            if (!b || !ways[j][b - 1]) continue;
            int offer = jobs[order[i - 1].id].reward + best[j][b - 1];
            if (!ways[i][b] || offer > best[i][b]) {
                best[i][b] = offer;
                ways[i][b] = ways[j][b - 1];
                take[i][b] = 1;
            } else if (offer == best[i][b]) {
                ways[i][b] += ways[j][b - 1];
            }
        }
    }

    if (!ways[n][k]) return (struct plan){0};
    struct plan p = {.score = best[n][k], .ways = ways[n][k], .length = k};
    for (int i = n; k > 0; ) {
        if (!take[i][k]) {
            --i;
        } else {
            p.ids[--k] = order[i - 1].id;
            i = prev[i];
        }
    }
    return p;
}
