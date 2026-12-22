"""C107–C123 practice. Change scaffolding separately from verified contracts.

Earlier checks keep the same executable definitions. New challenges test the
gap between a small exercise and an independent build with their own drivers.
"""

from . import c_advanced, c_foundations, c_middle, c_support


# Minutes for blank files. Keep the misbehaving programs in the debugging
# exercises and the working helpers in the three multi-function exercises.
_BLANK = {
    'C107': {5: 8, 6: 19},
    'C108': {3: 6, 5: 8, 6: 20},
    'C109': {1: 6, 3: 5, 4: 7, 5: 13},
    'C110': {1: 4, 2: 5, 3: 6, 4: 9},
    'C112': {2: 5, 3: 8, 4: 6, 5: 16},
    'C113': {2: 8, 3: 9, 4: 14, 5: 16},
    'C114': {2: 5, 3: 9, 4: 9, 5: 16},
    'C115': {2: 8, 3: 10, 4: 10, 5: 16},
    'C116': {2: 6, 3: 6, 4: 5, 5: 20},
    'C117': {2: 6, 3: 7, 4: 8, 5: 10},
    'C118': {2: 7, 3: 12, 4: 5, 5: 20},
    'C119': {2: 6, 3: 8, 4: 8},
    'C120': {1: 5, 2: 8, 3: 7, 4: 12, 5: 15},
    'C121': {1: 8, 3: 7, 4: 7, 5: 12},
    'C122': {1: 6, 2: 8, 3: 7, 5: 14},
    'C123': {1: 9, 2: 9, 3: 8, 4: 8, 5: 22},
}


# The original prompt could assume the reader could see the starter.
# Spell out the input contract where removing it would leave a gap.
_BRIEFS = {
    'step-c108-5': 'Implement `row_total` for a channel `r` from 0 to 3. Sum exactly the integers '
        'in that row. A row of length zero may have a null pointer. Input selects the channel '
        'and the driver prints its sum.',
    'step-c109-1': 'Input gives a byte offset and a positive alignment. Return the minimum '
        'padding in bytes to reach a multiple of that alignment. An aligned offset needs zero.',
    'step-c109-3': 'Read a three-byte record. Input gives CPU number, low byte and high byte '
        'in decimal. Return the unsigned little-endian reading, ignoring the CPU number.',
    'step-c109-4': 'Discard the first `drop` of `n` live bytes and slide the survivors to the front '
        'in order. Return the new length. No terminator is needed. Input gives the count to '
        'discard and a word at least that long. The driver prints the new length and live bytes.',
    'step-c109-5': 'Input gives up to 32 decimal bytes. A trace record has a CPU number, low byte '
        'and high byte. For an incomplete first record leave everything unchanged and return `n`. '
        'Otherwise store its little-endian reading through `out`, move the remaining bytes to the '
        'front in order and return the new length. The driver prints the reading, initially 77, '
        'then the length and live bytes.',
    'step-c112-2': 'Input gives capacity (0–64) and valid usage. Fill `tests[0]` with the largest '
        'fitting request and `tests[1]` with the smallest request that fails. The driver prints both.',
    'step-c114-2': 'Input gives the head and live count of a three-slot ring with space for '
        'another key. Both inputs range from 0 to 2. Return the index where the next key goes.',
    'step-c120-1': 'Return the combined count of live and archived events. Only the library knows '
        'how the archive is laid out. Its `entries` function reports the archived count. Input '
        'gives the two counts in that order. The sum fits in `unsigned`.',
    'step-c120-5': 'Walk the opaque archive in order using `entries` and `at` with zero-based '
        'indices. Call `visit` once per value. Return its first nonzero result immediately, or 0 '
        'at the end. Input gives up to 32 integers. The test visitor returns 1 at zero, passes '
        'negative errors through and continues on positive values. The driver reports each visit '
        'and the final status.',
    'step-c122-1': 'Reproduce a relay bug. Each turn sends at most two bytes and starts again '
        'at the first byte. Stop once the total number sent equals the original length. '
        'Return the source index used at a given zero-based output position. The driver reads '
        'a short word and prints the resulting output.',
}
_OUTPUTS = {
    'step-c110-4': 'The driver prints the decision and number of slots left.',
    'step-c113-3': 'The driver prints status followed by the resulting delay.',
    'step-c113-4': 'It prints each accepted line inside brackets and `long` for each discarded line.',
    'step-c114-3': 'The driver prints success, all physical slots, head and count.',
    'step-c114-4': 'The driver prints success, the key (initially `?`), head and count.',
    'step-c115-3': 'The driver prints your count and the actual call count.',
    'step-c115-4': 'The driver prints the signs of the forward and reverse comparisons.',
    'step-c117-5': 'The driver prints each return value and resulting output.',
    'step-c118-3': 'The driver prints both statuses and outputs, then the final ready flag.',
    'step-c119-4': 'The driver prints status and the resulting cursor.',
    'step-c123-1': 'The driver prints the verdict and resulting balance.',
    'step-c123-5': 'Input gives hex bytes, with optional spaces between fields.',
}


def _contracts():
    # Read declarations from public starters only. These tasks have one
    # function and no bodies to transcribe. Helpers are grader definitions.
    for unit in c_foundations.UNITS + c_middle.UNITS + c_advanced.UNITS:
        code = unit['topic']
        for n, minutes in _BLANK.get(code, {}).items():
            key = f'step-{code.lower()}-{n}'
            public = {**unit['lessons'][n-1], **c_support.SUPPORTED.get(key, {})}
            header, brace, _ = public['starter'].rpartition(' {\n')
            if not brace or not header.endswith(')') or ') {' in header:
                raise ValueError('Check declarations in ' + key)
            if key == 'step-c120-2':
                header = '#include <stddef.h>\n' + header  # Allow NULL when clearing the source.
            interface = ('Include these declarations in your file and implement the last function. '
                         'The checker supplies `main` and any other function bodies.\n\n'
                         f'```c\n{header};\n```')
            prompt = _BRIEFS.get(key, public['prompt'])
            if key in _OUTPUTS:
                prompt += ' ' + _OUTPUTS[key]
            yield key, dict(starter='', minutes=minutes, prompt=prompt + '\n\n' + interface)


CHANGES = dict(_contracts())

