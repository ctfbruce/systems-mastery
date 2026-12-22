"""Independent C and Linux variations. Only the interface is shown with the prompt."""
from textwrap import indent


def _variation(skill, title, minutes, prompt, signature, stub, answer, driver,
               cases, hints, explain, *, source=None, helpers='', level='Intermediate',
               environment='gcc', version=1):
    key = skill[:4].lower()
    source = source or 'build-' + key

    def function(body):
        return signature + ' {\n' + indent(body.strip(), '    ') + '\n}\n'

    # A fresh blank attempt still needs the contract when there is no starter text.
    prompt += f'\n\nDefine this function. The driver supplies `main`.\n\n```c\n{signature};\n```'
    # Run and Grade use the same driver. Keep the first case reproducible in Run.
    cases = [(name, data, expected + '\n') for name, data, expected in cases]
    return dict(id='changed-' + key, transferFrom=source, requires=[source], version=version,
                kind='code', type='Variation', difficulty=level, minutes=minutes,
                skill=skill, evidence={skill: ['implementation']}, privateChecks=True,
                title=title, prompt=prompt, hints=hints, explain=explain,
                environment=environment, prelude=helpers,
                starter=function(stub), solution=function(answer), harness='#include <stdio.h>\n' + driver,
                cases=cases, examples=cases[:1])


# The implementation sees ordinary POSIX signatures. Only its calls are
# instrumented, so opening the fixture and checking the duplicate use libc.
_RECORD_API = """#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
ssize_t sm_pread(int, void *, size_t, off_t);
ssize_t sm_read(int, void *, size_t);
off_t sm_lseek(int, off_t, int);
#define pread sm_pread
#define read sm_read
#define lseek sm_lseek
"""


_RECORD_DRIVER = r"""
#undef pread
#undef read
#undef lseek
static int sm_other, sm_moved, sm_mode, sm_interrupted;
static off_t sm_start;
static size_t sm_delivered;

static void sm_observe(void) {
    int saved = errno;
    if (lseek(sm_other, 0, SEEK_CUR) != sm_start) sm_moved = 1;
    errno = saved;
}

ssize_t sm_read(int fd, void *buf, size_t count) {
    ssize_t n = read(fd, buf, count);
    sm_observe();
    return n;
}

off_t sm_lseek(int fd, off_t pos, int origin) {
    off_t result = lseek(fd, pos, origin);
    sm_observe();
    return result;
}

ssize_t sm_pread(int fd, void *buf, size_t count, off_t at) {
    if (count && sm_mode == 1 && !sm_interrupted) {
        sm_interrupted = 1;
        errno = EINTR;
        return -1;
    }
    if (count && sm_mode == 2 && sm_delivered >= 2) {
        errno = EIO;
        return -1;
    }
    if (sm_mode == 1 && count > 2) count = 2;
    if (sm_mode == 2 && count > 2 - sm_delivered) count = 2 - sm_delivered;
    ssize_t n = pread(fd, buf, count, at);
    if (n > 0) sm_delivered += (size_t)n;
    return n;
}
"""


