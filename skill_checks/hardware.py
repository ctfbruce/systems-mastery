"""Deterministic models for architecture, concurrency and latency exercises."""
from statistics import median
import struct

from .programs import function


def tasks():
    yield function('H101.7',
        'For a stream of bits, emit 1 at every position ending an occurrence of 101, '
        'otherwise 0. Permit overlaps. No earlier input exists.',
        """
        unsigned history=0;
        for(int i=0;i<n;++i){
            history=(2*history+a[i])&7u;
            out[i]=history==5;
        }
        """,lambda a:[int(a[i-2:i+1]==[1,0,1]) for i in range(len(a))],
        [[1,0,1,0,1],[1],[0,1],[0,1,0,1,1,0,1],[1]*20,[1,0]*64],
        'Retain the suffix after a match. Its last one can begin another occurrence.',
        vector=True,minimum=1)
    yield function('H103.1',
        'Encode each row as an unsigned 16-bit teaching instruction. From most significant '
        'to least significant use op (4 bits), rd (3), rs (3) and imm (6 unsigned). '
        'Report its decimal value, or −1 if any field does not fit.',
        """
        for(int i=0;i<n;++i){
            if((unsigned)op[i]>=16 || (unsigned)rd[i]>=8 ||
               (unsigned)rs[i]>=8 || (unsigned)imm[i]>=64) out[i]=-1;
            else out[i]=(op[i]<<12)+(rd[i]<<9)+(rs[i]<<6)+imm[i];
        }
        """,lambda a:[((o*8+d)*8+s)*64+k if all(0<=x<b for x,b in zip((o,d,s,k),(16,8,8,64))) else -1
                      for o,d,s,k in a],
        [[(2,3,1,4)],[(15,7,7,63),(0,0,0,0)],[(16,0,0,0),(0,8,0,0),(0,0,8,0),(0,0,0,64)],
         [(-1,0,0,0),(0,-1,0,0),(0,0,-1,0),(0,0,0,-1)],
         [(i,i%8,7-i%8,3*i) for i in range(16)],[(0,0,1,0),(0,1,0,0)]],
        'Check each unsigned field independently before shifting. Round-trip testing also requires a decoder.',
        columns='op rd rs imm',minimum=1,vector=True,scope='P')
    yield function('H105.5',
        'An odd number of paired trials gives times first and second in µs (1…1000000). '
        'The baseline runs first at even indices and second at odd indices. Return the median '
        'of the paired differences baseline minus candidate.',
        """
        int d[127];
        for(int i=0;i<n;++i){
            int x=(i%2 ? -1:1)*(first[i]-second[i]),j=i;
            while(j>0 && d[j-1]>x){d[j]=d[j-1]; --j;}
            d[j]=x;
        }
        return d[n/2];
        """,lambda a:median((x-y)*(-1)**i for i,(x,y) in enumerate(a)),
        [[(20,18),(10,15),(8,7)],[(1,9)],[(5,5)]*5,[(300,2),(1,2),(2,9),(5,2),(4,5)],
         [(i,10) for i in range(1,12)],[(50,15),(65,67),(3,10)]],
        'Recover the sign from the trial order before taking the median. Separate medians lose the pairing.',
        columns='first second',minimum=1,limit=127,scope='P')
    yield function('H107.5',
        'Instructions in program order have completion ticks 0…10000. At most two retire '
        'per tick in order, including on their completion tick. A ready successor may use '
        'the second slot as soon as the head retires. Report the retirement tick per instruction.',
        """
        for(int i=0;i<n;++i){
            out[i]=a[i];
            if(i && out[i]<out[i-1]) out[i]=out[i-1];
            if(i>=2 && out[i]<=out[i-2]) out[i]=out[i-2]+1;
        }
        """,retire,[[4,0,0,0,1],[0],[0,0,0],[0,1,1,1,8,3],[7,0,9,1],[1]*128],
        'Respect readiness and the previous retirement. The instruction two positions earlier cannot share this tick.',
        minimum=1,vector=True)
    yield function('H108.2',
        'Simulate a predictor with two one-bit entries initially 0. The preceding outcome '
        '(initially 0) selects the entry. Predict, replace that entry with the actual bit, '
        'then advance history. Emit the cumulative miss count for every outcome.',
        """
        int table[2]={0},last=0,miss=0;
        for(int i=0;i<n;++i){
            miss+=table[last]!=a[i];
            table[last]=a[i];
            last=a[i];
            out[i]=miss;
        }
        """,history,[[1,0,1,0],[0],[1],[1,1,0,0]*4,[1]*6,[0,1,1,1,0,1,0]*14],
        'Use the previous bit to select the counter for both the prediction and the update. Change history last.',
        minimum=1,vector=True,scope='P')
    yield function('H108.6',
        'Return the first index with value at least key in a sorted nondecreasing array, or '
        'n if absent. Write a binary lower bound using conditional selection. Only the index '
        'is graded. Check the generated instructions independently.',
        """
        int l=0,r=n;
        while(l<r){
            int m=l+(r-l)/2;
            int before=a[m]<key;
            l=before?m+1:l;
            r=before?r:m;
        }
        return l;
        """,lambda a,k:sum(x<k for x in a),
        [([0,2,2,3],2),([],3),([0],-1),([0,1,2,3],4),([3]*7,3),([0,1,1,1,2,3,3],2),
         ([-3,-2,-1,4],0),([1,3,3,3],2),(list(range(128)),96)],
        'Maintain a half-open search interval and keep equality on the upper side. A conditional expression does not guarantee branch-free machine code.',
        params='key',scope='P')
    yield function('H109.2',
        'Simulate one initially empty two-way cache set. Each nonnegative tag is an access '
        'to this set. On a miss fill an empty way or replace the least recently used tag. '
        'For every access report the cumulative misses.',
        """
        int mru=-1,lru=-1,miss=0;
        for(int i=0;i<n;++i){
            if(a[i]!=mru){
                miss+=a[i]!=lru;
                lru=mru;
                mru=a[i];
            }
            out[i]=miss;
        }
        """,lambda a:[misses(a[:i+1],2) for i in range(len(a))],
        [[1,2,1,3,2],[0],[0,0,0],[2,2,3,3,2],[4,5,6]*6,[0,1,2,2,1,3,2,1]],
        'A hit refreshes recency. An access to the older way swaps its position with the most recent way.',
        minimum=1,vector=True)
    yield function('H109.5',
        'Interpret a[i] as the next index after i. Return 1 exactly when following links '
        'from 0 visits every index once and returns to 0 after n steps. Reject out-of-range links.',
        """
        int seen[128]={0},k=0;
        for(int i=0;i<n;++i){
            if(k<0 || k>=n || seen[k]) return 0;
            seen[k]=1;
            k=a[k];
        }
        return k==0;
        """,cycle,[[2,0,1],[0],[1,0,3,2],[1,2,1],[-1],[1,2,3],[2,3,1,0],list(range(1,128))+[0]],
        'Verify the cycle before timing it. A permutation can contain more than one cycle.',
        minimum=1,scope='P')
    yield function('H110.4',
        'Count misses in an initially empty fully associative LRU TLB with 32 slots, '
        '4 KiB pages and no prefetch. Inputs are nonnegative byte addresses.',
        """
        int page[32],age[32],used=0,total=0;
        for(int i=0;i<n;++i){
            int p=a[i]/4096,j=0;
            while(j<used && page[j]!=p) ++j;
            if(j==used){
                ++total;
                if(used<32) ++used;
                else{
                    j=0;
                    for(int k=1;k<32;++k) if(age[k]<age[j]) j=k;
                }
                page[j]=p;
            }
            age[j]=i;
        }
        return total;
        """,lambda a:misses([x//4096 for x in a],32),
        [[0,4095,4096,4097],[],[0],[4096*i for i in range(32)]*2,
         [4096*i for i in range(33)]*3,[4096*i for i in range(32)]+[1,32*4096,2,4096],
         [2147483647,2147483646,0]],
        'Translate byte addresses to page numbers first. A 33-page cyclic scan displaces each soon-needed entry.')
    yield function('H112.4',
        'Treat each signed int as its uint32_t conversion. Accumulate in four independent '
        'unsigned lanes, include the scalar tail and return their combined sum modulo 2^32 '
        'as a nonnegative integer. The tests check arithmetic only.',
        """
        uint32_t lanes[4]={0};
        int i=0;
        for(;i+4<=n;i+=4)
            for(int j=0;j<4;++j) lanes[j]+=(uint32_t)a[i+j];
        uint32_t sum=lanes[0]+lanes[1]+lanes[2]+lanes[3];
        for(;i<n;++i) sum+=(uint32_t)a[i];
        return sum;
        """,lambda a:sum(a)%(1<<32),
        [[1,2,3,4,5],[],[-1],[2147483647,2147483647,2,2],[-2147483648]*3,
         [-2,18,1,2,3,-1,5],list(range(128))],
        'Unsigned addition wraps predictably. Check a separate optimized listing for actual vector instructions.',
        scope='P')
    yield from concurrent()
    yield from services()


def retire(a):
    ticks=[]
    t=0
    while len(ticks)<len(a):
        t=max(t,a[len(ticks)])
        for _ in range(2):
            if len(ticks)<len(a) and a[len(ticks)]<=t:
                ticks.append(t)
        t+=1
    return ticks


def history(a):
    last={}
    total=0
    for i,v in enumerate(a):
        prev=a[i-1] if i else 0
        total+=last.get(prev,0)!=v
        last[prev]=v
        yield total


def misses(a,capacity):
    stack=[]
    total=0
    for x in a:
        if x in stack:
            stack.remove(x)
        else:
            total+=1
        stack=[x,*stack][:capacity]
    return total


def cycle(a):
    if sorted(a)!=list(range(len(a))):
        return 0
    k=0
    for count in range(1,len(a)+1):
        k=a[k]
        if k==0:
            return int(count==len(a))
    return 0


def concurrent():
    yield function('H118.2',
        'A worker ledger lists claimed half-open chunks [begin,end) of task IDs. Return '
        '1 if all ranges lie inside [0,jobs), begin ≤ end and every task is covered once. '
        'Empty chunks are allowed. jobs is 0…128.',
        """
        int taken[128]={0};
        for(int i=0;i<n;++i){
            if(begin[i]<0 || begin[i]>end[i] || end[i]>jobs) return 0;
            for(int j=begin[i];j<end[i];++j)
                if(taken[j]++) return 0;
        }
        for(int i=0;i<jobs;++i) if(!taken[i]) return 0;
        return 1;
        """,lambda a,m:int(all(0<=b<=e<=m for b,e in a) and
                             sorted(x for b,e in a for x in range(b,e))==list(range(m))),
        [([(2,4),(0,2)],4),([],0),([],3),([(0,3),(2,4)],5),([(0,3),(4,5)],5),
         ([(0,0),(0,2),(2,2)],2),([(1,0)],0),([(-1,0)],0),([(0,129)],128)],
        'Bounds and exact per-task counts catch overlap and gaps even when the total count looks correct.',
        columns='begin end',params='jobs',scope='P')
    yield function('H118.4',
        'Reduce worker counts (0…1000000) by summing adjacent pairs and carrying an odd '
        'last value unchanged into the next level. Return the sum of every newly formed '
        'pair result across all levels, excluding carries. Empty and singleton inputs return zero.',
        """
        long long v[128],total=0;
        for(int i=0;i<n;++i) v[i]=a[i];
        while(n>1){
            for(int i=0;i+1<n;i+=2){
                v[i/2]=v[i]+v[i+1];
                total+=v[i/2];
            }
            if(n%2) v[n/2]=v[n-1];
            n=(n+1)/2;
        }
        return total;
        """,tree,[[1,2,3],[],[7],[1,2,3,4],[3,0,8,4,1],[0]*7,[1000000]*128],
        'Only pair operations create new sums. A carried final worker joins when there is a partner.',
        scope='P')
    yield function('H119.2',
        'A row with fixed endpoints starts at the given integers 0…100. Each interior cell '
        'simultaneously becomes the floor of the mean of its two old neighbors. '
        'Report the whole row after steps (0…50). Keep the old and new states separate.',
        """
        long long next[128];
        for(int i=0;i<n;++i) out[i]=a[i];
        for(int s=0;s<steps;++s){
            for(int i=1;i+1<n;++i) next[i]=(out[i-1]+out[i+1])/2;
            for(int i=1;i+1<n;++i) out[i]=next[i];
        }
        """,stencil,[([0,8,0,0],1),([4,6,8],0),([4,8],50),([0,8,0,0],2),
                    ([8,0,6,4,0,7,1],50),([7,3,0,1,6],3)],
        'Each step reads a complete old state. In-place updates let a new value leak into a later cell.',
        params='steps',vector=True,minimum=2,scope='P')
    yield function('H120.8',
        'Expect count ordered rows (0…128), IDs 0 through count−1. Payload for ID i is '
        '17*i + 3. Return the first bad zero-based position for a missing, extra, corrupt '
        'or out-of-order row. Missing suffix starts at n. Return −1 on an exact stream.',
        """
        for(int i=0;i<n;++i)
            if(i>=count || id[i]!=i || payload[i]!=17*i+3) return i;
        return n<count ? n : -1;
        """,lambda a,m:next((i for i in range(max(len(a),m)) if i>=m or i>=len(a) or a[i]!=(i,17*i+3)),-1),
        [([(0,3),(1,20)],2),([],0),([],5),([(0,3)],0),([(0,3),(1,20)],3),
         ([(0,3),(1,19)],2),([(1,20),(0,3)],2),([(0,3),(0,3)],2),([(i,17*i+3) for i in range(128)],128)],
        'Check position, payload and final length independently. This bounded checker does not stress a real queue.',
        columns='id payload',params='count',scope='P')
    yield function('H121.1',
        'Replay a serialized critical section. Four accounts start at 100 each. Rows are '
        'from and to account IDs 0…3 and nonnegative amount up to 1000. Ignore transfers '
        'with insufficient funds. For each row output the source account balance after '
        'the whole operation. A self transfer leaves the balance unchanged.',
        """
        int balance[4]={100,100,100,100};
        for(int i=0;i<n;++i){
            if(balance[src[i]]>=amount[i]){
                balance[src[i]]-=amount[i];
                balance[dst[i]]+=amount[i];
            }
            out[i]=balance[src[i]];
        }
        """,transfer, [[(0,1,60),(0,2,50),(1,0,130)],[(3,3,100)],[(0,1,100),(1,2,200)],
                    [(2,1,101)],[(3,0,0),(3,0,5)],[(0,1,70),(1,0,70),(0,3,101)]],
        'Check and update both balances as one logical action. Real locking and progress require additional tests.',
        columns='src dst amount',vector=True,minimum=1,scope='P')


def tree(a):
    if len(a)<2:
        return 0
    pairs=[x+y for x,y in zip(a[0::2],a[1::2])]
    return sum(pairs)+tree(pairs+(a[-1:] if len(a)%2 else []))


def stencil(a,steps):
    for _ in range(steps):
        a=[a[0],*((x+y)//2 for x,y in zip(a,a[2:])),a[-1]]
    return a


def transfer(a):
    accounts=[100]*4
    for s,d,x in a:
        if accounts[s]>=x:
            accounts=[v+(int(i==d)-int(i==s))*x for i,v in enumerate(accounts)]
        assert sum(accounts)==400 and min(accounts)>=0
        yield accounts[s]


def services():
    yield function('H122.3',
        'Input gives consecutive positive read sizes up to 1024 on a stream of nine-byte '
        'records. EOF follows the final read. After each read report cumulative complete '
        'records, except report −1 for the last row if EOF leaves a fragment.',
        """
        int bytes=0;
        for(int i=0;i<n;++i){
            bytes+=a[i];
            out[i]=bytes/9;
        }
        if(bytes%9) out[n-1]=-1;
        """,lambda a:[-1 if i==len(a) and sum(a)%9 else sum(a[:i])//9 for i in range(1,len(a)+1)],
        [[3,6,19,8],[8],[27],[9,1],[36,27,18],[1]*99]+[[i,9-i] for i in range(1,9)],
        'Read boundaries need not be record boundaries. At EOF even one leftover byte is an incomplete final record.',
        minimum=1,vector=True,scope='P')
    yield function('H123.6',
        'For a burst expecting IDs 0…sent−1 (sent 0…128), each row gives an in-range ID '
        'and a truncated bit. Ignore truncated datagrams when counting delivery and duplicates. '
        'Return the selected metric, 0 for missing IDs, 1 for duplicate complete deliveries '
        'beyond the first per ID, 2 for all truncated datagrams.',
        """
        int seen[128]={0},missing=sent,dup=0,trunc=0;
        for(int i=0;i<n;++i){
            if(short_packet[i]) ++trunc;
            else if(seen[id[i]]++) ++dup;
            else --missing;
        }
        return metric==0 ? missing : metric==1 ? dup : trunc;
        """,datagrams,
        [(a,n,k) for a,n in [([(2,0),(1,1),(2,0),(0,0)],4),([],0),([],5),
                             ([(1,1),(1,1),(1,0),(0,0)],2),([(0,0)]*4,1)] for k in range(3)],
        'Separate unusable packets before counting unique valid IDs. A duplicate cannot replace a gap.',
        columns='id short_packet',params='sent metric',scope='P')
    yield function('H124.8',
        'A timer queue contains (slot, generation, time). Slots 0…31 are reused. For each '
        'slot only its highest generation is live. There is one row per generation. Time −1 '
        'cancels it. Return the earliest live nonnegative expiry time over all slots, or −1 '
        'if none remain. Generations start at 1. Rows can be unordered.',
        """
        int g[32]={0},expiry[32]={0},best=-1;
        for(int i=0;i<n;++i){
            int s=slot[i];
            if(generation[i]>g[s]){
                g[s]=generation[i];
                expiry[s]=time[i];
            }
        }
        for(int s=0;s<32;++s)
            if(g[s] && expiry[s]>=0 && (best<0 || expiry[s]<best)) best=expiry[s];
        return best;
        """,timers,[[(1,1,3),(1,2,9),(2,1,6)],[],[(0,2,-1),(0,1,9)],
                     [(31,1,0)],[(3,9,12),(3,4,5)],[(5,1,7),(5,2,-1),(6,1,10)]],
        'Discard stale generations before selecting the minimum. Cancellation of the latest timer must not resurrect an old one.',
        columns='slot generation time',scope='P')
    yield function('H125.2',
        'Eight descriptors start free. Each row requests a transition for id 0…7. Action '
        '1 posts a free descriptor, 2 completes a posted one, 3 acquires a completed one, '
        '4 frees an acquired one. Report the free count after each legal action. For any '
        'other transition emit −1 and leave the state unchanged. Actions are in 1…4.',
        """
        int state[8]={0},free_count=8;
        for(int i=0;i<n;++i){
            int d=id[i],k=action[i];
            if(state[d]!=k-1){out[i]=-1; continue;}
            state[d]=k%4;
            free_count+=(k==4)-(k==1);
            out[i]=free_count;
        }
        """,descriptors,[[(0,1),(0,2),(0,3),(0,4)],[(1,2)],[(1,1),(1,1),(1,2),(1,4)],
                         [(i,1) for i in range(8)],[(7,4),(7,3),(7,1),(7,2),(7,3),(7,4),(7,1)],
                         [(0,1),(1,1),(1,2),(0,2),(0,3),(0,4)]],
        'Each live buffer has exactly one owner. A rejected transition must leave that ownership unchanged.',
        columns='id action',minimum=1,vector=True)
    yield function('H125.6',
        'Sorted packet arrival times are 0…1000000 µs. A new batch starts on its first '
        'arrival and notifies when it reaches threshold packets (1…128) or delay µs have '
        'elapsed (1…1000), whichever comes first. Include packets exactly at the deadline '
        'before the timer fires. Even the last short batch waits for its timer. Emit the '
        'notification time for each packet.',
        """
        for(int i=0;i<n;){
            int deadline=a[i]+delay,j=i;
            while(j<n && j-i<threshold && a[j]<=deadline) ++j;
            int notify=j-i==threshold ? a[j-1] : deadline;
            while(i<j) out[i++]=notify;
        }
        """,notify,[([1,3,10,11,12],3,5),([0],1,20),([8],2,9),([0,5,6,11],2,5),
                   ([2,2,2,2,2],2,3),([0,30,60],3,1),([0,1,2,9,12],3,2)],
        'The oldest pending packet starts the timer. Every packet in a batch shares its notification time.',
        params='threshold delay',minimum=1,vector=True)
    yield function('H126.4',
        'For integer latencies 0…999 µs and a histogram of fixed width bins starting at '
        'zero (width 1…100), return the lower edge of the bin containing the nearest-rank '
        'percentile pct (1…100). Rank is ceil(pct*n/100), counting from one.',
        """
        int bins[1000]={0};
        for(int i=0;i<n;++i) ++bins[a[i]/width];
        int rank=(pct*n+99)/100;
        for(int i=0;i<1000;++i){
            rank-=bins[i];
            if(rank<=0) return i*width;
        }
        return -1;
        """,lambda a,w,p:(sorted(a)[(p*len(a)-1)//100]//w)*w,
        [([2,9,10,20],10,75),([0],1,1),([999],100,100),([1,9,8,3,10],3,50),
         ([44,51,51,83],8,50),(list(range(128)),5,99),([0,0,999],1,100)],
        'Accumulate bucket counts until reaching the one-based rank. Compare the bucket against the sorted raw value.',
        params='width pct',minimum=1)
    yield function('H127.1',
        'Decode a stream of bytes (0…255) into nine-byte records. Each has little-endian '
        'sequence (4 bytes starting at 1), channel (2 bytes), kind (1 byte) and units '
        '(2 bytes). Channels 0…63 start at 0. Kind 1 adds, 2 removes. Ignore updates with '
        'unknown channel or kind or resulting balance outside 0…65535. Even a rejected '
        'record consumes its sequence. Return balance for target (0…63), or −1 on a '
        'sequence mismatch or trailing fragment.',
        """
        if(n%9) return -1;
        int balance[64]={0};
        for(int i=0;i<n;i+=9){
            uint32_t seq=0;
            for(int j=3;j>=0;--j) seq=seq*256u+(unsigned)a[i+j];
            if(seq!=(unsigned)(i/9+1)) return -1;
            int ch=a[i+4]+256*a[i+5],kind=a[i+6];
            if(ch>=64 || (kind!=1 && kind!=2)) continue;
            int units=a[i+7]+256*a[i+8];
            int next=balance[ch]+(kind==1 ? units : -units);
            if(next>=0 && next<=65535) balance[ch]=next;
        }
        return balance[target];
        """,balances,
        [(wire((1,3,1,300),(2,3,2,2)),3),([],0),([1,0,0],0),(wire((2,1,1,99)),1),
         (wire((1,63,1,65535),(2,63,1,1),(3,63,2,1)),63),
         (wire((1,64,1,50),(2,0,2,50),(3,0,1,512),(4,0,3,15)),0),
         (wire((1,257,1,100),(2,1,1,10),(3,2,1,9)),1),
         (wire((1,4,1,12),(16777218,4,1,21)),4)],
        'Assemble fields at their declared widths. Validate the stream sequence independently of each business decision.',
        params='target',minutes=25)


def datagrams(a,n,k):
    good=[x for x,t in a if not t]
    return (n-len(set(good)),len(good)-len(set(good)),len(a)-len(good))[k]


def timers(a):
    current={s:t for s,_,t in sorted(a)}
    return min((v for v in current.values() if v>=0),default=-1)


def descriptors(a):
    owners=[set(range(8)),set(),set(),set()]
    for d,k in a:
        if d not in owners[k-1]:
            yield -1
        else:
            owners[k-1].remove(d)
            owners[k%4].add(d)
            yield len(owners[0])


def notify(a,threshold,delay):
    batch=[]
    for x in a:
        if batch and x>batch[0]+delay:
            yield from [batch[0]+delay]*len(batch)
            batch=[]
        batch.append(x)
        if len(batch)==threshold:
            yield from [x]*len(batch)
            batch=[]
    if batch:
        yield from [batch[0]+delay]*len(batch)


def wire(*rows):
    return list(b''.join(struct.pack('<IHBH',*r) for r in rows))


def balances(a,target):
    if len(a)%9:
        return -1
    total=0
    for i,(seq,channel,kind,amount) in enumerate(struct.iter_unpack('<IHBH',bytes(a)),1):
        if i!=seq:
            return -1
        if channel==target:
            candidate=total+{1:amount,2:-amount}.get(kind,0)
            if 0<=candidate<=65535:
                total=candidate
    return total