# Remove giveaways from the lesson shown before the first run. Keep the
# original hints available on request and the worked answer after an attempt.
for _key, _theory in {
    'step-c107-5': 'A clip owns one allocation. After a move the caller must be able to destroy both clips in either order.',
    'step-c107-6': 'The recorder must survive a failed resize. Predict the retained samples after a failed second allocation followed by a successful retry. Include the empty clip in your design.',
    'step-c108-3': 'A driver stores three validity flags per channel in one flat array. Each of two rows may have padding. The stride counts integer slots between consecutive row starts.',
    'step-c109-4': 'Discard two bytes from `ABCDE`. The next caller should see `CDE` at the same base address. What storage is shared between those two views?',
    'step-c110-2': 'The queue can be as large as the largest unsigned integer. Test an exact fit, then try one more byte at that boundary.',
    'step-c112-2': 'A pool can reject a perfectly valid request if the developer used a strict comparison. What two adjacent inputs would settle the question for any partially used pool?',
    'step-c113-1': 'A final line of text can end with the file itself. Compare two inputs containing the same digits, one with a final newline and one without.',
    'step-c114-5': 'A keyboard can outrun its reader. After `ABC-D` the driver must still return B, C and D in that order. Draw the physical storage before trying another read.',
    'step-c115-4': 'The library sorter uses only the sign of a comparator result. What should the comparator report if two events have equal sequence numbers on different CPUs? Test both argument orders.',
    'step-c117-2': 'The work queue contains consecutive pages. Compare the partitions for 2, 6 and 8 pages. In each case the four assignments must cover every page exactly once.',
    'step-c117-3': 'One worker transfers from 3 to 8 while another transfers from 8 to 3. Both must follow the same locking rule. What if both arguments designate account 3?',
    'step-c117-5': 'This is the decision inside the critical section. The caller already holds the mutex. A producer may close the mailbox immediately after posting. The next exercise adds actual blocking.',
    'step-c119-4': 'A malformed request can be almost as large as the largest unsigned 64-bit integer. Imagine receiving one with a single byte already in use.',
    'step-c120-4': 'A log needs three resources with nested lifetimes. Would releasing an uninitialised handle be safe? Compare failure on the first open with failure on the third.',
    'step-c121-2': 'A trace claims that an operation finishing in the next second took negative time. Compare two readings a few nanoseconds apart on opposite sides of a second boundary.',
    'step-c122-4': 'The relay reports five delivered bytes. The reader receives `ABABC` instead of `ABCDE`. Try allowances `2 0 3` and compare each offered range with the cursor.',
}.items():
    CHANGES.setdefault(_key, {})['theory'] = _theory

CHANGES.update({
    'step-c107-3': dict(
        minutes=6, theory='A recorder stores 16-bit samples. The allocator wants a byte count, and the buffer may not exist yet.',
        prompt='The size estimate is wrong even for a single sample. Find the mismatch. Return the exact byte count, or zero if it would overflow `size_t`. Keep the overflow check.'),
    'step-c109-2': dict(
        minutes=6, prompt='A saved counter of 42 round-trips, but 258 comes back as 2 on this machine. Repair `recover` so every native 16-bit value survives a trip through the unaligned scratch buffer. Keep both byte copies.'),
    'step-c111-3': dict(
        minutes=7, prompt='A call with bank 1 and channel 3 produces 13 instead of 7. Use the argument trace to identify which call broke the contract and repair it. Each bank holds `CHANNELS` channels numbered from zero.'),
    'step-c111-4': dict(
        minutes=7, prompt='Selecting an invalid channel quietly changes the previous setting. Repair the function. Accept channels 0 through 3, store the selected index and return 1. Otherwise return 0 without changing `*out`. Input gives channel and old index.'),
    'step-c119-5': dict(
        minutes=16, theory='A reader sees all bytes up to the cursor. What might it observe if the header fits but the body does not?',
        prompt='Repair `record` using the supplied `claim`. Reserve a two-byte header, enough padding to start the body at a multiple of four, then a nonempty body. Return 1 and commit the final cursor on success. Otherwise return 0 with the original cursor intact. Input gives capacity and initial cursor followed by body sizes. The driver prints status and cursor after each request.'),
})
CHANGES['step-c113-1']['prompt'] = (
    'Repair `trim` for a line returned by `fgets`. Remove the trailing newline if present. Preserve every digit, including the final digit before EOF.')
CHANGES['step-c122-4']['prompt'] = (
    'Repair one relay turn. `send_some` accepts up to the next allowance and prints the accepted bytes. Return the new delivered count. The reader must see each byte once in order. Input gives a message followed by one allowance per turn, possibly zero.')


def _task(skill, slug, title, minutes, theory, prompt, prelude, solution, harness, cases,
          hints, explain, *, before=None, requires=None, starter='', threads=False):
    unit = skill.split('.')[0]
    return dict(id=f'bridge-{unit.lower()}-{slug}', unit=unit, stepTopic=unit,
                before=before or 'build-'+unit.lower(), skill=skill, title=title,
                minutes=minutes, kind='code', type='Practice', project=False,
                guided=bool(starter), privateChecks=True, environment='threads' if threads else 'gcc',
                theory=theory, prompt=prompt, prelude=prelude.strip()+'\n',
                solution=solution.strip()+'\n', harness='#include <stdio.h>\n'+harness.strip()+'\n',
                starter=starter.strip()+'\n' if starter else '', cases=cases, examples=cases[:1],
                hints=hints, explain=explain, evidence={skill: ['implementation']},
                requires=[requires] if requires else [])


def tasks(catalogue):
    for make in (_borrow, _fragments, _find, _delete, _lock, _block, _clone, _trial, _cancel):
        task = make()
        # An intervening bridge may depend on the first one. Otherwise it
        # follows the previous existing step, even when inserted before a build.
        unit = task['unit']
        prior = task['before']
        if prior.startswith('build-'):
            project = next(t for t in catalogue.values()
                           if t.get('unit') == unit and t['project'])
            prior = project['id']
        else:
            prefix, n = prior.rsplit('-', 1)
            prior = f'{prefix}-{int(n)-1}'
        task['difficulty'] = catalogue[prior]['difficulty']
        if not task['requires']:
            task['requires'] = [prior]
        yield task


