"""Small independent checks for worked examples. Run python3 -B check.py."""
from collections import Counter, deque
from functools import lru_cache
from itertools import combinations, permutations, product, accumulate
from pathlib import Path
from tempfile import TemporaryDirectory
import bisect, math, re, subprocess, sys

ROOT = Path(__file__).resolve().parent


def check_c(lesson, after, samples=None):
    blocks = re.findall(r'```c\n(.*?)```', (ROOT / f"A{lesson}.md").read_text(), re.S)
    assert blocks
    with TemporaryDirectory(dir=ROOT) as work:
        exe = Path(work) / "check"
        subprocess.run(["gcc", "-std=c17", "-Wall", "-Wextra", "-Werror", "-Wpedantic",
                        "-x", "c", "-", "-o", str(exe)],
                       input="\n".join(blocks) + "\n" + after, text=True, check=True)
        if samples is None:
            subprocess.run([str(exe)], timeout=4, check=True)
        else:
            for data, code, answer in samples:
                res = subprocess.run([str(exe)], input=data, capture_output=True, timeout=3)
                assert (res.returncode, res.stdout) == (code, answer)


def a119():
    def paths(n,long=3):
        pending = [([0],[])]
        while pending:
            route,jumps = pending.pop()
            if route[-1] == n:
                yield route,jumps
            for step in [1,long]:
                if route[-1]+step<=n:
                    pending.append((route+[route[-1]+step],jumps+[step]))
    assert [len(list(paths(n,4))) for n in range(9)]==[1,1,1,1,2,3,4,5,7]
    assert {tuple(j) for _,j in paths(6)}=={(3,3),(1,1,1,1,1,1),*permutations([3,1,1,1])}
    for n,want in enumerate([1,1,1,2,3,4,5,7,10,14,19]):
        assert len([1 for _,j in paths(n) if (3,3) not in zip(j,j[1:])])==want
    @lru_cache(None)
    def calls(i):
        return 1 if i<1 else 1+calls(i-1)+calls(i-3)
    assert [calls(n) for n in (6,20,40)]==[25,5489,11473921]
    price=[0,4,1,7,0,1,2]
    assert min((sum(price[i] for i in r),r) for r,j in paths(6))==(7,[0,1,4,5,6])
    checks=[]
    for n in range(10):
        routes=list(paths(n))
        for closed in product([0,1],repeat=n+1):
            good=[r for r,j in routes if all(not closed[i] for i in r)]
            checks.append('assert(routes(%d, (bool[]){%s}) == %d);'%(n,','.join(map(str,closed)),len(good)))
            for prices in ([0]*(n+1),[0]+[(7*i+3)%11 for i in range(1,n+1)]):
                cost=[None]*(n+1)
                parent=[None]*(n+1)
                if not closed[0]:
                    cost[0]=0
                for i in range(1,n+1):
                    options=[(cost[k]+prices[i],k) for k in (i-1,i-3) if k>=0 and cost[k] is not None]
                    if options and not closed[i]:
                        cost[i],parent[i]=min(options)
                assert cost[n]==min((sum(prices[i] for i in r) for r in good),default=None)
                if good:
                    route=[n]
                    while route[-1]:
                        route.append(parent[route[-1]])
                    assert route[::-1] in good and sum(prices[i] for i in route)==cost[n]
    checks.append('assert(routes(100,(bool[101]){0}) == UINT64_C(24382819596721629));')
    check_c(119,'#include <assert.h>\nint main(void) {\n'+'\n'.join(checks)+'\n}\n')

def run():
    selected = {s.lower() for s in sys.argv[1:]}
    checks = sorted((k,v) for k,v in globals().items() if re.fullmatch('a1[0-9]{2}',k))
    assert {k for k,_ in checks} == {f"a{i}" for i in range(101,131)}
    assert not selected - {k for k,v in checks}, "Unknown chapter"
    for key,check in checks:
        if not selected or key in selected:
            check()
            print(key.upper(), 'OK', flush=True)

def words(k,n):
    for i in range(n+1):
        yield from product(range(k), repeat=i)


def runs(seq, climb=False):
    best=(0,0)
    for i in range(len(seq)):
        j=i+1
        while j<len(seq) and (seq[j]>seq[j-1] if climb else seq[j]==seq[j-1]):
            j+=1
        if j-i>best[1]:
            best=i,j-i
    return best


def a101():
    count=0
    for seq in words(2,8):
        compact=list(seq)
        k=0
        for i,x in enumerate(compact):
            if not k or x!=compact[k-1]:
                compact[k]=x
                k+=1
        assert compact[:k]==[x for i,x in enumerate(seq) if not i or x!=seq[i-1]]
        for split in range(len(seq)+1):
            last,i,tail,start,long=None,0,0,0,0
            for part in [seq[:split],seq[split:]]:
                for x in part:
                    tail=tail+1 if last==x else 1
                    last=x
                    i+=1
                    if tail>long:
                        start,long=i-tail,tail
            assert (start,long)==runs(seq)
            count+=1
    assert count==4097
    assert runs([1,4,2,3,5],True)==(2,3)
    samples=[(s,0,('%d %d\n'%runs(s)).encode()) for s in
             (b'',b'\x00'*3, b'\xff'*256,b'772227',b'777\n',b'7\n\n',b'44402222',b'44401222',b'8800',b'500')]
    check_c(101,'',samples+[(b'x'*257,1,b'')])


def a102():
    def copies(size,step):
        cost=0
        for i in range(1,1026):
            if i>size:
                cost+=size
                size=step(size)
            m=(i-1)//4
            assert cost==(size-1 if step(8)==16 else 2*m*(m+1))
        return cost
    assert copies(1,lambda x:x*2)==2047
    assert copies(4,lambda x:x+4)==131584
    assert len(list(words(3,6)))==1093
    def last(seq):
        a,n=runs(seq[::-1])
        return len(seq)-n-a,n
    assert next(seq for seq in words(3,6) if last(seq)!=runs(seq))==(0,1)
    assert math.gcd(84,30)==6
    for seq in list(words(4,6))+[(0,1<<31,1,1<<31)]:
        seen=0
        for i,x in enumerate(seq):
            if seen&x:
                break
            seen|=x
        else:
            i=len(seq)
        assert i==next((j for j,y in enumerate(seq) if any(y&x for x in seq[:j])),len(seq))

def spans(n):
    return [(l,r) for l in range(n+1) for r in range(l,n+1)]


