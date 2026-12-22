"""Write complete programs early, with short interludes for unfamiliar syntax.

CHANGES only affects presentation. Existing drivers, tests and reference
answers stay identical. The bridges have new identities and separate checks.
"""
from textwrap import dedent


def _spec(signature, brief):
    if signature is None:
        return (brief + '\n\nStart with `#include <stdio.h>`. Write a complete C program with '
                '`int main(void)`. Read standard input, print only the requested line and return 0.')
    return (brief + '\n\nThe checker supplies `main` and prints the result. Include the declarations '
            'below and replace the final semicolon with your function body.\n\n'
            '```c\n' + signature + ';\n```')


def _write(minutes, signature, brief, *, theory=None, hints=None):
    # Keep the existing explanation and hints when they teach the same idea.
    change = dict(starter='', minutes=minutes, prompt=_spec(signature, brief))
    if theory:
        change['theory'] = theory
    if hints:
        change['hints'] = hints
    return change


CHANGES = {
    # First edit, then a function. A later program will need no outside caller.
    'step-c101-2': _write(4, 'int next_count(int ready, int change)',
        'Return the new count after applying one change. A negative change removes tasks. '
        'Input gives the current count and the change, both between −100 and 100. '
        'Predict the result of `3 -1` before running it.',
        theory='A function is a named calculation. For example, `int twice(int n) { return n * 2; }` '
               'takes an integer and returns an integer. The braces hold its instructions. '
               'The semicolon ends the return statement. The checker calls your function with '
               'two numbers. For `next_count(3, 2)`, `ready` starts at 3 and `change` at 2.',
        hints=['Write the function header and a pair of braces. Inside, try returning just the old count. '
               'Which inputs now give the wrong result?',
               'Add the signed change to the old count. A temporary value can be declared with `int proposed = …;`.']),
    'step-c101-3': _write(5, 'int next_count(int ready, int change)',
        'Four slots are available. Accept a whole group if it fits, including an exact fit. '
        'Return the new count on acceptance or the old count on refusal. Input gives the old count '
        '(0–4) and the arriving group size (0–100). Compare `3 1` with `3 2`.',
        theory='Compute a proposal before deciding whether to keep it. For example, `if (n <= 10) { … }` '
               'runs its block when n is at most 10. The opposite bound, at least 10, uses `>=`. '
               'A `return` inside the block ends the call. '
               'A second return after the braces handles the other case.'),
    'step-c101-4': _write(6, 'int allowed(int ready, int change, int capacity)',
        'Return 1 if a change would leave the queue between zero and capacity inclusive. Otherwise '
        'return 0. The three inputs are ready count, signed change and capacity, all between −100 '
        'and 100. Try emptying the queue exactly and then removing one too many.',
        hints=['Try the proposed counts −1, 0, capacity and capacity plus one.',
               'Use two comparisons joined by `&&`. The mathematical chain `0 <= x <= limit` '
               'would compare the first comparison’s 0 or 1 to the limit.']),
    'step-c101-5': _write(7, None,
        'Start with zero ready tasks. Read nonnegative wake-up counts separated by spaces or newlines '
        'until input ends. Print their total, or zero for empty input. The total fits an `int`. '
        'For `2 0 3` the running count goes 2, 2, 5. Print just `5`.',
        theory='A `while` loop checks its condition before each turn. In `while (scanf("%d", &n) == 1) '
               '{ … }`, each successful read stores an integer in `n` and runs the body once. '
               'The comparison checks how many numbers were read. A zero in the input still counts '
               'as a successful read. Declare `int n;` before the loop.',
        hints=['Which value must survive from one turn to the next? Initialize it before the loop.',
               r'Update the total inside the braces. Put `printf("%d\n", total);` after the loop.']),
    'step-c101-6': _write(12, None,
        'Model a scheduler with four slots. The ready count and refusal count both start at zero. '
        'Read signed changes (−100 to 100) until input ends. Accept an entire change if the new count '
        'would lie in 0–4. Otherwise leave it alone and count one refusal. Counts fit an `int`.\n\n'
        'Print final ready tasks and refusals separated by one space. For `3 2 -1`, the middle change '
        'is refused and the last succeeds. Print `2 1`. Empty input gives `0 0`.',
        theory='Build in two passes. Get the program to read the stream and print two counters. '
               'Then add the decision for each event. An `if (test) { … } else { … }` executes '
               'exactly one branch. You can define your earlier `allowed` function above `main` '
               'and call it for the decision.',
        hints=['Trace `4 1 -2 2`. When one more task arrives at a full queue, which count changes?',
               r'Check the proposed count before assigning it. After the loop use two integer conversions '
               r'in a single format string, `"%d %d\n"`.']),

    # Keep a first array to inspect and a first getchar loop to debug.
    'step-c102-2': _write(5, 'int lookup(int used, int index)',
        'The four stored IDs in order are 17, 52, 9 and 63. Only the first `used` entries are live. '
        'Given `used` (0–4) and a signed zero-based index, return its live ID or −1 if unavailable. '
        'Test both a stale entry and a negative index.',
        theory='Declare a local array with a length and an initializer, for example '
               '`int scores[3] = {6, 0, 9};`. A slot can still hold a number after its owner leaves. '
               'The live length determines which slots may be read.',
        hints=['For two live entries, which two indices are safe?',
               'Check both bounds before indexing. A negative index is outside the array even if `index < used`.']),
    'step-c102-3': _write(6, 'int wakeups(int used)',
        'The five recorded events are `1, 0, 1, 1, 0`. A 1 means wake, a 0 means sleep. '
        'Given a live length `used` from 0 to 5, count wakes in that prefix and return the count. '
        'Try lengths 2 and 3.',
        theory='A `for` loop groups the setup, test and advance. For example '
               '`for (int i = 0; i < 3; i++) { … }` visits 0, 1 and 2. The test runs before '
               'each turn. The `i++` adds one after the body. Choose your stopping point using '
               'the live length.'),
    'step-c102-5': _write(6, None,
        'Read a byte stream until end of input. Each comma separates time slots. Print the number '
        'of slots, including empty ones. Empty input has one slot. `W,,S` has three. '
        'All other bytes, including newlines, are ordinary data. The count fits an `int`.'),
    'step-c102-6': _write(11, None,
        'Keep the first four bytes in arrival order. Count each later byte as dropped. Read until '
        'end of input. The count fits an `int`. Print the dropped count, a space and the saved bytes '
        'followed by a newline. For empty input print 0. For `WSWSWW` print `2 WSWS`. '
        'Punctuation is data too.',
        theory='A four-byte recorder can use `unsigned char events[4]`. A separate count says '
               'which slots contain real bytes. If two are full, slot 2 is free. '
               'Keep the result of `getchar()` in an `int` until you have checked for `EOF`. '
               'Print one saved byte with `putchar(events[i]);`.'),

    # Isolate each pointer decision before combining two independent output writes.
    'step-c103-2': _write(6, '#include <stddef.h>\nint total(const int *p, size_t n)',
        'Return the sum of the first `n` samples in the supplied array. Return zero for an empty '
        'prefix. Input is `n` (0–4). The driver supplies `6, 0, 9, 5, 77`. The last value is a '
        'guard outside the recording. Index the array passed to you.',
        theory='A function receiving an array uses a pointer to its first element. `p[i]` still '
               'selects one sample. `const` prevents changing the samples through this pointer. '
               'The count arrives separately. Use `size_t` from `<stddef.h>` for the count '
               'and the loop index so their types match.'),
    'step-c103-3': _write(7,
        '#include <stddef.h>\nconst unsigned char *find(const unsigned char *p, size_t n,\n'
        '                          unsigned char wanted)',
        'Return the address of the first matching byte among the first `n` bytes, or `NULL` '
        'when missing. The driver holds `87, 0, 83, 87` followed by guard byte 88. '
        'Input gives `n` (0–4) and the wanted byte (0–255). The driver prints the zero-based '
        'position or `missing`. A zero byte is ordinary data.',
        theory='For a byte pointer `p`, `p + 2` points two bytes further along and `p[2]` '
               'reads that byte. A pointer result can refer back to the caller’s storage. '
               '`NULL` from `<stddef.h>` signals absence. Check the boundary before any read.',
        hints=['Try a repeated byte and an empty prefix. When is the first moment the answer is known?',
               'Return an address such as `&p[i]` on a match. If the loop finishes, there was no match.']),
    'step-c103-4': _write(7, '#include <stddef.h>\nint number(const char *p, size_t n)',
        'Read exactly the first `n` characters as decimal digits. Return their value or −1 if '
        'any character in that prefix is invalid. This step gives an empty prefix the value zero. '
        'Input is `n` (0–5) and a word at least that long. `3 123Hz` means 123.',
        theory='A digit arrives as a character. After checking that it is between `\'0\'` and '
               '`\'9\'` inclusive, subtract `\'0\'` to get its numeric value. '
               'When 7 follows 12, the existing digits shift up one decimal place to make 127.'),
    'step-c103-5': _write(5, 'int fits(unsigned value, unsigned digit)',
        'Input is a prefix from 0 to 65535 and a digit from 0 to 9. Return 1 if appending that '
        'digit in decimal keeps the result within 0–65535. Otherwise return 0. '
        'Decide before multiplying. Compare `6553 5` with `6553 6`.',
        theory='An unsigned 16-bit integer holds values from 0 to 65535. Divide the largest '
               'allowed value by ten on paper. The quotient tells you where a prefix becomes '
               'borderline and the remainder tells you which final digits still fit.'),
    'step-c103-6': _write(12,
        '#include <stddef.h>\n#include <stdint.h>\nint parse_rate(const char *p, size_t n, uint16_t *out)',
        'Parse exactly `n` characters. Require at least one decimal digit, allow leading zeros '
        'and reject other characters or a value above 65535. On success write the number through '
        '`out` and return 1. On any failure return 0 and preserve the old value.\n\n'
        'Input gives `n` followed by a word of at least `n` and at most 1023 characters. The driver '
        'prints status and final value, initially 91. Compare `4 4800X` with `5 4800X`.',
        theory='A long run of zeros can represent a small number. Check the running value '
               'before each multiplication. `uint16_t` from `<stdint.h>` holds the final result. '
               'Keep the candidate in a local variable until every character has passed.',
        hints=['Separate two decisions. Is this a digit? Would it still fit after you append it?',
               'Use the previous prefix test inside the loop. A single store through `out` after '
               'the loop protects the caller from a bad final digit.']),

    # Keep the first field assignment and mask exercise as short repairs.
    'step-c104-2': _write(5,
        'enum Command { SET_LEVEL = 1, SET_LIMIT = 2 };\nint known(unsigned kind)',
        'Given a command byte (0–255), return 1 for either named command and 0 for all others. '
        'Use the names in your check. Try the first unassigned value above the two commands.'),
    'step-c104-4': _write(4, 'unsigned priority(unsigned packed)',
        'Input is one unsigned byte (0–255). The lowest five bits are a channel. '
        'Return the upper three bits as an unsigned priority from 0 to 7. Compare 31 with 32.'),
    'step-c104-5': _write(5, 'unsigned sample(unsigned low, unsigned high)',
        'Read a low byte and a high byte, each 0–255. Return the 16-bit unsigned value '
        'they represent in little-endian order. Input `2 1` represents 258.'),
    'step-c104-6': _write(14,
        '#include <stddef.h>\nenum Command { SET_LEVEL = 1, SET_LIMIT = 2 };\n'
        'struct Frame { unsigned kind, channel, priority, sample; };\n'
        'int decode(const unsigned char *p, size_t n, struct Frame *out)',
        'Input is `n` (0–4) and that many decimal bytes. Reject a short frame or any command '
        'other than 1 or 2. Return 0 on rejection and preserve all four fields.\n\n'
        'For a valid frame, store byte 0 as `kind`. The low five bits of byte 1 give the channel, '
        'the high three give priority. Bytes 2 and 3 hold a little-endian sample. Store the frame '
        'and return 1. The driver prints status then the four fields, initially `9 8 7 6`.'),

    # Explicit lengths, then destination capacity and overlap.
    'step-c105-2': _write(4, '#include <string.h>\nint check(const char *p, size_t n)',
        'Return 1 if the letter B occurs in the first `n` bytes and 0 otherwise. Input is `n` '
        '(0–5). The bytes are A, digit 0, zero byte, B, zero byte. Look across embedded zeros.',
        theory='`strchr` stops at the string terminator. A device message can continue beyond it. '
               'Use an operation that accepts an explicit byte count.',
        hints=['Compare the first three bytes with the first four. B is in only one of these ranges.',
               'Use `memchr` with the byte `\'B\'`. Test its result against `NULL`.']),
    'step-c105-3': _write(8,
        '#include <string.h>\nint order(const char *a, size_t an, const char *b, size_t bn)',
        'Return −1, 0 or 1 for a range that comes before, equals or follows the other. Compare '
        'unsigned bytes in order through the shorter range. On a tie, put the shorter range first. '
        'Input gives a length and a word for each range. Ignore characters beyond its stated length.'),
    'step-c105-5': _write(7, '#include <stdio.h>\nint label(char *dst, size_t cap, unsigned mixer)',
        'Use `snprintf` to format `mix-` followed by the unsigned decimal mixer number. '
        'Stay within `cap` bytes. Return 1 only for a complete terminated label, or 0 on '
        'error or truncation. Input gives capacity (0–32) and mixer number. The driver prints '
        '`ok` followed by the complete label, or `short`.',
        theory='`snprintf(dst, cap, format, value)` reports the visible length it wanted. '
               'Use `%u` to print an unsigned number. A negative result means an error. '
               'If capacity is positive, the final zero byte uses one slot.'),
    'step-c105-6': _write(11,
        '#include <string.h>\nint append(char *dst, size_t cap, const char *src)',
        'Both arguments are valid C strings and the destination already fits in `cap` bytes. '
        'Append the source including its terminator and return 1 if it fits. Otherwise return 0 '
        'without changing any bytes. Source and destination may overlap.\n\n'
        'The driver starts with `fx` in nine bytes. It prints status and current label after '
        'each word. Use `=` for self-append and `-` for an empty suffix.',
        theory='`strlen` counts visible bytes before the zero. Trace the source and destination '
               'ranges when appending a string to itself. Its old terminator sits at the first '
               'destination position.'),

    # The signed-difference repair still introduces promotions.
    'step-c106-2': _write(5, '#include <stddef.h>\nint valid(int found, size_t count)',
        'Input gives a signed search result followed by an unsigned count. Return 1 exactly when '
        'the result is a valid zero-based index below the count. Return 0 for every negative '
        'result, even when count is the largest possible size.',
        hints=['Compare a failure code of −2 with a count of `SIZE_MAX`. Can converting early '
               'make the error look like a valid position?',
               'Test the sign first. On success compare the converted index with the element count.']),
    'step-c106-3': _write(5, '#include <stdint.h>\nint set_channel(unsigned value, uint16_t *out)',
        'Input is an unsigned integer. If it fits in 16 bits, store it in `*out` and return 1. '
        'Otherwise leave `*out` untouched and return 0. The driver prints the status and '
        'channel, initially 88.'),
    'step-c106-4': _write(6,
        '#include <stddef.h>\n#include <stdint.h>\nint fits(size_t count, size_t bytes)',
        'Given an item count and bytes per item, return 1 if the mathematical product fits '
        'in `size_t` and 0 otherwise. Allow either input to be zero. Avoid overflow and division by zero.'),
    'step-c106-5': _write(6,
        '#include <stddef.h>\nint inside(size_t total, size_t offset, size_t length)',
        'Input gives total bytes, offset and length. Return 1 for a slice lying entirely inside '
        'the buffer and 0 otherwise. An empty slice at the end is valid. An offset past the end '
        'is always invalid. Handle values up to the largest `size_t`.',
        hints=['Check the start before working out how much space remains.',
               'After proving the offset fits, compare the length with the bytes left after it.']),
    'step-c106-6': _write(12,
        '#include <stddef.h>\n#include <stdint.h>\nint layout(size_t width, size_t height,\n'
        '           size_t stride, size_t bytes)',
        'Input is width and height in pixels, stride and capacity in bytes. Rows start at offsets '
        '0, stride, twice stride and so on. Each pixel uses two bytes. Return 1 if both dimensions '
        'are positive, one row fits in a stride and all pixels fit in the buffer. Otherwise '
        'return 0. The final row needs no trailing padding. Avoid overflow even near `SIZE_MAX`.'),
}


