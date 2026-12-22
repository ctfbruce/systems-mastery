"""Hardware and systems labs. Score results under explicit machine models."""
from . import differential, lab, vector_dot


def tasks():
    yield lab('H104.1', 'Recover indexed field addresses', 15, 'base scale displacement', 'index',
        'A load uses base + index × scale + displacement. Report the effective byte address '
        'for each signed int index. Base is 0…2,000,000,000, scale is 1, 2, 4 or 8, and displacement '
        'is a signed int. Use mathematical signed results without wrapping or dereferencing.',
        'Which terms are already in bytes?',
        'Widen an operand before multiplying the index by the scale.',
        'Only the index receives the scale. The displacement is a byte offset and can be negative.',
        """
        for (int i = 0; i < n; ++i)
            out[i] = base + (long long)index[i] * scale + displacement;
        """, differential(104, lambda a, b, s, d: [b+s*i+d for i in a], [
            ('Field within records', [0, 1, 7], 1024, 8, 4), ('Backwards', [-3, 0], 100, 4, -8),
            ('Negative address', [-1], 0, 1, -9), ('Wide index', [2**31-1, -2**31], 10**9, 8, 1)],
            lambda r: (r.choices(range(-100, 100), k=12), r.randrange(500), r.choice([1, 2, 4, 8]),
                       r.randint(-128, 127))), vector=True, minimum=1)

    yield lab('H106.3', 'Insert only the load-use bubbles', 20, '', 'load dest src1 src2',
        'A single-issue pipeline forwards ALU results immediately. An instruction reading a '
        'register loaded by the immediately preceding instruction needs one stall cycle. '
        'load is 1 for loads and 0 for ALU operations. Register IDs are 0…31. Register 0 is '
        'constant and is also used for missing operands. Return total stall cycles.',
        'One instruction can use the same register twice but stalls only once.',
        'Compare both current sources with the previous nonzero destination when it was a load.',
        'A separating instruction provides the missing cycle. Writes to register zero create no dependency.',
        """
        int stalls = 0;
        for (int i = 1; i < n; ++i) {
            int reg = dest[i-1];
            if (load[i-1] && reg && (src1[i] == reg || src2[i] == reg)) ++stalls;
        }
        return stalls;
        """, [
            ('Second operand', [(1, 2, 1, 0), (0, 3, 4, 2)], 1),
            ('Load chain', [(1, 1, 0, 0), (1, 2, 1, 0), (0, 3, 2, 2)], 2),
            ('Forwarding', [(0, 1, 0, 0), (0, 4, 1, 0)], 0),
            ('Zero register', [(1, 0, 1, 0), (0, 4, 0, 0)], 0),
            ('Gap', [(1, 1, 0, 0), (0, 2, 3, 0), (0, 3, 1, 2)], 0),
            ('Both inputs', [(1, 31, 1, 0), (0, 1, 31, 31)], 1), ('Empty', [], 0)])

    def dependencies(rows):
        finishes = []
        for i, (dst, a, b, cost) in enumerate(rows):
            dependencies = [next((finishes[j] for j in reversed(range(i)) if rows[j][0] == reg), 0)
                            for reg in (a, b) if reg]
            finishes.append(max(dependencies, default=0) + cost)
        return finishes

    yield lab('H107.1', 'Trace a renamed dependency graph', 30, '', 'dst left right latency',
        'Report the earliest completion cycle of every instruction. All instructions are available '
        'at cycle 0 with unlimited issue bandwidth and perfect renaming. Each source depends on its '
        'last earlier writer. Unwritten registers and constant register 0 are ready at 0. Register IDs '
        'are 0…31, latency is 1…100. Results can be consumed on the cycle they complete.',
        'An earlier slow writer to the same destination need not delay a later independent writer.',
        'Read both readiness times before installing the destination’s new producer.',
        'The true predecessors determine the earliest start. Overwriting the register mapping models renaming.',
        """
        int ready[32] = {0};
        for (int i = 0; i < n; ++i) {
            int a = ready[left[i]], b = ready[right[i]];
            out[i] = (a > b ? a : b) + latency[i];
            if (dst[i]) ready[dst[i]] = (int)out[i];
        }
        """, differential(107, dependencies, [
            ('Independent overwrite', [(1, 0, 0, 9), (1, 0, 0, 2), (3, 1, 0, 1)]),
            ('Self update', [(1, 1, 0, 4), (1, 1, 1, 3)]), ('Ignore zero', [(0, 0, 0, 7), (1, 0, 0, 2)]),
            ('Join', [(1, 0, 0, 2), (2, 0, 0, 8), (3, 1, 2, 2)])],
            lambda r: ([(*r.choices(range(8), k=3), r.randint(1, 8)) for _ in range(25)],)),
        vector=True, minimum=1)

    def misses(a):
        state = 1
        wrong = 0
        for taken in a:
            wrong += (state >= 2) != taken
            state = ((0, 0, 1, 2), (1, 2, 3, 3))[taken][state]
        return wrong

    yield lab('H108.1', 'Score a two-bit branch predictor', 15, '', 'taken',
        'One branch shares a single saturating counter starting at 1. States 2 and 3 predict '
        'taken. After prediction, add one for taken (1) or subtract one for skipped (0), '
        'clamping to 0…3. Return the number of mispredictions.',
        'What would the very first taken branch cost?',
        'Score before updating. Repeated outcomes at an endpoint must stay there.',
        'The two strong states absorb a single reversal without changing the next prediction.',
        """
        int counter = 1, misses = 0;
        for (int i = 0; i < n; ++i) {
            misses += (counter >= 2) != taken[i];
            if (taken[i] && counter < 3) ++counter;
            if (!taken[i] && counter > 0) --counter;
        }
        return misses;
        """, differential(108, misses, [
            ('First reversal', [1, 1, 0, 1]), ('Empty', []), ('Cold', [1]),
            ('High saturation', [1]*20+[0]*4), ('Low saturation', [0]*20+[1]*4),
            ('Oscillation', [1, 0]*20)], lambda r: (r.choices([0, 1], k=42),)))

    yield lab('H110.1', 'Count translations touched by each load', 15, 'pagesize', 'address bytes',
        'Each row supplies a starting byte address and a length in bytes. Report '
        'the number of distinct virtual pages touched. pagesize is 4096 or 2097152. Addresses '
        'and lengths are nonnegative signed ints. Empty ranges touch zero pages. The end may exceed INT_MAX.',
        'A read ending exactly at a boundary does not touch the next page.',
        'For a nonempty read compare the pages of the first and last included bytes.',
        'Inclusive page numbers differ by one less than the page count. Widen the sum before computing the final byte.',
        """
        for (int i = 0; i < n; ++i) {
            long long last = (long long)address[i] + bytes[i] - 1;
            out[i] = bytes[i] ? last / pagesize - address[i] / pagesize + 1 : 0;
        }
        """, [
            ('Crossing', [(4095, 2), (4096, 4096)], [2, 1], 4096),
            ('Empty', [(0, 0), (4097, 0)], [0, 0], 4096),
            ('Exact end', [(1, 4095), (0, 4096)], [1, 1], 4096),
            ('Many pages', [(16, 8192)], [3], 4096), ('Wide end', [(2**31-1, 2)], [2], 4096),
            ('Large mappings', [(0, 8192), (2097150, 4)], [1, 2], 2097152)], vector=True, minimum=1)

    yield lab('H111.2', 'Aggregate a counter profile', 20, '', 'instructions cycles',
        'Each row records a disjoint interval on the same core. Return aggregate instructions '
        'per cycle scaled by 1000 and rounded down. Use the combined counts. Each counter is '
        '0…10⁹. Return −1 if any interval has zero cycles or if no intervals were measured.',
        'A thousand-cycle interval should carry more weight than a one-cycle interval.',
        'Add instructions and cycles separately in wide accumulators. Scale before dividing.',
        'The ratio of sums weights each interval by its cycles. Averaging per-row ratios distorts uneven samples.',
        """
        long long retired = 0, ticks = 0;
        for (int i = 0; i < n; ++i) {
            if (!cycles[i]) return -1;
            retired += instructions[i];
            ticks += cycles[i];
        }
        return ticks ? retired * 1000 / ticks : -1;
        """, [
            ('Unequal windows', [(4, 1), (5, 8)], 1000), ('No samples', [], -1),
            ('Bad interval', [(100, 80), (0, 0)], -1), ('Fraction', [(2, 3)], 666),
            ('Wide product', [(10**9, 1)]*4, 10**12), ('Stalled', [(0, 100)], 0),
            ('Lecture counts', [(6000000, 4000000)], 1500)])

    dot = lab('H112.5', 'Finish a vector dot product', 25, 'width', 'x y',
        'Return the exact sum of x[i] times y[i]. Inputs are −100000…100000. '
        'For every full group call `products(i, width)` once, starting at indices 0, width, '
        '2 × width and so on. The supplied operation multiplies packed pairs from x and y. '
        'A group of width 2, 4 or 8 has 1, 2 or 4 active pairs. Add those pairs lane by lane, '
        'combine the two totals and finish any leftover entries with wide scalar arithmetic. '
        'Read only indices 0 through n−1. For n = 0, read nothing.\n\n'
        'Try the first example. Width 4 gives pairs `{3, 8}` and `{-3, 1}`. Adding them gives '
        '`{0, 9}`. The last entry adds 8, so return 17.\n\n'
        'The driver repeats the call with different data beyond the input. The sum must stay the same. '
        'It then changes one packed product at a time to check that each contributes exactly once. '
        'Start with fresh sums on every call. Machine instructions and speed need separate inspection.',
        'A Pair holds two products. How many pairs did the starter skip when width was 8?',
        'Add g.pair[j] to sums for every j below width / 2. After the group loop, '
        'i is the first unused index. Cast x[i] to long long before multiplying.',
        'The pair accumulates even and odd positions separately. The final two-lane sum '
        'includes every full group once. A scalar tail handles even a vector shorter than one group. '
        'A product can reach ten billion, so widen before multiplying.',
        """
        Pair sums = {0, 0};
        int i = 0;
        for (; i + width <= n; i += width) {
            Group g = products(i, width);
            for (int j = 0; j < width / 2; ++j) sums += g.pair[j];
        }
        long long total = sums[0] + sums[1];
        for (; i < n; ++i) total += (long long)x[i] * y[i];
        return total;
        """, differential(112, lambda rows, width: sum(x*y for x, y in rows), [
            ('One extra lane', [(1, 3), (2, 4), (-3, 1), (1, 1), (4, 2)], 4),
            ('Wide reduction', [(100000, -100000)]*128, 8),
            *((f'Length {n}', [(i+1, 1) for i in range(n)], 8) for n in range(18)),
            ('Exact pairs', [(2, -5), (5, 2)], 2),
            ('Wide tail', [(1, 1), (-1, 1), (-100000, 100000)], 2),
            ('Two groups', [(1, 0), (0, 1), (1, 1), (2, 3)]*2, 4),
            ('Two left', [(i, 5-i) for i in range(10)], 4),
            ('Three left', [(i, i-4) for i in range(11)], 4)],
            lambda r: ([(r.randint(-200, 200), r.randint(-200, 200)) for _ in range(r.randrange(16, 40))],
                       r.choice([2, 4, 8])), count=3))
    dot.update(version=3, prelude=dot['prelude'] + vector_dot.INTERFACE,
               starter=vector_dot.STARTER, harness=vector_dot.DRIVER)
    yield dot

    yield lab('H113.1', 'Classify binary32 bit patterns', 25, '', 'high low',
        'Each row contains the high and low 16-bit halves of a binary32 value as decimals '
        '0…65535. Ignore sign. Report 0 for zero, 1 for subnormal, 2 for normal, 3 for infinity '
        'and 4 for NaN. Decode the bits directly without floating-point arithmetic.',
        'The sign occupies bit 15 of high. The following eight bits encode the exponent.',
        'Test all 23 fraction bits when the exponent is zero or 255.',
        'The seven low bits of high and all of low contribute to the fraction. Signed zeros share a classification.',
        """
        for (int i = 0; i < n; ++i) {
            int exponent = (high[i] >> 7) & 255;
            int fraction = (high[i] & 127) | low[i];
            if (exponent == 0) out[i] = fraction ? 1 : 0;
            else if (exponent == 255) out[i] = fraction ? 4 : 3;
            else out[i] = 2;
        }
        """, [
            ('One and negative zero', [(0x3f80, 0), (0x8000, 0)], [2, 0]),
            ('Smallest', [(0, 1), (0, 0)], [1, 0]), ('Boundary', [(127, 65535), (128, 0)], [1, 2]),
            ('Infinities', [(0x7f80, 0), (0xff80, 0)], [3, 3]),
            ('Payload bits', [(0x7f80, 1), (0xffc0, 0)], [4, 4]),
            ('Largest finite', [(0x7f7f, 65535)], [2])], vector=True, minimum=1)

    def product(data, rows, inner, cols, sa, sb):
        a = [data[i*sa:i*sa+inner] for i in range(rows)]
        b = [data[rows*sa+i*sb:rows*sa+i*sb+cols] for i in range(inner)]
        return sum((i*cols+j+1) * sum(x*y for x, y in zip(row, col))
                   for i, row in enumerate(a) for j, col in enumerate(zip(*b)))

    def matrices(r):
        rows, inner, cols = r.choices(range(1, 5), k=3)
        sa, sb = inner+r.randrange(3), cols+r.randrange(3)
        return r.choices(range(-9, 10), k=rows*sa+inner*sb), rows, inner, cols, sa, sb

    yield lab('H114.1', 'Multiply two padded matrices', 35, 'rows inner cols sa sb', 'data',
        'Read matrix A (rows × inner, row stride sa) followed by B (inner × cols, stride sb). '
        'Each row includes all padding, so n = rows × sa + inner × sb. All dimensions are 0…6, '
        'inner ≤ sa ≤ 8 and cols ≤ sb ≤ 8. Entries are −10000…10000. Compute A times B and '
        'return the sum of each result entry times its one-based position in the unpadded '
        'row-major output. An empty sum is zero.',
        'Which index advances by a full row stride inside a dot product?',
        'Start B at rows × sa. Use sb for B’s row step and cols for the output weight.',
        'Logical dimensions control the loops. Physical strides control addresses. Wide sums preserve the weighted result.',
        """
        (void)n;
        const int *b = data + rows * sa;
        long long sum = 0;
        for (int i = 0; i < rows; ++i)
            for (int j = 0; j < cols; ++j) {
                long long cell = 0;
                for (int k = 0; k < inner; ++k)
                    cell += (long long)data[i*sa+k] * b[k*sb+j];
                sum += (i*cols + j + 1) * cell;
            }
        return sum;
        """, differential(114, product, [
            ('Padded rows', [1, 2, 99, 3, 4, 99, 5, 77, 6, 77], 2, 2, 1, 3, 2),
            ('Empty inner', [9, 9], 2, 0, 3, 1, 3), ('No rows', [], 0, 0, 0, 0, 0),
            ('Wide sum', [10000]*72, 6, 6, 6, 6, 6), ('Rectangular', [1, 2, 3, 4, 5], 2, 1, 3, 1, 3)],
            matrices), limit=96)

    yield lab('H115.2', 'Audit first-touch placement', 20, '', 'node page',
        'A simplified NUMA model places each fresh page on the node performing its first write. '
        'All rows are writes. Count accesses to remote pages assuming no migration or replication. '
        'Node IDs are 0…7 and page IDs 0…255. This predicts placement under the stated model only.',
        'The first write is local by construction.',
        'Use a distinct marker for unplaced pages. Later writes leave the home node unchanged.',
        'A placement table preserves the first writer. Consecutive remote writes to the same page remain remote.',
        """
        int home[256] = {0}, remote = 0;
        for (int i = 0; i < n; ++i) {
            int p = page[i];
            if (!home[p]) home[p] = node[i] + 1;
            if (home[p] != node[i] + 1) ++remote;
        }
        return remote;
        """, [
            ('Serial first touch', [(0, 1), (0, 2), (1, 2), (1, 2)], 2),
            ('Local', [(3, 4), (3, 4)], 0), ('Empty', [], 0),
            ('Return home', [(7, 255), (0, 255), (7, 255)], 1),
            ('Independent', [(0, 0), (1, 1), (1, 0), (0, 1)], 2),
            ('Three nodes', [(2, 7), (4, 7), (5, 7), (4, 7)], 3)])

    yield lab('H117.2', 'Replay buffered stores on two cores', 30, '', 'core op',
        'Both cores (0 and 1) start with one empty store buffer each. Memory cells X0 and X1 '
        'start at zero. Op 1 buffers a write of 1 to the core’s own cell. Op 2 drains its buffer '
        'to memory if occupied. Both report −1. Op 3 reads the other cell from memory. Op 4 reads '
        'its own cell with forwarding from its buffer. Report the value on each read. This is a '
        'teaching model for one pending write per core.',
        'A local read can observe a write the peer cannot yet see.',
        'Track committed and pending bits separately for both cores. Only a drain changes memory.',
        'The two peer reads can both see zero before either drain. Local forwarding is private to the issuing core.',
        """
        int memory[2] = {0}, pending[2] = {0};
        for (int i = 0; i < n; ++i) {
            int c = core[i];
            out[i] = -1;
            if (op[i] == 1) pending[c] = 1;
            if (op[i] == 2) { memory[c] |= pending[c]; pending[c] = 0; }
            if (op[i] == 3) out[i] = memory[1-c];
            if (op[i] == 4) out[i] = memory[c] | pending[c];
        }
        """, [
            ('Both see zero', [(0, 1), (1, 1), (0, 3), (1, 3)], [-1, -1, 0, 0]),
            ('Forwarding', [(0, 1), (0, 4), (1, 3)], [-1, 1, 0]),
            ('Drain', [(1, 1), (1, 2), (0, 3), (1, 4)], [-1, -1, 1, 1]),
            ('Empty drain', [(1, 2), (0, 3)], [-1, 0]),
            ('Other buffer', [(0, 1), (1, 2), (1, 3)], [-1, -1, 0]),
            ('Second drain', [(0, 1), (0, 2), (0, 2), (1, 3)], [-1, -1, -1, 1])], vector=True, minimum=1)

    def partitions(rows, total):
        n = len(rows)
        sizes = [total//n + (i < total % n) for i in range(n)]
        return [sum(sizes[:i]) for i in rows]

    yield lab('H118.1', 'Partition a batch into contiguous blocks', 20, 'total', 'worker',
        'Distribute total elements (0…10⁹) among n workers 0…n−1. In worker ID order give each '
        'a contiguous block, assigning one extra element to each of the first total % n workers. '
        'Rows list all workers once in arbitrary order. For each row report the zero-based start '
        'of that worker’s block. Empty blocks begin at total.',
        'How many earlier workers receive a leftover element?',
        'Add the number of earlier extras to worker × floor(total / n).',
        'The extra count saturates at the remainder. This places empty trailing blocks at the end.',
        """
        int extra = total % n;
        for (int i = 0; i < n; ++i) {
            int w = worker[i];
            out[i] = (long long)w * (total / n) + (w < extra ? w : extra);
        }
        """, differential(118, partitions, [
            ('Uneven', [0, 1, 2, 3], 17), ('No work', [1, 0], 0), ('Surplus workers', [3, 0, 2, 1], 2),
            ('Single', [0], 9), ('Equal blocks', [2, 0, 1], 12), ('Large', list(range(128)), 10**9)],
            lambda r: (r.sample(range(11), 11), r.randrange(70))), vector=True, minimum=1)

    def stencil(a, width):
        grid = {(i//width, i%width): x for i, x in enumerate(a)}
        for (r, c), x in grid.items():
            yield 4*x + sum(grid.get(pos, 0) for pos in [(r-1, c), (r+1, c), (r, c-1), (r, c+1)])

    yield lab('H119.1', 'Advance a heat grid by one step', 25, 'width', 'heat',
        'A rectangular active grid is stored in row-major order. Width is 1…n and divides n. '
        'Outside the grid the temperature is fixed at zero. For each cell compute four times '
        'its old heat plus its four direct neighbours’ old values. Report this numerator before '
        'division by eight. Heat values lie in −1000…1000.',
        'The cell just before a row’s start is not its left neighbour.',
        'Check columns before horizontal moves. Every read must come from the original grid.',
        'A separate output array preserves the old time step. Zero padding contributes nothing to boundary sums.',
        """
        for (int i = 0; i < n; ++i) {
            int sum = 4 * heat[i];
            if (i >= width) sum += heat[i - width];
            if (i + width < n) sum += heat[i + width];
            if (i % width) sum += heat[i - 1];
            if (i % width + 1 < width) sum += heat[i + 1];
            out[i] = sum;
        }
        """, differential(119, stencil, [
            ('Central pulse', [0]*4+[8]+[0]*4, 3), ('Single cell', [-2], 1),
            ('No wrapping', [0, 3, 4, 0], 2), ('Column', [1, 2, 3], 1), ('Row', [1, 2, 3], 3)],
            lambda r: (r.choices(range(-8, 9), k=24), r.choice([1, 2, 3, 4, 6, 8]))),
        vector=True, minimum=1)

    def fifo(a, capacity):
        items = []
        for x in a:
            if not x:
                yield items.pop(0) if items else -1
            elif len(items) == capacity:
                yield -2
            else:
                items.append(x)
                yield 0

    yield lab('H120.2', 'Keep FIFO order through wraparound', 25, 'capacity', 'item',
        'Replay an empty ring with capacity usable slots (1…16). A positive int offers a value. '
        'Report 0 if accepted or −2 if full. A zero polls the oldest item. Report its value or −1 '
        'if empty. Rejected operations preserve the queue. Only sequential behaviour is tested.',
        'When can head and tail coincide?',
        'Keep a size counter to distinguish empty from full. Wrap indices with modulo capacity.',
        'Advance only on success. An explicit size allows the last slot to be used even when the two indices coincide.',
        """
        int ring[16], head = 0, size = 0;
        for (int i = 0; i < n; ++i) {
            if (item[i]) {
                if (size == capacity) { out[i] = -2; continue; }
                ring[(head + size) % capacity] = item[i];
                ++size;
                out[i] = 0;
            } else if (!size) out[i] = -1;
            else {
                out[i] = ring[head];
                head = (head + 1) % capacity;
                --size;
            }
        }
        """, differential(120, fifo, [
            ('Wrap', [1, 2, 0, 3, 0, 0], 2), ('One slot', [4, 6, 0, 0], 1),
            ('Empty polls', [0]*8, 3), ('Odd size', [1, 2, 3, 0, 4, 5, 0, 0, 0], 3),
            ('All slots', list(range(1, 17))+[0]*16, 16)],
            lambda r: (r.choices([0, 0, 0, 3, 4, 8], k=128), r.randint(1, 12))), vector=True, minimum=1)

    yield lab('H121.4', 'Retry a bounded reservation', 25, 'limit amount', 'observed',
        'Replay a strong compare-and-exchange loop on a used-slot count. Initial expected value '
        'is zero. Before each attempt reject if expected + amount exceeds limit. Each row gives '
        'the value observed by that attempt. On equality return the new count. On failure refresh '
        'expected and retry. Return −1 if capacity is insufficient, including after the final '
        'failure, or −2 if observations run out while a retry is possible. limit and amount are '
        '1…2,000,000,000 and observed is 0…limit. Ignore rows after a decision.',
        'A failed exchange changes the value you must test for room.',
        'Test amount against limit minus expected to avoid overflow. Repeat the check after the last mismatch.',
        'Only a successful comparison reserves capacity. A stale desired value could overwrite another worker’s grant.',
        """
        int expected = 0;
        for (int i = 0; ; ++i) {
            if (amount > limit - expected) return -1;
            if (i == n) return -2;
            if (observed[i] == expected) return expected + amount;
            expected = observed[i];
        }
        """, [
            ('Lost race', [3, 3], 5, 7, 2), ('Exact fit', [4, 4], 8, 8, 4),
            ('No more room', [9], -1, 10, 2), ('No attempts', [], -2, 8, 2),
            ('Immediate success', [0, 3], 4, 5, 4), ('Changing value', [1, 2, 1], -2, 10, 2),
            ('Wide bound', [1800000000], -1, 2000000000, 1000000000), ('Too large', [], -1, 2, 3)])

    yield lab('H122.6', 'Resume a vectored write', 20, 'sent', 'length',
        'A scatter/gather write accepted the first sent bytes (0 through the total length). '
        'Each segment has length 0…10⁶. For each original segment report the remaining byte count '
        'to submit. Empty and fully consumed segments report zero.',
        'A short write can end in the middle of a header or payload.',
        'Spend the confirmed byte count from left to right. Never consume a byte twice.',
        'The confirmed prefix is shared by all segments. After the first partial segment the suffix stays intact.',
        """
        for (int i = 0; i < n; ++i) {
            int used = sent < length[i] ? sent : length[i];
            out[i] = length[i] - used;
            sent -= used;
        }
        """, [
            ('Partial payload', [4, 12, 3], [0, 9, 3], 7), ('Header only', [4, 12], [0, 12], 4),
            ('No progress', [0, 8], [0, 8], 0), ('All consumed', [1, 2, 3], [0, 0, 0], 6),
            ('Inside header', [8, 4], [5, 4], 3), ('Empty segment', [1, 0, 9], [0, 0, 7], 3)],
        vector=True, minimum=1)

    yield lab('H123.3', 'Frame a stream across read boundaries', 30, '', 'event',
        'A byte stream contains frames with a two-byte big-endian payload length followed by that '
        'many arbitrary bytes. Length zero is valid. Each event is a byte (0…255) or −1 marking '
        'a read boundary with no data. Report the cumulative number of complete frames after every '
        'event. Leave an incomplete tail pending.',
        'A length header can itself span reads.',
        'Keep a separate state for a saved high byte. Complete a zero-length frame at its second header byte.',
        'Read boundaries never change parser state. Only consumed header and payload bytes advance framing.',
        """
        int high = -1, remaining = 0, frames = 0;
        for (int i = 0; i < n; ++i) {
            int x = event[i];
            if (x >= 0) {
                if (remaining) {
                    if (--remaining == 0) ++frames;
                } else if (high < 0) high = x;
                else {
                    remaining = high * 256 + x;
                    high = -1;
                    if (!remaining) ++frames;
                }
            }
            out[i] = frames;
        }
        """, [
            ('Split header', [0, -1, 1, 8, 0, 0], [0, 0, 0, 1, 1, 2]),
            ('Incomplete', [0, 2, 42], [0, 0, 0]), ('Empty frames', [0, 0, 0, 0], [0, 1, 1, 2]),
            ('High byte', [1, 0, 0, 0], [0, 0, 0, 0]), ('Read markers', [-1, -1], [0, 0]),
            ('Split payload', [0, 2, 8, -1, 9, 0], [0, 0, 0, 0, 1, 1]),
            ('Payload looks like header', [0, 3, 0, 0, 0], [0, 0, 0, 0, 1])], vector=True, minimum=1)

    yield lab('H124.6', 'Avoid a flapping read loop', 15, 'low high', 'queued',
        'Initially intake is enabled. Each row measures queued bytes (0…10⁶). Pause intake '
        'strictly above high and resume strictly below low. Keep the current state in between, '
        'including equality. Report 1 for enabled or 0 for paused after each row. Use 0 < low < high ≤ 10⁶.',
        'The same queue size can occur on the way up and on the way down.',
        'Carry one state bit between observations. Neither threshold includes equality.',
        'The gap between the thresholds prevents repeated pause and resume near a single boundary.',
        """
        int enabled = 1;
        for (int i = 0; i < n; ++i) {
            if (queued[i] > high) enabled = 0;
            if (queued[i] < low) enabled = 1;
            out[i] = enabled;
        }
        """, [
            ('Hysteresis', [5, 11, 5, 2], [1, 0, 0, 1], 3, 10), ('High equality', [10], [1], 2, 10),
            ('Low equality', [8, 4], [0, 0], 4, 7), ('Reset', [3, 0, 3, 0], [0, 1, 0, 1], 1, 2),
            ('Inside band', [2, 3, 4], [1, 1, 1], 1, 5), ('Still paused', [10, 9, 8], [0, 0, 0], 4, 8)],
        vector=True, minimum=1)

    yield lab('H125.4', 'Account for NIC ring drops', 20, 'capacity', 'event',
        'A receive ring starts with capacity posted descriptors (1…1000). A positive event is '
        'a burst of packets using one descriptor each. Drop packets without a descriptor. A negative '
        'event recycles up to its magnitude in consumed descriptors. Cap the posted count at capacity. '
        'Zero is idle. Events range from −10⁶ to 10⁶. Return total dropped packets.',
        'A burst can be partially accepted.',
        'Recycling can restore consumed descriptors only. Maintain a count between zero and capacity.',
        'The available count falls by accepted packets and rises on recycle. Already dropped packets cannot be recovered.',
        """
        int posted = capacity, drops = 0;
        for (int i = 0; i < n; ++i) {
            posted -= event[i];
            if (posted < 0) { drops -= posted; posted = 0; }
            if (posted > capacity) posted = capacity;
        }
        return drops;
        """, [
            ('Recycling', [6, -2, 3], 3, 4), ('Empty', [], 0, 4), ('Full burst', [4], 0, 4),
            ('Overfill', [-9, 5], 3, 2), ('Repeated bursts', [2, 2, 2], 5, 1),
            ('Recover', [5, -7, 2, 3], 2, 4), ('Idle', [0, 0, 1], 0, 1)])

    yield lab('H126.3', 'Report a nearest-rank latency', 20, 'percent', 'duration',
        'Return the requested nearest-rank percentile of unsorted durations in microseconds '
        '(0…2,000,000,000). percent is an integer 1…100. Select the smallest observed value '
        'with at least that percentage of observations at or below it. Keep duplicates. '
        'Return −1 for an empty sample.',
        'How does a one-based rank map to a zero-based index?',
        'Round n × percent / 100 up using integer arithmetic. Subtract one only after rounding.',
        'Sorting preserves repeated samples. The nearest rank uses the empirical distribution with no interpolation.',
        """
        if (!n) return -1;
        int sorted[128];
        for (int i = 0; i < n; ++i) {
            int j = i;
            while (j && sorted[j-1] > duration[i]) { sorted[j] = sorted[j-1]; --j; }
            sorted[j] = duration[i];
        }
        return sorted[(n * percent + 99) / 100 - 1];
        """, differential(126, lambda a, p: min((x for x in a if 100*sum(y <= x for y in a) >= p*len(a)),
                                                  default=-1), [
            ('Even median', [10, 30, 20, 0], 50), ('No data', [], 99), ('Long tail', list(range(1, 101)), 99),
            ('Maximum', [1, 2*10**9, 8], 100), ('Tied', [3, 3, 3, 30], 75),
            ('Round up', [5, 1, 4], 50), ('Just above two thirds', [5, 1, 4], 67),
            ('Single', [7], 1)],
            lambda r: (r.choices(range(30), k=r.randrange(1, 129)), r.randint(1, 100))))
