"""Short prerequisites and independent follow-ups for the harder Linux labs."""
from practice_labs import lab

from .c_returns import _variation
from .linux_depth_process import script


THEORY = {
    'result': 'The library translates a negative kernel error into a return of `-1` and stores '
              'the positive error number in `errno`. A successful call can leave that number '
              'untouched. If a call returns descriptor 0 while errno still says 2, did it fail?',
    'open': 'Opening a file gives you a descriptor that you own until you close it. A failed '
            'open gives you no descriptor. A failed read leaves the descriptor open. Trace those '
            'two paths separately. Which error would you report if cleanup also failed?',
    'archive': 'The kernel can load a static executable directly. A dynamically linked executable '
               'also names a loader that must exist inside the boot archive. Start from the selected '
               'init file and list the paths needed before its first instruction can run.',
    'boot-log': 'An error of −2 means a required path was missing. The console might name only '
                'the program that failed. Read the archive listing and the interpreter path from '
                'the ELF headers before deciding what to add to the next image.',
    'copy': 'A copy to user memory may stop partway through the buffer. The kernel helper '
            'reports how many bytes it could not copy. If a reader asks for eight bytes and '
            'only three are queued, how many can the driver offer in the first place?',
    'removal': 'A notification gives a sleeping reader another chance to inspect the device. '
               'If two readers wake for one byte, only one can take it. Removing the device '
               'must also wake readers so they can drain available data or observe EOF.',
    'clip': 'An event can start before a request or finish after it. Only their shared time '
            'can contribute to this request’s delay. A request ending at tick 9 shares no '
            'time with an event that begins at tick 9.',
    'replay': 'A service can appear faster simply by dropping its slowest reply. Match request IDs, '
              'results and recovered data across all runs before comparing durations. A rollback '
              'gives a second baseline for spotting changes that persist after the patch is removed.',
}


