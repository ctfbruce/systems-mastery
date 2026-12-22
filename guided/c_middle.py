"""Hands-on C109–C116. A shared scaffold keeps each edit and its worked example in sync."""
from textwrap import dedent, indent


def _step(skill, title, explain, prompt, scaffold, start, answer, hints, takeaway,
          checks, driver, *, support='', **extras):
    """Replace the single @ in a C fragment. Keep the driver out of the editing area."""
    if scaffold.count('@') != 1:
        raise ValueError(title)
    code = dedent(scaffold).strip() + '\n'
    driver = indent(dedent(driver).strip(), '    ')
    return dict(skill=skill, title=title, explain=explain, prompt=prompt,
                starter=code.replace('@', start), solution=code.replace('@', answer),
                hints=list(hints), takeaway=takeaway, cases=checks,
                harness='#include <stdio.h>\n' + dedent(support) + 'int main(void) {\n' + driver + '\n}\n',
                **extras)


_ALIGN = _step(
    'C109.2', 'Find the next landing spot',
    'A driver has written one byte of a header. Its next field needs a four-byte boundary. '
    'On a suitably aligned base, offsets 0, 4 and 8 work. Offset 1 needs three more bytes. '
    'In C17, `_Alignof(T)` tells you the alignment a type needs.',
    'Complete `padding`. The alignment is positive. At a boundary, add zero bytes. '
    'Otherwise, fill the gap to the next boundary.',
    """
    unsigned padding(unsigned offset, unsigned alignment) {
        unsigned used = offset % alignment;
        return used == 0 ? 0 : @;
    }
    """, 'used', 'alignment - used',
    ('The remainder tells you how far you have travelled since the last boundary.',
     'At offset 5 with alignment 8, you need 8 minus 5 bytes.'),
    'A boundary check is safe arithmetic. Casting an address to a wider pointer does nothing to align it.',
    [('One byte of header', '1 4', '3'), ('Already aligned', '8 4', '0'),
     ('Last byte before a boundary', '15 8', '1'), ('Byte alignment', '5 1', '0'),
     ('Second block', '10 8', '6')],
    r"""
    unsigned offset, alignment;
    if (scanf("%u%u", &offset, &alignment) == 2 && alignment)
        printf("%u\n", padding(offset, alignment));
    """)

_COPY = _step(
    'C109.3', 'Recover a saved counter',
    'A driver saved a native 16-bit counter one byte into a scratch buffer. '
    '`memcpy(destination, source, count)` copies bytes. The destination integer already has suitable alignment.',
    'Fix the count in the second copy so every bit comes back. Use `sizeof` on the destination.',
    """
    #include <stdint.h>
    #include <string.h>
    uint16_t recover(uint16_t sample) {
        unsigned char scratch[1 + sizeof sample];
        uint16_t copy = 0;
        memcpy(scratch + 1, &sample, sizeof sample);
        memcpy(&copy, scratch + 1, @);
        return copy;
    }
    """, '1', 'sizeof copy',
    ('Try an input with both bytes set. Which byte survives the starter?',
     'The expression `sizeof copy` counts bytes in the integer, excluding the extra byte in scratch.'),
    'A round trip on one host preserves its own byte order. A record from another machine needs an explicit format.',
    [('Both bytes set', '4660', '4660'), ('Top bit', '32768', '32768'),
     ('All ones', '65535', '65535'), ('Zero', '0', '0')],
    r"""
    unsigned x;
    if (scanf("%u", &x) == 1) printf("%u\n", (unsigned)recover((uint16_t)x));
    """)

_DECODE = _step(
    'C109.4', 'Decode a device reading',
    'A three-byte trace record holds a CPU number followed by a low and a high byte. '
    'The format is little-endian. Each unit in the high byte is worth 256 units in the reading.',
    'Return the reading from `record[1]` and `record[2]`. For CPU 7 and bytes 2, 1 the reading is 258.',
    """
    unsigned reading(const unsigned char *record) {
        return record[1] + @;
    }
    """, 'record[2]', '256u * record[2]',
    ('The CPU number labels the reading. Leave it out of the arithmetic.',
     'Multiply the high byte at index 2 by `256u` before adding.'),
    'Byte indexing handles the odd offset and the device’s agreed byte order without assuming a C structure layout.',
    [('First carry', '7 2 1', '258'), ('Ignore the CPU', '255 4 0', '4'),
     ('High bit', '0 0 128', '32768'), ('Both bytes full', '1 255 255', '65535')],
    r"""
    unsigned char b[3];
    if (scanf("%hhu%hhu%hhu", b, b+1, b+2) == 3) printf("%u\n", reading(b));
    """)

_SLIDE = _step(
    'C109.5', 'Close the gap',
    'After a reader consumes the first two bytes of `ABCDE`, the next reader expects `CDE` at the front. '
    'Those ranges overlap. `memmove` handles overlapping copies in either direction.',
    'Replace the zero with the number of bytes that survive. The caller guarantees `drop <= n`.',
    """
    #include <string.h>
    size_t consume(char *buf, size_t n, size_t drop) {
        memmove(buf, buf + drop, @);
        return n - drop;
    }
    """, '0', 'n - drop',
    ('The input gives the number to drop and then the contents.',
     'The count to move and the new live length are equal.'),
    'Moving bytes and tracking their live length are two separate jobs. Bytes beyond that length may still be present.',
    [('Overlap', '2 ABCDE', '3 CDE'), ('No change', '0 ABC', '3 ABC'),
     ('All consumed', '3 ABC', '0'), ('Last byte survives', '4 abcde', '1 e')],
    r"""
    char buf[32];
    size_t drop;
    if (scanf("%zu%31s", &drop, buf) == 2 && drop <= strlen(buf)) {
        size_t n = consume(buf, strlen(buf), drop);
        printf("%zu %.*s\n", n, (int)n, buf);
    }
    """)

_POP_TRACE = _step(
    'C109.5', 'Read a trace buffer',
    'The kernel trace reader in this model may get one complete record plus part of the next. '
    'Each record still holds `cpu, low, high`. Look at `5 3 1 9` and predict which byte should survive.',
    'Take one record. With fewer than three bytes, leave everything unchanged and return `n`. '
    'Otherwise write the little-endian reading to `*out`, slide all remaining bytes down, and return the new length. '
    'The check prints the reading, initially 77, then the length and live bytes.',
    """
    #include <string.h>
    size_t take(unsigned char *buf, size_t n, unsigned *out) {
        @
    }
    """, '/* Decode before moving. */\n    (void)buf;\n    (void)out;\n    return n;',
    'if (n < 3) return n;\n    *out = buf[1] + 256u * buf[2];\n'
    '    memmove(buf, buf + 3, n - 3);\n    return n - 3;',
    ('Guard the short case before reading any fields. Compute the reading while its bytes are still at the front.',
     'Use `memmove(buf, buf + 3, n - 3)`. Even a one-byte fragment must survive.'),
    'You made a stream parser with a precise point of commitment. A fragment can wait safely for the next input.',
    [('One spare byte', '5 3 1 9', '259 1 9'), ('Incomplete', '5 9', '77 2 5 9'),
     ('Empty', '', '77 0'), ('Exact record', '8 0 128', '32768 0'),
     ('Overlapping shift', '9 1 2 4 5 6 7 8', '513 5 4 5 6 7 8')],
    r"""
    unsigned char b[32];
    unsigned out = 77;
    size_t n = 0;
    while (n < sizeof b && scanf("%hhu", &b[n]) == 1) ++n;
    n = take(b, n, &out);
    printf("%u %zu", out, n);
    for (size_t i = 0; i < n && i < sizeof b; ++i) printf(" %u", (unsigned)b[i]);
    puts("");
    """)

