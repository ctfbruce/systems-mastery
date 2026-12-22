"""Practice on the transition from a lecture trace to an independent implementation."""

from heapq import heapify
from itertools import combinations
from random import Random

from practice_labs import differential, lab


def _compact():
    signature = 'int compact(int n, int a[])'
    arrays = [
        ('Runs', [4, 4, 8, 2, 2, 4]), ('Empty', []), ('One', [-5]), ('Repeat', [0]*128),
        ('No duplicates', list(range(-50, 50))), ('Last run', [1, -1, -1, -1]),
        ('Nonadjacent', [5, 1, 5, 1, 5]), ('Already compact', [-100, 0, 100]),
    ]
    rng = Random(601)
    for i in range(6):
        arrays.append((f'Input {i+1}', rng.choices(range(-2, 3), k=32)))
    cases = []
    for label, a in arrays:
        kept = [v for i, v in enumerate(a) if not i or v != a[i-1]]
        data = ' '.join(map(str, [len(a), *a]))
        expected = ' '.join(map(str, [len(kept), *kept]))
        cases.append((label, data, expected))
    return dict(kind='code', skill='A101.5', title='Compact a recording in its original buffer',
                minutes=16, difficulty='Foundation', evidence={'A101.5': ['implementation']},
                privateChecks=True, starter=signature+' {\n}\n',
                prompt='Keep only the first reading of each consecutive equal run. Write these '
                       'readings in order at the front of the original array a and return the '
                       'new length. The rest of the array may contain anything. Read only n '
                       'elements. Aim for one pass and constant extra storage. The checks inspect '
                       'the length and changed buffer. Explain the storage bound separately.\n\n'
                       'Run takes n (0…128) then n readings in −100…100. The driver prints the '
                       'new length and the retained readings.',
                hints=['Which value tells you whether the next reading begins a new run?',
                       'Use a counter for the next free slot. Compare with the last retained '
                       'reading only when there is one.'],
                explain='After reading i values you have retained at most i. Writing the current '
                        'reading into the next free slot cannot overwrite a later unread value.',
                cases=cases, examples=cases[:1], solution=signature+""" {
    int used = 0;
    for (int i = 0; i < n; ++i)
        if (!used || a[i] != a[used-1]) a[used++] = a[i];
    return used;
}
""", harness=r"""
#include <stdio.h>
int main(void) {
    int n, a[128] = {0};
    if (scanf("%d", &n) != 1 || n < 0 || n > 128) return 2;
    for (int i = 0; i < n; ++i)
        if (scanf("%d", &a[i]) != 1) return 2;
    int length = compact(n, a);
    if (length < 0 || length > n) { puts("Invalid retained length"); return 1; }
    printf("%d", length);
    for (int i = 0; i < length; ++i) printf(" %d", a[i]);
    putchar('\n');
    return 0;
}
""")


