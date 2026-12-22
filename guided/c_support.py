"""Selected guided C exercises where the learner now writes the function body.

Keep the original short edits when a construct is new or the point is to debug
existing code. These overrides leave the driver, cases and worked answer alone.
"""


def _body(minutes, signature, unused, prompt, *hints, result='0', theory=None):
    """A compilable placeholder, including with -Werror for unused parameters."""
    lines = [signature + ' {']
    if unused:
        lines.append('    ' + ' '.join(f'(void){name};' for name in unused.split())
                     + '  /* Unused in this stub. */')
    if result is not None:
        lines.append(f'    return {result};')
    lines.append('}')
    change = dict(starter='\n'.join(lines) + '\n', prompt=prompt, minutes=minutes)
    if hints:
        change['hints'] = list(hints)
    if theory:
        change['theory'] = theory
    return change


_CLIP = """#include <stdint.h>
#include <stdlib.h>

struct Clip {
    int *data;
    size_t used;
    size_t cap;
};

"""
_GROW = _CLIP + 'void *try_realloc(void *old, size_t bytes);\n\n'
_ROWS = '#include <stdlib.h>\n\nvoid *try_malloc(size_t bytes);\n'
_RING = """struct ring {
    char keys[3];
    unsigned head, count;
};

"""
_HOOK = """struct event { unsigned sequence, cpu; };
typedef int (*Hook)(const struct event *, void *);

"""
_SLOT = """#include <stdatomic.h>
struct slot { int length; _Atomic int ready; };
"""