def _bridge(unit, name, before, previous, skill, title, minutes, theory, brief, signature,
            hints, explain, solution, cases, driver=''):
    skill = f'{unit}.{skill}'
    return dict(id=f'bridge-{unit.lower()}-{name}', unit=unit, stepTopic=unit,
                before=before, requires=[previous], project=False, guided=False,
                title=title, skill=skill, evidence={skill: ['implementation']},
                type='Practice', kind='code', minutes=minutes, difficulty='Foundation',
                privateChecks=True, theory=theory, prompt=_spec(signature, brief),
                hints=hints, explain=explain, starter='',
                solution=dedent(solution).strip()+'\n', harness=dedent(driver).strip()+'\n' if driver else '',
                cases=cases, examples=cases[:1])


def _marker_cases():
    for title, data, marker, cap in [
        ('Two separators', b'A,B,C', 44, 3),
        ('No space at all', b',,A', 44, 0),
        ('Exactly full', b';;A;', 59, 3),
        ('Count beyond capacity', b'A,,B,,,', 44, 2),
        ('Every byte', b'@@@@', 64, 4),
        ('Embedded zero', b'\x00\x01\x00\x00', 0, 4),
        ('No matches', b'abc', 255, 2),
        ('Zero bytes', b'', 0, 1),
        ('High byte', bytes((255, 0, 1, 255)), 255, 1),
        ('Full input', b'0'*15 + b',', 44, 4),
    ]:
        found = [i for i, byte in enumerate(data) if byte == marker]
        result = [len(found), *(found[:cap] + [99]*5)[:5]]
        yield title, ' '.join(map(str, (len(data), marker, cap, *data))), ' '.join(map(str, result))


