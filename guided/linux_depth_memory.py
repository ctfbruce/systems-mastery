"""Changed concurrency, memory and storage contracts for L118–L127."""
from practice_labs import lab, differential


def tasks():
    yield lab('L118.4', 'Assign levels to a lock hierarchy', 32, '', 'held acquired',
        'A lock must have strictly lower rank than any lock acquired while holding it. Each row '
        'adds such a constraint on IDs 0–15. Assign positive integer ranks, sharing a rank where '
        'allowed. Return the smallest possible maximum rank over all sixteen locks, or −1 if any '
        'cycle prevents an assignment. Repeated constraints are harmless.',
        'How many distinct ranks must a chain of three locks consume?',
        'A valid assignment propagates each lower bound to successors. How long can a simple chain be?',
        'The longest directed path sets the number of levels. A cycle would require one lock to outrank itself.',
        """
        int rank[16];
        for (int j = 0; j < 16; ++j) rank[j] = 1;
        int maximum = 1;
        for (int pass = 0; pass < 16; ++pass) {
            int changed = 0;
            for (int i = 0; i < n; ++i) {
                int a = held[i], b = acquired[i];
                if (rank[b] <= rank[a]) {
                    rank[b] = rank[a] + 1;
                    if (rank[b] > maximum) maximum = rank[b];
                    changed = 1;
                }
            }
            if (!changed) return maximum;
        }
        return -1;
        """, [('Join', [(1, 2), (1, 3), (2, 4), (3, 4)], 3),
              ('No ordering', [], 1), ('Reverse input', [(i, i+1) for i in reversed(range(15))], 16),
              ('Self', [(8, 8)], -1), ('Duplicates', [(0, 1)]*90, 2),
              ('Unconnected chains', [(3, 1), (4, 5), (7, 3)], 3),
              ('Separate cycle', [(1, 2), (4, 6), (7, 4), (6, 7)], -1),
              ('Parallel edges', [(i, i+1) for i in range(0, 16, 2)], 2)])

    yield lab('L119.5', 'Find a safe reclamation boundary', 28, '', 'reader op',
        'Model one retired version. Reader IDs 0–15 enter (op 0) or leave (1) a read section. '
        'Sections may nest. Exactly one op 2 retires the version, ignoring its reader field. '
        'An existing reader can still use the old version until its outermost exit. A reader '
        'starting a new outer section after retirement sees only the new version. Return the '
        'earliest row index after which the old version can be reclaimed, or −1 if still in use. '
        'Every exit matches an entry.',
        'Can a reader who starts after retirement prolong this grace period?',
        'Track which outer sections were active at retirement. An inner exit need not end one.',
        'A grace period waits for pre-existing readers. It can end with new readers active.',
        """
        int depth[16] = {0}, wait[16] = {0}, retired = 0, left = 0;
        for (int i = 0; i < n; ++i) {
            int r = reader[i];
            if (op[i] == 2) {
                retired = 1;
                for (int j = 0; j < 16; ++j) if (depth[j]) { wait[j] = 1; ++left; }
            } else if (op[i] == 0) ++depth[r];
            else if (--depth[r] == 0 && wait[r]) { wait[r] = 0; --left; }
            if (retired && !left) return i;
        }
        return -1;
        """, [('New arrival', [(1, 0), (0, 2), (3, 0), (1, 1)], 3),
              ('No readers', [(0, 2)], 0), ('Still live', [(0, 0), (1, 2)], -1),
              ('Nested after retirement', [(3, 0), (0, 2), (3, 0), (3, 1), (3, 1)], 4),
              ('Same ID returns', [(1, 0), (2, 0), (0, 2), (1, 1), (1, 0), (2, 1)], 5),
              ('Exited earlier', [(2, 0), (2, 1), (1, 2)], 2),
              ('Two levels', [(15, 0), (15, 0), (0, 2), (15, 1)], -1)], minimum=1)

    yield lab('L120.5', 'Track the physical copies still live', 25, 'pages', 'process page op',
        'Two processes initially share all pages of a private mapping. pages is 1–32. Each row '
        'writes (0) or unmaps (1) one mapped page for process 0 or 1. Page IDs start at 0. '
        'A write to a shared page creates one private copy. An exclusive page can be written in '
        'place. Unmapping drops a reference and frees a frame when its last reference disappears. '
        'After each event report the total number of frames still mapped across both processes.',
        'Two mappings can occupy either one or two frames.',
        'Give each virtual page a pair of references. Track whether two live references still share backing.',
        'A write after the other process unmaps a shared page needs no additional frame in this model.',
        """
        int gone[2][32] = {{0}}, split[32] = {0}, live = pages;
        for (int i = 0; i < n; ++i) {
            int p = process[i], k = page[i];
            int shared = !gone[1-p][k] && !split[k];
            if (op[i]) {
                gone[p][k] = 1;
                if (!shared) --live;
            } else if (shared) {
                split[k] = 1;
                ++live;
            }
            out[i] = live;
        }
        """, differential(120, _frames, [
            ('Write then release', [(0, 0, 0), (1, 0, 0), (0, 0, 1), (1, 0, 1)], 1),
            ('Exclusive first', [(1, 1, 1), (0, 1, 0), (0, 1, 1)], 3),
            ('Repeated writes', [(1, 31, 0)]*10, 32)], _page_trace), vector=True, minimum=1)

    yield lab('L121.4', 'Find a first fit after coalescing', 24, 'need align', 'start length',
        'Find the lowest offset for a request of need bytes (1–256) in a 256-byte arena. '
        'Free spans start at 0–255 and have positive length within the arena. They are disjoint, '
        'unsorted and may touch. The allocation can cross touching spans. Its first byte must be '
        'a multiple of align, a power of two from 1 to 128. Return −1 if it cannot fit.',
        'What if the only aligned address wastes the leading bytes?',
        'For a small arena, try marking each free byte and testing aligned starts in order.',
        'Total free space can be misleading. Alignment and adjacency determine whether one allocation fits.',
        """
        int available[256] = {0};
        for (int i = 0; i < n; ++i)
            for (int j = 0; j < length[i]; ++j) available[start[i]+j] = 1;
        for (int at = 0; at <= 256 - need; at += align) {
            int j = 0;
            while (j < need && available[at+j]) ++j;
            if (j == need) return at;
        }
        return -1;
        """, [('Merge reversed', [(12, 8), (3, 9)], 8, 12, 8),
              ('Gap', [(0, 3), (4, 7)], -1, 8, 1), ('Whole arena', [(0, 256)], 0, 256, 128),
              ('Alignment loss', [(1, 8)], -1, 8, 8), ('First by address', [(224, 32), (62, 6)], 64, 4, 4),
              ('Final byte', [(255, 1)], 255, 1, 1), ('Empty', [], -1, 1, 1),
              ('Late fit', [(0, 15), (127, 129)], 128, 128, 128)])

    yield lab('L122.4', 'Return a page to the buddy allocator', 23, 'released', 'page',
        'Pages 0–63 form one aligned arena. Input lists the distinct free pages before one '
        'additional allocated page, released, becomes free. Return the order of the largest '
        'fully free aligned block containing released after all possible merges. Order k has '
        '2^k pages and starts at a multiple of that size. Ignore larger free blocks elsewhere.',
        'The new block must include the returned page.',
        'Try the containing aligned block at each order. A single occupied page prevents that merge.',
        'A free run straddling a buddy boundary cannot merge across that boundary at the same order.',
        """
        int free_page[64] = {0};
        free_page[released] = 1;
        for (int i = 0; i < n; ++i) free_page[page[i]] = 1;
        for (int order = 1; order <= 6; ++order) {
            int size = 1 << order, first = released / size * size;
            for (int j = first; j < first + size; ++j)
                if (!free_page[j]) return order - 1;
        }
        return 6;
        """, differential(122, _merge, [
            ('Two merges', [7, 4, 5], 6), ('No buddy', [0, 1, 2, 3, 6], 5),
            ('Maximum', list(range(63)), 63), ('Just released', [], 1),
            ('Across a boundary', [31, 33, 34], 32)], _buddy_trace), limit=63)

    yield lab('L123.4', 'Charge partial slabs to the right cache', 24, '', 'cache capacity live pages',
        'Each row is one slab in cache 0–15, with capacity 1–1024 object slots, live objects '
        '0…capacity and pages 1–64 of 4096 bytes. Each cache keeps its most recently listed empty '
        'slab as a reserve. It can release every other empty slab. Partially occupied slabs cannot '
        'be moved. Return the total bytes releasable now across all caches.',
        'A slot is smaller than a release unit. Which rows can return whole pages?',
        'When a later empty slab appears, the previous reserve for that cache becomes releasable.',
        'The number of free slots alone cannot tell you how much backing memory is reclaimable.',
        """
        (void)capacity;
        int reserve[16] = {0};
        long long bytes = 0;
        for (int i = 0; i < n; ++i) {
            if (live[i]) continue;
            int c = cache[i];
            bytes += 4096LL * reserve[c];
            reserve[c] = pages[i];
        }
        return bytes;
        """, [('Two caches', [(1, 10, 0, 2), (2, 4, 0, 3), (1, 8, 0, 1)], 8192),
              ('Partial', [(0, 1024, 1, 16), (0, 1, 0, 1)], 0),
              ('Last empty wins', [(1, 3, 0, 1), (1, 4, 0, 8), (1, 7, 2, 2)], 4096),
              ('No slabs', [], 0), ('Free slots only', [(0, 5, 1, 2)]*10, 0),
              ('Multiple releases', [(15, 1, 0, 64)]*128, 127*64*4096),
              ('Interleaved', [(1, 1, 0, 1), (2, 1, 0, 2)]*3, 6*4096)])

    yield lab('L124.5', 'Size a cache from a refault budget', 28, 'budget', 'page',
        'Pages 0–31 are read in order. A cache starts empty and evicts its least recently used '
        'page on a miss when full. Hits refresh recency. A miss on a previously seen page is a '
        'refault. First touches are free for this metric. Return the smallest positive capacity '
        'with at most budget refaults (0–128).',
        'For one repeated page, count distinct other pages since its previous use.',
        'A cache holding k pages loses a page once at least k distinct others intervene.',
        'Reuse distance predicts refaults for this exact LRU model. A real kernel has additional reclaim policies.',
        """
        int distance[128], count = 0;
        for (int i = 0; i < n; ++i) {
            int seen[32] = {0}, d = 0;
            for (int j = i - 1; j >= 0; --j) {
                if (page[j] == page[i]) { distance[count++] = d; break; }
                if (!seen[page[j]]) { seen[page[j]] = 1; ++d; }
            }
        }
        for (int cap = 1; cap <= 32; ++cap) {
            int faults = 0;
            for (int j = 0; j < count; ++j) faults += distance[j] >= cap;
            if (faults <= budget) return cap;
        }
        return 32;
        """, differential(124, _capacity, [
            ('Refresh matters', [1, 2, 1, 3, 1], 0), ('Empty', [], 0),
            ('All pages', list(range(32))*2, 0), ('Refault allowed', [0, 1, 0], 1)],
            lambda r: (r.choices(range(12), k=60), r.randrange(20))))

    yield lab('L125.1', 'Find the shared mount ancestor', 24, 'a b', 'mount parent',
        'A complete mount forest uses distinct IDs 0–127. Each parent exists in the table, '
        'and roots name themselves as parent. Rows are unordered. Given two mount IDs a and b '
        'in 0–127, return their lowest common ancestor, counting each mount as its own ancestor. '
        'Return −1 for a missing mount or separate trees. There are no other cycles.',
        'One selected mount may already be an ancestor of the other.',
        'Mark the path from a through its root. Stop at the first marked mount encountered from b.',
        'Parent links define the hierarchy independently of row order or numerical proximity.',
        """
        int up[128], marked[128] = {0};
        for (int i = 0; i < 128; ++i) up[i] = -1;
        for (int i = 0; i < n; ++i) up[mount[i]] = parent[i];
        if (up[a] < 0 || up[b] < 0) return -1;
        for (;;) {
            marked[a] = 1;
            if (a == up[a]) break;
            a = up[a];
        }
        while (!marked[b]) {
            if (b == up[b]) return -1;
            b = up[b];
        }
        return b;
        """, [('Siblings', [(2, 7), (0, 0), (7, 0), (9, 7)], 7, 9, 2),
              ('Separate roots', [(1, 1), (2, 2)], -1, 1, 2),
              ('Direct parent', [(0, 0), (7, 0), (5, 7)], 7, 7, 5),
              ('Missing', [(2, 2)], -1, 0, 2), ('Missing twice', [], -1, 9, 9),
              ('Same', [(127, 127)], 127, 127, 127),
              ('Deep', [(0, 0)]+[(i, i-1) for i in range(1, 128)], 35, 127, 35)])

    yield lab('L126.7', 'Measure time above a queue threshold', 28, 'threshold', 'issued completed',
        'Trace rows give unsorted request lifetimes [issued, completed) in ticks 0–10⁹, with '
        'issued ≤ completed. Return the number of ticks during which at least threshold requests '
        'are outstanding at the same time. threshold is 1–128. A timestamp can contain many events.',
        'Two requests that only touch at a boundary never overlap.',
        'Between consecutive endpoints the count is constant. Consider each interval only once.',
        'Equal average depths can conceal quite different durations of sustained queueing.',
        """
        int t = 0, total = 0;
        while (1) {
            int next = INT_MAX, depth = 0;
            for (int j = 0; j < n; ++j) {
                depth += issued[j] <= t && t < completed[j];
                if (issued[j] > t && issued[j] < next) next = issued[j];
                if (completed[j] > t && completed[j] < next) next = completed[j];
            }
            if (next == INT_MAX) return total;
            if (depth >= threshold) total += next - t;
            t = next;
        }
        """, differential(126, _busy, [
            ('Burst', [(5, 10), (1, 7), (3, 8)], 2),
            ('Touch', [(0, 1), (1, 5), (1, 1)], 2), ('No jobs', [], 1),
            ('Long backlog', [(0, 10**9)]*128, 128)], _requests))

    yield lab('L127.4', 'Reconcile completions by request', 28, '', 'tag op amount',
        'Tags 0–15 start idle. Op 0 starts a transfer of amount bytes (1–10⁹) on an idle '
        'tag. Op 1 completes a positive prefix of the remaining bytes. The tag becomes idle '
        'at zero remaining. Op 2 cancels all remaining bytes on a live tag and has amount 0. '
        'A tag can then be reused. Return the total bytes still owed or −1 for an invalid '
        'transition, a zero-byte completion or an overrun. Completion amounts are 0–10⁹.',
        'A completion for one tag cannot spend another tag’s outstanding bytes.',
        'A reused tag starts a new balance. Partial progress retains the current balance.',
        'Retire a buffer only on a terminal result. This model treats cancellation as confirmed.',
        """
        int owed[16] = {0};
        for (int i = 0; i < n; ++i) {
            int *left = &owed[tag[i]];
            if (!op[i]) {
                if (*left) return -1;
                *left = amount[i];
            } else if (!*left) return -1;
            else if (op[i] == 2) *left = 0;
            else if (!amount[i] || amount[i] > *left) return -1;
            else *left -= amount[i];
        }
        long long total = 0;
        for (int i = 0; i < 16; ++i) total += owed[i];
        return total;
        """, [('Interleave', [(0, 0, 10), (3, 0, 8), (3, 1, 5), (0, 1, 4)], 9),
              ('Reuse', [(1, 0, 5), (1, 1, 5), (1, 0, 7)], 7),
              ('Cancel then reuse', [(0, 0, 5), (0, 2, 0), (0, 0, 4)], 4),
              ('Overrun', [(4, 0, 2), (4, 1, 1), (4, 1, 2)], -1),
              ('Unknown tag', [(1, 1, 2)], -1), ('Early reuse', [(3, 0, 4), (3, 0, 2)], -1),
              ('Zero', [(2, 0, 5), (2, 1, 0)], -1), ('Cancel idle', [(2, 2, 0)], -1),
              ('Outstanding above INT_MAX', [(i, 0, 10**9) for i in range(16)], 16*10**9)])