_SLOTS = _step(
    'C110.1', 'Put units in the names',
    'A logging queue stores four-byte events. If six bytes are free, how many whole events can you promise? '
    'Names ending in `_bytes` help you spot a missing conversion.',
    'Convert the available bytes into a count of complete four-byte events. '
    'The input is capacity followed by usage, both in bytes. Usage never exceeds capacity.',
    """
    unsigned free_events(unsigned capacity_bytes, unsigned used_bytes) {
        unsigned free_bytes = capacity_bytes - used_bytes;
        return @;
    }
    """, 'free_bytes', 'free_bytes / 4u',
    ('A fraction of an event cannot be admitted.', 'Unsigned integer division by `4u` drops the remainder.'),
    'A function that promises a count of events should perform its byte conversion exactly once.',
    [('Room for one', '10 4', '1'), ('Only a fragment', '11 8', '0'),
     ('All busy', '16 16', '0'), ('Exactly two', '8 0', '2')],
    r"""
    unsigned cap, used;
    if (scanf("%u%u", &cap, &used) == 2) printf("%u\n", free_events(cap, used));
    """)

_CAN_FIT = _step(
    'C110.2', 'Ask before changing anything',
    'The logging queue needs a decision it can test without writing an event. '
    'Subtracting usage from a valid capacity gives the remaining budget even when the capacity is very large.',
    'Return 1 when the requested byte count fits, including an exact fit. Otherwise return 0. '
    'Input is capacity, usage and request, with `used <= cap`. Avoid adding to `used`.',
    """
    int fits(unsigned cap, unsigned used, unsigned request) {
        return @;
    }
    """, 'request < cap - used', 'request <= cap - used',
    ('What should happen when the request equals all remaining space?',
     'Compare `request` to `cap - used` using `<=`.'),
    'The same side-effect-free decision can guide a dry run, an actual write or a test.',
    [('Exact fit', '16 12 4', '1'), ('One extra byte', '16 12 5', '0'),
     ('Nothing requested', '3 3 0', '1'), ('Large request', '10 9 4294967295', '0'),
     ('Room left over', '40 8 4', '1')],
    r"""
    unsigned cap, used, request;
    if (scanf("%u%u%u", &cap, &used, &request) == 3)
        printf("%d\n", fits(cap, used, request));
    """)

_GUARD = _step(
    'C110.3', 'Report the first problem',
    'A guard clause returns immediately when one requirement fails. A short frame can also carry a bad kind. '
    'The driver needs to know which problem to fix first.',
    'Return `"short"` for fewer than four bytes, even when the kind is wrong. '
    'Then accept kinds 1 and 2 as `"ok"`. All other kinds give `"kind"`. Reorder the guards.',
    """
    const char *inspect(unsigned bytes, unsigned kind) {
        @
        return "ok";
    }
    """,
    'if (kind != 1 && kind != 2) return "kind";\n    if (bytes < 4) return "short";',
    'if (bytes < 4) return "short";\n    if (kind != 1 && kind != 2) return "kind";',
    ('Trace input `2 9`. The first guard that fires wins.',
     'Move the size check above the kind check.'),
    'The order of guards documents which failure takes priority when two rules fail together.',
    [('Two defects', '2 9', 'short'), ('Complete but unknown', '4 7', 'kind'),
     ('First kind', '4 1', 'ok'), ('Second kind', '8 2', 'ok'), ('Short only', '3 1', 'short')],
    r"""
    unsigned bytes, kind;
    if (scanf("%u%u", &bytes, &kind) == 2) puts(inspect(bytes, kind));
    """)

_OFFER_CODE = """enum result { OK, SHORT, BAD_KIND, FULL };

enum result offer(unsigned *slots, unsigned bytes, unsigned kind) {
    if (bytes < 4) return SHORT;
    if (kind != 1 && kind != 2) return BAD_KIND;
    if (*slots == 0) return FULL;
    --*slots;
    return OK;
}
"""

_RESERVE = _step(
    'C110.4', 'Make room for a retry',
    'An `enum` gives each result a name. A producer can try again after a full queue drains. '
    'An unknown event kind needs a different repair.',
    'Fix `offer` so a valid event with no free slots returns `FULL`. '
    'Only a successful offer spends one slot. Input gives slots, bytes and kind.',
    _OFFER_CODE.replace('    if (*slots == 0) return FULL;', '    @'),
    'if (*slots == 0) return OK;', 'if (*slots == 0) return FULL;',
    ('The checker reports both the result name and the remaining slots.',
     'The two guards for bad events still take priority. Replace the result of the third guard.'),
    'Named outcomes tell the producer what it can do next. The unchanged slot count confirms a refusal was harmless.',
    [('Retry later', '0 4 1', 'FULL 0'), ('Last place', '1 4 2', 'OK 0'),
     ('Bad input first', '0 1 9', 'SHORT 0'), ('Bad kind', '2 4 0', 'BAD_KIND 2'),
     ('Plenty of places', '6 8 2', 'OK 5')],
    r"""
    unsigned slots, bytes, kind;
    const char *names[] = {"OK", "SHORT", "BAD_KIND", "FULL"};
    if (scanf("%u%u%u", &slots, &bytes, &kind) == 3) {
        enum result r = offer(&slots, bytes, kind);
        printf("%s %u\n", names[r], slots);
    }
    """)

_BATCH = _step(
    'C110.7', 'Admit a burst',
    'A batch arrives as a list of event descriptions. A bad packet in the middle must leave the slot available '
    'for the next good one. You already have one function that knows the whole rule.',
    'Call `offer` once for each entry in order. Save its result in `results[i]` and return the number accepted. '
    'Input starts with free slots, then pairs of byte count and kind. Output starts with accepted and remaining slots.',
    _OFFER_CODE + """
struct event { unsigned bytes, kind; };

unsigned batch(unsigned *slots, const struct event *events,
               unsigned n, enum result *results) {
    unsigned accepted = 0;
    @
    return accepted;
}
""", '(void)slots;\n    (void)events;\n    for (unsigned i = 0; i < n; ++i) results[i] = FULL;',
    'for (unsigned i = 0; i < n; ++i) {\n'
    '        results[i] = offer(slots, events[i].bytes, events[i].kind);\n'
    '        if (results[i] == OK) ++accepted;\n    }',
    ('The `slots` argument already points to the shared counter. Pass it through unchanged.',
     'Store the result of the call, then compare that saved value to `OK`. Calling twice would spend two slots.'),
    'One policy serves both the single-event and batch paths. A change to error priority now has one home.',
    [('Bad between good', '2 4 1 1 8 4 2', '2 0 OK SHORT OK'),
     ('Burst too large', '1 4 2 4 1 6 0', '1 0 OK FULL BAD_KIND'),
     ('No arrivals', '5', '0 5'), ('Out of space', '0 3 2 4 1', '0 0 SHORT FULL'),
     ('One spare', '3 8 2 4 1', '2 1 OK OK')],
    r"""
    unsigned slots, n = 0;
    struct event event[16];
    enum result results[16] = {0};
    const char *names[] = {"OK", "SHORT", "BAD_KIND", "FULL"};
    if (scanf("%u", &slots) != 1) return 0;
    while (n < 16 && scanf("%u%u", &event[n].bytes, &event[n].kind) == 2) ++n;
    unsigned accepted = batch(&slots, event, n, results);
    printf("%u %u", accepted, slots);
    for (unsigned i = 0; i < n; ++i) printf(" %s", names[results[i]]);
    puts("");
    """)

_HEADER = {'meter.h': '#ifndef METER_H\n#define METER_H\n#define CHANNELS 4u\n#endif\n'}

_INCLUDE = _step(
    'C111.1', 'Follow a header into the build',
    'A sound device exposes four channels per bank. The shared file `meter.h` defines `CHANNELS` as `4u`. '
    'Before the compiler checks the arithmetic, the preprocessor reads the header and expands that name.',
    'The meter still assumes two channels. Use `CHANNELS` from the header to calculate the total for a given number of banks.',
    """
    #include "meter.h"
    unsigned channel_count(unsigned banks) {
        return banks * @;
    }
    """, '2u', 'CHANNELS',
    ('Read the supplied header. Which name would still be correct after a hardware revision?',
     'A macro defined with a value can stand where a number goes. It needs no parentheses after its name.'),
    'Every source file that uses a changed header needs rebuilding. The lecture lets you inspect the generated dependencies.',
    [('Single bank', '1', '4'), ('Three banks', '3', '12'), ('No hardware', '0', '0')],
    r"""
    unsigned banks;
    if (scanf("%u", &banks) == 1) printf("%u\n", channel_count(banks));
    """, files=_HEADER)

