"""Changed filesystem, device, networking and investigation contracts for L128–L137."""
from practice_labs import lab, differential

from .c_returns import _variation


def tasks():
    yield lab('L128.4', 'Locate a directory entry by its byte name', 30, 'key', 'octet',
        'Validate one simplified directory fragment and locate a one-byte filename equal to '
        'key (1–255). Records have a four-byte little-endian inode, two-byte little-endian record '
        'length, one-byte name length, one ignored type byte, name bytes and padding. A record '
        'must have an eight-byte header, a total length divisible by four, stay inside the fragment '
        'and contain the entire name. Skip unused entries with inode zero but validate their lengths. '
        'Return the byte offset of the first matching record, −1 if absent or −2 if any record is '
        'malformed, even after a match. octet values are 0–255.',
        'The next header follows the whole record, including padding.',
        'Check remaining bytes before each field read. A zero-length record can never make progress.',
        'A lookup result is only trustworthy after the surrounding block has passed structural checks.',
        """
        int found = -1, pos = 0;
        while (pos < n) {
            if (n - pos < 8) return -2;
            int size = octet[pos+4] + 256 * octet[pos+5];
            int len = octet[pos+6];
            if (size % 4 || size > n - pos || size < 8 + len) return -2;
            int used = octet[pos] | octet[pos+1] | octet[pos+2] | octet[pos+3];
            if (found < 0 && used && len == 1 && octet[pos+8] == key) found = pos;
            pos += size;
        }
        return found;
        """, _directory_cases())

    yield lab('L129.2', 'Replay only committed metadata', 28, 'target', 'transaction op value',
        'A teaching journal logs interleaved transactions (IDs 0–31, never reused). Op 0 '
        'stages a replacement value for the target block. Op 1 stages an unrelated block. '
        'Op 2 commits and op 3 aborts the transaction, ignoring value. Each transaction has '
        'at most one terminal record and no later rows. The starting block value is target. '
        'Apply the last staged target value at each commit in log order. Ignore uncommitted '
        'transactions at a crash just after the final row. Values are 0–10⁹. Return the recovered value.',
        'Which value survives when two transactions commit in reverse order?',
        'Record the latest staged value separately for each transaction. Zero is a valid value.',
        'Ordering by transaction ID or write time would publish the wrong version in this model.',
        """
        int have[32] = {0}, staged[32] = {0};
        for (int i = 0; i < n; ++i) {
            int t = transaction[i];
            if (!op[i]) { have[t] = 1; staged[t] = value[i]; }
            if (op[i] == 2 && have[t]) target = staged[t];
        }
        return target;
        """, [('Commit order', [(7, 0, 9), (1, 0, 4), (1, 2, 0), (7, 2, 0)], 9, 3),
              ('Crash before commit', [(1, 0, 4)], 3, 3), ('Aborted', [(2, 0, 8), (2, 3, 0)], 2, 2),
              ('Last write wins', [(0, 0, 9), (0, 0, 0), (0, 2, 0)], 0, 5),
              ('Other block', [(31, 1, 20), (31, 2, 2)], 7, 7),
              ('No records', [], 10**9, 10**9),
              ('No rollback of committed data', [(1, 0, 1), (1, 2, 5), (2, 0, 6)], 1, 3)])

    yield lab('L130.5', 'Resolve names through stacked layers', 25, '', 'name kind',
        'A directory scan lists layers from highest priority to lowest. A name ID is 0–63. '
        'Kind 0 is a real entry, 1 is a whiteout hiding that name, and 2 is an opaque-directory '
        'marker after the current layer, hiding every lower layer and ignoring name. Each name '
        'occurs at most once per layer. Return how many distinct names are visible in the merged view.',
        'Can a lower whiteout hide a higher file?',
        'Track the first decision about each name. A directory marker has a wider scope.',
        'A whiteout resolves one lookup to absent. An opaque directory terminates the lower scan.',
        """
        int seen[64] = {0}, visible = 0;
        for (int i = 0; i < n; ++i) {
            if (kind[i] == 2) break;
            int k = name[i];
            if (!seen[k] && kind[i] == 0) ++visible;
            seen[k] = 1;
        }
        return visible;
        """, [('Hidden and replaced', [(1, 1), (2, 0), (1, 0), (2, 1), (8, 0)], 2),
              ('Opaque', [(2, 0), (0, 2), (4, 0)], 1), ('No lower names', [(0, 2), (63, 0)], 0),
              ('Repeated', [(63, 0)]*8, 1), ('Whiteouts', [(1, 1), (1, 1), (1, 0)], 0),
              ('Empty', [], 0), ('All visible', [(i, 0) for i in range(64)], 64)])

    yield lab('L131.3', 'Commit a split copy at the end of the ring', 27,
        'start', 'offered first_left second_left',
        'A driver reads from a ring of eight bytes. start (0–7) is the first unread index. '
        'Each row is an independent request in a continuing stream. Exactly offered bytes (0–8) '
        'are available for this request. The first copy runs up to the end of the ring or until '
        'all offered bytes fit. If the first copy finishes, copy the rest from index zero. '
        'first_left and second_left count uncopied bytes within their respective planned chunks. '
        'On a partial first copy skip the second, even if its planned result indicates success. '
        'Advance by bytes delivered and report the new head index after every request.',
        'How many bytes could the first copy attempt if the head is six?',
        'A failed first chunk blocks all later bytes of this prefix. Recompute chunk lengths at the next head.',
        'Crediting a successful-looking second chunk after a partial first copy would skip unread data.',
        """
        for (int i = 0; i < n; ++i) {
            int first = offered[i] < 8 - start ? offered[i] : 8 - start;
            int done = first - first_left[i];
            if (!first_left[i]) done += offered[i] - first - second_left[i];
            start = (start + done) % 8;
            out[i] = start;
        }
        """, differential(131, _copies, [
            ('Partial first chunk', [(5, 1, 0), (4, 0, 2)], 6),
            ('Exactly full', [(8, 0, 0), (0, 0, 0)], 0),
            ('Second chunk fault', [(6, 0, 5), (8, 2, 0)], 7)],
            _copy_trace), vector=True, minimum=1)

    yield lab('L132.4', 'Identify a stale device completion', 25, '', 'slot generation op',
        'Every buffer slot (0–15) starts free. Op 0 publishes a new generation (1–10⁹) in a '
        'free slot. Op 1 records a completion for the active generation. Op 2 reclaims a completed '
        'buffer for reuse. Both require an exact generation match. Each new publication on a slot '
        'must strictly increase its generation. Return the first invalid row index or −1 for a '
        'legal prefix. A trace may end with work in flight.',
        'The slot alone cannot distinguish a late reply from a reply to its replacement.',
        'Keep the last generation even after a buffer becomes free.',
        'A tag prevents a late notification from returning ownership of a newer buffer.',
        """
        int last[16] = {0}, state[16] = {0};
        for (int i = 0; i < n; ++i) {
            int s = slot[i];
            if (state[s] != op[i]) return i;
            if (!op[i]) {
                if (generation[i] <= last[s]) return i;
                last[s] = generation[i];
            } else if (generation[i] != last[s]) return i;
            state[s] = (op[i] + 1) % 3;
        }
        return -1;
        """, _device_cases())

    yield lab('L133.2', 'Route through the surviving interfaces', 25, 'address down',
        'network bits metric interface',
        'A compact routing table uses 16-bit destination and network addresses 0–65535. '
        'bits (0–16) specifies the high prefix bits. Ignore host bits in network. '
        'Skip routes on the failed interface down and any rows without a prefix match. '
        'Among remaining routes choose the longest prefix, then smallest metric (0–10⁹), '
        'then earliest input row. Interface IDs and down are 0–31. Return the winning '
        'interface ID or −1 when unreachable.',
        'A default route is a zero-bit prefix.',
        'Discard unavailable routes before comparing prefix lengths. A tie must keep its first winner.',
        'A narrower route can lose its preferred interface. The fallback still has to match the destination.',
        """
        int best = -1;
        for (int i = 0; i < n; ++i) {
            int shift = 16 - bits[i];
            if (interface[i] == down || (network[i] >> shift) != (address >> shift)) continue;
            if (best < 0 || bits[i] > bits[best] ||
                (bits[i] == bits[best] && metric[i] < metric[best])) best = i;
        }
        return best < 0 ? -1 : interface[best];
        """, differential(133, _route, [
            ('Failed host route', [(100, 16, 0, 2), (111, 12, 9, 1), (0, 0, 0, 5)], 100, 2),
            ('Only failed', [(0, 0, 8, 1)], 65535, 1),
            ('Tie', [(65535, 16, 8, 4), (65535, 16, 8, 3)], 65535, 0),
            ('Host bits', [(255, 8, 1, 1), (0, 8, 0, 2)], 8, 0), ('Empty', [], 1, 1)],
            _routes))

    yield _variation('L134.4', 'Detect truncation on a real datagram socket', 30,
        """A Linux datagram has arrived on a local SOCK_DGRAM socket. Consume exactly one message, including a zero-byte message. Copy at most cap bytes to out. Return its full original length, even when truncated. Preserve the remaining output bytes. Return −1 on error.

Run takes cap (0–6), length (0–12), then length decimal bytes. The driver queues this message and a one-byte marker. It prints the returned length and six output bytes initially set to 99, then checks that the marker is next. The supplied local socket pair preserves message boundaries like UDP, without network traffic. Use the Linux receive interface from `<sys/socket.h>`.""",
        'int measure(int fd, unsigned char out[6], int cap)',
        '(void)fd; (void)out; (void)cap;\nreturn -1;',
        """ssize_t n = recv(fd, out, (size_t)cap, MSG_TRUNC);
return n < 0 ? -1 : (int)n;""",
        r"""
int main(void) {
    unsigned char data[12], marker = 127, next[2], out[6] = {99,99,99,99,99,99};
    int fd[2], n, cap;
    if (scanf("%d%d", &cap, &n) != 2 || cap < 0 || cap > 6 || n < 0 || n > 12) return 1;
    for (int i = 0; i < n; ++i) if (scanf("%hhu", data+i) != 1) return 1;
    if (socketpair(AF_UNIX, SOCK_DGRAM, 0, fd) || send(fd[0], data, n, 0) != n ||
        send(fd[0], &marker, 1, 0) != 1) return 1;
    int result = measure(fd[1], out, cap);
    if (recv(fd[1], next, 2, MSG_DONTWAIT) != 1 || next[0] != marker) {
        puts("Second message missing or first message still pending");
        return 0;
    }
    printf("%d", result);
    for (int i = 0; i < 6; ++i) printf(" %d", out[i]);
    puts("");
}""", [(label, ' '.join(map(str, [cap, len(data), *data])),
           ' '.join(map(str, [len(data), *data[:cap], *([99]*(6-len(data[:cap])))])))
          for label, cap, data in [
              ('Truncated', 2, [0, 255, 18, 1]), ('Zero payload', 6, []), ('Zero buffer', 0, [1, 2]),
              ('Exact', 3, [10, 12, 9]), ('Short', 6, [64]), ('Both zero', 0, []),
              ('Long', 6, list(range(12)))]],
        ['A datagram read consumes the message even when the buffer is short.',
         'Look for a Linux receive flag that asks for the original length on truncation.'],
        'MSG_TRUNC as an input flag reports the original datagram length. Only the prefix that fits reaches memory.',
        source='lab-l134', helpers='#include <sys/socket.h>\n')

    yield lab('L135.4', 'Translate a user ID through two namespaces', 25, 'uid',
        'stage inside outside length',
        'Stage 0 translates a child ID to its parent namespace. Stage 1 translates the '
        'parent ID to the host. In each stage a row maps length consecutive IDs beginning '
        'at inside to consecutive IDs beginning at outside. A stage’s source ranges are '
        'disjoint. Rows are unsorted. Each range is within 0–10⁹, length ≥ 1 and uid is in '
        '0–10⁹. Return the host ID, −1 if the child mapping is absent or −2 if the parent '
        'mapping is absent.',
        'The first translation changes which ID you search for in the second stage.',
        'Once a row matches, finish that stage. Its output might also appear as an input in the same stage.',
        'An unmapped ID at either boundary prevents a complete translation.',
        """
        for (int pass = 0; pass < 2; ++pass) {
            int i = 0;
            for (; i < n; ++i) {
                int delta = uid - inside[i];
                if (stage[i] == pass && delta >= 0 && delta < length[i]) {
                    uid = outside[i] + delta;
                    break;
                }
            }
            if (i == n) return -1 - pass;
        }
        return uid;
        """, [('Parent first', [(1, 10, 500, 3), (0, 3, 10, 4)], 502, 5),
              ('End excluded', [(0, 3, 10, 4), (1, 14, 0, 1)], -1, 7),
              ('Parent missing', [(0, 3, 10, 4), (1, 3, 45, 4)], -2, 3), ('Empty', [], -1, 0),
              ('Identity', [(0, 0, 0, 1), (1, 0, 0, 1)], 0, 0),
              ('Map once', [(0, 0, 10, 1), (0, 10, 20, 1), (1, 10, 7, 1)], 7, 0),
              ('Upper end', [(0, 10**9, 0, 1), (1, 0, 10**9, 1)], 10**9, 10**9)])

    yield lab('L136.4', 'Check permissions at both translation stages', 25,
        'address write', 'stage page frame writable',
        'In a small virtual machine both tables use 256-byte pages. Translate address '
        '(0–65535) first through guest stage 0, then through host stage 1. Each unique '
        '(stage,page) maps to a frame, with page and frame IDs 0–255. Rows are unordered. '
        'All mappings permit reads. When write is 1 require writable=1 at both stages. '
        'Return the translated byte address, −1 for a missing guest page, −2 for guest '
        'denial, −3 for a missing host page or −4 for host denial. Stop at the first fault.',
        'Which part of a byte address survives both stages?',
        'A guest write denial decides the result even if the next table has no matching entry.',
        'The host may restrict a permission that the guest granted. Each fault label identifies one boundary.',
        """
        int key = address / 256;
        for (int s = 0; s < 2; ++s) {
            int i = 0;
            while (i < n && (stage[i] != s || page[i] != key)) ++i;
            if (i == n) return -1 - 2*s;
            if (write && !writable[i]) return -2 - 2*s;
            key = frame[i];
        }
        return key * 256 + address % 256;
        """, [('Read-only host', [(1, 7, 9, 0), (0, 1, 7, 1)], -4, 269, 1),
              ('Same read', [(1, 7, 9, 0), (0, 1, 7, 1)], 2317, 269, 0),
              ('Guest first', [(0, 0, 2, 0)], -2, 0, 1),
              ('Missing host', [(0, 0, 2, 1), (1, 0, 0, 0)], -3, 5, 1), ('No guest', [], -1, 7, 0),
              ('Full write', [(0, 0, 255, 1), (1, 255, 255, 1)], 65535, 255, 1),
              ('Guest read', [(0, 255, 0, 0), (1, 0, 0, 0)], 255, 65535, 0)])

    yield lab('L137.4', 'Find the request with most unexplained time', 35,
        'duration', 'request begin end',
        'Each observed request (ID 0–31) ran for the same duration of 1–10⁹ ticks. Each row '
        'describes a measured cause covering [begin,end) with 0 ≤ begin ≤ end ≤ duration. '
        'The unsorted rows can overlap, nest or have zero length. For each observed ID, '
        'unexplained time is the part of its duration outside the union of its spans. Return '
        'the ID with the most unexplained time, breaking ties by smaller ID. Include IDs with '
        'only zero-length spans. Return −1 if the trace is empty.',
        'Each request needs its own union. An overlap between different requests is irrelevant.',
        'Consider every interval between distinct endpoints. Charge its duration once to each active request.',
        'The result identifies where more tracing is needed. It cannot explain the missing time itself.',
        """
        int best = -1, least = INT_MAX;
        for (int r = 0; r < 32; ++r) {
            int seen = 0, t = 0, covered = 0;
            while (t < duration) {
                int next = duration, active = 0;
                for (int i = 0; i < n; ++i) {
                    if (request[i] != r) continue;
                    seen = 1;
                    if (begin[i] <= t && t < end[i]) active = 1;
                    if (begin[i] > t && begin[i] < next) next = begin[i];
                    if (end[i] > t && end[i] < next) next = end[i];
                }
                if (active) covered += next - t;
                t = next;
            }
            if (seen && covered < least) { least = covered; best = r; }
        }
        return best;
        """, differential(137, _least, [
            ('Overlapping causes', [(3, 1, 6), (2, 2, 8), (3, 2, 6)], 10),
            ('No events', [], 8), ('Tie', [(30, 4, 8), (6, 5, 9)], 12),
            ('Zero span', [(4, 0, 8), (31, 8, 8)], 8),
            ('Large clock', [(0, 0, 10**9), (5, 1, 10**9)], 10**9)],
            lambda r: ([(r.randrange(6), *sorted(r.choices(range(41), k=2))) for _ in range(50)], 40)))