def tasks():
    yield 'before', 'result', lab('L105.5', 'Read the error at the right boundary', 10,
        '', 'result saved',
        'A library call returns −1 on error and otherwise a nonnegative value up to 10⁶. '
        'Each row includes the current errno value saved (1–4095), which can be stale after '
        'success. Reconstruct the raw kernel result for each row. A failure uses the negative '
        'of the error number. A success passes through unchanged.',
        'A return of zero can mean success.', 'Consult saved only for a library failure.',
        'errno can retain an earlier error. The result of this call tells you whether to inspect it.',
        """
        for (int i = 0; i < n; ++i)
            out[i] = result[i] == -1 ? -saved[i] : result[i];
        """, [('Stale error', [(-1, 2), (0, 2), (9, 2)], [-2, 0, 9]),
              ('Largest error', [(-1, 4095)], [-4095]), ('Highest result', [(10**6, 1)], [10**6]),
              ('Failures', [(-1, 1), (-1, 11), (-1, 4)], [-1, -11, -4]),
              ('Multiple successes', [(2, 100), (7, 3)], [2, 7])], vector=True, minimum=1)

    yield 'after', 'open', _variation('L105.5', 'Report a real file error without leaking a descriptor', 26,
        """Write a one-byte Linux file probe. Open path read-only. Return the first byte as an unsigned value, 256 for EOF, or negative errno if open or read fails. Close a successfully opened descriptor exactly once, including on EOF and errors. Keep the original failure even if cleanup changes errno. No interruptions or close failures are injected.

Run takes a fixture number then a byte 0–255. Fixture 0 is a new file with that byte, 1 a missing file, 2 an empty file, 3 a path under a regular file and 4 a directory. The checker starts errno at a stale nonzero value and checks for open descriptors. It prints your return value.""",
        'int first_byte(const char *path)', '(void)path;\nreturn 0;',
        """int fd = open(path, O_RDONLY);
if (fd < 0) return -errno;
unsigned char value;
ssize_t n = read(fd, &value, 1);
int result = n < 0 ? -errno : n == 0 ? 256 : value;
close(fd);
return result;""",
        r"""
int main(void) {
    int kind;
    unsigned char byte;
    if (scanf("%d%hhu", &kind, &byte) != 2 || kind < 0 || kind > 4) return 1;
    int file = open("/tmp/log", O_CREAT|O_EXCL|O_WRONLY, 0600);
    if (file < 0 || (kind != 2 && write(file, &byte, 1) != 1) || close(file)) return 1;
    const char *paths[] = {"/tmp/log", "/tmp/absent", "/tmp/log", "/tmp/log/child", "/tmp"};
    errno = ENOSPC;
    int result = first_byte(paths[kind]);
    for (int i = 3; i < 64; ++i)
        if (fcntl(i, F_GETFD) >= 0) { puts("Descriptor still open"); return 0; }
    printf("%d\n", result);
}""", [('Ordinary byte', '0 65', '65'), ('Unsigned byte', '0 255', '255'),
        ('Zero is data', '0 0', '0'), ('Missing file', '1 0', '-2'),
        ('Empty file', '2 1', '256'), ('Bad ancestor', '3 8', '-20'), ('Directory', '4 0', '-21')],
        ['The wrapper indicates failure separately from its errno value.',
         'Choose the result before closing the descriptor. The cleanup path also runs on read failure.'],
        'This probe exercises actual file calls in private scratch storage. EOF and a byte valued zero follow different paths.',
        environment='scratch', helpers='#define _POSIX_C_SOURCE 200809L\n#include <unistd.h>\n#include <errno.h>\n#include <fcntl.h>\n')

    yield 'before', 'archive', lab('L113.7', 'Check the archive before blaming the kernel', 12,
        'init loader', 'file',
        'The archive manifest lists file IDs 0–255, all executable. init is the selected file ID. '
        'loader is the interpreter ID required by that file, or −1 for a static binary. '
        'Return 1 for an absent init, 2 for an absent required loader and 0 if both checks pass. '
        'Check init first. These codes describe only the archive.',
        'What does a static binary need from a dynamic loader?', 'The absent init takes priority even if its interpreter is missing too.',
        'A failed exec can report a missing path even when the requested file itself exists.',
        """
        int found = 0, ready = loader == -1;
        for (int i = 0; i < n; ++i) {
            if (file[i] == init) found = 1;
            if (file[i] == loader) ready = 1;
        }
        return !found ? 1 : ready ? 0 : 2;
        """, [('Only init', [4, 7], 2, 4, 5), ('Missing both', [], 1, 0, 3),
              ('Static', [255], 0, 255, -1), ('Only loader', [8], 1, 4, 8),
              ('Ready', [8, 0, 4], 0, 4, 8), ('Absent static', [], 1, 4, -1)])

    yield 'after', 'boot-log', _boot_log()

    yield 'before', 'copy', lab('L131.3', 'Find the confirmed prefix of a user copy', 12,
        '', 'count size left',
        'A driver stages the smaller of count and size bytes (both 0–4096). A copy helper reports '
        'left bytes that did not reach the client, between zero and the staged length. For each '
        'independent row report bytes actually delivered. Report −1 for a complete failure to copy '
        'a nonempty prefix. An empty prefix delivers zero.',
        'The helper counts bytes left behind.', 'First calculate how much data the copy could have attempted.',
        'A cursor can advance only over the confirmed prefix, even when the caller asked for much more.',
        """
        for (int i = 0; i < n; ++i) {
            int offered = count[i] < size[i] ? count[i] : size[i];
            out[i] = offered && left[i] == offered ? -1 : offered - left[i];
        }
        """, [('Partial delivery', [(7, 3, 1), (2, 8, 0)], [2, 2]),
              ('Empty', [(0, 3, 0), (4, 0, 0)], [0, 0]), ('Fault', [(8, 1, 1)], [-1]),
              ('Near a page', [(4096, 4096, 4095)], [1]), ('Exactly enough', [(5, 5, 0)], [5])],
        vector=True, minimum=1)

    yield 'after', 'removal', _removal()

    yield 'before', 'clip', lab('L137.4', 'Clip one event to the request lifetime', 12,
        'start stop', 'begin end',
        'A request was active during [start,stop). For each measured event [begin,end), return '
        'the number of ticks inside that request. Endpoints range from 0 to 10⁹ and intervals may '
        'be empty. Treat each event separately, including overlaps.',
        'A shared endpoint contributes no time.', 'Restrict the interval at both ends before computing its length.',
        'Clipping places every event on the same request timeline. Combining those intervals is a separate operation.',
        """
        for (int i = 0; i < n; ++i) {
            int left = begin[i] < start ? start : begin[i];
            int right = end[i] > stop ? stop : end[i];
            out[i] = right > left ? right - left : 0;
        }
        """, [('Clip both ways', [(0, 4), (5, 12), (0, 20)], [1, 3, 5], 3, 8),
              ('Touch only', [(1, 4), (7, 9)], [0, 0], 4, 7),
              ('Disjoint', [(0, 1), (10, 15)], [0, 0], 3, 5),
              ('Empty', [(3, 3), (0, 8)], [0, 0], 4, 4),
              ('Large window', [(1, 10**9), (5, 5)], [10**9-1, 0], 0, 10**9)], vector=True, minimum=1)

    yield 'after', 'replay', _replay()


