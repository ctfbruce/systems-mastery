"""Linux skills. Run file operations in the existing disposable Bash sandbox.
Use bounded models when a real experiment needs devices, privileges or timing.
"""
from catalogue import SKILLS
from .programs import function


def bash(skill, prompt, setup, solution, samples, why, *, suffix='', scope='D'):
    cases = [('Example' if not i else f'Case {i+1}', src+'\n', expected+'\n')
             for i, (src,expected) in enumerate(samples)]
    return dict(skill=skill, title=SKILLS[skill], scope=scope, kind='shell',
                type='Skill implementation', minutes=12, difficulty='Intermediate',
                prompt=prompt, starter=setup+'# Your code here\n', solution=setup+solution+'\n',
                suffix='\n'+suffix if suffix else '', examples=cases[:1], cases=cases,
                evidence={skill:['implementation']}, explain=why, privateChecks=True)


def tasks():
    yield bash('L101.5',
        'Read three exit codes (0…125). Run a three-stage Bash pipeline of subshells exiting '
        'with those codes. Print the ordinary status, the pipefail status, and then all three '
        'PIPESTATUS entries, on one line separated by spaces. Finish successfully.',
        'read -r a b c\n',
        '''set +o pipefail
(exit "$a") | (exit "$b") | (exit "$c")
plain=$?
set -o pipefail
(exit "$a") | (exit "$b") | (exit "$c")
echo "$plain" "$?" "${PIPESTATUS[@]}"''',
        [('3 0 0','0 3 3 0 0'),('0 0 0','0 0 0 0 0'),('1 7 0','0 7 1 7 0'),
         ('1 2 3','3 3 1 2 3'),('0 9 2','2 2 0 9 2'),('125 4 0','0 4 125 4 0')],
        'With pipefail the rightmost failing stage wins. Expand both status variables in the same command before another command replaces them.')
    yield bash('L102.2',
        'Each input word names a file in the prepared directory. Compare it to original. '
        'Print one line per word with 1 for the same device and inode, 0 for a different file. '
        'The copy also has identical bytes.',
        'echo data > original\nln original alias\ncp original copy\nln copy other\nread -ra files\n',
        '''for file in "${files[@]}"; do
    if [[ "$file" -ef original ]]; then echo 1; else echo 0; fi
done''',
        [('copy alias','0\n1'),('alias','1'),('copy other','0\n0'),('original alias','1\n1'),
         ('alias copy original other','1\n0\n1\n0'),('other original','0\n1')],
        'Compare device and inode together. The Bash -ef test implements this identity check.')
    yield bash('L102.3',
        'Input gives a destination directory and a relative link target. Move left/link into '
        'the destination as link. Print the stored link text on one line and the contents read '
        'through the moved link on the next. All fixture targets exist.',
        '''mkdir left right
echo L > left/data
echo R > right/data
echo root > data
read -r dest target
ln -s "$target" left/link
''', '''if [[ $dest != left ]]; then mv left/link "$dest/link"; fi
readlink "$dest/link"
cat "$dest/link"''',
        [('right data','data\nR'),('left data','data\nL'),('right ../data','../data\nroot'),
         ('right ../left/data','../left/data\nL'),('left ../right/data','../right/data\nR'),
         ('right ./data','./data\nR')],
        'The symlink stores literal text. A relative path is resolved from the directory containing the link.')
    yield bash('L102.5',
        'Read a positive hole length in bytes (up to 32768). Create a sparse file called sample '
        'with that initial hole and a final ASCII X. Print nothing. On submission the checker '
        'reports logical length, first byte and final byte in decimal, and checks for sparse allocation on larger cases.',
        'read -r hole\n', '''truncate -s "$hole" sample
printf X >>sample''',
        [(str(n),f'{n+1} 0 88') for n in (4096,1,17,8192,16384,32768)],
        'Extending with truncate leaves an unwritten region that reads as zeros. The final write raises the length by one.',
        suffix=r'''test -f sample || exit 1
size=$(stat -c %s sample)
if ((size > 16384)); then test $((512 * $(stat -c %b sample))) -lt "$size" || exit 1; fi
test "$(head -c "$((size-1))" sample | tr -d "\000" | wc -c)" -eq 0 || exit 1
first=$(od -An -tu1 -N1 sample)
last=$(tail -c 1 sample | od -An -tu1)
echo "$size" $first $last''')
    yield bash('L103.5',
        'Read an octal umask and apply it. Create a regular file named f requesting 0666 '
        'and a directory named d requesting 0777. Print nothing. On submit the checker reads '
        'their octal permissions in that order, one per line.',
        'read -r mask\n', '''umask "$mask"
: > f
mkdir d''',
        [(f'{x:04o}',f'{0o666 & ~x:o}\n{0o777 & ~x:o}') for x in (0o22,0o27,0,0o77,0o2,0o111)],
        'The creation mask clears requested permission bits. It cannot add execute permission to a regular file.',
        suffix='test -f f && test -d d || exit 1\nstat -c %a f d')
    yield bash('L104.4',
        'Read two process status lines, Uid then Gid. For each line print the filesystem, '
        'effective, real and saved IDs, in that order on one line. Preserve the order of the lines.',
        '', '''while read -r label real effective saved fs; do
    echo "$fs" "$effective" "$real" "$saved"
done''',
        [(f'Uid: {r} {e} {s} {f}\nGid: {g} {h} {j} {k}',f'{f} {e} {r} {s}\n{k} {h} {g} {j}')
         for r,e,s,f,g,h,j,k in [(5,6,7,8,1,2,3,4),(0,0,0,0,12,12,12,12),
                                  (5,3,3,5,7,7,8,8),(303,0,0,1,21,7,6,11),
                                  (900,3,2,9,12,13,15,14)]],
        'Status fields are real, effective, saved and filesystem IDs. Ordinary discretionary file checks use filesystem credentials and group membership.')
    yield from models()