SUPPORTED = {
    # First full decoders. Keep the types visible so the work is validation,
    # field layout and the decision to publish a result.
    'step-c104-6': _body(12,
        """#include <stddef.h>

enum Command { SET_LEVEL = 1, SET_LIMIT = 2 };
struct Frame { unsigned kind, channel, priority, sample; };

int decode(const unsigned char *p, size_t n, struct Frame *out)""", 'p n out',
        'Write the body of `decode`. Replace the temporary `(void)` lines, which keep the '
        'compiler quiet while the inputs are unused. Input is a length from 0 to 4 followed by '
        'that many decimal bytes. Reject fewer than four bytes or a command other than 1 or 2 '
        'by returning 0 without changing `*out`.\n\n'
        'On success store byte 0 as `kind`. The low five bits of byte 1 are the channel, '
        'the high three are priority. Bytes 2 and 3 hold a little-endian sample. Store the '
        'frame and return 1. The driver prints success and all four fields.',
        'Try `4 1 35 2 1`. Which part of 35 selects the channel? Which byte contributes 256?',
        'Check the length before the command. Fill a local `struct Frame` using a mask '
        'and shifts, then copy the whole result through `out` once.'),

    'step-c105-3': _body(7,
        '#include <string.h>\n\nint order(const char *a, size_t an, const char *b, size_t bn)',
        'a an b bn',
        'Implement `order` for two byte ranges. Compare bytes in order up to the shorter '
        'length. If all those bytes match, put the shorter range first. Return exactly −1, '
        '0 or 1 for earlier, equal or later. Input gives a length and a word for each range. '
        'Ignore characters beyond its stated length.',
        'Try `2 fxZ 3 fxA`. Is the Z part of the first name?',
        'Use `memcmp` on the common length. Convert its sign to the requested result. '
        'Only a zero result lets the lengths decide.'),

    'step-c105-4': _body(6, '#include <string.h>\n\nvoid tidy(char *path)', 'path',
        'Implement `tidy` on a writable C string. Remove one slash from the first `//`, '
        'preserve the entire suffix and leave later doubles alone. If there is no pair, '
        'keep the string unchanged. The driver reads and prints one path.',
        'Predict both `a//b//c` and `a//`. The second input has no visible text after the pair.',
        'Find the pair with `strstr`. Slide the suffix one place left with `memmove`, '
        'including the zero byte that ends it.', result=None),

    'step-c105-5': _body(5,
        '#include <stdio.h>\n\nint label(char *dst, size_t cap, unsigned mixer)', 'dst cap mixer',
        'Write `label` using `snprintf`. Format `mix-` followed by the unsigned mixer number '
        'in decimal. Write within `cap` bytes. Return 1 only for a complete, terminated label, '
        'or 0 on error or truncation. Input is capacity (0–32) and mixer number.',
        'How many bytes does `mix-7` need including the terminator? Compare capacities 5 and 6.',
        'Save the signed return value of `snprintf`. Rule out errors before comparing the '
        'visible length with the unsigned capacity.'),

    'step-c105-6': _body(10,
        '#include <string.h>\n\nint append(char *dst, size_t cap, const char *src)', 'dst cap src',
        'Implement `append` for valid C strings. The destination already fits in `cap` bytes. '
        'Append `src` including its terminator and return 1 if the result fits. Otherwise '
        'return 0 without changing any bytes. The source can overlap the destination. '
        'The driver starts with `fx` and capacity 9. It prints the status and current label '
        'after each word. Use `=` for self-append and `-` for an empty suffix.',
        'Try `= = =`. Which request should fail, and what text should survive?',
        'Measure both lengths before writing. Subtract the used bytes and the terminator '
        'from capacity to get the remaining space. Use an overlap-safe copy.'),

    'step-c106-3': _body(4,
        '#include <stdint.h>\n\nint set_channel(unsigned value, uint16_t *out)', 'value out',
        'Implement `set_channel`. Accept an unsigned input exactly when it fits in 16 bits. '
        'On success store it in `*out` and return 1. Otherwise leave `*out` untouched and '
        'return 0. The driver prints the status and channel, initially 88.',
        'A wrapped value of zero looks like a valid channel. Which value still has all the bits?',
        'Compare against `UINT16_MAX` in the input type. Only narrow on the successful path.'),

    'step-c106-4': _body(4,
        '#include <stddef.h>\n#include <stdint.h>\n\nint fits(size_t count, size_t bytes)',
        'count bytes',
        'Implement `fits`. Input is an item count and a byte size per item. Return 1 if their '
        'mathematical product fits in `size_t`, including exact fits, or 0 otherwise. '
        'Handle zero sizes without overflowing or dividing by zero.',
        'With a limit of 15 and four bytes per item, how many whole items fit?',
        'Handle zero bytes separately. For positive sizes divide `SIZE_MAX` by the item size '
        'to obtain the largest valid count.'),

    'step-c106-6': _body(12,
        """#include <stddef.h>
#include <stdint.h>

int layout(size_t width, size_t height,
           size_t stride, size_t bytes)""", 'width height stride bytes',
        'Implement `layout`. Input is width and height in pixels, stride and capacity in bytes. '
        'Rows begin at offsets 0, stride, twice stride and so on. Each pixel occupies two bytes. '
        'Return 1 if both dimensions are positive, a row fits within one stride and all pixels '
        'fit. Otherwise return 0. The final row needs no trailing padding. Avoid unsigned wrap '
        'even near `SIZE_MAX`.',
        'Check `3 2 8 14` against `3 2 8 13`. How much space must remain after the last row starts?',
        'Guard the width before doubling. Reserve one row from capacity. How many whole '
        'strides fit in the remaining space? Check that the divisor is positive first.'),

    # Reuse the same ownership contract across allocation, transfer and retry.
    'step-c107-2': _body(5, _CLIP + 'void destroy(struct Clip *c)', 'c',
        'Implement `destroy`. Release the allocation owned by the clip, set its data pointer '
        'to null and reset both counts. The clip itself belongs to the caller. The driver '
        'creates a clip of the given size, then calls the function twice.',
        'Which address will the second call try to release?',
        'Use `free` for the sample storage. The next caller should see the same fields as '
        'in a freshly zero-initialised clip.', result=None),

    'step-c107-4': _body(8, _GROW + 'int reserve(struct Clip *c, size_t want)', 'c want',
        'Implement `reserve`. Return 1 immediately if the capacity is sufficient. Otherwise '
        'call `try_realloc` once to grow to exactly `want` sample slots. Preserve the samples '
        'and used count. On success update the pointer and capacity and return 1. On failure '
        'return 0 with the entire clip unchanged.\n\n'
        'The clip starts with sample 42 in one of two slots. Input gives `want` (0–16) and '
        'a flag that forces the first resize to fail. Output shows success, used, capacity, '
        'first sample and call count.',
        'If a failed resize overwrites the only pointer to the original samples, how could '
        'you recover them?',
        'Convert slots to bytes using the size of one sample. Hold the result in a temporary '
        'pointer until you know whether the resize succeeded.'),

    'step-c107-5': _body(5,
        _CLIP + 'void transfer(struct Clip *dst, struct Clip *src)', 'dst src',
        'Implement `transfer` for distinct clips and an initially empty destination. Move '
        'the pointer, length and capacity to the destination. Leave the source null with '
        'zero length and capacity. Keep the same allocation alive. Input gives the original '
        'length. The driver checks the owner and prints the moved length and samples.',
        'After the move, which of the two clips should still be able to release the storage?',
        'A structure assignment transfers the field values. Reset the source fields '
        'afterwards without freeing the shared address.', result=None),

    'step-c107-6': _body(15, _GROW + 'int push(struct Clip *c, int sample)', 'c sample',
        'Write `push` for a clip that starts empty. Append one sample and return 1. Grow '
        'only when full, first to one slot and then to double the capacity. Use `try_realloc` '
        'once per growth. Check both doubling and conversion to bytes against `SIZE_MAX` '
        'before multiplying. On overflow or allocation failure return 0 with the original '
        'clip intact so the next call can retry.\n\n'
        'Input starts with the resize call to fail (0 for none), then the samples. The driver '
        'prints `+` or `-` per attempt, then `|used/cap` and the saved values.',
        'Trace `2 10 20 30`. Which value should occupy the second slot after the retry?',
        'Keep the proposed capacity and new pointer local until growth succeeds. Passing '
        'a null old pointer requests fresh storage. Append at the old used count, then '
        'advance that count.'),

    'step-c108-4': _body(6,
        _ROWS + '\nint make_row(int **out, size_t n)', 'out n',
        'Implement `make_row`. Request space for `n` integers with `try_malloc`. On success '
        'store the new pointer through `out` and return 1. On failure return 0, preserving '
        'the original pointer. The caller owns its previous storage. Input gives a length '
        'from 1 to 8 and a flag forcing failure. The driver fills new rows starting at 10.',
        'Draw the pointer slot separately from the block it might point to.',
        'Size the request in bytes. Save the result in an `int *` and check for null '
        'before making the single assignment through `out`.'),

    'step-c108-5': _body(5,
        '#include <stddef.h>\n\nint row_total(int **rows, const size_t *lengths, size_t r)',
        'rows lengths r',
        'Implement `row_total` for a valid channel index `r`. Sum exactly the integers '
        'belonging to that row. Return zero for an empty row, whose pointer may be null. '
        'The input selects one of the four channels above.',
        'Try the channel that has one sample. How many additions are needed?',
        'Look up the chosen row’s length before reading any samples. The first subscript '
        'selects a channel and the second selects a sample.'),

    'step-c108-6': _body(16,
        _ROWS + 'void release(int *p);\n\nint build(int **rows, const size_t *lengths, size_t n)',
        'rows lengths n',
        'Implement `build` for `n` initially null row pointers. In order, allocate each '
        'nonempty row with `try_malloc` and fill it with consecutive integers from 1 through '
        'its length. Skip empty rows. Return 1 when all rows are ready. If any allocation '
        'fails, use `release` on every earlier allocation, restore all pointers to null and '
        'return 0. `release` accepts null.\n\n'
        'Input gives the allocation to fail (0 for none), then three lengths from 0 to 8. '
        'The driver totals successful rows and releases them. Every run must end with '
        'zero live blocks.',
        'Trace `2 2 0 3`. Which channel sees the second allocation, and which row still '
        'owns memory when it fails?',
        'Use the current row index to delimit the prefix you own. On failure walk that '
        'prefix, release each block and clear its pointer before returning.',
        theory='One channel allocation leaves a single pointer to manage. A capture driver '
               'can have several live buffers when a later allocation fails. The caller '
               'needs either a complete set of channels or a clean state for the next attempt.'),

    # Leave genuine debugging tasks in place. Once the defect is understood,
    # ask for the correct behaviour without showing the faulty implementation.
    'step-c109-4': _body(5,
        '#include <string.h>\n\nsize_t consume(char *buf, size_t n, size_t drop)', 'buf n drop',
        'Implement `consume`. Discard the first `drop` of `n` live bytes and slide the '
        'survivors to the front, preserving their order. Return the new length. The caller '
        'guarantees `drop <= n`. Treat this as a byte buffer, with no terminator required. '
        'Input is a count and a word. The driver prints only the remaining live range.',
        'Mark both the source and destination of the last three bytes in `2 ABCDE`.',
        'The source starts at index `drop`. Use an overlap-safe move. Its count is also '
        'the new live length.'),

    'step-c110-3': _body(5,
        'const char *inspect(unsigned bytes, unsigned kind)', 'bytes kind',
        'Implement `inspect` for an event described by byte count and kind. Fewer than '
        'four bytes always means `"short"`. For complete events return `"ok"` for kind 1 '
        'or 2 and `"kind"` for any other kind.',
        'Which result should win when both fields are wrong in `2 9`?',
        'Return as soon as you know a higher-priority error applies. Only a complete event '
        'needs the kind check.', result='""'),

    'step-c110-4': _body(6,
        'enum result { OK, SHORT, BAD_KIND, FULL };\n\n'
        'enum result offer(unsigned *slots, unsigned bytes, unsigned kind)', 'slots bytes kind',
        'Implement `offer`. Return `SHORT` for fewer than four bytes, `BAD_KIND` for '
        'a kind other than 1 or 2, or `FULL` if there are no slots left, in that priority '
        'order. Otherwise spend one slot and return `OK`. Every refusal must leave the '
        'count unchanged. Input gives free slots, bytes and kind.',
        'Compare `0 4 9` with `0 4 1`. Which one could succeed on retry?',
        'Put all three refusal paths before the only change to `*slots`. Test the last '
        'available slot as well as an empty queue.', result='SHORT'),

    'step-c110-5': _body(12,
        """enum result { OK, SHORT, BAD_KIND, FULL };

enum result offer(unsigned *slots, unsigned bytes, unsigned kind) {
    if (bytes < 4) return SHORT;
    if (kind != 1 && kind != 2) return BAD_KIND;
    if (*slots == 0) return FULL;
    --*slots;
    return OK;
}

struct event { unsigned bytes, kind; };

unsigned batch(unsigned *slots, const struct event *events,
               unsigned n, enum result *results)""", 'slots events n results',
        'Write `batch` using the supplied `offer`. Process all `n` events in order, '
        'including those after an error. Call `offer` exactly once per event using the '
        'shared slot count, save each result at the matching index and return the number '
        'accepted. Input gives free slots followed by pairs of byte count and kind. '
        'Output gives accepted count, remaining slots and every decision.'),

    'step-c111-5': _body(12,
        """#include "meter.h"
static unsigned index_of(unsigned bank, unsigned channel) {
    return bank * CHANNELS + channel;
}

unsigned sample(unsigned bank, unsigned channel, unsigned *out)""",
        'bank channel out index_of',
        'Implement `sample`. Count accepted samples across calls, starting at zero. For '
        'a channel below `CHANNELS` store its index through `out` using the supplied '
        '`index_of` and count it once. Otherwise preserve the index and count. Return '
        'the running count either way. Input is a series of bank and channel pairs. '
        'The driver prints count and index, initially 91, after each pair.',
        'Try one valid pair followed by a bad channel. Which two values must survive?',
        'A function-local `static` counter persists between calls. Check the channel '
        'before changing either the counter or the caller’s index.'),

    'step-c112-3': _body(7,
        'unsigned reference(unsigned cap, unsigned used, unsigned request)', 'cap used request',
        'Write `reference` as a slow model of an all-or-nothing reservation. Try the '
        'requested bytes one at a time. Return the final usage if the entire request fits, '
        'or the original usage on failure. Inputs are capacity, valid usage and requested '
        'bytes, all at most 64.',
        'At capacity 8 with 5 bytes used, which byte of a four-byte request fails?',
        'Keep the initial usage and trial usage separate. Test each new byte against '
        'capacity before counting it.'),

    'step-c112-4': _body(5,
        'int consistent(unsigned before, unsigned request, int ok, unsigned after)',
        'before request ok after',
        'Implement `consistent`. Given usage before, request size, success flag and usage '
        'after, return 1 if the effect matches the decision and 0 otherwise. Success adds '
        'the exact request. Refusal changes nothing. Counts are at most 64.'),

    'step-c112-5': _body(12,
        """struct outcome { int ok; unsigned used; };
struct outcome reserve(unsigned cap, unsigned used, unsigned request);

int expose(unsigned cap, unsigned used)""", 'cap used',
        'Implement `expose`. Test `reserve` with requests from 0 through `cap + 1` in '
        'order, always starting at the same usage. A request that fits must succeed and '
        'increase usage by its size. A refusal must preserve usage. Return the first '
        'request with wrong status or usage, or −1 if all pass. Input gives capacity '
        'up to 64, valid usage and the allocator version chosen by the driver.',
        'If usage already equals capacity, what should the zero-byte request do?',
        'Predict the status independently of the observed result. Derive the expected '
        'usage from your prediction and compare both fields on every trial.', result='-1'),

    'step-c113-2': _body(6, '#include <stdlib.h>\n\nint decimal(const char *s)', 's',
        'Implement `decimal` for a C string. Return 1 if it contains one or more decimal '
        'digits and nothing else. Return 0 for an empty string, signs, spaces or any other '
        'characters. Use `strtoul` to locate the end of the number and ignore its range. '
        'The driver passes the input as read, including a newline if present.',
        'Why does checking only the stopping point accept `+7`?',
        'Require a decimal digit in the first position. A base-ten conversion must then '
        'end at the string terminator.'),

    'step-c113-3': _body(7,
        '#include <errno.h>\n#include <stdlib.h>\n\nint delay(const char *s, unsigned char *out)',
        's out',
        'Implement `delay` for a nonempty string of decimal digits. Convert in base ten '
        'with `strtoul`. Return 0 without writing on conversion overflow or a value above '
        '255. Otherwise write the delay to `*out` and return 1. The previous delay is 42.',
        'Which check rejects 256 even on a machine where the conversion succeeds?',
        'Clear `errno` and keep the result as an `unsigned long`. Check for `ERANGE` '
        'and the device limit before narrowing.'),

    'step-c113-4': _body(10, '#include <stdio.h>\n#include <string.h>\n\nint line(char s[8])', 's',
        'Implement `line` for plain text on standard input. Accept zero to six characters '
        'before a newline or end of input. Store a terminated string without the newline '
        'and return 1. For longer lines discard the whole line including its newline and '
        'return −1 just once. Return 0 at end of input with no characters left. Reads '
        'succeed until then. The driver calls you repeatedly.',
        'Compare six characters ending at EOF, six followed by a newline, and seven '
        'followed by another line. What fits in an eight-byte array?',
        'Use `fgets` and find the length before the newline with `strcspn`. After an '
        'overlong prefix read into an `int` until newline or `EOF`.'),

    'step-c113-5': _body(12,
        """#include <stdio.h>
int line(char s[8]);
int parse(const char *s, unsigned *value);

void report(void)""", '',
        'Implement `report` using the supplied `line` and `parse`. Read until `line` '
        'returns 0. Number every line from 1, including discarded lines. `parse` returns '
        '1 and writes a decimal value for a valid setting. Print each line number, a space '
        'and the value or `bad`, followed by a newline. Keep going after errors.',
        'Which line number follows a discarded line? Is the old buffer still meaningful?',
        'Use an eight-byte buffer. Save the signed status from `line` and call `parse` '
        'only for a positive status.', result=None),

    'step-c114-3': _body(7, _RING + 'int push(struct ring *q, char key)', 'q key',
        'Implement `push` for a three-slot ring. Append the key after the last live key, '
        'increase the count and return 1. Keep the head fixed. If all three slots are '
        'occupied, return 0 without writing. Input is the three physical slots, head, '
        'count and new key. A dot marks unused space.',
        'Trace `.BC 1 2 D`. The last available slot is physically before the oldest key.',
        'Check the count first. Add the old count to the head and wrap the index at '
        'three before writing the new key.'),

    'step-c114-4': _body(7, _RING + 'int pull(struct ring *q, char *key)', 'q key',
        'Implement `pull` for a three-slot ring. Copy the oldest key through `key`, '
        'advance the head with wraparound, update the live count and return 1. On an '
        'empty ring return 0 without changing the ring or the previous key. Input is '
        'the three physical slots, head and count.',
        'Try `BCA 2 3`. Which byte comes out, and which index should be next?',
        'Save the key before advancing the head. A removed byte can stay in storage '
        'once it falls outside the live range.'),

    'step-c115-2': _body(6,
        _HOOK + 'struct counter { unsigned target, hits; };\n\n'
        'int count(const struct event *e, void *context)', 'e context',
        'Write the `count` callback. The context points to a `struct counter`. Increment '
        'its hits only when the event CPU matches its target. Always return 1 to continue. '
        'Input is a sequence of CPU numbers. The driver reports hits for CPU 0 and CPU 2.',
        'Both callbacks see the same event. Which argument identifies the counter?',
        'Assign `context` to a typed pointer to the caller’s counter before inspecting '
        'its fields.'),

    'step-c115-3': _body(7,
        _HOOK + 'unsigned visit(const struct event *events, unsigned n,\n'
        '               Hook hook, void *context)', 'events n hook context',
        'Implement `visit`. Call `hook` once per event in array order with its address '
        'and the original context. Stop on the first zero result or after `n` visits. '
        'Return the number of calls including the stopping event. Input gives a target '
        'CPU followed by CPU numbers. The hook stops at the first target.'),

    'step-c115-4': _body(7,
        _HOOK + 'int order(const void *left, const void *right)', 'left right',
        'Implement `order` for two pointers to events. Order by increasing unsigned '
        'sequence, breaking ties by increasing CPU. Return a negative value if left comes '
        'first, positive if right comes first and zero if both keys match. Handle the '
        'entire unsigned range. Input gives two sequence and CPU pairs.',
        'Compare sequence 0 with the largest unsigned sequence. Why might subtracting '
        'the fields give the wrong sign?',
        'Use pointers to `const struct event`. Subtract the two comparison results for '
        'the first unequal field.'),

    'step-c115-5': _body(12,
        '#include <stdlib.h>\n' + _HOOK + 'int order(const void *, const void *);\n\n'
        'unsigned replay(struct event *events, unsigned n,\n'
        '                Hook hook, void *context)', 'events n hook context',
        'Implement `replay`. Use `qsort` with the supplied `order` to sort all events '
        'by sequence and CPU. Visit them in sorted order with the original context until '
        'the hook returns 0 or the array ends. Return the number of visits including the '
        'stopping event. Input gives the stopping CPU, then sequence and CPU pairs. The '
        'hook prints each visited pair and the driver prints the count last.'),

    'step-c116-2': _body(5,
        '#include <stddef.h>\nvoid offer(const char *data, size_t n);\n\n'
        'void resume(const char *data, size_t n, size_t sent)', 'data n sent',
        'Implement `resume`. Exactly `sent` of `n` bytes have reached the reader. Call '
        '`offer` once with the remaining byte range, even when it is empty. The driver '
        'supplies a valid starting count and a message. The test writer prints the '
        'offered length and bytes.',
        'Which offset and count correspond to `2 HELLO`?',
        'Advance the address by the number already delivered and reduce the length '
        'by the same amount.', result=None),

    'step-c116-3': _body(5, '#include <errno.h>\n\nconst char *decide(int error)', 'error',
        'Write `decide` for a failed write. Return `"retry"` for `EINTR`, `"wait"` for '
        '`EAGAIN` and `"stop"` for all other errors. The driver translates the input '
        'name to its error number.',
        'Which error means the receiver has to make space before progress is possible?',
        'Compare the supplied error with the symbolic constants from `errno.h`. Keep '
        'a default for errors you have not seen before.', result='""'),

    'step-c116-5': _body(15,
        """#include <sys/types.h>
#include <stddef.h>
#include <errno.h>
enum status { DONE, WAIT, STOP };
ssize_t attempt(const char *data, size_t n);

enum status flush(const char *data, size_t n, size_t *sent)""", 'data n sent',
        'Implement `flush`. Call `attempt` with the remaining suffix until `*sent` reaches '
        '`n`. Record every positive count in `*sent`. Retry `EINTR`, return `WAIT` for '
        '`EAGAIN` and `STOP` for zero progress or any other error. Return `DONE` on '
        'completion, including an already complete input. Keep all progress on every exit. '
        'Input gives the starting offset, message and script. Output gives status, final '
        'offset, call count and newly delivered bytes.', result='STOP'),

    # Decisions now span several calls. Leave the API and the test driver
    # visible but require the learner to choose the order of effects.
    'step-c117-2': _body(5, 'unsigned pages(unsigned n, unsigned i)', 'n i',
        'Implement `pages` for four workers. Divide `n` pages as evenly as possible. '
        'Give one spare page to each of the lowest worker IDs until none remain. Return '
        'the count for worker `i` (0–3). The driver prints all four counts for the input size.',
        'Try 2 pages and then 6. Which workers get the extras in each case?',
        'Find the common share with integer division and the number of extra pages '
        'with the remainder. Compare the worker ID with the latter.'),

    'step-c117-4': _body(6,
        'struct queue { int full, closed; };\nvoid wait_once(struct queue *q);\n\n'
        'void await_item(struct queue *q)', 'q',
        'Implement `await_item`. Return as soon as the queue has data or is closed. '
        'Otherwise call `wait_once(q)` to wait. Only the supplied helper changes the '
        'queue. The script uses `.` for no change, `D` for data and `X` for close. '
        'The driver reports the number of waits and the final state.',
        'For `..D`, how many wakeups happen before a read can proceed?',
        'Test both fields before sleeping and after each wakeup. A single `if` only '
        'tests them once.', result=None),

    'step-c118-2': _body(6,
        _SLOT + 'void announce(struct slot *s, memory_order order);\n\n'
        'void publish(struct slot *s, int n)', 's n',
        'Implement `publish`. Store the new packet length and call `announce` exactly '
        'once with release ordering to make the slot available. Input is the new length. '
        'The helper reports the length visible at that instant and the ordering it saw.',
        'If the reader acts immediately on the announcement, which write must already '
        'have happened?',
        'Set the ordinary length field before passing `s` and `memory_order_release` '
        'to the helper.', result=None),

    'step-c118-3': _body(9, _SLOT + '\nint read_once(struct slot *s, int *out)', 's out',
        'Implement `read_once`. Acquire the ready flag. If clear, return 0 with the slot '
        'and output unchanged. Otherwise copy the length through `out`, release the slot '
        'by clearing ready, and return 1. Use `atomic_load` and `atomic_store` or their '
        '`_explicit` forms so the checker can observe the handoff. Sequential consistency '
        'also works. Input gives ready and length. The driver tries twice with outputs '
        'initially −1.',
        'The producer may reuse the payload as soon as ready becomes zero. Where is '
        'your copy at that instant?',
        'Use an acquire load and a release store on the flag. Copy the ordinary field '
        'between them, and only on a successful read.'),

    'step-c118-5': _body(16,
        '#include <stdatomic.h>\nstruct ring { int data[3]; _Atomic unsigned head, tail; };\n\n'
        'int offer(struct ring *q, int value)', 'q value',
        'Write `offer` for a single producer. One of three slots must stay empty. If '
        'advancing tail would reach head, return 0 without changing the ring. Otherwise '
        'acquire head before reusing the current tail slot, store the value, publish '
        'the new tail with release ordering and return 1. Only the consumer changes '
        'head.\n\n'
        'Use `atomic_load` and `atomic_store` or their `_explicit` forms so the checker '
        'can observe the handoff. Sequential consistency also works. Input digits try '
        'to push a value and `-` requests a pop. The driver prints each outcome.',
        'In `123-` the third push must fail. Which index distinguishes the full ring '
        'from the empty one?',
        'Save the current tail and calculate its successor modulo three. Compare the '
        'successor to an acquired head, then write the current slot before releasing '
        'the successor.'),

    'step-c119-2': _body(5,
        '#include <stddef.h>\n\nsize_t reserve(size_t *cursor, size_t bytes)', 'cursor bytes',
        'Write `reserve` for a byte arena. Every request fits. Return the starting offset of '
        'the requested slice and advance `*cursor` past it. Input is the initial cursor and '
        'two positive sizes. The driver prints both slice starts and the final cursor.'),

    'step-c119-3': _body(6,
        '#include <stddef.h>\n\nint padding(size_t cursor, size_t align)', 'cursor align',
        'Write `padding`. Return the smallest nonnegative number of bytes to add to '
        'the cursor so the next offset is aligned. Support 1, 2, 4 and 8 only. Return '
        '−1 for any other alignment, including zero. Input gives cursor and alignment.'),

    'step-c119-4': _body(6,
        '#include <stdint.h>\n\nint try_bytes(uint64_t cap, uint64_t *used, uint64_t n)',
        'cap used n',
        'Implement `try_bytes`. Reject a zero-size request, a cursor beyond capacity '
        'or a request larger than the remaining space. Return 0 and leave the cursor '
        'unchanged on failure. Otherwise advance by `n` bytes and return 1. Input gives '
        'capacity, cursor and size, each an unsigned 64-bit value.'),

    'step-c120-2': _body(6,
        'struct packet { int id; };\n\nint handoff(struct packet **caller, struct packet **slot)',
        'caller slot',
        'Implement `handoff`. If the caller has a packet and the destination slot is '
        'empty, move the pointer, clear the caller’s copy and return 1. Otherwise leave '
        'both pointers unchanged and return 0. Input flags indicate whether the caller '
        'and slot start occupied. The driver prints status and both packet IDs, using '
        'zero for empty.'),

    'step-c120-3': _body(6, 'int scan(const int *status, int n, int *bad)', 'status n bad',
        'Implement `scan` over the `n` input statuses. Return the first negative value '
        'and store its zero-based position in `*bad`. If no status is negative, return 0 '
        'without touching `*bad`. The driver prints the return value and position, '
        'initially −1.'),

    'step-c120-4': _body(10,
        'int open_part(void);\nvoid release(int handle);\n\nint open_log(int handles[3])',
        'handles',
        'Implement `open_log`. Call `open_part` for each of three handles in order. '
        'On success leave them in the caller’s array and return 1. At the first −1, '
        'stop opening, call `release` once for each successful handle in reverse order '
        'and return 0. Input identifies the failed call (1–3), or 0 for success. The '
        'driver traces all releases.',
        'If the second open fails, which array elements contain live handles?',
        'Treat the failing index as a count of acquisitions. Decrement that count '
        'before looking up the next handle to close.'),

    'step-c121-1': _body(6,
        '#include <stdint.h>\n\nuint64_t total(const uint16_t *channel, const uint16_t *units, int n)',
        'channel units n',
        'Implement `total` as a reference scan. Sum the units belonging to channel 7 '
        'across all `n` entries. A million matching entries must fit. Input gives the '
        'number of matches and a common units value. The driver interleaves unrelated '
        'events so the arrays contain more entries than matches.'),

    'step-c121-3': _body(6, 'unsigned lines(unsigned n)', 'n',
        'Write `lines` for two separate arrays, each with `n` two-byte entries and its '
        'own 64-byte-aligned start. Return the total number of distinct 64-byte cache '
        'lines a full scan touches. The input ranges from 0 to one million entries.'),

    'step-c121-5': _body(16,
        'long long first_win(long long conversion, long long old, long long newer)',
        'conversion old newer',
        'Implement `first_win`. Input gives a one-time conversion cost, old cost per '
        'query and new cost per query in microseconds, each from 0 to one billion. '
        'Return the first positive query count where conversion plus all new queries '
        'is strictly cheaper than the old approach. Return −1 if that never happens. '
        'Use integer arithmetic and handle a tie exactly.'),

    'step-c122-2': _body(7,
        'int first_difference(const char *want, const char *got)', 'want got',
        'Write `first_difference` for two C strings. Return the zero-based position '
        'of the first unequal byte or −1 for identical strings. If one ends early, '
        'report the first missing position. Input gives expected and actual words.',
        'Compare `AB` with `ABC`. At which index does the first string’s terminator matter?',
        'Advance while the bytes match and are nonzero. Inspect the pair where you '
        'stopped before deciding whether to return the index.'),

    'step-c122-3': _body(6, 'int after(int total, int sent, int accepted)', 'total sent accepted',
        'Implement `after` for `total sent accepted`, all between 0 and one million. '
        'Return −1 if the previous count already exceeded the total or the new report '
        'exceeds the unsent suffix. Otherwise return the updated count. A zero report '
        'represents a stall.'),

    'step-c123-1': _body(7, 'const char *decide(int *balance, int kind, int amount)',
        'balance kind amount',
        'Implement `decide`. Kind 1 adds the amount and kind 2 removes it. Return '
        '`"INVALID"` for any other kind. Return `"REFUSED"` if the new balance would '
        'fall outside 0–65,535. Only on success store the new balance and return '
        '`"APPLIED"`. Input gives the starting balance, kind and amount. Balance and '
        'amount are in range and `int` holds every proposed result.', result='""'),

    'step-c123-2': _body(6,
        '#include <stdint.h>\n\nuint32_t sequence(const unsigned char *data)', 'data',
        'Implement `sequence`. Decode the first four bytes of the nine-byte event as '
        'an unsigned 32-bit little-endian integer. Ignore the other fields. Input is '
        'a complete event in hex. The driver prints the sequence number in decimal.',
        'If only byte 3 is set to `80` in hex, which bit of the result is set?',
        'Convert each byte to `uint32_t` before shifting it into its position. Keep '
        'the accumulator unsigned as you combine the fields.'),

    'step-c123-4': _body(6, 'const char *action(int failed, int full, int closed, int tail)',
        'failed full closed tail',
        'Write `action` for four inputs, a failure flag, a full flag, a closed flag '
        'and a tail byte count. A failure always means `"STOP"`. Otherwise drain a '
        'full slot with `"DRAIN"`. For an empty open queue return `"WAIT"`. Once '
        'closed and empty, return `"TAIL"` if bytes remain or `"DONE"` otherwise.',
        'What should happen when a complete record is waiting ahead of a truncated tail?',
        'Order the checks by which event takes priority. Only check the tail once '
        'the queue has closed and drained.', result='""'),

    'step-c123-5': _body(18,
        """#include <stdio.h>
struct event { unsigned seq, channel, kind, units; };
int next_event(struct event *e);
const char *apply(struct event e, unsigned balance[64]);

void consume(void)""", '',
        'Implement `consume` using the supplied `next_event` and `apply`. Start all '
        '64 balances at zero and retain them throughout the stream. For each complete '
        'event, call `apply` once and print `position sequence verdict` on its own line. '
        'Count from position 0 in arrival order, including refusals, invalid events '
        'and duplicate sequence numbers.\n\n'
        'Drain all complete events. On a negative final result, print `TAIL n` on its '
        'own line with the positive number of trailing bytes. Print nothing extra on '
        'a clean end.', result=None),
}
