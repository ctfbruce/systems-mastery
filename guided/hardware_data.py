"""Hardware return visits · numerical kernels, placement and concurrent state."""
from .hardware_depth import compared, exercise


def _scalar(rows, width):
    for offset, length in rows:
        # Count complete aligned blocks between these two element boundaries.
        first = (offset + width - 1) // width
        stop = (offset + length) // width
        yield length - max(0, stop - first) * width


def _binary(rows):
    for word in rows:
        e, m = divmod(word % 32768, 1024)
        yield (-1 if word >= 32768 else 1) * (m if not e else (1024 + m) * 2 ** (e-1))


def _rotate(data, width, stride):
    rows = [data[i:i+width] for i in range(0, len(data), stride)]
    return [x for col in zip(*reversed(rows)) for x in col] + [0] * (len(data)-width*len(rows))


def _matrix(r):
    stride = r.randint(2, 8)
    return [r.randint(-100,100) for _ in range(r.randint(2, 7)*stride)], r.randint(1,stride), stride


def _placement(rows):
    home = {}
    for op, node, page in rows:
        if op == 1:
            home.setdefault(page, node)
        if op == 2:
            home.pop(page, None)
        yield home.get(page, -1)


def _forward(rows):
    pending = [[], []]
    memory = [0] * 4
    for cpu, op, cell, value in rows:
        q = pending[cpu]
        if op == 0 and q:
            address, data = q.pop(0)
            memory[address] = data
        if op == 1:
            q.append((cell, value))
        if op == 2:
            yield dict(q).get(cell, memory[cell])
        else:
            yield -1


def _distribution(weights, total):
    remaining = sum(weights)
    end = total
    result = []
    for weight in weights[::-1]:
        remaining -= weight
        start = total * remaining // sum(weights)
        result.append(end - start)
        end = start
    return result[::-1]


def _pulse(data, width):
    # Distribute each old cell's contribution into its neighbours.
    for _ in range(2):
        new = [0] * len(data)
        for i, x in enumerate(data):
            base = i - i % width
            new[i] += 4*x
            new[base + (i-1) % width] += x
            new[base + (i+1) % width] += x
            if i >= width:
                new[i-width] += x
            if i+width < len(data):
                new[i+width] += x
        data = new
    return data


def _grid(r):
    width = r.randrange(1, 10)
    return [r.randint(-1000,1000) for _ in range(width*r.randrange(1,8))], width


def _span(rows, capacity):
    for head, tail in rows:
        waiting = (tail - head) % 256
        if waiting > capacity:
            yield -1
            continue
        slots = [(head+i) % capacity for i in range(waiting)]
        yield next((i for i in range(1, waiting) if slots[i] < slots[i-1]), waiting)


def _snapshots(r):
    capacity = 2 ** r.randint(1,7)
    return [(head,(head+r.randint(0,capacity+2)) % 256) for head in r.sample(range(256),10)], capacity


def _claim(rows, bits):
    expected = 0
    for observed, weak in rows:
        free = [i for i in range(bits) if not (expected >> i & 1)]
        if not free:
            return -1
        if observed == expected and not weak:
            return free[0]
        expected = observed
    return -1 if expected == (1 << bits)-1 else -2


def _attempts(r):
    bits = r.randint(2, 12)
    snapshots = [r.randrange(1 << bits) for _ in range(4)]
    rows = [(mask, r.randrange(2)) for mask in snapshots]
    rows.append((snapshots[-1], 0))
    return rows, bits