def _borrow():
    return _task('C107.5', 'borrow', 'Repair a disappearing sample', 10,
        'A replay button appends an earlier sample. With spare capacity it works every time. '
        'When the buffer is full it sometimes appends −999. Reproduce both runs before editing.',
        """Repair `int replay(struct clip *c, unsigned i)`. Append a copy of the existing sample at index `i` and return 1. Return 0 without changing the clip for an invalid index or a failed growth. Use `grow(c)` exactly once when you need a slot, never otherwise.

On success `grow` adds a slot and relocates the samples. To make a stale read observable safely, the simulation keeps the old array alive and fills it with −999. A real successful `realloc` can end the old allocation’s lifetime.

Input gives capacity (1–6), failure flag, index, then the live samples. The driver prints success, growth calls, length, capacity and the live samples. Try `4 0 1 21 7 5`, then lower the capacity to 3.""",
        """struct clip { int *data; unsigned len, cap; };
int grow(struct clip *c);""",
        """int replay(struct clip *c, unsigned i) {
    if (i >= c->len) return 0;
    int sample = c->data[i];
    if (c->len == c->cap && !grow(c)) return 0;
    c->data[c->len++] = sample;
    return 1;
}""",
        r"""
static int old[8], moved[8];
static unsigned calls, fail;
int grow(struct clip *c) {
    if (++calls > 1 || c->len != c->cap || c->cap > 6 || c->data != old) return 0;
    if (fail) return 0;
    for (unsigned j = 0; j < c->len; ++j) {
        moved[j] = old[j];
        old[j] = -999;
    }
    c->data = moved;
    ++c->cap;
    return 1;
}
int main(void) {
    struct clip c = {.data = old};
    unsigned i;
    if (scanf("%u%u%u", &c.cap, &fail, &i) != 3 || !c.cap || c.cap > 6 || fail > 1)
        return 1;
    while (c.len < c.cap && scanf("%d", &old[c.len]) == 1) ++c.len;
    unsigned cap = c.cap;
    int ok = replay(&c, i);
    if (c.data != (cap != c.cap ? moved : old) || c.len > 7) {
        puts("Check the owner and the live length.");
        return 0;
    }
    printf("%d %u %u %u", ok, calls, c.len, c.cap);
    for (unsigned j = 0; j < c.len; ++j) printf(" %d", c.data[j]);
    puts("");
}""",
        [('Relocated buffer', '3 0 1 21 7 5', '1 1 4 4 21 7 5 7'),
         ('No growth needed', '4 0 1 21 7 5', '1 0 4 4 21 7 5 7'),
         ('Failure keeps the original', '2 1 0 42 7', '0 1 2 2 42 7'),
         ('Spare slot during a shortage', '3 1 1 0 -7', '1 0 3 3 0 -7 -7'),
         ('Invalid on a full clip', '2 0 2 4 5', '0 0 2 2 4 5'),
         ('No samples', '6 0 0', '0 0 0 6'),
         ('Last live index', '1 0 0 55', '1 1 2 2 55 55')],
        ['Which two pointers designate the same array before growth? Where do they point after it?',
         'A saved integer and a saved index both survive growth. A borrowed address may not.'],
        'Keeping the value before growth and looking it up by index afterwards are both safe here. '
        'If growth could also reorder the samples, only one of those choices would still work.',
        starter="""int replay(struct clip *c, unsigned i) {
    if (i >= c->len) return 0;
    const int *selected = &c->data[i];
    if (c->len == c->cap && !grow(c)) return 0;
    c->data[c->len++] = *selected;
    return 1;
}""")


def _fragments():
    return _task('C113.5', 'fragments', 'Keep the previous frame after a short read', 15,
        'A text reader can look for a newline. Here zero and newline are both ordinary payload bytes. '
        'The display must keep its last good four-byte reading through any incomplete update.',
        """Write this function. The provided interface is already in scope.

```c
enum status frame(unsigned char out[4]);
```

Read exactly one four-byte frame, possibly in pieces. Call the supplied `chunk(dst, room)` with room for the missing bytes on each attempt. It returns a positive byte count up to that limit, 0 at EOF or −1 for an I/O failure.

Return `READY` and replace all four output bytes on completion. Return `END` at a clean boundary, `TAIL` at EOF after a partial frame or `FAULT` on any I/O failure. In all three cases preserve every byte of `out`. Stop on the first terminal result.

Each input digit 1–4 limits one read. `!` fails one read. Zero or the end of the script means EOF. The repeating stream in hex is `00 80 0A FF 01 81 0B FE`. The driver prints each status and the current output, initially all AA. Try `312!` and `312`.""",
        """#include <string.h>
enum status { READY, END, TAIL, FAULT };
int chunk(unsigned char *dst, unsigned room);""",
        """enum status frame(unsigned char out[4]) {
    unsigned char tmp[4];
    unsigned n = 0;
    while (n < 4) {
        int got = chunk(tmp + n, 4 - n);
        if (got < 0) return FAULT;
        if (!got) return n ? TAIL : END;
        n += (unsigned)got;
    }
    memcpy(out, tmp, 4);
    return READY;
}""",
        r"""
#include <stdlib.h>
static char script[65];
static unsigned turn, used;
static int stopped;
int chunk(unsigned char *dst, unsigned room) {
    static const unsigned char stream[] = {0, 128, 10, 255, 1, 129, 11, 254};
    if (stopped || room != 4 - used % 4) {
        puts(stopped ? "Read after the stream ended." : "Request exactly the missing bytes.");
        exit(0);
    }
    char c = script[turn++];
    if (!c || c == '0' || c == '!') {
        stopped = 1;
        return c == '!' ? -1 : 0;
    }
    if (c < '1' || c > '4') exit(1);
    unsigned n = (unsigned)(c - '0');
    if (n > room) n = room;
    for (unsigned i = 0; i < n; ++i) dst[i] = stream[used++ % 8];
    return (int)n;
}
int main(void) {
    unsigned char out[4] = {170,170,170,170};
    if (scanf("%64s", script) != 1) return 1;
    for (unsigned i = 0; i <= 64; ++i) {
        enum status s = frame(out);
        printf("%s ", s == READY ? "READY" : s == END ? "END" :
                      s == TAIL ? "TAIL" : s == FAULT ? "FAULT" : "UNKNOWN");
        for (unsigned j = 0; j < 4; ++j) printf("%02X", (unsigned)out[j]);
        puts("");
        if (s != READY) return 0;
    }
}""",
        [('Keep a complete frame', '312', 'READY 00800AFF\nTAIL 00800AFF'),
         ('Clean stream', '4', 'READY 00800AFF\nEND 00800AFF'),
         ('Partial I/O failure', '312!', 'READY 00800AFF\nFAULT 00800AFF'),
         ('One byte at a time', '11111111', 'READY 00800AFF\nREADY 01810BFE\nEND 01810BFE'),
         ('Clip to the remaining space', '3424!', 'READY 00800AFF\nREADY 01810BFE\nFAULT 01810BFE'),
         ('First frame never arrived', '30', 'TAIL AAAAAAAA'),
         ('Error on first read', '!', 'FAULT AAAAAAAA'),
         ('Nothing to read', '0', 'END AAAAAAAA')],
        ['If the second read fails, which array may already contain the first two bytes?',
         'Use private storage for one partial frame. Copy to the caller only after receiving all four bytes.'],
        'The destination acts as a committed value. A short read changes only the pending frame. '
        'When moving to file streams, distinguish an error indicator from an end-of-file indicator.')


