"""Changed process, permission and boot problems for L101–L116."""
from practice_labs import lab, differential
from .c_returns import _variation


def script(skill, title, prompt, solution, cases, hints, explain, *, suffix='', minutes=16):
    return dict(skill=skill, title=title, prompt=prompt, kind='shell', minutes=minutes,
                difficulty='Foundation' if minutes < 20 else 'Intermediate',
                starter='# Write your Bash script here.\n', solution=solution, suffix=suffix,
                privateChecks=True, exactOutput=True, examples=cases[:1], cases=cases,
                hints=hints, explain=explain, evidence={skill: ['implementation']})


def tasks():
    yield script('L101.3', 'Prepare arguments for a file exporter',
        'Bash reads two complete input lines, a label and a filename. Set the script’s positional '
        'parameters to exactly three arguments in order. The first is `--label=` followed immediately '
        'by the label, the second is `--` and the third is the filename. Preserve empty values, '
        'backslashes, spaces and literal wildcards. Print the count on its own line, then each '
        'argument inside square brackets on a separate line. Leave the parameters set.',
        r'''IFS= read -r label
IFS= read -r file
set -- "--label=$label" -- "$file"
printf '%s\n' "$#"
printf '[%s]\n' "$@"
''',
        [(name, label+'\n'+file+'\n', f'3\n[--label={label}]\n[--]\n[{file}]\n')
         for name, label, file in [('Export a group', 'ops log', 'dec 2.txt'),
             ('Empty label', '', '-v'), ('Empty filename', 'x', ''), ('Both empty', '', ''),
             ('Wildcards', '*', '/*'), ('Backslashes', r'a\b', 'C:\\x\\'),
             ('Significant spaces', ' a  ', '   '), ('Equals', 'a=b', '--other')]],
        ['Try `set -- first second` and inspect `$#`.', 'Preserve both line boundaries before constructing the arguments.'],
        'Quotes protect each expansion. The separate -- tells a conventional option parser where options end.',
        suffix=r"""
[[ $# == 3 && $1 == --label=* && $2 == -- ]] || exit 1
""")

    yield script('L102.4', 'Keep a reader alive across log rotation',
        'Read two lines into a file named `current`, then open it for reading on Bash descriptor 8. '
        'Read and print its first line through 8. Remove the sole name `current`, then create a new '
        '`current` from the third input line. Print the replacement file, then read and print the '
        'remaining old line through 8. Leave 8 open at EOF. Preserve whitespace and backslashes. '
        'The original file must have zero names. Leave only `current` in this fresh working directory.',
        r'''set -eu
IFS= read -r a
IFS= read -r b
IFS= read -r c
printf '%s\n' "$a" "$b" >current
exec 8<current
IFS= read -r first <&8
printf '%s\n' "$first"
rm current
printf '%s\n' "$c" >current
cat current
IFS= read -r tail <&8
printf '%s\n' "$tail"
''',
        [(label, f'{a}\n{b}\n{c}\n', f'{a}\n{c}\n{b}\n') for label, a, b, c in [
            ('Old tail', 'a', 'b', 'new'), ('Identical lines', 'A', 'A', 'A'),
            ('Empty tail', 'one', '', 'three'), ('Empty new file record', 'A', 'B', ''),
            ('Whitespace', ' a ', '  b', 'c  '), ('Literal characters', '*', '\\n', '-x')]],
        ['`exec 8<current` opens a persistent reader for this script.',
         '`<&8` uses that reader’s current offset. Truncating the old file would erase its second line.'],
        'An unlinked file remains readable through an open descriptor. A reader of the replacement starts on another file.',
        suffix=r"""
: <&8 || exit 1
if IFS= read -r extra <&8; then exit 1; fi
shopt -s nullglob dotglob
files=(*)
[[ -f current && ! -L current && ${#files[@]} == 1 ]] || exit 1
""")

    yield lab('L104.2', 'Audit an ACL mask change', 18, 'before after', 'kind bits need',
        'A policy update changes only the ACL mask. Each row already identifies the winning class. '
        'Kind 0 is owner, 1 named user, 2 a matching group, 3 other. All permissions and masks '
        'are integers 0–7. A request needs every bit in need. Report 1 for newly granted, −1 for '
        'newly denied, 0 if access is unchanged. A zero-bit request always succeeds.',
        'Does the owner lose access when the mask shrinks?', 'Compare the whole request twice, then classify the change.',
        'A changed permission bit can leave a combined request denied in both versions.',
        """
        for (int i = 0; i < n; ++i) {
            int masked = kind[i] == 1 || kind[i] == 2;
            int a = bits[i] & (masked ? before : 7);
            int b = bits[i] & (masked ? after : 7);
            out[i] = ((b & need[i]) == need[i]) - ((a & need[i]) == need[i]);
        }
        """, differential(104, _access,
            [('Mask swapped', [(1, 7, 4), (2, 7, 2), (0, 7, 2)], 4, 2),
             ('No requests', [], 0, 7), ('Combined rights', [(2, 4, 6), (3, 7, 2), (1, 0, 0)], 0, 7),
             ('No change', [(1, 7, 7)], 7, 7)],
            lambda r: ([(r.randrange(4), r.randrange(8), r.randrange(8)) for _ in range(20)],
                       r.randrange(8), r.randrange(8))), vector=True)

    yield lab('L105.5', 'Preserve a short transfer across an error', 18, '', 'result',
        'A syscall wrapper is filling a buffer. Each raw result is 1–1000000000 bytes, '
        '0 for EOF, or a Linux-style error −4095…−1. Retry −4 (EINTR). Stop on EOF or any '
        'other error and ignore later results. Return the bytes obtained, except that a '
        'non-retried error before any progress returns its raw negative value. '
        'Exhausting the trace ends the attempt. Totals may exceed 32 bits.',
        'Try the same error before and after one byte arrives.',
        'Keep a wide count. A retry changes neither the count nor the end condition.',
        'Once a prefix is available this wrapper reports it. The caller can ask for the remainder separately.',
        """
        long long total = 0;
        for (int i = 0; i < n; ++i) {
            if (result[i] == -4) continue;
            if (result[i] <= 0) return total ? total : result[i];
            total += result[i];
        }
        return total;
        """, [('Short then blocked', [3, -4, 7, -11, 4], 10), ('No progress', [-4, -5, 9], -5),
              ('EOF ends', [8, 0, 11], 8), ('Only signals', [-4, -4], 0),
              ('Wide prefix', [10**9]*5, 5*10**9), ('First EOF', [0, -1], 0),
              ('Error limit', [-4095], -4095), ('No calls', [], 0), ('Retry then read', [-4, 12], 12)])

    yield lab('L107.5', 'Reap a group of children once each', 23, '', 'child status',
        'A supervisor receives Linux wait status reports for child IDs 0–31. Reports can be '
        'stopped, continued, exited or killed. Ignore stop and continue. Count each child once '
        'at its first terminal report, ignoring all later duplicate observations. Return how many '
        'children failed by signal or by a nonzero exit code. Status words are decimal values '
        '0–65535. Use the macros from `<sys/wait.h>`.',
        'A child can be stopped, continued and then exit cleanly.', 'Remember whether this ID has already had a final status.',
        'A terminal status ends that child’s lifetime. These IDs are stable across the captured observations.',
        """
        int done[32] = {0}, failed = 0;
        for (int i = 0; i < n; ++i) {
            int c = child[i], s = status[i];
            if (done[c] || (!WIFEXITED(s) && !WIFSIGNALED(s))) continue;
            done[c] = 1;
            if (WIFSIGNALED(s) || WEXITSTATUS(s)) ++failed;
        }
        return failed;
        """, [('Two failures', [(0, 0), (1, 9), (2, 512)], 2),
              ('Resume', [(4, 4991), (4, 65535), (4, 0)], 0),
              ('Repeated signal', [(31, 139), (31, 139)], 1),
              ('Repeated success', [(1, 0), (1, 0)], 0),
              ('No reports', [], 0), ('Interleaved', [(0, 4991), (3, 256), (0, 15), (3, 256)], 2),
              ('Stopped only', [(7, 4991)], 0), ('High exit', [(8, 65280)], 1)],
        helpers='#include <sys/wait.h>')

    yield _variation('L108.1', 'Classify a live pipe with one read', 22,
        """A nonblocking Linux pipe has a single read end fd. Implement `receive` with one read of up to limit bytes. Return the positive byte count, 0 for EOF, −1 for EAGAIN or EWOULDBLOCK, and −2 for other errors. Write only received bytes to out. Leave fd open.

Run takes writers (0 or 1), limit (1–8), size (0–8) and size decimal bytes. The driver fills a real pipe and closes its only write end when writers is zero. It prints your result and the eight output bytes, initially 99. The checker verifies that any bytes beyond the limit remain in the pipe and the reader stays nonblocking. No signals are injected.""",
        'int receive(int fd, unsigned char out[8], int limit)',
        '(void)fd; (void)out; (void)limit;\nreturn -2;',
        """ssize_t n = read(fd, out, (size_t)limit);
if (n >= 0) return (int)n;
return errno == EAGAIN || errno == EWOULDBLOCK ? -1 : -2;""",
        r"""
int main(void) {
    int f[2], writers, limit, size;
    unsigned char out[8], data[8];
    if (scanf("%d%d%d", &writers, &limit, &size) != 3 ||
        limit < 1 || limit > 8 || size < 0 || size > 8) return 1;
    for (int i = 0; i < size; ++i) if (scanf("%hhu", data+i) != 1) return 1;
    for (int i = 0; i < 8; ++i) out[i] = 99;
    if (pipe(f) || fcntl(f[0], F_SETFL, O_NONBLOCK) || write(f[1], data, size) != size) return 1;
    if (!writers) close(f[1]);
    int r = receive(f[0], out, limit);
    int flags = fcntl(f[0], F_GETFL);
    if (flags < 0 || !(flags & O_NONBLOCK)) { puts("Nonblocking reader lost"); return 0; }
    if (size > limit) {
        unsigned char rest[8];
        if (read(f[0], rest, 8) != size - limit) { puts("Wrong unread length"); return 0; }
        for (int i = limit; i < size; ++i)
            if (rest[i-limit] != data[i]) { puts("Unread suffix changed"); return 0; }
    }
    printf("%d", r);
    for (int i = 0; i < 8; ++i) printf(" %u", (unsigned)out[i]);
    puts("");
}""", [(name, ' '.join(map(str, [writers, limit, len(data), *data])),
           ' '.join(map(str, [min(limit, len(data)) if data else -writers,
                              *data[:limit], *([99]*(8-min(limit, len(data))))])))
          for name, writers, limit, data in [('After close', 0, 4, [0, 255]), ('No writer', 0, 1, []),
              ('May still arrive', 1, 8, []), ('Limit wins', 1, 2, [5, 0, 8]),
              ('Full batch', 0, 8, list(range(8))), ('One byte', 1, 7, [23]), ('Old prefix', 0, 1, [0, 1])]],
        ['What distinguishes a return of zero from a return of −1?', 'Inspect errno only when read reported failure.'],
        'An empty pipe reports EOF only after the final writer closes. A zero byte inside a message still counts as data.',
        source='lab-l108', helpers='#define _POSIX_C_SOURCE 200809L\n#include <unistd.h>\n#include <errno.h>\n#include <fcntl.h>\n')

    yield lab('L109.2', 'Release pending signals when the mask changes', 22, 'mask', 'op bits',
        'Four standard signals occupy bits 0–3. mask initially blocks the indicated signals. '
        'An op 0 row raises all signals in bits, op 1 replaces the entire blocked mask with bits. '
        'After each row return the mask of signals delivered at that instant. Deliver all pending '
        'unblocked signals, removing them from the pending set. Repeated blocked arrivals coalesce. '
        'All masks are 0–15. No signals are pending initially.',
        'Raising an already pending standard signal leaves one pending instance.',
        'A change of mask can deliver a signal even if that row contains no arrival.',
        'Pending and blocked are different sets. A signal leaves pending exactly when delivered.',
        """
        int pending = 0;
        for (int i = 0; i < n; ++i) {
            if (op[i]) mask = bits[i];
            else pending |= bits[i];
            out[i] = pending & ~mask;
            pending &= mask;
        }
        """, differential(109, _signals, [
            ('Coalesced', [(0, 3), (0, 1), (1, 0)], 1),
            ('Successive releases', [(0, 15), (1, 12), (1, 0), (1, 0)], 15),
            ('Unblocked', [(0, 8), (0, 8), (1, 8), (0, 8)], 0)],
            lambda r: ([(r.randrange(2), r.randrange(16)) for _ in range(32)], r.randrange(16))),
        vector=True, minimum=1)

    yield lab('L110.5', 'Time only the service’s ready intervals', 20, 'target', 'tick invocation event',
        'A trace interleaves service invocations numbered 0–31. Rows are time ordered, with '
        'ticks 0–10⁹. For target only, event 1 announces ready, 2 withdraws readiness, 3 ends '
        'the invocation and 0 is a log message. Start unready. Repeated ready or unready '
        'announcements have no effect. Count ready ticks until end or the last trace timestamp, '
        'including unrelated rows. Ignore everything after the target ends.',
        'Which event opens a measured interval? What happens on a duplicate announcement?',
        'The trace can end during a ready interval. Use its last timestamp as the boundary.',
        'Invocation IDs separate lifetimes. A message from another process can still establish the observation horizon.',
        """
        int ready = 0, start = 0, total = 0;
        for (int i = 0; i < n; ++i) {
            if (invocation[i] != target) continue;
            if (event[i] == 1 && !ready) { ready = 1; start = tick[i]; }
            if (event[i] >= 2 && ready) { ready = 0; total += tick[i] - start; }
            if (event[i] == 3) return total;
        }
        return total + (ready ? tick[n - 1] - start : 0);
        """, [('Two windows', [(1, 2, 1), (4, 2, 2), (7, 2, 1), (12, 2, 3)], 8, 2),
              ('No records', [], 0, 1), ('Other horizon', [(2, 1, 1), (10, 4, 0)], 8, 1),
              ('Other invocation', [(2, 3, 1), (9, 3, 3)], 0, 2),
              ('Duplicates', [(0, 1, 1), (5, 1, 1), (9, 1, 2), (11, 1, 2)], 9, 1),
              ('Already ended', [(1, 0, 3), (9, 0, 1), (12, 0, 3)], 0, 0),
              ('Equal timestamps', [(0, 31, 1), (0, 31, 2), (9, 31, 0)], 0, 31)])

    yield lab('L111.4', 'Separate a copied slot from its shared offset', 24, 'shared', 'worker op',
        'Two workers start with slot 3 pointing to the same open file description at offset zero. '
        'Their descriptor tables are shared if shared=1 and separate copies if shared=0. In order, '
        'worker 0 or 1 performs op 0 (read a byte, always available on an open file), 1 (close, '
        'including a harmless repeated close) or 2 (replace the slot with a fresh file at offset '
        'zero). Report the acting worker’s offset after each row, or −1 for a closed slot.',
        'A copied table initially points to the same open description.',
        'Distinguish a table entry from the index of a stored offset. A replacement needs a fresh index.',
        'A read changes the shared file position. Replacing a slot changes the table that owns that slot.',
        """
        int slot[2] = {0}, pos[129] = {0};
        for (int i = 0; i < n; ++i) {
            int t = shared ? 0 : worker[i];
            if (op[i] == 1) slot[t] = -1;
            if (op[i] == 2) slot[t] = i + 1;
            int id = slot[t];
            if (op[i] == 0 && id >= 0) ++pos[id];
            out[i] = id < 0 ? -1 : pos[id];
        }
        """, differential(111, _positions, [
            ('Same file at first', [(0, 0), (1, 0), (0, 2), (1, 0), (0, 0)], 0),
            ('Shared slot', [(1, 1), (0, 0), (0, 2), (1, 0)], 1),
            ('Repeated replacement', [(1, 2)]*128, 0)],
            lambda r: ([(r.randrange(2), r.randrange(3)) for _ in range(48)], r.randrange(2))),
        vector=True, minimum=1)

    yield lab('L112.4', 'Count wait attempts after a lost race', 20, 'stock', 'event',
        'A consumer runs a predicate loop against stock (0–32 units). Events 0 (wake), 1 '
        '(interruption) and 2 (initial attempt) each trigger a check. At a check consume one unit '
        'if possible. Otherwise count one new attempt to wait. Event 3 publishes a unit, event 4 '
        'lets a competing consumer take one if available. Neither triggers a check. Return the '
        'number of wait attempts. The ordered trace models retries and omits the kernel queue.',
        'What if the other consumer got there first?', 'A publication and a wake occupy distinct rows.',
        'A blocked thread can return successfully and still have to wait again.',
        """
        int attempts = 0;
        for (int i = 0; i < n; ++i) {
            if (event[i] == 3) ++stock;
            else if (event[i] == 4) { if (stock) --stock; }
            else if (stock) --stock;
            else ++attempts;
        }
        return attempts;
        """, [('Competitor wins', [2, 3, 4, 0, 3, 0], 2, 0),
              ('Already ready', [2, 0], 0, 2), ('Interrupt twice', [2, 1, 1], 3, 0),
              ('Stock never negative', [4, 3, 0], 0, 0), ('No checks', [3, 3, 4], 0, 0),
              ('One publication', [3, 0, 0, 0], 2, 0), ('No events', [], 0, 0)])

    yield lab('L113.7', 'Resolve a chain of startup interpreters', 24, 'entry', 'executable loader',
        'Each row describes a file present in an archive. Its ID is the row index. executable is '
        '0 or 1. loader is −1 for a self-contained binary or a required file ID 0–255. From entry '
        '(0–255), follow each required interpreter until a binary starts. Return its ID, −1 if any '
        'required file is missing, −2 if a file on the chain lacks execution permission, or −3 '
        'if a file repeats. Stop at the first failure. This archive model has no fixed depth limit.',
        'An installed interpreter may itself require another file.', 'Check a file ID before using it to index the table.',
        'A boot failure can arise several lookups after the named init file was found.',
        """
        int seen[128] = {0};
        while (entry < n) {
            if (seen[entry]) return -3;
            seen[entry] = 1;
            if (!executable[entry]) return -2;
            if (loader[entry] < 0) return entry;
            entry = loader[entry];
        }
        return -1;
        """, [('Nested loader', [(1, 2), (1, -1), (1, 1)], 1, 0),
              ('Absent entry', [], -1, 0), ('Missing second loader', [(1, 1), (1, 255)], -1, 0),
              ('Denied before lookup', [(0, 1)], -2, 0), ('Cycle', [(1, 2), (1, 2), (1, 1)], -3, 0),
              ('Unreachable cycle', [(1, 0), (1, -1)], 1, 1), ('Self', [(1, 0)], -3, 0),
              ('Final loader denied', [(1, 1), (0, -1)], -2, 0),
              ('Last slot', [(1, i+1) for i in range(127)]+[(1, -1)], 127, 0)])

    yield lab('L114.3', 'Reject a broken syscall trace', 24, 'call', 'tick tid op number',
        'Join entries (op 0) and exits (op 1) per thread ID 0–31. A thread can have one open '
        'call. Its exit must name the same syscall number (0–255). Op 2 marks lost events, so '
        'reject the whole capture. Return −1 for any loss, unmatched event, double entry or '
        'unfinished call, including a different syscall. Otherwise sum durations for syscall '
        'number call across threads, counting overlaps separately. Ticks are ordered 0–10⁹.',
        'A missing event in a different thread still invalidates the capture.',
        'Record the entry timestamp and syscall number separately for each thread.',
        'A zero-duration pair is complete. A final entry without an exit makes its duration unknown.',
        """
        int active[32] = {0}, start[32] = {0};
        long long total = 0;
        for (int i = 0; i < n; ++i) {
            int t = tid[i];
            if (op[i] == 0) {
                if (active[t]) return -1;
                active[t] = number[i] + 1;
                start[t] = tick[i];
            } else {
                if (op[i] != 1 || active[t] != number[i] + 1) return -1;
                if (number[i] == call) total += tick[i] - start[t];
                active[t] = 0;
            }
        }
        for (int j = 0; j < 32; ++j) if (active[j]) return -1;
        return total;
        """, [('Overlap', [(0, 2, 0, 3), (1, 1, 0, 3), (3, 2, 1, 3), (8, 1, 1, 3)], 10, 3),
              ('Other open', [(1, 31, 0, 0)], -1, 4), ('Missing entry', [(0, 0, 1, 0)], -1, 0),
              ('Lost', [(1, 0, 2, 0)], -1, 2), ('Mismatched', [(0, 1, 0, 3), (1, 1, 1, 1)], -1, 1),
              ('Loss during a call', [(0, 1, 0, 3), (2, 1, 2, 3)], -1, 3),
              ('Nested', [(1, 4, 0, 1), (2, 4, 0, 2), (4, 4, 1, 2)], -1, 2),
              ('Different calls', [(1, 1, 0, 3), (7, 1, 1, 3), (7, 1, 0, 4), (9, 1, 1, 4)], 2, 4),
              ('Wide sum', [(0, i, 0, 0) for i in range(4)]+[(10**9, i, 1, 0) for i in range(4)], 4*10**9, 0),
              ('Empty', [], 0, 0)])

    yield lab('L115.4', 'Audit cleanup across failed initialisation', 23, '', 'resource op',
        'Audit one module initialisation and cleanup trace. Resource IDs are 0–31. Op 0 acquires '
        'a free resource. Op 1 releases the most recently acquired resource still held. Op 2 '
        'records a failed acquisition of a free resource. It adds no ownership and begins rollback, '
        'when only releases are legal. Report the first invalid row index. If the trace ends with '
        'outstanding ownership, report n. Otherwise return −1.',
        'Is a failed acquisition on the cleanup stack?', 'Watch for a second acquisition of a resource still held.',
        'The rollback owns only successful acquisitions. The final empty stack is a separate obligation.',
        """
        int stack[32], held[32] = {0}, top = 0, failed = 0;
        for (int i = 0; i < n; ++i) {
            int r = resource[i];
            if (op[i] == 1) {
                if (!top || stack[top - 1] != r) return i;
                --top;
                held[r] = 0;
            } else {
                if (failed || held[r]) return i;
                if (op[i] == 2) failed = 1;
                else { held[r] = 1; stack[top++] = r; }
            }
        }
        return top ? n : -1;
        """, [('Rollback', [(7, 0), (2, 0), (4, 2), (2, 1), (7, 1)], -1),
              ('Out of order', [(1, 0), (2, 0), (1, 1)], 2),
              ('Leak', [(31, 0), (4, 2)], 2), ('Double acquire', [(1, 0), (1, 0), (1, 1)], 1),
              ('Double failure', [(3, 2), (2, 2)], 1), ('Acquire during cleanup', [(0, 2), (1, 0)], 1),
              ('Reuse', [(3, 0), (3, 1)]*5, -1), ('Failed object', [(3, 2), (3, 1)], 1),
              ('Empty', [], -1)])

    yield lab('L116.5', 'Rearm a periodic timer without stale ticks', 22, '', 'tick period',
        'A timer starts disarmed. At tick t, a positive period sets a fresh timer whose first '
        'expiration is t+period. Zero disarms it. Each change discards any unread expirations. '
        'A period of −1 drains all expirations up to and including t, leaving the timer on its '
        'original schedule. Return the count drained on each row, zero for changes. Ticks are '
        'nondecreasing and both ticks and positive periods are at most 10⁹.',
        'A late drain can collect multiple expirations.', 'Track when the next unpaid expiration falls.',
        'Draining preserves phase. Rearming makes a new sequence and forgets the old backlog.',
        """
        long long due = 0, step = 0;
        for (int i = 0; i < n; ++i) {
            out[i] = 0;
            if (period[i] >= 0) {
                step = period[i];
                due = tick[i] + step;
            } else if (step && tick[i] >= due) {
                out[i] = 1 + (tick[i] - due) / step;
                due += out[i] * step;
            }
        }
        """, differential(116, _timer, [
            ('Successive drains', [(2, 3), (9, -1), (11, -1), (11, -1)]),
            ('Discard old ticks', [(0, 2), (10, 3), (12, -1), (13, -1)]),
            ('Disarm', [(2, -1), (3, 1), (6, 0), (7, -1)]),
            ('Billion ticks', [(0, 1), (10**9, -1)])],
            lambda r: ([(t, r.choice([-1, -1, -1, 0, 2, 7])) for t in sorted(r.choices(range(150), k=40))],)),
        vector=True, minimum=1)


def _access(rows, a, b):
    def grants(kind, rights, need, mask):
        if kind in (1, 2):
            rights &= mask
        return rights & need == need
    return [int(grants(*row, b)) - int(grants(*row, a)) for row in rows]


def _signals(rows, mask):
    pending = set()
    result = []
    for op, value in rows:
        if op:
            mask = value
        else:
            pending.update(bit for bit in (1, 2, 4, 8) if value & bit)
        sent = {bit for bit in pending if not bit & mask}
        pending -= sent
        result.append(sum(sent))
    return result


def _positions(rows, shared):
    slots = [[0]] * 2
    result = []
    for worker, op in rows:
        if op == 1:
            slots[worker] = None
        if op == 2:
            slots[worker] = [0]
        if shared:
            slots[1-worker] = slots[worker]
        if op == 0 and slots[worker] is not None:
            slots[worker][0] += 1
        result.append(-1 if slots[worker] is None else slots[worker][0])
    return result


def _timer(rows):
    start = step = accounted = 0
    result = []
    for t, period in rows:
        expired = 0
        if period >= 0:
            start, step, accounted = t, period, 0
        elif step:
            new = (t-start)//step
            expired, accounted = new-accounted, new
        result.append(expired)
    return result