def tasks():
    yield _variation('C102.3', 'Locate one field in a binary log', 14,
        """An importer needs just one field of a record. Fields are separated by byte 44 (comma). Every other byte is data, including zero. Count fields from zero and keep empty fields. Even a record of length zero has one empty field.

Implement `field`. If field k exists, write its start and exclusive end to bounds[0] and bounds[1] and return 1. Omit the delimiters. Otherwise return 0 and leave both bounds alone. Read only the n input bytes.

Run takes n (0–48), k (0–49), then n decimal bytes. The driver prints the return value and the two bounds, initially 91 and 92.""",
        'int field(const unsigned char data[], int n, int k, int bounds[2])',
        '(void)data; (void)n; (void)k; (void)bounds;\nreturn 0;',
        """int start = 0;
for (int i = 0; i <= n; ++i) {
    if (i == n || data[i] == 44) {
        if (k == 0) {
            bounds[0] = start;
            bounds[1] = i;
            return 1;
        }
        --k;
        start = i + 1;
    }
}
return 0;""",
        r"""
int main(void) {
    int n, k, b[2] = {91, 92};
    unsigned char data[49] = {0};
    if (scanf("%d%d", &n, &k) != 2 || n < 0 || n > 48) return 1;
    for (int i = 0; i < n; ++i) if (scanf("%hhu", &data[i]) != 1) return 1;
    int ok = field(data, n, k, b);
    printf("%d %d %d\n", ok, b[0], b[1]);
}""",
        [('After the separator', '5 1 65 44 66 67 44', '1 2 4'),
         ('Missing field', '3 2 65 44 66', '0 91 92'),
         ('Adjacent separators', '4 1 65 44 44 66', '1 2 2'),
         ('Trailing separator', '2 1 66 44', '1 2 2'),
         ('First field empty', '2 0 44 67', '1 0 0'),
         ('No bytes', '0 0', '1 0 0'),
         ('Zero in the last field', '4 1 44 66 0 67', '1 1 4'),
         ('One past the last field', '0 1', '0 91 92')],
        ['Where does the final field end if the record ends with a comma?',
         'Treat position n as a boundary. Check for that position before reading data[i].'],
        'An empty field has equal bounds. A missing field has no bounds to publish. The return value keeps those cases distinct.',
        level='Foundation')

    yield _variation('C103.1', 'Transfer a reservation between counters', 15,
        """Implement `move_units` for two counters in the range 0–1000. Move amount units from *src to *dst. Return 1 on success. Return 0 without changing either counter if the source lacks units or the resulting destination would exceed 1000. Zero is a valid amount.

Both pointers are valid. If they refer to the same counter, check that the amount is available, then succeed with no change. Equal values in two distinct counters still require a transfer. This is a single-threaded operation.

Run takes the two initial counters, amount (0–1001) and an alias flag. With flag 1 both pointers name the first counter. The driver prints success and the final values of both counters.""",
        'int move_units(int *src, int *dst, int amount)',
        '(void)src; (void)dst; (void)amount;\nreturn 0;',
        """if (amount > *src) return 0;
if (src == dst) return 1;
if (amount > 1000 - *dst) return 0;
*src -= amount;
*dst += amount;
return 1;""",
        r"""
int main(void) {
    int a, b, amount, alias;
    if (scanf("%d%d%d%d", &a, &b, &amount, &alias) != 4) return 1;
    int ok = move_units(&a, alias ? &a : &b, amount);
    printf("%d %d %d\n", ok, a, b);
}""",
        [('Exact fit', '40 960 40 0', '1 0 1000'),
         ('Same count, different objects', '50 50 20 0', '1 30 70'),
         ('Refusal preserves source', '70 970 31 0', '0 70 970'),
         ('Refusal preserves destination', '8 0 9 0', '0 8 0'),
         ('Full counter pays itself', '1000 50 12 1', '1 1000 50'),
         ('Overdrawn even when aliased', '2 88 3 1', '0 2 88'),
         ('Zero at both limits', '0 1000 0 0', '1 0 1000')],
        ['Which comparison distinguishes two counters that both contain 50?',
         'Check the debit first, the addresses second and available destination space third.'],
        'Compare addresses to detect aliasing. Once every check succeeds, both stores can proceed without rollback.',
        level='Foundation')

    yield _variation('C104.6', 'Patch a packed credit limit', 16,
        """A device message starts with a 16-bit little-endian word. Number bits from zero at the least significant end. Bits 4–12 hold a nine-bit credit limit. Bits 0–3 and 13–15 have other owners.

Implement `patch`. Replace just the credit limit and return 1. If there are fewer than two bytes or the new limit exceeds 511, return 0 with the entire message unchanged. Access the message as bytes. Preserve any payload beyond the word.

Run takes n (0–4), limit (0–65535) and four decimal bytes. Only the first n belong to the message. Output is success and all four bytes, including the guard bytes outside the message.""",
        'int patch(unsigned char bytes[], int n, unsigned limit)',
        '(void)bytes; (void)n; (void)limit;\nreturn 0;',
        """if (n < 2 || limit > 511) return 0;
unsigned word = bytes[0] | ((unsigned)bytes[1] << 8);
word = (word & ~(511u << 4)) | (limit << 4);
bytes[0] = (unsigned char)word;
bytes[1] = (unsigned char)(word >> 8);
return 1;""",
        r"""
int main(void) {
    int n;
    unsigned limit;
    unsigned char p[4];
    if (scanf("%d%u%hhu%hhu%hhu%hhu", &n, &limit, p, p+1, p+2, p+3) != 6) return 1;
    int ok = patch(p, n, limit);
    printf("%d %u %u %u %u\n", ok, p[0], p[1], p[2], p[3]);
}""",
        [('Low and high flags survive', '4 18 15 128 7 9', '1 47 129 7 9'),
         ('Clear old credit bits', '2 0 255 255 38 1', '1 15 224 38 1'),
         ('Nine bits', '3 511 0 0 170 9', '1 240 31 170 9'),
         ('Short header', '1 4 2 3 4 5', '0 2 3 4 5'),
         ('One too large', '4 512 17 16 1 4', '0 17 16 1 4'),
         ('High bit only', '2 256 240 127 0 0', '1 0 112 0 0')],
        ['How many credit bits fit in byte zero?', 'Clear the whole nine-bit field before placing the new value.'],
        'Build the word from the low byte and the shifted high byte. Masking the field preserves flags on both sides, including when the new limit is zero.')

    yield _variation('C108.4', 'Replace owned storage from a borrowed slice', 22,
        """A parser owns one byte buffer. Its next token can occupy a slice of that same buffer. Implement `replace` to install a private copy of the n bytes at src in *owner. The owner slot itself lives outside the buffer.

For n > 0 call the supplied `acquire(n)` once. It returns fresh storage or NULL. On failure return 0 and keep the old pointer and contents intact. On success copy all n bytes, release the old block exactly once with `discard` and return 1. For n == 0 release the old block and set *owner to NULL without allocating. Return 1. A null old block is valid and discard(NULL) is harmless. Use only these two storage functions.

Run takes initial length (0–8), start, n and a failure flag. The old bytes start at 10 and increase by one. A nonnegative start selects a valid slice. Start −1 selects n external bytes starting at 70 (n ≤ 8). Output is success followed by the live bytes. The driver also checks ownership and makes released bytes unusable.""",
        'int replace(unsigned char **owner, const unsigned char *src, size_t n)',
        '(void)owner; (void)src; (void)n;\nreturn 0;',
        """unsigned char *next = NULL;
if (n != 0) {
    next = acquire(n);
    if (!next) return 0;
    for (size_t i = 0; i < n; ++i) next[i] = src[i];
}
discard(*owner);
*owner = next;
return 1;""",
        r"""
static unsigned char original[8], fresh[8];
static int rejected, old_alive, new_alive, broken, calls, requested;
unsigned char *acquire(size_t size) {
    if (++calls != 1 || size != (size_t)requested || size == 0) {
        broken = 1;
        return NULL;
    }
    if (rejected) return NULL;
    new_alive = 1;
    return fresh;
}
void discard(unsigned char *p) {
    if (!p) return;
    if (p != original || !old_alive) { broken = 1; return; }
    old_alive = 0;
    for (int i = 0; i < 8; ++i) original[i] = 255;
}
int main(void) {
    int length, start;
    if (scanf("%d%d%d%d", &length, &start, &requested, &rejected) != 4 ||
        length < 0 || length > 8 || requested < 0 || requested > 8 ||
        start < -1 || (start > length - requested && start != -1)) return 1;
    unsigned char other[8];
    for (int i = 0; i < 8; ++i) { original[i] = 10+i; other[i] = 70+i; }
    old_alive = length != 0;
    unsigned char *p = old_alive ? original : NULL;
    const unsigned char *src = start < 0 ? other : original + start;
    int ok = replace(&p, src, requested);
    unsigned char *expected = ok ? (requested ? fresh : NULL) : (length ? original : NULL);
    if (broken || calls != (requested > 0) || p != expected ||
        old_alive != (!ok && length > 0) || new_alive != (ok && requested > 0)) {
        puts("Check block ownership and allocation count");
        return 0;
    }
    printf("%d", ok);
    for (int i = 0; i < (ok ? requested : length); ++i) printf(" %d", p[i]);
    puts("");
}""",
        [('Source inside old storage', '6 2 3 0', '1 12 13 14'),
         ('Failure preserves the old block', '3 1 2 1', '0 10 11 12'),
         ('Drop the buffer', '4 4 0 1', '1'),
         ('New owner', '0 -1 3 0', '1 70 71 72'),
         ('External bytes', '3 -1 5 0', '1 70 71 72 73 74'),
         ('Empty to empty', '0 0 0 0', '1'),
         ('Empty owner, no space', '0 -1 5 1', '0')],
        ['Which pointer can become invalid as soon as you release the old buffer?',
         'Reserve a temporary block. Keep the old owner live until the final source byte has been copied.'],
        'The borrowed slice may share the lifetime of the old storage. Copy before release, then publish the new pointer through the caller’s slot.',
        helpers='#include <stddef.h>\nunsigned char *acquire(size_t n);\nvoid discard(unsigned char *p);\n')

    yield _variation('C114.5', 'Reserve a slot without duplicating a key', 19,
        """Seven slots hold distinct nonnegative keys, −1 for a never-used slot or −2 for a deleted slot. Probe key k starting at k % 7 with stride 1 + k % 6, wrapping modulo seven. In the supplied table every live key is reachable by its own probes before a never-used slot.

Implement `claim`. Return the existing index if k is present. Otherwise insert it in the first deleted or never-used slot in probe order and return that index. Return −1 if no slot is available. Leave every other slot unchanged. Inspect at most seven slots.

Run takes k, then seven slots in index order. Keys are 0–999. The driver prints the result and all final slots.""",
        'int claim(int slots[7], int k)',
        '(void)slots; (void)k;\nreturn -1;',
        """int hole = -1;
int pos = k % 7;
int stride = 1 + k % 6;
for (int i = 0; i < 7; ++i) {
    if (slots[pos] == k) return pos;
    if (slots[pos] < 0 && hole < 0) hole = pos;
    if (slots[pos] == -1) break;
    pos = (pos + stride) % 7;
}
if (hole >= 0) slots[hole] = k;
return hole;""",
        r"""
int main(void) {
    int k, a[7];
    if (scanf("%d", &k) != 1 || k < 0 || k > 999) return 1;
    for (int i = 0; i < 7; ++i) if (scanf("%d", &a[i]) != 1) return 1;
    int result = claim(a, k);
    printf("%d", result);
    for (int i = 0; i < 7; ++i) printf(" %d", a[i]);
    puts("");
}""",
        [('Stride wraps', '13 -1 -1 2 3 4 -1 6', '1 -1 13 2 3 4 -1 6'),
         ('Key after a deletion', '13 0 1 -1 13 -1 5 -2', '3 0 1 -1 13 -1 5 -2'),
         ('First hole wins', '13 0 -2 2 -1 4 5 -2', '6 0 -2 2 -1 4 5 13'),
         ('No unused slots', '13 0 1 -2 3 4 5 6', '2 0 1 13 3 4 5 6'),
         ('Full and absent', '13 0 1 2 3 4 5 6', '-1 0 1 2 3 4 5 6'),
         ('Last probe finds the key', '13 0 1 2 3 13 5 -2', '4 0 1 2 3 13 5 -2'),
         ('Key zero', '0 -1 1 2 3 4 5 6', '0 0 1 2 3 4 5 6')],
        ['Which of the two negative markers proves a search can stop?',
         'Remember the first hole while checking for an existing key. Try all seven positions if every slot has been used.'],
        'A deletion can precede a live key on its probe path. Every stride from one through six visits all seven positions because seven is prime.')

    yield _variation('C116.2', 'Resume a two-part transmission', 24,
        """A message has a header followed by a body. *sent counts confirmed bytes across both. Implement `pump` using the supplied scripted `send_part(part, offset, count)`. For each call choose the first unfinished part (0 for header, 1 for body), the offset within it, and its entire remaining length. Skip empty parts.

A positive signed return confirms that many bytes. Update *sent immediately. A negative return sets errno. Retry EINTR, return 0 on EAGAIN, and return −1 for other errors or a zero return. Return 1 once all bytes are confirmed. Keep every confirmed byte on all exits.

Run takes header length, body length (each 0–64), initial sent (0 through total), then up to 32 results. Positive limits are capped at the requested length. −1 means EINTR, −2 means EAGAIN, −3 means EIO, and 0 means no progress. An exhausted script returns EIO. Output is the status, final sent count and number of calls. The driver checks every part, offset and length.""",
        'int pump(size_t header, size_t body, size_t *sent)',
        '(void)header; (void)body; (void)sent;\nreturn 0;',
        """while (*sent < header + body) {
    int part = *sent >= header;
    size_t offset = part ? *sent - header : *sent;
    size_t size = part ? body : header;
    ssize_t rc = send_part(part, offset, size - offset);
    if (rc > 0) {
        *sent += (size_t)rc;
    } else if (rc < 0 && errno == EINTR) {
        continue;
    } else if (rc < 0 && errno == EAGAIN) {
        return 0;
    } else {
        return -1;
    }
}
return 1;""",
        r"""
static size_t left[2], length[2];
static int bad_request, calls;
ssize_t send_part(int part, size_t offset, size_t count) {
    ++calls;
    int active = left[0] == 0;
    if (calls > 33 || part != active || !count || count != left[active] ||
        offset != length[active] - left[active]) {
        bad_request = 1;
        errno = EIO;
        return -1;
    }
    int event;
    if (scanf("%d", &event) != 1) event = -3;
    if (event < 0) {
        errno = event == -1 ? EINTR : event == -2 ? EAGAIN : EIO;
        return -1;
    }
    if ((size_t)event > count) event = (int)count;
    left[active] -= (size_t)event;
    return event;
}
int main(void) {
    size_t sent;
    if (scanf("%zu%zu%zu", &length[0], &length[1], &sent) != 3 ||
        length[0] > 64 || length[1] > 64 || sent > length[0] + length[1]) return 1;
    left[0] = sent < length[0] ? length[0] - sent : 0;
    left[1] = length[0] + length[1] - sent - left[0];
    int status = pump(length[0], length[1], &sent);
    if (bad_request) puts("Check part, offset and remaining length");
    else printf("%d %zu %d\n", status, sent, calls);
}""",
        [('Pause in the body', '3 6 1 2 3 -2', '0 6 3'),
         ('Resume in the body', '3 6 6 1 -1 2', '1 9 3'),
         ('Empty message', '0 0 0 -3', '1 0 0'),
         ('Empty header', '0 5 0 -1 1 8', '1 5 3'),
         ('Empty body', '4 0 2 9', '1 4 1'),
         ('Error after progress', '5 7 1 1 3 2 -3', '-1 7 4'),
         ('No progress after interrupt', '4 1 0 -1 0 1', '-1 0 2'),
         ('Backpressure first', '8 8 0 -2 4', '0 0 1'),
         ('Already complete', '4 8 12', '1 12 0')],
        ['Where does the first body byte sit in the combined count?',
         'Keep the result signed until you know it is positive. A zero result can leave a stale errno.'],
        'The confirmed prefix is global, but each send uses a local offset. A short write advances only that prefix. A retry reuses the same first unconfirmed byte.',
        helpers='#include <errno.h>\n#include <sys/types.h>\nssize_t send_part(int part, size_t offset, size_t count);\n')

    yield _variation('C117.5', 'Drain a mailbox in batches', 18,
        """A consumer holds the mailbox lock and asks for a batch of need items. Implement `take_batch` inside this critical section. While the mailbox is open, wait until a full batch is available. Once closed, take up to need items immediately, including a final partial batch. Deduct the number taken from count and return it. Call `notify_writers(m)` once after freeing any space.

The supplied `wait_change(m)` models releasing the lock, waiting and reacquiring it. Every return may leave the count unchanged. This deterministic model checks predicate handling and notifications. It cannot detect data races.

Run takes need (1–8), initial count (0–8), closed (0 or 1) and up to 32 wakeups. A positive number adds items, 0 changes nothing, and −1 closes the mailbox. Scripts keep count at most 8 and always suffice for a correct call. Output is items taken, remaining count, waits and notifications.""",
        'int take_batch(struct mailbox *m, int need)',
        '(void)m; (void)need;\nreturn 0;',
        """while (m->count < need && !m->closed) wait_change(m);
int taken = m->count < need ? m->count : need;
m->count -= taken;
if (taken) notify_writers(m);
return taken;""",
        r"""
static int waits, notices, observed = -1;
void wait_change(struct mailbox *m) {
    int change;
    if (++waits > 32 || m->closed || scanf("%d", &change) != 1 ||
        change < -1 || change > 8 - m->count) {
        puts("Wait after closure, missing event or invalid count");
        exit(0);
    }
    if (change < 0) m->closed = 1;
    else m->count += change;
}
void notify_writers(struct mailbox *m) {
    ++notices;
    observed = m->count;
}
int main(void) {
    int need;
    struct mailbox m;
    if (scanf("%d%d%d", &need, &m.count, &m.closed) != 3 ||
        need < 1 || need > 8 || m.count < 0 || m.count > 8) return 1;
    int taken = take_batch(&m, need);
    if (notices && observed != m.count) puts("Notify after freeing space");
    else printf("%d %d %d %d\n", taken, m.count, waits, notices);
}""",
        [('Two wakeups before enough data', '3 1 0 1 3', '3 2 2 1'),
         ('Wakeup with no new data', '2 0 0 0 1 0 1', '2 0 4 1'),
         ('Close with partial batch', '4 0 0 2 -1', '2 0 2 1'),
         ('Already closed with surplus', '2 6 1', '2 4 0 1'),
         ('Close empty', '1 0 0 -1', '0 0 1 0'),
         ('Full batch ready', '4 4 0', '4 0 0 1'),
         ('Already closed and drained', '7 0 1', '0 0 0 0')],
        ['A producer can wake a consumer without completing its batch. Which condition permits another wait?',
         'After closure, use the smaller of the requested size and the remaining count.'],
        'A notification asks a waiter to recheck state. Closing ends the wait but keeps queued items available. Only consumption creates space for a producer.',
        helpers=('#include <stdlib.h>\nstruct mailbox { int count, closed; };\n'
                 'void wait_change(struct mailbox *m);\nvoid notify_writers(struct mailbox *m);\n'))

    yield _variation('C123.2', 'Specify a graceful shutdown', 18,
        """Build a sequential reference for a service with at most eight outstanding jobs. Initially it accepts work and has no jobs. Implement `apply_event` on the supplied state. Event 0 submits one job, event 1 completes one job, event 2 seals admissions and event 3 queries state.

Return 1 for a successful operation. Refuse submission when full or sealed, and completion when empty. A refusal returns 0 and changes nothing. Sealing repeatedly succeeds. Completion remains possible after sealing. A query leaves state alone and returns 1 only when the service is sealed and drained, otherwise 0.

Run takes 1–64 events. The driver prints every return value on one line, followed by final outstanding count and sealed flag on another. This tests the reference policy in event order. A threaded service would need separate concurrency tests.""",
        'int apply_event(struct service *s, int event)',
        '(void)s; (void)event;\nreturn 0;',
        """if (event == 0) {
    if (s->sealed || s->jobs == 8) return 0;
    ++s->jobs;
} else if (event == 1) {
    if (!s->jobs) return 0;
    --s->jobs;
} else if (event == 2) {
    s->sealed = 1;
} else {
    return s->sealed && s->jobs == 0;
}
return 1;""",
        r"""
int main(void) {
    struct service s = {0, 0};
    int event, seen = 0;
    while (scanf("%d", &event) == 1) {
        if (event < 0 || event > 3 || seen == 64) return 1;
        int result = apply_event(&s, event);
        printf("%s%d", seen ? " " : "", result);
        ++seen;
    }
    printf("\n%d %d\n", s.jobs, s.sealed);
}""",
        [('Admission stops before completion', '0 2 0 3 1 3', '1 1 0 0 1 1\n0 1'),
         ('Open and idle', '3 1 3', '0 0 0\n0 0'),
         ('Seal twice with work left', '0 0 2 2 1 3', '1 1 1 1 1 0\n1 1'),
         ('A slot is released', '0 0 0 0 0 0 0 0 0 1 0', '1 1 1 1 1 1 1 1 0 1 1\n8 0'),
         ('Drained stays sealed', '2 3 0 1 2 3', '1 1 0 0 1 1\n0 1'),
         ('Completed while open', '0 1 3 0', '1 1 0 1\n1 0')],
        ['Which facts distinguish an idle server from one that can safely exit?',
         'Sealing changes admission only. Retain the count until completions arrive.'],
        'Admission and completion have different guards. The final state requires both a closed admission path and no unfinished work.',
        helpers='struct service { int jobs, sealed; };\n', level='Advanced')

    yield _variation('L103.2', 'Diagnose a path access failure', 16,
        """A process tries to open an existing regular file for reading by name. First it needs search (bit 1) on the parent directory, then read (bit 4) on the file. All earlier directories are searchable. Ignore ACLs, capabilities and other policy. Implement `denied_at` to return 1 if search fails, 2 if only the file check fails, and 0 on success.

Each object has its own owner and group. Select one permission class per object. Use `user` for the owner, `group` for another group member and `other` for everyone else. A denial by the selected class is final.

Run takes two rows in directory, file order. Each row is `owner member user group other`, two 0/1 flags and three masks from 0 to 7. Output is the return value. This is a model using supplied permissions.""",
        'int denied_at(struct mode parent, struct mode file)',
        '(void)parent; (void)file;\nreturn 0;',
        """int dir = parent.owner ? parent.user : parent.member ? parent.group : parent.other;
if (!(dir & 1)) return 1;
int access = file.owner ? file.user : file.member ? file.group : file.other;
return (access & 4) ? 0 : 2;""",
        r"""
int main(void) {
    struct mode row[2];
    for (int i = 0; i < 2; ++i) {
        struct mode *m = &row[i];
        if (scanf("%d%d%d%d%d", &m->owner, &m->member, &m->user, &m->group, &m->other) != 5)
            return 1;
    }
    printf("%d\n", denied_at(row[0], row[1]));
}""",
        [('Can list but cannot search', '1 0 4 1 1\n0 1 0 4 0', '1'),
         ('Owner also belongs to group', '0 0 0 0 1\n1 1 2 7 7', '2'),
         ('Search only, then read', '0 1 0 1 0\n1 0 4 0 0', '0'),
         ('Group denial is final', '0 1 7 0 7\n0 0 0 0 0', '1'),
         ('Role changes between objects', '1 1 3 0 0\n0 0 0 1 6', '0'),
         ('Execute alone on file', '0 0 1 0 5\n0 1 7 1 7', '2'),
         ('Group masks grant both steps', '0 1 0 7 0\n0 1 0 5 0', '0')],
        ['Can a directory grant search without listing?',
         'Choose one class for the directory. If that check passes, start the class selection again for the file.'],
        'A path check can fail before the file permissions matter. Directory search and file read test different bits and can use different classes.',
        source='lab-l103', helpers='struct mode { int owner, member, user, group, other; };\n')

    yield _variation('L106.3', 'Read an exact record without moving a shared cursor', 22,
        """A log reader shares an open file description with another reader. Implement `inspect_record` to read exactly want bytes starting at absolute offset at using `pread`. Keep fd open. The other reader can observe the shared cursor after each `read` or `lseek`, so even a temporary change is a mistake. The regular file is stable during the call.

Return 1 and copy only those bytes to out on success. If EOF arrives before the whole record, return 0 with all output bytes unchanged. Return −1 on an I/O error or negative offset. Retry EINTR. A zero-length request at a nonnegative offset succeeds even beyond EOF. Preserve out on every failure.

Run takes file length (0–32), shared cursor (0–40), at (−1 to 40), want (0–6), then the file’s decimal bytes. The driver opens a real Linux file in private scratch storage and duplicates the descriptor. Output is the return value, observed position through the duplicate, and six output bytes initially set to 99.

Optionally append a test mode after the bytes. Mode 0 (the default) uses ordinary reads. Mode 1 interrupts the first nonempty `pread` with EINTR, then returns at most two bytes per call. Mode 2 allows two bytes in total and fails the next nonempty `pread` with EIO. Try `4 1 0 4 10 20 30 40 2`. Which bytes should the caller see?""",
        'int inspect_record(int fd, off_t at, size_t want, unsigned char out[6])',
        '(void)fd; (void)at; (void)want; (void)out;\nreturn 0;',
        """if (at < 0) return -1;
unsigned char record[6];
size_t done = 0;
while (done < want) {
    ssize_t n = pread(fd, record + done, want - done, at + (off_t)done);
    if (n < 0 && errno == EINTR) continue;
    if (n < 0) return -1;
    if (n == 0) return 0;
    done += (size_t)n;
}
for (size_t i = 0; i < want; ++i) out[i] = record[i];
return 1;""",
        _RECORD_DRIVER + r"""
int main(void) {
    int size, cursor, at, want;
    unsigned char data[32], out[6] = {99, 99, 99, 99, 99, 99};
    if (scanf("%d%d%d%d", &size, &cursor, &at, &want) != 4 ||
        size < 0 || size > 32 || want < 0 || want > 6 ||
        cursor < 0 || cursor > 40 || at < -1 || at > 40) return 1;
    for (int i = 0; i < size; ++i) if (scanf("%hhu", &data[i]) != 1) return 1;
    if (scanf("%d", &sm_mode) == 0 || sm_mode < 0 || sm_mode > 2) return 1;
    int fd = open("/tmp/records", O_CREAT | O_EXCL | O_RDWR, 0600);
    if (fd < 0 || write(fd, data, size) != size || lseek(fd, cursor, SEEK_SET) != cursor) return 1;
    int other = dup(fd);
    if (other < 0) return 1;
    sm_other = other;
    sm_start = cursor;
    int result = inspect_record(fd, at, (size_t)want, out);
    if (sm_moved) { puts("Shared cursor moved during the read"); return 0; }
    if (fcntl(fd, F_GETFD) < 0) { puts("Original descriptor closed"); return 0; }
    printf("%d %ld", result, (long)lseek(other, 0, SEEK_CUR));
    for (int i = 0; i < 6; ++i) printf(" %d", out[i]);
    puts("");
    close(fd);
    close(other);
}""",
        [('Final three bytes', '5 1 2 3 8 9 0 254 1', '1 1 0 254 1 99 99 99'),
         ('Incomplete tail', '4 2 2 3 4 5 6 7', '0 2 99 99 99 99 99 99'),
         ('Cursor beyond the file', '6 8 0 6 10 0 30 255 50 60', '1 8 10 0 30 255 50 60'),
         ('No data', '0 0 0 1', '0 0 99 99 99 99 99 99'),
         ('Beyond EOF', '1 0 20 2 12', '0 0 99 99 99 99 99 99'),
         ('Empty request', '0 4 8 0', '1 4 99 99 99 99 99 99'),
         ('Invalid offset', '1 1 -1 1 12', '-1 1 99 99 99 99 99 99'),
         ('Invalid even for zero bytes', '0 0 -1 0', '-1 0 99 99 99 99 99 99'),
         ('Interrupted then short reads', '6 3 1 5 1 2 3 4 5 6 1', '1 3 2 3 4 5 6 99'),
         ('Error after two bytes', '4 1 0 4 10 20 30 40 2', '-1 1 99 99 99 99 99 99'),
         ('Short read then EOF', '4 0 1 5 1 2 3 4 1', '0 0 99 99 99 99 99 99')],
        ['On EINTR retry at the same offset. Advance it only by the positive byte count returned.',
         'Read into temporary storage until every requested byte is present. Only then update out.'],
        'A positional read keeps the other reader’s offset stable. Staging the bytes separately also prevents a short record from leaking into the caller’s output.',
        source='fd-bookmarks', environment='scratch', helpers=_RECORD_API, version=2)

    yield _variation('L117.2', 'Account for preemption and unfinished waits', 24,
        """A captured trace tracks individual workers, possibly on different CPUs. At tick zero each worker sleeps. Event 0 wakes a sleeping worker into the ready queue. Event 1 dispatches a ready worker into running state. Event 2 preempts a running worker back to ready. Event 3 blocks a running worker and puts it to sleep. Process equal ticks in the given order.

Return the sum of time spent ready across all workers through the end of the trace. Charge each ready interval from its start up to but excluding dispatch, or to end if still waiting. Overlapping waits of different workers both count. If any transition starts in the wrong state, return −1.

Run takes n (0–96), end (0–10⁹), then n rows of `tick worker event`. Ticks are nondecreasing in [0, end]. Worker IDs are 0–15. Output is the signed 64-bit result. The driver replays supplied events without running a scheduler.""",
        'long long queued(int n, int end, const int tick[], const int worker[], const int event[])',
        '(void)n; (void)end; (void)tick; (void)worker; (void)event;\nreturn 0;',
        """enum { SLEEPING, READY, RUNNING };
int state[16] = {0};
int since[16] = {0};
long long total = 0;
for (int i = 0; i < n; ++i) {
    int w = worker[i], e = event[i];
    int required = e == 0 ? SLEEPING : e == 1 ? READY : RUNNING;
    if (state[w] != required) return -1;
    if (e == 0 || e == 2) {
        state[w] = READY;
        since[w] = tick[i];
    } else if (e == 1) {
        total += tick[i] - since[w];
        state[w] = RUNNING;
    } else {
        state[w] = SLEEPING;
    }
}
for (int w = 0; w < 16; ++w)
    if (state[w] == READY) total += end - since[w];
return total;""",
        r"""
int main(void) {
    int n, end, tick[96], worker[96], event[96];
    if (scanf("%d%d", &n, &end) != 2 || n < 0 || n > 96) return 1;
    for (int i = 0; i < n; ++i) {
        if (scanf("%d%d%d", tick+i, worker+i, event+i) != 3 ||
            worker[i] < 0 || worker[i] >= 16 || event[i] < 0 || event[i] > 3) return 1;
    }
    printf("%lld\n", queued(n, end, tick, worker, event));
}""",
        [('Waiting again at the end', '3 12\n2 0 0\n5 0 1\n9 0 2', '6'),
         ('Same tick, two workers', '4 9\n3 2 0\n3 1 0\n3 2 1\n8 1 1', '5'),
         ('Block and wake again', '5 14\n0 15 0\n1 15 1\n3 15 3\n8 15 0\n10 15 1', '3'),
         ('Sum exceeds a signed int', '3 1000000000\n0 0 0\n0 1 0\n0 2 0', '3000000000'),
         ('Dispatch after preemption', '4 15\n2 2 0\n3 2 1\n5 2 2\n11 2 1', '7'),
         ('Duplicate wake', '2 7\n1 2 0\n2 2 0', '-1'),
         ('Block while ready', '2 5\n1 3 0\n4 3 3', '-1'),
         ('Preempt a sleeping worker', '1 5\n2 3 2', '-1'),
         ('Dispatch while running', '3 7\n1 2 0\n4 2 1\n7 2 1', '-1'),
         ('Dispatch before wake', '1 5\n2 3 1', '-1'),
         ('Block while asleep', '1 5\n2 3 3', '-1'),
         ('Preempt before dispatch', '2 5\n1 3 0\n4 3 2', '-1'),
         ('Wake while running', '3 7\n1 2 0\n4 2 1\n7 2 0', '-1'),
         ('Idle trace', '0 0', '0')],
        ['Both wake and preemption start a wait, but they require different previous states.',
         'Keep a state and a start tick per worker. Close any still-ready intervals at end, using a wide total.'],
        'A running worker can start waiting again without a wakeup. Recording the state transition explains each charged interval and reveals impossible traces.',
        source='lab-7-delay', version=2)