_PERSIST = _step(
    'C111.5', 'Remember the last ticket',
    'One interrupt can deliver several samples. This single-threaded model calls `ticket` once per sample. '
    'A local variable normally starts afresh on each call. A block-scope `static` object keeps its value between calls.',
    'Change the declaration so successive calls return 1, 2, 3 and so on. The number in the input is the number of calls.',
    """
    unsigned ticket(void) {
        @ next = 0;
        return ++next;
    }
    """, 'unsigned', 'static unsigned',
    ('Trace the declaration the second time the function runs.',
     'Put `static` immediately before `unsigned`. The initializer then runs only once.'),
    'The name stays local to the function. Its value lasts for this process. Each check starts a fresh process.',
    [('One interrupt, three samples', '3', '1 2 3'), ('Singleton', '1', '1'),
     ('Five calls', '5', '1 2 3 4 5')],
    r"""
    unsigned n;
    if (scanf("%u", &n) != 1 || n > 32) return 0;
    for (unsigned i = 0; i < n; ++i) printf("%u ", ticket());
    puts("");
    """)

_FRAME = _step(
    'C111.7', 'Go up one stack frame',
    'At a breakpoint in `index_of`, the argument display reads `bank = 3, channel = 1`. '
    'Move up one frame to `locate` and you see `bank = 1, channel = 3`. The expected index is 7.',
    'Repair the caller so bank and channel reach the right parameters. There are four channels per bank, starting at zero.',
    """
    #include "meter.h"
    static unsigned index_of(unsigned bank, unsigned channel) {
        return bank * CHANNELS + channel;
    }
    unsigned locate(unsigned bank, unsigned channel) {
        return index_of(@);
    }
    """, 'channel, bank', 'bank, channel',
    ('The formula inside `index_of` is correct for its declared parameter order.',
     'Match the call order to the declaration. Both arguments have the same type, so either order compiles.'),
    'A value can already be wrong when a function starts. Comparing the caller and callee explains how it got there.',
    [('Stopped call', '1 3', '7'), ('First bank', '0 2', '2'),
     ('Channel zero', '3 0', '12'), ('Same numbers', '2 2', '10')],
    r"""
    unsigned bank, channel;
    if (scanf("%u%u", &bank, &channel) == 2) printf("%u\n", locate(bank, channel));
    """, files=_HEADER)

_WATCH = _step(
    'C111.8', 'Catch the first wrong store',
    'A watchpoint records changes to a memory location. For channel 4 it reported `*out` moving from 91 to 4 '
    'before the function returned failure. Which statement could have caused that?',
    'Validate the channel before changing `*out`. Valid channels are 0 through 3. '
    'The input is channel and previous value. The check prints success and the final value.',
    """
    #include "meter.h"
    int select_channel(unsigned channel, unsigned *out) {
        @
        return 1;
    }
    """, '*out = channel;\n    if (channel >= CHANNELS) return 0;',
    'if (channel >= CHANNELS) return 0;\n    *out = channel;',
    ('The failure path must be able to return before touching the destination.',
     'Move the assignment below the guard. Keep the comparison inclusive at `CHANNELS`.'),
    'A guard before the first store protects a caller’s previous selection. In the lecture you can reproduce a watchpoint in GDB.',
    [('Watchpoint fires', '4 91', '0 91'), ('Another old value', '99 7', '0 7'),
     ('Highest valid', '3 8', '1 3'), ('First channel', '0 8', '1 0')],
    r"""
    unsigned channel, out;
    if (scanf("%u%u", &channel, &out) == 2) {
        int ok = select_channel(channel, &out);
        printf("%d %u\n", ok, out);
    }
    """, files=_HEADER)

_METER = _step(
    'C111.5', 'Repair the sample meter',
    'This single-threaded test driver calls `sample` for each bank and channel pair. '
    'A bad selection must preserve the last valid index and the number of accepted samples.',
    'Return the running accepted count on every call. For channels below `CHANNELS`, update `*out` using '
    '`index_of` and increment the count. Start at zero. The check prints count and index after each pair. '
    'The initial index is 91 and the banks are 0 through 9.',
    """
    #include "meter.h"
    static unsigned index_of(unsigned bank, unsigned channel) {
        return bank * CHANNELS + channel;
    }
    unsigned sample(unsigned bank, unsigned channel, unsigned *out) {
        @
    }
    """,
    'unsigned accepted = 0;\n    *out = index_of(bank, channel);\n'
    '    if (channel < CHANNELS) ++accepted;\n    return accepted;',
    'static unsigned accepted = 0;\n    if (channel >= CHANNELS) return accepted;\n'
    '    *out = index_of(bank, channel);\n    return ++accepted;',
    ('Try two valid calls first. Which declaration forgets what the first call did?',
     'Use a `static` counter. Return it unchanged for an invalid channel before calling the private helper.'),
    'You repaired two independent defects. A private helper computes one index, while a persistent counter records past arrivals.',
    [('Two samples', '1 3 2 1', '1 7\n2 9'),
     ('Failure between samples', '1 2 3 4 0 0', '1 6\n1 6\n2 0'),
     ('First call fails', '5 9 2 0', '0 91\n1 8'),
     ('Same sample again', '0 1 0 1 0 1', '1 1\n2 1\n3 1')],
    r"""
    unsigned bank, channel, index = 91;
    while (scanf("%u%u", &bank, &channel) == 2) {
        unsigned count = sample(bank, channel, &index);
        printf("%u %u\n", count, index);
    }
    """, files=_HEADER)

_ROW = _step(
    'C112.1', 'Catch the quiet failure',
    'A byte allocator reports whether it accepted a request and how much space is now used. '
    'A rejected request can look fine until you notice the usage changed. A test row needs both observations.',
    'Return 1 if either field differs. Each row gives expected success, expected usage, observed success and observed usage.',
    """
    struct outcome { int ok; unsigned used; };
    int failed(struct outcome expected, struct outcome observed) {
        return @;
    }
    """, 'expected.ok != observed.ok',
    'expected.ok != observed.ok || expected.used != observed.used',
    ('Look at the last two numbers in `0 7 0 8`. Which comparison misses the problem?',
     'Combine two inequality checks using logical OR, written `||`.'),
    'Recording both the decision and its effect catches a refusal that consumes space.',
    [('Quiet mutation', '0 7 0 8', '1'), ('Wrong decision', '0 7 1 7', '1'),
     ('Both agree', '1 4 1 4', '0'), ('Both differ', '1 2 0 1', '1')],
    r"""
    struct outcome a, b;
    if (scanf("%d%u%d%u", &a.ok, &a.used, &b.ok, &b.used) == 4) printf("%d\n", failed(a, b));
    """)

_PROBE = _step(
    'C112.2', 'Stand on both sides of the edge',
    'For a pool with 8 bytes and 5 in use, requests of 3 and 4 belong to different outcomes. '
    'Trying both will expose a strict comparison where equality should work.',
    'Fill the two test inputs with the largest fitting request and the smallest request that fails. '
    'Usage never exceeds capacity, which is at most 64.',
    """
    void probes(unsigned capacity, unsigned used, unsigned tests[2]) {
        tests[0] = capacity - used;
        tests[1] = @;
    }
    """, 'capacity + 1', 'tests[0] + 1',
    ('The boundary moves as the pool fills.', 'Add one to the first request, even when it is zero.'),
    'A full pool still admits a request for zero bytes under this contract. It is a useful edge case.',
    [('Partly occupied', '8 5', '3 4'), ('Already full', '4 4', '0 1'),
     ('Empty pool', '6 0', '6 7'), ('Zero capacity', '0 0', '0 1')],
    r"""
    unsigned cap, used, requests[2] = {0};
    if (scanf("%u%u", &cap, &used) == 2) {
        probes(cap, used, requests);
        printf("%u %u\n", requests[0], requests[1]);
    }
    """)

