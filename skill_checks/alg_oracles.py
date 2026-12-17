"""Small exhaustive comparisons and simple simulation models."""
from itertools import permutations


def cycle(a):
    path = set()
    node = 0 if a else -1
    while node >= 0 and node not in path:
        path.add(node)
        node = a[node]
    return node


def brackets(a):
    s = []
    for i,x in enumerate(a):
        if x>0:
            s.append(x)
        elif not s or s.pop()!=-x:
            return i
    return len(a) if s else -1


def bst(a):
    def walk(i):
        if i>=len(a):
            return []
        return walk(i*2+1)+[a[i]]+walk(i*2+2)
    return int(walk(0)==sorted(set(a)))


def bridges(edges, v):
    def count(es):
        reach = [{i} for i in range(v)]
        for a,b in es:
            group = reach[a] | reach[b]
            for i in group:
                reach[i]=group
        return len(set(map(frozenset,reach)))
    return sum(count(edges[:i]+edges[i+1:])>count(edges) for i in range(len(edges)))


def shortest(edges, v):
    paths = {(0,)}
    costs = []
    while paths:
        p = paths.pop()
        if p[-1]==v-1:
            costs.append(sum(min(w for x,y,w in edges if x==a and y==b) for a,b in zip(p,p[1:])))
        else:
            paths.update(p+(y,) for x,y,w in edges if x==p[-1] and y not in p)
    return min(costs, default=-1)


def merging(a):
    if len(a)<2:
        return 0
    return min(a[i]+a[j]+merging([a[i]+a[j]]+[x for k,x in enumerate(a) if k!=i and k!=j])
               for i in range(len(a)) for j in range(i))


def neighbours(a, circular=False):
    return max(sum(a[i] for i in range(len(a)) if m>>i&1)
               for m in range(1<<len(a)) if not m & (m<<1)
               and not (circular and len(a)>1 and m&1 and m>>(len(a)-1)))


def decode(a):
    if not a:
        return 1
    if not a[0]:
        return 0
    return decode(a[1:]) + (decode(a[2:]) if len(a)>1 and 10*a[0]+a[1]<=26 else 0)


def trade(a):
    return max([0]+[a[j]-a[i]+trade(a[j+2:]) for i in range(len(a)) for j in range(i+1,len(a))])


def bottleneck(a,side):
    return min(max(a[side*i+j] for i,j in enumerate(p)) for p in permutations(range(side)))