def tasks():
    yield ('after', 'compact',
           'A device may have space for only one recording. In 4 4 9 4, the final 4 belongs to '
           'a different run. Trace where each kept reading will be written before editing the array.',
           _compact())

    yield ('before', 'allowed-starts',
           'A batch is a consecutive group of messages. If removing the oldest message still '
           'leaves its sender in the batch, the number of senders stays the same. At each ending '
           'position, valid starts for an upper bound form one unbroken range.',
           lab('A104.5', 'Count legal starts for each ending', 19, 'limit', 'sender',
               'For every row i report the number of nonempty consecutive batches ending at i '
               'that contain at most limit different senders. Sender IDs are 0…31 and limit is '
               '0…32. For senders 4 4 2 and limit 1, report 1 2 1.',
               'Identify the earliest legal start. Every later start through i is legal too.',
               'Track the number of messages per sender. Drop from the left while over the limit.',
               'All valid starts lie between left and i. Adding these counts gives the total '
               'number of batches under a limit. Subtract two such totals to isolate an exact count.',
               """
               int count[32] = {0}, kinds = 0, left = 0;
               for (int i = 0; i < n; ++i) {
                   if (count[sender[i]]++ == 0) ++kinds;
                   while (kinds > limit)
                       if (--count[sender[left++]] == 0) --kinds;
                   out[i] = i-left+1;
               }
               """, differential(604, lambda a, k: [sum(len(set(a[j:i+1])) <= k for j in range(i+1))
                                                     for i in range(len(a))], [
                   ('One sender', [4, 4, 2], 1), ('Zero', [0, 0, 0], 0), ('No messages', [], 1),
                   ('All legal', [0, 1, 2, 3], 32), ('Several drops', [31, 31, 31, 5, 7], 2)],
                   lambda r: (r.choices(range(5), k=25), r.randint(1, 4))), vector=True))

    yield ('after', 'dispatch',
           'In a zero-based min-heap every parent is no greater than either child. The children '
           'of i are at 2i+1 and 2i+2. Removing the root leaves a hole. The last item can fill '
           'it temporarily. Which child should trade places with a parent that is too large?',
           _dispatch())

    yield ('before', 'fares',
           'Two hops of cost 2 each can beat one hop of cost 9. Maintain a tentative fare for '
           'each stop. With nonnegative edges, the cheapest unfinished stop can safely be made '
           'final. Any cheaper path would first have to reach an unfinished stop more cheaply. '
           'Start with an array of fares and a linear search for the cheapest unfinished stop.',
           _fares())

    yield ('before', 'rebates',
           'A negative fare can improve a stop after you thought it was final. A route that '
           'keeps getting cheaper must contain a cycle with a negative total cost. Only cycles '
           'reachable from the origin and able to reach the destination affect this question.',
           lab('A115.3', 'Decide whether the fare has a lower bound', 35, 'size', 'src dst fare',
               'Return 1 if repeated trips can make the fare from 0 to size−1 arbitrarily '
               'negative. Otherwise return 0, including when no route exists. Each directed '
               'trip may be reused. There are 1…16 stops numbered from zero. Fares are −1000…1000. '
               'Loops and parallel trips are allowed.',
               'With no useful negative cycle, a cheapest route can be made simple. How many '
               'edges could it then have?',
               'Relax all reachable fares repeatedly. On pass number size look for a strict '
               'improvement at a stop from which the destination can be reached.',
               'A useful strict improvement after size−1 passes witnesses a negative cycle. '
               'The reverse reachability marks discard improvements trapped away from the destination.',
               """
               int useful[16] = {0}, best[16];
               useful[size-1] = 1;
               for (int k = 0; k < size; ++k)
                   for (int i = 0; i < n; ++i)
                       if (useful[dst[i]]) useful[src[i]] = 1;
               for (int v = 0; v < size; ++v) best[v] = INT_MAX;
               best[0] = 0;
               for (int k = 0; k < size; ++k) {
                   for (int i = 0; i < n; ++i) {
                       if (best[src[i]] == INT_MAX) continue;
                       int offer = best[src[i]] + fare[i];
                       if (offer >= best[dst[i]]) continue;
                       best[dst[i]] = offer;
                       if (k == size-1 && useful[dst[i]]) return 1;
                   }
               }
               return 0;
               """, differential(615, _rebates, [
                   ('Useful cycle', [(0, 1, 5), (1, 2, -3), (2, 1, 1), (2, 3, 7)], 4),
                   ('No trip', [], 3), ('Rebate alone', [(0, 1, -1)], 2),
                   ('Unreachable', [(0, 2, 5), (1, 1, -1), (1, 2, 1)], 3),
                   ('Trapped', [(0, 1, 1), (1, 1, -1), (0, 2, 4)], 3),
                   ('Zero cycle', [(0, 1, -3), (1, 0, 3)], 2), ('Self', [(0, 0, -1)], 1),
                   ('Reverse order', [(2, 3, -1), (1, 2, -2), (0, 1, -3)], 4)],
                   lambda r: ([(r.randrange(6), r.randrange(6), r.randint(-4, 9))
                               for _ in range(12)], 6))))

    yield ('after', 'capacity',
           'A matched worker can switch posts when another worker needs the first one. The same '
           'idea applies to capacity. Sending 3 units from A to B creates permission to undo up '
           'to 3 units on a later route. Record that permission as reverse capacity.',
           lab('A115.6', 'Route the maximum transferable load', 45, 'size', 'src dst capacity',
               'Return the maximum integer load transferable from node 0 to node size−1. Each '
               'directed link can carry at most its capacity (0…1000). Intermediate nodes must '
               'send exactly as much as they receive. Parallel links contribute independently. '
               'Links can exist in both directions. There are 2…10 nodes numbered from zero. '
               'A self-loop cannot deliver additional load.',
               'Find any route with positive remaining capacity. How much can cross its narrowest link?',
               'Reduce forward capacity and add reverse capacity along the route. Look again '
               'until there is no route to the sink.',
               'When the final search fails, the reachable nodes form one side of a cut. All '
               'outgoing links across it are saturated. The cut bounds every possible transfer '
               'and certifies this answer. The tests enumerate all cuts independently.',
               """
               int room[10][10] = {{0}}, total = 0;
               for (int i = 0; i < n; ++i) room[src[i]][dst[i]] += capacity[i];
               for (;;) {
                   int parent[10], q[10], next = 0, count = 1;
                   for (int i = 0; i < size; ++i) parent[i] = -1;
                   q[0] = 0;
                   parent[0] = 0;
                   while (next < count) {
                       int u = q[next++];
                       for (int v = 0; v < size; ++v)
                           if (room[u][v] > 0 && parent[v] < 0) {
                               parent[v] = u;
                               q[count++] = v;
                           }
                   }
                   if (parent[size-1] < 0) return total;
                   int send = INT_MAX;
                   for (int v = size-1; v; v = parent[v])
                       if (room[parent[v]][v] < send) send = room[parent[v]][v];
                   for (int v = size-1; v; v = parent[v]) {
                       room[parent[v]][v] -= send;
                       room[v][parent[v]] += send;
                   }
                   total += send;
               }
               """, differential(715, _capacity, [
                   ('Two routes', [(0, 1, 2), (1, 3, 3), (0, 2, 5), (2, 3, 1)], 4),
                   ('No links', [], 2), ('Parallel', [(0, 1, 4), (0, 1, 3), (1, 0, 5)], 2),
                   ('Reroute', [(0, 1, 1), (0, 2, 1), (1, 3, 1), (1, 4, 1), (2, 3, 1),
                                (3, 5, 1), (4, 5, 1)], 6),
                   ('Loop and zero', [(0, 0, 6), (0, 1, 0)], 2),
                   ('Shared exit', [(0, 1, 4), (0, 2, 8), (1, 2, 7), (2, 3, 3)], 4),
                   ('Maximum parallel load', [(0, 1, 1000)]*128, 2)],
                   lambda r: ([(r.randrange(7), r.randrange(7), r.randint(0, 15))
                               for _ in range(21)], 7))))

    yield ('after', 'chunks',
           'A packet boundary can split a match. The useful memory is the length of the longest '
           'proper prefix of the pattern that ends the processed stream. After a full match '
           'that length may still be positive. For pattern 1 2 1, the ending 1 can start another match.',
           _chunks())

    yield ('before', 'predecessors',
           'A booking is ready to hand over the room at its end time plus cleanup time. When '
           'bookings are sorted by that ready time, every earlier booking that fits before the '
           'current one belongs to a single prefix. A tie at handover leaves no overlap.',
           lab('A120.4', 'Locate the bookings that can precede a job', 18, '', 'start end clean',
               'Rows arrive sorted by nondecreasing end + clean. For each job return the number '
               'of earlier rows that would individually finish and clear the room by this job’s '
               'start. A job may start at the exact handover time. Jobs satisfy '
               '0 ≤ start < end ≤ 1000 and 0 ≤ clean ≤ 1000.',
               'Do you need to compare with the next job’s start or with its end?',
               'Search the earlier part of the table for the first ready time greater than the '
               'current start. Its index is also the count of compatible rows.',
               'Compatibility allows equality. The resulting count identifies which earlier '
               'prefix can contribute to a schedule that accepts this job. Choosing a set from '
               'that prefix still requires checking conflicts within it.',
               """
               for (int i = 0; i < n; ++i) {
                   int lo = 0, hi = i;
                   while (lo < hi) {
                       int m = lo + (hi-lo)/2;
                       if (end[m]+clean[m] <= start[i]) lo = m+1;
                       else hi = m;
                   }
                   out[i] = lo;
               }
               """, differential(620, lambda rows: [sum(e+c <= s for _, e, c in rows[:i])
                                                    for i, (s, _, _) in enumerate(rows)], [
                   ('Cleanup', [(0, 2, 2), (3, 5, 0), (5, 6, 0)]), ('Empty', []),
                   ('Equal handover', [(0, 1, 3), (2, 4, 0), (4, 5, 0)]),
                   ('All overlap', [(0, i+1, 0) for i in range(20)]),
                   ('Earlier starts late', [(0, 1, 5), (5, 7, 0), (0, 10, 0)])],
                   lambda r: (sorted([(s, s+r.randint(1, 10), r.randrange(7))
                                      for s in r.choices(range(30), k=24)], key=lambda row: sum(row[1:])),)),
               vector=True))


