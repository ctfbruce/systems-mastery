"""Unlabelled return problems on scans, data structures, graphs and strings."""

from collections import Counter, deque
from functools import lru_cache
from itertools import combinations

from practice_labs import differential, lab


def _run(a):
    # Enumerate candidates independently of the one-pass implementation.
    return max(((j - i, i) for i in range(len(a)) for j in range(i + 1, len(a) + 1)
                if all(a[p] < a[p+1] for p in range(i, j-1))), default=(0, -1))[1]


def _ring(a):
    return [sum(a[(i+j) % len(a)][0] for j in range(days)) for i, (_, days) in enumerate(a)]


def _batches(a, kinds, limit):
    return [sum(len(set(a[i:j])) == kinds for i in range(max(0, j-limit), j))
            for j in range(1, len(a)+1)]


def _rank(a, split):
    order = sorted(range(len(a)), key=a.__getitem__)
    return [order.index(i) for i in range(len(a))]


def _cache(rows, capacity):
    # Last read times give a different oracle from the ordered C list.
    last, answer = {}, []
    for time, (op, key) in enumerate(rows):
        victim = -1
        if op == 1:
            last.pop(key, None)
        elif capacity:
            if key not in last and len(last) == capacity:
                victim = min(last, key=last.get)
                del last[victim]
            last[key] = time
        answer.append(victim)
    return answer


def _peak(rows):
    if not rows:
        return -1
    return max(range(100), key=lambda t: sum(load for start, end, load in rows if start <= t < end))


def _route(parent, a, b, steps):
    adjacency = [[] for _ in parent]
    for v in range(1, len(parent)):
        adjacency[v].append(parent[v])
        adjacency[parent[v]].append(v)
    todo = [(a, [a])]
    while todo:
        here, path = todo.pop()
        if here == b:
            return path[steps] if steps < len(path) else -1
        todo.extend((v, path+[v]) for v in adjacency[here] if v not in path)


def _hops(edges, size):
    # Compute directed distances, then try every possible reversed edge once.
    d = [[0 if a == b else 1000 for b in range(size)] for a in range(size)]
    for a, b in edges:
        if a != b:
            d[a][b] = 1
    for mid in range(size):
        for a in range(size):
            for b in range(size):
                d[a][b] = min(d[a][b], d[a][mid] + d[mid][b])
    best = min([d[0][-1]] + [d[0][b]+1+d[a][-1] for a, b in edges])
    return best if best < 1000 else -1


def _disconnected(edges, size):
    adj = [set() for _ in range(size)]
    answers = []
    for a, b in edges:
        adj[a].add(b)
        adj[b].add(a)
        unseen = set(range(size))
        pairs = size * (size-1) // 2
        while unseen:
            queue, count = deque([unseen.pop()]), 0
            while queue:
                count += 1
                new = adj[queue.popleft()] & unseen
                queue.extend(new)
                unseen -= new
            pairs -= count * (count-1) // 2
        answers.append(pairs)
    return answers


def _crew(rows, size):
    @lru_cache(None)
    def finish(worker, used):
        if worker == size:
            return 0
        return min((max(delay, finish(worker+1, used | (1 << post)))
                    for w, post, delay in rows if w == worker and not used & (1 << post)), default=1000)

    answer = finish(0, 0)
    return -1 if answer == 1000 else answer


def _cover(rows, goal, start, stop):
    need = set(range(goal)) - set(range(start, stop))
    for count in range(len(rows)+1):
        for selection in combinations(rows, count):
            if not need.difference(*(range(a, b) for a, b in selection)):
                return count
    return -1


def _two_batches(r):
    a = [r.randint(-5, 5) for _ in range(r.randrange(6, 40))]
    k = r.randrange(len(a)+1)
    return sorted(a[:k])+sorted(a[k:]), k


def _tree_path(r):
    n = r.randrange(2, 60)
    return [-1]+[r.randrange(i) for i in range(1, n)], r.randrange(n), r.randrange(n), r.randrange(7)