def _directory_cases():
    def record(inode, name):
        return [*inode.to_bytes(4, 'little'), 12, 0, 1, 0, name, 0, 0, 0]
    a, b = record(0, 42), record(256, 42)
    return [('Unused first', a+b, 12, 42), ('Trailing fragment', b+[2], -2, 42),
            ('First byte only', b[:6]+[2]+b[7:], -1, 42), ('Too short', b[:7], -2, 42),
            ('Different key', b, -1, 99), ('First match', b+b, 0, 42),
            ('Zero length', [0]*8, -2, 42), ('Length too long', b[:-1], -2, 42),
            ('Long name', b[:6]+[5]+b[7:], -2, 42),
            ('Misaligned', b[:4]+[11]+b[5:11], -2, 42),
            ('High length byte', b[:5]+[1]+b[6:], -2, 42)]


def _copies(rows, head):
    out = []
    for size, a, b in rows:
        lost = a + max(0, head+size-8) if a else b
        head = (head + size - lost) % 8
        out.append(head)
    return out


def _copy_trace(rng):
    head = start = rng.randrange(8)
    rows = []
    for _ in range(32):
        size = rng.randrange(9)
        first = min(8-head, size)
        a, b = rng.randint(0, first), rng.randint(0, size-first)
        rows.append((size, a, b))
        head = (head + (first-a if a else size-b)) % 8
    return rows, start