def a103():
    for seq in words(3,6):
        seq=[x-1 for x in seq]
        table=list(accumulate(seq,initial=0))
        assert all(table[r]-table[l]==sum(seq[l:r]) for l,r in spans(len(seq)))
    seq=[2,0,-3,4]
    assert [math.prod(seq[:i]+seq[i+1:]) for i in range(4)]==[0,-24,0,0]
    assert list(accumulate([4,-2,7,-1,3],initial=0))==[0,4,2,9,8,11]
    delta=[0]*6
    for l,r,x in [(1,4,3),(2,5,2),(0,2,1)]:
        delta[l]+=x
        delta[r]-=x
    assert list(accumulate(delta))==[1,4,5,5,2,0]
    rectangles=list(product(spans(2),spans(3)))
    def prefix(a):
        for row in a:
            row[:]=accumulate(row)
        for i in range(1,len(a)):
            a[i]=[a[i][j]+a[i-1][j] for j in range(len(a[i]))]
    for update in rectangles:
        g=[[0]*4 for _ in range(3)]
        tiles=[[0]*3 for _ in range(2)]
        for ((u,v),(l,r)),x in [(((0,2),(0,3)),4),(update,-6)]:
            g[u][l]+=x
            g[v][r]+=x
            g[u][r]-=x
            g[v][l]-=x
            for i in range(u,v):
                for j in range(l,r):
                    tiles[i][j]+=x
        prefix(g)
        assert g==[a+[0] for a in tiles]+[[0]*4]
        p=[[0]*4]+[[0]+a[:3] for a in g[:2]]
        prefix(p)
        for (u,v),(l,r) in rectangles:
            assert p[v][r]-p[u][r]-p[v][l]+p[u][l]==sum(sum(row[l:r]) for row in tiles[u:v])


def a104():
    assert sum(x+y==10 for x,y in combinations([1,2,2,5,5,8,8],2))==5
    def lengths(s,legal):
        return [r-l for l,r in spans(len(s)) if legal(s[l:r])]
    assert max(lengths("AAABBBAA",lambda x: max(Counter(x).values(),default=0)<=2))==4
    assert min(lengths("BXAABCA",lambda x: x.count("A")>=2 and "B" in x))==3
    assert len(lengths("01010",lambda x:x.count("1")==2))==4
    assert max(lengths([2,-1],lambda x:sum(x)<=1))==2
    def count(s,k,distinct):
        if k<0:
            return 0
        t=l=ans=0
        freq=Counter()
        for i,x in enumerate(s):
            t+=int(not freq[x]) if distinct else x
            freq[x]+=1
            while t>k:
                y=s[l]
                l+=1
                freq[y]-=1
                t-=int(not freq[y]) if distinct else y
            ans+=i-l+1
        return ans
    for s in words(3,6):
        for use_distinct in [True,False]:
            hist=Counter(len(set(s[l:r])) if use_distinct else sum(s[l:r])
                         for l,r in spans(len(s)) if r>l)
            for k in range(5):
                assert count(s,k,use_distinct)-count(s,k-1,use_distinct)==hist[k]

def a105():
    seq=[4,2,4,1,2]
    def msort(a):
        if len(a)<2:
            return a,0
        k=len(a)//2
        left,l=msort(a[:k])
        right,r=msort(a[k:])
        cost=l+r
        out=[]
        while left and right:
            if left[0][0]<=right[0][0]:
                out.append(left.pop(0))
            else:
                cost+=len(left)
                out.append(right.pop(0))
        return out+left+right,cost
    def inv(a):
        return sum(x>y for x,y in combinations(a,2))
    assert inv(seq)==6
    assert (inv(seq[:2]),inv(seq[2:]))==(1,2)
    for a in list(words(3,5))+list(permutations(range(7)))+[seq]:
        stamped=list(zip(a,range(len(a))))
        assert msort(stamped)==(sorted(stamped),inv(a))
    for s in words(3,6):
        for k,x in enumerate(sorted(s)):
            data=list(s)
            lo,hi=0,len(data)
            while lo<hi:
                a=i=lo
                b=hi
                p=data[lo]
                while i<b:
                    if data[i]<p:
                        data[i],data[a]=data[a],data[i]
                        a+=1
                        i+=1
                    elif data[i]>p:
                        b-=1
                        data[i],data[b]=data[b],data[i]
                    else:
                        i+=1
                if k<a:
                    hi=a
                elif k>=b:
                    lo=b
                else:
                    assert x==p and b-a==s.count(x)
                    break
            else:
                raise AssertionError(s)