def _rebates(rows, size):
    inf = float('inf')
    d = [[0 if x == y else inf for y in range(size)] for x in range(size)]
    for a, b, w in rows:
        d[a][b] = min(w, d[a][b])
    for k in range(size):
        for i in range(size):
            for j in range(size):
                d[i][j] = min(d[i][j], d[i][k]+d[k][j])
    return int(any(d[0][k] < inf and d[k][k] < 0 and d[k][-1] < inf for k in range(size)))


def _capacity(rows, size):
    def cut_cost(left):
        return sum(w for a, b, w in rows if a in left and b not in left)
    return min(cut_cost({0, *inside}) for k in range(size-1)
               for inside in combinations(range(1, size-1), k))


def _dispatch():
    signature = 'int pop_min(int n, int heap[])'
    rng = Random(610)
    heaps = [
        ('Four tasks', [1, 4, 2, 8]), ('One', [-1000]), ('Two', [-4, 7]),
        ('Equal children', [0, 2, 2, 9, 17]), ('Right smaller', [0, 4, 1, 6, 7, 2, 5]),
        ('All ties', [9]*20), ('Large', list(range(128))),
    ]
    for i in range(8):
        values = rng.choices(range(-30, 31), k=rng.randint(9, 64))
        heapify(values)
        heaps.append((f'Queue {i+1}', values))
    cases = [(name, ' '.join(map(str, [len(a), *a])), '\n'.join(map(str, sorted(a))))
             for name, a in heaps]
    return dict(kind='code', skill='A110.1', title='Remove the earliest job and restore the queue',
                minutes=25, difficulty='Intermediate', evidence={'A110.1': ['implementation']},
                privateChecks=True, starter=signature+' {\n}\n',
                prompt='Remove and return the minimum of a nonempty binary min-heap. Leave the '
                       'remaining items in a valid min-heap in heap[0..n−1), preserving duplicates. '
                       'For each nonroot position i the parent is at (i−1)/2 rounded down. '
                       'Your function is called repeatedly with the reduced size. Aim for logarithmic '
                       'work per removal. The checker inspects heap order and every extracted value.\n\n'
                       'Run takes n (1…128) followed by n valid heap entries in −1000…1000. '
                       'The driver prints each removed minimum in order.',
                hints=['Place the final element at the root. Only its path to a leaf may now violate order.',
                       'Choose the smaller child. Stop if there is no child or neither child is smaller.'],
                explain='At each level the smaller child can move up safely. Only the displaced item '
                        'needs further work. The number of levels bounds the swaps.',
                cases=cases, examples=cases[:1], solution=signature+""" {
    int first = heap[0], last = heap[--n], i = 0;
    while (2*i+1 < n) {
        int c = 2*i+1;
        if (c+1 < n && heap[c+1] < heap[c]) ++c;
        if (heap[c] >= last) break;
        heap[i] = heap[c];
        i = c;
    }
    if (n) heap[i] = last;
    return first;
}
""", harness=r"""
#include <stdio.h>
int main(void) {
    int n, heap[128];
    if (scanf("%d", &n) != 1 || n < 1 || n > 128) return 2;
    for (int i = 0; i < n; ++i)
        if (scanf("%d", &heap[i]) != 1 || (i && heap[(i-1)/2] > heap[i])) return 2;
    while (n) {
        int first = pop_min(n, heap);
        --n;
        printf("%d\n", first);
        for (int i = 1; i < n; ++i)
            if (heap[(i-1)/2] > heap[i]) { puts("Heap order broken after removal"); return 1; }
    }
    return 0;
}
""")