def tasks():
    yield exercise('H112.5', 'Budget the scalar work around an aligned loop', 17, 'width', 'offset length',
        """A vector load reads exactly width consecutive elements and must begin at an index divisible by width. Each row describes a separate slice starting at offset with length elements. A full load must stay entirely inside that slice. Cover as many elements with non-overlapping aligned loads as possible. Report the number left for individual reads at both ends.

Width is 2, 4, 8 or 16 elements. Offset is 0…width−1. Length is 0…INT_MAX. Calculate the answer without iterating over the elements.""",
        ['A four-element slice starting at offset 1 has no complete aligned group of four. Which index could start the first load?',
         'Limit the prefix by the slice length. Only the part after the prefix can contain aligned loads.'],
        'A slice can require a scalar prefix as well as a tail. Subtracting the prefix before counting the remainder avoids overflowing a signed end index.',
        """
        for (int i = 0; i < n; ++i) {
            int prefix = (width - offset[i]) % width;
            if (prefix > length[i]) prefix = length[i];
            out[i] = prefix + (length[i] - prefix) % width;
        }
        """, compared(112, _scalar, [
            ('Alignment changes the answer', [(0,4),(1,4),(1,7),(3,9)], 4),
            ('Shorter than prefix', [(1,0),(1,2),(0,7),(7,1),(7,9)], 8),
            ('Large count', [(15,2147483647),(1,2147483646),(0,2147483647)], 16),
            ('Two individual ends', [(1,2),(1,4),(1,7)], 2)],
            lambda r: ([(o,r.randrange(35)) for o in range(8)], 8)), vector=True)

    yield exercise('H113.1', 'Read half-precision samples as exact integers', 20, '', 'word',
        """A sensor stores finite binary16 samples in unsigned 16-bit words. Express each sample as an exact signed number of units of 2⁻²⁴. Use integer arithmetic. Bit 15 is the sign, bits 14–10 hold exponent e and bits 9–0 hold fraction f. Exponent 31 never occurs.

For e = 0 the magnitude is (f / 1024) × 2⁻¹⁴. Otherwise it is (1 + f / 1024) × 2^(e−15). Both encodings of zero give 0. For example the word 15360 encodes 1 and should give 16777216 units.""",
        ['How many units does the smallest positive sample contain?',
         'In units of 2⁻²⁴ a subnormal has magnitude f. For a normal number, start with 1024 + f and scale in a wide type.'],
        'Subnormals and the smallest normals have the same step size. The leading bit changes at exponent one. Larger exponents double the step for each increment.',
        """
        for (int i = 0; i < n; ++i) {
            int e = (word[i] >> 10) & 31, f = word[i] & 1023;
            long long units = e ? (1024LL + f) << (e - 1) : f;
            out[i] = word[i] & 32768 ? -units : units;
        }
        """, compared(113, _binary, [
            ('Positive and negative one', [15360,48128]),
            ('Smallest magnitudes', [0,32768,1,32769,1023,1024,1025]),
            ('Same fraction at two scales', [15361,16385,48129,49153]),
            ('Largest finite values', [31743,64511,30720,63488])],
            lambda r: ([r.randrange(31744)+32768*r.randrange(2) for _ in range(10)],)), vector=True)

    yield exercise('H114.1', 'Rotate a padded tile into packed storage', 19, 'width stride', 'data',
        """Each row of a tile occupies stride integers in data. Only its first width integers are pixels. Rotate the active rectangle clockwise by 90 degrees and write all rotated pixels contiguously to out in row-major order. Zero any remaining positions in out. Ignore input padding.

Width and stride satisfy 1 ≤ width ≤ stride ≤ 8 and n is a multiple of stride. Values range from −1000 to 1000. With two active rows [1,2] and [3,4] the packed result starts [3,1,4,2].""",
        ['Where does the old bottom-left corner land?',
         'The first output row consists of the first input column, visited from the last row up. Input rows still begin one stride apart.'],
        'The original stride locates source pixels, while the packed destination has no internal padding. A rectangular tile exposes a mistaken interchange of width and height.',
        """
        int next = 0;
        for (int c = 0; c < width; ++c)
            for (int r = n / stride - 1; r >= 0; --r)
                out[next++] = data[r * stride + c];
        while (next < n) out[next++] = 0;
        """, compared(114, _rotate, [
            ('Padded rows', [1,2,99,3,4,88], 2, 3),
            ('Wide tile', [1,2,3,4,5,6], 3, 3),
            ('Only one column', [5,91,6,92,7,93], 1, 2),
            ('Only one row', [-1,4,7,32], 3, 4)], _matrix), vector=True)

    yield exercise('H115.2', 'Track page placement across reuse', 15, '', 'op node page',
        """Initially no page has private storage. In this placement model a read (op 0) leaves placement unchanged. A write (1) allocates an unplaced page on the writer’s node. Later writes keep that placement. Discard (2) releases the page, even if issued on another node. Discard of an unplaced page is harmless.

After each operation report the requested page’s current home node, or −1 for no private storage. Nodes are 0…7 and page IDs are 0…255. This model ignores migration and shared physical pages.""",
        ['Does an initial read reserve a private page in this model?',
         'Use a value outside the node range for absence. A discard restores that value for just the selected page.'],
        'A first write fixes placement for the lifetime of this allocation. After discard the same page number can acquire a different home.',
        """
        int home[256];
        for (int i = 0; i < 256; ++i) home[i] = -1;
        for (int i = 0; i < n; ++i) {
            int p = page[i];
            if (op[i] == 2) home[p] = -1;
            if (op[i] == 1 && home[p] < 0) home[p] = node[i];
            out[i] = home[p];
        }
        """, compared(115, _placement, [
            ('Home changes after discard', [(0,1,0),(1,0,0),(1,2,0),(2,2,0),(1,7,0)]),
            ('Page identities', [(1,0,255),(1,5,0),(2,5,0),(0,2,255)]),
            ('Remote writes keep the first home', [(1,7,1),(1,2,1),(0,4,1),(1,0,1)]),
            ('Discard twice', [(2,1,0),(2,2,0),(0,3,0)])],
            lambda r: ([(r.randrange(3),r.randrange(8),r.randrange(4)) for _ in range(18)],)), vector=True)

    yield exercise('H117.2', 'Forward from a queue of pending stores', 25, '', 'cpu op cell value',
        """Two cores share four memory cells, initially zero. Each core has its own initially empty queue of stores. In this model op 1 appends a store of value to cell. Op 0 drains that core’s oldest store to shared memory if present. Op 2 reads cell. Report the newest pending value for that cell on the reading core, or the shared value if there is none. Report −1 for every non-read.

Core IDs are 0 and 1, cells 0…3 and values 0…999. On a drain ignore cell and value. On a read ignore value. Treat each row as a complete action.""",
        ['A core stores two different values to the same address. What can the other core see after one drain?',
         'Draining removes the oldest entry. Local reads search pending stores in the opposite direction, stopping at the first matching address.'],
        'Draining in issue order and forwarding the newest matching write solve different problems. A pending write to an unrelated cell cannot supply the read.',
        """
        int addr[2][128], data[2][128], head[2] = {0}, end[2] = {0}, memory[4] = {0};
        for (int i = 0; i < n; ++i) {
            int c = cpu[i], a = cell[i];
            out[i] = -1;
            if (op[i] == 1) {
                addr[c][end[c]] = a;
                data[c][end[c]++] = value[i];
            } else if (op[i] == 0) {
                if (head[c] < end[c]) {
                    int j = head[c]++;
                    memory[addr[c][j]] = data[c][j];
                }
            } else {
                out[i] = memory[a];
                for (int j = end[c]-1; j >= head[c]; --j)
                    if (addr[c][j] == a) { out[i] = data[c][j]; break; }
            }
        }
        """, compared(117, _forward, [
            ('Older write becomes visible', [(0,1,1,5),(0,1,1,9),(0,0,0,0),(1,2,1,0),(0,2,1,0)]),
            ('Unrelated pending cell', [(1,0,0,0),(1,1,3,2),(1,1,2,8),(1,2,3,0),(0,2,3,0)]),
            ('Two stores to one address', [(1,1,2,1),(1,1,2,2),(1,2,2,0),(1,0,0,0),(0,2,2,0)]),
            ('Forward a zero', [(1,1,0,4),(1,0,0,0),(0,1,0,0),(0,2,0,0),(1,2,0,0)])],
            lambda r: ([(r.randrange(2),r.randrange(3),r.randrange(4),r.randrange(10)) for _ in range(25)],)),
        vector=True)

    yield exercise('H118.1', 'Divide a static batch by worker weight', 16, 'total', 'weight',
        """Give consecutive worker IDs adjacent ranges of a batch of total jobs. Worker i’s exclusive end is total times the fraction of all weight belonging to workers 0 through i, rounded down. Its start is the previous worker’s end, or zero for worker 0. Report each worker’s job count.

Total is 0…100,000,000. Each weight is 0…10000. At least one is positive. A worker with no weight takes no jobs.""",
        ['If each worker rounds its own share down, can jobs disappear?',
         'Round cumulative boundaries, then subtract consecutive boundaries. Widen the product before division.'],
        'The endpoints agree even when a worker has no jobs. The last end is exactly the total, so every job is assigned once.',
        """
        long long sum = 0, prefix = 0, start = 0;
        for (int i = 0; i < n; ++i) sum += weight[i];
        for (int i = 0; i < n; ++i) {
            prefix += weight[i];
            long long end = total * prefix / sum;
            out[i] = end - start;
            start = end;
        }
        """, compared(118, _distribution, [
            ('Uneven weights', [1,2,1], 7), ('Idle workers', [0,1,0,2,0], 1),
            ('All empty', [3], 0), ('Large product', [10000,9999,9998], 100000000)],
            lambda r: ([r.randrange(10) for _ in range(6)]+[1], r.randrange(1000))), vector=True)

    yield exercise('H119.1', 'Advance a cylindrical heat grid twice', 23, 'width', 'heat',
        """A rectangular grid wraps horizontally. Moving left from column zero reaches the last column of that row. Above the top row and below the bottom row the temperature is zero. At each tick every cell becomes (four times its old value plus the four old neighbours) divided by eight. Count a neighbour twice if two directions reach it, even on a one-column grid.

Report 64 times each value after exactly two simultaneous ticks. Use exact arithmetic throughout. The row-major grid contains n cells, width divides n, 1 ≤ width ≤ n and temperatures range from −1000 to 1000.""",
        ['Where can a single nonzero cell affect the second tick?',
         'Keep each tick’s numerator. Two factors of eight give the final scale of 64. Read from a separate grid while computing a tick.'],
        'All cells at a given time depend only on the previous grid. Separate storage preserves that rule across the horizontal seam too.',
        """
        int old[128], next[128];
        for (int i = 0; i < n; ++i) old[i] = heat[i];
        for (int step = 0; step < 2; ++step) {
            for (int i = 0; i < n; ++i) {
                int left = i % width ? i-1 : i+width-1;
                int right = (i+1) % width ? i+1 : i+1-width;
                next[i] = 4 * old[i] + old[left] + old[right];
                if (i >= width) next[i] += old[i-width];
                if (i+width < n) next[i] += old[i+width];
            }
            for (int i = 0; i < n; ++i) old[i] = next[i];
        }
        for (int i = 0; i < n; ++i) out[i] = old[i];
        """, compared(119, _pulse, [
            ('Pulse on the seam', [1,0,0,0,0,0,0,0], 4), ('One cell', [3], 1),
            ('Two columns', [-1,2,0,4], 2), ('One column', [0,1,0,0,0], 1)], _grid), vector=True)

    yield exercise('H120.2', 'Expose the first contiguous receive span', 18, 'capacity', 'head tail',
        """A ring has capacity usable slots. Each row is an independent snapshot of unsigned eight-bit counters. Head is the next item to read and tail is the next free position. Both counters advance modulo 256. A counter identifies the slot at its value modulo capacity. The forward distance from head to tail is the item count. A distance larger than capacity indicates a corrupt snapshot.

Report −1 for a corrupt snapshot. Otherwise report the number of waiting items readable in one contiguous span before the end of the slot array. Capacity is a power of two from 2 to 128. Both counters are 0…255.""",
        ['What changes when the producer counter wraps before the consumer counter?',
         'Measure occupancy in counter units first. Then compare the item count to the slots from the physical head to the array end.'],
        'The counters and the storage wrap at different boundaries. A full ring can have identical physical positions at both ends while the counters are distinct.',
        """
        for (int i = 0; i < n; ++i) {
            int items = (tail[i] - head[i] + 256) % 256;
            int room = capacity - head[i] % capacity;
            if (items > capacity) out[i] = -1;
            else out[i] = items < room ? items : room;
        }
        """, compared(120, _span, [
            ('Storage and counter wrap', [(6,10),(254,2),(8,8)], 8),
            ('Full and corrupt', [(3,7),(3,8),(16,15)], 4),
            ('Half the counter range', [(128,0),(129,1),(255,0)], 128),
            ('Smallest ring', [(0,1),(0,2),(1,3),(1,4)], 2)], _snapshots), vector=True)

    yield exercise('H121.4', 'Claim a free bit under contention', 20, 'bits', 'observed weak',
        """Model a weak compare-and-exchange loop for a bitmap of occupied slots. Start with expected bitmap 0. Before each attempt choose the lowest free bit in expected. If none is free, stop and return −1. Attempt to set just that bit. Success requires observed equal to expected and weak equal to 0. Return the bit index on success. Otherwise refresh expected from observed and retry.

A weak flag of 1 forces failure even on a match. After the last failed attempt return −1 if the refreshed bitmap is full or −2 if another attempt would be possible. Bits range from 1 through 16. Only those low bits can appear in observed. Weak is 0 or 1. Ignore rows after stopping.""",
        ['Can a failed attempt leave a different lowest free slot?',
         'Recompute the proposed bit from the refreshed expected bitmap each time. Check exhaustion before retrying and after the final failure.'],
        'A weak operation can fail without interference. On a mismatch the newly observed state determines the next candidate. This exercise replays observed results and does not create threads.',
        """
        int full = (1 << bits) - 1, expected = 0;
        for (int i = 0; i < n; ++i) {
            if (expected == full) return -1;
            int bit = 0;
            while (expected & (1 << bit)) ++bit;
            if (observed[i] == expected && !weak[i]) return bit;
            expected = observed[i];
        }
        return expected == full ? -1 : -2;
        """, compared(121, _claim, [
            ('Lost first choice', [(3,0),(3,0)], 4),
            ('Spurious failure', [(0,1),(5,0),(5,0)], 4),
            ('Exhausted on last attempt', [(1,0)], 1),
            ('Stop before another attempt', [(15,0),(0,0),(0,0)], 4),
            ('Still retryable', [(0,1)], 1), ('High bit', [(32767,1),(32767,0)], 16)],
            _attempts))