def _find():
    return _task('C114.5', 'find', 'Trace a lookup past a deleted key', 10,
        'The ring wraps because the next item might occupy slot zero. A hash table wraps because '
        'two keys can prefer the same slot. Insert 4, 9 and 14 in that order, then remove 4. '
        'Which positions still have to be searched for 14?',
        """Write this function. The provided interface is already in scope.

```c
int probe(unsigned key);
```

Search a five-slot table by calling `inspect(i)` once per visited slot, in order. Begin at `key % 5` and advance cyclically. Stop at a matching `LIVE` key, the first `EMPTY` slot or the end of one lap. A `DEAD` slot once held a key. Its old bits are meaningless. Return the live index or −1.

Input gives a key followed by five slots in physical order. A slot holds an unsigned key, `-1` for EMPTY or `-2` for DEAD. The driver prints the visited indices followed by `=>` and the answer. Try `14 9 14 -1 -1 -2`. Then change only the last slot to −1.""",
        """enum state { EMPTY, LIVE, DEAD };
struct cell { enum state state; unsigned key; };
struct cell inspect(unsigned i);""",
        """int probe(unsigned key) {
    unsigned pos = key % 5;
    for (unsigned n = 0; n < 5; ++n) {
        struct cell c = inspect(pos);
        if (c.state == EMPTY) break;
        if (c.state == LIVE && c.key == key) return (int)pos;
        pos = (pos + 1) % 5;
    }
    return -1;
}""",
        r"""
#include <limits.h>
#include <stdlib.h>
static struct cell table[5];
static unsigned visits;
struct cell inspect(unsigned i) {
    if (i >= 5 || ++visits > 5) {
        puts(i >= 5 ? "Outside the table." : "More than one lap.");
        exit(0);
    }
    printf("%u ", i);
    return table[i];
}
int main(void) {
    unsigned key;
    if (scanf("%u", &key) != 1) return 1;
    for (int i = 0; i < 5; ++i) {
        long long k;
        if (scanf("%lld", &k) != 1 || k < -2 || k > UINT_MAX) return 1;
        table[i].state = k == -2 ? DEAD : k == -1 ? EMPTY : LIVE;
        table[i].key = k < 0 ? 0 : (unsigned)k;
    }
    int result = probe(key);
    printf("=> %d\n", result);
}""",
        [('Cross a tombstone and wrap', '14 9 14 -1 -1 -2', '4 0 1 => 1'),
         ('An unused slot ends the search', '14 9 14 -1 -1 -1', '4 => -1'),
         ('Zero is a valid live key', '0 -2 0 -1 -1 -1', '0 1 => 1'),
         ('No live or unused slots', '7 -2 -2 -2 -2 -2', '2 3 4 0 1 => -1'),
         ('First slot is a match', '3 -1 -1 -1 3 -1', '3 => 3'),
         ('No room and no match', '21 0 1 2 3 4', '1 2 3 4 0 => -1'),
         ('Last possible location', '6 6 1 2 3 4', '1 2 3 4 0 => 0'),
         ('Maximum key collides with zero', '4294967295 0 4294967295 -1 -1 -1', '0 1 => 1')],
        ['An EMPTY slot says that insertion never went past this point. Can a deleted slot promise the same thing?',
         'Track the slot separately from the number of inspections. Adding the step count to the original key can overflow.'],
        'A deleted slot preserves the search path. An unused slot ends it. A completely deleted table still needs a bound on the search.')


def _delete():
    return _task('C114.5', 'delete', 'Cancel the last subscriber without losing another', 21,
        'A radio keeps one entry per tuned channel and counts listeners. Two listeners can share the same channel. '
        'After a cancellation, the first reusable slot may precede a live subscription to that very channel.',
        """Write this function. The provided interface is already in scope.

```c
int change(struct lease slots[5], int channel, int delta);
```

Channel numbers are 0–999. A live slot has a positive listener count. A channel of −1 means never used and −2 means deleted. Both have zero listeners. Start at `channel % 5` and probe cyclically for at most one lap.

- A `+1` adds a listener. Update an existing channel in place, even if full. For a new channel use the first reusable slot along the path, including a deleted slot.
- A `-1` removes one listener. When the last one leaves, mark the slot deleted so a search can still reach later channels.
- Return 1 on success. If a new channel will not fit or a removal has no match, return 0 with the entire table unchanged.

Run up to 64 signed requests such as `+4 +9 +14 -4 +14`. The driver starts empty, prints each result bit and then shows physical slots as `channel/count`, `.` for unused or `x` for deleted.""",
        'struct lease { int channel, listeners; };',
        """int change(struct lease slots[5], int channel, int delta) {
    int first = -1;
    for (int step = 0; step < 5; ++step) {
        int i = (channel + step) % 5;
        struct lease *p = &slots[i];
        if (p->channel == channel) {
            p->listeners += delta;
            if (!p->listeners) p->channel = -2;
            return 1;
        }
        if (first < 0 && p->channel < 0) first = i;
        if (p->channel == -1) break;
    }
    if (delta < 0 || first < 0) return 0;
    slots[first] = (struct lease){channel, 1};
    return 1;
}""",
        r"""
int main(void) {
    struct lease slots[5];
    for (int i = 0; i < 5; ++i) slots[i] = (struct lease){-1,0};
    char op;
    int key;
    for (int j = 0; j < 64 && scanf(" %c%d", &op, &key) == 2; ++j) {
        if ((op != '+' && op != '-') || key < 0 || key > 999) return 1;
        printf("%d", change(slots, key, op == '+' ? 1 : -1));
        for (int i = 0; i < 5; ++i) {
            struct lease p = slots[i];
            if (p.channel < -2 || (p.channel < 0 ? p.listeners != 0 : p.listeners <= 0)) {
                printf("\nCheck the count at slot %d.\n", i);
                return 0;
            }
        }
    }
    printf(" |");
    for (int i = 0; i < 5; ++i) {
        struct lease p = slots[i];
        if (p.channel < 0) printf(" %c", p.channel == -1 ? '.' : 'x');
        else printf(" %d/%d", p.channel, p.listeners);
    }
    puts("");
}""",
        [('Update beyond a deletion', '+4 +9 +14 -4 +14', '11111 | 9/1 14/2 . . x'),
         ('Reuse the first deletion', '+4 +9 +14 -4 -9 +19', '111111 | x 14/1 . . 19/1'),
         ('Remain live until the final listener', '+0 +0 -0', '111 | 0/1 . . . .'),
         ('Deleting twice', '+2 -2 -2 -7', '1100 | . . x . .'),
         ('Full table still accepts a listener', '+0 +1 +2 +3 +4 +5 +2 -8', '11111010 | 0/1 1/1 2/2 3/1 4/1'),
         ('All tombstones', '+0 +1 +2 +3 +4 -4 -3 -2 -1 -0 -5 +8', '111111111101 | x x x 8/1 x'),
         ('Reach the last colliding key', '+3 +8 +13 +18 +23 -3 -23 -23 +28', '111111101 | 13/1 18/1 x 28/1 8/1')],
        ['Trace the two subscribers to 14 after +4 +9 +14 -4 +14. How many slots should mention 14?',
         'Remember the first candidate for a new channel while you search for an existing one. Use it only after ruling out a live match.'],
        'Deletion must preserve reachability. Reuse has a second obligation, keeping one entry per live key. '
        'In the independent build the keys span all unsigned values, so a spare negative key cannot encode the slot state.',
        requires='bridge-c114-find')