def models():
    yield function('L106.5',
        'Model a pending buffer of size bytes (0…100000). Each result is a write capacity '
        '(positive, consume at most the remaining bytes), −1 for an interruption, or −2 for a '
        'permanent error. Stop at completion. Return calls used on success, −1 on permanent error '
        'or −2 if the supplied calls run out first.',
        """
        if (!size) return 0;
        for (int i=0;i<n;i++) {
            if (a[i]==-2) return -1;
            if (a[i]>0 && (size-=a[i])<=0) return i+1;
        }
        return -2;
        """, writes, [([1,-1,2,8],5),([],0),([3,-2],3),([-1,-2,3],2),([1,2],4),
                      ([-1,1,-1,3],4),([],10),([1]*128,128)],
        'Preserve the unfinished suffix on interruptions. Never issue a call after the last byte.',
        params='size',scope='P')
    yield function('L107.2',
        'The parent and child share one inherited open file description. Each row has actor '
        '(0 parent or 1 child) and bytes read (0…10000). Both have a private byte counter '
        'starting at zero. For each read report the shared offset minus that actor’s private '
        'total, measured after the read. The initial offset is zero.',
        """
        long long own[2]={0}, offset=0;
        for(int i=0;i<n;++i){
            offset+=bytes[i];
            own[actor[i]]+=bytes[i];
            out[i]=offset-own[actor[i]];
        }
        """, lambda a:[sum(v for who,v in a[:i+1] if who!=p) for i,(p,_) in enumerate(a)],
        [[(0,4),(1,2),(0,1)],[(1,0)],[(0,4)]*4,[(1,2),(0,3),(1,0)],
         [(1,5),(1,6),(0,1)],[(0,10000),(1,10000)]*64],
        'An inherited descriptor shares its current offset. Ordinary counters were copied by fork.',
        columns='actor bytes',vector=True,minimum=1)
    yield function('L108.3',
        'Simulate a nonblocking writer with an infinite backlog of fixed-width records '
        '(width 1…100). Each call accepts 0…1000 bytes, zero representing EAGAIN. '
        'Report the total number of complete records delivered after each call, preserving '
        'partial progress across stalls.',
        """
        long long sent=0;
        for(int i=0;i<n;++i) out[i]=(sent+=a[i])/width;
        """,lambda a,w:[sum(a[:i+1])//w for i in range(len(a))],
        [([3,0,2,4],4),([0,0],3),([4],4),([1000,0,1],1),([1]*100,10),([3,3,0,3],5)],
        'Advance only by accepted bytes. A record is complete only when all its bytes have crossed the boundary.',
        params='width',vector=True,minimum=1,scope='P')
    yield function('L110.6',
        'In a single rate-limit window a worker allows limit starts (1…100) including the '
        'initial start. Each event ends a run. Status 0 means success, −1 deliberate stop, '
        'and a positive status failure. Only failure triggers an immediate restart if budget '
        'remains. Count restarts launched, including one after the last event. Ignore events after stopping.',
        """
        int count=0;
        while(count<n && count+1<limit && a[count]>0) ++count;
        return count;
        """,lambda a,m:min(m-1,next((i for i,x in enumerate(a) if x<=0),len(a))),
        [([1,2,3],3),([],2),([1],1),([-1,1],3),([7,0,1],4),([7,7],8),([9]*128,100)],
        'Each failure can consume one more start. The original start already counted against the limit.',
        params='limit',scope='P')
    yield function('L114.2',
        'Decode each little-endian trace row (bytes low, high, op). Count rows where the '
        '16-bit identifier equals target (0…65535) and the operation equals 2.',
        """
        int count=0;
        for(int i=0;i<n;++i)
            if(op[i]==2 && low[i]+256*high[i]==target) ++count;
        return count;
        """,lambda a,t:sum((l,h,o)==(t%256,t//256,2) for l,h,o in a),
        [([(1,2,2),(2,1,2),(1,2,1)],513),([],1),([(0,0,2)],0),
         ([(255,255,2)]*4,65535),([(0,1,1)],256),([(43,0,2),(43,0,2)],43)],
        'Field width and byte order determine the ID. The operation filter must also match.',
        params='target',columns='low high op',scope='P')
    yield function('L114.5',
        'Each CPU reports kept events, lost events and clock ID. One event was expected per '
        'application operation. Return 1 only if all clock IDs agree, no events were lost and '
        'the sum kept equals expected. Counts are nonnegative and at most one million each.',
        """
        long long total=0;
        for(int i=0;i<n;++i){
            if(lost[i] || clock_id[i]!=clock_id[0]) return 0;
            total+=kept[i];
        }
        return total==expected;
        """,lambda a,e:int(len({c for _,_,c in a})==1 and sum(l for _,l,_ in a)==0 and sum(k for k,_,_ in a)==e),
        [([(3,0,1),(4,0,1)],7),([(1,1,1)],1),([(1,0,1),(0,0,0)],1),
         ([(0,0,2)],0),([(5,0,1)],6),([(3,0,2),(3,0,2)],5)],
        'Count agreement cannot make incompatible clocks or explicit loss disappear.',
        columns='kept lost clock_id',params='expected',minimum=1)
    yield function('L116.3',
        'Wakeups are measured as successive elapsed intervals in µs from an initial time of zero. '
        'For each wakeup report actual time minus its original periodic deadline. Each interval '
        'and period is between 1 and 1000000 µs. The first deadline is one period.',
        """
        long long error=0;
        for(int i=0;i<n;++i) out[i]=(error+=a[i]-period);
        """,lambda a,p:[sum(a[:k])-k*p for k in range(1,len(a)+1)],
        [([11,11,8],10),([1],2),([12,10,8,10],10),([5]*128,5),([9,8,7],8),([1000000]*6,1)],
        'Compute phase from the original schedule. Resetting the baseline at every wakeup hides drift.',
        params='period',minimum=1,vector=True,scope='P')
    yield function('L117.3',
        'With no current task, choose the earliest virtual deadline among eligible tasks '
        '(lag ≥ 0). Return the smallest index on ties, or −1 if none is eligible. Inputs are '
        'already in virtual time.',
        """
        int best=-1;
        for(int i=0;i<n;++i)
            if(lag[i]>=0 && (best<0 || deadline[i]<deadline[best])) best=i;
        return best;
        """,lambda a:min(((d,i) for i,(l,d) in enumerate(a) if l>=0),default=(0,-1))[1],
        [[(-1,2),(0,8),(2,5)],[],[(-1,2)],[(0,1),(4,1)],[(1,0),(2,-1)],[(1,2),(-8,1),(0,3)]],
        'Filter by eligibility before comparing deadlines. A current task and its retention policy require a separate analysis.',
        columns='lag deadline',scope='P')
    yield function('L120.1',
        'Each sorted nonoverlapping map has start, exclusive end and a permission mask '
        '(read=4, write=2, execute=1). For a sampled address return its mask, including '
        'zero for a guard mapping. Return −1 for unmapped. Addresses are nonnegative.',
        """
        for(int i=0;i<n;++i)
            if(start[i]<=addr && addr<end[i]) return mode[i];
        return -1;
        """,lambda a,p:next((m for l,r,m in a if p in range(l,r)),-1),
        [([(8,16,5),(16,48,6)],16),([],10),([(0,4,0)],2),([(0,4,4)],4),
         ([(4,7,6),(8,10,5)],7),([(1,2,4)],1),([(2,8,5)],7)],
        'An address exactly at the upper bound belongs to the next mapping or to a gap.',
        columns='start end mode',params='addr',scope='P')
    yield function('L121.1',
        'A trace row gives slot (0…63) and size (1…1000000 to allocate, zero to free). '
        'All slots begin empty. Return peak live bytes, or −1 on reused live slot, free of an '
        'empty slot or a leak at the end. Use fixed storage.',
        """
        int slots[64]={0};
        long long live=0,peak=0;
        for(int i=0;i<n;++i){
            int id=slot[i];
            if(!!size[i]==!!slots[id]) return -1;
            live+=size[i]-slots[id];
            slots[id]=size[i];
            if(live>peak) peak=live;
        }
        return live ? -1 : peak;
        """,peak,
        [[(1,6),(2,8),(1,0),(2,0)],[],[(0,0)],[(4,8)],[(1,3),(1,5),(1,0)],
         [(63,4),(63,0),(63,6),(63,0)],[(2,2),(2,0),(2,0)]],
        'Track each allocation until its matching free. Distinguish a peak from the sum of requests.',
        columns='slot size',scope='P')
    yield function('L122.2',
        'An array gives free buddy blocks at orders 0 through n−1. Return total bytes in '
        'blocks at or above cutoff. Base page bytes are page, either 4096 or 65536. Counts '
        'are 0…100000, cutoff is 0…n.',
        """
        long long total=0;
        for(int i=cutoff;i<n;++i) total+=((long long)page<<i)*a[i];
        return total;
        """,lambda a,p,k:p*sum(c*2**i for i,c in enumerate(a) if i>=k),
        [([3,2,1],4096,1),([1],65536,0),([1,2],4096,2),([0,4,0,2],4096,0),
         ([0]*19+[100000],65536,19),([0,0,0],4096,0)],
        'Each order doubles the number of pages per block. Widen the product before summing.',
        params='page cutoff',minimum=1,limit=20)
    yield function('L124.1',
        'Each distinct resident region has a size in KiB and a positive number of processes '
        'mapping the entire region once. All sharers are included. Return summed RSS minus '
        'summed exact proportional shares in KiB. Sizes are at most 1000000 and counts at most 1000.',
        """
        long long excess=0;
        for(int i=0;i<n;++i) excess+=(long long)size[i]*(copies[i]-1);
        return excess;
        """,lambda a:sum(x*y for x,y in a)-sum(x for x,_ in a),
        [[(4,2),(8,1)],[],[(3,3)],[(2048,4),(1024,2)],[(10,1)],[(1000000,1000)]*128],
        'RSS includes each full region per process. Its exact proportional shares sum to a single copy.',
        columns='size copies',scope='P')
    yield function('L126.4',
        'A device trace contains one row per completed request, with queued, issued and '
        'completed timestamps in µs (0…1000000). Return total queue wait, excluding device '
        'service time. Return −1 for any row out of order.',
        """
        long long wait=0;
        for(int i=0;i<n;++i){
            if(q[i]>issue[i] || issue[i]>done[i]) return -1;
            wait+=issue[i]-q[i];
        }
        return wait;
        """,lambda a:sum(i-q for q,i,d in a) if all(q<=i<=d for q,i,d in a) else -1,
        [[(1,4,7),(2,6,8)],[],[(4,4,4)],[(3,2,5)],[(1,4,3)],[(1,2,90),(5,7,8)]],
        'Queue wait ends at issue. Summed waits can overlap in wall time. Real traces also require matching splits and merges.',
        columns='q issue done',scope='P')
    yield function('L127.5',
        'Positive integers 1…64 submit a unique request ID, and negative values complete '
        'the corresponding ID. Return peak live count, or −1 on duplicate submission, '
        'unknown or repeated completion, limit violation or unfinished request. Limit is 1…64.',
        """
        int state[65]={0},live=0,high=0;
        for(int i=0;i<n;++i){
            int id=abs(a[i]);
            if(a[i]>0){
                if(state[id] || ++live>limit) return -1;
                state[id]=1;
                if(live>high) high=live;
            }else{
                if(state[id]!=1) return -1;
                state[id]=2;
                --live;
            }
        }
        return live ? -1 : high;
        """,admission,[([1,2,-2,3,-1,-3],2),([],1),([-1],2),([1,2,-2,-1],1),([1,-1,-1],2),
                      ([64,-64],1),([1,-1,1,-1],1),([5],2),([1,1,-1,-1],3)],
        'Keep separate never-seen, active and finished states. A finished ID cannot be submitted again.',
        params='limit',scope='P')
    yield function('L128.5',
        'Find logical block key in decoded, non-overlapping leaf extents. A positive len '
        'means initialized blocks and negative means unwritten with length abs(len). '
        'Return byte offset of the requested block (4096 bytes each), −1 for a hole, '
        '−2 for unwritten. All block indices and lengths have magnitude at most 100000000.',
        """
        for(int i=0;i<n;++i){
            int delta=key-logical[i];
            if(delta>=0 && delta<abs(len[i]))
                return len[i]<0 ? -2 : 4096LL*(physical[i]+delta);
        }
        return -1;
        """,lambda a,k:next((-2 if l<0 else 4096*(p+k-s) for s,l,p in a if s<=k<s+abs(l)),-1),
        [([(0,2,10),(4,3,40)],5),([],3),([(2,-2,10)],2),([(1,1,4)],2),
         ([(4,2,7)],3),([(0,4,10000000)],0),([(1,-3,8),(4,1,40)],4)],
        'Find the half-open logical interval first. Only an initialized extent supplies readable data at a physical offset.',
        columns='logical len physical',params='key',scope='P')
    yield function('L131.6',
        'Implement a readiness model for a queue that can close permanently. Each row '
        'has queued count (0…100), capacity (1…100) and closed flag (0 or 1). Report a mask '
        'with 1 for readable if nonempty, 2 for writable if open with space, and 4 for '
        'hangup if closed. A closed queue can still drain.',
        """
        for(int i=0;i<n;++i)
            out[i]=(queued[i]>0) + (closed[i]?4:2*(queued[i]<cap[i]));
        """, lambda a:[int(q>0)+(2 if not c and q<m else 0)+4*c for q,m,c in a],
        [[(0,3,0),(2,3,0),(3,3,0)],[(0,1,1)],[(1,1,1)],[(0,1,0)],[(4,7,1),(4,7,0)],[(1,1,0)]],
        'Recompute level readiness from all conditions. A real callback must register its waiter before testing state.',
        columns='queued cap closed',minimum=1,vector=True,scope='P')
    yield function('L134.3',
        'A sender successfully sent sequences 0…sent−1 (sent 0…128). Received values '
        'can be reordered, repeated or from unrelated bursts with out-of-range numbers. '
        'Return the number of missing distinct sequences, ignoring out-of-range values.',
        """
        int seen[128]={0},missing=sent;
        for(int i=0;i<n;++i){
            int id=a[i];
            if(id>=0 && id<sent && !seen[id]){seen[id]=1; --missing;}
        }
        return missing;
        """,lambda a,n:len(set(range(n))-set(a)),
        [([2,0,2,3],5),([],5),([3],0),([-1,1,2,8],3),([0,1,2],3),([127,127],128)],
        'Use the set of expected identifiers. Gaps alone cannot locate the point at which a packet was lost.',
        params='sent',scope='P')
    yield function('L135.6',
        'Assume a single runnable worker and independent full periods with no burst credit. '
        'Each row supplies quota, period and demand in µs (each 0…1000000). Use quota −1 '
        'for unlimited. Report unmet CPU demand in each period, also respecting one CPU.',
        """
        for(int i=0;i<n;++i){
            int cap=period[i];
            if(quota[i]>=0 && quota[i]<cap) cap=quota[i];
            out[i]=demand[i]>cap ? demand[i]-cap : 0;
        }
        """,lambda a:[d-min(d,p,p if q<0 else q) for q,p,d in a],
        [[(50,100,80),(100,100,20)],[(100,100,100)],[(-1,100,120)],[(200,100,150)],
         [(10,100,0)],[(10,100,110),(30,50,50)]],
        'Apply capacity and budget separately. The demand deficit in this model is not a measurement of kernel throttled time.',
        columns='quota period demand',vector=True,minimum=1,scope='P')


def writes(a,size):
    for i,x in enumerate(a):
        if not size:
            return i
        if x==-2:
            return -1
        size=max(0,size-max(0,x))
    return -2 if size else len(a)


def peak(rows):
    live={}
    high=0
    for k,v in rows:
        if v and k not in live:
            live[k]=v
        elif not v and k in live:
            del live[k]
        else:
            return -1
        high=max(high,sum(live.values()))
    return -1 if live else high


def admission(a,limit):
    pending=set()
    submitted=set()
    high=0
    for x in a:
        if x>0 and x not in submitted:
            submitted.add(x)
            pending.add(x)
        elif x<0 and -x in pending:
            pending.remove(-x)
        else:
            return -1
        high=max(high,len(pending))
    return -1 if pending or high>limit else high