_ORACLE = _step(
    'C112.3', 'Build a slow referee',
    'A test oracle computes an independent answer. Simulate taking one byte at a time, so a mistake in the fast '
    'capacity formula has less chance of appearing twice. Reservations are all or nothing.',
    'Make `reference` return the final usage. When the request cannot finish, the pool must end with its original usage. '
    'Inputs are capacity, usage and request. Each is at most 64 and usage is valid.',
    """
    unsigned reference(unsigned cap, unsigned used, unsigned request) {
        unsigned trial = used;
        for (unsigned i = 0; i < request; ++i) {
            if (trial == cap) return @;
            ++trial;
        }
        return trial;
    }
    """, 'trial', 'used',
    ('Try `8 5 4` one byte at a time. Which value still holds the initial 5?',
     'Return `used` in the guard. Return `trial` only when the entire loop finishes.'),
    'A local trial value lets you abandon partial work without rolling it back byte by byte.',
    [('Runs out partway', '8 5 4', '5'), ('Exactly full', '8 5 3', '8'),
     ('Already full', '7 7 1', '7'), ('Zero request', '3 2 0', '2'),
     ('Empty pool', '9 0 2', '2')],
    r"""
    unsigned cap, used, req;
    if (scanf("%u%u%u", &cap, &used, &req) == 3) printf("%u\n", reference(cap, used, req));
    """)

_PROPERTY = _step(
    'C112.5', 'Turn a promise into a property',
    'A property describes what must hold across many inputs. Here the decision is given. '
    'Acceptance must consume exactly the requested bytes and refusal must leave usage unchanged.',
    'Check whether the transition is consistent with the reported decision. Return 1 for a consistent effect, '
    '0 for a violation. Inputs are usage before, request, success flag and usage after. All counts are at most 64.',
    """
    int consistent(unsigned before, unsigned request, int ok, unsigned after) {
        if (ok) return after == before + request;
        return @;
    }
    """, '1', 'after == before',
    ('Try `4 9 0 5`. Does the reported refusal explain a one-byte increase?',
     'Compare the new and old usage for equality when the flag is zero.'),
    'The property checks the effect of the decision. A separate oracle is still needed to catch an allocator that refuses every request.',
    [('Refusal leaks', '4 9 0 5', '0'), ('Clean refusal', '4 9 0 4', '1'),
     ('Accepted', '3 4 1 7', '1'), ('Lost update', '3 4 1 3', '0'),
     ('Zero request', '0 0 1 0', '1')],
    r"""
    unsigned before, request, after;
    int ok;
    if (scanf("%u%u%d%u", &before, &request, &ok, &after) == 4)
        printf("%d\n", consistent(before, request, ok, after));
    """)

_MUTANTS = _step(
    'C112.8', 'Test the tests',
    'Four versions of a tiny allocator are in the test lab. One is correct. The others reject exact fits, '
    'lose an accepted update or change the usage on failure. Which request first exposes each defect?',
    'Call `reserve` for requests from 0 through `cap + 1` in order. Each call is a fresh trial from `used`. '
    'Return the first request with wrong status or usage, or -1 if all pass. '
    'Inputs are capacity up to 64, valid usage and the version selected by the driver.',
    """
    struct outcome { int ok; unsigned used; };
    struct outcome reserve(unsigned cap, unsigned used, unsigned request);

    int expose(unsigned cap, unsigned used) {
        @
        return -1;
    }
    """,
    'struct outcome first = reserve(cap, used, 0);\n    if (!first.ok) return 0;',
    'for (unsigned i = 0; i <= cap + 1; ++i) {\n'
    '        struct outcome got = reserve(cap, used, i);\n'
    '        int fits = i <= cap - used;\n'
    '        unsigned expected = fits ? used + i : used;\n'
    '        if (got.ok != fits || got.used != expected) return (int)i;\n    }',
    ('The last trial needs to exceed even a completely empty pool. A loop with `i <= cap + 1` gets there.',
     'Compute `fits = i <= cap - used`. Compare the observed flag and the usage expected from that decision.'),
    'You now have a small, reproducible counterexample for each faulty version and a clean result for a correct one.',
    [('Strict comparison', '8 5 1', '3'), ('Lost update', '8 0 2', '1'),
     ('Mutation on refusal', '4 0 3', '5'), ('Correct', '7 1 0', '-1'),
     ('Zero reveals the fault', '6 6 1', '0'), ('No room to expose a lost update', '4 4 2', '-1'),
     ('Refused right away', '0 0 3', '1')],
    r"""
    unsigned cap, used;
    if (scanf("%u%u%u", &cap, &used, &version) == 3 && cap <= 64 && used <= cap)
        printf("%d\n", expose(cap, used));
    """,
    support="""
    static unsigned version;

    struct outcome reserve(unsigned cap, unsigned used, unsigned request) {
        int ok = used + request <= cap;
        if (version == 1 && used + request == cap) ok = 0;
        if (ok && version != 2) used += request;
        if (!ok && version == 3) ++used;
        return (struct outcome){ok, used};
    }
    """)

_TRIM = _step(
    'C113.3', 'Keep the last digit',
    'A driver setting arrives as a line of text. `fgets` keeps a newline when it fits. '
    'The final line in a file might end immediately after the last digit. '
    '`strcspn(s, "\\n")` counts the bytes up to the first newline or the string terminator.',
    'Replace the length calculation with the number of bytes before any newline. '
    'Preserve the final digit even if the file ends there.',
    r"""
    #include <string.h>
    void trim(char *s) {
        size_t end = @;
        s[end] = '\0';
    }
    """, 'strlen(s) ? strlen(s) - 1 : 0', r'strcspn(s, "\n")',
    ('A line read by `fgets` may contain digits alone. What happens when you subtract one?',
     'Use `strcspn(s, "\\n")`. If there is no newline, writing a zero at this position is harmless.'),
    'The same expression handles both endings and a blank line. The driver prints the result between brackets.',
    [('No final newline', '250', '[250]'), ('Regular line', '250\n', '[250]'),
     ('Blank line', '\n', '[]'), ('Zero', '0', '[0]')],
    r"""
    char s[32];
    if (fgets(s, sizeof s, stdin)) {
        trim(s);
        printf("[%s]\n", s);
    }
    """)

_COMPLETE = _step(
    'C113.4', 'Ask where conversion stopped',
    '`strtoul(s, &end, 10)` reads a base-ten number and stores the stopping position in `end`. '
    'It accepts a numeric prefix of `12ms`. The driver only accepts digits.',
    'Return 1 only if the entire string consists of one or more decimal digits. '
    'The first-character guard already rejects empty input, spaces and signs. Ignore range for this step.',
    r"""
    #include <stdlib.h>
    int decimal(const char *s) {
        if (*s < '0' || *s > '9') return 0;
        char *end;
        strtoul(s, &end, 10);
        return @;
    }
    """, 'end != s', r"*end == '\0'",
    ('The end pointer can advance even when junk follows a valid number.',
     'Dereference `end`. A complete conversion stops at the terminating zero.'),
    'The end pointer answers how much of a string was consumed. A second check can decide whether the value is useful.',
    [('Unexpected suffix', '12ms', '0'), ('Leading zeroes', '007', '1'), ('No digits', '', '0'),
     ('No sign allowed', '-3', '0'), ('Embedded gap', '2 5', '0'), ('Zero', '0', '1')],
    r"""
    char s[64] = {0};
    fgets(s, sizeof s, stdin);
    printf("%d\n", decimal(s));
    """)