# Both exercises use actual pthread calls. The wrappers make a missed boundary
# observable even with no contention. Only the second exercise starts a peer.
_MUTEX = """#include <pthread.h>
#include <stdlib.h>
static inline int observed_lock(pthread_mutex_t *lock);
static inline int observed_unlock(pthread_mutex_t *lock);
#define pthread_mutex_lock observed_lock
#define pthread_mutex_unlock observed_unlock
"""
_CHECK_LOCK = r"""
#undef pthread_mutex_lock
#undef pthread_mutex_unlock
static unsigned entered, held;
static void require(int ok, const char *message) {
    if (!ok) {
        puts(message);
        exit(0);
    }
}
"""


def _lock():
    return _task('C117.4', 'lock', 'Stop a transfer becoming visible halfway through', 12,
        'An observer takes one mutex before reading both balances. The customer sees a smaller '
        'combined balance even though every write in the starter takes that mutex. '
        'When could the observer have acquired it?',
        """Repair `int transfer(struct pair *p, unsigned amount)`. Move the requested amount from left to right, returning 1. For insufficient funds return 0 and preserve both balances. A zero transfer succeeds. Use `pthread_mutex_lock` and `pthread_mutex_unlock` on `p->lock` for one uninterrupted critical section covering the check and both updates. Assume the pthread calls succeed.

Run with `left right amount earlier`, all 0–1000. To reproduce a race deterministically, the first lock acquisition applies an earlier transfer of `earlier` from left to right before giving you control. It fits. The checker observes every unlock and prints status and both final balances. Try `8 2 6 3`.""",
        _MUTEX + """struct pair { pthread_mutex_t lock; unsigned left, right; };""",
        """int transfer(struct pair *p, unsigned amount) {
    pthread_mutex_lock(&p->lock);
    int ok = amount <= p->left;
    if (ok) {
        p->left -= amount;
        p->right += amount;
    }
    pthread_mutex_unlock(&p->lock);
    return ok;
}""",
        _CHECK_LOCK + r"""
static struct pair balances = {.lock = PTHREAD_MUTEX_INITIALIZER};
static unsigned left, right, earlier;
static inline int observed_lock(pthread_mutex_t *lock) {
    require(lock == &balances.lock && !entered, "Take the shared mutex exactly once.");
    require(balances.left == left && balances.right == right, "A balance changed before locking.");
    if (pthread_mutex_lock(lock)) abort();
    entered = held = 1;
    balances.left -= earlier;
    balances.right += earlier;
    return 0;
}
static inline int observed_unlock(pthread_mutex_t *lock) {
    require(lock == &balances.lock && held, "Release the mutex you hold.");
    require(balances.left + balances.right == left + right,
            "An observer saw a partial transfer at unlock.");
    left = balances.left;
    right = balances.right;
    held = 0;
    return pthread_mutex_unlock(lock);
}
int main(void) {
    unsigned amount;
    if (scanf("%u%u%u%u", &left, &right, &amount, &earlier) != 4 ||
        left > 1000 || right > 1000 || amount > 1000 || earlier > left) return 1;
    balances.left = left;
    balances.right = right;
    int ok = transfer(&balances, amount);
    require(entered && !held, "Return with the mutex released on every path.");
    require(balances.left == left && balances.right == right, "A balance changed after unlock.");
    printf("%d %u %u\n", ok, left, right);
    return pthread_mutex_destroy(&balances.lock);
}""",
        [('A complete transfer', '80 40 20 0', '1 60 60'),
         ('Someone else paid first', '8 2 6 3', '0 5 5'),
         ('Exact remaining balance', '8 2 5 3', '1 0 10'),
         ('Nothing to spend', '0 7 1 0', '0 0 7'),
         ('Zero is valid', '5 1 0 5', '1 0 6')],
        ['What does the observer see at the first unlock for 80 40 20 0?',
         'Delay the decision until both fields belong to you. Cover every exit path, including refusal.'],
        'A mutex protects an invariant across several writes. Two separately locked updates can be race-free yet expose an impossible total. The schedule here tests a particular interleaving.',
        before='step-c117-4', threads=True,
        starter="""int transfer(struct pair *p, unsigned amount) {
    pthread_mutex_lock(&p->lock);
    if (amount > p->left) {
        pthread_mutex_unlock(&p->lock);
        return 0;
    }
    p->left -= amount;
    pthread_mutex_unlock(&p->lock);
    pthread_mutex_lock(&p->lock);
    p->right += amount;
    pthread_mutex_unlock(&p->lock);
    return 1;
}""")


