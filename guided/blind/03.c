#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>
struct road { int from, to, toll, next; };
struct roads { int n, m, head[5000]; struct road edge[20000]; };
struct leg { int id, waived; };
struct route { uint64_t price; int length; struct leg path[70000]; };
struct offer { uint64_t price; uint32_t state; };
struct heap { struct offer *entries; int size, capacity; };
void heap_init(struct heap *h);
bool heap_push(struct heap *h, struct offer value);
bool heap_pop(struct heap *h, struct offer *out);
void heap_destroy(struct heap *h);
int trip(const struct roads *g, int s, int t, int k, int mode, struct route *out);
/* --- */
struct record { uint64_t price; uint32_t previous; struct leg leg; };
int trip(const struct roads *g, int s, int t, int k, int mode, struct route *out) {
    int count = 2*(k+1)*g->n;
    struct record *best = malloc((size_t)count * sizeof *best);
    if (!best) return -1;
    for (int i = 0; i < count; ++i) best[i].price = UINT64_MAX;
    struct heap h;
    heap_init(&h);
    int status = -1;
    uint32_t start = (uint32_t)(2*s);
    best[start].price = 0;
    if (!heap_push(&h, (struct offer){0, start})) goto done;
    struct offer current;
    while (heap_pop(&h, &current)) {
        uint32_t code = current.state;
        if (best[code].price != current.price) continue;
        int v = (int)(code/2) % g->n;
        int used = (int)(code/2) / g->n;
        if (v == t) {
            out->price = current.price;
            int n = 0;
            for (; code != start; code = best[code].previous)
                out->path[n++] = best[code].leg;
            for (int i = 0; i < n/2; ++i) {
                struct leg tmp = out->path[i];
                out->path[i] = out->path[n-1-i];
                out->path[n-1-i] = tmp;
            }
            out->length = n;
            status = 1;
            goto done;
        }
        for (int id = g->head[v]; id >= 0; id = g->edge[id].next) {
            struct road e = g->edge[id];
            for (int free_ride = 0; free_ride <= 1; ++free_ride) {
                if (free_ride && (used == k || (mode && (code & 1)))) continue;
                uint32_t next = 2u*((used + free_ride)*g->n + e.to) + free_ride;
                uint64_t cost = current.price + (free_ride ? 0 : e.toll);
                if (cost >= best[next].price) continue;
                best[next] = (struct record){cost, code, {id, free_ride}};
                if (!heap_push(&h, (struct offer){cost, next})) goto done;
            }
        }
    }
    status = 0;
done:
    heap_destroy(&h);
    free(best);
    return status;
}
/* --- */
#include <stdio.h>
static int sm_live, sm_fail;
__attribute__((no_sanitize_coverage))
void heap_init(struct heap *h) { ++sm_live; *h = (struct heap){0}; }
__attribute__((no_sanitize_coverage))
void heap_destroy(struct heap *h) {
    --sm_live; free(h->entries); *h = (struct heap){0};
}
__attribute__((no_sanitize_coverage))
bool heap_push(struct heap *h, struct offer value) {
    if (sm_fail > 0 && --sm_fail == 0) return false;
    if (h->size == h->capacity) {
        int n = h->capacity ? 2*h->capacity : 16;
        struct offer *p = realloc(h->entries, (size_t)n * sizeof *p);
        if (!p) return false;
        h->entries = p; h->capacity = n;
    }
    int i = h->size++;
    while (i && h->entries[(i-1)/2].price > value.price) {
        h->entries[i] = h->entries[(i-1)/2]; i = (i-1)/2;
    }
    h->entries[i] = value;
    return true;
}
__attribute__((no_sanitize_coverage))
bool heap_pop(struct heap *h, struct offer *out) {
    if (!h->size) return false;
    *out = h->entries[0];
    struct offer last = h->entries[--h->size];
    int i = 0;
    while (2*i+1 < h->size) {
        int child = 2*i+1;
        if (child+1 < h->size && h->entries[child+1].price < h->entries[child].price) ++child;
        if (h->entries[child].price >= last.price) break;
        h->entries[i] = h->entries[child]; i = child;
    }
    if (h->size) h->entries[i] = last;
    return true;
}
static struct roads sm_g;
static struct route sm_r;
__attribute__((no_sanitize_coverage))
static void sm_begin(int n) {
    sm_g.n = n; sm_g.m = 0;
    for (int i = 0; i < n; ++i) sm_g.head[i] = -1;
}
__attribute__((no_sanitize_coverage))
static void sm_road(int a, int b, int w) {
    int i = sm_g.m++;
    sm_g.edge[i] = (struct road){a,b,w,sm_g.head[a]};
    sm_g.head[a] = i;
}
// Verify the actual route, accepting any tied optimum.
__attribute__((no_sanitize_coverage))
static int sm_route(int s, int t, int k, int mode) {
    sm_r.length = -1;
    int status = trip(&sm_g,s,t,k,mode,&sm_r);
    if (sm_live) { puts("An initialised heap was not destroyed"); return -2; }
    if (status == 0 || status == -1) return status;
    if (status != 1 || sm_r.length < 0 || sm_r.length > 70000) {
        puts("Check route length or status"); return -2;
    }
    uint64_t cost = 0;
    int previous = 0;
    for (int i = 0; i < sm_r.length; ++i) {
        int id = sm_r.path[i].id, skip = sm_r.path[i].waived;
        if (id < 0 || id >= sm_g.m || s != sm_g.edge[id].from ||
            (skip != 0 && skip != 1) || (skip && (!k || (mode && previous)))) {
            printf("Illegal road or pass at traversal %d\n", i); return -2;
        }
        struct road e = sm_g.edge[id];
        s = e.to; previous = skip;
        if (skip) --k;
        else cost += e.toll;
    }
    if (s != t || cost != sm_r.price) {
        puts("Route destination or total disagrees with the witness"); return -2;
    }
    return 1;
}
// Independent full-edge relaxation on small graphs, with no heap or encoded states.
__attribute__((no_sanitize_coverage))
static int sm_oracle(int s, int t, int k, int mode) {
    int d[6][4][2], inf = 100000;
    for (int i=0; i<6; ++i) for (int p=0; p<4; ++p) d[i][p][0] = d[i][p][1] = inf;
    d[s][0][0] = 0;
    for (int pass=0; pass<2*sm_g.n*(k+1); ++pass) {
        int change = 0;
        for (int i=0; i<sm_g.m; ++i) {
            struct road e = sm_g.edge[i];
            for (int p=0; p<=k; ++p) for (int last=0; last<2; ++last) {
                int old = d[e.from][p][last];
                if (old+e.toll < d[e.to][p][0]) {
                    change = 1; d[e.to][p][0] = old+e.toll;
                }
                if (p<k && (!mode || !last) && old < d[e.to][p+1][1]) {
                    change = 1; d[e.to][p+1][1] = old;
                }
            }
        }
        if (!change) break;
    }
    int ans = inf;
    for (int p=0; p<=k; ++p) for (int i=0; i<2; ++i)
        if (d[t][p][i] < ans) ans = d[t][p][i];
    return ans == inf ? -1 : ans;
}
static unsigned sm_seed = 931;
__attribute__((no_sanitize_coverage))
static int sm_pick(int n) {
    sm_seed = sm_seed*1664525u + 1013904223u;
    return (int)((sm_seed >> 8) % (unsigned)n);
}
int main(void) {
    int n, m, start, end, passes, mode;
    if (scanf("%d", &n) != 1) return 1;
    if (n < 0) {
        if (scanf("%d", &mode) != 1 || mode < 0 || mode > 1) return 1;
        if (n == -1) {
            for (int test = 0; test < 300; ++test) {
                sm_begin(2+sm_pick(5));
                for (int i=sm_pick(22); i>0; --i) {
                    int a=sm_pick(sm_g.n);
                    int b=sm_pick(sm_g.n);
                    sm_road(a,b,sm_pick(11));
                }
                int k = sm_pick(4), t = sm_g.n-1;
                int want = sm_oracle(0,t,k,mode);
                int ok = sm_route(0,t,k,mode);
                if (ok != (want >= 0) || (ok == 1 && sm_r.price != (uint64_t)want)) {
                    printf("Small graph %d with %d passes disagrees with exhaustive relaxation\n",test,k);
                    return 0;
                }
            }
            puts("Small graphs checked"); return 0;
        }
        if (n == -2) {
            sm_begin(5000);
            for (int i=0; i<4999; ++i) sm_road(i,i+1,1000000);
            for (int i=0; sm_g.m<20000; ++i) sm_road(i%5000,i%5000/2,700000);
            start=0; end=4999; passes=6;
        } else if (n == -3) {
            sm_begin(3); sm_road(0,1,8); sm_road(1,2,4);
            sm_fail=2; start=0; end=2; passes=1;
        } else return 1;
    } else {
        if (scanf("%d%d%d%d%d",&m,&start,&end,&passes,&mode) != 5 ||
            n < 1 || n > 5000 || m < 0 || m > 20000 ||
            start < 0 || start >= n || end < 0 || end >= n ||
            passes < 0 || passes > 6 || mode < 0 || mode > 1) return 1;
        sm_begin(n);
        for (int i=0; i<m; ++i) {
            int a,b,w;
            if (scanf("%d%d%d",&a,&b,&w) != 3 || a < 0 || b < 0 ||
                a >= n || b >= n || w < 0 || w > 1000000) return 1;
            sm_road(a,b,w);
        }
    }
    int ok = sm_route(start,end,passes,mode);
    if (ok == 1) printf("%llu\n", (unsigned long long)sm_r.price);
    if (ok == 0) puts("UNREACHABLE");
    if (ok == -1) puts("RESOURCE");
    return 0;
}