def _boot_log():
    return script('L113.7', 'Explain a failed init from the boot transcript',
        'Write a Bash diagnostic for a fixture representing a failed boot. Input contains one '
        'console outcome for `/init` and a complete archive manifest in any order. Each manifest row '
        'is `FILE /path`. Paths have no spaces. A dynamic init also has one `INTERP /init /path` '
        'line from its ELF program headers. Ignore unrelated log lines and other programs.\n\n'
        'The exact line `INIT ready` means print `started`. For `Failed to execute /init '
        '(error -13)` print `denied`. For the same line with `-2`, print `missing-init` if '
        '`/init` is absent. If it exists but its declared interpreter is absent, print '
        '`missing-loader`. Otherwise print `unexplained`. The output must be one line. '
        'Inspect the text only. A manifest entry is never a command.',
        r'''declare -A files
status=unexplained
loader=
while IFS= read -r line || [[ -n $line ]]; do
    case "$line" in
        "INIT ready") status=started ;;
        "Failed to execute /init (error -13)") status=denied ;;
        "Failed to execute /init (error -2)") status=missing ;;
        "FILE /"*) files["${line#FILE }"]=1 ;;
        "INTERP /init /"*) loader=${line#INTERP /init } ;;
    esac
done
if [[ $status == missing ]]; then
    if [[ -z ${files[/init]} ]]; then
        status=missing-init
    elif [[ -n $loader && -z ${files[$loader]} ]]; then
        status=missing-loader
    else
        status=unexplained
    fi
fi
printf '%s\n' "$status"
''', _logs(), ['Use the exact name of the candidate. An error for /sbin/init belongs to another path.',
                 'Read the whole manifest before deciding which part is missing.'],
        'The console gives an error class. The archive and ELF headers distinguish two causes of the same error. '
        'A live boot and a symbol-matched debugger session remain separate checks.', minutes=25)


def _logs():
    missing = 'Failed to execute /init (error -2)'
    loader = 'INTERP /init /lib/loader'
    return [(name, '\n'.join(lines)+'\n', expected+'\n') for name, lines, expected in [
        ('ELF loader', ['FILE /init', loader, missing], 'missing-loader'),
        ('Absent candidate', [missing, 'FILE /init.old', 'FILE /sbin/init'], 'missing-init'),
        ('Interpreter present', [missing, 'FILE /lib/loader', loader, 'FILE /init'], 'unexplained'),
        ('Permission error', ['FILE /init', 'Failed to execute /init (error -13)'], 'denied'),
        ('Static binary', ['FILE /init', missing, 'INTERP /other /lib/ld'], 'unexplained'),
        ('Success', ['Failed to execute /sbin/init (error -2)', 'INIT ready'], 'started'),
        ('Similar path', [loader, 'FILE /lib/loader2', missing, 'FILE /init'], 'missing-loader'),
        ('Unrelated names', ['FILE /init', 'INTERP /init /lib64/ld.so', 'FILE /lib64/ld.so', missing], 'unexplained')]]


