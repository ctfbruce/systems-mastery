"""Changed problems for optimisation, counting and online processing."""

from functools import lru_cache
from itertools import combinations, permutations
from random import Random

from practice_labs import differential, lab


def _kits(rows, target):
    rewards = [sum(v for _, v in group) for k in range(len(rows)+1)
               for group in combinations(rows, k) if sum(w for w, _ in group) == target]
    return rewards.count(max(rewards)) if rewards else 0


def _repair(a, split):
    @lru_cache(None)
    def remaining(i, j):
        if i == split:
            return len(a) - j
        if j == len(a):
            return split - i
        cost = min(remaining(i+1, j)+1, remaining(i, j+1)+1, remaining(i+1, j+1)+(a[i] != a[j]))
        if i+1 < split and j+1 < len(a) and a[i] == a[j+1] and a[i+1] == a[j]:
            cost = min(cost, 1+remaining(i+2, j+2))
        return cost
    return remaining(0, split)


def _chains(rows):
    scores = [sum(score for _, score in chain) for k in range(1, len(rows)+1)
              for chain in combinations(rows, k)
              if all(a[0] < b[0] for a, b in zip(chain, chain[1:]))]
    return scores.count(max(scores)) if scores else 0


def _orders(cuts, length):
    # Consider sets of cuts already made, independently of the interval solution.
    @lru_cache(None)
    def remaining(placed):
        if len(placed) == len(cuts):
            return 0, 1
        options = []
        for cut in set(cuts)-placed:
            lo = max((p for p in placed if p < cut), default=0)
            hi = min((p for p in placed if p > cut), default=length)
            rest, ways = remaining(placed | {cut})
            options.append((hi-lo+rest, ways))
        best = min(cost for cost, _ in options)
        return best, sum(ways for cost, ways in options if cost == best)
    return remaining(frozenset())[1]


def _service(rows):
    adjacent = [[] for _ in rows]
    for i, (parent, _) in enumerate(rows[1:], 1):
        adjacent[i].append(parent)
        adjacent[parent].append(i)

    def cost(v, prev, depth):
        return depth*rows[v][1] + sum(cost(u, v, depth+1) for u in adjacent[v] if u != prev)

    return [cost(i, -1, 0) for i in range(len(rows))]


def _teams(a, size):
    totals = [sum(a[i*size+p] for i, p in enumerate(team))
              for team in permutations(range(size), size-1)]
    return totals.count(min(totals))


def _serial(a):
    limit = int(''.join(map(str, a)))
    if limit <= 20000:
        return sum(str(i).count('0') == 1 for i in range(limit+1))
    # The full-width stress input includes every number up to a string of nines.
    assert set(a) == {9}
    return 1 + sum((length-1)*9**(length-1) for length in range(2, len(a)+1))


def _waiver(a, jump):
    @lru_cache(None)
    def visit(i, free):
        if i == len(a)-1:
            return a[i]
        onward = range(i+1, min(i+jump+1, len(a)))
        pay = a[i] + min(visit(j, free) for j in onward)
        if i and free:
            return min(pay, min(visit(j, False) for j in onward))
        return pay
    return visit(0, True)


def _arrival(rows, size, legs):
    # Traverse actual timetables with a decreasing ticket count.
    @lru_cache(None)
    def travel(stop, time, left):
        if stop == size-1:
            return time
        if not left:
            return 1001
        return min((travel(b, arrive, left-1) for a, b, depart, arrive in rows
                    if a == stop and time <= depart), default=1001)
    answer = travel(0, 0, legs)
    return -1 if answer == 1001 else answer


def _teams_draw(r):
    n = r.randint(3, 7)
    return r.choices(range(-2, 4), k=n*(n-1)), n


def _timetable(r):
    n = r.randint(2, 6)
    times = [sorted(r.sample(range(30), 2)) for _ in range(23)]
    return [(r.randrange(n), r.randrange(n), a, b) for a, b in times], n, r.randint(1, 5)