def _links(r):
    n = r.randint(2, 16)
    return [(r.randrange(n), r.randrange(n)) for _ in range(r.randint(2, 35))], n


def _crew_draw(r):
    n = r.randint(2, 8)
    return [(r.randrange(n), r.randrange(n), r.randrange(101)) for _ in range(3*n+2)], n


def tasks():
    yield lab('A101.3', 'Find the last climb', 15, '', 'reading',
        'A climb consists of consecutive readings, each strictly greater than its predecessor. '
        'One reading is a climb of length one. Return the zero-based start of the longest climb. '
        'On equal lengths take the latest start. Return −1 for no readings. Values are −100…100.',
        'What happens to a climb when a reading repeats?',
        'Keep the start of the current climb. Compare its length with the best after each reading.',
        'Only the climb ending at the new reading can improve the answer. Replace the winner on '
        'equality to keep the later start. Each reading takes constant work.',
        """
        int start = 0, longest = 0, chosen = -1;
        for (int i = 0; i < n; ++i) {
            if (i && reading[i] <= reading[i-1]) start = i;
            if (i-start+1 >= longest) {
                chosen = start;
                longest = i-start+1;
            }
        }
        return chosen;
        """, differential(501, _run, [
            ('Tie', [1, 3, 3, 7]), ('Empty', []), ('Single', [-9]), ('Plateau', [1]*9),
            ('Fall', [4, 2, 0]), ('Long finish', [5, 6, 0, 1, 2]), ('Peak inside', [9, -2, 0, 2, 1])],
            lambda r: (r.choices(range(-5, 6), k=20),)))

    yield lab('A102.5', 'Read the final switch panel', 15, '', 'event',
        'Switches 0…63 start off. Each event toggles the switch with that number. Return the sum '
        'of the numbers of the switches that are on at the end. Each number contributes at most once.',
        'Two presses of the same switch cancel.',
        'A 64-bit unsigned word can store all states. Flip just one position for each event.',
        'XOR flips one bit without affecting the other switches. A final sweep adds each active '
        'index once. Use an unsigned 64-bit one before shifting as far as position 63.',
        """
        unsigned long long on = 0;
        for (int i = 0; i < n; ++i) on ^= 1ULL << event[i];
        int sum = 0;
        for (int j = 0; j < 64; ++j) if ((on >> j) & 1ULL) sum += j;
        return sum;
        """, differential(502, lambda a: sum(i for i, n in Counter(a).items() if n % 2), [
            ('Repeated', [2, 3, 2, 63]), ('None', []), ('Every switch', list(range(64))),
            ('Cancel', list(range(64))*2), ('Third press', [63]*3), ('Zero', [0, 0, 0])],
            lambda r: (r.choices(range(64), k=85),)))

    yield lab('A103.2', 'Bill a repeating service plan', 22, '', 'charge days',
        'A price list repeats every n days. For each row i, return the total for a contract '
        'starting on day i and lasting days[i] days, including the starting day if the duration '
        'is positive. A zero-day contract costs zero. Charges are −10⁹…10⁹. Durations are 0…2n.',
        'Write three copies of the price list. How far can a contract from the last row reach?',
        'Compute cumulative costs at the boundaries, including the boundary before day zero.',
        'Three copies cover every starting position and duration. Subtract the cost before the '
        'start from the cost at the exclusive end. Wide totals keep credits and charges exact.',
        """
        long long total[385] = {0};
        for (int i = 0; i < 3*n; ++i) total[i+1] = total[i] + charge[i%n];
        for (int i = 0; i < n; ++i) out[i] = total[i+days[i]] - total[i];
        """, differential(503, _ring, [
            ('Overnight', [(3, 0), (-2, 1), (5, 2)]), ('No prices', []),
            ('Two turns', [(1000000000, 2)]), ('Credit', [(-1000000000, 12)]*6),
            ('Wide', [(1000000000, 256)]*128), ('Wrap twice', [(2, 3), (0, 5), (7, 6)])],
            lambda r: ([(r.randint(-60, 60), r.randint(0, 40)) for _ in range(20)],)), vector=True)

    yield lab('A104.6', 'Close a shipment at every stop', 30, 'kinds limit', 'supplier',
        'At each stop report how many nonempty consecutive groups end there, contain exactly '
        'kinds different suppliers and have at most limit stops. Supplier IDs are 0…31, kinds '
        'is 0…32 and limit is 0…128. Overlapping groups count separately.',
        'For a fixed end, which starts leave at most the allowed number of suppliers?',
        'Count at most kinds, then at most kinds−1. In both counts remove starts outside the length limit.',
        'Valid starts under either upper bound form a suffix. Their difference counts the exact '
        'target. Each end advances once and each start leaves once per pass.',
        """
        for (int i = 0; i < n; ++i) out[i] = 0;
        for (int pass = 0; pass < 2 && kinds > 0; ++pass) {
            int freq[32] = {0}, distinct = 0, left = 0;
            for (int end = 0; end < n; ++end) {
                if (freq[supplier[end]]++ == 0) ++distinct;
                while (distinct > kinds-pass || end-left+1 > limit)
                    if (--freq[supplier[left++]] == 0) --distinct;
                out[end] += pass ? -(end-left+1) : end-left+1;
            }
        }
        """, differential(504, _batches, [
            ('Short groups', [1, 1, 3, 1], 2, 3), ('None', [], 1, 1), ('Zero length', [31, 1], 1, 0),
            ('No supplier', [0, 2], 0, 2), ('All equal', [31]*128, 1, 4),
            ('All suppliers', list(range(32)), 32, 32), ('Too short', [0, 1, 0], 2, 1)],
            lambda r: (r.choices(range(5), k=20), r.randint(1, 5), r.randint(2, 12))), vector=True)

    yield lab('A105.2', 'Give every ticket a boarding position', 22, 'split', 'time',
        'Two desks report ticket times in nondecreasing order within each desk. Rows before split '
        'come from desk A, the rest from B. Board earliest first. At a tie serve A before B and '
        'preserve order within each desk. For each original row return its zero-based boarding '
        'position. Times are −1000…1000 and split is 0…n.',
        'Which ticket can board next if both lines are still occupied?',
        'Keep an index for each desk. Assign the next position to the original row you choose.',
        'Writing each rank at the chosen row gives a map from input to output position. Use ≤ '
        'when choosing A. A strict comparison puts B first on ties.',
        """
        int a = 0, b = split;
        for (int pos = 0; pos < n; ++pos) {
            if (a < split && (b == n || time[a] <= time[b])) out[a++] = pos;
            else out[b++] = pos;
        }
        """, differential(505, _rank, [
            ('Across desks', [1, 4, 4, 1, 3], 3), ('None', [], 0), ('Only B', [-1, -1, 4], 0),
            ('Only A', [0, 1], 2), ('Ties', [8]*10, 5), ('B first', [5, 8, 1, 2, 3], 2)], _two_batches),
        vector=True)

    yield lab('A107.5', 'Find short periods that balance', 25, 'target limit', 'delta',
        'Count nonempty contiguous periods with total change exactly target and length at most '
        'limit. The changes can be negative. Each delta is −10…10, target is −1280…1280 and '
        'limit is 0…128. Different boundaries count separately.',
        'A period matches when the total before it differs from the running total by target.',
        'Count eligible earlier totals. Remove one occurrence when its boundary becomes too old.',
        'Before counting periods ending at j, keep exactly the starts from max(0,j−limit) through '
        'j−1. Storing counts preserves repeated totals. Query before inserting the new boundary.',
        """
        int p[129] = {0}, count[2561] = {0};
        long long answer = 0;
        count[1280] = 1;
        for (int j = 1; j <= n; ++j) {
            p[j] = p[j-1] + delta[j-1];
            if (j > limit) --count[p[j-limit-1]+1280];
            int want = p[j] - target + 1280;
            if (want >= 0 && want <= 2560) answer += count[want];
            ++count[p[j]+1280];
        }
        return answer;
        """, differential(507, lambda a, t, k: sum(sum(a[i:j]) == t for j in range(1, len(a)+1)
                                                   for i in range(max(0, j-k), j)), [
            ('Repeated totals', [2, -2, 2, -2, 0], 0, 3), ('Empty', [], 0, 4),
            ('Expired', [1, 2, 3], 6, 2), ('Zero length', [0, 0], 0, 0),
            ('First entry', [3], 3, 1), ('Many', [0]*128, 0, 128), ('Wide', [-10]*128, -1280, 128)],
            lambda r: (r.choices(range(-3, 4), k=22), r.randint(-6, 6), r.randint(1, 12))))

    yield lab('A108.6', 'Report displaced records', 28, 'capacity', 'op key',
        'A store starts empty with capacity 0…16. Op 0 reads a key and makes it most recent. '
        'A missing key enters if capacity is positive. An insertion into a full store displaces '
        'the least recently read resident. Op 1 removes the named key if present. Report the '
        'displaced key for each forced eviction and −1 for all other events, including removals. '
        'Keys are 0…255.',
        'What changes if a removal refers to a missing key? What if the next read is a hit?',
        'Keep one ordered list of distinct residents. Remove an existing occurrence before a promotion.',
        'A valid hit never displaces another key. Explicit removal only creates a vacant slot. '
        'With at most sixteen residents, shifting the short list is sufficient.',
        """
        int list[16], used = 0;
        for (int i = 0; i < n; ++i) {
            out[i] = -1;
            int at = 0;
            while (at < used && list[at] != key[i]) ++at;
            if (at < used) {
                for (int j = at+1; j < used; ++j) list[j-1] = list[j];
                --used;
            }
            if (op[i] == 1 || !capacity) continue;
            if (used == capacity) {
                out[i] = list[0];
                for (int j = 1; j < used; ++j) list[j-1] = list[j];
                --used;
            }
            list[used++] = key[i];
        }
        """, differential(508, _cache, [
            ('Hit and evict', [(0, 4), (0, 2), (0, 4), (0, 7)], 2),
            ('Remove', [(0, 1), (0, 2), (1, 1), (0, 3), (0, 4)], 2),
            ('No room', [(0, 0), (0, 5)], 0), ('Empty', [], 3),
            ('Missing', [(1, 0), (0, 7), (1, 5), (0, 255)], 1),
            ('Full', [(0, i) for i in range(17)], 16)],
            lambda r: ([(int(r.random() < .25), r.randrange(8)) for _ in range(40)], r.randint(1, 6))),
        vector=True)

    yield lab('A109.4', 'Date the current record', 24, '', 'reading',
        'After each integer reading report the length of the longest consecutive suffix whose '
        'last reading is strictly greater than all its predecessors in that suffix. The current '
        'reading counts. A tie stops the suffix. Values are −10⁹…10⁹.',
        'Find the nearest earlier position that can stop the suffix.',
        'When a higher value arrives, an earlier lower value can never be the nearest blocker again.',
        'Keep potential blockers in decreasing order, retaining ties. Removing strictly lower '
        'values leaves the nearest greater or equal reading on top.',
        """
        int stack[128], used = 0;
        for (int i = 0; i < n; ++i) {
            while (used && reading[stack[used-1]] < reading[i]) --used;
            out[i] = i - (used ? stack[used-1] : -1);
            stack[used++] = i;
        }
        """, differential(509, lambda a: [i-max((j for j in range(i) if a[j] >= value), default=-1)
                                          for i, value in enumerate(a)], [
            ('Equal peak', [5, 2, 4, 5, 8]), ('No readings', []), ('Single', [0]),
            ('Every day', list(range(128))), ('Always lower', [3, 2, 1]), ('All equal', [-4]*11)],
            lambda r: (r.choices(range(-10, 11), k=24),)), vector=True)


    yield lab('A110.5', 'Locate the first overload', 21, '', 'start end load',
        'Each booking draws load units at integer times from start through end−1. Return the '
        'earliest time at which the combined draw is greatest. Return −1 for no bookings. Rows '
        'may arrive in any order, with 0 ≤ start < end ≤ 100 and 1 ≤ load ≤ 10⁹.',
        'When one booking ends exactly as another starts, which load counts at that time?',
        'Record all changes at a boundary together. Keep the earliest position of the best total.',
        'Add each load at its start and subtract it at its exclusive end. Check the running total '
        'once per time. A strict improvement test preserves the first peak.',
        """
        long long change[101] = {0}, now = 0, peak = 0;
        int first = -1;
        for (int i = 0; i < n; ++i) {
            change[start[i]] += load[i];
            change[end[i]] -= load[i];
        }
        for (int t = 0; t < 100; ++t) {
            now += change[t];
            if (now > peak) { peak = now; first = t; }
        }
        return first;
        """, differential(510, _peak, [
            ('Heavy arrival', [(1, 4, 1), (2, 3, 3), (4, 5, 8)]), ('No bookings', []),
            ('One handoff', [(1, 3, 8), (3, 6, 8)]), ('Late start', [(99, 100, 1)]),
            ('Wide', [(1, 5, 1000000000)]*4 + [(0, 1, 999999999)]),
            ('Peak inside', [(1, 5, 4), (0, 2, 4), (2, 4, 6)])],
            lambda r: ([(a, a+r.randint(1, 9), r.randint(1, 9))
                        for a in r.choices(range(30), k=12)],)))

    yield lab('A111.2', 'Split a crate between two crews', 24, '', 'weight',
        'Divide all labelled parcels into two nonempty groups of equal total weight. Return the '
        'number of different divisions. Swapping the two groups gives the same division. Equal '
        'weights still have distinct row numbers. Each weight is 0…100.',
        'How could the first parcel distinguish one group without counting a division twice?',
        'Place parcel zero in the first group. Count assignments of the remaining parcels and '
        'remember whether the other group received any.',
        'Every unordered division has one orientation in which parcel zero goes left. Forcing '
        'that choice accounts for complements. Zero-weight parcels still affect nonemptiness.',
        """
        int count = 0;
        if (n < 2) return 0;
        for (unsigned right = 1; right < (1u << (n-1)); ++right) {
            int diff = weight[0];
            for (int i = 1; i < n; ++i)
                diff += (right & (1u << (i-1))) ? -weight[i] : weight[i];
            count += diff == 0;
        }
        return count;
        """, differential(511, lambda a: sum(2*sum(t) == sum(a) for k in range(1, len(a))
                                              for t in combinations(a, k)) // 2, [
            ('Four labels', [1, 1, 1, 1]), ('No split', []), ('Single', [0]),
            ('Zeroes', [0]*6), ('Zero can join either', [1, 0, 1]), ('Odd total', [2, 3]),
            ('No equal split', [7, 2, 1])],
            lambda r: (r.choices(range(10), k=11),)), limit=16)

    yield lab('A112.4', 'Find a relay along the cable', 28, 'a b steps', 'parent',
        'Node zero has parent −1. Every other row names a smaller parent index. Each link works '
        'both ways. Start at node a, follow the unique simple path to b and report the node after '
        'exactly steps links, or −1 if the path ends sooner. Both endpoints are 0…n−1 and steps '
        'is 0…128. Step zero stays at a.',
        'List the chains from both endpoints to the root. Which part do they share?',
        'Remove the common suffix of those chains. Keep one copy of the junction, then walk '
        'the second chain backwards.',
        'The last shared node removed is the deepest common ancestor. The two unshared parts '
        'and one junction form the path, including the case where one endpoint is that junction.',
        """
        (void)n;
        int x[128], y[128], i = 0, j = 0;
        for (int v = a; v >= 0; v = parent[v]) x[i++] = v;
        for (int v = b; v >= 0; v = parent[v]) y[j++] = v;
        while (i && j && x[i-1] == y[j-1]) { --i; --j; }
        if (steps > i+j) return -1;
        if (steps <= i) return x[steps];
        return y[j-(steps-i)];
        """, differential(512, _route, [
            ('Cross the root', [-1, 0, 0, 1, 2], 3, 4, 3), ('Same node', [-1], 0, 0, 0),
            ('Past the end', [-1], 0, 0, 1), ('Downward', [-1, 0, 1, 2], 1, 3, 1),
            ('Upward', [-1, 0, 1, 2], 3, 1, 2), ('Inside', [-1, 0, 1, 1], 2, 3, 1),
            ('Deep', list(range(-1, 127)), 127, 0, 127)], _tree_path), minimum=1)

    yield lab('A113.2', 'Deliver with one temporary permit', 34, 'size', 'src dst',
        'Each row permits a single directed trip from src to dst. One temporary permit lets you '
        'traverse one listed trip in reverse, once in the whole journey. Return the fewest trips '
        'from 0 to size−1 or −1 if impossible. You may leave the permit unused. There are 1…32 '
        'stops numbered from zero. Loops and duplicate rows are allowed.',
        'Does arriving with a permit leave the same future choices as arriving without one?',
        'Treat (stop, permit spent) as the position. A reversed trip always leads to the spent copy.',
        'All trips have unit cost. A queue visits the two versions of each stop in increasing '
        'distance, so the first destination removed from the queue is optimal.',
        """
        int dist[64], q[64], head = 0, tail = 0;
        for (int i = 0; i < 2*size; ++i) dist[i] = -1;
        dist[0] = 0;
        q[tail++] = 0;
        while (head < tail) {
            int here = q[head++], v = here % size;
            if (v == size-1) return dist[here];
            for (int i = 0; i < n; ++i) {
                int next = -1;
                if (src[i] == v) next = dst[i] + (here-v);
                else if (dst[i] == v && here < size) next = src[i]+size;
                if (next >= 0 && dist[next] < 0) {
                    q[tail++] = next;
                    dist[next] = dist[here]+1;
                }
            }
        }
        return -1;
        """, differential(513, _hops, [
            ('Reverse in the middle', [(0, 1), (2, 1), (2, 3)], 4),
            ('Already there', [], 1), ('Disconnected', [], 3), ('Two reversals', [(2, 1), (1, 0)], 3),
            ('Save the permit', [(1, 0), (0, 2), (2, 1), (3, 1)], 4),
            ('Shortcut', [(0, 1), (1, 2), (2, 0)], 3), ('Unused', [(0, 0), (0, 1), (0, 1)], 2)],
            _links))

    yield lab('A114.1', 'Count pairs still out of reach', 26, 'size', 'a b',
        'Start with size sites (1…32), numbered from zero, and no connections. Each row opens '
        'a permanent two-way link. After each row report how many unordered pairs of distinct '
        'sites still cannot communicate through any chain. Repeated links and loops are legal.',
        'How many pairs become connected when groups of two and three sites join?',
        'Start from size·(size−1)/2. Save the population of each group before linking them.',
        'When two components meet, every member of one gains every member of the other. Subtract '
        'the product of their sizes exactly once. Links inside a component change nothing.',
        """
        int p[32], count[32], pairs = size*(size-1)/2;
        for (int i = 0; i < size; ++i) { p[i] = i; count[i] = 1; }
        for (int i = 0; i < n; ++i) {
            int x = a[i], y = b[i];
            while (x != p[x]) x = p[x];
            while (y != p[y]) y = p[y];
            if (x != y) {
                if (count[x] < count[y]) { int t = x; x = y; y = t; }
                pairs -= count[x]*count[y];
                p[y] = x;
                count[x] += count[y];
            }
            out[i] = pairs;
        }
        """, differential(514, _disconnected, [
            ('Join groups', [(0, 1), (2, 3), (0, 2)], 4), ('None', [], 5), ('Loop', [(0, 0)], 1),
            ('Repeated', [(0, 1), (1, 0), (0, 0)], 4), ('Chain', [(i, i+1) for i in range(31)], 32)],
            _links), vector=True)

    yield lab('A115.5', 'Open all stations on time', 43, 'size', 'worker post delay',
        'There are size workers and size posts, each numbered from zero (1…8 of each). A row '
        'says how many minutes a worker would need to reach a post. Send every worker to a '
        'different post using only listed options. Return the earliest minute by which all can '
        'arrive, or −1 if impossible. Delay is 0…100. Repeated options are legal.',
        'At a proposed opening minute which options can you discard?',
        'Try candidate deadlines. When finding a post for one worker, allow earlier workers to '
        'move if they can still meet that deadline.',
        'A feasible deadline stays feasible later. This solution tests the small deadline range '
        'in order and reroutes workers along alternating paths. The first complete matching wins.',
        """
        for (int limit = 0; limit <= 100; ++limit) {
            int owner[8], w;
            for (int i = 0; i < size; ++i) owner[i] = -1;
            for (w = 0; w < size; ++w) {
                int seen[8] = {0};
                if (!place(w, limit, n, worker, post, delay, owner, seen)) break;
            }
            if (w == size) return limit;
        }
        return -1;
        """, differential(515, _crew, [
            ('Reroute', [(0, 0, 1), (0, 1, 3), (1, 0, 2), (1, 1, 8)], 2),
            ('Impossible', [(0, 0, 1), (1, 0, 1)], 2), ('No jobs', [], 1),
            ('Immediate', [(0, 0, 0)], 1), ('Parallel', [(0, 0, 100), (0, 0, 4)], 1),
            ('Minimise the latest', [(0, 0, 0), (1, 1, 9), (0, 1, 6), (1, 0, 6)], 2),
            ('Deadline included', [(i, i, 100) for i in range(8)], 8)], _crew_draw),
        helpers="""
        static int place(int w, int limit, int n, const int worker[], const int post[],
                         const int delay[], int owner[], int seen[]) {
            for (int i = 0; i < n; ++i) {
                int p = post[i];
                if (worker[i] != w || seen[p] || delay[i] > limit) continue;
                seen[p] = 1;
                if (owner[p] < 0 || place(owner[p], limit, n, worker, post, delay, owner, seen)) {
                    owner[p] = w;
                    return 1;
                }
            }
            return 0;
        }
        """)

    yield lab('A116.3', 'Cover a desk around a free shift', 29, 'goal start stop', 'arrival departure',
        'Cover every instant of [0, goal) with the fewest paid shifts. One volunteer covers '
        '[start, stop) for free. Each unsorted row offers one paid shift [arrival, departure). '
        'You may use overlapping shifts. Return the minimum number paid or −1 for a gap. '
        '0 ≤ start ≤ stop ≤ goal ≤ 100. Each paid shift has 0 ≤ arrival < departure ≤ 100.',
        'When the volunteer can advance your covered boundary, what do you gain by waiting?',
        'Take a free extension whenever it helps. Otherwise choose the paid shift reaching '
        'farthest from the current covered boundary.',
        'At the first uncovered point outside the free interval a paid shift is necessary. '
        'Choosing the farthest-reaching eligible shift leaves every later option available.',
        """
        int end = 0, paid = 0;
        while (end < goal) {
            if (start <= end && end < stop) { end = stop; continue; }
            int best = end;
            for (int i = 0; i < n; ++i)
                if (arrival[i] <= end && departure[i] > best) best = departure[i];
            if (best == end) return -1;
            end = best;
            ++paid;
        }
        return paid;
        """, differential(516, _cover, [
            ('Free middle', [(6, 9), (0, 4), (3, 5)], 9, 4, 6),
            ('Already covered', [], 8, 0, 8), ('Zero', [], 0, 0, 0),
            ('Gap', [(0, 4), (7, 8)], 8, 4, 6), ('Cross both', [(0, 10)], 8, 2, 4),
            ('Free prefix', [(1, 4), (3, 9)], 7, 0, 3)],
            lambda r: ([(a, a+r.randint(1, 6)) for a in r.choices(range(11), k=8)], 12,
                       r.randint(0, 6), r.randint(6, 12))), limit=12)

    yield lab('A117.2', 'Price a repeated header', 35, '', 'byte',
        'For every length L from 1 to n, count how many times the first L bytes occur as '
        'a consecutive block anywhere in the same message. Put the count in out[L−1]. Include '
        'the original and all overlaps. A byte is an integer 0…255.',
        'Which shorter headers also match at the end of a longer match?',
        'For each length find its longest shorter border. Pass occurrence counts from longer '
        'lengths to their border lengths in descending order.',
        'Every message position ends one full prefix. All its shorter matching prefixes form '
        'a chain of borders. Passing each accumulated count to its parent counts every match once.',
        """
        int border[129] = {0};
        for (int len = 2; len <= n; ++len) {
            int b = border[len-1];
            while (b && byte[b] != byte[len-1]) b = border[b];
            border[len] = b + (byte[b] == byte[len-1]);
        }
        for (int i = 0; i < n; ++i) out[i] = 1;
        for (int len = n; len > 1; --len)
            if (border[len]) out[border[len]-1] += out[len-1];
        """, differential(517, lambda a: [sum(a[i:i+k] == a[:k] for i in range(len(a)-k+1))
                                          for k in range(1, len(a)+1)], [
            ('Overlaps', [1, 2, 1, 2, 1]), ('None', []), ('One', [255]), ('Repeated', [0]*128),
            ('Break', [1, 1, 2, 1, 1, 1, 2]), ('Distinct', list(range(12)))],
            lambda r: (r.choices(range(3), k=30),)), vector=True)

    def dispatch(rows):
        tickets, answer = [], []
        for op, x in rows:
            if op == 0:
                tickets.append(x)
                tickets.sort()
                answer.append(len(tickets))
            else:
                answer.append(tickets.pop(x-1) if x <= len(tickets) else -1)
        return answer

    yield lab('A118.2', 'Dispatch the requested priority', 31, '', 'op x',
        'Start with no tickets. For op 0, insert priority x (0…63) and report the new total number '
        'of tickets. For op 1, remove and report the x-th smallest priority, counting from one '
        '(1…128). If too few tickets exist report −1 without changing anything. Duplicates count separately.',
        'A ticket rank says how many items must be reached when scanning priorities from low to high.',
        'Store frequencies by priority. Find the first cumulative total reaching the requested rank, '
        'then decrement the frequency there.',
        'Each tree cell holds the frequency of a block of priorities. Skip entire blocks that '
        'still fall short of the requested rank. A removal reverses one insertion.',
        """
        int freq[65] = {0}, total = 0;
        for (int i = 0; i < n; ++i) {
            int pos = x[i], change = 1;
            if (op[i] == 0) out[i] = ++total;
            else {
                if (x[i] > total) { out[i] = -1; continue; }
                int rank = x[i];
                pos = 0;
                for (int step = 64; step; step /= 2) {
                    int next = pos+step;
                    if (next <= 64 && freq[next] < rank) {
                        pos = next;
                        rank -= freq[next];
                    }
                }
                out[i] = pos;
                change = -1;
                --total;
            }
            for (int j = pos+1; j <= 64; j += j & -j) freq[j] += change;
        }
        """, differential(518, dispatch, [
            ('Ties', [(0, 9), (0, 2), (0, 9), (1, 2), (1, 1), (1, 2)]),
            ('Empty', []), ('No tickets', [(1, 1)]), ('High', [(0, 63), (1, 1)]),
            ('Invalid leaves intact', [(0, 0), (1, 2), (1, 1)]),
            ('Many', [(0, i) for i in range(64)]+[(1, j) for j in range(64, 0, -1)])],
            lambda r: ([(0, r.randrange(64)) if r.random() < .55 else (1, r.randint(1, 9))
                        for _ in range(40)],)), vector=True)