def a106():
    def first(n,f):
        lo,hi=0,n
        calls=0
        while lo<hi:
            mid=lo+(hi-lo)//2
            calls+=1
            if f(mid):
                hi=mid
            else:
                lo=mid+1
        return lo,calls
    tests=[first(1000,lambda x:x>=k) for k in range(1001)]
    assert [x for x,_ in tests]==list(range(1001))
    assert max(n for _,n in tests)==10
    assert first(5,[False,True,False,False,True].__getitem__)[0]==4
    assert max(l for l in range(1,10) if sum(x//l for x in [9,8,5])>=5)==4
    assert max(min(b-a,c-b) for a,b,c in combinations([0,3,4,7,9],3))==4
    w=[3,2,2,4,1,4]
    assert min(max(sum(w[:a]),sum(w[a:b]),sum(w[b:]))
               for a,b in combinations(range(1,len(w)),2))==6
    def kth(a,b,k):
        m,n=len(a),len(b)
        lo,hi=max(0,k-n),min(m,k)
        while lo<=hi:
            i=(lo+hi)//2
            j=k-i
            if i and j<n and a[i-1]>b[j]:
                hi=i-1
            elif j and i<m and b[j-1]>a[i]:
                lo=i+1
            else:
                return max(a[:i]+b[:j])
    assert kth([1,5,9],[2,3,7,8],5)==7
    ordered=[s for s in words(3,4) if tuple(sorted(s))==s]
    for a in ordered:
        for b in ordered:
            assert [kth(a,b,k+1) for k in range(len(a+b))]==sorted(a+b)
        for x in range(len(a)):
            s=a[x:]+a[:x]
            lo,hi=0,len(a)-1
            while lo<hi:
                mid=(lo+hi)//2
                if s[mid]>s[hi]:
                    lo=mid+1
                elif s[mid]<s[hi]:
                    hi=mid
                else:
                    hi-=1
            assert s[lo]==min(a)


def a107():
    check_c(107, r"""
#include <assert.h>
int main(void) {
    struct entry *slots[] = {NULL};
    for (int i = 0; i < 4; ++i) {
        struct entry *node = malloc(sizeof *node);
        assert(node);
        *node = (struct entry){(uint32_t)i, 0, slots[0]};
        slots[0] = node;
    }
    assert(!erase(slots, 1, 20));
    assert(erase(slots, 1, 2));
    assert(slots[0]->next->id == 1);
    assert(!erase(slots, 1, 2));
    assert(erase(slots, 1, 0));
    assert(erase(slots, 1, 3));
    assert(erase(slots, 1, 1));
    assert(!slots[0] && !erase(slots, 1, 0));
}
""")
    for s in words(3,6):
        seq=[x-1 for x in s]
        for t in range(-2,3):
            p=cnt=best=0
            seen=Counter({0:1})
            first={0:0}
            for i,x in enumerate(seq,1):
                p+=x
                cnt+=seen[p-t]
                seen[p]+=1
                if p-t in first:
                    best=max(best,i-first[p-t])
                first.setdefault(p,i)
            good=[j-i for i,j in spans(len(seq)) if j>i and sum(seq[i:j])==t]
            assert (cnt,best)==(len(good),max(good,default=0))
    assert sum(sum([2,-2,0,2][i:j])==2 for i,j in spans(4))==4


def a108():
    for n in range(1,11):
        for entry in range(n):
            link=list(range(1,n))+[entry]
            a,b=link[0],link[link[0]]
            while a!=b:
                a,b=link[a],link[link[b]]
            b=0
            while a!=b:
                a,b=link[a],link[b]
            assert a==entry
        for l,r in spans(n):
            path=list(range(n))
            after=list(range(1,n+1))+[0]
            for _ in range(2):
                before=path[l-1] if l else n
                cur=after[before]
                stop=done=path[r] if r<n else n
                while cur!=stop:
                    after[cur],done,cur=done,cur,after[cur]
                after[before]=done
                path[l:r]=reversed(path[l:r])
                assert [after[x] for x in [n]+path]==path+[n]
            assert path==list(range(n))
    active=[]
    for key,size in [('A',3),('B',2),('C',2),('A',3),('D',4),('A',5)]:
        active=[(key,size)]+[p for p in active if p[0]!=key]
        while sum(x for k,x in active)>7:
            active.pop()
        if key=='D':
            assert active==[('D',4),('A',3)]
    assert active==[('A',5)]

def a109():
    seq=[5,3,3,6,1,4]
    assert [next((j-i for j in range(i+1,6) if seq[j]<x),0) for i,x in enumerate(seq)]==[1,3,2,1,0,0]
    assert [max(seq[i:i+3]) for i in range(4)]==[5,6,6,6]
    def hist(s):
        st=[]
        area=0
        for i,x in enumerate([*s,0]):
            while st and s[st[-1]]>x:
                j=st.pop()
                a=st[-1]+1 if st else 0
                area=max(area,s[j]*(i-a))
            st.append(i)
        return area
    assert hist([2,1,5,6,2,3])==10
    rects=[(l,r,u,v) for (l,r),(u,v) in product(spans(4),spans(3)) if l<r and u<v]
    for grid in product(range(2),repeat=12):
        ans=0
        h=[0]*4
        for i in range(3):
            h=[(x+1)*grid[i*4+j] for j,x in enumerate(h)]
            ans=max(ans,hist(h))
        assert ans==max(((r-l)*(v-u) for l,r,u,v in rects
                         if all(grid[i*4+j] for i in range(u,v) for j in range(l,r))),default=0)


def a110():
    assert sorted([6,2,9,1,8])[-3:]==[6,8,9]
    seq=[8,1,7,2,9]
    assert [sorted(seq[:i+1])[i//2] for i in range(5)]==[8,1,7,2,7]
    streams=[[(2,'a'),(7,'b'),(7,'c')],[(2,'d'),(3,'e'),(8,'f')],[(1,'g'),(7,'h')]]
    assert ''.join(c for _,_,c in sorted((t,i,c) for i,s in enumerate(streams) for t,c in s))=='gadebchf'
    intervals=[(0,3),(1,4),(3,5),(3,3),(4,6)]
    assert max(sum(l<=t<r for l,r in intervals) for t in range(7))==2
    for s in words(3,6):
        heap=list(s)
        for i in reversed(range(len(heap)//2)):
            while i<len(heap)//2:
                j=2*i+1
                if j+1<len(heap) and heap[j+1]<heap[j]:
                    j+=1
                if heap[i]<=heap[j]:
                    break
                heap[i],heap[j]=heap[j],heap[i]
                i=j
        assert all(heap[(i-1)//2]<=heap[i] for i in range(1,len(heap)))


def latin(mrv):
    grid=list("...4..1..1..4...")
    calls=0
    def visit():
        nonlocal calls
        calls+=1
        moves=[]
        for i,c in enumerate(grid):
            if c=='.':
                allowed=set('1234')-set(grid[(i//4)*4:(i//4)*4+4])-set(grid[i%4::4])
                moves.append((len(allowed) if mrv else 0,i,sorted(allowed)))
        if not moves:
            return 1
        _,i,choices=min(moves)
        count=0
        for c in choices:
            grid[i]=c
            count+=visit()
            grid[i]='.'
        return count
    return visit(),calls


def workers(jobs,k,sym,prune):
    loads=[0]*k
    best=sum(jobs)+1
    calls=0
    def visit(i):
        nonlocal best,calls
        calls+=1
        if prune and max(max(loads),-(-sum(jobs)//k))>=best:
            return
        if i==len(jobs):
            best=min(best,max(loads))
            return
        seen=set()
        for j,x in enumerate(loads):
            if sym and x in seen:
                continue
            seen.add(x)
            loads[j]+=jobs[i]
            visit(i+1)
            loads[j]-=jobs[i]
    visit(0)
    assert loads==[0]*k
    return best,calls

def a111():
    assert latin(False)==(4,50) and latin(True)==(4,33)
    assert [workers([8,7,6,5,4],2,s,p) for s,p in [(0,0),(1,0),(1,1)]]==[(15,63),(15,31),(15,18)]
    for seq in words(3,5):
        scores={workers(seq,2,s,p)[0] for s,p in [(0,0),(1,0),(1,1)]}
        assert len(scores)==1
    assert [p for p in permutations(range(4))
            if all(abs(p[i]-p[j])!=j-i for i,j in combinations(range(4),2))]==[(1,3,0,2),(2,0,3,1)]
    assert len({p for p in permutations('AABC') if all(a!=b for a,b in zip(p,p[1:]))})==6


def a112():
    t={'R':'P-', 'P':'CD', 'C':'A-', 'D':'-B', 'A':'--','B':'--'}
    def emit(x,pos):
        if x=='-':
            return ''
        l,r=t[x]
        terms=[emit(l,pos),emit(r,pos)]
        terms.insert(pos,x)
        return ''.join(terms)
    assert [emit('R',i) for i in range(3)]==['RPCADB','ACPDBR','ACBDPR']
    def measure(x):
        if x=='-':
            return -1,0
        (h,a),(k,b)=map(measure,t[x])
        return 1+max(h,k),max(a,b,h+k+2)
    assert measure('R')==(3,4)
    assert measure('P')==(2,4)
    # Rebuild subtree summaries from the actual children after each rotation.
    class Node:
        def __init__(self, key):
            self.key = key
            self.sides = [None, None]
            self.height = 0
            self.size = 1

    def height(node):
        return -1 if node is None else node.height

    def size(node):
        return 0 if node is None else node.size

    def pull(node):
        node.height = max(map(height, node.sides)) + 1
        node.size = sum(map(size, node.sides)) + 1

    def promote(node, side):
        child = node.sides[side]
        node.sides[side] = child.sides[1-side]
        child.sides[1-side] = node
        pull(node)
        pull(child)
        return child

    def insert(node, key):
        if node is None:
            return Node(key)
        side = int(key > node.key)
        node.sides[side] = insert(node.sides[side], key)
        pull(node)
        heavy = node.sides[side]
        if height(heavy) - height(node.sides[1-side]) > 1:
            if height(heavy.sides[side]) < height(heavy.sides[1-side]):
                node.sides[side] = promote(heavy, 1-side)
            return promote(node, side)
        return node

    def order(node):
        if node is None:
            return []
        l, r = node.sides
        assert abs(height(l)-height(r)) <= 1
        assert height(node) == max(height(l), height(r))+1
        result = order(l) + [node.key] + order(r)
        assert node.size == len(result)
        return result

    def select(node, k):
        l, r = node.sides
        if k == size(l):
            return node.key
        return select(l, k) if k < size(l) else select(r, k-size(l)-1)

    for keys in permutations(range(6)):
        root = None
        for i, key in enumerate(keys, 1):
            root = insert(root, key)
            assert order(root) == sorted(keys[:i])
            assert [select(root, k) for k in range(i)] == sorted(keys[:i])


def flood(grid,extra=False,guard=False):
    seen={(0,0,extra):0}
    todo=deque(seen)
    while todo:
        i,j,k=todo.popleft()
        for u,v in [(i-1,j),(i+1,j),(i,j-1),(i,j+1)]:
            if 0<=u<len(grid) and 0<=v<len(grid[0]):
                wall=grid[u][v]=='#'
                if wall and not k:
                    continue
                target=(u,v,k and not wall)
                if guard and any(a==u and b==v for a,b,c in seen):
                    continue
                if target not in seen:
                    seen[target]=seen[i,j,k]+1
                    todo.append(target)
    return seen


def a113():
    maze=['S#.#G','...##']
    assert flood(maze,True)[0,4,False]==6
    assert not any(j==4 for i,j,k in flood(maze,True,True))
    maze=['S..#.','##.#G','.....']
    labels=flood(maze)
    assert [[labels.get((i,j,False)) for j in range(5)] for i in range(3)]==[
        [0,1,2,None,8],[None,None,3,None,7],[6,5,4,5,6]]
    edges=['AB','BC','CB','CD','AE']
    left=set('ABCDE')
    while free:=left-{v for u,v in edges if u in left}:
        left-=free
    assert left==set('BCD')


def reachable(edges,s,both=False):
    found={s}
    while True:
        more={b for a,b in edges if a in found}
        if both:
            more|={a for a,b in edges if b in found}
        if more<=found:
            return found
        found|=more


def a114():
    edges=[(1,'AB'),(4,'AB'),(3,'AC'),(2,'BC'),(5,'CD')]
    def connected(es):
        return len(reachable([e for _,e in es],'A',True))==4
    assert min(sum(w for w,_ in es) for es in combinations(edges,3) if connected(es))==8
    assert [w for w,e in edges if not connected([x for x in edges if x[0]!=w])]==[5]
    assert [connected([x for x in edges if x[0] not in gone]) for gone in [[1],[1,3],[1,3,4]]]==[True,True,False]
    directed=['AB','BA','BC','CD','DC','DE']
    assert {''.join(sorted(v for v in reachable(directed,u) if u in reachable(directed,v))) for u in 'ABCDE'}=={'AB','CD','E'}


def a115():
    import heapq
    for choices in product([-1,0,1],repeat=6):
        es=[(u,v,w) for (u,v),w in zip(permutations(range(3),2),choices) if w>=0]
        expected=[0,math.inf,math.inf]
        for _ in range(2):
            for u,v,w in es:
                expected[v]=min(expected[v],expected[u]+w)
        for fifo in [False,True]:
            prices=[0,math.inf,math.inf]
            q=deque([(0,0)]) if fifo else [(0,0)]
            while q:
                x,u=q.popleft() if fifo else heapq.heappop(q)
                if x!=prices[u]:
                    continue
                for a,b,w in es:
                    if u==a and x+w<prices[b]:
                        prices[b]=x+w
                        new=(x+w,b)
                        if fifo:
                            (q.append if w else q.appendleft)(new)
                        else:
                            heapq.heappush(q,new)
            assert prices==expected
    rebates=[('S','A',2),('A','B',-4),('B','A',1),('S','D',9),('B','C',1),('E','E',-1)]
    for edgelist,unbounded in [(rebates,set('ABC')),(rebates+[('C','D',0)],set('ABCD'))]:
        prices={v:0 if v=='S' else math.inf for v in 'SABCDE'}
        for _ in range(len(prices)):
            old=prices.copy()
            for a,b,w in edgelist:
                prices[b]=min(prices[b],old[a]+w)
        improved={v for v in prices if prices[v]<old[v]}
        edges=[(a,b) for a,b,_ in edgelist]
        assert set.union(*(reachable(edges,x) for x in improved))==unbounded
        assert prices['S']==0 and prices['E']==math.inf
        assert 'D' in unbounded or prices['D']==9
    graph=Counter(['sA','sB','AR','AC','BR','Rt','Ct'])
    for path in ['sARt','sBRACt']:
        for i in range(len(path)-1):
            edge=path[i:i+2]
            assert graph[edge]>0
            graph[edge]-=1
            graph[edge[::-1]]+=1
    assert graph['AR']==1 and graph['AC']==graph['BR']==graph['sA']==graph['sB']==0

def a116():
    def files(s):
        if len(s)==1:
            return 0
        return min(s[i]+s[j]+files([x for k,x in enumerate(s) if k not in (i,j)]+[s[i]+s[j]])
                   for i,j in combinations(range(len(s)),2))
    assert files([1,2,5,8])==27
    def feasible(jobs):
        t=0
        for cost,d in jobs:
            t+=cost
            if t>d:
                return False
        return True
    def greedy(seq):
        chosen=[]
        jobs=[]
        for duration,limit in sorted(seq,key=lambda x:x[1]):
            jobs.append((duration,limit))
            chosen.append(duration)
            if sum(chosen)>limit:
                chosen.remove(max(chosen))
            valid=[c for k in range(len(jobs)+1) for c in combinations(jobs,k) if feasible(c)]
            assert len(chosen)==max(map(len,valid))
            for q in range(len(chosen)+1):
                assert sum(sorted(chosen)[:q])==min(sum(d for d,l in c) for c in valid if len(c)==q)
        return chosen
    for s in product([(1,1),(2,2),(2,3),(3,4),(1,4)],repeat=4):
        greedy(s)
    assert greedy([(4,4),(3,5),(2,5),(1,6)])==[3,2,1]
    spans=[(-1,3),(0,4),(2,5),(3,7),(5,10),(7,9)]
    assert min(k for k in range(7) for subset in combinations(spans,k)
               if all(any(a<=i<b for a,b in subset) for i in range(10)))==3


def a117():
    def tables(s):
        n=len(s)
        pi=[0]*n
        z=[n]+[0]*(n-1)
        l=r=0
        for i in range(1,n):
            j=pi[i-1]
            while j and s[j]!=s[i]:
                j=pi[j-1]
            pi[i]=j+(s[j]==s[i])
            v=min(r-i,z[i-l]) if i<r else 0
            while i+v<n and s[v]==s[i+v]:
                v+=1
            z[i]=v
            if i+v>r:
                l,r=i,i+v
        return pi,z
    assert tables("ABABACA")==([0,0,1,2,3,0,1],[7,0,3,0,1,0,1])
    for s in words(2,9):
        if not s:
            continue
        n=len(s)
        pi,z=tables(s)
        for i in range(n):
            assert pi[i]==max(j for j in range(i+1) if s[:j]==s[i+1-j:i+1])
            assert z[i]==max(j for j in range(n-i+1) if s[:j]==s[i:i+j])
        p=n-pi[-1]
        assert (p if n%p==0 else n)==min(j for j in range(1,n+1) if s[:j]*(n//j)==s)
    log=b'\0\1\0\1'
    markers=[b'\0\1',b'\1',b'\1\0\1']
    events=sorted((i+len(m),-len(m),idx,i) for i in range(4) for idx,m in enumerate(markers)
                  if log.startswith(m,i))
    assert [(i,idx) for _,_,idx,i in events]==[(0,0),(1,1),(1,2),(2,0),(3,1)]


def a118():
    for n in range(1,19):
        table=[0]*(n+1)
        a=[0]*n
        for p in range(n):
            a[p]+=p+1
            i=p+1
            while i<=n:
                table[i]+=p+1
                i+=i&-i
            for r in range(n+1):
                total=0
                i=r
                while i:
                    total+=table[i]
                    i-=i&-i
                assert total==sum(a[:r])
    def join(a,b):
        if not a or not b:
            return a or b
        x,p,q,h=a
        y,r,s,k=b
        return x+y,max(p,x+r),max(s,y+q),max(h,k,q+r)
    def summary(a):
        if a:
            return (sum(a),max(sum(a[:i+1]) for i in range(len(a))),
                    max(sum(a[i:]) for i in range(len(a))),
                    max(sum(a[i:j]) for i,j in spans(len(a)) if i<j))
    for seq in words(3,5):
        s=[x-1 for x in seq]
        for i,j in spans(len(s)):
            a,b,c=summary(s[:i]),summary(s[i:j]),summary(s[j:])
            assert join(join(a,b),c)==summary(s)==join(a,join(b,c))
    assert summary([-2,4,-1,3,-8])[-1]==6
    assert summary([-7,-2,-8])[-1]==-2

def subsets(s):
    for k in range(len(s)+1):
        yield from combinations(s,k)


def a120():
    def lockers(s,gap=1):
        return max(sum(s[i] for i in p) for p in subsets(range(len(s)))
                   if all(j-i>gap for i,j in zip(p,p[1:])))
    assert lockers([4,5,4])==8 and lockers([2,99,2])==99
    assert lockers([4,5,4,4],2)==8
    def decode(s):
        return sum(decode(s[i:]) for i in [1,2] if i<=len(s) and s[0]!='0'
                   and int(s[:i])<=26) if s else 1
    assert [decode(s) for s in ['10','100','111','06']]==[1,0,3,0]
    @lru_cache(None)
    def trade(day,status):
        if day==0:
            return 0 if status=='f' else -math.inf
        x=[1,2,3,0,2][day-1]
        h,s,f=[trade(day-1,j) for j in 'hsf']
        return {'h':max(h,f-x),'s':h+x,'f':max(f,s)}[status]
    assert [[trade(i,c) for c in 'hsf'] for i in range(1,6)]==[
        [-1,-math.inf,0],[-1,1,0],[-1,2,1],[1,-1,2],[1,3,2]]
    for jobs in product([(0,2,3),(2,4,3),(0,4,6),(0,4,9),(4,5,2),(2,3,0)],repeat=4):
        jobs=sorted(jobs,key=lambda job:job[1])
        table=[(0,1)]
        for i,(s,e,w) in enumerate(jobs):
            p=bisect.bisect_right([j[1] for j in jobs[:i]],s)
            v,t=table[p]
            u,k=table[i]
            table.append((v+w,t) if v+w>u else (u,k+t if u==v+w else k))
        values=[sum(w for s,e,w in b) for b in subsets(jobs) if all(a[1]<=c[0] for a,c in zip(b,b[1:]))]
        assert table[-1]==(max(values),values.count(max(values)))


def a121():
    assert {sum(p) for p in subsets([2,3,3])}=={0,2,3,5,6,8}
    for k in range(8):
        b=[]
        rest=k
        while rest:
            b.append(min(rest,2**len(b)))
            rest-=b[-1]
        assert {sum(p) for p in subsets(b)}==set(range(k+1))
    assert max(a[1]+b[1] for a,b in product([(0,0),(2,5),(3,8)],[(0,0),(2,4)]) if a[0]+b[0]<=5)==12
    assert [len([1 for s in words(2,t) if len(s)+sum(s)==t]) for t in range(5)]==[1,1,2,3,5]
    for limit in range(7):
        for items in product([(2,7),(1,0),(3,1),(1,3)],repeat=3):
            f=[0]*(limit+1)
            w=[0]+[math.inf]*sum(v for _,v in items)
            for weight,value in items:
                for i in range(limit,weight-1,-1):
                    f[i]=max(f[i],value+f[i-weight])
                for i in range(len(w)-1,value-1,-1):
                    w[i]=min(w[i],weight+w[i-value])
            oracle=max(sum(v for _,v in t) for t in subsets(items) if sum(x for x,_ in t)<=limit)
            assert oracle==f[-1]==max(i for i,x in enumerate(w) if x<=limit)


def a122():
    grid=[[1,8,1],[2,-6,2],[4,1,3]]
    prices=[]
    for down in combinations(range(4),2):
        i=j=0
        total=grid[0][0]
        for t in range(4):
            i+=t in down
            j+=t not in down
            total+=grid[i][j]
        prices.append(total)
    assert len(prices)==6 and min(prices)==1
    @lru_cache(None)
    def edits(a,b):
        if not a or not b:
            return len(a)+len(b)
        return min(1+edits(a[1:],b),1+edits(a,b[1:]),(a[0]!=b[0])+edits(a[1:],b[1:]))
    mixed=[0,1,2]
    for i in (1,2):
        d,mixed[0]=mixed[0],i
        for j in (1,2):
            mixed[j]=min(mixed[j]+1,mixed[j-1]+1,d)
            d=mixed[j]  # Deliberate mistake discussed in the lecture.
    assert edits('AA','AA')==0 and mixed[-1]==1
    for a,b in product(words(2,5),repeat=2):
        row=list(range(len(b)+1))
        for i,x in enumerate(a,1):
            d=row[0]
            row[0]=i
            for j,y in enumerate(b,1):
                d,row[j]=row[j],min(row[j]+1,row[j-1]+1,d+(x!=y))
        assert row[-1]==edits(a,b)
    def align(a,b,prev=''):
        if not a and not b:
            return 0
        candidates=[]
        if a:
            candidates.append((1 if prev=='d' else 3)+align(a[1:],b,'d'))
        if b:
            candidates.append((1 if prev=='i' else 3)+align(a,b[1:],'i'))
        if a and b:
            candidates.append(2*(a[0]!=b[0])+align(a[1:],b[1:]))
        return min(candidates)
    assert align('ABCD','AD')==4


def a123():
    def inc(x):
        return all(a<b for a,b in zip(x,x[1:]))
    for seq in list(words(3,6))+[(1,2,2,3),(3,5,7,1,2,8)]:
        L=[]
        counts=[]
        tails=[]
        for i,x in enumerate(seq):
            j=bisect.bisect_left(tails,x)
            tails[j:j+1]=[x]
            opts=[k for k in range(i) if seq[k]<x]
            value=max((L[k] for k in opts),default=0)
            L.append(1+value)
            counts.append(sum(counts[k] for k in opts if L[k]==value) or 1)
        lengths=[len(s) for s in subsets(seq) if inc(s)]
        assert len(tails)==max(lengths)==max(L,default=0)
        assert lengths.count(len(tails))==(sum(v for l,v in zip(L,counts) if l==len(tails)) or 1)
    heights=[h for _,h in sorted([(2,2),(2,3),(3,3),(4,4),(3,4)],key=lambda x:(x[0],-x[1]))]
    assert max(len(p) for p in subsets(heights) if inc(p))==3
    assert max(len(p) for p in subsets([1,4,2,3,1]) if any(
        inc(p[:i+1]) and inc(p[i:][::-1]) for i in range(1,len(p)-1)))==4

def a124():
    assert 10*30*5+10*5*60==4500
    assert 30*5*60+10*30*60==27000
    def cut(n,order):
        total=0
        ends=[0,n]
        for x in order:
            total+=min(a for a in ends if a>x)-max(a for a in ends if a<x)
            ends.append(x)
        return total
    assert cut(10,[2,4,7])==24
    assert min((cut(10,p),p) for p in permutations([2,4,7]))==(20,(4,2,7))
    for markers in [(2,4,7),(1,2,3,5,7,8,9)]:
        points=(0,*markers,10)
        @lru_cache(None)
        def sticks(l,r):
            return min((points[r]-points[l]+sticks(l,k)+sticks(k,r) for k in range(l+1,r)),default=0)
        assert sticks(0,len(points)-1)==min(cut(10,p) for p in permutations(markers))
    def biscuits(s):
        return max((math.prod(s[i-1:i+2])+biscuits(s[:i]+s[i+1:])
                    for i in range(1,len(s)-1)),default=0)
    assert biscuits([1,2,3,4,1])==36
    @lru_cache(None)
    def game(s,count=1):
        return max((max(sum(s[:i])-game(s[i:],count),sum(s[-i:])-game(s[:-i],count))
                    for i in range(1,min(count,len(s))+1)),default=0)
    @lru_cache(None)
    def minimax(s,count,turn):
        if not s:
            return 0
        moves=[(s[:i],s[i:]) for i in range(1,min(count,len(s))+1)]
        moves+=[(s[-i:],s[:-i]) for i in range(1,min(count,len(s))+1)]
        return (max if turn==1 else min)(turn*sum(gone)+minimax(remaining,count,-turn)
                                          for gone,remaining in moves)
    assert game((8,15,3,7),1)==11 and game((8,15,3,7),2)==13
    for s in words(3,6):
        signed=tuple(i-1 for i in s)
        for count in [1,2]:
            assert game(signed,count)==minimax(signed,count,1)


def a125():
    nodes='ABCDEF'
    roads=['AB','BC','BD','DE','DF']
    gain=dict(zip(nodes,[2,6,3,5,4,1]))
    legal=[p for p in subsets(nodes) if not any(x in p and y in p for x,y in roads)]
    assert max((sum(gain[x] for x in p),p) for p in legal)==(11,('B','E','F'))
    assert max(len(p) for p in subsets(roads) if len(set(''.join(p)))==2*len(p))==2
    def dist(start,q):
        lengths={start:0}
        todo=deque([start])
        while todo:
            u=todo.popleft()
            for e in roads:
                if u not in e:
                    continue
                v=e.replace(u,'')
                if v not in lengths:
                    lengths[v]=lengths[u]+(3 if q and e=='BD' else 1)
                    todo.append(v)
        return sum(lengths[x]*c for x,c in zip(nodes,q or [1]*6))
    assert [dist(x,None) for x in nodes]==[11,7,11,7,11,11]
    assert [dist(x,[1,0,2,1,2,0]) for x in nodes]==[18,14,16,14,16,20]


def tilings(h,w,obstacles):
    def col(c):
        return (obstacles>>(h*c))&((1<<h)-1)
    table=Counter({0:1})
    for c in range(w):
        new=Counter()
        def place(taken,out):
            available=(1<<h)-1-taken
            if not available:
                new[out]+=ways
                return
            bit=available&-available
            if available&(bit<<1):
                place(taken|bit|(bit<<1),out)
            if c+1<w and not col(c+1)&bit:
                place(taken|bit,out|bit)
        for mask,ways in table.items():
            if not mask&col(c):
                place(mask|col(c),0)
        table=new
    return table[0]


def a126():
    assert 3**20==3486784401
    total=0
    for mask in range(1<<6):
        got=set()
        s=mask
        while True:
            total+=1
            got.add(s)
            if not s:
                break
            s=(s-1)&mask
        assert got=={x for x in range(1<<6) if x&mask==x}
    assert total==3**6
    jobs=[[1,2,6],[1,8,9],[5,4,2]]
    assert min((sum(row[i] for row,i in zip(jobs,p)),p) for p in permutations(range(3)))==(5,(1,0,2))
    assert tilings(2,4,0)==5
    for h,w in product(range(1,4),range(1,5)):
        @lru_cache(None)
        def brute(free):
            if not free:
                return 1
            i,j=min(free)
            return sum(brute(free-{(i,j),p}) for p in [(i,j+1),(i+1,j)] if p in free)
        for obstacles in range(1<<(h*w)):
            free=frozenset((i,j) for i in range(h) for j in range(w)
                           if not obstacles>>(j*h+i)&1)
            transposed=sum(1<<(i*w+j) for i in range(h) for j in range(w) if (i,j) not in free)
            assert tilings(h,w,obstacles)==brute(free)==tilings(w,h,transposed)


def a127():
    def legal(x):
        s=str(x)
        return all(a!=b for a,b in zip(s,s[1:]))
    def valid(x,k=7):
        return x%k==0 and sum(map(int,str(x)))%3==1 and '010' not in str(x) and legal(x)
    assert [sum(map(legal,range(x+1))) for x in [0,9,10,99,100]]==[1,10,11,91,91]
    assert legal(14629) and sum(map(legal,range(14630)))==10000
    assert len([i for i in range(101) if legal(i) and '0' in str(i)])==10
    def solve(bound,k,rank=None):
        digits=list(map(int,str(bound)))
        cap=bound+1 if rank is None else rank
        def advance(i,tight,prev,r,s,q):
            for d in range((digits[i] if tight else 9)+1):
                tied=tight and d==digits[i]
                if prev is None and d==0:
                    yield d,(i+1,tied,None,r,s,q)
                elif d!=prev:
                    if q==2 and d==0:
                        continue
                    q2=1 if d==0 else 2 if q==1 and d==1 else 0
                    yield d,(i+1,tied,d,(r*10+d)%k,(s+d)%3,q2)
        @lru_cache(None)
        def count(i,tight,prev,r,s,q):
            if i==len(digits):
                return int(r==0 and s==1)
            return min(cap,sum(count(*state) for _,state in advance(i,tight,prev,r,s,q)))
        state=(0,True,None,0,0,0)
        total=count(*state)
        if rank is None:
            return total
        if rank<1 or rank>total:
            return None
        value=0
        while state[0]<len(digits):
            for x,nextstate in advance(*state):
                block=count(*nextstate)
                if block>=rank:
                    state=nextstate
                    value=value*10+x
                    break
                rank-=block
            else:
                raise AssertionError("unranking exhausted its options")
        return value
    for k in range(1,10):
        direct=0
        for b in range(500):
            direct+=valid(b,k)
            assert direct==solve(b,k)
    small=[i for i in range(500) if valid(i)]
    assert len(small)==20 and small[:3]==[7,28,49] and small[-1]==490
    assert [solve(499,7,i) for i in range(22)]==[None]+small+[None]
    x=solve(10**100-1,7,10000)
    assert x==350497 and valid(x) and sum(map(valid,range(x+1)))==10000

def partitions(s,fast=False):
    p=list(accumulate(s,initial=0))
    n=len(s)
    rows=[[(0,None)]+[(math.inf,None)]*n]
    work=0
    for g in range(1,n+1):
        row=[(math.inf,None)]*(n+1)
        def cell(j,lo,hi):
            nonlocal work
            candidates=range(lo,min(hi,j-1)+1)
            work+=len(candidates)
            row[j]=min((rows[-1][i][0]+(p[j]-p[i])**2,i) for i in candidates)
            return row[j][1]
        def solve(l,r,lo,hi):
            if l>r:
                return
            mid=(l+r)//2
            split=cell(mid,lo,hi)
            solve(l,mid-1,lo,split)
            solve(mid+1,r,split,hi)
        if fast:
            solve(g,n,g-1,n-1)
        else:
            for j in range(g,n+1):
                cell(j,g-1,n-1)
        rows.append(row)
    return rows,work


def a128():
    s=[2,0,3,1,2,4]
    rows,_=partitions(s)
    assert rows[2][2:]==[(4,1),(13,1),(20,1),(34,3),(72,4)]
    assert rows[3][6]==(50,5) and rows[2][5][1]==3
    for s in words(3,6):
        assert partitions(s)[0]==partitions(s,True)[0]
    sn=[1,2,2,-2]
    assert partitions(sn)[0][2][2:]==[(5,1),(13,2),(5,1)]
    assert partitions(sn,True)[0][2][4]==(9,2)
    for s in words(4,5):
        seq=[x-1 for x in s]
        p=list(accumulate(seq,initial=0))
        lohi=[(l,r) for l,r in spans(len(seq)) if l<r]
        for target in range(1,5):
            q=deque()
            ans=math.inf
            for j,x in enumerate(p):
                while q and x-p[q[0]]>=target:
                    ans=min(ans,j-q.popleft())
                while q and p[q[-1]]>=x:
                    q.pop()
                q.append(j)
            assert ans==min((r-l for l,r in lohi if sum(seq[l:r])>=target),default=math.inf)
        if not seq:
            continue
        for k in range(1,5):
            q=deque([0])
            scores=[seq[0]]
            for i,x in enumerate(seq[1:],1):
                while i-q[0]>k:
                    q.popleft()
                scores.append(x+scores[q[0]])
                while q and scores[q[-1]]<=scores[i]:
                    q.pop()
                q.append(i)
                assert scores[i]==x+max(scores[max(0,i-k):i])


def orchard(grid):
    h,w=len(grid),len(grid[0])
    old={(0,0):grid[0][0]}
    for t in range(1,h+w-1):
        new={}
        for i,j in product(range(h),repeat=2):
            if 0<=t-i<w and 0<=t-j<w:
                here=grid[i][t-i]+(grid[j][t-j] if i!=j else 0)
                new[i,j]=here+max(old.get((i-x,j-y),-math.inf) for x,y in product(range(2),repeat=2))
        old=new
    paths=[]
    for downs in combinations(range(h+w-2),h-1):
        i=j=0
        route={(i,j)}
        for t in range(h+w-2):
            i+=t in downs
            j+=t not in downs
            route.add((i,j))
        paths.append(route)
    score=lambda cells:sum(grid[i][j] for i,j in cells)
    oracle=max(score(a|b) for a,b in product(paths,repeat=2))
    assert old[h-1,h-1]==oracle
    solo=max(map(score,paths))
    return oracle,solo,max(score(a|b) for a,b in product(paths,repeat=2) if score(a)==solo)


def a129():
    assert orchard([[2,-1,7],[3,9,-2],[0,6,1]])[0]==25
    assert orchard([[0,0,0],[1,2,1],[1,2,0]])==(7,5,6)
    for seq in product([-1,1],repeat=9):
        orchard([seq[:3],seq[3:6],seq[6:]])
    costs=[[2,3,math.inf],[2,math.inf,9],[math.inf,2,4]]
    assert min((max(row[i] for row,i in zip(costs,p)),p) for p in permutations(range(3)))==(4,(1,0,2))
    jobs=[(0,2,4),(2,4,4),(4,6,4),(0,4,7)]
    assert max(sum(w for s,e,w in x) for x in subsets(jobs) if len(x)<=2 and
               all(a[1]<=b[0] or b[1]<=a[0] for a,b in combinations(x,2)))==11
    bounds=[(-math.inf,0,0),(-math.inf,1,0)]
    pending=[]
    emitted=[]
    events=[(0,5),(1,6),(0,9),(1,8),(1,6),(0,None),(1,None)]
    for i,(s,t) in enumerate(events):
        f,_,j=bounds[s]
        if t is None:
            bounds[s]=(math.inf,s,j)
        else:
            assert t>=f
            pending.append((t,s,j))
            bounds[s]=(max(f,t-2),s,j+1)
        while pending and min(pending)<min(bounds):
            emitted.append(min(pending))
            pending.remove(emitted[-1])
        if i==3:
            assert emitted==[(5,0,0),(6,1,0)]
    assert not pending and [t for t,s,j in emitted]==[5,6,6,8,9]

def round_fair():
    for tosses in words(2,10):
        meter=0
        answer=(0,0)
        first={0:0}
        for i,toss in enumerate(tosses,1):
            meter+=1 if toss else -1
            first.setdefault(meter,i)
            answer=max(answer,(i-first[meter],-first[meter]))
        oracle=max((r-l,-l) for l,r in spans(len(tosses))
                   if tosses[l:r].count(1)==tosses[l:r].count(0))
        assert answer==oracle
        if tosses==tuple(int(ch=='H') for ch in 'HHTHTTHTH'):
            assert answer==(8,0)


def round_packets():
    def scan(marker,packets):
        table=[0]
        for i,ch in enumerate(marker[1:],1):
            j=table[-1]
            while j and marker[j]!=ch:
                j=table[j-1]
            table.append(j+(marker[j]==ch))
        count=matched=0
        out=[]
        for chunk in packets:
            for ch in chunk:
                while matched and marker[matched]!=ch:
                    matched=table[matched-1]
                matched+=marker[matched]==ch
                count+=1
                if matched==len(marker):
                    out.append(count-matched)
                    matched=table[-1]
        return out
    for marker,s in product(words(2,4),words(2,6)):
        if marker:
            expected=[i for i in range(len(s)) if s[i:i+len(marker)]==marker]
            for i in range(len(s)+1):
                assert scan(marker,[s[:i],(),s[i:]])==expected
    assert scan(b'A'*4096,[b'A']*4097)==[0,1]


def round_tolls():
    def price(paths,passes,changed):
        return min(sum(x for i,x in enumerate(route) if i not in waive)
                   for route in paths for waive in subsets(range(len(route))) if len(waive)<=passes
                   and (not changed or all(b-a>1 for a,b in zip(waive,waive[1:]))))
    paths=[[9,2,8],[6,6]]
    assert [price(paths,i,False) for i in range(3)]==[12,6,0]
    assert [price(paths,i,True) for i in range(3)]==[12,6,2]
    assert price([[9,0,8]],2,True)==0 and price([[9,8]],2,True)==8


def round_windows():
    for requests in subsets(spans(3)):
        inspections=[]
        for start,end in sorted(requests,key=lambda pair:pair[1]):
            if not inspections or inspections[-1]<start:
                inspections.append(end)
        assert len(inspections)==next(len(dates) for dates in subsets(range(4))
                                      if all(any(a<=d<=b for d in dates) for a,b in requests))


def round_reels():
    def reels(s,q,alternate):
        if q==0 or q>len(s):
            return (0,1) if q==len(s)==0 else (math.inf,0)
        red=[0,*accumulate(c=='R' for c in s)]
        def mismatch(i,j,c):
            return red[j]-red[i] if c=='B' else j-i-red[j]+red[i]
        row={(j,c):(mismatch(0,j,c),1) for j in range(1,len(s)+1) for c in 'RB'}
        for g in range(2,q+1):
            prev=row
            row={}
            for j in range(g,len(s)+1):
                for c in 'RB':
                    options=[(prev[i,d][0]+mismatch(i,j,c),prev[i,d][1])
                             for i in range(g-1,j) for d in 'RB' if not alternate or c!=d]
                    val=min(options)[0]
                    row[j,c]=(val,sum(n for v,n in options if v==val))
        opts=[row[len(s),c] for c in 'RB']
        val=min(opts)[0]
        return val,sum(n for v,n in opts if v==val)
    def brute(s,q,alternate):
        hist=Counter()
        for cuts in combinations(range(1,len(s)),q-1):
            for colors in product('RB',repeat=q):
                if alternate and any(x==y for x,y in zip(colors,colors[1:])):
                    continue
                total=sum(ch!=color for a,b,color in zip((0,)+cuts,cuts+(len(s),),colors)
                          for ch in s[a:b])
                hist[total]+=1
        return min(hist),hist[min(hist)]
    for pattern in words(2,6):
        s=''.join('RB'[i] for i in pattern)
        for q in range(1,len(s)+1):
            for alt in [False,True]:
                assert reels(s,q,alt)==brute(s,q,alt)
    assert reels('RBRRBBR',3,True)==(1,1)
    assert reels('RRR',2,True)==(1,2) and reels('RRR',2,False)==(0,2)
    assert reels('RBRB',3,True)==(1,2)


def round_observatory():
    import heapq
    streams=[[(2,'A'),(2,'B'),(4,'C')],[(2,'D'),(3,'E')],[]]
    def merge(streams):
        current=[(s[0][0],i,0) for i,s in enumerate(streams) if s]
        heapq.heapify(current)
        out=[]
        while current:
            time,i,j=heapq.heappop(current)
            out.append(streams[i][j][1])
            if j+1<len(streams[i]):
                nxt=streams[i][j+1][0]
                if nxt<time:
                    return None
                heapq.heappush(current,(nxt,i,j+1))
        return out
    assert merge(streams)==list('ABDEC')
    assert merge([[(5,'a'),(4,'b')]]) is None
    assert merge([[(1,i),(1,i)] for i in range(512)])==[i for i in range(512) for _ in range(2)]


def a130():
    round_fair()
    round_packets()
    round_tolls()
    round_windows()
    round_reels()
    round_observatory()