def tasks():
    yield lab('A121.2', 'Balance a cargo manifest', 35, 'target', 'weight value',
        'Load labelled packages at most once each. The total weight must equal target exactly. '
        'Return how many subsets achieve the greatest total value at that weight. Return zero '
        'if there is no exact load. The empty load is allowed. Different row choices count '
        'separately. Weights and target are 0…100 and values are −100…100.',
        'What needs to be recorded for an exact weight that no selection can reach?',
        'Store the best value and the count attaining it. Read both old counts before combining '
        'skip and take, especially when the weight is zero.',
        'Process weights downwards to keep each label available once. A better value replaces '
        'the old count. An equal value adds its count because one family contains the new item.',
        """
        int best[101] = {0};
        long long ways[101] = {1};
        for (int i = 0; i < n; ++i) {
            for (int w = target; w >= weight[i]; --w) {
                int prev = w-weight[i];
                if (!ways[prev]) continue;
                int score = best[prev]+value[i];
                if (!ways[w] || score > best[w]) {
                    ways[w] = ways[prev];
                    best[w] = score;
                } else if (score == best[w]) ways[w] += ways[prev];
            }
        }
        return ways[target];
        """, differential(521, _kits, [
            ('Two ways', [(1, 3), (2, 5), (3, 8)], 3), ('Empty', [], 0),
            ('No exact weight', [(2, 6)], 4), ('Must lose', [(1, -2), (1, -2), (1, -4)], 1),
            ('Free choices', [(0, 0)]*12, 0), ('Ignore harmful', [(0, 7), (0, -1), (1, -3)], 1),
            ('Different labels', [(3, 10)]*6, 9)],
            lambda r: ([(r.randrange(6), r.randint(-4, 6)) for _ in range(10)], r.randint(0, 17))),
        limit=16)

    yield lab('A122.4', 'Repair one reversed pair at a time', 37, 'split', 'byte',
        'The first split bytes form a source message and the rest form a target. Process the two '
        'messages from left to right. One action may drop a source byte, insert a target byte, '
        'replace one byte, or consume two source bytes and emit them in reversed order. Each action '
        'costs one. Copying a matching byte is free. Consumed bytes cannot participate again. '
        'Return the minimum total cost. Bytes are 0…255 and split is 0…n.',
        'For a pair reversal, how many bytes have you consumed on each side?',
        'Keep the cheapest cost for each pair of processed lengths. Add a move from two rows and '
        'two columns earlier only for a crossed pair.',
        'Each final action consumes zero, one or two bytes from each side. Considering all legal '
        'last actions gives a minimum without letting adjacent swaps reuse a consumed byte.',
        """
        int d[65][65];
        for (int i = 0; i <= split; ++i) d[i][0] = i;
        for (int j = 0; j <= n-split; ++j) d[0][j] = j;
        for (int i = 1; i <= split; ++i) {
            for (int j = 1; j <= n-split; ++j) {
                int best = d[i-1][j-1] + (byte[i-1] != byte[split+j-1]);
                if (d[i-1][j]+1 < best) best = d[i-1][j]+1;
                if (d[i][j-1]+1 < best) best = d[i][j-1]+1;
                if (i >= 2 && j >= 2 && byte[i-1] == byte[split+j-2]
                    && byte[i-2] == byte[split+j-1] && d[i-2][j-2]+1 < best)
                    best = d[i-2][j-2]+1;
                d[i][j] = best;
            }
        }
        return d[split][n-split];
        """, differential(522, _repair, [
            ('Crossed', [1, 2, 3, 2, 1, 3], 3), ('Two swaps', [1, 2, 3, 4, 2, 1, 4, 3], 4),
            ('No reuse', [3, 1, 1, 2, 3], 2), ('Both empty', [], 0),
            ('Only target', [255, 0], 0), ('Only source', [9, 0, 1], 3),
            ('Same', [7, 7, 7, 7], 2)],
            lambda r: (r.choices(range(4), k=19), r.randint(6, 13))), limit=64)

    yield lab('A123.4', 'Count the best paying tours', 36, '', 'height reward',
        'Choose a nonempty sequence of rows in original order. Heights must increase strictly. '
        'Rows may be skipped. Maximise total reward. Return the number of optimal sequences, '
        'counting distinct choices of row indices separately. Return zero if n is zero. '
        'Both height and reward are −100…100.',
        'A single row is a legal tour even if every reward is negative.',
        'For each final row, begin with the one-row tour. Extend tours from lower rows, replacing '
        'the count on an improvement and adding counts on ties.',
        'Families ending at different rows are disjoint. A zero-reward extension may preserve '
        'an optimum and create an additional tour. Include both in the count.',
        """
        int best[16], top = INT_MIN;
        long long ways[16], count = 0;
        for (int i = 0; i < n; ++i) {
            best[i] = reward[i];
            ways[i] = 1;
            for (int j = 0; j < i; ++j) if (height[j] < height[i]) {
                int score = best[j]+reward[i];
                if (score > best[i]) { best[i] = score; ways[i] = ways[j]; }
                else if (score == best[i]) ways[i] += ways[j];
            }
            if (best[i] > top) { top = best[i]; count = ways[i]; }
            else if (best[i] == top) count += ways[i];
        }
        return count;
        """, differential(523, _chains, [
            ('Same hill', [(1, 5), (1, 5), (2, 1)]), ('No trip', []),
            ('All losses', [(1, -1), (2, -1), (3, -7)]), ('Zero helps', [(1, 0), (2, 5), (3, 0)]),
            ('Skip', [(4, 8), (2, 4), (3, 3), (1, 8)]), ('All free', [(i, 0) for i in range(12)])],
            lambda r: ([(r.randint(-5, 6), r.randint(-3, 3)) for _ in range(10)],)), limit=16)

    yield lab('A124.3', 'Count equally cheap workshop plans', 52, 'length', 'cut',
        'Each row is a distinct cut position strictly inside a bar of length 1…10000, in arbitrary '
        'order. Make every cut once. A cut costs the current length of the piece it divides. '
        'Return the number of distinct chronological orders with minimum total cost. Operations '
        'on separate pieces in different orders count separately. There is one empty plan.',
        'If you know the first cut, the remaining cuts on the two sides are independent.',
        'Combine the best counts on each side. For a left sequence with L cuts and a right '
        'sequence with R cuts, choose which L of the L+R remaining time slots go to the left.',
        'Sort the positions and try each first cut within every interval. Multiply the two '
        'optimal counts by the number of interleavings. Add tied first-cut choices. The '
        'small binomial table counts interleavings without enumerating permutations.',
        """
        int p[11] = {0}, cost[11][11] = {{0}}, ways[11][11] = {{0}}, choose[10][10] = {{0}};
        for (int i = 0; i < n; ++i) {
            int j = i+1;
            while (j > 1 && p[j-1] > cut[i]) { p[j] = p[j-1]; --j; }
            p[j] = cut[i];
        }
        p[n+1] = length;
        for (int i = 0; i <= n; ++i) {
            ways[i][i+1] = 1;
            choose[i][0] = choose[i][i] = 1;
            for (int j = 1; j < i; ++j) choose[i][j] = choose[i-1][j-1] + choose[i-1][j];
        }
        for (int width = 2; width <= n+1; ++width) {
            for (int l = 0, r = width; r <= n+1; ++l, ++r) {
                cost[l][r] = INT_MAX;
                for (int m = l+1; m < r; ++m) {
                    int score = cost[l][m]+cost[m][r]+p[r]-p[l];
                    int count = ways[l][m]*ways[m][r]*choose[width-2][m-l-1];
                    if (score < cost[l][r]) { cost[l][r] = score; ways[l][r] = count; }
                    else if (score == cost[l][r]) ways[l][r] += count;
                }
            }
        }
        return ways[0][n+1];
        """, differential(524, _orders, [
            ('Both sides', [6, 2, 4], 8), ('No cuts', [], 10), ('One', [1], 2),
            ('Tied starts', [2, 8], 10), ('Unique', [2, 3], 10), ('Symmetric', list(range(1, 10)), 10)],
            lambda r: (r.sample(range(1, 20), 7), 20)), limit=9)

    yield lab('A125.4', 'Price the service at each site', 38, '', 'parent demand',
        'Each site sends demand requests, 0…10⁹. A request costs one per link travelled to the '
        'single service site. For every candidate site report the combined cost of all requests '
        'if the service is placed there. Links work both ways. Site 0 has parent −1. Other '
        'sites have smaller parent IDs.',
        'Moving the service across one edge saves one hop for some requests and adds one for all others.',
        'Sum demand below each site first. The change when moving to a child is the total demand '
        'minus twice that child’s subtree demand.',
        'A reverse pass collects requests and payments for the root location. The forward pass '
        'prices each child from its parent. Counts and costs can both exceed a signed 32-bit word.',
        """
        long long below[128];
        for (int i = 0; i < n; ++i) below[i] = demand[i];
        out[0] = 0;
        for (int i = n-1; i > 0; --i) {
            out[0] += below[i];
            below[parent[i]] += below[i];
        }
        for (int i = 1; i < n; ++i) out[i] = out[parent[i]] + below[0]-2*below[i];
        """, differential(525, _service, [
            ('Idle root', [(-1, 0), (0, 1), (0, 8)]), ('Single', [(-1, 6)]),
            ('All idle', [(-1, 0), (0, 0)]), ('Branch', [(-1, 5), (0, 2), (1, 1), (0, 4)]),
            ('Wide', [(i-1, 1000000000) for i in range(128)])],
            lambda r: ([(-1, 3)] + [(r.randrange(i), r.randrange(10)) for i in range(1, 18)],)),
        minimum=1, vector=True)

    yield lab('A126.2', 'Count ways to leave one bay free', 40, 'size', 'price',
        'Assign size−1 vehicles to distinct bays out of size bays (2…8). One bay stays unused. '
        'The input contains exactly n = (size−1)·size prices, first all bay prices for vehicle 0, '
        'then vehicle 1 and so on. Each price is −1000…1000. Return how many assignments achieve '
        'the lowest total price. Both vehicles and bays are distinct.',
        'How many vehicles have been parked if you know which bays are already occupied?',
        'Track a minimum and a count for each occupied set. Compare all final sets missing one bay.',
        'A used set fixes the next vehicle number. Each transition adds one unused bay. '
        'Equal-cost transitions add their counts, including ties between different spare bays.',
        """
        (void)n;
        int full = (1 << size)-1, cost[256] = {0}, ways[256] = {1};
        int best = INT_MAX, count = 0;
        for (int s = 0; s < full; ++s) {
            if (!ways[s]) continue;
            int v = 0;
            for (int bits = s; bits; bits &= bits-1) ++v;
            if (v == size-1) {
                if (cost[s] < best) { best = cost[s]; count = ways[s]; }
                else if (cost[s] == best) count += ways[s];
                continue;
            }
            for (int b = 0; b < size; ++b) if (!(s & (1 << b))) {
                int next = s | (1 << b), value = cost[s] + price[v*size+b];
                if (!ways[next] || value < cost[next]) { cost[next] = value; ways[next] = ways[s]; }
                else if (value == cost[next]) ways[next] += ways[s];
            }
        }
        return count;
        """, differential(526, _teams, [
            ('Two cheapest', [1, 1, 9, 1, 1, 9], 3), ('All tied', [0]*56, 8),
            ('Single', [-4, 3], 2), ('Either', [1, 1], 2),
            ('Competing bids', [0, 9, 2, 0, 1, 3], 3)], _teams_draw), minimum=2, limit=56)

    yield lab('A127.2', 'Count labels with one zero', 39, '', 'digit',
        'The rows give one decimal upper bound, most significant digit first. Input digits '
        'are 0…9 and may include padding zeroes. Count integers from zero through the bound '
        'inclusive whose ordinary decimal spelling contains exactly one zero. The spelling '
        'of zero is a single zero.',
        'Separate padding from digits in a number that has already begun.',
        'Record whether you have used a significant digit, encountered a real zero, and stayed '
        'at the upper bound. Reject a second real zero. Handle the all-padding path once.',
        'A leading zero keeps the number unstarted. A later zero changes the number of actual '
        'zeroes. Reserve one count for the integer zero and sum all positive one-zero endings.',
        """
        long long ways[2][2][2] = {{{0}}};
        ways[1][0][0] = 1;
        for (int i = 0; i < n; ++i) {
            long long next[2][2][2] = {{{0}}};
            for (int t = 0; t <= 1; ++t)
                for (int started = 0; started <= 1; ++started)
                    for (int zero = 0; zero <= 1; ++zero)
                        for (int d = 0; d <= (t ? digit[i] : 9); ++d) {
                            int used = zero + (started && d == 0);
                            if (used <= 1)
                                next[t && d == digit[i]][started || d][used] += ways[t][started][zero];
                        }
            memcpy(ways, next, sizeof ways);
        }
        return 1 + ways[0][1][1] + ways[1][1][1];
        """, differential(527, _serial, [
            ('Padded', [0, 1, 0]), ('Zero', [0]), ('Only padding', [0]*10),
            ('No positive hits', [9]), ('Two zeroes', [1, 0, 0]), ('Inside', [1, 0, 1]),
            ('Wide answer', [9]*10)],
            lambda r: (list(map(int, str(r.randrange(20000)).zfill(7))),)), minimum=1, limit=10)

    yield lab('A128.3', 'Spend a single travel credit', 44, 'jump', 'fee',
        'Visit the first and last stations in a line. Move forward by 1…jump rows at a time '
        '(1 ≤ jump ≤ n). Pay each visited station’s fee once, even when n is one. You may '
        'waive the fee at one visited station strictly between the endpoints. Return the '
        'minimum total cost. Each fee is 0…10⁹.',
        'At a landing, does the cheapest arrival still have the credit? Both possibilities matter.',
        'Keep separate best costs with no waiver and with at most one waiver. A new free landing '
        'can only extend an earlier path that paid every fee.',
        'Two queues keep the cheapest eligible predecessors. A newer no-more-expensive arrival '
        'remains usable at least as long as an older one. Removing dominated entries makes '
        'each station enter and leave each queue at most once.',
        """
        long long cost[2][128];
        int q[2][128] = {{0}}, front[2] = {0}, end[2] = {1, 1};
        cost[0][0] = cost[1][0] = fee[0];
        for (int i = 1; i < n; ++i) {
            for (int s = 0; s < 2; ++s) {
                while (q[s][front[s]] < i-jump) ++front[s];
                cost[s][i] = cost[s][q[s][front[s]]] + fee[i];
            }
            long long waive = cost[0][q[0][front[0]]];
            if (i < n-1 && waive < cost[1][i]) cost[1][i] = waive;
            for (int s = 0; s < 2; ++s) {
                while (end[s] > front[s] && cost[s][q[s][end[s]-1]] >= cost[s][i]) --end[s];
                q[s][end[s]++] = i;
            }
        }
        return cost[1][n-1];
        """, differential(528, _waiver, [
            ('Skip the middle fare', [2, 5, 7, 3], 2), ('Single', [8], 1),
            ('Endpoints', [100, 50], 1), ('Wait', [2, 7, 1, 70, 3], 1),
            ('Direct', [0, 19, 5], 3), ('Wide', [1000000000]*128, 1),
            ('Change route', [4, 9, 50, 1, 70, 4], 2)],
            lambda r: (r.choices(range(18), k=22), r.randint(2, 7))), minimum=1)

    yield lab('A129.1', 'Make the earliest connection', 37, 'size legs', 'src dst leave arrive',
        'Start at stop 0 at time zero. Take at most legs scheduled rides (0…12) to stop size−1. '
        'Return the earliest arrival time or −1 if impossible. A ride goes from src to dst '
        'with 0 ≤ leave < arrive ≤ 1000. You can wait and may depart at your exact arrival time. '
        'Rows are unsorted. Stops are 0…size−1 with size 1…32.',
        'Two arrivals at the same stop with the same allowance of rides left differ only in time.',
        'In one round use a frozen copy of the earliest arrivals. Each ride usable from that '
        'copy can improve the next round. Carry forward earlier arrivals too.',
        'An earlier arrival can always wait. Keeping each round separate prevents several '
        'connecting rides from counting as one because of their row order.',
        """
        int best[32], next[32];
        for (int i = 0; i < size; ++i) best[i] = 1001;
        best[0] = 0;
        for (int k = 0; k < legs; ++k) {
            for (int v = 0; v < size; ++v) next[v] = best[v];
            for (int i = 0; i < n; ++i)
                if (best[src[i]] <= leave[i] && arrive[i] < next[dst[i]])
                    next[dst[i]] = arrive[i];
            for (int v = 0; v < size; ++v) best[v] = next[v];
        }
        return best[size-1] == 1001 ? -1 : best[size-1];
        """, differential(529, _arrival, [
            ('Same minute', [(1, 2, 6, 8), (0, 1, 1, 6), (0, 2, 2, 9)], 3, 2),
            ('Too late', [(0, 1, 0, 6), (1, 2, 5, 8)], 3, 2),
            ('Too many rides', [(0, 1, 0, 1), (1, 2, 1, 2)], 3, 1), ('Already home', [], 1, 0),
            ('No passes', [(0, 1, 0, 1)], 2, 0), ('No service', [], 4, 5),
            ('Stay on prior result', [(0, 1, 2, 1000)], 2, 12)], _timetable))
    yield _stream()


