#include <stddef.h>
#include <stdint.h>
void *reserve(size_t bytes);
void release(void *block);
int fair(const unsigned char *log, int n, int bounds[2]);
/* --- */
int fair(const unsigned char *log, int n, int bounds[2]) {
    int *first = reserve((size_t)(2*n + 1) * sizeof *first);
    if (!first) return 0;
    for (int j = 0; j <= 2*n; ++j) first[j] = -1;
    int level = n, lo = 0, hi = 0;
    first[level] = 0;
    for (int i = 0; i < n; ++i) {
        level += log[i] == 'H' ? 1 : -1;
        if (first[level] < 0) first[level] = i + 1;
        else if (i + 1 - first[level] > hi - lo) {
            lo = first[level];
            hi = i + 1;
        }
    }
    release(first);
    bounds[0] = lo;
    bounds[1] = hi;
    return 1;
}
/* --- */
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
union sm_header { size_t size; max_align_t align; };
static size_t sm_live;
static int sm_reject, sm_over, sm_denied;
__attribute__((no_sanitize_coverage))
void *reserve(size_t bytes) {
    if (sm_reject) { sm_denied = 1; return NULL; }
    if (bytes > 16u*1024*1024 - sm_live) { sm_over = 1; return NULL; }
    union sm_header *p = malloc(sizeof *p + bytes);
    if (!p) return NULL;
    p->size = bytes;
    sm_live += bytes;
    return p+1;
}
__attribute__((no_sanitize_coverage))
void release(void *block) {
    if (!block) return;
    union sm_header *p = (union sm_header *)block - 1;
    sm_live -= p->size;
    free(p);
}
static unsigned char sm_toss[1000001];
__attribute__((no_sanitize_coverage))
static int sm_check(int n, int a, int b) {
    int out[2] = {-1, -1};
    int ok = fair(sm_toss, n, out);
    if (sm_live || sm_over) { puts("Release all workspace within 16 MiB"); return 0; }
    if (a < 0) {
        if (!ok) puts("NO MEMORY");
        else printf("%d %d\n", out[0], out[1]);
        return 1;
    }
    if (ok != 1 || a != out[0] || b != out[1]) {
        printf("Length %d expected [%d,%d), got [%d,%d), status %d\n", n, a, b, out[0], out[1], ok);
        return 0;
    }
    return 1;
}
int main(void) {
    int n;
    if (scanf("%d", &n) != 1 || n > 1000000) return 1;
    if (n == -1) {
        for (int len = 0; len <= 10; ++len) {
            for (int mask = 0; mask < (1<<len); ++mask) {
                for (int i = 0; i < len; ++i) sm_toss[i] = mask>>i & 1 ? 'H' : 'T';
                int a = 0, b = 0;
                for (int i = 0; i < len; ++i) {
                    int heads = 0;
                    for (int j = i; j < len; ++j) {
                        heads += sm_toss[j] == 'H';
                        if (heads*2 == j+1-i && j+1-i > b-a) { a = i; b = j+1; }
                    }
                }
                if (!sm_check(len, a, b)) return 0;
            }
        }
        puts("2047 sessions checked");
    } else if (n == -2) {
        memset(sm_toss, 'H', 1000000);
        if (!sm_check(1000000, 0, 0)) return 0;
        memset(sm_toss, 'T', 500000);
        if (!sm_check(1000000, 0, 1000000)) return 0;
        puts("Long sessions checked");
    } else if (n == -3) {
        sm_reject = 1;
        memset(sm_toss, 'T', 500000);
        memset(sm_toss+500000, 'H', 500000);
        int out[2] = {-1, -1};
        int ok = fair(sm_toss, 1000000, out);
        if (sm_denied ? ok == 0 : ok == 1 && out[0] == 0 && out[1] == 1000000)
            puts("Failure path checked");
        else puts("Check allocation failure before using the workspace");
    } else {
        if (n < 0 || (n && scanf("%1000000s", sm_toss) != 1) ||
            (int)strlen((const char *)sm_toss) != n) return 1;
        sm_check(n, -1, 0);
    }
    return 0;
}
