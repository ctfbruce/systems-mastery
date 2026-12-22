"""Independent rebuild and ring-consumer challenges for C111 and C118."""

from .c_returns import _variation


_FILES = r"""set -eu
cat >measurement.h <<'EOF'
int adjust(int raw);
int alarm_for(int adjusted);
EOF
cat >sensor.c <<'EOF'
#include "measurement.h"
#ifndef BIAS
#error "Supply BIAS when compiling the sensor"
#endif
int adjust(int raw) { return raw - BIAS; }
EOF
cat >limits.c <<'EOF'
#include "measurement.h"
int alarm_for(int adjusted) { return adjusted < -2 || adjusted > 2; }
EOF
cat >report.c <<'EOF'
#include <stdio.h>
#include "measurement.h"
int main(void) {
    int raw;
    if (scanf("%d", &raw) != 1) return 1;
    int value = adjust(raw);
    printf("%d %d\n", value, alarm_for(value));
    return 0;
}
EOF
"""


# Run has no suffix. A final receipt distinguishes a successful Grade from a
# script that used exec or exit before the relink checks could run.
_RELINK = r"""
set -eu
for file in sensor.o limits.o report.o; do
    if ! test -s "$file"; then echo "Missing object: $file" >&2; exit 1; fi
done
test -x meter || { echo "Missing executable: meter" >&2; exit 1; }
test "$(printf '9\n' | ./meter)" = '-3 1'
gcc report.o limits.o sensor.o -o verify-original
test "$(printf '14\n' | ./verify-original)" = '2 0'
gcc -std=c17 -DBIAS=32 -c sensor.c -o alternate.o
gcc alternate.o limits.o report.o -o verify-replacement
test "$(printf '29\n' | ./verify-replacement)" = '-3 1'
gcc -std=c17 -x c -c -o verify-client.o - <<'EOF'
#include "measurement.h"
int main(void) {
    return adjust(12) != 0 || alarm_for(-2) || !alarm_for(3);
}
EOF
gcc limits.o verify-client.o sensor.o -o verify-library
./verify-library
printf 'Relink checks passed\n'
"""


