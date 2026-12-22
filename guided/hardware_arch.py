"""Hardware return visits · arithmetic, instruction flow and memory traces."""
from functools import cache

from .hardware_depth import compared, exercise


def _ripple(rows, carry):
    total = carry + sum((x + y) << i for i, (x, y) in enumerate(rows))
    return [(total >> i) & (3 if i == len(rows)-1 else 1) for i in range(len(rows))]


def _placement(rows, current, socket, core):
    return min((cpu for cpu, pkg, physical, allowed in rows if allowed and cpu != current
                and socket >= 0 and pkg == socket and core >= 0 and physical >= 0
                and physical != core), default=-1)


def _issue(rows):
    # Advance one tick at a time until the newest version has arrived.
    finish = {0: 0}
    cycle = 0
    for src, dst, load in rows:
        while finish.get(src, 0) > cycle:
            cycle += 1
        yield cycle
        if dst:
            finish[dst] = cycle + (3 if load else 1)
        cycle += 1


def _downstream(rows):
    users = [[] for _ in rows]
    for j, (x, y, _) in enumerate(rows):
        for i in {x, y} - {-1}:
            users[i].append(j)

    @cache
    def longest(i):
        return rows[i][2] + max((longest(j) for j in users[i]), default=0)

    return map(longest, range(len(rows)))


def _prediction(rows, slots):
    state = [1] * slots
    transitions = ((0, 1), (0, 2), (1, 3), (2, 3))
    for pc, actual, committed in rows:
        k = pc // 4 % slots
        yield int(state[k] >= 2)
        if committed:
            state[k] = transitions[state[k]][actual]


def _cache(rows, line, sets):
    resident = {}
    for addr in rows:
        base = addr - addr % line
        k = addr // line % sets
        old = resident.get(k)
        yield -1 if old is None else -2 if old == base else old
        resident[k] = base


def _pages(rows, size):
    # Merge page intervals. Very large ranges need no per-page allocation.
    merged = []
    for start, length in rows:
        if length:
            lo, hi = start // size, (start + length - 1) // size
            if merged and lo <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], hi)
            else:
                merged.append([lo, hi])
    return sum(hi - lo + 1 for lo, hi in merged)