def _fares():
    signature = ('void fares(int n, int size, const int src[], const int dst[],\n'
                 '           const int price[], long long out[])')
    rng = Random(616)
    examples = [
        ('Improve a quote', 3, [(0, 1, 9), (0, 2, 2), (2, 1, 3)]),
        ('Only stop', 1, []), ('Disconnected', 5, [(0, 1, 2), (3, 2, 4)]),
        ('Wide', 32, [(i, i+1, 10**9) for i in range(31)]),
        ('Opposite directions', 3, [(1, 0, 1), (0, 2, 5), (1, 2, 2)]),
        ('Parallel', 4, [(0, 1, 2), (0, 1, 7), (1, 2, 0), (2, 1, 0), (2, 3, 4)]),
        ('Updates travel', 5, [(0, 1, 7), (1, 2, 8), (2, 3, 1), (0, 4, 1), (4, 1, 0)]),
    ]
    for i in range(10):
        size = rng.randint(4, 16)
        rows = [(rng.randrange(size), rng.randrange(size), rng.randrange(50)) for _ in range(3*size)]
        examples.append((f'Network {i+1}', size, rows))
    cases = []
    for label, size, rows in examples:
        # Independent oracle. Relax paths with up to one more edge per round.
        costs = [0]+[float('inf')]*(size-1)
        for _ in range(size-1):
            prev = costs.copy()
            for a, b, fare in rows:
                costs[b] = min(costs[b], prev[a]+fare)
        data = '\n'.join(['%d %d' % (len(rows), size)] + ['%d %d %d' % row for row in rows])
        expected = '\n'.join(str(-1 if v == float('inf') else v) for v in costs)
        cases.append((label, data, expected))
    return dict(kind='code', skill='A115.2', title='Calculate fares to every stop',
                minutes=35, difficulty='Advanced', evidence={'A115.2': ['implementation']},
                privateChecks=True, starter=signature+' {\n}\n',
                prompt='Implement Dijkstra’s algorithm for directed trips. Starting from stop 0, '
                       'write the minimum total fare to each stop in out[0..size), using −1 for '
                       'unreachable stops. The origin costs zero. Each trip runs from src to dst. '
                       'Zero fares, parallel trips and loops are allowed. A route may exceed a '
                       'signed 32-bit total. The checker compares every fare. Explain separately '
                       'why the cheapest unfinished stop can be finalised.\n\n'
                       'Run takes n (0…128 trips), size (1…32 stops), then n rows of src dst price. '
                       'Stops are 0…size−1 and prices are 0…10⁹. The driver prints one total per stop.',
                hints=['A fare is a tentative quote until you settle its stop. Leave unreachable '
                       'stops out of the choice and stop when none remain.',
                       'Mark the cheapest unfinished stop done. For every outgoing trip compare '
                       'the cost through this stop with the destination’s current quote.'],
                explain='Selecting the least unfinished fare works because no later edge can '
                        'lower the cost of getting to its own start. An array search plus an edge '
                        'scan per stop costs O(V² + VE) for V stops and E trips. An adjacency '
                        'list and the earlier min-heap can reduce the cost on sparse networks.',
                cases=cases, examples=cases[:1], solution=signature+""" {
    int done[32] = {0};
    for (int v = 0; v < size; ++v) out[v] = -1;
    out[0] = 0;
    for (;;) {
        int u = -1;
        for (int v = 0; v < size; ++v)
            if (!done[v] && out[v] >= 0 && (u < 0 || out[v] < out[u])) u = v;
        if (u < 0) return;
        done[u] = 1;
        for (int i = 0; i < n; ++i) if (src[i] == u) {
            long long via = out[u]+price[i];
            int v = dst[i];
            if (out[v] < 0 || via < out[v]) out[v] = via;
        }
    }
}
""", harness=r"""
#include <stdio.h>
#include <limits.h>
int main(void) {
    int n, size, src[128], dst[128], price[128];
    long long result[32];
    if (scanf("%d%d", &n, &size) != 2 || n < 0 || n > 128 || size < 1 || size > 32) return 2;
    for (int i = 0; i < n; ++i)
        if (scanf("%d%d%d", &src[i], &dst[i], &price[i]) != 3 ||
            src[i] < 0 || src[i] >= size || dst[i] < 0 || dst[i] >= size ||
            price[i] < 0 || price[i] > 1000000000) return 2;
    for (int i = 0; i < size; ++i) result[i] = LLONG_MIN;
    fares(n, size, src, dst, price, result);
    for (int i = 0; i < size; ++i) printf("%lld\n", result[i]);
    return 0;
}
""")


