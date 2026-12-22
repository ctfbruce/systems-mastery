#include <stdint.h>
struct window { int32_t start, end; };
typedef int (*compare_windows)(const struct window *, const struct window *);
void sort_windows(struct window *a, int n, compare_windows cmp);
int inspect(struct window *a, int n, int32_t *days);
/* --- */
static int by_end(const struct window *a, const struct window *b) {
    return (a->end > b->end) - (a->end < b->end);
}
int inspect(struct window *a, int n, int32_t *days) {
    for (int i=0; i<n; ++i) if (a[i].start > a[i].end) return -1;
    sort_windows(a,n,by_end);
    int count = 0;
    for (int i=0; i<n; ++i)
        if (!count || a[i].start > days[count-1]) days[count++] = a[i].end;
    return count;
}
/* --- */
#include <stdio.h>
#include <string.h>
static struct window sm_orig[1000000], sm_windows[1000000], sm_temp[1000000];
static int32_t sm_days[1000000];

__attribute__((no_sanitize_coverage))
void sort_windows(struct window *a, int n, compare_windows cmp) {
    struct window *src = a, *dst = sm_temp;
    for (int width = 1; width < n; width *= 2) {
        for (int l = 0; l < n; l += 2*width) {
            int mid = l+width < n ? l+width : n;
            int r = l+2*width < n ? l+2*width : n;
            int i = l, j = mid;
            for (int k=l; k<r; ++k) {
                if (i<mid && (j==r || cmp(&src[i], &src[j]) <= 0))
                    dst[k] = src[i++];
                else dst[k] = src[j++];
            }
        }
        struct window *swap = src; src = dst; dst = swap;
    }
    if (src != a) memcpy(a, src, (size_t)n * sizeof *a);
}

// Test coverage against the original request order. The solver may permute its copy.
__attribute__((no_sanitize_coverage))
static int sm_check(int n) {
    int invalid = 0;
    for (int i=0; i<n; ++i) {
        sm_windows[i] = sm_orig[i];
        if (sm_orig[i].start > sm_orig[i].end) invalid = 1;
        sm_days[i] = -726481 + i;
    }
    int count = inspect(sm_windows,n,sm_days);
    if (invalid) {
        for (int i=0; i<n; ++i)
            if (sm_days[i] != -726481+i) { puts("Invalid input changed the output"); return -2; }
        if (count != -1) { puts("Invalid interval accepted"); return -2; }
        return -1;
    }
    if (count < 0 || count > n) { puts("Invalid visit count"); return -2; }
    for (int i=1; i<count; ++i) {
        if (sm_days[i-1] >= sm_days[i]) { puts("Dates must increase strictly"); return -2; }
    }
    for (int i=0; i<n; ++i) {
        int lo=0, hi=count;
        while (lo < hi) {
            int mid=(lo+hi)/2;
            if (sm_days[mid] < sm_orig[i].start) lo=mid+1;
            else hi=mid;
        }
        if (lo==count || sm_days[lo] > sm_orig[i].end) {
            printf("Uncovered request %d\n",i); return -2;
        }
    }
    return count;
}
// Enumerate all 32 sets of dates in [-2,2] on every ordered triple of windows.
__attribute__((no_sanitize_coverage))
static int sm_small(void) {
    struct window choices[15];
    int count=0;
    for (int i=-2; i<=2; ++i) for (int j=i; j<=2; ++j)
        choices[count++] = (struct window){i,j};
    for (int id=0; id<15*15*15; ++id) {
        int index=id;
        for (int j=0; j<3; ++j) { sm_orig[j]=choices[index%15]; index/=15; }
        int best=4;
        for (int dates=0; dates<32; ++dates) {
            int used=0, covered=0;
            for (int d=0; d<5; ++d) if (dates & (1<<d)) {
                ++used;
                for (int j=0; j<3; ++j)
                    if (sm_orig[j].start <= d-2 && d-2 <= sm_orig[j].end) covered|=1<<j;
            }
            if (covered == 7 && used<best) best=used;
        }
        if (sm_check(3)!=best) {
            printf("Calendar %d needs %d dates\n",id,best); return 0;
        }
    }
    return 1;
}
int main(void) {
    int n;
    if (scanf("%d",&n)!=1 || n>1000000) return 1;
    if (n == -1) {
        if (sm_small()) puts("Small calendars checked");
        return 0;
    }
    if (n == -2) {
        n=1000000;
        for (int i=0; i<n; ++i) {
            int start=4*(499999-i/2) + (i&1);
            sm_orig[i] = (struct window){start,start+1};
        }
    } else {
        if (n<0) return 1;
        for (int i=0; i<n; ++i)
            if (scanf("%d%d", &sm_orig[i].start, &sm_orig[i].end) != 2) return 1;
    }
    int count = sm_check(n);
    if (count==-1) puts("INVALID");
    if (count>=0) printf("%d\n",count);
    return 0;
}