def tasks():
    yield exercise('H101.3', 'Add two bit streams', 12, 'carry', 'x y',
        """Two binary numbers arrive least significant bit first. Each row gives one bit from each number. The initial carry is 0 or 1. Produce one sum bit per row, passing the carry on to the next row. In the final row only, add twice the carry leaving that row to its sum bit. This preserves overflow.

For 3 + 1 in two bits, the low bit is 0 and the final row reports 2.""",
        ['What enters the second bit position when the first two bits are both 1?',
         'A column total ranges from 0 to 3. Separate its low bit from the carry before reading the next pair.'],
        'Each bit position needs only the carry from its predecessor. This also works for inputs wider than any integer in C.',
        """
        for (int i = 0; i < n; ++i) {
            int total = x[i] + y[i] + carry;
            out[i] = total % 2;
            carry = total / 2;
        }
        out[n-1] += 2 * carry;
        """, compared(101, _ripple, [
            ('Carry out of the top bit', [(1, 1), (1, 0)], 0),
            ('One column', [(1, 1)], 1), ('Initial carry', [(0, 0), (0, 0)], 1),
            ('Beyond a machine word', [(1, 0)] * 128, 1),
            ('Carry ends in the middle', [(1, 1), (0, 0), (1, 0)], 0)],
            lambda r: ([(r.randrange(2), r.randrange(2)) for _ in range(r.randint(2, 32))], r.randrange(2))),
        vector=True)

    yield exercise('H102.5', 'Choose a second worker', 14, 'current socket core', 'cpu package physical allowed',
        """A worker already runs on CPU `current`, in package `socket` on core `core`. Pick the smallest allowed CPU ID known to be in the same package on a different physical core. Return −1 when no row qualifies. The current CPU itself cannot be chosen.

Rows list distinct candidate CPU IDs, package labels, core labels within that package and an allowed flag (0 or 1). IDs and known labels range from 0 to 9999. A package or core label of −1 means unknown, including for the current worker. Require positive evidence for both relationships.""",
        ['Which two labels tell you whether a second logical CPU shares a physical core?',
         'Eliminate unavailable or uncertain pairs before comparing CPU IDs. ID zero is usable.'],
        'A separate logical CPU may still share a core. Package and core evidence determine eligibility. The lowest ID simply breaks ties.',
        """
        int best = -1;
        if (socket < 0 || core < 0) return -1;
        for (int i = 0; i < n; ++i) {
            if (!allowed[i] || cpu[i] == current || package[i] != socket) continue;
            if (physical[i] < 0 || physical[i] == core) continue;
            if (best < 0 || cpu[i] < best) best = cpu[i];
        }
        return best;
        """, compared(102, _placement, [
            ('Unsorted candidates', [(8, 2, 4, 1), (1, 2, 3, 1), (5, 2, 1, 1)], 9, 2, 3),
            ('Disallowed and unknown', [(0, 0, 2, 0), (1, 0, -1, 1)], 7, 0, 1),
            ('Local core label repeats', [(3, 1, 1, 1), (0, 0, 2, 1)], 4, 0, 1),
            ('Unknown initial package', [(0, -1, 4, 1)], 7, -1, 2),
            ('Unknown initial core', [(2, 0, 1, 1)], 4, 0, -1),
            ('Only siblings', [(1, 0, 1, 1), (3, 0, 1, 1)], 1, 0, 1)],
            lambda r: ([(id_, r.randrange(-1, 2), r.randrange(-1, 3), r.randrange(2))
                        for id_ in r.sample(range(20), 12)], 30, 0, 1)),
        minimum=0)

    def addresses(rows, base, pitch, size):
        for row, col in rows:
            start = base + row * pitch + col * 2
            yield start if 0 <= start and start + 4 <= size else -1

    yield exercise('H104.1', 'Check indexed loads against a mapping', 15, 'base pitch size', 'row col',
        """Each row describes a four-byte load in a mapping of `size` bytes, with offsets starting at 0. Start at `base`, move `row` strides of `pitch` bytes, then move `col` two-byte slots. Return the starting byte offset if all four bytes fit, otherwise −1. Unaligned loads are allowed. Do no actual memory reads.

Base, pitch and size range from 0 to 2,000,000,000. Row and col range from −2,000,000,000 to 2,000,000,000. The final address determines validity even if an intermediate address is outside the mapping.""",
        ['How far from the end can a valid load start?',
         'A row offset can exceed an int before the column term adjusts it. Widen before each multiplication.'],
        'An address is a sum of byte offsets. The access width decides whether the computed address is usable.',
        """
        for (int i = 0; i < n; ++i) {
            long long at = base + (long long)row[i] * pitch + 2LL * col[i];
            out[i] = at >= 0 && at + 4 <= size ? at : -1;
        }
        """, compared(104, addresses, [
            ('Last valid load', [(1, 0), (1, 1), (-1, 2)], 4, 8, 16),
            ('Odd start', [(0, 0), (-1, 0)], 1, 2, 5),
            ('Two large offsets cancel', [(2, -2000000000), (100000, 0)], 3, 2000000000, 10),
            ('Too small even at zero', [(0, 0)], 0, 1, 3)],
            lambda r: ([(r.randrange(-8, 9), r.randrange(-15, 16)) for _ in range(9)],
                       r.randrange(32), r.randrange(1, 12), r.randrange(80))), vector=True)

    yield exercise('H105.2', 'Measure active time across counter wraps', 15, 'period', 'tick active',
        """A device counter runs from 0 to period−1 and then wraps to zero. Consecutive samples are less than one period apart. For each row after the first, active is 1 if the interval ending there should be charged, otherwise 0. The first sample is only a baseline. Return total charged ticks.

Period is 2…1,000,000,000. Every tick is within the counter range. Equal consecutive ticks indicate no elapsed time.""",
        ['Which sample sets the start of an active interval after an idle one?',
         'Compare each tick with its immediate predecessor. Correct a negative difference by one period.'],
        'Idle intervals still advance the baseline. Fewer than one period between samples makes the elapsed time unambiguous.',
        """
        long long total = 0;
        for (int i = 1; i < n; ++i) {
            int elapsed = tick[i] - tick[i-1];
            if (active[i]) total += elapsed < 0 ? elapsed + period : elapsed;
        }
        return total;
        """, compared(105, lambda rows, period: sum((t - prev[0]) % period
                for prev, (t, active) in zip(rows, rows[1:]) if active), [
            ('Idle interval between charges', [(8, 0), (2, 1), (4, 0), (5, 1)], 10),
            ('Baseline only', [(3, 1)], 5), ('Equal timestamps', [(7, 0), (7, 1)], 8),
            ('Large total', [(k, 1) for k in range(5, -1, -1)], 10**9)],
            lambda r: ([(r.randrange(16), r.randrange(2)) for _ in range(12)], 16)))

    yield exercise('H106.3', 'Schedule an in-order load stream', 20, '', 'src dst load',
        """Issue instructions in row order, at most one per cycle starting at cycle 0. An ALU result can be read one cycle after issue. A load result can be read three cycles after issue. Report the earliest issue cycle for each row.

Each instruction reads src, then names a new version of dst. Use the latest earlier writer even if an older version finishes later. Initially all registers are ready. Register IDs are 0…31. Register 0 is constant and ignores writes. The load flag is 1 for a load and 0 for an ALU operation.""",
        ['If an unrelated instruction issues between a load and its use, how many cycles are left to wait?',
         'An instruction must wait for both its source and the next free issue cycle. Read its source before updating its destination.'],
        'A stall delays all later issue cycles. Independent work can cover some or all of the load latency.',
        """
        int ready[32] = {0}, next = 0;
        for (int i = 0; i < n; ++i) {
            int issue = ready[src[i]] > next ? ready[src[i]] : next;
            out[i] = issue;
            if (dst[i]) ready[dst[i]] = issue + (load[i] ? 3 : 1);
            next = issue + 1;
        }
        """, compared(106, _issue, [
            ('One independent instruction', [(0, 1, 1), (0, 3, 0), (1, 2, 0)]),
            ('Self-dependence', [(4, 4, 1)] * 4), ('Zero destination', [(0, 0, 1)] * 3),
            ('Overwritten result', [(0, 1, 1), (2, 1, 0), (1, 3, 1)])],
            lambda r: ([(r.randrange(5), r.randrange(5), r.randrange(2)) for _ in range(14)],)), vector=True)

    yield exercise('H107.1', 'Find the longest dependent path from each operation', 23, '', 'left right cost',
        """An instruction trace already names the instructions that produce each input. Each source is an earlier row index or −1 for an input available at the start. Cost is the instruction latency in cycles, from 1 to 100.

For each row, report the largest total cost on a path starting there and following consumers forward. Include the starting row. Each step follows one consumer, even if there are many. A row with no users contributes only its own cost. There are no resource limits in this calculation.""",
        ['A producer feeds two operations that can run together. Which branch determines the longest path?',
         'Start from rows with no users. Once a consumer has a path length, it can extend the path from each producer.'],
        'Completion time looks back at producers. Remaining dependent work looks ahead at users. Joining two inputs never adds both parallel path lengths.',
        """
        for (int i = 0; i < n; ++i) out[i] = cost[i];
        for (int i = n - 1; i >= 0; --i) {
            int deps[] = {left[i], right[i]};
            for (int j = 0; j < 2; ++j) {
                int d = deps[j];
                if (d >= 0 && out[d] < cost[d] + out[i]) out[d] = cost[d] + out[i];
            }
        }
        """, compared(107, _downstream, [
            ('Fork and join', [(-1,-1,2),(0,-1,3),(0,-1,8),(1,2,1)]),
            ('Input used twice', [(-1,-1,4),(0,0,2)]),
            ('Disconnected work', [(-1,-1,1),(-1,-1,30),(-1,0,4)]),
            ('One instruction', [(-1,-1,100)])],
            lambda r: ([(r.randrange(-1,i), r.randrange(-1,i), r.randrange(1,11)) for i in range(14)],)),
        vector=True)

    yield exercise('H108.1', 'Predict branches that share a counter table', 18, 'slots', 'pc actual committed',
        """A branch uses the counter at index (pc / 4) modulo slots. Each counter starts at 1. Before each update report 1 if the selected counter is at least 2, otherwise 0. If committed is 1, increase the selected counter for an actual 1 or decrease it for an actual 0. Stop at 3 or 0. A squashed branch (committed = 0) still reads the table but leaves it unchanged.

PCs are multiples of four from 0 through 100000. There are 1…16 slots. Both flags are bits.""",
        ['When can two distinct instruction addresses train each other?',
         'Select a table entry in instruction units, report the prediction, then decide whether to update.'],
        'Distinct branches can map to the same entry. A squashed branch in this model observes earlier training without causing new training.',
        """
        int counter[16];
        for (int i = 0; i < slots; ++i) counter[i] = 1;
        for (int i = 0; i < n; ++i) {
            int k = pc[i] / 4 % slots;
            out[i] = counter[k] >= 2;
            if (!committed[i]) continue;
            if (actual[i] && counter[k] < 3) ++counter[k];
            if (!actual[i] && counter[k] > 0) --counter[k];
        }
        """, compared(108, _prediction, [
            ('Aliases', [(0,1,1),(4,1,1),(8,0,1),(0,1,1)], 2),
            ('Squashed training', [(12,1,0),(12,1,1),(12,0,0),(12,1,0)], 3),
            ('Non-power-of-two table', [(0,1,1),(4,1,1),(12,1,1),(16,0,0),(8,0,1)], 3),
            ('Saturation', [(0,1,1)]*6 + [(4,0,1)]*6 + [(0,1,1)]*3, 1)],
            lambda r: ([(4*r.randrange(9), r.randrange(2), r.randrange(2)) for _ in range(25)], r.randint(2,5))),
        vector=True)

    yield exercise('H109.1', 'Recover the addresses of evicted lines', 20, 'line sets', 'address',
        """An empty cache stores one line per set. For each byte address, load its line into the set selected by the line number modulo sets. Report −1 if that set was empty, −2 if the line was already there, otherwise the starting byte address of the evicted line. A hit keeps the current line.

Line size in bytes and the number of sets are powers of two from 1 to 64. Addresses are 0…2,000,000,000.""",
        ['Which part of a byte address can vary while the line stays the same?',
         'Keep an empty marker distinct from line zero. A collision replaces the previous line in that set.'],
        'The set selects a slot. The rest of the line number distinguishes addresses that compete for that slot. The victim address has zero byte offset.',
        """
        int tag[64];
        for (int i = 0; i < sets; ++i) tag[i] = -1;
        for (int i = 0; i < n; ++i) {
            int block = address[i] / line;
            int k = block % sets, next = block / sets;
            if (tag[k] == -1) out[i] = -1;
            else if (tag[k] == next) out[i] = -2;
            else out[i] = (tag[k] * sets + k) * line;
            tag[k] = next;
        }
        """, compared(109, _cache, [
            ('Collision with line zero', [0,3,4,11,2], 4, 2),
            ('One byte, one set', [0,0,1,0], 1, 1),
            ('Same set and nonzero tag', [137,265,397,138], 8, 16),
            ('Largest set number', [4095,8191,2000000000], 64, 64)],
            lambda r: ([r.randint(0, 200) for _ in range(24)], 1 << r.randrange(5), 1 << r.randrange(5))),
        vector=True)

    yield exercise('H110.1', 'Count pages shared by overlapping requests', 22, 'size', 'start length',
        """The kernel must pin each distinct virtual page touched by any of several byte ranges. Rows are sorted by nondecreasing starting byte. Count a page once even if two disjoint byte ranges lie on it. A zero-length request touches nothing.

Page size is 4096 or 2097152 bytes. Start and length are nonnegative and fit a signed int. The final byte can lie beyond INT_MAX. Use space independent of the number of virtual pages.""",
        ['Which page contains the last included byte of a range ending exactly on a boundary?',
         'Because starts are sorted, track the greatest page already covered. A nested interval cannot move it backwards.'],
        'Convert byte intervals to page intervals before removing overlaps. Non-overlapping bytes can still require the same page.',
        """
        long long last = -1, total = 0;
        for (int i = 0; i < n; ++i) {
            if (!length[i]) continue;
            long long first = start[i] / size;
            long long end = ((long long)start[i] + length[i] - 1) / size;
            if (first <= last) first = last + 1;
            if (end >= first) {
                total += end - first + 1;
                last = end;
            }
        }
        return total;
        """, compared(110, _pages, [
            ('Shared page and a gap', [(1,2),(4000,100),(16384,1)], 4096),
            ('Nested intervals', [(0,20000),(50,2),(12288,1),(32768,0)], 4096),
            ('Whole pages', [(0,4096),(4096,4096)], 4096),
            ('Wide final address', [(2147483647,2147483647)], 2097152),
            ('No work', [], 4096), ('Equal starts', [(0,0),(0,0)], 4096)],
            lambda r: (sorted((r.randrange(80000), r.randrange(9500)) for _ in range(12)), 4096)),
        minimum=0)

    def scaled(rows):
        for value, total, active in rows:
            if not active:
                yield -1
                continue
            whole, remainder = divmod(value * total, active)
            yield whole + (2 * remainder >= active)

    yield exercise('H111.2', 'Scale a multiplexed performance counter', 15, '', 'count enabled running',
        """A counter can share hardware with other measurements. Each row gives the raw event count, the time enabled and the part of that time during which the hardware actually counted. Assume a constant rate. Estimate how many events would have been counted over the whole enabled interval. Round to the nearest integer, with halves rounded up. Report −1 if running time is zero.

All three values are 0…2,000,000,000. Running time never exceeds enabled time. Use integer arithmetic.""",
        ['What result should you get when running and enabled are equal and nonzero?',
         'Multiply in a wide type before dividing. Compare twice the remainder with the running time to decide how to round.'],
        'The ratio of enabled time to running time rescales a partial count. This estimate can still be biased if events occur in bursts.',
        """
        for (int i = 0; i < n; ++i) {
            long long product = (long long)count[i] * enabled[i];
            out[i] = running[i] ? (product + running[i] / 2) / running[i] : -1;
        }
        """, compared(111, scaled, [
            ('Half and no sample', [(3,5,2),(0,3,0)]),
            ('Small denominator', [(2000000000,2000000000,1),(1500000001,2000000000,1999999999)]),
            ('Either side of a half', [(999999999,2000000000,1999999999),(1000000000,2000000000,1999999999)]),
            ('Odd and even ties', [(1,4,3),(1,5,3),(1,6,4),(0,0,0),(7,7,7)])],
            lambda r: ([(r.randrange(10**9), t, r.randint(0,t)) for t in range(1,15)],)), vector=True)