def _field_cases():
    for title, data in [
        ('After the first comma', b'A,B,C'), ('Empty prefix', b',AB'),
        ('Empty suffix', b'AB,'), ('Both empty', b','), ('Nothing at all', b''),
        ('Missing comma', b'ABC'), ('Another separator', b';:;'),
        ('Zero before comma', b'\0,\xff'), ('Zero in suffix', b'A,\0,'),
        ('Two separators', b',,'), ('Last byte', b'X'*15+b','),
    ]:
        left, sep, right = data.partition(b',')
        result = f'{len(left)+1} {len(right)}' if sep else 'missing 99'
        yield title, ' '.join(map(str, (len(data), *data))), result


def _wire_cases():
    for title, old, new in [
        ('Distinct byte positions', 0x12345678, 0x10203040),
        ('High bit in old word', 0x80000000, 1),
        ('High bit in replacement', 0, 0x80000000),
        ('Full word', 0xffffffff, 0),
        ('Every output bit', 0, 0xffffffff),
        ('Same value', 0x102, 0x102),
        ('Zero in the middle', 0xff0000ff, 0x01000203),
        ('Second byte', 0x0000ff00, 0x001f0000),
        ('Third byte', 0x00ab0000, 0x0000cd00),
    ]:
        before = (new, *old.to_bytes(4, 'little'))
        after = (old, *new.to_bytes(4, 'little'), 99)
        yield title, ' '.join(map(str, before)), ' '.join(map(str, after))