def _device_cases():
    cycle = [(15, 5, step) for step in range(3)]
    return [('Late reply', cycle+[(15, 7, 0), (15, 5, 1)], 4),
            ('Repeated generation', cycle+[(15, 5, 0)], 3), ('Regressed', cycle+[(15, 3, 0)], 3),
            ('Out of order across slots', [(2, 1, 0), *cycle, (2, 1, 1)], -1),
            ('Still active', cycle+[(15, 6, 0)], -1), ('Unknown slot', [(0, 1, 1)], 0),
            ('Completion twice', [*cycle[:2], (15, 5, 1)], 2),
            ('Reclaim wrong tag', [*cycle[:2], (15, 8, 2)], 2),
            ('Premature reclaim', [(1, 1, 0), (1, 1, 2)], 1)]


def _route(rows, address, down):
    viable = [(-bits, metric, i, port) for i, (net, bits, metric, port) in enumerate(rows)
              if port != down and (net ^ address) < (1 << (16-bits))]
    return min(viable)[-1] if viable else -1


def _routes(rng):
    address = rng.randrange(65536)
    rows = [(rng.choice((address, rng.randrange(65536))), rng.randrange(17),
             rng.randrange(10), rng.randrange(4)) for _ in range(20)]
    return rows, address, rng.randrange(4)


def _least(rows, duration):
    def covered(key):
        total = right = 0
        for _, a, b in sorted(row for row in rows if row[0] == key):
            total += max(0, b - max(a, right))
            right = max(b, right)
        return total
    return min({t for t, _, _ in rows}, key=lambda k: (covered(k), k), default=-1)