_PARSE = _step(
    'C113.4', 'Narrow only after checking',
    'The device stores a delay from 0 through 255. Converting 256 straight to an eight-bit value wraps it to zero. '
    '`strtoul` reports an out-of-range conversion through `errno`. Clear it before calling.',
    'The input here is a nonempty decimal string. Return 0 without writing if conversion overflowed '
    'or the result exceeds 255. Otherwise write the delay and return 1. The previous delay is 42.',
    """
    #include <errno.h>
    #include <stdlib.h>
    int delay(const char *s, unsigned char *out) {
        errno = 0;
        unsigned long value = strtoul(s, NULL, 10);
        if (@) return 0;
        *out = (unsigned char)value;
        return 1;
    }
    """, 'errno == ERANGE', 'errno == ERANGE || value > 255',
    ('A number can fit in `unsigned long` and still be too large for the device.',
     'Combine the existing overflow check with `value > 255` using `||`.'),
    'Machine conversion limits and a device’s allowed range are separate checks. Both belong before the narrowing cast.',
    [('One too high', '256', '0 42'), ('Maximum', '255', '1 255'),
     ('Far too large', '9999999999999999999999999999999', '0 42'), ('Zero', '0', '1 0'),
     ('Decimal with padding', '009', '1 9')],
    r"""
    char s[64];
    unsigned char value = 42;
    if (scanf("%63s", s) == 1) {
        int ok = delay(s, &value);
        printf("%d %u\n", ok, (unsigned)value);
    }
    """)

_LINE_CODE = r"""#include <stdio.h>
#include <string.h>

int line(char s[8]) {
    if (!fgets(s, 8, stdin)) return 0;
    size_t n = strcspn(s, "\n");
    if (n > 6) {
        int c;
        while ((c = getchar()) != '\n' && c != EOF) { }
        return -1;
    }
    s[n] = '\0';
    return 1;
}
"""

_DRAIN = _step(
    'C113.3', 'Recover the next line',
    'We accept up to six text characters. An eight-byte buffer has room for six characters, a newline and a terminator. '
    'Seven characters before a newline prove the line is too long. The rest of that line is still waiting in the stream.',
    'When a line is too long, consume the rest of it, including its newline, or stop at `EOF`. '
    'Report one rejection per long line. Inputs are plain text and reads succeed until the end of input.',
    _LINE_CODE.replace(r"while ((c = getchar()) != '\n' && c != EOF) { }", '@'),
    'c = getchar();\n        (void)c;', r"while ((c = getchar()) != '\n' && c != EOF) { }",
    ('The starter skips one byte after the seven-byte prefix. Try a line of ten characters.',
     'Store each `getchar()` result in an `int`. Keep going while it differs from both the newline and `EOF`.'),
    'Draining through the delimiter restores the next call’s starting point. This prevents a rejected suffix becoming a new setting.',
    [('Long then valid', '1234567890\n7\n', 'long\n[7]'), ('Exact limit', '123456\n', '[123456]'),
     ('No newline', '123456', '[123456]'), ('Long at end', '123456789', 'long'),
     ('Several lines', '1234567\n\n1', 'long\n[]\n[1]')],
    r"""
    char s[8];
    int status;
    while ((status = line(s)) != 0) {
        if (status < 0) puts("long");
        else printf("[%s]\n", s);
    }
    """)

_SETTINGS = _step(
    'C113.8', 'Report a settings file',
    'A setting is one to six decimal digits representing 0 through 255. '
    'The supplied `line` reader returns 1 for a line, -1 for a discarded long line, and 0 at end of input. '
    'A technician needs the original line numbers, including rejected lines.',
    'Complete `report`. Number every input line starting at 1. Print its number, a space and either the decimal '
    'value or `bad`, followed by a newline. Continue after every error. The driver provides `line` and `parse`.',
    r"""
    #include <stdio.h>
    int line(char s[8]);
    int parse(const char *s, unsigned *value);

    void report(void) {
        char s[8];
        unsigned number = 0;
        int status;
        while ((status = line(s)) != 0) {
            @
        }
    }
    """,
    r'printf("%u bad\n", ++number);',
    '++number;\n        unsigned value;\n        if (status > 0 && parse(s, &value))\n'
    r'            printf("%u %u\n", number, value);' '\n        else\n'
    r'            printf("%u bad\n", number);',
    ('Call `parse(s, &value)` only for a positive read status. It returns 1 and writes the value on success.',
     'Increment the line number before branching. Use `status > 0 && parse(s, &value)` to select the successful print.'),
    'You made a single validation report. For a pipeline carrying raw settings, separate the diagnostics onto standard error.',
    [('Recover after errors', '007\n256\n9x\n0', '1 7\n2 bad\n3 bad\n4 0'),
     ('Long then valid', '000000000000\n000255\n', '1 bad\n2 255'),
     ('Blank and sign', '\n-1\n+3\n9\n', '1 bad\n2 bad\n3 bad\n4 9'),
     ('Empty file', '', ''), ('Final limit', '255', '1 255')],
    'report();',
    support=_LINE_CODE + r"""
int parse(const char *s, unsigned *value) {
    if (!*s) return 0;
    unsigned x = 0;
    for (; *s; ++s) {
        if (*s < '0' || *s > '9') return 0;
        x = 10 * x + (unsigned)(*s - '0');
        if (x > 255) return 0;
    }
    *value = x;
    return 1;
}
""")

_STABLE = _step(
    'C114.1', 'Preserve key order',
    'A keyboard driver buffers key presses in arrival order. Removing the oldest key by shifting the others '
    'left works, though it moves every remaining key each time.',
    'Fix the loop for a nonempty buffer. After removing the first key, every remaining key should move left one slot.',
    """
    unsigned remove_first(char *keys, unsigned n) {
        for (unsigned i = 1; i < n; ++i)
            keys[i - 1] = @;
        return n - 1;
    }
    """, 'keys[n - 1]', 'keys[i]',
    ('Write out the first two assignments for `ABCD`. Where should B and C go?',
     'The source index advances with the loop variable `i`. The destination is one slot behind.'),
    'This preserves order with a cost proportional to queue length. A ring can advance the starting index instead.',
    [('Four key presses', 'ABCD', '3 BCD'), ('One left', 'ab', '1 b'),
     ('Only key', 'Z', '0'), ('Repeated keys', 'LOWLEVEL', '7 OWLEVEL')],
    r"""
    char keys[32];
    unsigned n = 0;
    if (scanf("%31s", keys) != 1) return 0;
    while (keys[n]) ++n;
    n = remove_first(keys, n);
    printf("%u %.*s\n", n, (int)n, keys);
    """)

_TAIL = _step(
    'C114.3', 'Wrap around three slots',
    'Imagine three slots in a circle. `head` points to the oldest key and `count` records how many are live. '
    'From slot 2, one step takes you back to slot 0.',
    'For a ring with space, return the index where the next key should go. Inputs are head and count.',
    """
    unsigned tail(unsigned head, unsigned count) {
        return @;
    }
    """, 'head + count', '(head + count) % 3',
    ('Step forward by the number of live keys.', 'Use remainder by 3 on the entire sum to wrap the index.'),
    'Modulo turns a logical offset into a physical slot. Only the live count tells you whether that slot is free.',
    [('One step over the edge', '2 1', '0'), ('Two steps over the edge', '2 2', '1'),
     ('No wrap', '0 2', '2'), ('Empty at index one', '1 0', '1')],
    r"""
    unsigned head, count;
    if (scanf("%u%u", &head, &count) == 2) printf("%u\n", tail(head, count));
    """)

_QUEUE = """struct ring {
    char keys[3];
    unsigned head, count;
};
"""
_PUSH_CODE = """
int push(struct ring *q, char key) {
    if (q->count == 3) return 0;
    unsigned tail = (q->head + q->count) % 3;
    q->keys[tail] = key;
    ++q->count;
    return 1;
}
"""
_PULL_CODE = """
int pull(struct ring *q, char *key) {
    if (!q->count) return 0;
    *key = q->keys[q->head];
    q->head = (q->head + 1) % 3;
    --q->count;
    return 1;
}
"""

