"""Small C implementations, checked against enumeration or alternate algorithms."""
from functools import lru_cache
from itertools import combinations, permutations, groupby
from math import comb, gcd, prod
from random import Random

from .programs import function
from .alg_oracles import cycle, brackets, bst, bridges, shortest, merging, neighbours, decode, trade, bottleneck


def spans(a):
    for i in range(len(a)):
        for end in range(i+1,len(a)+1):
            yield a[i:end]


def subsets(a):
    for k in range(len(a)+1):
        yield from combinations(a,k)


def tasks():
    rng = Random(20261217)
    arrays = [[4,2,2,6,-1], [], [1], [0]*7, [-1,-2,-3], [3,1,4,1,5,9],
              list(range(10)), *[rng.choices(range(-5,6),k=9) for _ in range(5)]]
    positive = [[abs(x) for x in a] for a in arrays]
    binary = [[0,1,1,0,1], [], [0], [1], [1]*6, [0]*8, [1,0]*12, [0,0,1,0,1,1,0]]
    bounds = ' Values are −100…100.'
    yield function('A101.1','Report 1 at each byte different from its immediate predecessor, else 0. '
        'The first flag is always 0.',
        'for (int i=0; i<n; ++i) out[i] = i && a[i] != a[i-1];',
        lambda a:[0]+[int(x!=y) for x,y in zip(a,a[1:])], [a for a in positive if a],
        'Start comparing only when a predecessor exists. Zero is data.',vector=True,minimum=1)

    yield function('A101.5','Compact consecutive equal runs into one value each at the front of out. '
        'Fill every remaining cell with −101.'+bounds,
        """
        int w = 0;
        for (int i=0; i<n; ++i)
            if (!i || a[i] != a[i-1]) out[w++] = a[i];
        while (w < n) out[w++] = -101;
        """,lambda a: ([k for k,_ in groupby(a)]+[-101]*len(a))[:len(a)],arrays,
        'The output cursor advances at most once per element. Keep only each run’s first item.',vector=True, scope='P')

    yield function('A102.3','For each independent append count 0…1000000 report the number of old elements '
        'copied. Start empty with capacity one and double only before an append to a full array.',
        """
        for (int i=0; i<n; ++i) {
            out[i] = 0;
            for (int cap=1; cap<a[i]; cap*=2) out[i] += cap;
        }
        """,lambda a:[(1<<max(0,x-1).bit_length())-1 for x in a],
        [[4,5,8,9],[0],[1],[2],[999999,1000000],list(range(32))],
        'Copy sizes are powers of two strictly below the final count.',vector=True,minimum=1)

    yield function('A102.4','Return each pair’s greatest common divisor by remainders. '
        'Inputs are nonnegative signed ints. Define gcd(0,0) as zero.',
        """
        for (int i=0; i<n; ++i) {
            int x=a[i], y=b[i];
            while (y) { int rem=x%y; x=y; y=rem; }
            out[i]=x;
        }
        """,lambda pairs:[gcd(x,y) for x,y in pairs],
        [[(18,24),(7,11)],[(0,0)],[(0,9)],[(8,0)],[(35,35)],[(2**31-1,6),(144,89)]],
        'The remainder is strictly smaller than a positive divisor. Common divisors survive the replacement.',
        columns='a b',vector=True,minimum=1, scope='P')

    yield function('A103.3','Each booking adds one passenger over stops [start,end) with 0 ≤ start ≤ end ≤ 64. '
        'Use endpoint differences and return peak occupancy.',
        """
        int d[65]={0}, current=0, peak=0;
        for (int i=0; i<n; ++i) { ++d[start[i]]; --d[end[i]]; }
        for (int i=0; i<64; ++i) {
            current+=d[i];
            if (current>peak) peak=current;
        }
        return peak;
        """,lambda a:max(sum(s<=t<e for s,e in a) for t in range(64)),
        [[(2,5),(4,9)],[],[(1,1)],[(0,64)]*128,[(0,2),(2,4)],[(1,4),(0,5),(3,5)]],
        'An exclusive endpoint cancels a booking before occupancy at that stop is measured.',columns='start end')

    yield function('A103.4','For each index compute the product of every other entry without division. '
        'Inputs range from −9 to 9. An empty product equals one.',
        """
        long long p=1;
        for (int i=0; i<n; ++i) { out[i]=p; p*=a[i]; }
        p=1;
        for (int i=n-1; i>=0; --i) { out[i]*=p; p*=a[i]; }
        """,lambda a:[prod(a[:i]+a[i+1:]) for i in range(len(a))],arrays+[[9]*16,[2,0,5],[-1,0,0,4]],
        'Write left products, then multiply by the right products in reverse.',vector=True,limit=16, scope='P')

    grid = list(range(16))
    yield function('A103.5','Given a 4×4 row-major grid return the sum inside rows [top,bottom) and columns '
        '[left,right). Both intervals lie in [0,4] and may be empty.'+bounds,
        """
        (void)n;
        int p[5][5]={{0}};
        for (int r=1; r<=4; ++r)
            for (int c=1; c<=4; ++c)
                p[r][c]=a[(r-1)*4+c-1]+p[r-1][c]+p[r][c-1]-p[r-1][c-1];
        return p[bottom][right]-p[top][right]-p[bottom][left]+p[top][left];
        """,lambda a,t,b,l,r:sum(a[4*i+j] for i in range(t,b) for j in range(l,r)),
        [(grid,1,3,1,4),(grid,0,4,0,4),(grid,4,4,1,3),(grid,3,4,3,4),
         ([-3]*16,0,1,0,4),(grid,0,4,2,2),(grid,0,3,0,1)],
        'Subtract both outer strips, then add the double-subtracted corner once.',
        params='top bottom left right',limit=16,minimum=16)

    pairs = [([1,2,2,3],4),([],1),([2],4),([2]*8,4),([-4,-1,0,3],-1),([0,0,1,1,1],1),
             *[(sorted(a),i-4) for i,a in enumerate(arrays)]]
    yield function('A104.1','Return 1 if two different positions of a sorted array sum to target, else 0. '
        'Target and inputs are −100…100.',
        """
        int l=0,r=n-1;
        while (l<r) {
            int sum=a[l]+a[r];
            if (sum==target) return 1;
            if (sum<target) ++l;
            else --r;
        }
        return 0;
        """,lambda a,t:int(any(x+y==t for x,y in combinations(a,2))),pairs,
        'A sum too small rules out all pairs using the current smallest value.',params='target', scope='P')

    yield function('A104.2','Count all pairs of distinct positions i<j in a sorted array summing to target. '
        'Values and target are −100…100.',
        """
        int count=0, l=0, r=n-1;
        while (l<r) {
            if (a[l]+a[r]<target) { ++l; continue; }
            if (a[l]+a[r]>target) { --r; continue; }
            if (a[l]==a[r]) return count+(r-l+1)*(r-l)/2;
            int i=l, j=r;
            while (a[l]==a[i]) ++l;
            while (a[r]==a[j]) --r;
            count+=(l-i)*(j-r);
        }
        return count;
        """,lambda a,t:sum(x+y==t for x,y in combinations(a,2)),pairs,
        'Multiply counts for distinct values and use choose-two for one shared group.',params='target')

    windows=[([4,1,2,7],2),([],1),([1],1),([8],0),([-5,-2,-7],2),([1,2,3],3),
             ([1,2],3),([4,3,2],-1),([0,2,1,3,1],3)]
    yield function('A104.3','Find the maximum sum of k consecutive entries or return −100000 for '
        'a width outside 1…n.'+bounds,
        """
        if (k<1 || k>n) return -100000;
        int sum=0;
        for (int i=0; i<k; ++i) sum+=a[i];
        int best=sum;
        for (int i=k; i<n; ++i) {
            sum+=a[i]-a[i-k];
            if (sum>best) best=sum;
        }
        return best;
        """,lambda a,k:max((sum(w) for w in spans(a) if len(w)==k),default=-100000), windows,
        'Initialize from a complete window so all-negative input still returns a valid sum.',params='k')

    yield function('A104.4','Return the longest contiguous length with sum at most budget. '
        'Costs and budget are 0…100. An empty length is allowed.',
        """
        int left=0,sum=0,best=0;
        for (int i=0; i<n; ++i) {
            sum+=a[i];
            while (sum>budget) sum-=a[left++];
            if (i-left+1>best) best=i-left+1;
        }
        return best;
        """,lambda a,k:max((len(w) for w in spans(a) if sum(w)<=k),default=0),
        [([0,4,1,1],2),([0]*7,0),([],2),([1],0),([3,4,5],7),([1,0,1,5,0,0],2)],
        'Nonnegative entries make discarding an over-budget start safe.',params='budget')

    yield function('A104.5','For a byte stream of zeros and ones find the shortest contiguous slice with '
        'at least z zeros and o ones. Quotas are 0…128. Return −1 if impossible. Allow an empty slice.',
        """
        if (!z && !o) return 0;
        int f[2]={0}, left=0, best=n+1;
        for (int r=0; r<n; ++r) {
            ++f[a[r]];
            while (f[0]>=z && f[1]>=o) {
                if (r-left+1<best) best=r-left+1;
                --f[a[left++]];
            }
        }
        return best>n ? -1 : best;
        """,lambda a,z,o:min((len(s) for s in [[]]+list(spans(a)) if s.count(0)>=z and s.count(1)>=o),default=-1),
        [(binary[0],1,2),([],0,0),([],0,1),([1]*6,1,0),([0]*4,2,0),([1,0,0,1],0,2),([1],0,1)],
        'Track multiplicities separately and shrink while both requirements remain satisfied.',params='z o')

    yield function('A105.1','Return the number of single-position right shifts of earlier keys during '
        'stable ascending insertion sort. Do not count writing back the inserted key.'+bounds,
        """
        int sorted[128], count=0;
        for (int i=0; i<n; ++i) {
            int j=i;
            while (j && sorted[j-1]>a[i]) {
                sorted[j]=sorted[j-1];
                --j; ++count;
            }
            sorted[j]=a[i];
        }
        return count;
        """,lambda a:sum(x>y for x,y in combinations(a,2)),arrays+[list(range(99,-1,-1))],
        'An earlier key shifts precisely when it forms a strict inversion with the new key.', scope='P')

    yield function('A105.5','Return the kth smallest value counting duplicates. Rank starts at 1. '
        'Return −101 if k is outside 1…n.'+bounds,
        """
        int count[201]={0};
        if (k<1 || k>n) return -101;
        for (int i=0; i<n; ++i) ++count[a[i]+100];
        for (int x=0; x<=200; ++x)
            if ((k-=count[x])<=0) return x-100;
        return -101;
        """,lambda a,k:sorted(a)[k-1] if 1<=k<=len(a) else -101,
        windows+[([2,2,1],2),([100,-100],1)],'Cumulative frequency determines the rank including ties. '
        'Compare this bounded-key solution with partition selection.',params='k',scope='P')

    yield function('A106.3','Ship parcels weighing 1…100 in order, in at most the given number of days (1…128). '
        'Return the least daily capacity permitting all parcels. No splitting. Empty cargo costs zero.',
        """
        int lo=0, hi=0;
        for (int i=0; i<n; ++i) { hi+=a[i]; if (a[i]>lo) lo=a[i]; }
        while (lo<hi) {
            int mid=lo+(hi-lo)/2, used=1, load=0;
            for (int i=0; i<n; ++i) {
                if (load+a[i]>mid) { ++used; load=0; }
                load+=a[i];
            }
            if (used<=days) hi=mid;
            else lo=mid+1;
        }
        return lo;
        """,lambda a,d:min(max([sum(a[i:j]) for i,j in zip((0,*cuts),(*cuts,len(a)))])
                             for cuts in subsets(range(1,len(a))) if len(cuts)<d),
        [([3,2,2,4,1,4],3),([],1),([8],3),([1,4,3],1),([7,2,1],3),([4]*5,2),([1,9,1],2)],
        'A capacity that works remains feasible when increased. Fill each day greedily.',params='days',minutes=25)

    yield function('A106.4','Choose k of n distinct sorted positions 0…10000 (2 ≤ k ≤ n). '
        'Return the largest possible minimum distance between chosen positions.',
        """
        int lo=0, hi=a[n-1]-a[0];
        while (lo<hi) {
            int mid=lo+(hi-lo+1)/2, last=a[0], count=1;
            for (int i=1; i<n; ++i)
                if (a[i]-last>=mid) { last=a[i]; ++count; }
            if (count>=k) lo=mid;
            else hi=mid-1;
        }
        return lo;
        """,lambda a,k:max(min(y-x for x,y in zip(s,s[1:])) for s in combinations(a,k)),
        [([1,2,4,8,9],3),([0,1],2),([2,3,8],3),([0,10000],2),([3,5,7,9],3),([4,12,13,23],2)],
        'For a proposed gap, choosing the earliest feasible next position leaves maximum room for others.',
        params='k',minimum=2,minutes=25, scope='P')

    yield function('A107.6','Return the longest contiguous length with equally many zeros and ones in '
        'a binary array. Return 0 if no nonempty candidate exists.',
        """
        int first[257], balance=128, best=0;
        for (int i=0; i<257; ++i) first[i]=-1;
        first[balance]=0;
        for (int i=0; i<n; ++i) {
            balance+=a[i] ? 1 : -1;
            if (first[balance]<0) first[balance]=i+1;
            else if (i+1-first[balance]>best) best=i+1-first[balance];
        }
        return best;
        """,lambda a:max((len(s) for s in spans(a) if sum(s)*2==len(s)),default=0),binary,
        'Keep the earliest occurrence of each prefix balance to maximize the distance to a later match.')

    yield function('A108.3','Follow next indices from node 0. Each a[i] is −1 for null or a node '
        'in 0…n−1. Return the cycle entry, or −1 for an empty or terminating list. Aim for constant space.',
        """
        if (!n) return -1;
        int slow=0, fast=0;
        do {
            if (fast<0 || a[fast]<0) return -1;
            slow=a[slow]; fast=a[a[fast]];
        } while (slow!=fast);
        for (slow=0; slow!=fast; slow=a[slow]) fast=a[fast];
        return slow;
        """,cycle,[[1,2,3,1],[],[-1],[0],[1,2,-1],[2,1,3,2],[1,0],[1,2,3,3]],
        'After the two speeds meet, restart one pointer at the head and move both one step at a time.',minutes=20, scope='P')

    yield function('A109.1','Tokens 1 and 2 open two bracket types. −1 and −2 close the matching type. '
        'Return the first mismatched closing index, n for leftover openers, or −1 for a balanced stream.',
        """
        int stack[128], top=0;
        for (int i=0; i<n; ++i) {
            if (a[i]>0) stack[top++]=a[i];
            else if (!top || stack[--top]!=-a[i]) return i;
        }
        return top ? n : -1;
        """,brackets,[[1,2,-1],[],[1],[2,1,-1,-2],[-1],[1,-1,-2],[1,2,-2],[2,-2]*64],
        'A close must match the latest still-open type. Remaining openers are known only at end of input.')

    yield function('A109.5','Report the maximum of the last k entries after each input. Before k entries '
        'are available report −101. Use 1 ≤ k ≤ n.'+bounds,
        """
        int q[128], front=0, end=0;
        for (int i=0; i<n; ++i) {
            if (front<end && q[front]<=i-k) ++front;
            while (front<end && a[q[end-1]]<=a[i]) --end;
            q[end++]=i;
            out[i]=i+1<k ? -101 : a[q[front]];
        }
        """,lambda a,k:[max(a[i+1-k:i+1]) if i+1>=k else -101 for i in range(len(a))],
        [([8,3,1,6],2),([1],1),([1,3,2],3),([4,4,3],2),([-8,-2,-5],1),([1,7,3,2,1],3)],
        'Expire old indices at the front. Remove smaller or equal values from the back before appending.',
        params='k',minimum=1,vector=True,minutes=25, scope='P')

    yield function('A109.6','Return the maximum area under adjacent histogram bars of unit width and '
        'heights 0…100. Empty area is zero.',
        """
        int stack[128], top=0, best=0;
        for (int i=0; i<=n; ++i) {
            while (top && (i==n || a[stack[top-1]]>=a[i])) {
                int h=a[stack[--top]];
                int area=h*(i-(top ? stack[top-1]+1 : 0));
                if (area>best) best=area;
            }
            if (i<n) stack[top++]=i;
        }
        return best;
        """,lambda a:max((len(w)*min(w) for w in spans(a)),default=0),
        positive+[[2,1,5,6,2,3],[5]*8],'After popping a height, the previous smaller bar bounds its left extent. '
        'Flush the stack at the end.',minutes=25)

    yield function('A110.4','For every nonempty prefix report its lower median, the element at '
        'zero-based sorted index (length−1)/2 rounded down.'+bounds,
        """
        int f[201]={0};
        for (int i=0; i<n; ++i) {
            ++f[a[i]+100];
            int rank=i/2;
            for (int x=0; x<=200; ++x)
                if ((rank-=f[x])<0) { out[i]=x-100; break; }
        }
        """,lambda a:[sorted(a[:i+1])[i//2] for i in range(len(a))],arrays,
        'A bounded frequency table can select a rank. For general keys compare with a two-heap design.',
        vector=True,scope='P')

    yield function('A111.3','Count distinct permutations of a multiset of n digits 0…9, '
        'including leading zeros. The empty input has one permutation.',
        """
        long long ways=1;
        int freq[10]={0};
        for (int i=0; i<n; ++i) {
            ++freq[a[i]];
            ways=ways*(i+1)/freq[a[i]];
        }
        return ways;
        """,lambda a:len(set(permutations(a))), [[1,1,2],[],[0],[1]*7,[1,2,1,2],list(range(7)),[0,0,1,3,4]],
        'Each insertion has length possible positions divided by the new multiplicity of the digit.',
        limit=10,scope='P')

    yield function('A112.2','The array stores a complete binary tree in breadth-first order. Return 1 '
        'for a strict binary search tree, 0 otherwise. An empty tree is valid.'+bounds,
        'return valid(a,n,0,-101,101);',bst,
        [[8,4,12,2,9],[],[5],[1,1],[8,4,12,2,7,9,15],[8,4,10,3,5,7],[-50,-100,100]],
        'Each branch inherits every ancestor constraint, including a bound its parent did not impose.',
        helpers="""
        static int valid(const int a[],int n,int i,int low,int high) {
            if (i>=n) return 1;
            return low<a[i] && a[i]<high
                && valid(a,n,2*i+1,low,a[i]) && valid(a,n,2*i+2,a[i],high);
        }
        """)

    yield function('A113.3','A row of stations uses 1 for depots and 0 for ordinary stations. '
        'Adjacent stations are one hop apart. Report each station’s distance to its closest depot, '
        'or −1 if no depot exists.',
        """
        int q[128], end=0;
        for (int i=0; i<n; ++i) {
            out[i]=a[i] ? 0 : -1;
            if (a[i]) q[end++]=i;
        }
        for (int h=0; h<end; ++h) {
            int u=q[h];
            for (int v=u-1; v<=u+1; v+=2)
                if (v>=0 && v<n && out[v]<0) {
                    out[v]=out[u]+1;
                    q[end++]=v;
                }
        }
        """,lambda a:[min((abs(i-j) for j,x in enumerate(a) if x), default=-1) for i in range(len(a))],
        binary+[[0,1,0,0,0,1,0],[1]+[0]*127],
        'Seed the queue with every depot at distance zero before expanding.',vector=True,minutes=20)

    yield function('A114.3','Count bridges in an undirected graph with v vertices (1…16, numbered '
        'from zero). Removing a bridge increases the component count. Parallel edges and loops are legal.',
        """
        (void)v;
        int count=0;
        for (int skip=0; skip<n; ++skip) {
            int seen[16]={0}, change=1;
            seen[x[skip]]=1;
            while (change) {
                change=0;
                for (int i=0; i<n; ++i)
                    if (i!=skip && seen[x[i]]!=seen[y[i]]) {
                        seen[x[i]]=seen[y[i]]=1; change=1;
                    }
            }
            count+=!seen[y[skip]];
        }
        return count;
        """,bridges,[([(0,1),(1,2),(2,0),(2,3)],4),([],3),([(1,0)]*2,2),
                     ([(0,0)],1),([(0,1),(2,3)],4),([(i,i+1) for i in range(15)],16)],
        'Remove exactly one edge by ID. Its endpoints disconnect precisely when it was a bridge.',
        params='v',columns='x y',minutes=25)

    yield function('A115.1','Directed links cost 0 or 1. Return minimum cost from vertex 0 to v−1 '
        'or −1 if unreachable. Vertices are 0…v−1 and 1 ≤ v ≤ 16.',
        """
        int d[16]={0};
        for (int i=1; i<v; ++i) d[i]=100;
        for (int k=1; k<v; ++k)
            for (int i=0; i<n; ++i)
                if (d[x[i]]+cost[i]<d[y[i]]) d[y[i]]=d[x[i]]+cost[i];
        return d[v-1]==100 ? -1 : d[v-1];
        """,shortest,[([(0,2,1),(0,1,0),(1,2,0)],3),([],1),([],2),([(1,0,0)],2),([(0,1,1)],2),
                      ([(0,1,1),(1,0,0),(1,2,1)],3),([(2,3,1),(1,2,0),(0,1,1)],4)],
        'Relaxing paths of up to v−1 edges gives a simple reference. Compare with the deque solution from the lecture.',
        params='v',columns='x y cost',scope='P',minutes=25)

    yield function('A116.4','Merging two files costs their combined weight. The merged file keeps that '
        'weight. Minimise total cost until at most one remains. Weights are 0…1000.',
        """
        int b[128], cost=0;
        for (int i=0; i<n; ++i) b[i]=a[i];
        while (n>1) {
            for (int i=0; i<2; ++i)
                for (int j=i+1; j<n; ++j)
                    if (b[j]<b[i]) { int tmp=b[i]; b[i]=b[j]; b[j]=tmp; }
            b[0]+=b[1];
            cost+=b[0];
            b[1]=b[--n];
        }
        return cost;
        """,merging,[[1,2,3,4],[],[9],[3,3,3],[0,0,7],[2,9,1,1,4],[1,1,1,1,1,1]],
        'Merging the lightest two first minimizes the cost paid at the greatest depth.')

    yield function('A117.3','Each input is A (1), B (0) or a chunk boundary (−1). Count overlapping '
        'occurrences of ABA in the concatenated stream, including those crossing boundaries.',
        """
        int state=0,count=0;
        for (int i=0; i<n; ++i) {
            if (a[i]<0) continue;
            if (a[i]) { count+=state==2; state=1; }
            else state=state==1 ? 2 : 0;
        }
        return count;
        """,lambda a:(lambda s:sum(s[i:i+3]==[1,0,1] for i in range(len(s))))([x for x in a if x>=0]),
        [[1,0,-1,1,0,1],[],[1,0],[1,1,0,1],[1,0,0,1],[-1,1,-1,0,-1,1,-1],[1,0]*20+[1]],
        'A completed ABA leaves the final A as the first byte of another potential match.')

    yield function('A117.4','For each offset report the longest prefix length matching the suffix '
        'starting there, stopping at the first mismatch. Set out[0]=n.'+bounds,
        """
        int left=0, end=0;
        out[0]=n;
        for (int i=1; i<n; ++i) {
            int z=0;
            if (i<end) z=out[i-left]<end-i ? (int)out[i-left] : end-i;
            while (i+z<n && a[z]==a[i+z]) ++z;
            out[i]=z;
            if (i+z>end) { left=i; end=i+z; }
        }
        """,lambda a:[next((j for j in range(len(a)-i) if a[j]!=a[i+j]),len(a)-i) for i in range(len(a))],
        [a for a in binary+[[2,1,2,1,2,3]] if a],
        'Reuse matches only inside the known interval, then extend at its right edge.',minimum=1,vector=True,minutes=30)

    yield function('A118.1','Compress signed coordinates to consecutive zero-based ranks, preserving order and ties.',
        """
        for (int i=0; i<n; ++i) {
            int rank=0;
            for (int j=0; j<n; ++j) if (a[j]<a[i]) {
                int k=0;
                while (k<j && a[k]!=a[j]) ++k;
                rank+=k==j;
            }
            out[i]=rank;
        }
        """,lambda a:[sorted(set(a)).index(x) for x in a], arrays+[[-2**31,2**31-1,0,0]],
        'Rank equals the number of distinct smaller values. Sorting unique keys is faster on larger inputs.',vector=True)

    yield function('A118.6','Each index holds 0…100 copies. Return the index of the kth item when '
        'scanning from the left. Rank k starts at one. Return −1 for an invalid rank.',
        """
        if (k<=0) return -1;
        for (int i=0; i<n; ++i)
            if ((k-=a[i])<=0) return i;
        return -1;
        """,lambda a,k:next((i for i in range(len(a)) if sum(a[:i])<k<=sum(a[:i+1])),-1),
        [([0,2,0,5],3),([],1),([5],0),([1,0],2),([1,2,3],6),([0,1,3],1)],
        'Find the first cumulative total reaching the positive target.',params='k')

    yield function('A119.4','For each target 0…60, count ordered step sequences with jumps of 1 or 3 from 0. '
        'Count one empty sequence.',
        """
        long long d[61]={1};
        for (int i=1; i<=60; ++i) d[i]=d[i-1]+(i>=3 ? d[i-3] : 0);
        for (int i=0; i<n; ++i) out[i]=d[a[i]];
        """,lambda a:[sum(comb(x-2*j,j) for j in range(x//3+1)) for x in a],
        [[2,3,4],[0],[1],[60],[7,0,7],list(range(61))],
        'The last jump comes from one or three positions earlier. Initialize the empty route before iterating.',
        minimum=1,vector=True)

    for circular in (False,True):
        yield function('A120.2' if circular else 'A120.1','Select nonadjacent entries to maximize their sum. '
            'The empty choice is allowed.'+(' Ends are adjacent for n>1.' if circular else '')+bounds,
            """
            if (n<=1) return n && a[0]>0 ? a[0] : 0;
            int x=best(a,n-1), y=best(a+1,n-1);
            return x>y ? x : y;
            """ if circular else 'return best(a,n);',
            lambda a:neighbours(a,circular),arrays+[[8,1,8],[4,6],[5]],
            'Maintain best scores for the preceding two prefixes.'+
            (' On a circle at least one endpoint is absent.' if circular else ''),helpers="""
            static int best(const int a[],int n) {
                int prev=0, current=0;
                for (int i=0; i<n; ++i) {
                    int take=prev+a[i];
                    prev=current;
                    if (take>current) current=take;
                }
                return current;
            }
            """)

    yield function('A120.3','Count parses of a digit sequence into codes 1…26 without leading zeros. '
        'The empty sequence has one parse.',
        """
        long long d[61]={1};
        for (int i=1; i<=n; ++i) {
            if (a[i-1]) d[i]=d[i-1];
            if (i>=2 && a[i-2] && 10*a[i-2]+a[i-1]<=26) d[i]+=d[i-2];
        }
        return d[n];
        """,decode,[[1,2,1],[],[0],[0,1],[1,0],[2,6],[2,7],[1,0,0],[1]*10],
        'A zero needs a valid preceding tens digit. Only disjoint last-code choices contribute.',limit=60)

    yield function('A120.5','Given daily prices 0…100, maximise realised gain. Start empty, hold at most '
        'one share, take at most one action daily and rest the day after a sale. End empty.',
        """
        int free_cash=0, held=-1000, sold=-1000;
        for (int i=0; i<n; ++i) {
            int sell=held+a[i], buy=free_cash-a[i];
            if (sold>free_cash) free_cash=sold;
            if (buy>held) held=buy;
            sold=sell;
        }
        return free_cash>sold ? free_cash : sold;
        """,trade,positive+[[1,2,3,0,2],[9,0,7,1,8]],
        'Compute purchases from yesterday’s free balance before releasing yesterday’s sale.',minutes=25)

    for repeat in (False,True):
        yield function('A121.3' if repeat else 'A121.1','Can positive weights 1…100 make exactly target '
            '(0…100)? Return 1 for yes or 0 for no. '+('Use any weight repeatedly.' if repeat else 'Use each index at most once.'),
            """
            int possible[101]={1};
            for (int i=0; i<n; ++i)
                for (int x=LOOP)
                    if (possible[x-a[i]]) possible[x]=1;
            return possible[target];
            """.replace('LOOP','a[i]; x<=target; ++x' if repeat else 'target; x>=a[i]; --x'),
            lambda a,k: int(unlimited(tuple(a),k) if repeat else any(sum(s)==k for s in subsets(a))),
            [([2,3],7),([],0),([],9),([4],8),([5,7],12),([8,6],5),([1],100),([3,3,4],6)],
            'Increasing capacities allow the current item to contribute repeatedly. Descending capacities restrict it to one use.',params='target')

    yield function('A122.1','A rectangular grid has width w dividing n, 1 ≤ w ≤ n. A one blocks a '
        'cell and a zero permits entry. Count routes from first to last cell going right or down only.',
        """
        long long d[64]={1};
        for (int i=0; i<n; ++i) {
            int x=i%w;
            if (a[i]) d[x]=0;
            else if (x) d[x]+=d[x-1];
        }
        return d[w-1];
        """,grid_paths,[([0,0,0,0,1,0,0,0,0],3),([0],1),([1],1),([1,0,0,0],2),([0,1],1),
                       ([0]*64,8),([0,1,0],3),([0,0,0,0,1,0],2)],
        'A blocked cell clears its count. Other cells combine incoming paths from above and left.',
        params='w',minimum=1,limit=64,minutes=20)

    yield function('A122.3','Split at k (0…n). Return the length of a longest common subsequence '
        'of the left and right parts.'+bounds,
        """
        int d[129][129]={{0}};
        for (int i=1; i<=k; ++i)
            for (int j=1; j<=n-k; ++j)
                d[i][j]=a[i-1]==a[k+j-1] ? 1+d[i-1][j-1]
                    : (d[i-1][j]>d[i][j-1] ? d[i-1][j] : d[i][j-1]);
        return d[k][n-k];
        """,lambda a,k:max(map(len,set(subsets(a[:k]))&set(subsets(a[k:])))),
        [([1,2,3,1,3],3),([],0),([1],1),([1,2],1),([1]*7,3),([2,1,2,1,2,1],3),([1,2,3,3,2,1],3)],
        'A matching final symbol extends the diagonal. Otherwise one last symbol can be skipped.',params='k',minutes=25, scope='P')



    yield function('A123.1','Report the longest strictly increasing subsequence length ending at '
        'each index.'+bounds,
        """
        for (int i=0; i<n; ++i) {
            out[i]=1;
            for (int j=0; j<i; ++j)
                if (a[j]<a[i] && out[j]>=out[i]) out[i]=out[j]+1;
        }
        """,lambda a:[max(len(s)+1 for s in subsets(a[:i]) if increasing(s+(x,))) for i,x in enumerate(a)],
        arrays,'Extend only a smaller predecessor, taking the best length over all such choices.',vector=True, scope='P')

    yield function('A123.6','Return the longest subsequence strictly increasing then strictly decreasing. '
        'Either side of the peak may be empty. An empty array scores zero.'+bounds,
        """
        int up[128], down[128], best=0;
        for (int i=0; i<n; ++i) {
            up[i]=1;
            for (int j=0; j<i; ++j)
                if (a[j]<a[i] && up[j]>=up[i]) up[i]=up[j]+1;
        }
        for (int i=n-1; i>=0; --i) {
            down[i]=1;
            for (int j=i+1; j<n; ++j)
                if (a[j]<a[i] && down[j]>=down[i]) down[i]=down[j]+1;
            int length=up[i]+down[i]-1;
            if (length>best) best=length;
        }
        return best;
        """,lambda a:max((len(s) for s in subsets(a) if any(increasing(s[:i+1]) and increasing(s[i:][::-1])
                                                 for i in range(len(s)))),default=0),
        arrays,'Compute a rising prefix and a falling suffix at each peak, then subtract the duplicated peak.',minutes=25)

    yield function('A124.2','Matrix i has dimensions a[i] × a[i+1]. Return the fewest scalar multiplications '
        'over all parenthesisations preserving order. Dimensions are 1…100. Fewer than two matrices cost zero.',
        """
        int best[32][32]={{0}};
        for (int len=2; len<n; ++len)
            for (int l=0; l+len<n; ++l) {
                int r=l+len;
                best[l][r]=INT_MAX;
                for (int m=l+1; m<r; ++m) {
                    int cost=best[l][m]+best[m][r]+a[l]*a[m]*a[r];
                    if (cost<best[l][r]) best[l][r]=cost;
                }
            }
        return n ? best[0][n-1] : 0;
        """,chain_cost,[[10,30,5,60],[],[3],[1,5],[5,2,7],[3,5,2,8,6],[100]*7],
        'Each final split has two independent subchains and one multiplication with known outer dimensions.',
        limit=32,minutes=30)

    yield function('A124.5','Return the minimum number of single-symbol insertions required to make '
        'the sequence a palindrome.'+bounds,
        """
        int cost[128][128]={{0}};
        for (int width=2; width<=n; ++width)
            for (int l=0; l+width<=n; ++l) {
                int r=l+width-1;
                int x=cost[l+1][r], y=cost[l][r-1];
                cost[l][r]=a[l]==a[r] ? cost[l+1][r-1] : 1+(x<y ? x : y);
            }
        return n ? cost[0][n-1] : 0;
        """,lambda a:len(a)-max(len(s) for s in subsets(a) if s==s[::-1]),arrays+[[1,2,1]],
        'Equal endpoints pair for free. Otherwise add a mate to one end and solve the shorter interval.',minutes=25, scope='P')

    yield function('A124.6','Two optimal players alternate taking either endpoint until empty. '
        'Return the first player’s total minus the second’s. All moves are compulsory.'+bounds,
        """
        int d[128]={0};
        for (int l=n-1; l>=0; --l) {
            d[l]=a[l];
            for (int r=l+1; r<n; ++r) {
                int x=a[l]-d[r], y=a[r]-d[r-1];
                d[r]=x>y ? x : y;
            }
        }
        return n ? d[n-1] : 0;
        """,game,arrays+[[8,15,3,7]],
        'Subtract the opponent’s best remaining difference from each available endpoint.',minutes=25)

    yield function('A125.1','Return maximum weight from 0 to vertex v−1, or −100000 if unreachable. '
        'Each directed edge has 0 ≤ x < y < v ≤ 16, weight −100…100, v ≥ 1. Edges are unsorted.',
        """
        int d[16]={0};
        for (int i=1; i<v; ++i) d[i]=-100000;
        for (int u=0; u<v; ++u) {
            if (d[u]==-100000) continue;
            for (int i=0; i<n; ++i)
                if (x[i]==u && d[u]+w[i]>d[y[i]]) d[y[i]]=d[u]+w[i];
        }
        return d[v-1];
        """,longest,[([(0,2,1),(1,2,5),(0,1,2)],3),([],1),([],2),([(1,2,99)],3),
                    ([(0,1,-3),(1,2,-4)],3),([(0,1,1),(0,1,4)],2)],
        'The numeric IDs are topologically ordered. Only propagate scores from reachable vertices.',
        params='v',columns='x y w',minutes=20, scope='P')

    yield function('A126.5','For each width 0…40 return how many ways dominoes can tile a 2-by-width '
        'board. Horizontal and vertical orientations are allowed. The empty tiling counts once.',
        """
        long long ways[41]={1,1};
        for (int i=2; i<=40; ++i) ways[i]=ways[i-1]+ways[i-2];
        for (int i=0; i<n; ++i) out[i]=ways[a[i]];
        """,lambda a:[tilings(w) for w in a],[[2,3,4],[0],[1],[7,9],[12],list(range(10))],
        'A completed left edge has one vertical tile or two horizontal tiles. Wider boards need more frontier states.',
        minimum=1,vector=True,scope='P')

    yield function('A127.3','For each upper bound 0…1000000 count integers from zero through that bound '
        'divisible by k whose decimal digit sum is also divisible by k (1…9). Include zero.',
        """
        int prefix[1000001];
        int max=0;
        for (int i=0; i<n; ++i) if (a[i]>max) max=a[i];
        prefix[0]=1;
        for (int x=1; x<=max; ++x) {
            int sum=0;
            for (int t=x; t; t/=10) sum+=t%10;
            prefix[x]=prefix[x-1]+(x%k==0 && sum%k==0);
        }
        for (int i=0; i<n; ++i) out[i]=prefix[a[i]];
        """,lambda a,k:[sum(sum(map(int,str(y)))%k==0 for y in range(0,x+1,k)) for x in a],
        [([10,24],2),([0],7),([999],9),([25,5],1),([99,100,132],4),([77,103,502],7)],
        'A prefix count is an oracle at small bounds. In digit DP update both numeric and digit-sum remainders.',
        params='k',vector=True,minimum=1,minutes=25,scope='P')

    signed=[([5,-4,3],4),([],1),([-5],1),([1,1,1],4),([4,-3,2],3),([2,-1,2],3),
            ([3,-4,4,1],5),([7,-3,2,1],4)]
    yield function('A128.1','Return the longest contiguous length with sum at most k (1…100), '
        'or 0 if none. Signed entries make a sliding-window shortcut unsafe.'+bounds,
        """
        int best=0;
        for (int l=0; l<n; ++l) {
            int sum=0;
            for (int r=l; r<n; ++r) {
                sum+=a[r];
                if (sum<=k && r-l+1>best) best=r-l+1;
            }
        }
        return best;
        """,lambda a,k:max((len(s) for s in spans(a) if sum(s)<=k),default=0),signed,
        'A later negative can restore affordability. This small-input reference checks all starts. '
        'For large inputs keep prefix sums and query the earliest qualifying predecessor.',params='k',scope='P')

    yield function('A128.2','Return the shortest nonempty contiguous length with sum at least k (1…100) '
        'or −1 if none. Aim for linear time.'+bounds,
        """
        int q[129], head=0, end=0, p[129]={0}, best=n+1;
        for (int i=0; i<=n; ++i) {
            if (i) p[i]=p[i-1]+a[i-1];
            while (head<end && p[i]-p[q[head]]>=k) {
                int len=i-q[head++];
                if (len<best) best=len;
            }
            while (head<end && p[q[end-1]]>=p[i]) --end;
            q[end++]=i;
        }
        return best<=n ? best : -1;
        """,lambda a,k:min((len(s) for s in spans(a) if sum(s)>=k),default=-1),signed,
        'A newer lower prefix dominates an older larger one. Pop qualifying starts after recording their lengths.',
        params='k',minutes=30, scope='P')

    yield function('A129.2','Assign each of side workers a different job. Times 0…1000 fill a square '
        'matrix row by row (n = side², 1 ≤ side ≤ 8). Minimise the maximum assigned time.',
        """
        (void)n;
        int best[256]={0};
        for (int m=1; m<(1<<side); ++m) {
            int row=-1;
            for (int x=m; x; x&=x-1) ++row;
            best[m]=INT_MAX;
            for (int j=0; j<side; ++j) if (m & (1<<j)) {
                int old=best[m^(1<<j)], now=a[row*side+j];
                int value=old>now ? old : now;
                if (value<best[m]) best[m]=value;
            }
        }
        return best[(1<<side)-1];
        """,bottleneck,[([0,5,5,8],2),([7],1),([0]*4,2),([1,8,9,2],2),
                       (list(range(9)),3),([9,1,5,2,6,1,8,9,7],3),([3]*36,6)],
        'A job subset fixes the next worker. Update the worst time with max and compare assignments using min.',
        params='side',minimum=1,limit=64,minutes=35)


def longest(edges,v):
    def visit(u):
        if u==v-1:
            yield 0
        for a,b,w in edges:
            if a==u:
                for suffix in visit(b):
                    yield w+suffix
    return max(visit(0),default=-100000)


@lru_cache(None)
def unlimited(a,k):
    return k==0 or any(x<=k and unlimited(a,k-x) for x in a)


def grid_paths(a,w):
    @lru_cache(None)
    def visit(i):
        if i>=len(a) or a[i]:
            return 0
        if i==len(a)-1:
            return 1
        return visit(i+w)+(visit(i+1) if (i+1)%w else 0)
    return visit(0)


def chain_cost(a):
    if len(a)<3:
        return 0
    return min(a[i-1]*a[i]*a[i+1]+chain_cost(a[:i]+a[i+1:]) for i in range(1,len(a)-1))


def game(a):
    return max(a[0]-game(a[1:]),a[-1]-game(a[:-1])) if a else 0


def increasing(a):
    return all(x<y for x,y in zip(a,a[1:]))


def tilings(w):
    @lru_cache(None)
    def fill(used):
        if len(used)==2*w:
            return 1
        i=next(x for x in range(2*w) if x not in used)
        return sum(fill(used|{i,j}) for j in [i+w,i+1] if j<2*w and j not in used
                   and (j==i+w or j//w==i//w))
    if w==1:
        return 1
    return fill(frozenset())