def tasks():
    yield dict(
        id='changed-c111', kind='shell', environment='shell', type='Variation',
        skill='C111.5', evidence={'C111.5': ['implementation']},
        transferFrom='build-c111', requires=['build-c111'], privateChecks=True,
        difficulty='Intermediate', minutes=16, title='Rebuild one sensor without its client',
        prompt="""A sensor’s calibration changes between devices. Write a Bash build script for the supplied files. Leave the sources in place unchanged. GCC accepts `-DNAME=value` to define a macro when compiling a source file.

Compile each source separately as C17 to produce `sensor.o`, `limits.o` and `report.o`. Set BIAS to 12 when compiling the sensor. Link the three objects into `meter` and run it once on standard input. Print only the program’s output. Leave the objects and executable in place. Let the script finish normally so the checks after it can run.

Run takes a single raw integer from −10000 to 10000. The program prints the adjusted value and an alarm flag. Values from −2 through 2 inclusive are safe. Grade also relinks the objects, replaces the sensor with a differently calibrated build and links a different client against your library objects. The checker adds a confirmation line after these checks.""",
        prelude=_FILES, starter='', suffix=_RELINK, exactOutput=True,
        solution="""gcc -std=c17 -DBIAS=12 -c sensor.c -o sensor.o
gcc -std=c17 -c limits.c -o limits.o
gcc -std=c17 -c report.c -o report.o
gcc sensor.o limits.o report.o -o meter
./meter
""",
        cases=[('Lower safe boundary', '10\n', '-2 0\nRelink checks passed\n'),
               ('Above the safe range', '15\n', '3 1\nRelink checks passed\n'),
               ('Negative raw reading', '-8\n', '-20 1\nRelink checks passed\n')],
        examples=[('Calibrated zero', '12\n', '0 0\n')],
        hints=['Which source reads BIAS? The macro must exist while that file is being compiled.',
               'GCC with -c produces an object. Give the linker all three .o files in one command without -c.'],
        explain='The sensor object contains the calibration choice. Replacing just that object tests whether the client and alarm code use the declared interface independently.')

    yield _variation('C118.4', 'Consume a bounded batch across cursor wrap', 22,
        """A consumer has a stable snapshot of an eight-slot ring. The sequence number of the first unread item is *head. The producer has published everything up to, but excluding, tail. Both cursors are unsigned eight-bit counters. They advance modulo 256. Sequence s lives in slot s modulo 8. All eight slots may be occupied.

Implement `consume`. The forward distance from *head to tail must be 0–8. If it is larger, return −1 and preserve *head and all output. Otherwise copy the smaller of budget and the unread count to the beginning of out in FIFO order. Advance only *head by the number copied and return that number. Leave unused output entries and the entire ring unchanged. The cursor and both arrays occupy separate storage.

Run takes head and tail (0–255), budget (0–8), then eight integers (−1000 to 1000) in physical slot order. Output is the return value, new head and all eight output entries, initially 9999. This sequential snapshot tests ownership and indexing. It cannot verify concurrent publication or race freedom.""",
        'int consume(uint8_t *head, uint8_t tail, const int slots[8], int budget, int out[8])',
        '(void)head; (void)tail; (void)slots; (void)budget; (void)out;\nreturn 0;',
        """int available = (uint8_t)(tail - *head);
if (available > 8) return -1;
int count = available < budget ? available : budget;
for (int i = 0; i < count; ++i) out[i] = slots[(*head + i) % 8];
*head = (uint8_t)(*head + count);
return count;""",
        r"""
int main(void) {
    int head, tail, budget, slots[8], saved[8], out[8];
    if (scanf("%d%d%d", &head, &tail, &budget) != 3 ||
        head < 0 || head > 255 || tail < 0 || tail > 255 || budget < 0 || budget > 8) return 1;
    for (int i = 0; i < 8; ++i) {
        if (scanf("%d", &slots[i]) != 1) return 1;
        saved[i] = slots[i];
        out[i] = 9999;
    }
    uint8_t cursor = (uint8_t)head;
    int count = consume(&cursor, (uint8_t)tail, slots, budget, out);
    for (int i = 0; i < 8; ++i)
        if (slots[i] != saved[i]) { puts("Ring contents changed"); return 0; }
    printf("%d %d", count, cursor);
    for (int i = 0; i < 8; ++i) printf(" %d", out[i]);
    puts("");
}""",
        [_batch('Across slot zero', 6, 10, 3, 9, [16, 17, 10]),
         _batch('Empty snapshot', 202, 202, 8, 202, []),
         _batch('Full ring', 34, 42, 8, 42, [12, 13, 14, 15, 16, 17, 10, 11]),
         _batch('Cursor wrap', 254, 3, 8, 3, [16, 17, 10, 11, 12]),
         _batch('Partial batch before wrap', 253, 4, 2, 255, [15, 16]),
         _batch('Stop at the published cursor', 255, 0, 6, 0, [-6], [90, -1, 77, 55, 2, -4, 8, -6]),
         _batch('Zero budget', 5, 12, 0, 5, []),
         _batch('One too many', 2, 11, 8, 2, None),
         _batch('Impossible even with zero budget', 252, 5, 0, 252, None),
         _batch('Stale publication', 9, 8, 1, 9, None)],
        ['What distinguishes an empty ring from a full one when the two physical indices coincide?',
         'The subtraction promotes both bytes to int. Convert the difference back to uint8_t before checking the eight-item limit.'],
        'Cursor distance wraps at 256. Storage indices wrap at eight. Keeping the two calculations separate preserves a full batch and rejects impossible snapshots.',
        helpers='#include <stdint.h>\n', level='Advanced')


def _batch(label, head, tail, budget, next_head, values, slots=range(10, 18)):
    # Each expected batch is specified above in logical order, independently of C.
    count = -1 if values is None else len(values)
    data = [head, tail, budget, *slots]
    output = [count, next_head, *(values or []), *([9999] * (8 - max(0, count)))]
    return label, ' '.join(map(str, data)), ' '.join(map(str, output))