_PUSH = _step(
    'C114.3', 'Use the last free slot',
    'A ring with an explicit count can use all three slots. On a full ring the calculated tail is the head. '
    'Writing there would destroy the oldest unread key.',
    'Correct the full check. The input shows physical slots, head, count and a new key. '
    'The driver prints success, slots, head and count. A dot marks an unused slot.',
    _QUEUE + _PUSH_CODE.replace('q->count == 3', '@'),
    'q->count == 2', 'q->count == 3',
    ('Count 2 means two keys are live. There is still one free slot.',
     'Return 0 only when the count equals capacity, which is 3.'),
    'A failed push preserves every unread key. Its caller can choose to wait or count a dropped key.',
    [('Fill the last slot', '.BC 1 2 D', '1 DBC 1 3'), ('Protect the oldest', 'ABC 2 3 D', '0 ABC 2 3'),
     ('First press', '... 0 0 Z', '1 Z.. 0 1'), ('Wrap', '..A 2 1 B', '1 B.A 2 2')],
    r"""
    struct ring q;
    char key;
    if (scanf("%3c%u%u %c", q.keys, &q.head, &q.count, &key) != 4 || q.head >= 3 || q.count > 3) return 0;
    int ok = push(&q, key);
    printf("%d %.3s %u %u\n", ok, q.keys, q.head, q.count);
    """)

_PULL = _step(
    'C114.3', 'Hand a key to the reader',
    'The reader should see the oldest live key. A read advances the head and decrements the count. '
    'The byte in the old slot can stay there because the reader pays attention to the live range.',
    'Advance the head by one slot, wrapping after index 2. '
    'Input gives physical slots, head and count. The driver prints success, key, head and count. '
    'An empty read preserves the previous key `?`.',
    _QUEUE + _PULL_CODE.replace('(q->head + 1) % 3', '@'),
    'q->head + 1', '(q->head + 1) % 3',
    ('The key is read before the index advances.', 'Use the same remainder operation as for the tail, with a distance of one.'),
    'The key and updated metadata describe the entire read. No remaining key has moved.',
    [('Last physical slot', 'BCA 2 3', '1 A 0 2'), ('Normal step', 'ABC 1 2', '1 B 2 1'),
     ('Empty queue', 'ABC 2 0', '0 ? 2 0'), ('Last key', 'ABC 0 1', '1 A 1 0')],
    r"""
    struct ring q;
    char key = '?';
    if (scanf("%3c%u%u", q.keys, &q.head, &q.count) != 3 || q.head >= 3 || q.count > 3) return 0;
    int ok = pull(&q, &key);
    printf("%d %c %u %u\n", ok, key, q.head, q.count);
    """)

_KEYBOARD = _step(
    'C114.3', 'Run the keyboard queue',
    'A producer posts a letter and a consumer requests a key with `-`. The operations arrive one at a time. '
    'A ring makes both operations independent of the queue length.',
    'Implement `apply`. On `-` return the oldest letter or `?` if empty. For a letter return `+` on insertion '
    'or `!` when full. Use all three slots. Keep the ring unchanged on failure. The driver prints one result per action.',
    _QUEUE + """
char apply(struct ring *q, char action) {
    @
}
""",
    "(void)q;\n    return action == '-' ? '?' : '!';",
    """if (action == '-') {
        if (!q->count) return '?';
        char key = q->keys[q->head];
        q->head = (q->head + 1) % 3;
        --q->count;
        return key;
    }
    if (q->count == 3) return '!';
    q->keys[(q->head + q->count) % 3] = action;
    ++q->count;
    return '+';""",
    ('Handle `-` first. Save the old key before advancing the head and decreasing the count.',
     'On a letter, check for full, then write to `(q->head + q->count) % 3` before increasing the count.'),
    'You preserved first-in, first-out order through repeated wraps. Real simultaneous producers and readers also need synchronization.',
    [('Two readers', 'AB--', '++AB'), ('Full and empty', 'ABCD----', '+++!ABC?'),
     ('Wrap twice', 'ABC-D-E-F---', '+++A+B+C+DEF'), ('Read too early', '-A--', '?+A?'),
     ('No actions', '', '\n'), ('Reuse after empty', 'A-B-C-D-', '+A+B+C+D')],
    r"""
    struct ring q = {0};
    char c;
    while (scanf(" %c", &c) == 1) putchar(apply(&q, c));
    puts("");
    """)

_EVENT = """struct event { unsigned sequence, cpu; };
typedef int (*Hook)(const struct event *, void *);
"""
_HOOK = _step(
    'C115.1', 'Call someone else’s function',
    'A trace reader can hand each event to a different tool. `Hook` names a pointer to a function that takes '
    'a read-only event and a caller-owned pointer, then returns an integer. Call it using the usual parentheses.',
    'Pass the event and context into the supplied hook. Return its answer. '
    'The driver asks two questions about each pair of sequence number and CPU. Is it on CPU 2? Is its sequence at least 10?',
    _EVENT + """
int ask(const struct event *event, Hook hook, void *context) {
    @
}
""", '(void)context;\n    return hook(event, NULL);', 'return hook(event, context);',
    ('The two hooks need different information. A null context makes the supplied hooks return -1.',
     'The `context` argument already holds the right address. Pass it directly to `hook`.'),
    'The same call site supports two decisions. The pointer type keeps the argument and return conventions visible.',
    [('CPU match only', '5 2', '1 0'), ('Later event', '18 1', '0 1'),
     ('Both match', '10 2', '1 1'), ('Neither', '0 0', '0 0')],
    r"""
    struct event e;
    unsigned target = 2, limit = 10;
    if (scanf("%u%u", &e.sequence, &e.cpu) == 2)
        printf("%d %d\n", ask(&e, on_cpu, &target), ask(&e, late, &limit));
    """,
    prelude='#include <stddef.h>',
    support="""
    static int on_cpu(const struct event *e, void *p) {
        return p ? e->cpu == *(unsigned *)p : -1;
    }
    static int late(const struct event *e, void *p) {
        return p ? e->sequence >= *(unsigned *)p : -1;
    }
    """)

_COUNTER = _step(
    'C115.2', 'Give each listener a counter',
    'A `void *` can carry a pointer to an object. In this callback it always points to a live `struct counter`. '
    'The caller owns two counters and sends each the same events.',
    'Increment a counter only when the CPU matches its target. Input is a sequence of CPU numbers. '
    'The driver prints counts for CPU 0 and CPU 2, in that order.',
    _EVENT + """
struct counter { unsigned target, hits; };

int count(const struct event *e, void *context) {
    struct counter *c = context;
    if (@) ++c->hits;
    return 1;
}
""", 'e->cpu == 0', 'e->cpu == c->target',
    ('Both callbacks run the same code. The address in `context` tells them apart.',
     'Read the desired CPU from `c->target` on each call.'),
    'Two objects carry two independent histories without global mutable state. The callback only borrows each pointer during the call.',
    [('Two targets', '0 2 2 1', '1 2'), ('Only CPU 2', '2 2 2', '0 3'),
     ('No matches', '1 3', '0 0'), ('Nobody called', '', '0 0'), ('Only CPU 0', '0 0', '2 0')],
    r"""
    struct counter a = {0, 0}, b = {2, 0};
    struct event e = {0, 0};
    while (scanf("%u", &e.cpu) == 1) {
        count(&e, &a);
        count(&e, &b);
        ++e.sequence;
    }
    printf("%u %u\n", a.hits, b.hits);
    """)