def _label_cases():
    for title, d, cap, s, n in [
        ('Forward overlap', 1, 4, 0, 3), ('Backward overlap', 4, 4, 5, 3),
        ('No room for zero', 0, 3, 4, 3), ('Empty name', 5, 1, 8, 0),
        ('No storage', 8, 0, 0, 0), ('Embedded zero', 0, 7, 1, 4),
        ('Leading zero', 5, 3, 3, 1), ('Zero just outside', 4, 4, 0, 3),
        ('Zero at the end', 5, 3, 2, 2), ('Same location', 0, 3, 0, 2),
        ('Spare bytes', 1, 7, 7, 1), ('Last slot', 7, 1, 0, 0),
    ]:
        data = 'ABC.EFGH'
        source = data[s:s+n]
        valid = n < cap and '.' not in source
        if valid:
            data = data[:d] + source + '.' + data[d+n+1:]
        yield title, f'{d} {cap} {s} {n}', f'{int(valid)} {data}'


def _row_cases():
    limit = 2**64-1  # size_t on the course's 64-bit Linux target
    for title, row, stride, available in [
        ('Two complete rows', 6, 8, 14), ('One byte short', 6, 8, 13),
        ('Last row needs no padding', 3, 100, 3), ('Just short', 5, 6, 4),
        ('Tightly packed', 3, 3, 15), ('Partial next row', 3, 3, 17),
        ('Overlapping rows', 8, 7, 100), ('Zero stride', 1, 0, 10),
        ('Empty row', 0, 2, 8), ('All zero', 0, 0, 0),
        ('Every byte', 1, 1, limit), ('Largest stride', 1, limit, limit),
        ('Exact final byte', 1, limit-1, limit), ('Largest row', limit, limit, limit),
    ]:
        # Unbounded Python integers can account for the omitted padding directly.
        count = (available + stride - row) // stride if 0 < row <= stride else 0
        yield title, f'{row} {stride} {available}', str(count)


