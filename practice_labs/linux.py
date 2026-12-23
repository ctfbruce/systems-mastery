"""Linux exercises on captured records and bounded models, without host access."""
from . import differential, lab


def tasks():
    def access(rows, want):
        for owner, member, user, group, other in rows:
            effective = user if owner else group if member else other
            yield int(effective & want == want)

    yield lab('L103.2', 'Which permission bits apply?', 15, 'want', 'owner member user group other',
        'Each row describes one ordinary file. The first two flags say whether the caller owns it '
        'and belongs to its group (0 or 1). The remaining fields and want are rwx masks 0…7 '
        '(read 4, write 2, execute 1). Report 1 if the selected class grants every requested bit, '
        'otherwise 0. Assume no ACL or privilege override.',
        'What if the owner belongs to a more permissive group?',
        'Select exactly one class in owner, group, other order. Then test every requested bit.',
        'Selection happens before the permission check. A denied owner cannot fall through to the group.',
        """
        for (int i = 0; i < n; ++i) {
            int mask = owner[i] ? user[i] : member[i] ? group[i] : other[i];
            out[i] = (mask & want) == want;
        }
        """, differential(103, access, [
            ('Owner also in group', [(1, 1, 4, 6, 7), (0, 1, 0, 6, 0)], 2),
            ('No fallback', [(0, 1, 7, 0, 7)], 4), ('Every bit', [(0, 0, 0, 0, 4)], 6),
            ('No bits requested', [(1, 0, 0, 0, 0)], 0)],
            lambda r: ([(r.randrange(2), r.randrange(2), *r.choices(range(8), k=3))
                        for _ in range(16)], r.randrange(8))), vector=True, minimum=1)

    yield lab('L104.2', 'Apply the access ACL ceiling', 25, 'mask other', 'owner named group1 group2',
        'Each row gives permissions of matching ACL entries for one caller. A missing match is −1. '
        'All other values are rwx masks 0…7. Return the effective mask. The owner wins outright, '
        'then a named user, then the union of matching groups for individual permission bits, '
        'then other. Apply the ACL mask only to named users and groups. A zero match still wins.',
        'Which two classes bypass the mask?',
        'Keep “no match” separate from a match with every bit removed.',
        'Mask only the chosen class. A matching named user stops the search even when masking removes all rights.',
        """
        for (int i = 0; i < n; ++i) {
            int a = group1[i], b = group2[i];
            if (owner[i] >= 0) out[i] = owner[i];
            else if (named[i] >= 0) out[i] = named[i] & mask;
            else if (a >= 0 || b >= 0)
                out[i] = ((a < 0 ? 0 : a) | (b < 0 ? 0 : b)) & mask;
            else out[i] = other;
        }
        """, [
            ('Mask and owner', [(-1, 7, 2, -1), (7, -1, -1, -1)], [4, 7], 4, 1),
            ('Two groups', [(-1, -1, 4, 2)], [6], 7, 1),
            ('Zero still matches', [(-1, 0, 7, 7), (-1, -1, -1, 0)], [0, 0], 7, 7),
            ('Other bypasses mask', [(-1, -1, -1, -1)], [6], 0, 6),
            ('Group ceiling', [(-1, -1, 5, 2), (-1, -1, -1, 6)], [3, 2], 3, 4),
            ('Owner denied', [(0, 7, 7, 7)], [0], 7, 7)], vector=True, minimum=1)

    yield lab('L107.5', 'Read a child’s final status', 20, '', 'status',
        'Decode Linux waitpid status words (decimal integers). Report the exit code for normal exit, '
        'the negative signal number for termination by signal, and −256 for a stopped child. '
        'Only these three event kinds appear. Use the macros in <sys/wait.h>.',
        'A stop notification does not mean the child died.',
        'Guard WEXITSTATUS and WTERMSIG with the corresponding status predicates.',
        'The status word tags distinct outcomes. A signal with the core flag set still has the same signal number.',
        """
        for (int i = 0; i < n; ++i) {
            if (WIFEXITED(status[i])) out[i] = WEXITSTATUS(status[i]);
            else if (WIFSIGNALED(status[i])) out[i] = -WTERMSIG(status[i]);
            else out[i] = -256;
        }
        """, [
            ('Normal and killed', [0, 512, 9], [0, 2, -9]), ('Core flag', [139], [-11]),
            ('Largest exit', [65280], [255]), ('Stopped', [19*256+127], [-256]),
            ('Multiple outcomes', [15, 256, 5*256+127, 134], [-15, 1, -256, -6]),
            ('Shell convention differs', [137*256], [137])], vector=True, minimum=1,
        helpers='#include <sys/wait.h>')

    yield lab('L108.1', 'Drain a pipe after the producer exits', 20, 'writers queued', 'request closed',
        'Model one nonblocking pipe with `writers` open write ends (0…32) and `queued` bytes (0…10000). '
        'Before each read, `closed` writers disappear (0 through the remaining count). No new data arrives. '
        'For a positive `request` of up to 10000 bytes, report bytes read, 0 at EOF or −1 for EAGAIN.',
        'Closing the last writer leaves buffered data available.',
        'Test for buffered bytes first. An empty pipe needs a second test for surviving writers.',
        'Only an empty pipe without a writer reports EOF. Each successful read consumes exactly its returned bytes.',
        """
        for (int i = 0; i < n; ++i) {
            writers -= closed[i];
            int take = request[i] < queued ? request[i] : queued;
            out[i] = take ? take : writers ? -1 : 0;
            queued -= take;
        }
        """, [
            ('Duplicate writer', [(4, 1), (1, 0), (1, 1)], [3, -1, 0], 2, 3),
            ('Tail after close', [(2, 1), (3, 0), (1, 0)], [2, 1, 0], 1, 3),
            ('Empty and live', [(1, 0)], [-1], 1, 0), ('Empty and dead', [(5, 0)], [0], 0, 0),
            ('Repeated drain', [(1, 0)]*4, [1, 1, 1, -1], 1, 3),
            ('Many closes', [(10, 8), (20, 24)], [-1, 0], 32, 0)], vector=True, minimum=1)

    yield lab('L109.2', 'Reconstruct handler invocations', 15, '', 'event',
        'Replay one standard signal with a handler installed. Initially unblocked, no pending signal. '
        'Event 0 blocks, 1 sends and 2 unblocks. An unblocked delivery runs to completion before '
        'the next row. Blocked sends coalesce. Return the number of completed invocations at trace end.',
        'Think of pending as a bit.',
        'Clear the pending bit only when the handler runs.',
        'Repeated blocked sends produce a single pending signal. An unblock with nothing pending is silent.',
        """
        int blocked = 0, pending = 0, calls = 0;
        for (int i = 0; i < n; ++i) {
            if (event[i] == 1) pending = 1;
            else blocked = event[i] == 0;
            if (pending && !blocked) { ++calls; pending = 0; }
        }
        return calls;
        """, [
            ('Coalescing', [0, 1, 1, 2, 1], 2), ('Still pending', [0, 1], 0),
            ('Direct', [1, 1, 1], 3), ('Repeated block', [0, 1, 0, 2, 2], 1),
            ('Two cycles', [0, 1, 2]*2, 2), ('Idle', [], 0), ('Toggle', [0, 2], 0)])

    yield lab('L110.5', 'Isolate one service invocation', 20, 'target', 'invocation pid event',
        'A merged journal contains unrelated services and reused process IDs. Each row has a positive '
        'invocation ID, PID and event (1 start, 2 ready, 3 request, 4 exit). For the requested positive '
        'invocation ID count requests logged after its first ready and before its exit. Missing ready '
        'means zero. IDs identify a single run, which may have several worker PIDs.',
        'Which ID survives a handoff to a worker?',
        'Skip foreign invocations before updating readiness or considering an exit.',
        'Readiness starts the service window. A PID alone can join unrelated runs or omit a worker.',
        """
        (void)pid;
        int ready = 0, total = 0;
        for (int i = 0; i < n; ++i) {
            if (invocation[i] != target) continue;
            if (event[i] == 4) break;
            if (event[i] == 2) ready = 1;
            if (event[i] == 3 && ready) ++total;
        }
        return total;
        """, [
            ('PID reuse', [(1, 7, 2), (1, 7, 4), (2, 7, 2), (2, 7, 3)], 1, 2),
            ('No readiness', [(2, 3, 1), (2, 3, 3)], 0, 2), ('No rows', [], 0, 1),
            ('Multiple workers', [(1, 9, 2), (1, 5, 3), (1, 6, 3)], 2, 1),
            ('Foreign exit', [(1, 4, 2), (2, 5, 4), (1, 4, 3)], 1, 1),
            ('Before ready', [(1, 4, 3), (1, 4, 2), (1, 4, 3), (1, 4, 4)], 1, 1)],
        dimension='diagnosis')

    yield lab('L111.4', 'One descriptor, two workers', 20, 'shared', 'worker op',
        'Workers 0 and 1 begin with descriptor 3 open. Their tables are shared if shared = 1, '
        'otherwise copied. Replay ordered operations on that slot. For op 0 inspect, 1 close, '
        '2 install a fresh file. Report 1 if the slot is open for the acting worker after the operation, '
        'else 0. Closing an absent slot leaves it absent.',
        'A copied table and a shared table start with identical visible entries.',
        'Use the same slot index for both workers only when shared is set.',
        'A shared table aliases subsequent slot changes. A copied table keeps its own reference when another worker closes.',
        """
        int open_slot[2] = {1, 1};
        for (int i = 0; i < n; ++i) {
            int table = shared ? 0 : worker[i];
            if (op[i] != 0) open_slot[table] = op[i] == 2;
            out[i] = open_slot[table];
        }
        """, [
            ('Shared close', [(0, 1), (1, 0)], [0, 0], 1), ('Copy', [(0, 1), (1, 0)], [0, 1], 0),
            ('Install shared', [(1, 1), (0, 2), (1, 0)], [0, 1, 1], 1),
            ('Independent install', [(1, 1), (0, 2), (1, 0)], [0, 1, 0], 0),
            ('Inspect twice', [(0, 0), (0, 0)], [1, 1], 0),
            ('Repeated close', [(0, 1), (0, 1), (0, 2)], [0, 0, 1], 0)], vector=True, minimum=1)

    yield lab('L112.4', 'Audit a waiter after a wake', 20, '', 'event',
        'One consumer guards a counted resource initially at zero. Events are 0 wake, 1 publish '
        'one unit, 2 consume one unit and 3 interrupted wait. Find the first zero-based consume '
        'index without a published unit, or −1 if valid. A wake or interruption grants no unit.',
        'Which events change the predicate?',
        'Increment only on publish. Test the count before subtracting for a consume.',
        'A wake gives the consumer another chance to check the predicate. Only publication changes availability.',
        """
        int available = 0;
        for (int i = 0; i < n; ++i) {
            if (event[i] == 1) ++available;
            if (event[i] == 2) {
                if (!available) return i;
                --available;
            }
        }
        return -1;
        """, [
            ('Spurious wake', [0, 2], 1), ('Early publication', [1, 2], -1), ('No events', [], -1),
            ('Interrupted', [3, 0, 3, 2], 3), ('Double consume', [1, 0, 2, 2], 3),
            ('Two units', [1, 1, 0, 2, 2], -1), ('Immediate', [2], 0)], dimension='diagnosis')

    yield lab('L113.7', 'Triage the guest init fallback', 20, '', 'present executable interpreter',
        'A disposable guest tries init candidates in order. Three flags (0 or 1) show whether '
        'the file exists, has execute permission and has its required interpreter available. '
        'Report −1 for missing file, −2 for denied execution, −3 for missing interpreter or 1 for success, '
        'in that priority order. After the first success report 0 for every untried row. '
        'These labels are specific to this lab.',
        'An interpreter failure can surface as the same missing-path error as a missing program.',
        'Check the candidate itself before its interpreter. Remember the first successful launch.',
        'The trace includes filesystem probes that distinguish the two missing paths. Later candidates are never attempted after success.',
        """
        int booted = 0;
        for (int i = 0; i < n; ++i) {
            if (booted) out[i] = 0;
            else if (!present[i]) out[i] = -1;
            else if (!executable[i]) out[i] = -2;
            else if (!interpreter[i]) out[i] = -3;
            else { booted = 1; out[i] = 1; }
        }
        """, [
            ('Fallback', [(1, 1, 0), (1, 1, 1), (1, 1, 1)], [-3, 1, 0]),
            ('Missing', [(0, 0, 0)], [-1]), ('Denied', [(1, 0, 1)], [-2]),
            ('Denied before lookup', [(1, 0, 0)], [-2]), ('Skip absent', [(1, 1, 1), (0, 0, 0)], [1, 0]),
            ('None boot', [(0, 1, 1), (1, 1, 0)], [-1, -3])], vector=True, minimum=1, dimension='diagnosis')

    yield lab('L114.3', 'Join interleaved syscall spans', 25, '', 'tid enter tick',
        'Events ordered by nondecreasing ticks (0…10⁹) are entries (enter = 1) or returns (0) '
        'for threads 0…31. Each thread can have one active call. A new entry replaces an unmatched '
        'one. At a paired return report elapsed ticks and consume the entry. Report −1 on all other rows.',
        'Which key stays stable if a thread changes CPU?',
        'Store one start time per TID. A timestamp of zero is a valid start.',
        'Pairing by thread prevents overlaps on different threads from corrupting the measured duration.',
        """
        int start[32];
        for (int i = 0; i < 32; ++i) start[i] = -1;
        for (int i = 0; i < n; ++i) {
            int t = tid[i];
            out[i] = !enter[i] && start[t] >= 0 ? tick[i] - start[t] : -1;
            start[t] = enter[i] ? tick[i] : -1;
        }
        """, [
            ('Overlap', [(1, 1, 0), (3, 1, 2), (1, 0, 4), (3, 0, 9)], [-1, -1, 4, 7]),
            ('Missing start', [(2, 0, 4)], [-1]), ('Zero duration', [(0, 1, 0), (0, 0, 0)], [-1, 0]),
            ('Lost return', [(31, 1, 1), (31, 1, 8), (31, 0, 9)], [-1, -1, 1]),
            ('Duplicate return', [(1, 1, 4), (1, 0, 7), (1, 0, 8)], [-1, 3, -1]),
            ('Long span', [(7, 1, 0), (7, 0, 10**9)], [-1, 10**9])], vector=True, minimum=1)

    def unwind(rows):
        stack = []
        for key, ok in rows:
            if not ok:
                return stack[::-1] + [0]*(len(rows)-len(stack))
            stack.append(key)
        return [0]*len(rows)

    yield lab('L115.4', 'Unwind a failed module initialisation', 20, '', 'resource success',
        'Each row is a planned acquisition of a distinct resource ID (1…1000). At the first '
        'failure (success = 0) abort setup and release every prior success (1) in reverse order. '
        'Write that release sequence at the front of out, padded with zeros to n. If setup '
        'succeeds, leave every resource live and write all zeros.',
        'Is the failed resource owned?',
        'Find the number of successes before the failure. Index backwards through just that prefix.',
        'The error path owns exactly the successful prefix. A fully successful load defers cleanup to teardown.',
        """
        int owned = 0;
        while (owned < n && success[owned]) ++owned;
        for (int i = 0; i < n; ++i)
            out[i] = owned < n && i < owned ? resource[owned - i - 1] : 0;
        """, differential(115, unwind, [
            ('Late failure', [(7, 1), (4, 1), (8, 0)]), ('First failure', [(2, 0)]),
            ('All live', [(1, 1), (2, 1)]), ('Skip later rows', [(5, 1), (6, 0), (3, 1)])],
            lambda r: ([(k, int(r.randrange(4) != 0)) for k in r.sample(range(1, 50), 10)],)),
        vector=True, minimum=1)

    yield lab('L116.5', 'Reconcile timer expirations', 20, 'first period', 'now',
        'A periodic timer fires at first and every period ticks thereafter. first and period '
        'are 1…10⁹. Each row is a nonblocking drain at a nondecreasing time 0…10⁹. '
        'Report the number of unread expirations including those exactly at now. Report 0 if none.',
        'The first expiration contributes one even before a whole period has elapsed.',
        'Compute total expirations since arming and subtract the previous total.',
        'Absolute deadlines preserve phase when a reader runs late. A drain consumes all missed ticks at once.',
        """
        int consumed = 0;
        for (int i = 0; i < n; ++i) {
            int total = now[i] < first ? 0 : 1 + (now[i] - first) / period;
            out[i] = total - consumed;
            consumed = total;
        }
        """, differential(116, lambda times, first, p: [len(range(first, t+1, p)) - len(range(first, s+1, p))
            for s, t in zip([0]+times, times)], [
            ('Catch up', [2, 4, 11, 12], 3, 2), ('Exact tick', [10, 10, 15], 10, 5),
            ('Late first read', [10**9], 1, 1), ('Too early', [0, 1, 2], 5, 4)],
            lambda r: (sorted(r.choices(range(100), k=17)), r.randint(1, 20), r.randint(1, 15))),
        vector=True, minimum=1)

    yield lab('L118.4', 'Find the first circular lock order', 35, '', 'held acquired',
        'Each observation adds a directed edge from a held lock to a newly acquired lock. '
        'IDs are 0…15. Return the first zero-based row completing a directed cycle, including a self-loop, '
        'or −1. A cycle indicates potential deadlock. No live kernel is involved.',
        'The new edge completes a cycle if the destination already reaches the source.',
        'Search from the destination through previous edges. Mark visited locks when enqueuing.',
        'Only the new edge can close the first cycle. Reachability catches longer chains as well as reversed pairs.',
        """
        for (int i = 0; i < n; ++i) {
            int q[16], seen[16] = {0}, tail = 1;
            q[0] = acquired[i];
            seen[q[0]] = 1;
            for (int head = 0; head < tail; ++head) {
                if (q[head] == held[i]) return i;
                for (int j = 0; j < i; ++j) {
                    if (held[j] != q[head] || seen[acquired[j]]) continue;
                    q[tail++] = acquired[j];
                    seen[acquired[j]] = 1;
                }
            }
        }
        return -1;
        """, [
            ('Three-lock cycle', [(1, 2), (2, 3), (3, 1)], 2), ('Empty', [], -1),
            ('Reversed', [(0, 1), (1, 0), (0, 0)], 1), ('Self', [(15, 15)], 0),
            ('Diamond', [(1, 2), (1, 3), (2, 4), (3, 4), (1, 2)], -1),
            ('Unordered path', [(1, 3), (4, 2), (2, 1), (3, 4)], 3),
            ('All locks', [(i, i+1) for i in range(15)]+[(15, 0)], 15)], dimension='diagnosis')

    yield lab('L119.5', 'Retire an old routing table', 20, 'retire', 'enter leave',
        'Use an idealised grace period. A pointer is replaced at retire before any reader '
        'starting at that tick enters. Each reader holds its snapshot on [enter, leave). '
        'Return the earliest tick at or after retire when all readers of the old pointer have left. '
        'Times are 0…10⁹ with enter < leave. Ignore scheduling overhead.',
        'Which readers can have obtained the old pointer?',
        'Use retire as a lower bound. Ignore entries at or after that time.',
        'Only pre-existing readers can delay reclamation in this model. Their intervals may overlap.',
        """
        int safe = retire;
        for (int i = 0; i < n; ++i)
            if (enter[i] < retire && leave[i] > safe) safe = leave[i];
        return safe;
        """, [
            ('Later readers', [(1, 8), (6, 20)], 8, 5), ('Empty', [], 5, 5),
            ('Exactly at swap', [(5, 7)], 5, 5), ('Already left', [(1, 3), (2, 4)], 6, 6),
            ('Overlapping', [(2, 30), (1, 20), (0, 10)], 30, 3),
            ('No transitive wait', [(0, 8), (7, 9), (8, 12)], 8, 1)])

    yield lab('L120.5', 'Count private page copies', 20, 'pagesize', 'process address',
        'After fork, parent 0 and child 1 share populated private pages. Both stay alive and '
        'each row writes a byte. Model exactly one extra frame on the first write to a shared '
        'page. Report cumulative extra frames after each write. pagesize is 4096 or 8192 and '
        'addresses are 0…1048575. Ignore huge pages and deduplication.',
        'After either process writes, how many mappings still share that page?',
        'Index by virtual page number. Track the first split per page across both processes.',
        'Once the page splits, both processes have private frames. The other process can keep its original frame.',
        """
        (void)process;
        int split[256] = {0}, copies = 0;
        for (int i = 0; i < n; ++i) {
            int page = address[i] / pagesize;
            if (!split[page]) { split[page] = 1; ++copies; }
            out[i] = copies;
        }
        """, [
            ('Both writers', [(1, 0), (0, 1), (1, 4096)], [1, 1, 2], 4096),
            ('Larger pages', [(1, 0), (0, 4096)], [1, 1], 8192),
            ('Boundary', [(1, 4095), (1, 4096)], [1, 2], 4096),
            ('Repeated', [(0, 33)]*4, [1]*4, 4096), ('Last page', [(0, 1048575)], [1], 4096),
            ('Out of order', [(0, 8000), (1, 0), (1, 4097)], [1, 2, 2], 4096)], vector=True, minimum=1)

    def largest(free):
        cells = {x for s, length in free for x in range(s, s+length)}
        return max((next((p-x for p in range(x, 257) if p not in cells)) for x in cells), default=0)

    yield lab('L121.4', 'Coalesce the free list', 25, '', 'start length',
        'In a 256-byte arena each row is a disjoint nonempty free range [start, start + length). '
        'The rows are unsorted and all other bytes are allocated. Return the largest available '
        'contiguous allocation after fully merging adjacent free blocks. Ignore alignment and headers.',
        'Adjacent blocks can arrive in either order.',
        'Sort by starting address. Carry the current merged length across runs of touching blocks.',
        'After sorting, only the immediately preceding end can extend a disjoint range. A gap resets the run.',
        """
        int order[128], current = 0, best = 0, end = -1;
        for (int i = 0; i < n; ++i) {
            int j = i;
            while (j && start[order[j-1]] > start[i]) { order[j] = order[j-1]; --j; }
            order[j] = i;
        }
        for (int i = 0; i < n; ++i) {
            int j = order[i];
            current = (start[j] == end ? current : 0) + length[j];
            end = start[j] + length[j];
            if (current > best) best = current;
        }
        return best;
        """, differential(121, largest, [
            ('Reverse frees', [(32, 8), (20, 12), (40, 1)]), ('Fully allocated', []),
            ('Gaps', [(0, 2), (3, 3)]), ('Whole arena', [(0, 256)]),
            ('Middle bridge', [(0, 20), (21, 4), (20, 1)])],
            lambda r: ([(x, 4) for x in r.sample(range(0, 256, 4), 42)],)))

    def buddy(pages):
        free = set(pages)
        for order in range(6, -1, -1):
            size = 1 << order
            if any(set(range(i, i+size)) <= free for i in range(0, 64, size)):
                return order
        return -1

    yield lab('L122.4', 'Find the largest free buddy', 25, '', 'page',
        'An aligned 64-page zone starts fully allocated. Free the distinct page numbers 0…63 '
        'in the supplied order. Merge all possible buddies. Return the largest free order '
        '(order k is an aligned block of 2^k pages), or −1 for no free page.',
        'Pages 1 and 2 touch. Can they form one aligned order-one block?',
        'At each order flip the current block index’s low bit to find its buddy.',
        'Only equal-order free buddies merge. After merging, the parent index is the child index divided by two.',
        """
        int free_block[7][64] = {{0}}, largest = -1;
        for (int i = 0; i < n; ++i) {
            int index = page[i], order = 0;
            while (order < 6 && free_block[order][index ^ 1]) {
                free_block[order][index ^ 1] = 0;
                index /= 2;
                ++order;
            }
            free_block[order][index] = 1;
            if (order > largest) largest = order;
        }
        return largest;
        """, differential(122, buddy, [
            ('Misaligned pair', [1, 2]), ('Empty', []), ('Aligned', [63, 62]),
            ('Cascade', [3, 0, 2, 1]), ('Whole zone', list(reversed(range(64)))),
            ('Hole', [0, 1, 3, 4, 5, 6, 7])],
            lambda r: (r.sample(range(64), r.randint(1, 63)),)), limit=64)

    yield lab('L123.4', 'Account for slab backing bytes', 20, '', 'objects slot pages',
        'Each independent cache needs `objects` live slots. A slab spans `pages` contiguous 4096-byte pages, '
        'and a slot costs `slot` bytes including padding. Slots cannot cross slabs. Report the minimum '
        'backing bytes for each empty cache. `objects` is 0…10⁶, `pages` is 1…16, `slot` is 1…4096 × `pages`.',
        'Round the slots per slab down first.',
        'Round the slab count up, then multiply using wide arithmetic.',
        'Tail waste repeats in every slab. Rounding total requested bytes once can undercount backing pages.',
        """
        for (int i = 0; i < n; ++i) {
            int bytes = 4096 * pages[i];
            int slots = bytes / slot[i];
            out[i] = ((objects[i] + slots - 1LL) / slots) * bytes;
        }
        """, differential(123, lambda rows: [-(-n // (4096*p//s)) * 4096*p for n, s, p in rows], [
            ('Lost tails', [(5, 1500, 1), (2, 2048, 1)]), ('No objects', [(0, 64, 1)]),
            ('Multi-page', [(2, 5000, 2)]), ('Wide product', [(10**6, 65536, 16)])],
            lambda r: ([(r.randint(1, 10000), r.randint(1, 4096), r.randint(1, 16)) for _ in range(8)],)),
        minimum=1, vector=True)

    def refaults(a, capacity):
        seen, hot = set(), []
        total = 0
        for p in a:
            if p in hot:
                hot.remove(p)
            elif p in seen:
                total += 1
            seen.add(p)
            hot = ([p]+hot)[:capacity]
        return total

    yield lab('L124.5', 'Distinguish cold reads from refaults', 25, 'capacity', 'page',
        'A teaching cache holds capacity pages (1…32) with exact LRU eviction and no readahead. '
        'Count only misses on pages previously seen in the trace. Page IDs are 0…255. '
        'This model makes no claim about the replacement policy of a running kernel.',
        'The first encounter with any page is cold.',
        'Count distinct intervening page IDs since the previous access. Compare with capacity.',
        'A page is evicted once at least capacity distinct other pages have displaced it. Hot hits refresh the last access.',
        """
        int last[256] = {0}, total = 0;
        for (int i = 0; i < n; ++i) {
            int since = last[page[i]];
            if (since) {
                int newer = 0;
                for (int p = 0; p < 256; ++p) newer += last[p] > since;
                if (newer >= capacity) ++total;
            }
            last[page[i]] = i + 1;
        }
        return total;
        """, differential(124, refaults, [
            ('One page too many', [1, 2, 3, 1, 2, 3], 2), ('Cold', [0, 1, 2], 1),
            ('Repeated hit', [255]*5, 1), ('Fits', [1, 2]*5, 2), ('Refresh', [1, 2, 1, 3, 2], 2)],
            lambda r: (r.choices(range(12), k=90), r.randint(1, 12))))

    yield lab('L125.1', 'Reconstruct a mount ancestry', 25, 'target', 'mount parent',
        'Rows are an unordered mount table excerpt. Each positive mount ID appears at most once. '
        'Starting at the positive target ID, count parent edges to a row whose parent is itself '
        '(the fixture root). Return −1 for a missing row or −2 for a longer cycle.',
        'A missing parent can be outside this excerpt.',
        'Follow IDs, never row positions. More than n visits imply a repeated ID.',
        'Stop at a self-parent before testing the visit budget. A finite chain with no root or missing row must cycle.',
        """
        for (int depth = 0; depth <= n; ++depth) {
            int i = 0;
            while (i < n && mount[i] != target) ++i;
            if (i == n) return -1;
            if (parent[i] == target) return depth;
            target = parent[i];
        }
        return -2;
        """, [
            ('Nested', [(9, 4), (1, 1), (4, 1)], 2, 9), ('Root', [(9, 9)], 0, 9),
            ('Outside view', [(6, 7)], -1, 6), ('Missing target', [], -1, 12),
            ('Cycle', [(6, 7), (7, 6)], -2, 6), ('Ignore other tree', [(1, 1), (3, 4)], 0, 1),
            ('Long chain', [(i, max(i-1, 1)) for i in range(1, 129)], 127, 128)], dimension='diagnosis')

    yield lab('L126.7', 'Integrate outstanding block work', 25, 'begin end', 'issue complete',
        'Each request is outstanding on [issue, complete). Return the integral of queue depth '
        'over [begin, end) in request-ticks. All timestamps are 0…10⁹. Intervals may be empty, '
        'unsorted, overlapping or outside the window. The end of an interval never precedes its start.',
        'Two simultaneous requests contribute two units per tick.',
        'Clip each request to the observation window. Discard negative lengths.',
        'Summing clipped lifetimes counts every outstanding request once per covered tick. Divide by window length separately to obtain a mean.',
        """
        long long area = 0;
        for (int i = 0; i < n; ++i) {
            int left = issue[i] > begin ? issue[i] : begin;
            int right = complete[i] < end ? complete[i] : end;
            if (right > left) area += right - left;
        }
        return area;
        """, [
            ('Straddling ends', [(1, 6), (4, 10)], 6, 3, 7),
            ('Completely outside', [(0, 3), (8, 9)], 0, 3, 8), ('Idle', [], 0, 0, 4),
            ('No duration', [(1, 5)], 0, 2, 2), ('Encloses', [(0, 100)], 1, 8, 9),
            ('Wide integral', [(0, 10**9)]*128, 128*10**9, 0, 10**9)])

    yield lab('L127.4', 'Advance only by completed bytes', 20, 'length', 'result',
        'Read length bytes (1…10⁶) through sequential asynchronous completions. Positive results '
        'advance the offset. Zero is EOF. Negative values are terminal errors. Stop on EOF, error '
        'or completion and ignore the rest. Report the confirmed byte count after each row. '
        'A positive live result never exceeds the remaining request.',
        'A short positive result is progress.',
        'Keep a terminal flag. An error after a partial read cannot invalidate the confirmed prefix.',
        'A completion reports the actual transfer. Terminal rows freeze the prefix even if stale completions follow.',
        """
        int done = 0, offset = 0;
        for (int i = 0; i < n; ++i) {
            if (!done) {
                if (result[i] <= 0) done = 1;
                else offset += result[i];
                if (offset == length) done = 1;
            }
            out[i] = offset;
        }
        """, [
            ('Short then error', [3, 2, -5, 1], [3, 5, 5, 5], 10),
            ('Immediate EOF', [0, 1], [0, 0], 6), ('Complete', [4, 5, 1], [4, 9, 9], 9),
            ('Small pieces', [1]*8, list(range(1, 9)), 8), ('Error first', [-11, 2], [0, 0], 4),
            ('Short then EOF', [2, 0, 2], [2, 2, 2], 5)], vector=True, minimum=1)

    def entry(inode, size, name):
        data = inode.to_bytes(4, 'little') + size.to_bytes(2, 'little') + bytes([len(name), 1]) + name
        return list(data.ljust(size, b'\0'))

    first = entry(7, 12, b'abcd')
    yield lab('L128.4', 'Walk an ext4 directory fragment', 35, '', 'octet',
        'Count live records in a complete linear directory fragment, or return −1 for structural damage. '
        'Each row is a byte (0…255). A record starts with a 4-byte little-endian inode (zero means unused), '
        '2-byte little-endian total length, 1-byte name length and 1 ignored type byte. Require length ≥ 8, '
        'a multiple of 4, within the remaining fragment, with room for the name. Validate unused rows too. '
        'Skip padding using the total length. This fixture excludes indexed directories and checksums.',
        'Can you read the header before you know the next length?',
        'Check remaining bytes first. A live inode may have a zero low byte. No terminator is required.',
        'Validate both lengths before stepping. The record length includes header, name and any slack.',
        """
        int count = 0;
        for (int at = 0; at < n; ) {
            if (n - at < 8) return -1;
            int len = octet[at+4] + 256 * octet[at+5];
            if (len < 8 || len % 4 || len > n - at || octet[at+6] > len - 8)
                return -1;
            if (octet[at] | octet[at+1] | octet[at+2] | octet[at+3]) ++count;
            at += len;
        }
        return count;
        """, [
            ('Hole between names', first + entry(0, 12, b'') + entry(256, 16, b'hello'), 2),
            ('Unterminated', first, 1), ('Short header', first+[1, 2], -1),
            ('Name overlaps next', first[:6]+[5]+first[7:], -1), ('Zero length', [0]*8, -1),
            ('High length byte', first[:5]+[1]+first[6:], -1), ('Misaligned', entry(1, 10, b'a'), -1),
            ('No live entries', entry(0, 12, b'x'), 0), ('High inode byte', entry(1 << 24, 12, b'x'), 1),
            ('Missing tail', first[:-1], -1), ('Empty', [], 0)], dimension='diagnosis')

    yield lab('L129.2', 'Locate the last committed journal update', 25, '', 'kind seq',
        'Scan a simplified journal in order. A descriptor (kind 1) begins a transaction with '
        'positive sequence seq, followed by at least one payload (2) and a commit (3), all with '
        'that sequence. A new descriptor drops any unfinished transaction. Any other unexpected '
        'row invalidates the in-progress transaction. Return the sequence of the last valid commit '
        'in log order, or −1. Ignore checksums and replay side effects.',
        'A descriptor and its payload can be present when the commit never reached disk.',
        'Keep pending and last committed sequence numbers separate. Clear pending on a mismatch.',
        'Only a matching commit after payload advances the stable result. An interrupted tail leaves that result intact.',
        """
        int pending = -1, data = 0, last = -1;
        for (int i = 0; i < n; ++i) {
            if (kind[i] == 1) { pending = seq[i]; data = 0; }
            else if (kind[i] == 2 && seq[i] == pending) data = 1;
            else {
                if (kind[i] == 3 && data && seq[i] == pending) last = pending;
                pending = -1;
                data = 0;
            }
        }
        return last;
        """, [
            ('Crash tail', [(1, 7), (2, 7), (3, 7), (1, 8), (2, 8)], 7),
            ('No descriptor', [(2, 1), (3, 1)], -1), ('No payload', [(1, 7), (3, 7)], -1),
            ('Wrong commit', [(1, 4), (2, 4), (3, 5)], -1),
            ('Broken sequence', [(1, 1), (2, 2), (2, 1), (3, 1)], -1),
            ('Log order', [(1, 5), (2, 5), (3, 5), (1, 2), (2, 2), (2, 2), (3, 2)], 2),
            ('Restart', [(1, 1), (2, 1), (1, 2), (3, 2)], -1)], dimension='diagnosis')

    yield lab('L130.5', 'Replay an overlay directory', 25, '', 'name op',
        'Names 0…15 all exist in a read-only lower directory. The upper starts empty. '
        'For the selected name, op 0 inspects, 1 creates or replaces an upper copy and 2 hides '
        'the name with a whiteout. Op 3 remounts with the same upper and 4 resets the entire upper. '
        'After each operation report visibility of that name as 0 absent, 1 lower or 2 upper.',
        'An absent upper entry differs from an explicit whiteout.',
        'Retain three states for each name. A reset affects all names at once.',
        'A whiteout lives in the upper and suppresses lookup in the lower. Keeping the upper preserves it across remounts.',
        """
        int upper[16] = {0};
        for (int i = 0; i < n; ++i) {
            int key = name[i];
            if (op[i] == 4) memset(upper, 0, sizeof upper);
            if (op[i] == 1) upper[key] = 1;
            if (op[i] == 2) upper[key] = -1;
            out[i] = 1 + upper[key];
        }
        """, [
            ('Remount', [(2, 2), (2, 3), (2, 4)], [0, 0, 1]),
            ('Fresh', [(15, 0)], [1]), ('Recreate', [(3, 2), (3, 1)], [0, 2]),
            ('Copy then remove', [(0, 1), (0, 2)], [2, 0]),
            ('Global reset', [(1, 1), (2, 4), (1, 0)], [2, 1, 1]),
            ('Separate names', [(0, 2), (1, 0), (0, 0)], [0, 1, 0])], vector=True, minimum=1)

    yield lab('L132.4', 'Catch early DMA buffer reuse', 25, '', 'slot action',
        'Audit a simplified ring with slots 0…31. Each starts free. The only legal lifecycle '
        'is publish (1), device completes (2), CPU reclaims (3), then repeat. Slots may interleave. '
        'Return the first illegal zero-based row or −1. Outstanding work at trace end is allowed.',
        'Device completion and return to the free pool are separate transitions.',
        'Track the next required action per slot. Reject a mismatch before advancing.',
        'Every slot needs its own state. Reclaim makes that slot eligible for reuse.',
        """
        int stage[32] = {0};
        for (int i = 0; i < n; ++i) {
            int s = slot[i];
            if (stage[s] + 1 != action[i]) return i;
            stage[s] = action[i] % 3;
        }
        return -1;
        """, [
            ('Premature reuse', [(2, 1), (2, 2), (2, 1)], 2), ('Empty', [], -1),
            ('Interleave', [(31, 1), (0, 1), (0, 2), (31, 2), (0, 3), (0, 1)], -1),
            ('Double completion', [(1, 1), (1, 2), (1, 2)], 2), ('No owner', [(0, 2)], 0),
            ('Early reclaim', [(4, 1), (4, 3)], 1), ('Outstanding', [(15, 1)], -1)], dimension='diagnosis')

    def best_route(rows, target):
        matches = [(bits, -metric, -i) for i, (net, bits, metric) in enumerate(rows)
                   if net >> (16-bits) == target >> (16-bits)]
        return -max(matches)[2] if matches else -1

    yield lab('L133.2', 'Choose the outgoing route', 25, 'target', 'network bits metric',
        'This route table uses 16-bit addresses written in decimal (0…65535). Compare the high '
        '`bits` (0…16) of `network` to `target`. Among matching rows prefer the longest prefix, then '
        'the lowest `metric` (0…1000), then the earliest row. Return its zero-based index or −1.',
        'A prefix of zero matches every address.',
        'Discard the low 16−bits digits in binary before comparing. Apply metric only on equal lengths.',
        'Longest prefix wins. Keeping the current best on an exact tie preserves input order.',
        """
        int best = -1;
        for (int i = 0; i < n; ++i) {
            int shift = 16 - bits[i];
            if ((target >> shift) != (network[i] >> shift)) continue;
            if (best < 0 || bits[i] > bits[best] ||
                (bits[i] == bits[best] && metric[i] < metric[best])) best = i;
        }
        return best;
        """, differential(133, best_route, [
            ('Specific over cheap', [(0, 0, 0), (256, 8, 10), (257, 16, 20)], 257),
            ('Miss', [(2, 16, 0)], 3), ('Metric tie', [(0, 0, 5), (0, 0, 4), (0, 0, 4)], 65535),
            ('Host bits', [(511, 8, 9)], 256), ('Empty', [], 0)],
            lambda r: ([(r.randrange(65536), r.randrange(17), r.randrange(20)) for _ in range(32)],
                       r.randrange(65536))))

    yield lab('L134.4', 'Account for truncated UDP payloads', 15, '', 'payload capacity',
        'Each row represents one received datagram of known original payload length and one '
        'receive buffer capacity, both in 0…65535 bytes. Sum discarded payload bytes across '
        'the trace. Excess bytes in a datagram cannot be retrieved by the next read.',
        'A large buffer on a later receive cannot recover a truncated tail.',
        'Compute the positive part of payload minus capacity independently on each row.',
        'Datagram boundaries survive reception. Excess capacity cannot be pooled across messages.',
        """
        long long lost = 0;
        for (int i = 0; i < n; ++i)
            if (payload[i] > capacity[i]) lost += payload[i] - capacity[i];
        return lost;
        """, [
            ('Spare capacity later', [(10, 4), (1, 20)], 6), ('Zero length', [(0, 0)], 0),
            ('Exactly fits', [(20, 20)], 0), ('Discard all', [(65535, 0)], 65535),
            ('Two tails', [(10, 1), (9, 5)], 13), ('Idle', [], 0)])

    yield lab('L135.4', 'Translate a namespace user ID', 20, 'uid', 'inside outside length',
        'Rows are disjoint UID mapping extents. The `length` consecutive IDs beginning at `inside` '
        'map in order to `length` consecutive IDs beginning at `outside`. Each range is nonempty '
        'and stays in 0…2,000,000,000, as does `uid`. Return the mapped outer ID for `uid` or −1 if absent.',
        'Inside ID zero can correspond to a nonzero outer ID.',
        'Subtract the start first, then check whether the offset is in [0, length).',
        'The translation preserves offsets within each extent. Holes have no mapping.',
        """
        for (int i = 0; i < n; ++i) {
            int offset = uid - inside[i];
            if (offset >= 0 && offset < length[i]) return outside[i] + offset;
        }
        return -1;
        """, [
            ('Namespace root', [(0, 100000, 65536)], 100000, 0),
            ('Last ID', [(100, 500, 7)], 506, 106), ('One beyond', [(100, 500, 7)], -1, 107),
            ('Hole', [(0, 40, 5), (9, 70, 4)], -1, 8), ('Unsorted', [(50, 30, 4), (7, 0, 26)], 1, 8),
            ('Empty', [], -1, 0), ('High extent', [(1, 1999999999, 2)], 2000000000, 2)])

    yield lab('L136.4', 'Follow a guest address twice', 25, 'address', 'stage src dst',
        'Use 4096-byte pages. Stage 1 maps guest virtual page numbers to guest physical pages, '
        'stage 2 maps those pages to host physical frames. Rows are unordered and unique by stage '
        'and src. All inputs except stage are nonnegative signed ints. Return the host byte address '
        'for the guest virtual byte address, −1 for a stage 1 miss or −2 for a stage 2 miss.',
        'Keep the byte offset separate from both lookups.',
        'Restart the search for stage 2 even if the first match was at the end.',
        'Both translations operate on page numbers. Widen the final frame number before reconstructing the byte address.',
        """
        long long page = address / 4096;
        for (int level = 1; level <= 2; ++level) {
            int i = 0;
            while (i < n && (stage[i] != level || src[i] != page)) ++i;
            if (i == n) return -level;
            page = dst[i];
        }
        return page * 4096 + address % 4096;
        """, [
            ('Reversed order', [(2, 3, 4), (1, 1, 3)], 16391, 4103),
            ('Guest fault', [(2, 0, 1)], -1, 1), ('Host fault', [(1, 0, 2), (2, 0, 3)], -2, 0),
            ('Final byte', [(1, 0, 0), (2, 0, 0)], 4095, 4095),
            ('High frame', [(1, 2, 7), (2, 7, 2**30)], 2**42, 8192),
            ('Identity', [(1, 1, 1), (2, 1, 1)], 4096, 4096)])

    def covered(events, target):
        return len({t for k, a, b in events if k == target for t in range(a, b)})

    yield lab('L137.4', 'Account for an outlier without double counting', 35, 'target', 'request begin end',
        'Already clipped trace spans describe blocking or scheduling delay on individual requests. '
        'For the target request, return total ticks covered by at least one span. IDs are 0…31. '
        'Intervals [begin, end) are unsorted, with 0 ≤ begin ≤ end ≤ 10⁹. Overlap counts once. '
        'The result measures time covered by evidence. Causality needs further investigation.',
        'Filter by request before combining spans.',
        'Walk endpoints in sorted order. Alternatively, sum each elementary segment if any span covers it.',
        'Between consecutive endpoints the active count is constant. Charge elapsed time once while that count is positive.',
        """
        int at = 0, total = 0;
        for (;;) {
            int next = INT_MAX, active = 0;
            for (int i = 0; i < n; ++i) {
                if (request[i] != target) continue;
                if (begin[i] <= at && at < end[i]) ++active;
                if (begin[i] > at && begin[i] < next) next = begin[i];
                if (end[i] > at && end[i] < next) next = end[i];
            }
            if (next == INT_MAX) break;
            if (active) total += next - at;
            at = next;
        }
        return total;
        """, [
            ('Large gaps', [(7, 0, 1), (7, 1000, 10**9)], 10**9-999, 7),
            *differential(137, covered, [
                ('Overlap', [(1, 4, 10), (1, 0, 7), (2, 0, 20)], 1), ('None', [], 2),
                ('Contained', [(0, 1, 9), (0, 2, 3)], 0), ('Touching', [(1, 1, 3), (1, 3, 4)], 1),
                ('Zero duration', [(0, 4, 4)], 0)],
                lambda r: ([(r.randrange(4), *sorted(r.choices(range(100), k=2))) for _ in range(24)],
                           r.randrange(4)))], dimension='diagnosis')