_STOP = _step(
    'C115.3', 'Respect a stop request',
    'This hook returns 1 to keep reading and 0 to stop. The event that triggers the stop was still visited. '
    'The index of that event starts at zero, while the visit count starts at one.',
    'Return the number visited, including the stopping event. Input gives a target CPU followed by CPU numbers. '
    'The hook stops on its first target. The check prints your count and the number of actual calls.',
    _EVENT + """
unsigned visit(const struct event *events, unsigned n,
               Hook hook, void *context) {
    for (unsigned i = 0; i < n; ++i)
        if (!hook(&events[i], context)) return @;
    return n;
}
""", 'i', 'i + 1',
    ('When the first event stops the walk, `i` is 0. How many calls have happened?',
     'Return one more than the current index when the callback returns zero.'),
    'The callback owns the decision to stop. The traversal owns the promise that no more callbacks will follow.',
    [('Stop in the middle', '2 1 2 3', '2 2'), ('Immediate stop', '0 0 1 0', '1 1'),
     ('No target', '4 1 2 3', '3 3'), ('Empty input', '2', '0 0')],
    r"""
    struct event events[32] = {0};
    struct search s = {0};
    unsigned n = 0;
    if (scanf("%u", &s.target) != 1) return 0;
    while (n < 32 && scanf("%u", &events[n].cpu) == 1) ++n;
    unsigned visited = visit(events, n, search, &s);
    printf("%u %u\n", visited, s.calls);
    """,
    support="""
    struct search { unsigned target, calls; };
    static int search(const struct event *e, void *context) {
        struct search *s = context;
        ++s->calls;
        return e->cpu != s->target;
    }
    """)

_COMPARE_CODE = """int order(const void *left, const void *right) {
    const struct event *a = left, *b = right;
    if (a->sequence != b->sequence)
        return (a->sequence > b->sequence) - (a->sequence < b->sequence);
    return (a->cpu > b->cpu) - (a->cpu < b->cpu);
}
"""
_COMPARE = _step(
    'C115.4', 'Break a tie safely',
    'The C library sorter `qsort` takes a comparison callback. A negative value means left comes first, '
    'zero means equal, and positive means right comes first. Subtracting two comparison results gives -1, 0 or 1 '
    'even for very large unsigned keys.',
    'Sort by sequence first and CPU second. Complete the tie case. Input gives two sequence and CPU pairs. '
    'The driver prints the signs of comparing left to right and right to left.',
    _EVENT + '\n' + _COMPARE_CODE.replace('(a->cpu > b->cpu) - (a->cpu < b->cpu)', '@'),
    '0', '(a->cpu > b->cpu) - (a->cpu < b->cpu)',
    ('For matching sequences the CPU decides which comes first.',
     'Reuse the two comparisons from the sequence case with `cpu` as the field.'),
    'The comparator is consistent in both directions, and equal keys compare equal. No subtraction of large unsigned keys is needed.',
    [('Lower CPU first', '3 8 3 1', '1 -1'), ('Equal keys', '7 2 7 2', '0 0'),
     ('Large sequence', '0 9 4294967295 0', '-1 1'), ('Large CPU', '1 0 1 4294967295', '-1 1'),
     ('Sequence first', '8 0 6 2', '1 -1')],
    r"""
    struct event a, b;
    if (scanf("%u%u%u%u", &a.sequence, &a.cpu, &b.sequence, &b.cpu) == 4) {
        int f = order(&a, &b), r = order(&b, &a);
        printf("%d %d\n", (f > 0) - (f < 0), (r > 0) - (r < 0));
    }
    """)

_DISPATCH = _step(
    'C115.3', 'Replay a trace in order',
    'Two CPUs supplied events out of order. The library call `qsort(base, count, size, order)` sorts in place '
    'using the previous comparator. Then a subscriber decides when it has seen enough.',
    'Sort the events by sequence and CPU using the supplied `order`. Visit them in sorted order until the hook returns 0. '
    'Return the number visited. Input gives the stopping CPU, then pairs of sequence and CPU. '
    'The hook prints each visited pair. The driver prints the count last.',
    '#include <stdlib.h>\n' + _EVENT + """
int order(const void *, const void *);

unsigned replay(struct event *events, unsigned n,
                Hook hook, void *context) {
    @
}
""",
    'for (unsigned i = 0; i < n; ++i)\n        hook(&events[i], context);\n    return n;',
    'qsort(events, n, sizeof *events, order);\n    for (unsigned i = 0; i < n; ++i)\n'
    '        if (!hook(&events[i], context)) return i + 1;\n    return n;',
    ('Pass the size of one record and the comparator’s name to `qsort`. Sorting happens before any hook call.',
     'After `qsort(events, n, sizeof *events, order)`, use the early return from the stop exercise.'),
    'A comparator controls order, a hook controls delivery, and the caller owns the storage and context across both operations.',
    [('Stop after sorting', '2 9 1 8 2 1 0', '1/0 8/2 2'),
     ('Tie on sequence', '2 3 3 3 2 3 1', '3/1 3/2 2'), ('No events', '1', '0'),
     ('No stop', '9 2 4 0 2 1 1', '0/2 1/1 2/4 3'),
     ('Already sorted', '1 0 1 3 2', '0/1 1')],
    r"""
    struct event events[16];
    unsigned stop, n = 0;
    if (scanf("%u", &stop) != 1) return 0;
    while (n < 16 && scanf("%u%u", &events[n].sequence, &events[n].cpu) == 2) ++n;
    unsigned count = replay(events, n, show, &stop);
    printf("%u\n", count);
    """,
    support=_COMPARE_CODE + r"""
static int show(const struct event *event, void *context) {
    printf("%u/%u ", event->sequence, event->cpu);
    return event->cpu != *(unsigned *)context;
}
""")

_SIGNED = _step(
    'C116.2', 'Count only real progress',
    'A POSIX `write` reports a signed byte count of type `ssize_t`. A negative value means an error. '
    'Casting it to unsigned `size_t` first can turn an error into an enormous byte count.',
    'Keep the old offset for zero or negative results. Advance by exactly the positive count otherwise. '
    'Inputs give a small starting offset and the signed result.',
    """
    #include <sys/types.h>
    #include <stddef.h>
    size_t advance(size_t offset, ssize_t result) {
        if (@) return offset;
        return offset + (size_t)result;
    }
    """, 'result == 0', 'result <= 0',
    ('Try a result of -1 at offset 3. What happened to the next byte?',
     'Check `result <= 0` while the result still has a signed type.'),
    'The offset records bytes the kernel actually accepted. An error can leave earlier successful progress intact.',
    [('Failure after progress', '3 -1', '3'), ('No progress', '7 0', '7'),
     ('Short write', '2 3', '5'), ('Failure at start', '0 -1', '0')],
    r"""
    size_t offset;
    ssize_t result;
    if (scanf("%zu%zd", &offset, &result) == 2) printf("%zu\n", advance(offset, result));
    """)

_SUFFIX = _step(
    'C116.4', 'Send the missing suffix',
    'A short write of two bytes from `HELLO` delivers `HE`. The next call must start at `L` and offer three bytes. '
    'Moving just the pointer or shortening just the count breaks the stream.',
    'Fix the starting pointer passed to the test writer. Input gives the bytes already delivered and a message. '
    'The check prints the remaining length and the offered bytes.',
    """
    #include <stddef.h>
    void offer(const char *data, size_t n);

    void resume(const char *data, size_t n, size_t sent) {
        offer(@, n - sent);
    }
    """, 'data', 'data + sent',
    ('The next byte is at index `sent`.', 'Add `sent` to the pointer. The length is already correct.'),
    'The pair `data + sent` and `n - sent` describes the entire pending range, even when zero bytes remain.',
    [('After HE', '2 HELLO', '3 LLO'), ('All delivered', '4 PING', '0'),
     ('First offer', '0 READY', '5 READY'), ('One left', '4 AUDIO', '1 O')],
    r"""
    char data[32];
    size_t sent, n = 0;
    if (scanf("%zu%31s", &sent, data) != 2) return 0;
    while (data[n]) ++n;
    if (sent <= n) resume(data, n, sent);
    """,
    support=r"""
    void offer(const char *data, size_t n) {
        printf("%zu %.*s\n", n, (int)n, data);
    }
    """)