def _removal():
    return lab('L131.5', 'Wake blocked readers on device removal', 30, '', 'op reader result',
        'Check a device trace with two readers (0 and 1). The queue starts empty. Op 0 starts '
        'a one-byte read. Op 1 publishes one byte. Op 2 removes the device. Op 3 resumes a '
        'blocked reader. For op 1 and 2 ignore reader and expect result to be the bitmask '
        'of all blocked readers notified, bit i for reader i. Notification leaves them '
        'blocked until they resume.\n\n'
        'For a new read or resume expect 1 and consume a byte if available. Otherwise expect '
        '0 and keep the reader blocked on a live device, or −1 for EOF after removal. A '
        'spurious resume is allowed. A blocked reader cannot start a second read and a free '
        'reader cannot resume. After removal, reads may drain queued bytes. No more publishes '
        'or removals are allowed. Return the first invalid row index, n if removal left any '
        'reader blocked at the end, or −1 for a valid trace.',
        'If one byte wakes two readers, what happens when the second reader resumes?',
        'Keep the wait set separate from the queue length. A notification itself removes no waiters.',
        'Closing a device changes the wait predicate. The model checks wakeups and drain order. '
        'Test real wait queues, locking and last-reference teardown in a guest.',
        """
        int waiting = 0, queued = 0, removed = 0;
        for (int i = 0; i < n; ++i) {
            if (op[i] == 1 || op[i] == 2) {
                if (removed || result[i] != waiting) return i;
                if (op[i] == 1) ++queued;
                else removed = 1;
                continue;
            }
            int bit = 1 << reader[i];
            if (!!(waiting & bit) != (op[i] == 3)) return i;
            int expected = queued ? 1 : removed ? -1 : 0;
            if (result[i] != expected) return i;
            if (expected == 1) --queued;
            if (expected) waiting &= ~bit;
            else waiting |= bit;
        }
        return removed && waiting ? n : -1;
        """, [('Removal wakes both', [(0, 0, 0), (0, 1, 0), (2, 0, 3), (3, 0, -1), (3, 1, -1)], -1),
              ('Missed wake', [(0, 1, 0), (2, 0, 0)], 1),
              ('Stranded reader', [(0, 0, 0), (2, 0, 1)], 2),
              ('Spurious resume', [(0, 0, 0), (3, 0, 0)], -1),
              ('Two readers race', [(0, 1, 0), (0, 0, 0), (1, 0, 3), (3, 1, 1), (3, 0, 0),
                                    (2, 0, 1), (3, 0, -1)], -1),
              ('Drain after remove', [(1, 0, 0), (2, 0, 0), (0, 1, 1), (0, 0, -1)], -1),
              ('Early EOF', [(1, 0, 0), (2, 0, 0), (0, 1, -1)], 2),
              ('Publish after remove', [(2, 0, 0), (1, 0, 0)], 1),
              ('Resume while free', [(3, 0, 0)], 0), ('Double wait', [(0, 1, 0), (0, 1, 0)], 1),
              ('Double removal', [(2, 0, 0), (2, 0, 0)], 1)])


def _replay():
    return lab('L137.8', 'Decide whether the performance result survives a rollback', 35, '',
        'run request digest durable ticks',
        'A service runs the same requests before a change (run 0), after it (1), and after '
        'reverting (2). Rows are unordered. Each run must contain exactly the same nonempty '
        'set of request IDs (0–31), each once. Each ID must have the same result digest '
        '(0–10⁹) across all runs. Every acknowledged record must pass its recovery check '
        '(durable is 1 on success and 0 on failure). Return −1 for any invalid comparison.\n\n'
        'Otherwise sum request durations (ticks from 1 to 10⁹) separately per run. Return '
        '1 only if the changed total is at least 10% lower than both the original and '
        'reverted totals. Return 0 otherwise. Use exact arithmetic. The measurements are '
        'supplied. This decision alone makes no causal claim.',
        'A faster total can result from a missing request. Compare IDs before durations.',
        'Store a three-bit run mask per ID. Compare ten times the changed total with nine times each control.',
        'The rollback tests whether the effect persists when the change disappears. Output and recovery '
        'evidence are preconditions for a speed claim. Noise still needs repeated trials.',
        """
        int seen[32] = {0}, expected[32] = {0};
        long long total[3] = {0};
        if (!n) return -1;
        for (int i = 0; i < n; ++i) {
            int id = request[i], bit = 1 << run[i];
            if (!durable[i] || (seen[id] & bit)) return -1;
            if (seen[id] && expected[id] != digest[i]) return -1;
            expected[id] = digest[i];
            seen[id] |= bit;
            total[run[i]] += ticks[i];
        }
        for (int j = 0; j < 32; ++j) if (seen[j] && seen[j] != 7) return -1;
        return 10 * total[1] <= 9 * total[0] && 10 * total[1] <= 9 * total[2];
        """, _trials(), limit=96)


def _trials():
    def rows(request, baseline, changed, reverted):
        return [(run, request, 12+request, 1, ticks)
                for run, ticks in enumerate((baseline, changed, reverted))]
    good = rows(7, 100, 90, 100)
    return [('Exact threshold', good, 1), ('Retained speedup', rows(5, 100, 75, 80), 0),
            ('Dropped reply', good[:1]+good[2:], -1), ('Duplicate', good+[good[1]], -1),
            ('Different answer', [good[0], (1, 7, 25, 1, 9), good[2]], -1),
            ('Durability regression', [good[0], (1, 7, 19, 0, 22), good[2]], -1),
            ('Empty', [], -1), ('Order independent', list(reversed(good+rows(4, 60, 50, 66))), 1),
            ('Rounding would mislead', rows(0, 99, 90, 110), 0),
            ('Total beats threshold', rows(31, 50, 60, 60)+rows(1, 100, 40, 95), 1),
            ('Large totals', [row for i in range(32) for row in rows(i, 10**9, 8*10**8, 10**9)], 1),
            ('Different request sets', [good[0], (1, 5, 19, 1, 44), good[2]], -1)]