def _stream():
    signature = 'int report(int width, int (*read_event)(void), void (*publish)(int))'
    sample = [
        ('Replacement', [3, 4, 3, 5, 5], 3, -1), ('No data', [], 4, -1),
        ('First read fails', [0], 2, 0), ('Partial', [0, 63, 63, 1], 2, 3),
        ('Error after final row', [0], 1, 1), ('One at a time', [2, 2, 3, 4], 1, -1),
        ('Repeated sources', [2]*18, 16, -1), ('Expires', [3, 3, 4, 4, 4], 2, -1),
    ]
    rng = Random(530)
    for i in range(8):
        sample.append((f'Stream {i+1}', rng.choices(range(12), k=128), i+4, -1 if i%2 else 8*i+3))
    cases = []
    for label, events, width, fault in sample:
        data = ' '.join(map(str, [len(events), width, fault, *events]))
        visible = len(events) if fault == -1 else fault
        counts = [len(set(events[max(0, i-width):i])) for i in range(1, visible+1)]
        cases.append((label, data, '\n'.join(map(str, [*counts, visible if fault == -1 else -1]))))
    return dict(kind='code', skill='A130.5', title='Publish a live receiver count', minutes=42,
                difficulty='Advanced', evidence={'A130.5': ['implementation']}, privateChecks=True,
                prompt=(
                    'Call read_event() until it returns −1 for a clean end or −2 for an error. Each '
                    'ordinary result is a receiver ID from 0 to 63. Immediately call publish(count) '
                    'once with the number of distinct IDs among the most recent width events, '
                    'including this event. Use all events so far if fewer have arrived. Publish '
                    'before reading again. Never publish a terminal status or read after it.\n\n'
                    'Return the number of published rows on clean completion or −1 on error. Keep '
                    'earlier publications on error. The number of events is unknown to your function. '
                    'Width is 1…16. Use storage independent of the stream length.\n\n'
                    'Run takes n (0…128), width, fault, then n IDs. A fault of −1 indicates a clean '
                    'stream. Otherwise the reader fails after exactly fault events (0…n). The '
                    'driver prints each publication and then your return value. Checks verify '
                    'the values and callback order. Explain the storage bound separately.'),
                hints=['What information tells you whether a departing ID has another copy in the last few events?',
                       'Keep the last width IDs in a ring. Update the number present when a frequency '
                       'reaches zero or leaves zero. Test for a terminal status before indexing.'],
                explain='Store at most sixteen IDs and one count per possible ID. Each new event '
                        'replaces at most one old event. The number of active IDs changes only at '
                        'zero crossings. Both terminal statuses end the loop immediately.',
                cases=cases, examples=cases[:1], starter=signature+' {\n}\n',
                solution=signature+r""" {
    int ring[16], freq[64] = {0}, distinct = 0, count = 0;
    for (;;) {
        int id = read_event();
        if (id < 0) return id == -1 ? count : -1;
        int at = count % width;
        if (count >= width && --freq[ring[at]] == 0) --distinct;
        ring[at] = id;
        if (freq[id]++ == 0) ++distinct;
        publish(distinct);
        ++count;
    }
}
""", harness=r"""
#include <stdio.h>
#include <stdlib.h>
static int sm_rows, sm_events[128], sm_fail_after, sm_pos, sm_due, sm_closed;
static int sm_read_one(void) {
    if (sm_closed) { puts("Read after terminal status"); exit(1); }
    if (sm_due) { puts("Publish before reading another event"); exit(1); }
    if (sm_pos == sm_fail_after) { sm_closed = 1; return -2; }
    if (sm_pos == sm_rows) { sm_closed = 1; return -1; }
    sm_due = 1;
    return sm_events[sm_pos++];
}
static void sm_publish_one(int value) {
    if (!sm_due) { puts("Publish exactly once per event"); exit(1); }
    printf("%d\n", value);
    sm_due = 0;
}
int main(void) {
    int width;
    if (scanf("%d%d%d", &sm_rows, &width, &sm_fail_after) != 3 || sm_rows < 0 || sm_rows > 128 ||
        width < 1 || width > 16 || sm_fail_after < -1 || sm_fail_after > sm_rows) return 2;
    for (int i = 0; i < sm_rows; ++i)
        if (scanf("%d", &sm_events[i]) != 1 || sm_events[i] < 0 || sm_events[i] > 63) return 2;
    int status = report(width, sm_read_one, sm_publish_one);
    if (!sm_closed || sm_due) { puts("Read through a terminal status"); return 1; }
    printf("%d\n", status);
    return 0;
}
""")