def _chunks():
    signature = ('int feed(int m, const int pattern[], int n, const int bytes[], int *matched)')
    samples = [
        ('Overlap across a boundary', [1, 2, 1], [(0, [1, 2]), (0, [1, 2, 1])]),
        ('Two sources', [0, 255], [(0, [0]), (1, [255]), (0, [255]), (1, [0, 255])]),
        ('Empty chunks', [7, 7], [(0, [7]), (0, []), (0, [7, 7]), (1, [])]),
        ('Single byte', [2], [(0, [1, 2, 2]), (0, [2]), (1, [2])]),
        ('Partial restart', [1, 2, 1, 2, 3], [(0, [1, 2, 1, 2]), (0, [1, 2, 3])]),
        ('Maximum pattern', list(range(16)), [(0, list(range(8))), (0, list(range(8, 16)))]),
    ]
    rng = Random(617)
    for i in range(8):
        samples.append((f'Feed {i+1}', rng.choices(range(3), k=2+i%3),
                        [(rng.randrange(2), rng.choices(range(3), k=rng.randint(0, 12))) for _ in range(12)]))
    cases = []
    for label, pattern, chunks in samples:
        streams, results = [[], []], []
        rows = [' '.join(map(str, [len(pattern), len(chunks), *pattern]))]
        for stream, chunk in chunks:
            rows.append(' '.join(map(str, [stream, len(chunk), *chunk])))
            active = streams[stream]
            matches = 0
            for byte in chunk:
                active.append(byte)
                matches += active[-len(pattern):] == pattern
            state = max([0] + [i for i in range(1, len(pattern)) if active[-i:] == pattern[:i]])
            results.append(f'{matches} {state}')
        cases.append((label, '\n'.join(rows), '\n'.join(results)))
    return dict(kind='code', skill='A117.3', title='Recognise a marker across two packet streams',
                minutes=39, difficulty='Advanced', evidence={'A117.3': ['implementation']},
                privateChecks=True, starter=signature+' {\n}\n',
                prompt='The driver can interleave calls from two independent streams with a common '
                       'nonempty pattern. Return the number of matches ending in the current chunk '
                       'of n bytes. Include overlaps and matches beginning in earlier chunks of '
                       'this stream. Each stream starts with its own `*matched = 0`. On entry '
                       'and exit `*matched` is the length of the longest proper prefix of the '
                       'pattern that is a suffix of this stream so far. Proper means shorter '
                       'than m. Keep this value through empty chunks.\n\n'
                       'Run takes m (1…16), chunk count (1…16), the m pattern bytes, then one '
                       'row per chunk with stream ID (0 or 1), n (0…16) and n bytes. All bytes '
                       'are 0…255. The driver prints the match count and saved length after each call.',
                hints=['Use the incoming prefix length to continue an unfinished match. When '
                       'the next byte differs, which shorter candidate could still work?',
                       'Build the pattern’s prefix lengths. On failure try the previous border '
                       'without consuming the byte. After a full match follow its border too.'],
                explain='The saved length is exactly the state needed by the next call. '
                        'Keeping that state outside the function lets two streams interleave '
                        'without leaking partial matches. The small pattern table is rebuilt per chunk.',
                cases=cases, examples=cases[:1], solution=signature+""" {
    int border[16] = {0};
    for (int i = 1; i < m; ++i) {
        int j = border[i-1];
        while (j && pattern[j] != pattern[i]) j = border[j-1];
        border[i] = j + (pattern[j] == pattern[i]);
    }
    int count = 0, j = *matched;
    for (int i = 0; i < n; ++i) {
        while (j && bytes[i] != pattern[j]) j = border[j-1];
        if (bytes[i] == pattern[j]) ++j;
        if (j == m) { ++count; j = border[j-1]; }
    }
    *matched = j;
    return count;
}
""", harness=r"""
#include <stdio.h>
int main(void) {
    int m, q, pattern[16], bytes[16], state[2] = {0};
    if (scanf("%d%d", &m, &q) != 2 || m < 1 || m > 16 || q < 1 || q > 16) return 2;
    for (int i = 0; i < m; ++i)
        if (scanf("%d", &pattern[i]) != 1 || pattern[i] < 0 || pattern[i] > 255) return 2;
    for (int k = 0; k < q; ++k) {
        int source, n;
        if (scanf("%d%d", &source, &n) != 2 || source < 0 || source > 1 || n < 0 || n > 16) return 2;
        for (int i = 0; i < n; ++i)
            if (scanf("%d", &bytes[i]) != 1 || bytes[i] < 0 || bytes[i] > 255) return 2;
        int count = feed(m, pattern, n, bytes, &state[source]);
        if (state[source] < 0 || state[source] >= m) { puts("Invalid saved prefix length"); return 1; }
        printf("%d %d\n", count, state[source]);
    }
    return 0;
}
""")