def _block():
    return _task('C117.5', 'block', 'Wait for enough pages or a shutdown', 20,
        'A decoder must claim an entire batch of pages before starting. A wakeup can mean a small delivery, '
        'a shutdown or no change at all. A condition wait releases the mutex while sleeping and returns holding it again.',
        """Write this function. The provided interface is already in scope.

```c
int collect(struct pool *p, unsigned need);
```

Take `p->lock` once. If too few pages are ready, wait on `p->changed` with `pthread_cond_wait` while more can arrive. Close ends deliveries. Sufficient pages can still be claimed after close.

On success subtract exactly `need`, broadcast on `changed` under the lock to wake suppliers and return 1. On a closed shortage return 0 without consuming anything. Never change `closed`. Release the mutex on all returns. Use direct pthread calls. They succeed in these tests.

Run with `ready closed need script`. Ready is 0–20, closed is 0 or 1 and need is 1–20. Each wait lets another thread make one change and broadcast. A digit adds that many pages, `.` adds none, `X` closes. Give enough events to reach a decision, up to 24. The driver prints success, pages left, closed flag and number of waits. Compare `1 0 4 .2X` and `1 0 4 .21X`.""",
        _MUTEX + """struct pool {
    pthread_mutex_t lock;
    pthread_cond_t changed;
    unsigned ready, closed;
};
static inline int observed_wait(pthread_cond_t *cv, pthread_mutex_t *lock);
static inline int observed_broadcast(pthread_cond_t *cv);
#define pthread_cond_wait observed_wait
#define pthread_cond_broadcast observed_broadcast""",
        """int collect(struct pool *p, unsigned need) {
    pthread_mutex_lock(&p->lock);
    while (p->ready < need && !p->closed)
        pthread_cond_wait(&p->changed, &p->lock);
    int ok = p->ready >= need;
    if (ok) {
        p->ready -= need;
        pthread_cond_broadcast(&p->changed);
    }
    pthread_mutex_unlock(&p->lock);
    return ok;
}""",
        _CHECK_LOCK + r"""
#undef pthread_cond_wait
#undef pthread_cond_broadcast
static struct pool pool = {.lock = PTHREAD_MUTEX_INITIALIZER,
                           .changed = PTHREAD_COND_INITIALIZER};
static char script[25];
static unsigned ready, closed, need, turns, announced, delivered;

static inline int observed_lock(pthread_mutex_t *lock) {
    require(lock == &pool.lock && !entered, "Take the pool lock once. A condition wait reacquires it.");
    if (pthread_mutex_lock(lock)) abort();
    entered = held = 1;
    require(pool.ready == ready && pool.closed == closed, "State changed before the lock.");
    return 0;
}

/* A real peer can only publish after the learner's wait releases the lock.
   The extra predicate absorbs any unscripted early return by the OS. */
static void *deliver(void *unused) {
    (void)unused;
    if (pthread_mutex_lock(&pool.lock)) abort();
    char c = script[turns++];
    if (c == 'X') closed = 1;
    else if (c >= '0' && c <= '9') ready += (unsigned)(c - '0');
    else if (c != '.') abort();
    pool.ready = ready;
    pool.closed = closed;
    delivered = 1;
    if (pthread_cond_broadcast(&pool.changed) || pthread_mutex_unlock(&pool.lock)) abort();
    return NULL;
}
static inline int observed_wait(pthread_cond_t *cv, pthread_mutex_t *lock) {
    require(held && lock == &pool.lock && cv == &pool.changed, "Wait under the pool mutex.");
    require(!closed && ready < need, "The result was already known before this wait.");
    require(pool.ready == ready && pool.closed == closed, "State changed before the batch was available.");
    require(script[turns] != 0, "The schedule needs another delivery or a close.");
    delivered = 0;
    pthread_t peer;
    if (pthread_create(&peer, NULL, deliver, NULL)) abort();
    while (!delivered)
        if (pthread_cond_wait(cv, lock)) abort();
    if (pthread_join(peer, NULL)) abort();
    return 0;
}
static inline int observed_broadcast(pthread_cond_t *cv) {
    require(held && cv == &pool.changed, "Notify on changed under the pool lock.");
    require(ready >= need && pool.ready == ready - need, "Notify only after claiming a full batch.");
    announced = 1;
    return pthread_cond_broadcast(cv);
}
static inline int observed_unlock(pthread_mutex_t *lock) {
    require(held && lock == &pool.lock, "Unlock the pool mutex you hold.");
    require(closed || ready >= need, "A wakeup alone does not settle the request.");
    require(pool.closed == closed, "Only the supplier closes delivery.");
    require(ready < need || announced, "Wake suppliers before unlocking a successful claim.");
    ready = pool.ready;
    held = 0;
    return pthread_mutex_unlock(lock);
}
int main(void) {
    if (scanf("%u%u%u%24s", &ready, &closed, &need, script) != 4 ||
        ready > 20 || closed > 1 || !need || need > 20) return 1;
    pool.ready = ready;
    pool.closed = closed;
    int ok = collect(&pool, need);
    require(entered && !held, "Return with the pool mutex released.");
    require(pool.ready == ready && pool.closed == closed, "State changed outside the lock.");
    printf("%d %u %u %u\n", ok, ready, closed, turns);
    return pthread_cond_destroy(&pool.changed) || pthread_mutex_destroy(&pool.lock);
}""",
        [('Wake with no change', '1 0 4 .21X', '1 0 0 3'),
         ('Close during a shortage', '1 0 4 .2X', '0 3 1 3'),
         ('Available immediately', '5 0 2 X', '1 3 0 0'),
         ('Last batch after close', '7 1 7 .', '1 0 1 0'),
         ('Already closed and short', '2 1 3 9', '0 2 1 0'),
         ('Zero delivery and overshoot', '0 0 10 0.58X', '1 3 0 4'),
         ('Repeated notifications', '0 0 1 ...X', '0 0 1 4')],
        ['On 1 0 4 .2X, what does the decoder know after each wake? Should any pages be missing if it fails?',
         'Wait only when two conditions hold together. After the wait loop, quantity decides whether to claim pages. Close alone cannot answer that question.'],
        'The wait predicate decides when you can stop waiting. A separate success condition decides whether you own a batch. '
        'The driver forces particular wakeups with real threads. Other schedules still need reasoning about the lock.',
        threads=True)