def tasks(catalogue):
    """Extra steps have independent identifiers so frozen projects stay valid."""
    yield _bridge('C101', 'slices', 'step-c101-5', 'step-c101-4', 5,
        'Write a whole time-slice calculator', 8,
        r'Begin with the header and an empty `main`. Declare `int ticks;` inside the braces. '
        r'`scanf("%d", &ticks)` reads an integer into that variable. Its return value tells you '
        r'how many integers it read. Use `printf("%d %d\n", a, b);` to print two integers. '
        r'The `\n` ends the line. For nonnegative integers `/` gives whole groups and `%` the remainder.',
        'The scheduler gives a task four ticks per full turn. Read one integer from 0 to 120. '
        'Print how many full turns fit and how many ticks remain, separated by one space. '
        'For 11 ticks the two full turns use eight ticks and leave three.',
        None,
        ['Sketch one line of output for 3, 4 and 5 ticks. Which value resets at 4?',
         'Read with `if (scanf("%d", &ticks) != 1) return 1;`. Compute both results from '
         'the original count before printing.'],
        'Dividing 11 by four gives two complete turns. The remainder is three. '
        'You can check the result by multiplying the turn count by four and adding the remainder.',
        r"""
        #include <stdio.h>
        int main(void) {
            int ticks;
            if (scanf("%d", &ticks) != 1) return 1;
            int full = ticks / 4;
            int left = ticks % 4;
            printf("%d %d\n", full, left);
            return 0;
        }
        """,
        [('Two turns and a tail', '11', '2 3'), ('Idle', '0', '0 0'), ('First tick', '1', '0 1'),
         ('Partial turn', '3', '0 3'), ('Exact turn', '4', '1 0'), ('Next tick', '5', '1 1'),
         ('Two ticks left', '10', '2 2'), ('Full budget', '120', '30 0')])

    yield _bridge('C102', 'marks', 'build-c102', 'step-c102-6', 5,
        'Record separator positions', 11,
        'An array parameter lets you use the caller’s storage. For example, writing `out[1]` '
        'changes the second entry the caller will see. `const` protects the input from changes '
        'through that parameter. Use `size_t` from `<stddef.h>` for nonnegative counts and indices. '
        'The function receives each array’s size separately.',
        'Return the number of times `marker` appears among the first `n` bytes. Store the first '
        '`cap` matches, or as many as exist, as zero-based indices in `out`. Keep counting '
        'after storage fills. Leave all other entries alone.\n\n'
        'Input is `n` (0–16), marker (0–255), `cap` (0–4), then `n` decimal bytes. '
        'Output is the count and five slots, initially 99 each. The fifth is always a guard.',
        '#include <stddef.h>\nsize_t marks(const unsigned char data[], size_t n, unsigned char marker,\n'
        '             size_t out[], size_t cap)',
        ['Try marker 44 on three commas with room for one index. Which two counts differ?',
         'As you encounter each match, the number already found identifies its output position. '
         'Check that position before writing.'],
        'The count tracks all matches, even when no more positions fit. This same distinction '
        'lets a field splitter detect when its caller supplied too few slots.',
        """
        #include <stddef.h>
        size_t marks(const unsigned char data[], size_t n, unsigned char marker,
                     size_t out[], size_t cap) {
            size_t found = 0;
            for (size_t i = 0; i < n; ++i) {
                if (data[i] == marker) {
                    if (found < cap) out[found] = i;
                    ++found;
                }
            }
            return found;
        }
        """, list(_marker_cases()), r"""
        #include <stdio.h>
        int main(void) {
            unsigned char data[17] = {0}, marker;
            size_t n, cap, out[5] = {99, 99, 99, 99, 99};
            if (scanf("%zu%hhu%zu", &n, &marker, &cap) != 3 || n > 16 || cap > 4) return 1;
            for (size_t i = 0; i < n; ++i)
                if (scanf("%hhu", &data[i]) != 1) return 1;
            data[n] = marker;
            size_t count = marks(data, n, marker, out, cap);
            printf("%zu", count);
            for (size_t i = 0; i < 5; ++i) printf(" %zu", out[i]);
            putchar('\n');
        }
        """)

    yield _bridge('C103', 'fields', 'step-c103-4', 'step-c103-3', 2,
        'Borrow the bytes after a comma', 10,
        'A slice needs a starting address and a length. A pointer into the caller’s buffer '
        'remains usable while that buffer exists. An empty suffix may start at `p + n`. '
        'That address marks a boundary and must never be read as another byte.',
        'Find the first comma (byte 44) in `n` bytes. Return a pointer to the start of the '
        'suffix after it and store the suffix length through `length`. Keep later commas and '
        'zero bytes as data. If there is no comma, return `NULL` and leave the length alone.\n\n'
        'Input is `n` (0–16) and `n` decimal bytes. The driver prints the returned position '
        'or `missing`, then the length, initially 99. Compare a final comma with a missing comma.',
        '#include <stddef.h>\nconst unsigned char *suffix(const unsigned char *p, size_t n, size_t *length)',
        ['In `A,B,C`, which byte starts the suffix? How many bytes remain?',
         'Let the first suffix index be one past the first comma. Subtract that index from '
         'the live length and return an address in the original array.'],
        'A final comma creates a present but empty suffix. The end pointer carries this '
        'distinction. A null result identifies an absent separator.',
        """
        #include <stddef.h>
        const unsigned char *suffix(const unsigned char *p, size_t n, size_t *length) {
            for (size_t i = 0; i < n; ++i) {
                if (p[i] == ',') {
                    size_t first = i + 1;
                    *length = n - first;
                    return p + first;
                }
            }
            return NULL;
        }
        """, list(_field_cases()), r"""
        #include <stdio.h>
        int main(void) {
            unsigned char data[17] = {0};
            size_t n, length = 99;
            if (scanf("%zu", &n) != 1 || n > 16) return 1;
            for (size_t i = 0; i < n; ++i)
                if (scanf("%hhu", &data[i]) != 1) return 1;
            data[n] = ',';
            const unsigned char *result = suffix(data, n, &length);
            if (!result) printf("missing %zu\n", length);
            else {
                size_t i = 0;
                while (i <= n && data + i != result) ++i;
                if (i > n) puts("outside the live range");
                else printf("%zu %zu\n", i, length);
            }
        }
        """)

    yield _bridge('C103', 'pair', 'build-c103', 'step-c103-6', 7,
        'Publish two settings together', 14,
        '`bool` from `<stdbool.h>` represents true or false. A declaration ending in a '
        'semicolon lets you call a function defined elsewhere. The driver implements `read_limit`. '
        'It accepts one or more decimal digits worth 0–65535, including leading zeros. It returns '
        '`true` and writes the value on success, or `false` without a write on failure. '
        'Pass the address of a local variable when you need a temporary result.',
        'Implement `parse_pair` for `channel=units` using exactly the first `n` bytes. Include the '
        'declaration of `read_limit` and let the driver provide its body. Use the first equals sign '
        'as the separator.\n\n'
        '- Return 1 for a missing separator or invalid channel.\n'
        '- Return 2 for invalid units, including any extra separator.\n'
        '- Return 0 on success and store both values. On failure preserve both outputs.\n\n'
        'Input is `n` and a word of 1–64 characters, at least `n` long. An empty prefix is legal '
        'input but cannot form a pair. Output is status, channel and units, initially 19 and 23. '
        'Try `4 7=12x` and `5 7=12x`.',
        '#include <stdbool.h>\n#include <stddef.h>\n#include <stdint.h>\n'
        'bool read_limit(const unsigned char *p, size_t n, uint16_t *out);\n'
        'int parse_pair(const unsigned char *p, size_t n, uint16_t *channel, uint16_t *units)',
        ['Mark the equals sign in `07=0120`. What are the two start addresses and lengths?',
         'Check the separator first. Call `read_limit` once for each slice with separate local '
         'outputs. Copy both values to the caller only after both calls succeed.'],
        'Writing directly into the channel output lets a bad units field leave half a change. '
        'Two local values keep the caller’s state intact until the entire request is valid.',
        """
        #include <stdbool.h>
        #include <stddef.h>
        #include <stdint.h>
        bool read_limit(const unsigned char *p, size_t n, uint16_t *out);
        int parse_pair(const unsigned char *p, size_t n, uint16_t *channel, uint16_t *units) {
            size_t split = 0;
            while (split < n && p[split] != '=') ++split;
            uint16_t a, b;
            if (split == n || !read_limit(p, split, &a)) return 1;
            if (!read_limit(p + split + 1, n - split - 1, &b)) return 2;
            *channel = a;
            *units = b;
            return 0;
        }
        """,
        [('Two numbers', '5 7=120', '0 7 120'), ('Late failure', '5 7=12x', '2 19 23'),
         ('Ignore suffix', '4 7=12x', '0 7 12'), ('Leading zeros', '7 07=0120', '0 7 120'),
         ('Two zeros', '3 0=0', '0 0 0'), ('Both limits', '11 65535=65535', '0 65535 65535'),
         ('First too large', '7 65536=3', '1 19 23'), ('Last too large', '7 6=65536', '2 19 23'),
         ('Both bad', '3 x=y', '1 19 23'), ('No prefix', '0 4=5', '1 19 23'),
         ('No separator', '2 45=6', '1 19 23'), ('No first field', '2 =7', '1 19 23'),
         ('No last field', '2 7=', '2 19 23'), ('Extra field', '5 1=2=3', '2 19 23'),
         ('Signed units', '4 0=-1', '2 19 23'), ('Long zeros', '15 0000000000008=1', '0 8 1')],
        r"""
        #include <stdio.h>
        #include <string.h>
        bool read_limit(const unsigned char *p, size_t n, uint16_t *out) {
            if (n == 0) return false;
            uint32_t value = 0;
            for (size_t i = 0; i < n; ++i) {
                if (p[i] < '0' || p[i] > '9') return false;
                value = value * 10 + (p[i] - '0');
                if (value > UINT16_MAX) return false;
            }
            *out = (uint16_t)value;
            return true;
        }
        int main(void) {
            char word[65];
            size_t n;
            uint16_t channel = 19, units = 23;
            if (scanf("%zu%64s", &n, word) != 2 || n > strlen(word)) return 1;
            int status = parse_pair((const unsigned char *)word, n, &channel, &units);
            printf("%d %u %u\n", status, (unsigned)channel, (unsigned)units);
        }
        """)

    yield _bridge('C104', 'wire', 'build-c104', 'step-c104-6', 7,
        'Replace a sequence number on the wire', 12,
        'A four-byte number can use the highest bit of a 32-bit word. A byte usually becomes '
        'a signed `int` before a shift. Convert to `uint32_t` before moving a byte into the '
        'highest eight bits. To extract a byte from an unsigned word, shift it down and keep '
        'the lowest eight bits.',
        'Replace a four-byte little-endian sequence number with `incoming` and return its old '
        'value. The lowest-address byte has weight one. Access the buffer as bytes, even if '
        'it begins at an odd address. Preserve the guard after it.\n\n'
        'Input is `incoming` (0–4294967295) and four original decimal bytes. Output is the old '
        'value, the four new bytes and guard byte 99.',
        '#include <stdint.h>\nuint32_t exchange(unsigned char p[4], uint32_t incoming)',
        ['Sketch the four byte weights. How far must the byte in slot 3 move?',
         'For position i, save the old byte before the write. Shift by `8 * i` places in opposite '
         'directions when decoding and encoding.'],
        'Each byte belongs to one group of eight bits. An unsigned 32-bit temporary preserves '
        'the highest group even when its first bit is set.',
        """
        #include <stdint.h>
        uint32_t exchange(unsigned char p[4], uint32_t incoming) {
            uint32_t old = 0;
            for (unsigned i = 0; i < 4; ++i) {
                old |= (uint32_t)p[i] << (8 * i);
                p[i] = (unsigned char)(incoming >> (8 * i));
            }
            return old;
        }
        """, list(_wire_cases()), r"""
        #include <inttypes.h>
        #include <stdio.h>
        int main(void) {
            uint32_t incoming;
            _Alignas(uint32_t) unsigned char bytes[6] = {88, 0, 0, 0, 0, 99};
            if (scanf("%" SCNu32, &incoming) != 1) return 1;
            for (int i = 1; i <= 4; ++i)
                if (scanf("%hhu", &bytes[i]) != 1) return 1;
            uint32_t old = exchange(bytes + 1, incoming);
            if (bytes[0] != 88) return 1;
            printf("%" PRIu32, old);
            for (int i = 1; i <= 5; ++i) printf(" %u", (unsigned)bytes[i]);
            putchar('\n');
        }
        """)

    yield _bridge('C105', 'label', 'build-c105', 'step-c105-6', 6,
        'Make a label from a byte range', 10,
        'A counted range might have no terminator at all. A label needs exactly one at its '
        'end. When both use the same buffer, even writing the terminator can destroy a byte '
        'you still need to read.',
        'Copy exactly `n` bytes from `src` to `dst` and append a zero byte. The ranges may overlap. '
        'Return 1 on success and leave every other byte untouched. Return 0 without changing '
        'anything if the source range contains a zero or if the result including its terminator '
        'exceeds capacity.\n\n'
        'The eight-byte starting buffer is `ABC.EFGH`, where the dot means a zero byte. '
        'Input gives destination offset, capacity, source offset and length. Both ranges fit '
        'in the buffer. The driver prints status and all eight bytes, showing zeros as dots.',
        '#include <string.h>\nint copy_label(char *dst, size_t cap, const char *src, size_t n)',
        ['Try copying ABC one place right. Which value would a forward byte loop read second?',
         'Check capacity and scan with `memchr` before changing the buffer. Use an overlap-safe '
         'copy, then write the new terminator.'],
        'The length describes the source bytes exactly. Counting one extra byte on the read '
        'would copy unrelated storage. Only the destination needs the new zero.',
        r"""
        #include <string.h>
        int copy_label(char *dst, size_t cap, const char *src, size_t n) {
            if (n >= cap || memchr(src, 0, n)) return 0;
            memmove(dst, src, n);
            dst[n] = '\0';
            return 1;
        }
        """, list(_label_cases()), r"""
        #include <stdio.h>
        int main(void) {
            char data[] = "ABC\0EFGH";
            size_t d, cap, s, n;
            if (scanf("%zu%zu%zu%zu", &d, &cap, &s, &n) != 4 ||
                d > 8 || s > 8 || cap > 8-d || n > 8-s) return 1;
            int status = copy_label(data + d, cap, data + s, n);
            printf("%d ", status);
            for (int i = 0; i < 8; ++i) putchar(data[i] ? data[i] : '.');
            putchar('\n');
        }
        """)

    yield _bridge('C106', 'rows', 'step-c106-6', 'step-c106-5', 5,
        'Count whole rows without wrapping', 9,
        'The stride is the distance in bytes between row starts. A row uses six bytes and '
        'starts every eight bytes. Two rows cover bytes 0–5 and 8–13. Only 14 bytes are '
        'required because the final row needs no trailing padding.',
        'Given row length, stride and available bytes, return the maximum number of complete '
        'rows that fit. The first starts at offset zero. Return 0 for an empty row or a stride '
        'shorter than one row. All three inputs range from 0 through `SIZE_MAX`. Avoid wrap '
        'and division by zero. Compare `6 8 13` with `6 8 14`.',
        '#include <stddef.h>\n#include <stdint.h>\n'
        'size_t rows(size_t row, size_t stride, size_t available)',
        ['First decide whether even one row fits. How many extra bytes does each additional row require?',
         'Reserve the first row by subtraction. Divide the remaining bytes by the positive stride '
         'to count additional rows.'],
        'The first complete row accounts for exactly its own length. Every additional row '
        'requires one more stride. Reserving a positive length also makes room to add one '
        'to the quotient safely.',
        """
        #include <stddef.h>
        #include <stdint.h>
        size_t rows(size_t row, size_t stride, size_t available) {
            if (row == 0 || stride < row || row > available) return 0;
            return 1 + (available - row) / stride;
        }
        """, list(_row_cases()), r"""
        #include <stdio.h>
        int main(void) {
            size_t row, stride, available;
            if (scanf("%zu%zu%zu", &row, &stride, &available) != 3) return 1;
            printf("%zu\n", rows(row, stride, available));
        }
        """)


