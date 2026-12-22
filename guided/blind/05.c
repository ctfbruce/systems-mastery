#include <stdint.h>
struct reels { int cut[19]; char colour[20]; uint32_t ways; };
int restore(const char *film, int n, int q, int mode, struct reels *out);
/* --- */
struct cell { int cost, cut, previous; uint32_t ways; };
int restore(const char *film, int n, int q, int mode, struct reels *out) {
    const uint32_t mod = 1000000007;
    if (q == 0) { out->ways = 1; return n ? -1 : 0; }
    if (q > n) return -1;
    struct cell dp[21][501][2];
    int red[501] = {0};
    for (int i=1; i<=n; ++i) {
        red[i] = red[i-1] + (film[i-1] == 'R');
        dp[1][i][0] = (struct cell){i-red[i],0,0,1};
        dp[1][i][1] = (struct cell){red[i],0,0,1};
    }
    for (int g=2; g<=q; ++g) for (int j=g; j<=n; ++j) for (int c=0; c<2; ++c) {
        struct cell *here = &dp[g][j][c];
        here->cost = n+1;
        for (int i=g-1; i<j; ++i) {
            int r = red[j] - red[i];
            int price = c ? r : j-i-r;
            for (int d=0; d<2; ++d) {
                if (mode && d==c) continue;
                struct cell prev = dp[g-1][i][d];
                int cost = prev.cost + price;
                if (cost < here->cost) *here = (struct cell){cost,i,d,prev.ways};
                else if (cost == here->cost) here->ways = (here->ways + prev.ways) % mod;
            }
        }
    }
    int c = dp[q][n][1].cost < dp[q][n][0].cost;
    int best = dp[q][n][c].cost;
    out->ways = dp[q][n][c].ways;
    if (dp[q][n][1-c].cost == best)
        out->ways = (out->ways + dp[q][n][1-c].ways) % mod;
    int j=n;
    for (int g=q; g>=1; --g) {
        struct cell v = dp[g][j][c];
        out->colour[g-1] = c ? 'B' : 'R';
        if (g>1) out->cut[g-2] = v.cut;
        j = v.cut;
        c = v.previous;
    }
    return best;
}
/* --- */
#include <stdio.h>
#include <string.h>
static char sm_film[501];
static struct reels sm_out;
__attribute__((no_sanitize_coverage))
static int sm_price(int n, int q, int mode) {
    memset(&sm_out,0,sizeof sm_out);
    int cost = restore(sm_film,n,q,mode,&sm_out);
    if (q > n || (!q && n)) {
        if (cost == -1) return -1;
        puts("Impossible request accepted"); return -2;
    }
    int first=0, changes=0;
    for (int r=0; r<q; ++r) {
        int end = r+1<q ? sm_out.cut[r] : n;
        char c=sm_out.colour[r];
        if (end<=first || end>n || (c!='R' && c!='B') ||
            (mode && r>0 && c==sm_out.colour[r-1])) {
            printf("Invalid cut or colour for reel %d\n",r); return -2;
        }
        for (int i=first; i<end; ++i) changes += sm_film[i] != c;
        first=end;
    }
    if (changes!=cost) { printf("Witness costs %d, reported %d\n", changes,cost); return -2; }
    return cost;
}
// Enumerate distinct cut masks and colour strings, pricing the frames directly.
__attribute__((no_sanitize_coverage))
static int sm_small(int mode) {
    for (int n=1; n<=8; ++n) for (int bits=0; bits<(1<<n); ++bits) {
        for (int i=0; i<n; ++i) sm_film[i]=bits>>i & 1 ? 'R' : 'B';
        int best[9]={0}, ways[9]={0};
        for (int cuts=0; cuts<(1<<(n-1)); ++cuts) {
            int reels=1;
            for (int i=0; i<n-1; ++i) reels+=cuts>>i & 1;
            for (int colours=0; colours<(1<<reels); ++colours) {
                int g=0, legal=1, cost=0;
                for (int i=0; i<n; ++i) {
                    if (i && (cuts>>(i-1) & 1)) {
                        ++g;
                        if (mode && ((colours>>g ^ colours>>(g-1)) & 1)==0) legal=0;
                    }
                    cost += ((bits>>i ^ colours>>g) & 1);
                }
                if (!legal) continue;
                if (!ways[reels] || cost<best[reels]) { best[reels]=cost; ways[reels]=1; }
                else if (cost==best[reels]) ++ways[reels];
            }
        }
        for (int q=1; q<=n; ++q) {
            if (sm_price(n,q,mode)!=best[q] || (mode && sm_out.ways!=(unsigned)ways[q])) {
                printf("Check %.*s with %d reels\n",n,sm_film,q); return 0;
            }
        }
    }
    return 1;
}
int main(void) {
    int n,q,mode;
    if (scanf("%d",&n)!=1) return 1;
    if (n<0) {
        if (scanf("%d",&mode)!=1 || mode<0 || mode>1) return 1;
        if (n==-1) {
            if (sm_small(mode)) puts("Short films checked");
            return 0;
        }
        if (n!=-2) return 1;
        n=500; q=20; memset(sm_film,'R',500);
    } else {
        if (n>500 || scanf("%d%d",&q,&mode)!=2 || q<0 || q>20 || mode<0 || mode>1) return 1;
        if (n && (scanf("%500s",sm_film)!=1 || (int)strlen(sm_film)!=n)) return 1;
        for (int i=0; i<n; ++i) if (sm_film[i]!='R' && sm_film[i]!='B') return 1;
    }
    int cost=sm_price(n,q,mode);
    if (cost==-1) puts("IMPOSSIBLE");
    else if (cost>=0 && mode) printf("%d %u\n",cost,sm_out.ways);
    else if (cost>=0) printf("%d\n",cost);
    return 0;
}
