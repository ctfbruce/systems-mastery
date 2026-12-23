"""Algorithms. Compare optimised C submissions with small independent oracles."""
from functools import lru_cache
from itertools import combinations, permutations

from algorithm_tasks import work_limited

from . import differential, lab


def spans(a):
    for i in range(len(a)):
        for j in range(i + 1, len(a) + 1):
            yield a[i:j]


def pieces(a):
    for size in range(len(a) + 1):
        yield from combinations(a, size)


def graph(rng):
    v = rng.randint(1, 9)
    return [(rng.randrange(v), rng.randrange(v)) for _ in range(rng.randrange(24))], v


def tasks():
    yield lab('A104.6', 'Batches with exactly k senders', 30, 'k', 'sender',
        'Count nonempty contiguous batches containing exactly k distinct senders. '
        'IDs and k are in 0…31. Aim for linear time.',
        'How many windows ending here contain at most k senders?',
        'Compute that count twice, using budgets k and k − 1. Handle k = 0 first.',
        'Every interval counted under the smaller budget also appears under the larger. '
        'Subtracting removes precisely the intervals with too few senders.',
        """
        long long total = 0;
        for (int pass = 0; pass < 2 && k > 0; ++pass) {
            int freq[32] = {0}, left = 0, distinct = 0;
            for (int r = 0; r < n; ++r) {
                if (freq[sender[r]]++ == 0) ++distinct;
                while (distinct > k - pass) {
                    if (--freq[sender[left++]] == 0) --distinct;
                }
                total += (pass ? -1 : 1) * (r - left + 1);
            }
        }
        return total;
        """, differential(104, lambda a, k: sum(len(set(w)) == k for w in spans(a)), [
            ('A repeated sender', [1, 2, 1, 3], 2), ('Empty', [], 1),
            ('Zero budget', [2, 1], 0), ('One long run', [31]*128, 1),
            ('All different', list(range(31)), 31), ('Too few', [4, 4, 5], 3)],
            lambda r: (r.choices(range(6), k=22), r.randrange(7))))

    yield lab('A107.5', 'Count balanced ledger intervals', 25, 'target', 'delta',
        'A ledger contains changes of −10…10. Count nonempty contiguous intervals whose net '
        'change equals target (−1280…1280). Aim for a single pass.',
        'Include the balance before the first entry.',
        'For current balance b look up b − target before recording b. Check the table bounds.',
        'One prefix can occur at several earlier positions. Its frequency counts all possible starts.',
        """
        int freq[2561] = {0}, sum = 0, hits = 0;
        freq[1280] = 1;
        for (int i = 0; i < n; ++i) {
            sum += delta[i];
            int at = 1280 + sum - target;
            if (at >= 0 && at <= 2560) hits += freq[at];
            ++freq[1280 + sum];
        }
        return hits;
        """, differential(107, lambda a, t: sum(sum(w) == t for w in spans(a)), [
            ('Repeated balance', [2, -2, 0, 2], 0), ('First entry', [-7], -7),
            ('Empty', [], 0), ('All starts', [0]*128, 0), ('High end', [10]*128, 1280),
            ('Low end', [-10]*128, -1280), ('Outside table', [-10]*128, 1280)],
            lambda r: (r.choices(range(-4, 5), k=20), r.randint(-6, 6))))

    def misses(a, capacity):
        last = {}
        total = 0
        for i, key in enumerate(a):
            if key not in last or len(set(a[last[key]+1:i])) >= capacity:
                total += 1
            last[key] = i
        return total

    yield lab('A108.6', 'Protect the recently read page', 25, 'capacity', 'page',
        'Count misses in an initially empty least-recently-used cache. On every read promote '
        'the page to most recent. Evict the oldest on overflow. Capacity is 0…16, page IDs 0…255.',
        'Even a hit changes which page leaves next.',
        'Keep a short list with the newest at index zero. Only shift the part before a hit.',
        'Promoting a hit preserves the order of other entries. A full miss drops only the oldest page.',
        """
        int recent[16], size = 0, misses = 0;
        for (int i = 0; i < n; ++i) {
            int pos = 0;
            while (pos < size && recent[pos] != page[i]) ++pos;
            if (pos == size) {
                ++misses;
                if (!capacity) continue;
                if (size < capacity) ++size;
                pos = size - 1;
            }
            for (int j = pos; j > 0; --j) recent[j] = recent[j - 1];
            recent[0] = page[i];
        }
        return misses;
        """, differential(108, misses, [
            ('Hit changes victim', [1, 2, 1, 3, 1], 2), ('No storage', [1, 1, 1], 0),
            ('Cold', [], 8), ('Single slot', [255, 255, 0, 255], 1),
            ('Wrap', list(range(16))*8, 16)], lambda r: (r.choices(range(8), k=60), r.randrange(9))))

    yield lab('A109.4', 'Wait for a strictly higher reading', 20, '', 'value',
        'For each signed int reading report the distance to the next strictly higher reading, '
        'or zero if none arrives. Aim for linear time.',
        'Keep indices of readings whose answers are still unknown.',
        'An equal value leaves the earlier index waiting. Resolve smaller values from the top.',
        'Each index is pushed once and popped at most once. Pending values decrease or tie.',
        """
        int stack[128], top = 0;
        for (int i = 0; i < n; ++i) {
            while (top && value[stack[top - 1]] < value[i]) {
                int prev = stack[--top];
                out[prev] = i - prev;
            }
            out[i] = 0;
            stack[top++] = i;
        }
        """, differential(109, lambda a: [next((j-i for j in range(i+1, len(a)) if a[j] > x), 0)
                                             for i, x in enumerate(a)], [
            ('Equal plateau', [3, 3, 1, 4, 4]), ('One', [-1]), ('Descending', list(range(128, 0, -1))),
            ('Signed extremes', [-2**31, 2**31-1]), ('Whole stack', [5, 4, 3, 2, 7])],
            lambda r: (r.choices(range(-8, 8), k=48),)), vector=True, minimum=1)

    def intervals(r):
        a = [(r.randrange(16), r.randint(1, 12)) for _ in range(r.randrange(11))]
        return [(s, s+d) for s, d in a]

    yield lab('A110.5', 'Size the dispatch pool', 20, '', 'start end',
        'Each job holds a worker on [start, end). Find the minimum pool size for this unsorted '
        'list. Times are integers with 0 ≤ start < end ≤ 1000.',
        'What happens when a worker leaves exactly as a job arrives?',
        'Combine all changes at the same tick before measuring occupancy.',
        'A difference array implements the event sweep. Processing a whole tick together permits immediate reuse.',
        """
        int change[1001] = {0}, live = 0, peak = 0;
        for (int i = 0; i < n; ++i) {
            ++change[start[i]];
            --change[end[i]];
        }
        for (int t = 0; t <= 1000; ++t) {
            live += change[t];
            if (live > peak) peak = live;
        }
        return peak;
        """, differential(110, lambda a: max((sum(s <= t < e for s, e in a) for t, _ in a), default=0), [
            ('Same tick', [(4, 9), (0, 4), (2, 6)]), ('Idle', []), ('Twins', [(0, 1000)]*128),
            ('Back to back', [(1, 2), (0, 1)]), ('Nested', [(1, 5), (3, 4), (2, 5)])],
            lambda r: (intervals(r),)))

    def ancestor(parent, a, b):
        path = set()
        while a != -1:
            path.add(a)
            a = parent[a]
        while b not in path:
            b = parent[b]
        return b

    def tree(r):
        n = r.randint(1, 80)
        return [-1] + [r.randrange(i) for i in range(1, n)], r.randrange(n), r.randrange(n)

    yield lab('A112.4', 'Find the closest shared folder', 20, 'a b', 'parent',
        'Return the deepest common ancestor of node IDs a and b in 0…n−1. A node is its own '
        'ancestor. Node 0 has parent −1 and each other parent is a smaller index.',
        'Compare depths before walking upward together.',
        'Alternatively, the larger ID cannot be the ancestor of the smaller one.',
        'A parent always has a smaller ID. Advancing only the larger ID therefore never skips the answer.',
        """
        (void)n;
        while (a != b) {
            if (a > b) a = parent[a];
            else b = parent[b];
        }
        return a;
        """, differential(112, ancestor, [
            ('Different depths', [-1, 0, 1, 1, 2], 4, 3), ('Same node', [-1, 0], 1, 1),
            ('Only root', [-1], 0, 0), ('Root split', [-1, 0, 0, 1, 2], 3, 4),
            ('Long chain', [-1]+list(range(127)), 16, 127)], tree), minimum=1)

    def distance(edges, v):
        reachable = {0}
        for step in range(v):
            if v-1 in reachable:
                return step
            reachable |= {b for a, b in edges if a in reachable}
        return -1

    yield lab('A113.2', 'Fewest forwarding hops', 25, 'vertices', 'src dst',
        'Return the fewest directed hops from 0 to vertices−1, or −1 if unreachable. '
        'There are 1…32 vertices numbered from zero. Loops and duplicate edges are legal.',
        'Distinguish an unseen node from the starting node at distance zero.',
        'Mark a vertex when enqueuing it. Then at most 32 entries enter the queue.',
        'A FIFO queue explores one distance layer at a time. The first visit fixes the shortest distance.',
        """
        int queue[32] = {0}, dist[32], tail = 1;
        for (int i = 0; i < vertices; ++i) dist[i] = -1;
        dist[0] = 0;
        for (int head = 0; head < tail; ++head) {
            int u = queue[head];
            for (int i = 0; i < n; ++i) {
                if (src[i] == u && dist[dst[i]] < 0) {
                    dist[dst[i]] = dist[u] + 1;
                    queue[tail++] = dst[i];
                }
            }
        }
        return dist[vertices - 1];
        """, differential(113, distance, [
            ('Shortcut', [(0, 1), (1, 2), (2, 3), (0, 2)], 4), ('Self', [], 1),
            ('Wrong way', [(1, 0)], 2), ('Unreachable cycle', [(0, 1), (1, 0)], 3),
            ('Chain', [(i, i+1) for i in reversed(range(31))], 32), ('Copies', [(0, 1)]*128, 2)], graph))

    def components(edges, v):
        groups = [{i} for i in range(v)]
        for a, b in edges:
            group = next(s for s in groups if a in s)
            other = next(s for s in groups if b in s)
            if group != other:
                group.update(other)
                groups.remove(other)
            yield len(groups)

    yield lab('A114.1', 'Reconnect the islands', 25, 'vertices', 'u v',
        'Start with 1…32 isolated vertices numbered from zero. Each row adds an undirected '
        'edge. After each insertion report the number of connected components, including isolated vertices.',
        'Can a new edge always lower the count?',
        'Only join distinct roots. Repeated edges, cycles and loops leave the count unchanged.',
        'Each successful union merges two components. Keeping the smaller tree under the larger limits depth.',
        """
        int parent[32], size[32], count = vertices;
        for (int i = 0; i < vertices; ++i) { parent[i] = i; size[i] = 1; }
        for (int i = 0; i < n; ++i) {
            int a = u[i], b = v[i];
            while (a != parent[a]) a = parent[a];
            while (b != parent[b]) b = parent[b];
            if (a != b) {
                if (size[a] < size[b]) { int tmp = a; a = b; b = tmp; }
                parent[b] = a;
                size[a] += size[b];
                --count;
            }
            out[i] = count;
        }
        """, differential(114, components, [
            ('Close a triangle', [(0, 1), (1, 2), (2, 0)], 4), ('Loop', [(0, 0)], 1),
            ('Join two trees', [(0, 2), (1, 3), (2, 3), (3, 2)], 32),
            ('All vertices', [(i, i+1) for i in range(31)], 32)], graph), vector=True)

    def matching(edges, v):
        free = {0}
        for u in range(v):
            free |= {mask | (1 << b) for a, b in edges if a == u for mask in free}
        return max(mask.bit_count() for mask in free)

    yield lab('A115.5', 'Seat the largest possible crew', 40, 'size', 'worker post',
        'There are `size` workers and `size` posts (1…12 of each, numbered from zero). Each row '
        'is an allowed pair. Maximise the number of pairs with no worker or post used twice. '
        'Repeated rows are allowed. Return that maximum.',
        'A first choice may block a worker with only one option.',
        'Try to reroute the current owner of a post before giving up. Reset visited posts for each worker.',
        'A successful augmenting path frees one seat while keeping every earlier successful worker assigned.',
        """
        int owner[12];
        for (int i = 0; i < size; ++i) owner[i] = -1;
        int count = 0;
        for (int w = 0; w < size; ++w) {
            int seen[12] = {0};
            count += seat(w, n, worker, post, owner, seen);
        }
        return count;
        """, differential(115, matching, [
            ('Must reroute', [(0, 0), (0, 1), (1, 0)], 2), ('Nobody qualified', [], 12),
            ('Shared post', [(0, 0), (1, 0), (0, 0)], 2),
            ('Chain', [(i, j) for i in range(11) for j in (i, i+1)] + [(11, 0)], 12)], graph),
        helpers="""
        static int seat(int w, int n, const int worker[], const int post[], int owner[], int seen[]) {
            for (int i = 0; i < n; ++i) {
                int p = post[i];
                if (worker[i] != w || seen[p]) continue;
                seen[p] = 1;
                if (owner[p] < 0 || seat(owner[p], n, worker, post, owner, seen)) {
                    owner[p] = w;
                    return 1;
                }
            }
            return 0;
        }
        """)

    def cover(a, goal):
        for subset in pieces(a):
            if all(any(s <= t < e for s, e in subset) for t in range(goal)):
                return len(subset)
        return -1

    yield lab('A116.3', 'Keep the clinic staffed', 25, 'goal', 'start end',
        'Choose the fewest half-open shifts [start, end) covering all of [0, goal). '
        'Return −1 for a gap. Shifts are unsorted, 0 ≤ start < end ≤ 100 and goal is 0…100.',
        'Identify the leftmost instant that still needs a worker.',
        'Among shifts that can cover that instant, take the one extending furthest.',
        'Replacing the next shift of any successful cover with this choice leaves no new gap and never shortens coverage.',
        """
        int used = 0, reach = 0;
        while (reach < goal) {
            int best = reach;
            for (int i = 0; i < n; ++i)
                if (start[i] <= reach && end[i] > best) best = end[i];
            if (best == reach) return -1;
            reach = best;
            ++used;
        }
        return used;
        """, differential(116, cover, [
            ('Skip a short shift', [(0, 2), (4, 10), (0, 4), (1, 5)], 9),
            ('Tiny gap', [(0, 1), (2, 7)], 4), ('Nothing required', [], 0),
            ('Late start', [(1, 100)], 4), ('Relay', [(2, 3), (1, 2), (0, 1)], 3)],
            lambda r: (intervals(r), r.randrange(25))))

    yield lab('A117.2', 'Recover a repeated packet prefix', 25, '', 'octet',
        'For each prefix of a byte stream (0…255), report the length of its longest proper '
        'prefix that is also a suffix. Overlap is allowed. Aim for linear time.',
        'A one-byte prefix has no nonempty proper prefix.',
        'On mismatch after matching j bytes, the next candidate has length out[j−1].',
        'Each fallback reuses a shorter border. Only successful matches increase the candidate length.',
        """
        out[0] = 0;
        for (int i = 1; i < n; ++i) {
            int j = (int)out[i - 1];
            while (j && octet[i] != octet[j]) j = (int)out[j - 1];
            out[i] = j + (octet[i] == octet[j]);
        }
        """, differential(117, lambda a: [max(k for k in range(i) if a[:k] == a[i-k:i])
                                         for i in range(1, len(a)+1)], [
            ('Repeated pattern', [1, 2, 1, 2, 1, 3]), ('One', [255]), ('Overlap', [0]*128),
            ('Several fallbacks', [1, 1, 2, 1, 1, 1, 2])],
            lambda r: (r.choices(range(3), k=35),)), vector=True, minimum=1)

    def ranges(events):
        data = [0]*64
        for op, a, b in events:
            if op == 1:
                data[a] += b
                yield data[a]
            else:
                yield sum(data[a:b])

    def operations(r):
        return ([(1, r.randrange(64), r.randint(-80, 80)) if r.randrange(2) else
                 (0, *sorted([r.randrange(65), r.randrange(65)])) for _ in range(80)],)

    yield lab('A118.2', 'Maintain a live traffic counter', 30, '', 'op a b',
        'Start with 64 zero counters. For op 1 add b (−10⁹…10⁹) to counter a (0…63) and '
        'report its new value. For op 0 report the sum on [a, b), 0 ≤ a ≤ b ≤ 64. '
        'Aim for logarithmic updates and queries using a Fenwick tree. Checks compare outputs.',
        'Choose a meaning for the prefix at zero and the prefix at 64.',
        'Use one-based internal indices. Adding the lowest set bit visits update ancestors.',
        'A half-open range is the difference of two prefix sums. Use wide counters for repeated updates.',
        """
        long long tree[65] = {0};
        for (int i = 0; i < n; ++i) {
            if (op[i])
                for (int j = a[i] + 1; j <= 64; j += j & -j) tree[j] += b[i];
            int end = op[i] ? a[i] + 1 : b[i];
            out[i] = prefix(tree, end) - prefix(tree, a[i]);
        }
        """, differential(118, ranges, [
            ('Exclude right endpoint', [(1, 3, 2), (1, 4, -8), (0, 3, 4), (0, 3, 5)]),
            ('High index', [(1, 63, 1), (0, 0, 64), (0, 64, 64)]),
            ('Overflow in int', [(1, 0, 10**9)]*5 + [(0, 0, 1)]),
            ('Cancel', [(1, 1, -2), (1, 1, 2), (0, 1, 2)])], operations),
        vector=True, minimum=1, helpers="""
        static long long prefix(const long long tree[], int k) {
            long long sum = 0;
            while (k) { sum += tree[k]; k -= k & -k; }
            return sum;
        }
        """)

    yield lab('A121.2', 'Pack a rescue kit once', 25, 'capacity', 'weight value',
        'Choose a subset of the labelled items with total weight at most capacity (0…100). '
        'Each item has weight 0…100 and value −100…100. Return the greatest total value. '
        'You can take nothing. Identical rows are separate items.',
        'What would an ascending capacity loop do with one weight-two item?',
        'Process capacities from large to small. Include capacity zero for weightless items.',
        'Descending order preserves the previous item layer. A zero-weight item updates each cell just once.',
        """
        int best[101] = {0};
        for (int i = 0; i < n; ++i)
            for (int c = capacity; c >= weight[i]; --c) {
                int take = value[i] + best[c - weight[i]];
                if (take > best[c]) best[c] = take;
            }
        return best[capacity];
        """, differential(121, lambda a, cap: max(sum(v for _, v in s) for s in pieces(a)
                                                  if sum(w for w, _ in s) <= cap), [
            ('Cannot reuse', [(2, 7)], 4), ('Empty', [], 100), ('Free items', [(0, 4), (0, 5), (1, 6)], 0),
            ('Twins', [(2, 5)]*2, 4), ('Loss', [(1, -2)], 7), ('Density trap', [(6, 14), (5, 10), (5, 10)], 10)],
            lambda r: ([(r.randrange(8), r.randint(-4, 12)) for _ in range(10)], r.randrange(18))))

    def distance_to(a, split):
        @lru_cache(None)
        def cost(i, j):
            if i == split or j == len(a):
                return split-i + len(a)-j
            return min(1+cost(i+1, j), 1+cost(i, j+1), (a[i] != a[j])+cost(i+1, j+1))
        return cost(0, split)

    yield lab('A122.4', 'Repair a damaged transmission', 30, 'split', 'symbol',
        'The first split bytes are the received message. The remaining bytes are the target '
        '(0 ≤ split ≤ n). Return the fewest single-byte inserts, deletes or substitutions needed '
        'to transform the received message into the target. Bytes range from 0 to 255.',
        'Price an empty prefix against every possible other prefix.',
        'When pricing the last byte, try a deletion, insertion and diagonal match or substitution.',
        'Rows measure received prefixes and columns measure target prefixes. Every last edit comes from one of three smaller states.',
        """
        int d[129][129];
        for (int i = 0; i <= split; ++i) d[i][0] = i;
        for (int j = 0; j <= n - split; ++j) d[0][j] = j;
        for (int i = 1; i <= split; ++i)
            for (int j = 1; j <= n - split; ++j) {
                int best = d[i-1][j-1] + (symbol[i-1] != symbol[split+j-1]);
                if (d[i-1][j] + 1 < best) best = d[i-1][j] + 1;
                if (d[i][j-1] + 1 < best) best = d[i][j-1] + 1;
                d[i][j] = best;
            }
        return d[split][n - split];
        """, differential(122, distance_to, [
            ('One replacement', [1, 2, 1, 3], 2), ('Two empty', [], 0), ('Insert all', [255]*128, 0),
            ('Delete all', [1, 0, 3], 3), ('Realign', [1, 2, 3, 4, 2, 3, 4, 5], 4),
            ('Binary equality', [0, 5, 0, 5], 2)], lambda r: (r.choices(range(4), k=16), r.randrange(17))))

    def chains(a):
        for size in reversed(range(len(a)+1)):
            count = sum(all(x < y for x, y in zip(s, s[1:])) for s in combinations(a, size))
            if count:
                return count

    yield lab('A123.4', 'Count record-breaking chains', 35, '', 'value',
        'Return the number of longest strictly increasing subsequences of signed int values. '
        'Count different index choices separately. The empty sequence has one empty optimum.',
        'Two equal last values at different positions can contribute distinct chains.',
        'Keep both the best length ending at each index and the number attaining that length.',
        'A longer predecessor replaces the current count. A tied predecessor contributes a disjoint set of index choices.',
        """
        int length[60], longest = 0;
        long long count[60], answer = 1;
        for (int i = 0; i < n; ++i) {
            length[i] = 1;
            count[i] = 1;
            for (int j = 0; j < i; ++j) {
                if (value[j] >= value[i]) continue;
                if (length[j] + 1 > length[i]) {
                    length[i] = length[j] + 1;
                    count[i] = count[j];
                } else if (length[j] + 1 == length[i]) count[i] += count[j];
            }
            if (length[i] > longest) { longest = length[i]; answer = 0; }
            if (length[i] == longest) answer += count[i];
        }
        return answer;
        """, [*differential(123, chains, [
            ('Tied middle', [1, 2, 2, 3]), ('Empty', []), ('Decreasing', [5, 3, 1]),
            ('One level', [1]*8), ('Extremes', [-2**31, 0, 2**31-1])],
            lambda r: (r.choices(range(-3, 4), k=9),)),
            ('Independent pairs', [i//2 for i in range(60)], 2**30)], limit=60)

    def cuts(a, length):
        def price(order):
            edges = [0, length]
            total = 0
            for x in order:
                total += min(y for y in edges if y > x) - max(y for y in edges if y < x)
                edges.append(x)
            return total
        return min(map(price, permutations(a)))

    yield lab('A124.3', 'Choose a cutting order', 35, 'length', 'cut',
        'A rail of length 1…10000 needs all the given cuts, distinct unsorted positions strictly '
        'inside the rail. Each cut costs the current length of the piece being cut. Return the minimum total cost.',
        'What remains independent after the first cut?',
        'Sort the cut positions with both ends. Fill intervals of increasing width, trying each first interior cut.',
        'An interval without an interior cut costs zero. Otherwise pay its length once and add the two optimal subcosts.',
        """
        int p[66] = {0}, cost[66][66] = {{0}};
        for (int i = 0; i < n; ++i) {
            int j = i + 1;
            while (p[j - 1] > cut[i]) { p[j] = p[j - 1]; --j; }
            p[j] = cut[i];
        }
        p[n + 1] = length;
        for (int gap = 2; gap <= n + 1; ++gap)
            for (int l = 0; l + gap <= n + 1; ++l) {
                int r = l + gap, best = INT_MAX;
                for (int m = l + 1; m < r; ++m) {
                    int sub = cost[l][m] + cost[m][r];
                    if (sub < best) best = sub;
                }
                cost[l][r] = best + p[r] - p[l];
            }
        return cost[0][n+1];
        """, differential(124, cuts, [
            ('Unsorted marks', [7, 2, 4], 10), ('No marks', [], 9), ('Just one', [1], 10000),
            ('Close together', [1, 2, 3, 4], 100), ('Tie', [2, 8], 10)],
            lambda r: (r.sample(range(1, 25), 5), 25)), limit=64)

    def totals(parent):
        graph = [[] for _ in parent]
        for child, p in enumerate(parent):
            if p != -1:
                graph[child].append(p)
                graph[p].append(child)
        def visit(u, prev, d):
            return d + sum(visit(v, u, d+1) for v in graph[u] if v != prev)
        return [visit(i, -1, 0) for i in range(len(parent))]

    yield lab('A125.4', 'Place a replica at every possible node', 35, '', 'parent',
        'In a tree, node 0 has parent −1 and every other node has a smaller parent ID. '
        'Edges work both ways. For every node report the sum of distances in edges from that node '
        'to all nodes. Aim for two linear passes.',
        'Moving into a child makes its subtree closer. Which nodes get further away?',
        'Accumulate subtree sizes in reverse order. Their sum excluding the root equals the root cost.',
        'A child with s nodes below or including it gains n−s and saves s compared with its parent.',
        """
        int size[128];
        for (int i = 0; i < n; ++i) size[i] = 1;
        out[0] = 0;
        for (int i = n - 1; i > 0; --i) {
            size[parent[i]] += size[i];
            out[0] += size[i];
        }
        for (int i = 1; i < n; ++i)
            out[i] = out[parent[i]] + n - 2 * size[i];
        """, differential(125, totals, [
            ('Fork', [-1, 0, 1, 1]), ('Alone', [-1]), ('Star', [-1]+[0]*12),
            ('Chain', [-1]+list(range(127)))], lambda r: (tree(r)[0],)), vector=True, minimum=1)

    def assignment(a, side):
        return min(sum(a[i*side+j] for i, j in enumerate(p)) for p in permutations(range(side)))

    yield lab('A126.2', 'Allocate one console per operator', 40, 'side', 'cost',
        'There are side operators and side consoles (1…10). The n = side² costs are in row-major '
        'order by operator then console, each in −1000…1000. Minimise total cost with every operator '
        'and console used exactly once. Return that cost.',
        'What does the number of set bits in a set of used consoles tell you?',
        'Start with mask 0 at cost 0. For every free console set one new bit.',
        'For a fixed set of consoles, the next operator depends only on its size. Keep the cheapest way to reach each set.',
        """
        (void)n;
        int best[1024], end = (1 << side) - 1;
        best[0] = 0;
        for (int mask = 1; mask <= end; ++mask) best[mask] = INT_MAX;
        for (int mask = 0; mask < end; ++mask) {
            int row = 0;
            for (int m = mask; m; m &= m - 1) ++row;
            for (int j = 0; j < side; ++j) {
                int next = mask | (1 << j);
                if (next == mask) continue;
                int v = best[mask] + cost[row * side + j];
                if (v < best[next]) best[next] = v;
            }
        }
        return best[end];
        """, [*differential(126, assignment, [
            ('Greedy trap', [1, 2, 1, 100], 2), ('Negative', [-7], 1), ('Ties', [2]*9, 3)],
            lambda r: ([r.randint(-50, 50) for _ in range(25)], 5)),
            ('Full mask', [-1 if i % 11 == 0 else 2 for i in range(100)], -10, 10)], minimum=1, limit=100)

    def count_codes(digits):
        if digits == [9]*9:
            return 1 + sum(9**k for k in range(1, 10))
        bound = int(''.join(map(str, digits)))
        return sum(all(x != y for x, y in zip(str(i), str(i)[1:])) for i in range(bound+1))

    yield lab('A127.2', 'Count usable serial numbers', 40, '', 'digit',
        'Read an inclusive upper bound as decimal digits 0…9, most significant first, possibly '
        'zero-padded. Count integers from zero through the bound whose ordinary decimal representation '
        'has no identical neighbours. Count zero once. Avoid scanning every number.',
        'Distinguish padding from a zero inside a serial number.',
        'Keep the previous digit or a sentinel for “still padding”, plus whether the prefix equals the limit.',
        'Only the tight prefix must obey the current bound digit. Unstarted prefixes stay unstarted on zero.',
        """
        long long ways[2][11] = {{0}};
        ways[1][10] = 1;
        for (int i = 0; i < n; ++i) {
            long long next[2][11] = {{0}};
            for (int tight = 0; tight <= 1; ++tight)
                for (int prev = 0; prev <= 10; ++prev)
                    for (int x = 0; x <= (tight ? digit[i] : 9); ++x) {
                        if (x == prev) continue;
                        int last = prev == 10 && x == 0 ? 10 : x;
                        next[tight && x == digit[i]][last] += ways[tight][prev];
                    }
            memcpy(ways, next, sizeof ways);
        }
        long long total = 0;
        for (int j = 0; j <= 10; ++j) total += ways[0][j] + ways[1][j];
        return total;
        """, differential(127, count_codes, [
            ('First repeat', [1, 1]), ('Zero', [0]), ('Padded', [0, 0, 7]), ('Internal zero', [1, 0, 1]),
            ('Tight bound', [2, 3, 4]), ('Nine digits', [9]*9)],
            lambda r: (r.choices(range(10), k=3),)), minimum=1, limit=9)

    def jumps(a, k):
        score = [a[0]]
        for x in a[1:]:
            score.append(x + max(score[-k:]))
        return score[-1]

    yield lab('A128.3', 'Cross a line of costly relays', 35, 'k', 'score',
        'Start at row 0 and finish at row n−1. Each jump moves forward by 1…k rows (1 ≤ k ≤ n). '
        'Add the score of each visited row, including both endpoints, counted once. Scores lie in '
        '−10⁹…10⁹. Return the greatest possible total. Aim for linear time.',
        'Even an all-negative route must visit both endpoints.',
        'Keep candidate predecessor indices with decreasing best scores. Expire only indices less than i−k.',
        'A newer candidate with at least the same score remains legal for longer. Removing dominated tails is safe.',
        """
        long long best[128];
        int q[128] = {0}, first = 0, end = 1;
        best[0] = score[0];
        for (int i = 1; i < n; ++i) {
            while (q[first] < i - k) ++first;
            best[i] = score[i] + best[q[first]];
            while (end > first && best[q[end-1]] <= best[i]) --end;
            q[end++] = i;
        }
        return best[n-1];
        """, differential(128, jumps, [
            ('Skip a loss', [5, -20, 2, 3], 2), ('Single', [-8], 1), ('All losses', [-2, -3, -4, -7], 2),
            ('Wide score', [10**9]*128, 1), ('Must finish', [3, 4, -9], 3), ('Expire', [100, -4, -3, 2], 2)],
            lambda r: (r.choices(range(-15, 16), k=32), r.randint(1, 32))), minimum=1)

    def route(edges, vertices, hops):
        @lru_cache(None)
        def remaining(at, budget):
            if at == vertices-1:
                return 0
            if not budget:
                return float('inf')
            return min((w + remaining(v, budget-1) for u, v, w in edges if u == at), default=float('inf'))
        result = remaining(0, hops)
        return -1 if result == float('inf') else result

    yield lab('A129.1', 'Ship before the last departure', 35, 'vertices hops', 'src dst price',
        'Travel from vertex 0 to vertex `vertices`−1 using at most `hops` edges. Each row is a directed offer '
        'with `price` 0…1000. Return the cheapest total or −1 if impossible. Vertex IDs start at 0, '
        '`vertices` is 1…32 and `hops` is 0…32. Parallel edges and cycles are possible.',
        'Can a slightly dearer arrival leave enough hops to finish?',
        'For each hop budget relax from a frozen copy of the previous layer. Keep shorter legal routes.',
        'In-place relaxation could chain several flights in a single round. Separate layers enforce the budget.',
        """
        int price_to[32] = {0}, prev[32];
        for (int i = 1; i < vertices; ++i) price_to[i] = INT_MAX;
        for (int round = 0; round < hops; ++round) {
            memcpy(prev, price_to, sizeof prev);
            for (int i = 0; i < n; ++i) {
                if (prev[src[i]] == INT_MAX) continue;
                int cost = prev[src[i]] + price[i];
                if (cost < price_to[dst[i]]) price_to[dst[i]] = cost;
            }
        }
        int best = price_to[vertices-1];
        return best == INT_MAX ? -1 : best;
        """, differential(129, route, [
            ('Dearer prefix wins', [(0, 1, 0), (1, 2, 1), (0, 2, 9), (2, 3, 2)], 4, 2),
            ('Grounded', [(0, 1, 0)], 2, 0), ('Already there', [], 1, 0),
            ('Too many hops', [(0, 1, 1), (1, 2, 1)], 3, 1),
            ('Parallel offers', [(0, 1, 7), (0, 1, 0)], 2, 12)],
            lambda r: ([(r.randrange(6), r.randrange(6), r.randrange(50)) for _ in range(25)], 6, r.randrange(7))))

    def burst(a, budget, required):
        return min((len(w) for w in spans(a) if sum(b for _, b in w) <= budget
                    and len({s for s, _ in w}) >= required), default=-1)

    replay_cases = list(differential(130, burst, [
        ('Drop a duplicate', [(0, 8), (0, 1), (2, 2), (1, 2)], 5, 3),
        ('Empty stream', [], 10, 1), ('No space', [(63, 1)], 0, 1),
        ('Extra records', [(1, 1), (2, 1), (2, 1), (3, 1)], 4, 3),
        ('Late win', [(1, 8), (2, 9), (3, 1), (63, 1)], 2, 2),
        ('Later window is shorter', [(0, 1), (1, 1), (1, 1), (2, 1), (3, 1)], 5, 3),
        ('All sources', [(i, 1000) for i in range(64)], 64000, 64)],
        lambda r: ([(r.randrange(6), r.randint(1, 8)) for _ in range(20)], r.randrange(30), r.randint(1, 6))))
    # Keep the original output checks first, then test the work on full streams.
    # Even a search that stops at its first match needs the final row in case one.
    for label, rows, budget, required in [
        ('Work budget · last source arrives at the end',
         [(i % 7, i % 5 + 1) for i in range(127)] + [(63, 1000)], 128000, 8),
        ('Work budget · repeated evictions',
         [(i % 11, 11 - i % 11) for i in range(128)], 48, 8),
    ]:
        replay_cases.append((label, rows, burst(rows, budget, required), budget, required))

    replay = lab('A130.5', 'The smallest replay buffer', 45, 'budget required', 'source bytes',
        'A recorder must preserve one nonempty contiguous burst containing at least `required` '
        'distinct sources and at most `budget` bytes in total. Return the smallest possible number '
        'of records, or −1. Source IDs are 0…63, sizes 1…1000, `budget` 0…128000 and `required` 1…64. '
        'Use a single forward scan. Maintain the distinct count as records enter and leave.',
        'When a burst is too expensive, can keeping its oldest record ever help a later ending?',
        'Shrink while over budget or while the source requirement holds. Record valid lengths before removing.',
        'Positive sizes make an over-budget start permanently unusable. A start already used in a valid burst cannot improve its length later.',
        """
        int freq[64] = {0}, distinct = 0, left = 0, size = 0, best = n + 1;
        for (int r = 0; r < n; ++r) {
            size += bytes[r];
            if (++freq[source[r]] == 1) ++distinct;
            while (size > budget || distinct >= required) {
                if (size <= budget && r - left + 1 < best) best = r - left + 1;
                size -= bytes[left];
                if (--freq[source[left++]] == 0) --distinct;
            }
        }
        return best <= n ? best : -1;
        """, replay_cases)
    replay['version'] = 3
    # GCC 15 uses under 2,300 visits for either window direction and over 42,000
    # for restarting at every row. Leave room for different compiler releases.
    yield work_limited(replay, 16384, 'Check whether you restart the scan for each possible beginning. '
                       'Keep both endpoints moving forward and update counts as the window changes.')