_RETRY = _step(
    'C116.5', 'Retry or wait?',
    'When a write fails, `errno` explains why. An interruption before progress gives `EINTR`. '
    'A nonblocking Linux pipe without enough room reports `EAGAIN`. Retrying immediately on a full pipe can waste an entire CPU.',
    'Return `"retry"` for `EINTR`, `"wait"` for `EAGAIN` and `"stop"` for other errors. '
    'The test driver supplies the error named in the input.',
    """
    #include <errno.h>
    const char *decide(int error) {
        if (error == EINTR) return "retry";
        if (error == EAGAIN) return @;
        return "stop";
    }
    """, '"retry"', '"wait"',
    ('An interrupted call can be tried again. A full pipe needs its reader to make space first.',
     'Change the second return value to `"wait"`.'),
    'A wait decision lets an event loop serve another pipe until this one becomes writable.',
    [('Pipe full', 'EAGAIN', 'wait'), ('Interrupted', 'EINTR', 'retry'),
     ('Peer gone', 'EPIPE', 'stop'), ('Bad descriptor', 'EBADF', 'stop')],
    r"""
    char name[16];
    if (scanf("%15s", name) == 1) {
        int e = !strcmp(name, "EINTR") ? EINTR : !strcmp(name, "EAGAIN") ? EAGAIN :
                !strcmp(name, "EPIPE") ? EPIPE : EBADF;
        puts(decide(e));
    }
    """, support='#include <string.h>\n')

_PRESSURE = _step(
    'C116.6', 'Slow the producer down',
    'A poll loop can learn that the input pipe has bytes to read. Its output buffer still has a fixed budget. '
    'When the reader falls behind, the relay must limit new input until space becomes available.',
    'Given a readiness flag and a count of pending bytes from 0 through 8, return the maximum safe read size. '
    'Return zero when the input is unavailable or the buffer is full.',
    """
    unsigned read_budget(int ready, unsigned pending) {
        if (!ready || pending == 8) return 0;
        return @;
    }
    """, '8', '8 - pending',
    ('With six of eight bytes waiting for output, only two more can be stored.',
     'Subtract the pending byte count from capacity. Keep the readiness guard.'),
    'This is backpressure. A slow consumer limits intake upstream, keeping the relay’s memory bounded.',
    [('Almost full', '1 7', '1'), ('Full', '1 8', '0'), ('No input', '0 2', '0'),
     ('Room after draining', '1 3', '5'), ('Empty buffer', '1 0', '8')],
    r"""
    int ready;
    unsigned pending;
    if (scanf("%d%u", &ready, &pending) == 2) printf("%u\n", read_budget(ready, pending));
    """)

_FLUSH = _step(
    'C116.4', 'Finish a pipe write',
    'Here `attempt` models one nonblocking write. A digit accepts up to that many bytes, `I` interrupts, '
    '`A` means the pipe would block, and `X` signals a broken pipe. The model reports the error through `errno` '
    'on a negative result. No real signal is delivered.',
    'Start at `*sent`. Keep sending the remaining suffix until done. Advance on positive counts, retry `EINTR`, '
    'return `WAIT` on `EAGAIN` and `STOP` on zero or any other failure. Return `DONE` when complete. '
    'Input is starting offset, message and script. Output is status, final offset, call count and newly delivered bytes.',
    """
    #include <sys/types.h>
    #include <stddef.h>
    #include <errno.h>
    enum status { DONE, WAIT, STOP };
    ssize_t attempt(const char *data, size_t n);

    enum status flush(const char *data, size_t n, size_t *sent) {
        @
    }
    """,
    'if (*sent == n) return DONE;\n'
    '    ssize_t k = attempt(data + *sent, n - *sent);\n'
    '    if (k > 0) *sent += (size_t)k;\n'
    '    return *sent == n ? DONE : STOP;',
    """while (*sent < n) {
        ssize_t k = attempt(data + *sent, n - *sent);
        if (k > 0) {
            *sent += (size_t)k;
            continue;
        }
        if (k == 0) return STOP;
        if (errno == EINTR) continue;
        if (errno == EAGAIN) return WAIT;
        return STOP;
    }
    return DONE;""",
    ('Try `0 HELLO 2I3`. The second and third calls must both offer `LLO`. Only successful calls move the offset.',
     'Loop while `*sent < n`. Handle a positive result and continue. Stop on zero before looking at `errno`. '
     'A negative result gives the retry, wait or stop decision.'),
    'Your caller can store the offset and resume after readiness. The next step is keeping separate cursors for independent streams.',
    [('Short and interrupted', '0 HELLO 2I3', 'DONE 5 3 HELLO'),
     ('Wait after progress', '0 AUDIO 2A3', 'WAIT 2 2 AU'),
     ('Resume later', '2 AUDIO 12', 'DONE 5 2 DIO'),
     ('Nothing pending', '3 ABC 1', 'DONE 3 0 -'),
     ('Peer closed', '0 TRACE 1X', 'STOP 1 2 T'),
     ('Zero after interruption', '0 TRACE I0', 'STOP 0 2 -'),
     ('Several interruptions', '1 READY II12I1', 'DONE 5 6 EADY'),
     ('Full at start', '0 HELLO A', 'WAIT 0 1 -')],
    r"""
    char data[32];
    size_t sent;
    const char *names[] = {"DONE", "WAIT", "STOP"};
    if (scanf("%zu%31s%63s", &sent, data, script) != 3 || sent > strlen(data)) return 0;
    enum status status = flush(data, strlen(data), &sent);
    printf("%s %zu %zu %s\n", names[status], sent, calls, live ? delivered : "-");
    """,
    support=r"""
    #include <string.h>
    static char script[64], delivered[64];
    static size_t calls, live;

    ssize_t attempt(const char *data, size_t n) {
        if (calls >= sizeof script) return 0;
        char op = script[calls++];
        if (op >= '0' && op <= '9') {
            size_t k = (size_t)(op - '0');
            if (k > n) k = n;
            if (live + k >= sizeof delivered) return 0;
            memcpy(delivered + live, data, k);
            live += k;
            return (ssize_t)k;
        }
        errno = op == 'I' ? EINTR : op == 'A' ? EAGAIN : EPIPE;
        return -1;
    }
    """)

UNITS = [
    dict(topic='C109', title='Read a device trace',
         intro='Move one sample from a byte buffer to a C integer and keep the next sample intact.',
         lessons=[_ALIGN, _COPY, _DECODE, _SLIDE, _POP_TRACE]),
    dict(topic='C110', title='Design a logging queue',
         intro='A producer needs to know when it can try again. Give it precise decisions and a predictable slot count.',
         lessons=[_SLOTS, _CAN_FIT, _GUARD, _RESERVE, _BATCH]),
    dict(topic='C111', title='Debug the sound meter',
         intro='Follow a shared header into a build and use clues from two debugger stops to repair a sample counter.',
         lessons=[_INCLUDE, _PERSIST, _FRAME, _WATCH, _METER]),
    dict(topic='C112', title='Catch a faulty allocator',
         intro='Explore both sides of a byte budget. See whether your tests can tell a good allocator from three faulty copies.',
         lessons=[_ROW, _PROBE, _ORACLE, _PROPERTY, _MUTANTS]),
    dict(topic='C113', title='Validate device settings',
         intro='Take a file of delay values, protect a one-byte setting and tell the operator exactly which lines need attention.',
         lessons=[_TRIM, _COMPLETE, _PARSE, _DRAIN, _SETTINGS]),
    dict(topic='C114', title='Build a keyboard buffer',
         intro='Follow each key from arrival to delivery. Move the head of a three-slot ring and watch the oldest key survive a burst.',
         lessons=[_STABLE, _TAIL, _PUSH, _PULL, _KEYBOARD]),
    dict(topic='C115', title='Subscribe to a trace',
         intro='Let callers choose which CPU to count, how to order events and when to stop reading.',
         lessons=[_HOOK, _COUNTER, _STOP, _COMPARE, _DISPATCH]),
    dict(topic='C116', title='Keep a pipe moving',
         intro='One message can take several writes. Use a scripted pipe to see which bytes survive an interruption or a slow reader.',
         lessons=[_SIGNED, _SUFFIX, _RETRY, _PRESSURE, _FLUSH]),
]
