struct route cross(const int toll[], int n) {
    unsigned long long ways[101] = {0};
    int best[101], parent[101];
    ways[0] = toll[0] >= 0;
    best[0] = 0;
    for (int i = 1; i <= n; ++i) {
        if (toll[i] < 0) continue;
        for (int d = 3; d >= 1; d -= 2) {
            int p = i - d;
            if (p < 0 || !ways[p]) continue;
            if (!ways[i] || best[p] + toll[i] < best[i]) {
                best[i] = best[p] + toll[i];
                parent[i] = p;
            }
            ways[i] += ways[p];
        }
    }
    struct route r = {.count = ways[n], .cost = ways[n] ? best[n] : -1};
    if (!r.count) return r;
    int len = 1;
    for (int i = n; i; i = parent[i]) ++len;
    r.length = len;
    for (int i = n; ; i = parent[i]) {
        r.landings[--len] = i;
        if (!i) return r;
    }
}