def _clone():
    return _task('C120.5', 'clone', 'Replace a snapshot without losing the old one', 22,
        'A dashboard owns its current snapshot. The producer lends it a new reading for one call. '
        'A failure after allocating the descriptor must leave the last good snapshot available.',
        """Write this function. The provided interface is already in scope.

```c
int replace(struct snapshot **dst, const struct snapshot *src);
```

The caller owns `*dst`, which can be null. The borrowed source and its samples remain valid through the call. If `src == *dst` return 1 without allocating or releasing anything. Otherwise create an independent deep copy, release the previous destination and return 1.

Call `claim` once for the new descriptor, then once for exactly `src->n` integers when nonempty. An empty snapshot has a null data pointer. On allocation failure release any new storage, preserve the old destination and return 0. Use `drop` on the data before its descriptor. It accepts null. Leave the source unchanged. Use only these allocation helpers.

Input gives mode (0 empty destination, 1 old snapshot holding 70 and 80, 2 self-assignment), allocation to fail (0, 1 or 2), then up to eight source integers. The driver prints success, allocation attempts, number of live blocks and the resulting values. It checks ownership and invalidates borrowed samples after the call.""",
        """#include <stdlib.h>
#include <string.h>
struct snapshot { unsigned n; int *data; };
void *claim(size_t bytes);
void drop(void *p);""",
        """int replace(struct snapshot **dst, const struct snapshot *src) {
    if (*dst == src) return 1;
    struct snapshot *copy = claim(sizeof *copy);
    if (!copy) return 0;
    copy->n = src->n;
    copy->data = NULL;
    if (copy->n) {
        size_t bytes = copy->n * sizeof *copy->data;
        copy->data = claim(bytes);
        if (!copy->data) {
            drop(copy);
            return 0;
        }
        memcpy(copy->data, src->data, bytes);
    }
    if (*dst) {
        drop((*dst)->data);
        drop(*dst);
    }
    *dst = copy;
    return 1;
}""",
        r"""
static unsigned fail, attempts, n;
static struct snapshot old, *fresh;
static int values[8], saved[8], old_data[8] = {70,80}, *copy;
static int old_live, old_items, fresh_live, fresh_items;

static void expect(int ok, const char *why) {
    if (!ok) { puts(why); exit(0); }
}
void *claim(size_t bytes) {
    ++attempts;
    expect(attempts <= 2 && bytes && bytes == (attempts == 1 ? sizeof *fresh : n*sizeof *copy),
           "Check allocation order and sizes.");
    if (attempts == fail) return NULL;
    void *p = calloc(1, bytes);
    if (!p) abort();
    if (attempts == 1) { fresh = p; fresh_live = 1; }
    else { copy = p; fresh_items = 1; }
    return p;
}
/* Quarantine released storage until validation. A double release or a borrowed
   pointer should give the learner a useful report, even on the error path. */
void drop(void *p) {
    if (!p) return;
    if (p == old_data && old_items) old_items = 0;
    else if (p == &old && old_live && !old_items) old_live = 0;
    else if (p == copy && fresh_items) fresh_items = 0;
    else if (p == fresh && fresh_live && !fresh_items) fresh_live = 0;
    else expect(0, "Release each owned block once, data first.");
}
int main(void) {
    unsigned mode;
    if (scanf("%u%u", &mode, &fail) != 2 || mode > 2 || fail > 2) return 1;
    while (n < 8 && scanf("%d", &values[n]) == 1) ++n;
    memcpy(saved, values, sizeof values);
    if (mode == 2) memcpy(old_data, values, sizeof values);
    old.n = mode == 2 ? n : 2;
    old.data = old.n ? old_data : NULL;
    old_live = mode != 0;
    old_items = old_live && old.n;
    struct snapshot borrowed = {n, n ? values : NULL};
    struct snapshot *dst = mode ? &old : NULL;
    int ok = replace(&dst, mode == 2 ? &old : &borrowed);
    expect(borrowed.n == n && borrowed.data == (n ? values : NULL) &&
           !memcmp(saved, values, sizeof saved), "The source changed.");
    memset(values, 0, sizeof values);
    if (mode == 2 || !ok) {
        unsigned count = mode == 2 ? n : 2;
        expect(dst == (mode ? &old : NULL) && old_live == !!mode &&
               old_items == (mode && count) && !fresh_live && !fresh_items,
               "The original owner must survive. Release unfinished copies.");
        expect(old.n == count && old.data == (count ? old_data : NULL),
               "The original descriptor changed.");
    } else {
        expect(!old_live && !old_items && fresh_live && fresh_items == !!n &&
               dst == fresh && dst->n == n && dst->data == (n ? copy : NULL),
               "The destination needs its own descriptor and storage. Retire the previous owner.");
    }
    printf("%d %u %d", ok, attempts, old_live + old_items + fresh_live + fresh_items);
    if (dst) for (unsigned j = 0; j < dst->n; ++j) printf(" %d", dst->data[j]);
    puts("");
    free(copy);
    free(fresh);
}""",
        [('Replace a populated snapshot', '1 0 14 0 -5', '1 2 2 14 0 -5'),
         ('Failure on the second allocation', '1 2 21 7', '0 2 2 70 80'),
         ('Descriptor shortage', '1 1 4', '0 1 2 70 80'),
         ('Copy an empty source', '1 2', '1 1 1'),
         ('Start from null', '0 0 44', '1 2 2 44'),
         ('No owner after failure', '0 2 4', '0 2 0'),
         ('Assign to itself', '2 1 1 3 5 7', '1 0 2 1 3 5 7'),
         ('Self-assignment with no samples', '2 0', '1 0 1')],
        ['Which allocations still have owners if the second claim fails? What if the old owner is the source?',
         'Treat the new snapshot as private until every claim succeeds. On failure unwind only the private resources.'],
        'Replacing the destination is a commit point. Earlier errors affect temporary resources only. '
        'After success, destroying the producer’s sample buffer cannot invalidate the independent copy.')


def _trial():
    return _task('C121.7', 'trial', 'Reject a fast answer with a bad checksum', 14,
        'A cache change looks fast. The two versions ran in pairs so that each pair saw similar machine load. '
        'One run was interrupted. Another may have skipped work. Which measurements belong in the comparison?',
        """Write this function. The provided interface is already in scope.

```c
int review(const struct run *runs, int n, unsigned expected, int *saving);
```

The caller supplies 1, 3, 5, 7 or 9 pairs. Times are microseconds from 0 through one billion. Both results in every pair must equal the independent checksum `expected`. A zero time cannot resolve the work. If any pair fails either test, return 0 and preserve `*saving`.

Otherwise return 1 and store the median of the paired differences `old_us - new_us`. A negative result means a slowdown. Keep every valid sample, including outliers. Leave the input unchanged.

Input gives the expected checksum, then groups of four numbers in field order. The driver prints success and the saving, initially 77. These measurements are supplied data. This check cannot establish a speedup on your hardware.""",
        """struct run { int old_us, new_us; unsigned old_sum, new_sum; };""",
        """int review(const struct run *runs, int n, unsigned expected, int *saving) {
    int differences[9];
    for (int i = 0; i < n; ++i) {
        struct run r = runs[i];
        if (!r.old_us || !r.new_us || r.old_sum != expected || r.new_sum != expected)
            return 0;
        int d = r.old_us - r.new_us;
        int j = i;
        while (j && differences[j - 1] > d) {
            differences[j] = differences[j - 1];
            --j;
        }
        differences[j] = d;
    }
    *saving = differences[n / 2];
    return 1;
}""",
        r"""
#include <string.h>
int main(void) {
    unsigned expected;
    struct run runs[9] = {0}, backup[9];
    if (scanf("%u", &expected) != 1) return 1;
    int n = 0;
    while (n < 9) {
        struct run *p = runs + n;
        int fields = scanf("%d%d%u%u", &p->old_us, &p->new_us, &p->old_sum, &p->new_sum);
        if (fields == EOF) break;
        if (fields != 4 || p->old_us < 0 || p->old_us > 1000000000 ||
            p->new_us < 0 || p->new_us > 1000000000) return 1;
        ++n;
    }
    if (!(n % 2)) return 1;
    memcpy(backup, runs, sizeof runs);
    int saving = 77;
    int ok = review(runs, n, expected, &saving);
    if (memcmp(backup, runs, sizeof runs)) puts("Keep the original pairs.");
    else printf("%d %d\n", ok, saving);
}""",
        [('Preserve pairing', '42 20 17 42 42 90 80 42 42 30 90 42 42', '1 3'),
         ('Fast but incomplete', '42 80 75 42 42 76 74 42 42 64 1 42 41', '0 77'),
         ('Both versions wrong', '19 900 12 18 18', '0 77'),
         ('Reference alone is wrong', '23 67 42 22 23', '0 77'),
         ('Below timer resolution', '8 4 0 8 8', '0 77'),
         ('Zero baseline', '0 0 10 0 0', '0 77'),
         ('No improvement', '0 35 35 0 0', '1 0'),
         ('Nine pairs, median first', '7 3 2 7 7 1 3 7 7 4 8 7 7 9 1 7 7 6 2 7 7 '
          '8 1 7 7 5 12 7 7 3 7 7 7 5 2 7 7', '1 1'),
         ('Keep the outlier', '1 1 9 1 1 1 3 1 1 1000000000 1 1 1 9 12 1 1 3 7 1 1', '1 -3')],
        ['For the first example the paired differences are 3, 10 and −60. Would subtracting the two separate medians give the same answer?',
         'Sort a local array of signed differences. Delay the output store until every pair passes validation.'],
        'Comparing within pairs preserves the experimental design. A robust summary still cannot rescue wrong results, '
        'biased run order or an unrepresentative workload. Repeat the test with the running order reversed.')