def _gate_cases():
    for label, start, cap, changes in [
        ('Two refusals', 2, 5, (3, 1, -4, -2, 1)),
        ('No arrivals', 6, 9, ()),
        ('Departure first', 8, 10, (-3, -5, 2)),
        ('Reach both limits', 0, 4, (4, -4, 4, -4)),
        ('First group refused', 3, 3, (1, 2, -2, 2)),
        ('Too many leave', 0, 2, (-1, 1, -2, -1)),
        ('Zero is an event', 1, 1, (0, 0, 1, 0)),
        ('No partial admission', 7, 10, (4, -3, 6)),
        ('Peak in the middle', 40, 100, (30, 20, -50, -25)),
        ('Full range', 100, 100, (-100, 100, -100, -1)),
        ('Keep reading after refusal', 1, 2, (-2, 1, -1, 1, 3, -1, -1)),
        ('Late refusal', 1, 100, (1,)*99 + (1,)),
    ]:
        occupancy = [start]
        refused = []
        for position, delta in enumerate(changes, 1):
            proposed = occupancy[-1] + delta
            if 0 <= proposed <= cap:
                occupancy.append(proposed)
            else:
                refused.append(position)
        data = ' '.join(map(str, (start, cap, *changes)))
        result = f'{occupancy[-1]} {max(occupancy)} {refused[0] if refused else 0}\n'
        yield label, data, result


