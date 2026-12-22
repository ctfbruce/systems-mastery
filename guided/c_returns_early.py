"""Delayed C problems with separate contracts and private, deterministic drivers."""
from struct import calcsize

from .c_returns import _variation


def tasks():
    yield _variation('C101.4', 'Adjust a CPU time request', 9,
        """A scheduler has `remaining` CPU ticks available. A job asks for `wanted` ticks of work. Starting it costs `setup` extra ticks from the same budget. The job may run for fewer ticks than it requested.

Implement `grant`. Return the number of useful ticks to assign. A request for zero always returns 0. For a positive request return −1 if the budget cannot cover setup and at least one useful tick. Otherwise grant as many requested ticks as the budget allows.

Run takes remaining, wanted and setup, each from 0 to 100. The driver prints the result.""",
        'int grant(int remaining, int wanted, int setup)',
        '(void)remaining; (void)wanted; (void)setup;\nreturn 0;',
        """if (wanted == 0) return 0;
if (remaining <= setup) return -1;
int available = remaining - setup;
if (wanted < available) return wanted;
return available;""",
        r"""
int main(void) {
    int remaining, wanted, setup;
    if (scanf("%d%d%d", &remaining, &wanted, &setup) != 3) return 1;
    printf("%d\n", grant(remaining, wanted, setup));
}""",
        [('Partial grant', '8 9 3', '5'), ('Full request', '20 2 5', '2'),
         ('Exact fit', '8 5 3', '5'), ('Setup consumes budget', '5 1 5', '-1'),
         ('One useful tick', '6 50 5', '1'), ('No start requested', '0 0 5', '0'),
         ('No setup cost', '100 100 0', '100'), ('Setup alone too large', '3 4 8', '-1')],
        ['Which input permits skipping setup entirely?',
         'For a positive request, compare the remaining budget with setup before calculating useful time.'],
        'A request for no work and a refused request have different results. Once the job can start, the grant must respect both its request and its available CPU time.',
        level='Foundation')

    yield _variation('C105.1', 'Match a binary key to a device name', 15,
        """A registry holds keys as counted bytes. A device reports its name in a field of cap bytes. The first zero byte ends the name. Ignore bytes after that terminator.

Implement `match_name`. Return −1 if the field has no terminator in its cap bytes, even if the first byte differs from the key. Otherwise return 1 when the name has exactly the same length and bytes as the key, or 0 on mismatch. All n key bytes count, including zeros. Read only the supplied ranges.

Run takes n, cap (each 0–16), then n key bytes and cap field bytes as decimal values from 0 to 255. The driver prints the result.""",
        'int match_name(const unsigned char key[], int n, const unsigned char field[], int cap)',
        '(void)key; (void)n; (void)field; (void)cap;\nreturn 0;',
        """int len = 0;
while (len < cap && field[len] != 0) ++len;
if (len == cap) return -1;
if (len != n) return 0;
for (int i = 0; i < n; ++i)
    if (key[i] != field[i]) return 0;
return 1;""",
        r"""
int main(void) {
    unsigned char key[17] = {0}, field[17] = {0};
    int n, cap;
    if (scanf("%d%d", &n, &cap) != 2 || n < 0 || n > 16 || cap < 0 || cap > 16) return 1;
    for (int i = 0; i < n; ++i) if (scanf("%hhu", &key[i]) != 1) return 1;
    for (int i = 0; i < cap; ++i) if (scanf("%hhu", &field[i]) != 1) return 1;
    printf("%d\n", match_name(key, n, field, cap));
}""",
        [('Terminator at the limit', '2 3 65 66 65 66 0', '1'),
         ('Ignored field padding', '2 5 255 12 255 12 0 42 99', '1'),
         ('Embedded zero in key', '3 4 65 0 66 65 0 66 0', '0'),
         ('Equal lengths, different bytes', '2 3 65 66 65 67 0', '0'),
         ('Key is a prefix', '1 3 65 65 66 0', '0'),
         ('Longer key', '2 2 65 66 65 0', '0'),
         ('Empty name and key', '0 1 0', '1'),
         ('No room for terminator', '0 0', '-1'),
         ('Matching prefix without terminator', '2 2 65 66 65 66', '-1'),
         ('Different first byte without terminator', '1 2 65 70 71', '-1')],
        ['Which input is allowed to contain a zero byte as part of its value?',
         'Determine the length of the device name within its field before deciding whether the keys match.'],
        'The field needs a terminator inside its storage. The counted key can contain any byte. Checking the two lengths first prevents a prefix from passing as an exact match.',
        helpers='#include <string.h>\n')

    maximum = (1 << (8 * calcsize("N"))) - 1
    yield _variation('C106.4', 'Budget packet headers without overflow', 18,
        """A sender splits a byte stream into packets. Each packet carries at most limit data bytes and exactly eight extra header bytes. Use as few packets as possible. A zero-length stream sends no packets.

Implement `wire_size`. Write the total bytes sent, including all headers, to `*out` and return 1. If limit is zero or the total cannot fit in a `size_t`, return 0 and leave `*out` unchanged. Limit zero is invalid even for an empty stream. The pointer is valid. Handle inputs through SIZE_MAX without wrapping and use constant time.

Run takes bytes and limit as unsigned decimal integers. The driver prints the return value and `*out`, initially 91.""",
        'int wire_size(size_t bytes, size_t limit, size_t *out)',
        '(void)bytes; (void)limit; (void)out;\nreturn 0;',
        """if (limit == 0) return 0;
size_t packets = bytes / limit + (bytes % limit != 0);
if (packets > (SIZE_MAX - bytes) / 8) return 0;
*out = bytes + packets * 8;
return 1;""",
        r"""
int main(void) {
    size_t bytes, limit, total = 91;
    if (scanf("%zu%zu", &bytes, &limit) != 2) return 1;
    int ok = wire_size(bytes, limit, &total);
    printf("%d %zu\n", ok, total);
}""",
        [('Partial final packet', '11 5', '1 35'), ('Exact multiple', '10 5', '1 26'),
         ('No packet', '0 9', '1 0'), ('Zero limit', '2 0', '0 91'),
         ('Zero limit on empty input', '0 0', '0 91'),
         ('Maximum valid total', f'{maximum - 8} {maximum}', f'1 {maximum}'),
         ('Sum too large', f'{maximum - 7} {maximum}', '0 91'),
         ('Header product too large', f'{maximum // 8 + 1} 1', '0 91'),
         ('Many single-byte packets', f'{maximum // 9} 1', f'1 {9 * (maximum // 9)}'),
         ('One extra single-byte packet', f'{maximum // 9 + 1} 1', '0 91')],
        ['A final partial packet still needs a header. How can you count it without increasing the input byte count?',
         'Count whole packets and test the remainder. How many headers fit in the space left after accounting for the data?'],
        'The quotient plus a nonzero-remainder flag counts packets without rounding the input upward. Testing the space left for headers before multiplication keeps both the product and the sum representable.',
        helpers='#include <stddef.h>\n#include <stdint.h>\n')

    yield _variation('C107.2', 'Release a shared buffer', 17,
        """Several readers share one frame. Each reader holds a reference. The frame records its reference count in refs, the number of live bytes in length and the allocated byte count in capacity. Its data pointer is NULL exactly when capacity is zero.

Implement `drop` for one reader leaving. At zero references, do nothing and return 0. If other readers remain, reduce refs by one, preserve their storage, bytes and metadata, and return 0. When the last reader leaves, release any allocated storage once, set data to NULL, clear all counts and return 1. That last reader can leave even when no bytes were allocated. Use only the supplied `release_bytes` to release storage. It accepts NULL.

Run takes refs (0–5), length, capacity (0–8) and a call count (1–6). Length never exceeds capacity. At zero references the frame is already empty. After each call the driver checks the pointer and live bytes, then prints the result, refs, length, capacity and total blocks released.""",
        'int drop(struct frame *f)',
        '(void)f;\nreturn 0;',
        """if (f->refs == 0) return 0;
--f->refs;
if (f->refs != 0) return 0;
release_bytes(f->data);
*f = (struct frame){0};
return 1;""",
        r"""
static unsigned char storage[8];
static int allocated, released, invalid;
void release_bytes(unsigned char *p) {
    if (!p) return;
    if (p != storage || !allocated || released) { invalid = 1; return; }
    released = 1;
}
int main(void) {
    int refs, length, capacity, calls;
    if (scanf("%d%d%d%d", &refs, &length, &capacity, &calls) != 4 ||
        refs < 0 || refs > 5 || length < 0 || length > capacity || capacity > 8 ||
        (!refs && capacity) || calls < 1 || calls > 6) return 1;
    for (int i = 0; i < length; ++i) storage[i] = 10 + i;
    allocated = capacity > 0;
    struct frame f = {allocated ? storage : NULL, length, capacity, refs};
    for (int i = 0; i < calls; ++i) {
        int result = drop(&f);
        if (invalid || f.data != (allocated && !released ? storage : NULL)) {
            puts("Check the data pointer and storage release");
            return 0;
        }
        if (!released) for (int j = 0; j < length; ++j)
            if (storage[j] != 10 + j) { puts("A live byte changed"); return 0; }
        printf("%d %d %d %d %d\n", result, f.refs, f.length, f.capacity, released);
    }
}""",
        [('Two readers leave', '2 3 8 2', '0 1 3 8 0\n1 0 0 0 1'),
         ('Spare capacity still owned', '1 0 8 1', '1 0 0 0 1'),
         ('Repeated drop', '1 4 4 2', '1 0 0 0 1\n0 0 0 0 1'),
         ('Already clear', '0 0 0 1', '0 0 0 0 0'),
         ('References without storage', '2 0 0 3', '0 1 0 0 0\n1 0 0 0 0\n0 0 0 0 0'),
         ('Two readers remain', '4 8 8 2', '0 3 8 8 0\n0 2 8 8 0')],
        ['Can a frame with length zero still own a block?',
         'Trace a frame with two readers through three calls. Only one call moves the reference count from one to zero.'],
        'Length counts useful bytes, capacity describes storage and refs counts readers. The transition from one reader to none ends the shared lifetime. Resetting the whole descriptor makes later calls safe.',
        helpers='#include <stddef.h>\nstruct frame { unsigned char *data; int length, capacity, refs; };\nvoid release_bytes(unsigned char *p);\n')

    yield _variation('C109.5', 'Promote a cache entry', 16,
        """A cache stores up to four entries in eight bytes. Each entry occupies two adjacent bytes, a key followed by its value. The first n entries are active. Keys can repeat.

Implement `promote`. Move the active entry with index `at` to the front, keeping all other entries in their original relative order. Indices start at zero. Leave bytes outside the active entries untouched. Return 1 on success, including when the selected entry is already first. For an index outside the active entries, return 0 and leave all eight bytes unchanged. Use operations defined by C17 for overlapping storage.

Run takes n (0–4), at (−1 to 4) and all eight bytes as decimal values from 0 to 255. The driver checks calls to `memcpy` for overlapping ranges and prints the return value and all eight bytes.""",
        'int promote(unsigned char entries[], int n, int at)',
        '(void)entries; (void)n; (void)at;\nreturn 0;',
        """if (at < 0 || at >= n) return 0;
unsigned char key = entries[2 * at], value = entries[2 * at + 1];
memmove(entries + 2, entries, 2 * at);
entries[0] = key;
entries[1] = value;
return 1;""",
        r"""
#undef memcpy
static int overlap;
void *checked_memcpy(void *dst, const void *src, size_t count) {
    const unsigned char *d = dst, *s = src;
    for (size_t i = 0; i < count; ++i)
        if (d + i == s || s + i == d) { overlap = 1; break; }
    return memmove(dst, src, count);
}
int main(void) {
    int n, at;
    unsigned char entries[8];
    if (scanf("%d%d", &n, &at) != 2 || n < 0 || n > 4 || at < -1 || at > 4) return 1;
    for (int i = 0; i < 8; ++i) if (scanf("%hhu", &entries[i]) != 1) return 1;
    int ok = promote(entries, n, at);
    if (overlap) { puts("memcpy received overlapping ranges"); return 0; }
    printf("%d", ok);
    for (int i = 0; i < 8; ++i) printf(" %d", entries[i]);
    puts("");
}""",
        [('Middle entry', '4 2 1 10 2 20 3 30 4 40', '1 3 30 1 10 2 20 4 40'),
         ('Longest shift', '4 3 255 0 3 5 2 17 0 255', '1 0 255 255 0 3 5 2 17'),
         ('Repeated key', '3 1 4 1 4 2 4 3 91 92', '1 4 2 4 1 4 3 91 92'),
         ('Already first', '1 0 2 3 4 5 6 7 8 9', '1 2 3 4 5 6 7 8 9'),
         ('Empty cache', '0 0 1 2 3 4 5 6 7 8', '0 1 2 3 4 5 6 7 8'),
         ('Inactive entry', '2 2 7 0 3 9 4 8 2 3', '0 7 0 3 9 4 8 2 3'),
         ('Negative index', '3 -1 5 6 7 8 1 2 3 4', '0 5 6 7 8 1 2 3 4')],
        ['Where are the selected key and value immediately after shifting the previous entries?',
         'Save both selected bytes before making space. The prefix occupies twice as many bytes as entries.'],
        'The source and destination of the shift overlap for longer prefixes. memmove preserves the original source bytes during a shift. A manual loop that copies from the end towards the front also works.',
        helpers='#include <string.h>\nvoid *checked_memcpy(void *dst, const void *src, size_t count);\n#define memcpy checked_memcpy\n')

    yield _variation('C110.4', 'Report lock acquisition errors', 13,
        """Model one request to acquire a lock. A free lock has owner 0 and depth 0. A held lock has an owner ID from 1 to 255 and a depth from 1 to 3. The same owner may acquire the lock again. This is a sequential model.

Implement `enter`. A caller outside 1–255 gets INVALID_ID even when the lock is held. A valid caller gets BUSY if another owner holds the lock, regardless of depth. The current owner gets LIMIT at depth 3. Every error must leave the lock unchanged. Otherwise set the owner to the caller, increase depth by one and return LOCKED.

Run takes owner, depth and caller as integers. The initial lock is valid. The driver prints the status name, owner and depth after the call.""",
        'enum status enter(struct lock *s, int caller)',
        '(void)s; (void)caller;\nreturn BUSY;',
        """if (caller < 1 || caller > 255) return INVALID_ID;
if (s->owner != 0 && s->owner != caller) return BUSY;
if (s->depth == 3) return LIMIT;
s->owner = caller;
++s->depth;
return LOCKED;""",
        r"""
int main(void) {
    struct lock s;
    int caller;
    if (scanf("%d%d%d", &s.owner, &s.depth, &caller) != 3) return 1;
    const char *name;
    switch (enter(&s, caller)) {
        case LOCKED: name = "LOCKED"; break;
        case INVALID_ID: name = "INVALID_ID"; break;
        case BUSY: name = "BUSY"; break;
        case LIMIT: name = "LIMIT"; break;
        default: name = "UNKNOWN"; break;
    }
    printf("%s %d %d\n", name, s.owner, s.depth);
}""",
        [('New owner', '0 0 7', 'LOCKED 7 1'),
         ('Reacquire', '1 1 1', 'LOCKED 1 2'),
         ('Maximum depth reached', '255 2 255', 'LOCKED 255 3'),
         ('Current owner at limit', '8 3 8', 'LIMIT 8 3'),
         ('Another caller at limit', '8 3 1', 'BUSY 8 3'),
         ('Another caller below limit', '41 1 7', 'BUSY 41 1'),
         ('Zero is reserved', '0 0 0', 'INVALID_ID 0 0'),
         ('Negative ID', '7 2 -1', 'INVALID_ID 7 2'),
         ('Invalid ID at limit', '9 3 256', 'INVALID_ID 9 3')],
        ['For a lock held at depth 3, what can each kind of caller learn from the result?',
         'Resolve errors in priority order before writing either member of the lock.'],
        'A caller can correct its ID, wait for another owner or unwind its own acquisitions depending on the status. Keeping writes on the success path lets every error preserve the old state.',
        helpers='enum status { LOCKED, INVALID_ID, BUSY, LIMIT };\nstruct lock { int owner, depth; };\n')

    yield _variation('C112.3', 'Check a queue trace', 21,
        """A driver logs the front of its queue after every request. Write an independent reference model to locate the first incorrect report. The queue starts empty. A positive event is a request ID to add at the back. If the queue is full, discard the incoming request. Event 0 removes the oldest request if present. Repeated IDs are allowed.

Implement `verify`. After events[i], seen[i] should be the oldest ID still waiting or 0 for an empty queue. Return the zero-based index of the first incorrect report, or −1 if every report agrees.

Run takes capacity (0–4), n (0–12) and n pairs of event and reported front. All IDs are from 1 to 99. The driver prints the result.""",
        'int verify(int capacity, int n, const int events[], const int seen[])',
        '(void)capacity; (void)n; (void)events; (void)seen;\nreturn -1;',
        """int queue[4], used = 0;
for (int i = 0; i < n; ++i) {
    if (events[i] != 0) {
        if (used < capacity) queue[used++] = events[i];
    } else if (used > 0) {
        for (int j = 1; j < used; ++j) queue[j - 1] = queue[j];
        --used;
    }
    int front = used ? queue[0] : 0;
    if (seen[i] != front) return i;
}
return -1;""",
        r"""
int main(void) {
    int capacity, n, events[12] = {0}, seen[12] = {0};
    if (scanf("%d%d", &capacity, &n) != 2 || capacity < 0 || capacity > 4 ||
        n < 0 || n > 12) return 1;
    for (int i = 0; i < n; ++i)
        if (scanf("%d%d", &events[i], &seen[i]) != 2) return 1;
    printf("%d\n", verify(capacity, n, events, seen));
}""",
        [('Newest reported instead of oldest', '2 3 7 7 8 8 0 8', '1'),
         ('Empty trace', '4 0', '-1'),
         ('First error of several', '2 3 0 5 7 7 0 7', '0'),
         ('Queue stays empty', '0 3 8 0 0 0 9 0', '-1'),
         ('No capacity', '0 1 9 9', '0'),
         ('Full queue discards incoming ID', '2 5 1 1 2 1 3 1 0 2 0 0', '-1'),
         ('Discarded ID reappears', '2 5 1 1 2 1 3 1 0 2 0 3', '4'),
         ('Duplicate IDs', '3 5 7 7 7 7 4 7 0 7 0 4', '-1'),
         ('Reuse freed slots', '2 7 0 0 9 9 2 9 0 2 4 2 0 4 0 0', '-1'),
         ('Last report differs', '4 7 11 11 12 11 13 11 14 11 0 12 0 13 0 0', '6')],
        ['Can two traces agree on the final front while disagreeing after an earlier event?',
         'Keep a small array in arrival order. Change it according to the event alone, then compare the new front with the report.'],
        'The reference model computes the expected front independently. A wrong report can disappear on the next removal, so checking only the final queue misses evidence of the bug.')