def _cancel():
    return _task('C123.5', 'cancel', 'Interrupt a reader waiting on an idle pipe', 22,
        'A producer may be asleep inside an input operation with no queue mutex held. '
        'Broadcasting a queue condition will not wake that read. A second pipe lets the controller '
        'make cancellation visible to the same waiting operation.',
        """Write this function. The provided interface is already in scope.

```c
enum result read_one(int input, int stop, unsigned char *out);
```

Use `poll` with an infinite timeout on both supplied pipes, requesting `POLLIN`. Retry an interrupted poll (`errno == EINTR`). Return `FAILED` on any other poll error.

A stop byte takes priority even when data or EOF is ready. Return `CANCELLED` without consuming either pipe. Otherwise call `read` once for one input byte. On success replace `*out` and return `BYTE`. Return `END` on EOF or `FAILED` on a read error. Preserve `*out` on all three non-byte returns. Leave both descriptors open.

A closed input writer can produce `POLLHUP` alongside unread bytes. Only a zero-byte read establishes EOF. The stop writer stays open. No other reader competes for these bytes.

Run with `word closed cancel fault`. A word of up to 16 letters fills the input pipe, or `-` leaves it empty. Flags 0/1 close the input writer and request cancellation. An empty open pipe requires cancellation. Fault 0 means none, 1 interrupts the first poll, 2 fails the poll and 3 fails the read. The driver prints status, resulting byte in decimal (initially 99), remaining data bytes and remaining stop bytes.""",
        """#include <errno.h>
#include <poll.h>
#include <unistd.h>
enum result { BYTE, END, CANCELLED, FAILED };
static inline int observed_poll(struct pollfd *p, nfds_t n, int timeout);
static inline ssize_t observed_read(int fd, void *dst, size_t n);
#define read observed_read
#define poll observed_poll""",
        """enum result read_one(int input, int stop, unsigned char *out) {
    struct pollfd fds[] = {{input, POLLIN, 0}, {stop, POLLIN, 0}};
    int ready;
    do {
        ready = poll(fds, 2, -1);
    } while (ready < 0 && errno == EINTR);
    if (ready < 0) return FAILED;
    if (fds[1].revents & POLLIN) return CANCELLED;
    unsigned char byte;
    ssize_t n = read(input, &byte, 1);
    if (n < 0) return FAILED;
    if (!n) return END;
    *out = byte;
    return BYTE;
}""",
        r"""
#undef poll
#undef read
#include <fcntl.h>
#include <stdlib.h>
#include <string.h>
static int feed[2], stop_pipe[2], fault, calls, reads;
static inline int observed_poll(struct pollfd *p, nfds_t n, int timeout) {
    if (n != 2 || timeout != -1 || !(p[0].events & POLLIN) || !(p[1].events & POLLIN) ||
        !((p[0].fd == feed[0] && p[1].fd == stop_pipe[0]) ||
          (p[1].fd == feed[0] && p[0].fd == stop_pipe[0]))) {
        puts("Wait for input and cancellation together.");
        exit(0);
    }
    if (++calls == 1 && (fault == 1 || fault == 2)) {
        errno = fault == 1 ? EINTR : EIO;
        return -1;
    }
    return poll(p, n, timeout);
}
static inline ssize_t observed_read(int fd, void *dst, size_t n) {
    if (++reads != 1 || fd != feed[0] || n != 1 || calls != (fault == 1 ? 2 : 1)) {
        puts("After polling, request only one input byte.");
        exit(0);
    }
    if (fault == 3) {
        errno = EIO;
        return -1;
    }
    return read(fd, dst, n);
}
static int remaining(int fd) {
    char buf[32];
    return (int)read(fd, buf, sizeof buf);
}
int main(void) {
    char word[17];
    unsigned closed, cancel;
    if (scanf("%16s%u%u%d", word, &closed, &cancel, &fault) != 4 ||
        closed > 1 || cancel > 1 || fault < 0 || fault > 3) return 1;
    size_t n = strcmp(word, "-") ? strlen(word) : 0;
    if (!n && !closed && !cancel) return 1;
    if (pipe(feed) || pipe(stop_pipe)) return 1;
    if (write(feed[1], word, n) != (ssize_t)n) return 1;
    if (closed) close(feed[1]);
    if (cancel && write(stop_pipe[1], "!", 1) != 1) return 1;
    if (fcntl(feed[0], F_SETFL, O_NONBLOCK) || fcntl(stop_pipe[0], F_SETFL, O_NONBLOCK))
        return 1;
    unsigned char out = 99;
    enum result result = read_one(feed[0], stop_pipe[0], &out);
    if (calls != (fault == 1 ? 2 : 1)) {
        puts("Poll once and retry only an interrupted poll.");
        return 0;
    }
    if (reads != (fault != 2 && !cancel)) {
        puts("Only read after checking poll errors and cancellation.");
        return 0;
    }
    if (!closed) close(feed[1]);
    close(stop_pipe[1]);
    printf("%s %u %d %d\n", result == BYTE ? "BYTE" : result == CANCELLED ? "CANCELLED" :
           result == END ? "END" : result == FAILED ? "FAILED" : "UNKNOWN",
           (unsigned)out, remaining(feed[0]), remaining(stop_pipe[0]));
    close(feed[0]);
    close(stop_pipe[0]);
}""",
        [('Shutdown with data ready', 'ABC 0 1 0', 'CANCELLED 99 3 1'),
         ('Idle producer', '- 0 1 0', 'CANCELLED 99 0 1'),
         ('Data before hangup', 'XY 1 0 0', 'BYTE 88 1 0'),
         ('Empty at EOF', '- 1 0 0', 'END 99 0 0'),
         ('Cancel at EOF', '- 1 1 0', 'CANCELLED 99 0 1'),
         ('Interrupted before delivery', 'A 0 0 1', 'BYTE 65 0 0'),
         ('Interrupted before shutdown', 'ABC 1 1 1', 'CANCELLED 99 3 1'),
         ('Permanent poll failure', 'DATA 0 0 2', 'FAILED 99 4 0'),
         ('Read error after readiness', 'DATA 0 0 3', 'FAILED 99 4 0')],
        ['What happens if both descriptors report readiness? Which actions would consume a byte you cannot put back?',
         'A pollfd has fd, events and revents fields. Populate two entries, check the poll result, inspect stop.revents first and then use read to distinguish data from EOF.'],
        'A thread waiting for queue space and one waiting for external input need distinct wakeup mechanisms. '
        'This test covers descriptor priority and pending bytes. The independent build supplies the pipe reader and tests the two worker loops together.')