def strengthen(task):
    """Keep C101's exhaustive fits check and also grade the whole event stream."""
    marker = '    puts("Checks complete");'
    if task['id'] != 'build-c101' or task['harness'].count(marker) != 1:
        raise ValueError('Expected the C101 independent build and its fits checks')
    driver = """    int count, capacity;
    if (scanf("%d%d", &count, &capacity) != 2 ||
        capacity < 1 || capacity > 100 || count < 0 || count > capacity) return 1;
    return run_gate(count, capacity);"""
    cases = list(_gate_cases())
    return dict(
        task, version=task['version']+1, title='Report a stadium gate shift', minutes=16,
        theory='The head count can fall after a busy spell. The peak remembers the largest '
               'crowd. A third number records when the first group had to turn back. '
               'Predict all three at the end of a shift that starts full and finishes empty.',
        prompt="""Write both functions in one file. The checker supplies `main` and reads the initial count and capacity. Your `run_gate` reads the remaining numbers and prints the report.

```c
#include <stdio.h>
int fits(int count, int change, int capacity);
int run_gate(int count, int capacity);
```

Replace each final semicolon with a function body. Capacity is 1–100. The initial count is between zero and capacity. Read up to 100 signed changes (−100 to 100) until input ends.

- `fits` returns 1 if applying the whole change would keep the count between zero and capacity inclusive. Otherwise return 0.
- `run_gate` processes changes in order. Apply a change if it fits. Otherwise refuse the entire change and continue. Number events from 1, including zeros and refusals.
- Print the final count, peak count including the starting crowd, and first refusal position (0 if none). Separate the three integers with spaces and return 0.

For `2 5 3 1 -4 -2 1`, start at 2 with capacity 5. Events 2 and 4 fail. Print `2 5 2`.""",
        hints=['Trace `8 10 -3 -5 2`. How big was the crowd before the very first event?',
               'The event number advances after every read. Save it on a refusal only if the '
               'first-refusal variable still holds zero. Update the peak only from accepted counts.'],
        explain='The initial count is already a candidate for the peak. Every input has a position, '
                'including a refusal. Remembering the first such position lets later changes '
                'affect the crowd without rewriting that part of the report.',
        solution='#include <stdio.h>\n\n' + task['solution'].strip() + '\n\n' + dedent(r"""
            int run_gate(int count, int capacity) {
                int peak = count;
                int position = 0;
                int first = 0;
                int change;
                while (scanf("%d", &change) == 1) {
                    position = position + 1;
                    if (fits(count, change, capacity)) {
                        count = count + change;
                        if (count > peak) peak = count;
                    } else if (first == 0) {
                        first = position;
                    }
                }
                printf("%d %d %d\n", count, peak, first);
                return 0;
            }
        """).lstrip(),
        harness=task['harness'].replace(marker, driver), cases=cases, examples=cases[:1])