def _frames(rows, pages):
    refs = {(p, i): i for p in range(2) for i in range(pages)}
    out = []
    for p, i, unmap in rows:
        if unmap:
            del refs[p, i]
        elif refs[p, i] == refs.get((1-p, i)):
            refs[p, i] = pages + i
        out.append(len(set(refs.values())))
    return out


def _page_trace(rng):
    pages = rng.randint(4, 32)
    live = [(p, i) for p in range(2) for i in range(pages)]
    rows = []
    while live and len(rows) < 64:
        ref = rng.choice(live)
        unmap = rng.randrange(2)
        rows.append((*ref, unmap))
        if unmap:
            live.remove(ref)
    return rows, pages


def _merge(rows, page):
    free = set(rows)
    free.add(page)
    order = 0
    while order < 6:
        sibling = ((page >> order) ^ 1) << order
        if not all(j in free for j in range(sibling, sibling+(1 << order))):
            break
        order += 1
    return order


def _buddy_trace(rng):
    page = rng.randrange(64)
    others = [i for i in range(64) if i != page]
    return rng.sample(others, rng.randrange(64)), page


def _capacity(rows, budget):
    for capacity in range(1, 33):
        cache, seen, faults = [], set(), 0
        for page in rows:
            if page in cache:
                cache.remove(page)
            elif page in seen:
                faults += 1
            cache = [page, *cache][:capacity]
            seen.add(page)
        if faults <= budget:
            return capacity


def _busy(rows, threshold):
    events = {}
    for start, end in rows:
        events[start] = events.get(start, 0) + 1
        events[end] = events.get(end, 0) - 1
    count = previous = total = 0
    for time in sorted(events):
        if count >= threshold:
            total += time - previous
        previous, count = time, count + events[time]
    return total


def _requests(rng):
    return ([tuple(sorted(rng.choices(range(64), k=2))) for _ in range(20)], rng.randint(1, 10))
