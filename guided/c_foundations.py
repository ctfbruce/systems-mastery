"""Guide a music player from its first ready task to a table of beats."""

from struct import calcsize
from textwrap import dedent, indent


def _main(body):
    return '#include <stdio.h>\nint main(void) {\n' + indent(dedent(body).strip(), '    ') + '\n}\n'


def _step(skill, title, explain, prompt, program, before, after, cases, hint, nudge, takeaway, harness='', **extras):
    """Keep starter and solution in sync around the one piece being practised."""
    template = dedent(program).strip() + '\n'
    assert template.count('@@') == 1
    line = template.partition('@@')[0].split('\n')[-1]
    margin = line[:len(line) - len(line.lstrip())]

    def fill(code):
        return template.replace('@@', dedent(code).strip().replace('\n', '\n' + margin))

    return dict(skill=skill, title=title, explain=explain, prompt=prompt,
                starter=fill(before), solution=fill(after), cases=cases,
                hints=[hint, nudge], takeaway=takeaway, harness=harness, **extras)


_CHANGE = _main(r"""
    int ready, change;
    if (scanf("%d%d", &ready, &change) != 2) return 1;
    printf("%d\n", next_count(ready, change));
""")
_LIMIT = _main(r"""
    int ready, change, capacity;
    if (scanf("%d%d%d", &ready, &change, &capacity) != 3) return 1;
    printf("%d\n", allowed(ready, change, capacity));
""")

UNITS = [
    dict(topic='C101', title='Who gets to run?',
         intro='Your music player and your editor both want a turn on the processor. '
               'Build a tiny model of the kernel keeping count of tasks ready to run.',
         lessons=[
             _step('C101.1', 'Wake up three tasks',
                   'The kernel is the part of the operating system that decides which task runs next. '
                   'A ready task can run as soon as it gets a turn. Our model starts at `main`. '
                   'The line `int ready = 0;` creates a whole number called `ready` and starts it at zero.',
                   'Three tasks are ready. Change the starting number so the program prints `Ready = 3`.',
                   r"""
                   #include <stdio.h>

                   int main(void) {
                       int ready = @@;
                       printf("Ready = %d\n", ready);
                       return 0;
                   }
                   """, '0', '3',
                   [('Three tasks waiting', '', 'Ready = 3')],
                   'Read the line beginning with `int ready`. Change just one digit.',
                   'Make that line `int ready = 3;`. Keep `return 0;` for a successful exit.',
                   r'`printf` fills `%d` with the integer you give it. `\n` ends the line. '
                   'You just compiled and ran a complete C program.'),

             _step('C101.3', 'What if two more wake up?',
                   'A function is a named piece of code. Calling `next_count(3, 2)` gives it two '
                   'numbers, `ready` and `change`. The line with `=` calculates a proposal. '
                   'The line with `return` sends that number back.',
                   'Fix the arithmetic. Add the change to the current count. A change of −1 means '
                   'one task went to sleep. The checker calls your function and prints its result.',
                   """
                   int next_count(int ready, int change) {
                       int proposed = ready @@ change;
                       return proposed;
                   }
                   """, '-', '+',
                   [('Two wake up', '3 2', '5'), ('One sleeps', '3 -1', '2'),
                    ('Quiet moment', '4 0', '4'), ('Start idle', '0 3', '3')],
                   'Read `3 - 2` aloud. Which sign would give five?',
                   'Use `ready + change`. Adding a negative number already handles sleep.',
                   'A proposal is a separate number. That gives us a chance to check it before changing anything.',
                   _CHANGE),

             _step('C101.4', 'The very last spot',
                   'Our model has four slots. At three ready tasks a group of two must wait, '
                   'but a single task still fits. `if` runs its block only when the test is true. '
                   'A `return` ends this call immediately.',
                   'Repair the comparison so a group that exactly fills the four slots can enter. '
                   'Keep the old count if the whole group cannot fit. Here all changes are nonnegative.',
                   """
                   int next_count(int ready, int change) {
                       int proposed = ready + change;
                       if (proposed @@ 4) {
                           return proposed;
                       }
                       return ready;
                   }
                   """, '<', '<=',
                   [('One slot left', '3 1', '4'), ('Keep the pair together', '3 2', '3'),
                    ('Room to spare', '0 2', '2'), ('Already full', '4 1', '4'),
                    ('Fill from empty', '0 4', '4')],
                   'The symbol `<` means strictly less than. Try the proposal 4 on paper.',
                   'The spelling for less than or equal to is `<=`.',
                   'An exact fit and one extra task tell us different things about the boundary.',
                   _CHANGE),

             _step('C101.6', 'Give the rule a name',
                   'Now a task can go to sleep and leave the count. Put the rule in `allowed` so any caller can ask '
                   'a yes-or-no question. A comparison gives 1 for true and 0 for false. '
                   '`a && b` asks for both conditions to hold.',
                   'Return 1 exactly when the proposal is between zero and `capacity`, including both ends. '
                   'Inputs are small integers between −100 and 100.',
                   """
                   int allowed(int ready, int change, int capacity) {
                       int proposed = ready + change;
                       return @@;
                   }
                   """, 'proposed <= capacity', 'proposed >= 0 && proposed <= capacity',
                   [('Too many sleepers', '1 -2 4', '0'), ('All asleep', '3 -3 5', '1'),
                    ('No change', '0 0 2', '1'), ('Exactly full', '4 1 5', '1'),
                    ('Over capacity', '4 2 5', '0'), ('One left', '2 -1 8', '1')],
                   'Keep the comparison with `capacity`. Add a separate comparison with zero.',
                   'Join `proposed >= 0` and `proposed <= capacity` using `&&`.',
                   'The caller can make the decision using copies of the inputs. It still owns the count.',
                   _LIMIT),

             _step('C101.8', 'Listen for every wake-up',
                   '`while` repeats its block as long as the test succeeds. The supplied `scanf` reads '
                   'one integer into `woken`. `== 1` means one value was read, even when that value was zero.',
                   'Count all wake-ups in the input. For `2 0 3` the running count should go 2, 2, 5. '
                   'Change just the assignment inside the loop. There is no capacity limit in this step.',
                   r"""
                   #include <stdio.h>

                   int main(void) {
                       int ready = 0;
                       int woken;
                       while (scanf("%d", &woken) == 1) {
                           ready = @@;
                       }
                       printf("%d\n", ready);
                       return 0;
                   }
                   """, 'woken', 'ready + woken',
                   [('Two bursts', '2 0 3', '5'), ('No events', '', '0'), ('Just one', '4', '4'),
                    ('Ends in zero', '1 2 3 0', '6'), ('Across lines', '1\n1\n1', '3')],
                   'What happens to the old count when you put only `woken` on the right?',
                   'Use `ready = ready + woken;`. C finishes the calculation before storing the answer.',
                   'The loop ends when the reader can no longer read a number. A zero is a perfectly good number.'),

             _step('C101.8', 'Keep a ready count through a burst',
                   'One last shift at the controls. A positive change wakes tasks and a negative one '
                   'puts them to sleep. Our four-slot model refuses impossible changes as a whole. '
                   'For `3 2 -1` it keeps 3, refuses the pair, then drops to 2.',
                   'Complete the loop. Call `allowed(ready, change, 4)` for each change. '
                   'If accepted, add the change. Use `else` to count one refusal otherwise. Print final ready tasks '
                   'and refusals, so the example should print `2 1`.',
                   r"""
                   #include <stdio.h>

                   int allowed(int ready, int change, int capacity) {
                       int proposed = ready + change;
                       return proposed >= 0 && proposed <= capacity;
                   }

                   int main(void) {
                       int ready = 0;
                       int refused = 0;
                       int change;
                       while (scanf("%d", &change) == 1) {
                           @@
                       }
                       printf("%d %d\n", ready, refused);
                       return 0;
                   }
                   """, '/* Decide what changes this turn. */',
                   """
                   if (allowed(ready, change, 4)) {
                       ready = ready + change;
                   } else {
                       refused = refused + 1;
                   }
                   """,
                   [('Refuse, then sleep', '3 2 -1', '2 1'), ('All quiet', '', '0 0'),
                    ('Both edges', '4 -4', '0 0'), ('Two refusals', '2 3 -3 1', '3 2'),
                    ('Sleep from idle', '-1 0 2 0 2', '4 1'), ('Room again', '4 1 -2 2', '4 1')],
                   'Use `if (allowed(ready, change, 4)) { ... } else { ... }`. Only one block runs each turn.',
                   'Put `ready = ready + change;` in the first block and `refused = refused + 1;` in the second.',
                   'You built a stream processor with a rule that stays true after every event. '
                   'The count always lies between zero and four, even when several changes in a row fail.'),
         ]),
]


_POSITION = _main(r"""
    int position;
    if (scanf("%d", &position) != 1 || position < 1 || position > 4) return 1;
    printf("%d\n", task_at(position));
""")
_ID_LIST = _main(r"""
    int used, index;
    if (scanf("%d%d", &used, &index) != 2 || used < 0 || used > 4) return 1;
    printf("%d\n", lookup(used, index));
""")
_USED = _main(r"""
    int used;
    if (scanf("%d", &used) != 1 || used < 0 || used > 5) return 1;
    printf("%d\n", wakeups(used));
""")

UNITS.append(dict(
    topic='C102', title='Catch events in a buffer',
    intro='Task 17 wakes up, then task 52. Remember their order in an array and use the same trick '
          'to catch a burst of sound-device events without writing past the end.',
    lessons=[
        _step('C102.1', 'Who came first?',
              'A task ID is a number we use as a name. The array `ids` holds four IDs in arrival order. '
              'C numbers slots from zero, so `ids[0]` holds 17 and `ids[3]` holds 63.',
              'The starter reads the line backwards. Turn a position from 1 to 4 into the matching '
              'array index. The second arrival should be task 52.',
              """
              int task_at(int position) {
                  int ids[4] = {17, 52, 9, 63};
                  return ids[@@];
              }
              """, '4 - position', 'position - 1',
              [('First arrival', '1', '17'), ('Second arrival', '2', '52'),
               ('Third arrival', '3', '9'), ('Fourth arrival', '4', '63')],
              'Match the two rows in your head. Positions 1, 2, 3, 4 sit above indices 0, 1, 2, 3.',
              'Subtract one from the position inside the brackets.',
              'An array of four elements has a last index of three. Index four would already be outside.',
              _POSITION),

        _step('C102.2', 'Ghosts in the spare slots',
              'An array can hold old data. If only the first two slots are in use, reading 9 from '
              'the third slot would bring back a task that already left. `used` tells us how many IDs are live.',
              'Check a zero-based `index` against the live length. Return −1 for any missing entry. '
              'The input gives `used` first and `index` second.',
              """
              int lookup(int used, int index) {
                  int ids[4] = {17, 52, 9, 63};
                  if (@@) {
                      return ids[index];
                  }
                  return -1;
              }
              """, 'used > 0 && index >= 0 && index < 4', 'index >= 0 && index < used',
              [('First stale slot', '2 2', '-1'), ('Last live slot', '2 1', '52'),
               ('Empty', '0 0', '-1'), ('Before the start', '3 -1', '-1'),
               ('Past the array', '4 4', '-1'), ('Full', '4 3', '63')],
              'If `used` is 2, only indices 0 and 1 are live.',
              'Keep `index >= 0` and require `index < used` before the access.',
              'Capacity tells you how many entries could fit. Length tells you which ones belong to this run.',
              _ID_LIST),

        _step('C102.3', 'Walk the live part',
              'Here 1 means wake and 0 means sleep. A `for` loop puts three instructions together. '
              'Start `i` at zero, test it before each turn, then use `i++` to add one after the turn.',
              'Count the wake events in just the first `used` slots. With 2 recorded events, '
              'you should see one wake and one sleep. Replace the loop test.',
              """
              int wakeups(int used) {
                  int events[5] = {1, 0, 1, 1, 0};
                  int wakes = 0;
                  for (int i = 0; @@; i++) {
                      if (events[i] == 1) {
                          wakes = wakes + 1;
                      }
                  }
                  return wakes;
              }
              """, 'i < 5 && used > 0', 'i < used',
              [('Short recording', '2', '1'), ('No events', '0', '0'), ('One event', '1', '1'),
               ('Three slots', '3', '2'), ('Full recording', '5', '3')],
              'The next index after the last live event is `used`. Stop before processing that index.',
              'Use the test `i < used`. For zero events even the first test fails.',
              'A range starting at 0 and stopping just before `used` has exactly `used` slots.',
              _USED),

        _step('C102.6', 'Hear one byte at a time',
              'Our device sends `W` for wake and `S` for sleep. `getchar()` returns a byte as an `int` '
              'or a separate end marker called `EOF`. Keep the result in an `int` so you can spot the marker.',
              'Count only wake events, ignoring all other bytes. A single character in C uses single quotes. '
              'For `WSW` the count is 2.',
              r"""
              #include <stdio.h>

              int main(void) {
                  int c;
                  int wakes = 0;
                  while ((c = getchar()) != EOF) {
                      if (@@) {
                          wakes++;
                      }
                  }
                  printf("%d\n", wakes);
                  return 0;
              }
              """, "c == 'S'", "c == 'W'",
              [('Two wakes', 'WSW', '2'), ('Silent wire', '', '0'), ('Many sleeps', 'SSS', '0'),
               ('Other bytes', 'W0?wW', '2'), ('Newline in a recording', 'W\nW', '2')],
              'The outer test reads and saves a byte, then asks whether it differs from `EOF`.',
              'Inside the loop compare `c == \'W\'`. The two equals signs ask a question.',
              'The test for end of input and the test for an interesting event do separate jobs.'),

        _step('C102.4', 'Leave a place for silence',
              'A comma now separates time slots in a recording. `W,,S` has three slots. '
              'The middle one is silent. A recording with no bytes still describes one silent slot.',
              'Count slots including empty ones. The comma check is ready. Decide how many slots '
              'exist before the first comma arrives.',
              r"""
              #include <stdio.h>

              int main(void) {
                  int c;
                  int slots = @@;
                  while ((c = getchar()) != EOF) {
                      if (c == ',') slots++;
                  }
                  printf("%d\n", slots);
                  return 0;
              }
              """, '0', '1',
              [('Quiet middle', 'W,,S', '3'), ('No bytes', '', '1'), ('Empty at both ends', ',W,', '3'),
               ('All silent', ',,,', '4'), ('Several events together', 'WWSS', '1')],
              'Draw the single comma in `,`. How many spaces are on its two sides?',
              'Start with one slot. Each comma opens exactly one more.',
              'Counting separators works even when there is no character inside a slot.'),

        _step('C102.5', 'Build a four-byte event recorder',
              'A buffer is storage where data can wait. `unsigned char` holds one byte. '
              'When `used` is 2, slots 0 and 1 are full and the next free slot is 2.',
              'Keep the first four input bytes in arrival order. For each later byte increase `dropped`. '
              'The supplied printout shows the drop count followed by what you saved. '
              'For `WSWSWW` it should be `2 WSWS`.',
              r"""
              #include <stdio.h>

              int main(void) {
                  unsigned char events[4] = {0};
                  int used = 0;
                  int dropped = 0;
                  int c;
                  while ((c = getchar()) != EOF) {
                      @@
                  }
                  printf("%d ", dropped);
                  for (int i = 0; i < used; i++) putchar(events[i]);
                  putchar('\n');
                  return 0;
              }
              """, '/* Store one byte or count one drop. */',
              """
              if (used < 4) {
                  events[used] = c;
                  used++;
              } else {
                  dropped++;
              }
              """,
              [('Burst', 'WSWSWW', '2 WSWS'), ('Empty', '', '0'), ('One event', 'S', '0 S'),
               ('Exact fit', 'SWWW', '0 SWWW'), ('One over', 'WWSSW', '1 WWSS'),
               ('Punctuation is data', 'W,S,,W,S', '4 W,S,')],
              'Use `if (used < 4)` before writing. What should change once the buffer fills?',
              'Store `events[used] = c;` and then run `used++;`. Put `dropped++;` in the other branch.',
              'Your recorder has an explicit rule for overload. A real driver also needs a policy for '
              'what to keep when events arrive faster than they can be consumed.'),
    ]))


_WAKE_ONE = _main(r"""
    int ready;
    if (scanf("%d", &ready) != 1) return 1;
    wake_one(&ready);
    printf("%d\n", ready);
""")
_VOLUME = _main(r"""
    int samples[] = {6, 0, 9, 5, 77};
    size_t n;
    if (scanf("%zu", &n) != 1 || n > 4) return 1;
    printf("%d\n", total(samples, n));
""")
_FIND = _main(r"""
    unsigned char events[] = {'W', 0, 'S', 'W', 'X'};
    size_t n;
    unsigned needle;
    if (scanf("%zu%u", &n, &needle) != 2 || n > 4 || needle > 255) return 1;
    const unsigned char *hit = find(events, n, needle);
    if (hit == NULL) puts("missing");
    else {
        for (size_t i = 0; i < n; i++) {
            if (hit == events + i) {
                printf("%zu\n", i);
                return 0;
            }
        }
        puts("outside recording");
    }
""")
_DIGITS = '#include <string.h>\n' + _main(r"""
    char text[32];
    size_t n;
    if (scanf("%zu%31s", &n, text) != 2 || n > 5 || n > strlen(text)) return 1;
    printf("%d\n", number(text, n));
""")
_FITS = _main(r"""
    unsigned value, digit;
    if (scanf("%u%u", &value, &digit) != 2 || value > 65535 || digit > 9) return 1;
    printf("%d\n", fits(value, digit));
""")
_PARSE = '#include <string.h>\n' + _main(r"""
    char text[1024];
    size_t n;
    if (scanf("%zu%1023s", &n, text) != 2 || n > strlen(text)) return 1;
    uint16_t rate = 91;
    int ok = parse_rate(text, n, &rate);
    printf("%d %u\n", ok, (unsigned)rate);
""")

UNITS.append(dict(
    topic='C103', title='Change a setting safely',
    intro='A player asks its audio driver to change the sample rate. Read just the requested bytes '
          'and keep the current rate intact if even the last digit is wrong.',
    lessons=[
        _step('C103.1', 'Reach back to the caller',
              'A function gets copies of its arguments. Passing `&ready` copies the address of `ready`. '
              'The parameter `int *p` holds that address. Inside the function `*p` means the integer there.',
              'The checker calls `wake_one(&ready)`, then prints its own count. Make the value '
              'at the supplied address increase by one.',
              """
              void wake_one(int *p) {
                  @@
              }
              """, '*p = *p + 0;', '*p = *p + 1;',
              [('From rest', '0', '1'), ('Already busy', '7', '8'), ('One more', '19', '20')],
              'The word `void` says this function returns no value. Its effect must be visible through `*p`.',
              'Read `*p` on the right, add 1 and store the result back through `*p` on the left.',
              'The pointer itself was copied. Both sides of the call can still reach the same integer.',
              _WAKE_ONE),

        _step('C103.3', 'Borrow a few samples',
              'Pass an array to a function and it receives a pointer to the first element. '
              '`const` promises read-only access through that pointer. `size_t` is C’s type for sizes '
              'and counts. We supply the count separately.',
              'The stored samples are `6, 0, 9, 5, 77`. Sum just the first `n` of them. '
              'For `n = 3` return 15. Sample 77 is outside every recording in this step.',
              """
              #include <stddef.h>

              int total(const int *p, size_t n) {
                  int sum = 0;
                  for (size_t i = 0; i < n; i++) {
                      sum = @@;
                  }
                  return sum;
              }
              """, 'p[i]', 'sum + p[i]',
              [('Three samples', '3', '15'), ('Empty prefix', '0', '0'), ('One sample', '1', '6'),
               ('A zero sample', '2', '6'), ('Full recording', '4', '20')],
              'Use `p[i]` just as you did with an array. Keep the running sum from earlier turns.',
              'Use `sum = sum + p[i];`. A zero sample leaves the sum unchanged.',
              'The same pointer can describe a short or a long recording. The count makes the view precise.',
              _VOLUME),

        _step('C103.4', 'Hand back the first match',
              'If `p` points to the first byte, `p + 2` points two bytes further along. '
              '`NULL` means there is no result. Our bytes are `87, 0, 83, 87`. '
              'Here 87 stands for W and 83 for S.',
              'Input gives the live length and a byte to find. Return a pointer to the first match '
              'or `NULL` if absent. The checker prints the position or `missing`. Zero is a real byte.',
              """
              #include <stddef.h>

              const unsigned char *find(const unsigned char *p, size_t n,
                                        unsigned char wanted) {
                  for (size_t i = 0; i < n; i++) {
                      if (p[i] == wanted) return @@;
                  }
                  return NULL;
              }
              """, 'p', 'p + i',
              [('Embedded zero', '4 0', '1'), ('Repeated wake', '4 87', '0'), ('Sleep', '4 83', '2'),
               ('Outside prefix', '2 83', 'missing'), ('Empty', '0 87', 'missing'),
               ('Guard byte outside range', '4 88', 'missing')],
              'Returning `p` always sends the caller to slot zero, even if the match was in slot two.',
              'Return `p + i` or `&p[i]`. A plain `p[i]` would give just the byte.',
              'This pointer borrows the caller’s array. Its owner must keep the array alive while it is used.',
              _FIND),

        _step('C103.5', 'Read digits up to a boundary',
              'Our audio setting arrives as characters. Subtracting `\'0\'` converts a digit character '
              'to its number. To turn 48 into 480, shift the old value up one decimal place and add 0.',
              'The input gives a length from 0 to 5 and some text. Build a number from exactly that '
              'many leading digits. Return −1 for a bad digit. This step treats an empty prefix as zero.',
              """
              #include <stddef.h>

              int number(const char *p, size_t n) {
                  int value = 0;
                  for (size_t i = 0; i < n; i++) {
                      if (p[i] < '0' || p[i] > '9') return -1;
                      int digit = p[i] - '0';
                      value = @@;
                  }
                  return value;
              }
              """, 'value + digit', 'value * 10 + digit',
              [('Stop before unit', '3 123Hz', '123'), ('Leading zeros', '4 0017', '17'),
               ('Bad last digit', '3 12X', '-1'), ('Five digits', '5 48000', '48000'),
               ('Empty prefix', '0 X', '0'), ('Sign is not a digit', '2 -1', '-1')],
              '`||` means either test can reject the byte. Once it passes, try appending 3 to 12.',
              'First multiply the old value by 10, then add the new digit.',
              'The count tells us where to stop, so letters after the last requested digit can stay in place.',
              _DIGITS),

        _step('C103.6', 'Spot one digit too many',
              'The device stores an unsigned 16-bit value, at most 65535. Its last decimal digit '
              'is 5 and the prefix is 6553. Smaller prefixes can take any digit. Larger prefixes are too big.',
              'Return 1 if appending `digit` to `value` stays within 65535. '
              'Handle the tie when the prefix equals 6553. Both inputs are nonnegative.',
              """
              int fits(unsigned value, unsigned digit) {
                  if (value < 6553) return 1;
                  if (value > 6553) return 0;
                  return @@;
              }
              """, 'digit < 5', 'digit <= 5',
              [('Exactly full', '6553 5', '1'), ('One too many', '6553 6', '0'),
               ('Lower prefix', '6552 9', '1'), ('Higher prefix', '6554 0', '0'),
               ('Tie, low digit', '6553 0', '1'), ('Maximum old value', '65535 1', '0')],
              'With prefix 6553, list the last digits that still fit. Include the maximum itself.',
              'Use `digit <= 5` for the tied prefix.',
              'The two landmarks are `65535 / 10` and `65535 % 10`. Integer division gives the prefix '
              'and the remainder gives the last digit. Neither check needs a potentially oversized product.',
              _FITS),

        _step('C103.7', 'Protect the current sample rate',
              'Combine the digit loop and the range check. `uint16_t` stores values from 0 through '
              '65535. The caller starts with 91 in its output slot. For this model every value in range '
              'is legal, including zero.',
              'Reject empty input, bad digits or values above 65535 by returning 0 and leaving `*out` alone. '
              'Use only the given length. On success store the number and return 1. The printout shows '
              'success and the final slot.',
              """
              #include <stddef.h>
              #include <stdint.h>

              int parse_rate(const char *p, size_t n, uint16_t *out) {
                  if (n == 0) return 0;
                  unsigned value = 0;
                  @@
                  return 1;
              }
              """,
              """
              for (size_t i = 0; i < n; i++) {
                  if (p[i] < '0' || p[i] > '9') return 0;
                  unsigned digit = p[i] - '0';
                  value = value * 10 + digit;
                  *out = value;
              }
              """,
              """
              for (size_t i = 0; i < n; i++) {
                  if (p[i] < '0' || p[i] > '9') return 0;
                  unsigned digit = p[i] - '0';
                  if (value > 6553 || (value == 6553 && digit > 5)) return 0;
                  value = value * 10 + digit;
              }
              *out = value;
              """,
              [('Late error', '5 4800X', '0 91'), ('Stop at suffix', '5 48000Hz', '1 48000'),
               ('Empty prefix', '0 X', '0 91'), ('Zero', '1 0', '1 0'),
               ('Maximum', '5 65535', '1 65535'), ('One over', '5 65536', '0 91'),
               ('Large prefix', '6 100000', '0 91'), ('Long valid input', '70 ' + '0' * 68 + '42', '1 42')],
              'Move the write through `out` below the loop. Otherwise a late failure can leak a partial value.',
              'Before multiplying reject `value > 6553` or `(value == 6553 && digit > 5)`. '
              'Only publish the completed value after every digit passes.',
              'The driver gets one of two clear outcomes. A valid request changes the setting once. '
              'A malformed request leaves the previous setting intact.',
              _PARSE),
    ]))


def _numbers(call, args, kind='unsigned', result='%u'):
    """Read one line of scalar arguments in the order shown in the editor."""
    fmt = {'unsigned': '%u', 'int': '%d', 'size_t': '%zu'}[kind]
    names = args.split()
    params = ', '.join(names)
    addrs = ', '.join('&' + name for name in names)
    return _main(f"""
        {kind} {params};
        if (scanf("{fmt * len(names)}", {addrs}) != {len(names)}) return 1;
        printf("{result}\\n", {call}({params}));
    """)


_NOTE = _main(r"""
    unsigned channel, sample;
    if (scanf("%u%u", &channel, &sample) != 2) return 1;
    struct Note note = make_note(channel, sample);
    printf("%u %u\n", note.channel, note.sample);
""")
_DECODE = _main(r"""
    size_t n;
    unsigned char p[4] = {1, 63, 0, 1};
    if (scanf("%zu", &n) != 1 || n > 4) return 1;
    for (size_t i = 0; i < n; i++) {
        if (scanf("%hhu", &p[i]) != 1) return 1;
    }
    struct Note note = {9, 8, 7, 6};
    int ok = decode(p, n, &note);
    printf("%d %u %u %u %u\n", ok, note.kind, note.channel, note.priority, note.sample);
""")

UNITS.append(dict(
    topic='C104', title='Decode a sound card message',
    intro='Send a note from a music player to a toy sound card. Four bytes carry the command, '
          'channel, priority and sample value. We will draw the boundary between each pair of fields.',
    lessons=[
        _step('C104.1', 'Keep a note together',
              '`struct` groups values into one object with named fields. A dot selects a field. '
              'Here `n.channel` holds the output channel and `n.sample` holds the sound level.',
              'Fix the two assignments so the note keeps its values in the right fields. '
              'The checker prints the resulting channel and sample.',
              """
              struct Note {
                  unsigned channel;
                  unsigned sample;
              };

              struct Note make_note(unsigned channel, unsigned sample) {
                  struct Note n;
                  @@
                  return n;
              }
              """, 'n.channel = sample;\nn.sample = channel;', 'n.channel = channel;\nn.sample = sample;',
              [('Play on channel 2', '2 500', '2 500'), ('Silent channel', '12 0', '12 0'),
               ('Both limits', '31 65535', '31 65535')],
              'Read `n.channel = sample;` as “store the sample in the channel field”.',
              'Use `n.channel = channel;`, then set `n.sample` from the other argument.',
              'Returning the structure carries both values to the caller in one operation.',
              _NOTE),

        _step('C104.2', 'Name the commands',
              'Our device knows two instructions. `enum` gives each number a meaningful name. '
              'With `PLAY = 1` and `MUTE = 2` you can read a device rule aloud.',
              'Accept PLAY or MUTE and reject every other code. Use the names in the expression. '
              'Return 1 for a known command and 0 otherwise.',
              """
              enum Command { PLAY = 1, MUTE = 2 };

              int known(unsigned kind) {
                  return @@;
              }
              """, 'kind == PLAY', 'kind == PLAY || kind == MUTE',
              [('Mute', '2', '1'), ('Play', '1', '1'), ('No command', '0', '0'),
               ('Next number', '3', '0'), ('All bits high', '255', '0')],
              'Either comparison can make the result true. Which operator combined alternatives in the digit check?',
              'Use `||` between `kind == PLAY` and `kind == MUTE`.',
              'Naming a command helps the reader. Checking it is still necessary when the byte arrives from outside.',
              _numbers('known', 'kind', result='%d')),

        _step('C104.5', 'Uncover the channel',
              'The second byte uses its lowest five bits for a channel. The number 31 is binary '
              '`00011111`. The bitwise operator `&` keeps a 1 only where both numbers have a 1. '
              'The suffix `u` marks an unsigned constant.',
              'Keep the low five bits of `packed`. For 35, binary `00100011`, the channel is 3. '
              'Choose the mask after `&`.',
              """
              unsigned channel(unsigned packed) {
                  return packed & @@;
              }
              """, '255u', '31u',
              [('Priority one', '35', '3'), ('High bits only', '224', '0'),
               ('Largest channel', '31', '31'), ('All bits', '255', '31'), ('Silence', '0', '0')],
              'Draw `00100011` over `00011111` and keep the columns where both entries are 1.',
              'The five low bit weights add to `16 + 8 + 4 + 2 + 1`. Use their sum as the mask.',
              'A mask keeps selected bits. Here it lets all eight priorities share the same 32 channels.',
              _numbers('channel', 'packed')),

        _step('C104.5', 'Lift out the priority',
              'Now read the three bits above the channel. For an unsigned number `x >> 1` slides '
              'each bit one place to the right and drops the bottom bit. A zero enters at the top.',
              'Shift the packed byte right far enough to leave only its top three bits. '
              'The result should be a priority from 0 through 7.',
              """
              unsigned priority(unsigned packed) {
                  return packed >> @@;
              }
              """, '3', '5',
              [('Channel bits set', '31', '0'), ('First priority bit', '32', '1'),
               ('Together', '35', '1'), ('Top bit', '128', '4'), ('Last priority', '255', '7')],
              'Count the bits you want to drop. The channel occupies the bottom five positions.',
              'The expression `packed >> 5` moves the lowest priority bit into the ones position.',
              'Moving the boundary by one position would mix a channel bit into the priority.',
              _numbers('priority', 'packed')),

        _step('C104.6', 'Put two bytes in order',
              'The last two bytes store a sample in little-endian order, low byte first. '
              '`<<` shifts left. `|` joins bits, keeping a 1 wherever either input has a 1. '
              'Our unsigned integers here have room for both bytes.',
              'Combine the low and high bytes. Move the high byte left by one whole byte before '
              'joining them. Inputs `2 1` represent `2 + 256`.',
              """
              unsigned sample(unsigned low, unsigned high) {
                  return low | (high << @@);
              }
              """, '1', '8',
              [('First carry', '2 1', '258'), ('Low alone', '255 0', '255'),
               ('High alone', '0 128', '32768'), ('Both full', '255 255', '65535'),
               ('Independent example', '52 18', '4660')],
              'One byte holds eight bits. The high byte begins above all of them.',
              'Use `high << 8`. The bottom eight positions then have room for `low`.',
              'Decoding in a stated byte order gives the same meaning even on a machine that stores integers differently.',
              _numbers('sample', 'low high')),

        _step('C104.8', 'Deliver a complete note',
              'Your driver receives a length and up to four bytes. A valid note has command 1 or 2, '
              'a packed channel and priority, then the low and high sample bytes. '
              '`*out = note;` copies the entire finished structure.',
              'Reject a short message or an unknown command before changing the output. '
              'Decode both fields in byte 1. The checker prints success, command, channel, priority '
              'and sample. A failure must leave `9 8 7 6` untouched.',
              """
              #include <stddef.h>

              enum Command { PLAY = 1, MUTE = 2 };
              struct Note { unsigned kind, channel, priority, sample; };

              int decode(const unsigned char *p, size_t n, struct Note *out) {
                  @@
                  unsigned high = p[3];
                  note.sample = p[2] | (high << 8);
                  *out = note;
                  return 1;
              }
              """,
              """
              if (n < 4) return 0;
              struct Note note;
              note.kind = p[0];
              note.channel = p[1];
              note.priority = 0;
              """,
              """
              if (n < 4) return 0;
              if (p[0] != PLAY && p[0] != MUTE) return 0;
              struct Note note;
              note.kind = p[0];
              note.channel = p[1] & 31u;
              note.priority = p[1] >> 5;
              """,
              [('Two fields in one byte', '4 1 35 2 1', '1 1 3 1 258'),
               ('Unknown command', '4 3 0 0 0', '0 9 8 7 6'), ('Missing high byte', '3 1 35 2', '0 9 8 7 6'),
               ('No bytes', '0', '0 9 8 7 6'), ('Highest fields', '4 2 255 255 255', '1 2 31 7 65535'),
               ('Zero command', '4 0 31 0 0', '0 9 8 7 6'), ('Low byte only set', '4 1 31 77 0', '1 1 31 0 77')],
              'Keep the length check first. Then reject the command when it differs from both named values.',
              'Use `p[0] != PLAY && p[0] != MUTE` for rejection. Split `p[1]` with `& 31u` and `>> 5`.',
              'Four tightly packed bytes now produce four named fields. The byte layout stays independent '
              'of any padding the C compiler may add to the structure.',
              _DECODE),
    ]))


_BUFFER = _main(r"""
    char data[] = {'A', '0', '\0', 'B', '\0'};
    size_t n;
    if (scanf("%zu", &n) != 1 || n > sizeof data) return 1;
    printf("%d\n", check(data, n));
""")
_ORDER = _main(r"""
    char a[32], b[32];
    size_t an, bn;
    if (scanf("%zu%31s%zu%31s", &an, a, &bn, b) != 4) return 1;
    if (an > strlen(a) || bn > strlen(b)) return 1;
    printf("%d\n", order(a, an, b, bn));
""")
_SLASH = _main(r"""
    char path[64];
    if (scanf("%63s", path) != 1) return 1;
    tidy(path);
    puts(path);
""")
_FORMAT = _main(r"""
    char output[32] = {0};
    size_t cap;
    unsigned track;
    if (scanf("%zu%u", &cap, &track) != 2 || cap > sizeof output) return 1;
    if (label(output, cap, track)) printf("ok %s\n", output);
    else puts("short");
""")
_APPEND = _main(r"""
    char dst[10] = {'f', 'x', 0, '?', '?', '?', '?', '?', '?', '!'};
    char suffix[32];
    while (scanf("%31s", suffix) == 1) {
        const char *src = !strcmp(suffix, "=") ? dst : !strcmp(suffix, "-") ? "" : suffix;
        int ok = append(dst, 9, src);
        if (!memchr(dst, 0, 9) || dst[9] != '!') {
            puts("broken boundary");
            return 0;
        }
        printf("%d %s\n", ok, dst);
    }
""")

UNITS.append(dict(
    topic='C105', title='Give a track a name',
    intro='Audio bytes can include zero. C strings stop there. Switch between the two views '
          'and build a label that stays readable even when it runs out of space.',
    lessons=[
        _step('C105.2', 'Find the invisible ending',
              'A C string ends with a zero byte, written `\'\\0\'`. The printed digit `\'0\'` is '
              'a different byte. `memchr(p, value, n)` searches the first `n` bytes and returns '
              'an address or `NULL`.',
              'Our bytes are A, digit 0, zero byte, B, zero byte. Input gives the number of bytes '
              'you may inspect. Return 1 if they contain a string terminator, otherwise 0.',
              """
              #include <string.h>

              int check(const char *p, size_t n) {
                  return memchr(p, @@, n) != NULL;
              }
              """, "'0'", r"'\0'",
              [('Only a digit', '2', '0'), ('Zero at the edge', '3', '1'),
               ('Empty buffer', '0', '0'), ('First character', '1', '0'), ('Complete recording', '5', '1')],
              'Does a label containing the printed year 2030 stop at its first digit zero?',
              r"Write `0` or `'\0'` as the second argument.",
              'A bounded search can establish that a terminator exists before you use a string function.',
              _BUFFER),

        _step('C105.3', 'Listen past zero',
              'The same bytes hold a short C string and a longer device message. '
              '`strchr` searches a string only up to its terminator. '
              'The storage here has a final terminator, so the call is safe but can miss data.',
              'Look for B anywhere in the first `n` bytes of A, digit 0, zero byte, B, zero byte. '
              'Return 1 if present. The first zero should have no special effect on this search.',
              """
              #include <string.h>

              int check(const char *p, size_t n) {
                  if (n == 0) return 0;
                  return @@ != NULL;
              }
              """, "strchr(p, 'B')", "memchr(p, 'B', n)",
              [('After a zero', '4', '1'), ('Just before B', '3', '0'), ('No data', '0', '0'),
               ('All five bytes', '5', '1'), ('Only A', '1', '0')],
              'Which search routine takes a count?',
              'Call `memchr` with the start pointer, the character `\'B\'` and `n`.',
              'Changing the search contract changes what you can see in exactly the same storage.',
              _BUFFER),

        _step('C105.4', 'Sort two short names',
              'Track names can occupy just part of a larger buffer. `memcmp` compares an explicit number '
              'of bytes. A negative result means the first name comes earlier. A positive result means later. '
              'Only the sign is promised.',
              'Input gives a length and text for each name. Compare the shared prefix, then put a shorter '
              'matching name first. Return −1 for earlier, 0 for equal or 1 for later.',
              """
              #include <string.h>

              int order(const char *a, size_t an, const char *b, size_t bn) {
                  size_t common = an;
                  if (bn < common) common = bn;
                  int diff = memcmp(a, b, common);
                  if (diff < 0) return -1;
                  if (diff > 0) return 1;
                  @@
              }
              """, 'return 0;', 'if (an < bn) return -1;\nif (an > bn) return 1;\nreturn 0;',
              [('Shorter first', '2 fx 3 fx2', '-1'), ('Longer first', '3 fx2 2 fx', '1'),
               ('Only the slice', '2 fxA 2 fxZ', '0'), ('Early difference', '3 zen 4 bass', '1'),
               ('Empty', '0 X 1 z', '-1'), ('Byte order first', '3 abc 1 z', '-1')],
              'For `fx` and `fx2`, the first two characters compare equal. Which fact breaks the tie?',
              'After the two checks of `diff`, compare `an` with `bn` in both directions.',
              'A bounded name needs neither a private copy nor a terminator to participate in sorted lookup.',
              _ORDER),

        _step('C105.6', 'Slide a path left',
              'The path `/dev//mix` has an extra slash. `strstr` finds the first matching substring. '
              '`memmove(dst, src, count)` safely slides bytes even when the source and destination overlap.',
              'Remove one slash from the first doubled slash in an editable path. '
              'The current code leaves an extra letter at the end. Fix the number of bytes moved.',
              """
              #include <string.h>

              void tidy(char *path) {
                  char *pair = strstr(path, "//");
                  if (pair == NULL) return;
                  char *from = pair + 1;
                  memmove(pair, from, @@);
              }
              """, 'strlen(from)', 'strlen(from) + 1',
              [('Inside a path', '/dev//mix', '/dev/mix'), ('At the end', 'out//', 'out/'),
               ('Already clean', '/dev/mix', '/dev/mix'), ('First pair only', '//a//b', '/a//b'),
               ('Three together', 'a///b', 'a//b')],
              '`strlen` counts visible bytes up to the first zero. Which extra byte must move with the text?',
              'The count is the suffix length plus one byte for its terminator.',
              'The moved suffix and the original occupy many of the same addresses. '
              'Using `memmove` handles exactly that overlap.',
              _SLASH),

        _step('C105.7', 'Will the label fit?',
              '`snprintf` writes at most the given capacity, including a final zero if space exists. '
              'It reports the character count it wanted, excluding that zero. A negative result is an error.',
              'Input gives capacity and track number. Report success only if the whole `mix-` label fits. '
              'For `mix-7`, five visible characters need six storage bytes.',
              """
              #include <stdio.h>

              int label(char *dst, size_t cap, unsigned track) {
                  int count = snprintf(dst, cap, "mix-%u", track);
                  if (count < 0) return 0;
                  return (size_t)count @@ cap;
              }
              """, '<=', '<',
              [('No room for zero', '5 7', 'short'), ('Exact fit', '6 7', 'ok mix-7'),
               ('No storage', '0 42', 'short'), ('More digits', '7 123', 'short'),
               ('Spare room', '16 80', 'ok mix-80')],
              'What happened to the final 7 if the fifth byte had to hold a zero?',
              'The wanted character count must be strictly smaller than `cap`.',
              'A valid, terminated prefix can still be the wrong label. Check the return value before trusting it.',
              _FORMAT),

        _step('C105.6', 'Build a label that can echo',
              'A label starts as `fx` with room for nine bytes including its zero. Each input word '
              'is a suffix. The token `=` asks to append the label to itself and `-` adds an empty string. '
              'Both strings are valid on entry.',
              'Append each suffix if it fits. Return 1 on success or 0 without changing the label on failure. '
              'The checker prints the result and current label after every request. Handle overlapping storage.',
              """
              #include <string.h>

              int append(char *dst, size_t cap, const char *src) {
                  size_t used = strlen(dst);
                  size_t extra = strlen(src);
                  @@
                  return 1;
              }
              """,
              """
              if (extra >= cap - used - 1) return 0;
              memmove(dst + used, src, extra);
              """,
              """
              if (extra > cap - used - 1) return 0;
              memmove(dst + used, src, extra + 1);
              """,
              [('One suffix', '1', '1 fx1'), ('Exact fit', '123456', '1 fx123456'),
               ('Echo twice', '= = =', '1 fxfx\n1 fxfxfxfx\n0 fxfxfxfx'),
               ('Recover after refusal', '1234567 L R', '0 fx\n1 fxL\n1 fxLR'),
               ('Empty while full', '123456 - A', '1 fx123456\n1 fx123456\n0 fx123456')],
              'The current label fits, so `cap - used - 1` bytes remain for visible characters. '
              'An exact fit should succeed.',
              'Refuse only a larger suffix. Slide `extra + 1` bytes to include the source’s terminator.',
              'You checked space before the first write and handled the case where source and destination '
              'share storage. Both choices matter when a caller repeats an operation.',
              _APPEND),
    ]))


# The grader compiles with the native ABI. Derive boundary inputs for its size_t.
_MAX = (1 << (8 * calcsize('N'))) - 1
_LEVEL = _main(r"""
    unsigned char now, before;
    if (scanf("%hhu%hhu", &now, &before) != 2) return 1;
    printf("%d\n", delta(now, before));
""")
_INDEX = _main(r"""
    int found;
    size_t count;
    if (scanf("%d%zu", &found, &count) != 2) return 1;
    printf("%d\n", valid(found, count));
""")
_NARROW = _main(r"""
    unsigned value;
    if (scanf("%u", &value) != 1) return 1;
    uint16_t old = 88;
    int ok = set_channel(value, &old);
    printf("%d %u\n", ok, (unsigned)old);
""")

UNITS.append(dict(
    topic='C106', title='Catch the size that wraps',
    intro='A player draws the sound as a picture. A single wrong size can point the drawing '
          'code outside the image. Try the failure first with two tiny volume readings.',
    lessons=[
        _step('C106.1', 'Did the sound get quieter?',
              'Our readings are bytes, from 0 to 255. On this machine C promotes both to `int` '
              'for subtraction. A drop from 2 to 1 gives −1. Storing −1 in an unsigned byte '
              'wraps it around to 255.',
              'Input gives current and previous volume. Keep a decrease negative. '
              'Change the type of the local result to preserve the full difference.',
              """
              int delta(unsigned char now, unsigned char before) {
                  @@ change = now - before;
                  return change;
              }
              """, 'unsigned char', 'int',
              [('A tiny dip', '1 2', '-1'), ('Full drop', '0 255', '-255'),
               ('Full rise', '255 0', '255'), ('Steady', '150 150', '0')],
              'The subtraction already gave the right number. Which line stores it in too small a range?',
              'Use `int change` so both positive and negative answers survive.',
              'An expression can be evaluated in a wider type than either input. The next assignment '
              'can change its meaning again.',
              _LEVEL),

        _step('C106.2', 'A missing sample has no index',
              'A search returns a signed index or a negative value for failure. The array length '
              'has unsigned type `size_t`. Writing `(size_t)found` asks C to convert the result. '
              'Converting −1 gives the largest possible size.',
              'Return 1 only for an index from zero up to, but excluding, `count`. '
              'Reject every negative result before converting to `size_t`.',
              """
              #include <stddef.h>

              int valid(int found, size_t count) {
                  return @@;
              }
              """, '(size_t)found < count', 'found >= 0 && (size_t)found < count',
              [('Negative error, huge length', f'-2 {_MAX}', '0'), ('Ordinary miss', '-1 10', '0'),
               ('No samples', '0 0', '0'), ('First', '0 3', '1'), ('Last', '2 3', '1'),
               ('One beyond', '3 3', '0')],
              'The first case is arithmetic only. It models a very large count without allocating any storage.',
              'Check `found >= 0` first. Join it to the current test with `&&` so a failure stops there.',
              'A large unsigned conversion can appear to reject −1 correctly while admitting a different error like −2.',
              _INDEX),

        _step('C106.3', 'Keep channel zero special',
              'The device uses a 16-bit channel number. Converting 65536 to `uint16_t` '
              'produces zero. If you check only the stored value the evidence has already disappeared.',
              'Check the original number against `UINT16_MAX` before storing it. '
              'Printout shows success and the channel. A rejected change must preserve 88.',
              """
              #include <stdint.h>

              int set_channel(unsigned value, uint16_t *out) {
                  @@
                  *out = (uint16_t)value;
                  return 1;
              }
              """, '/* Check the range here. */', 'if (value > UINT16_MAX) return 0;',
              [('Would become zero', '65536', '0 88'), ('Last legal value', '65535', '1 65535'),
               ('Channel zero', '0', '1 0'), ('Would become one', '65537', '0 88'),
               ('Inside range', '77', '1 77')],
              '`UINT16_MAX` names the maximum of the destination type. The incoming value is unsigned.',
              'Return 0 when `value > UINT16_MAX` and keep the existing successful path.',
              'A cast requests a conversion. Checking the wider input first gives the conversion a safe range.',
              _NARROW),

        _step('C106.4', 'Can the sample count fit?',
              '`SIZE_MAX` is the largest `size_t`. A product above it wraps. Testing that product '
              'afterwards may see a perfectly ordinary small number. For a nonzero item size, '
              'integer division tells us how many whole items fit.',
              'Return 1 if `count * bytes` fits in `size_t`, including an exact fit. '
              'Any count of zero-byte items fits. Keep the check free of overflowing products.',
              """
              #include <stddef.h>
              #include <stdint.h>

              int fits(size_t count, size_t bytes) {
                  if (bytes == 0) return 1;
                  return count @@ SIZE_MAX / bytes;
              }
              """, '<', '<=',
              [('Largest whole batch', f'{_MAX // 9} 9', '1'),
               ('One extra', f'{_MAX // 9 + 1} 9', '0'), ('Zero bytes', f'{_MAX} 0', '1'),
               ('Zero items', f'0 {_MAX}', '1'), ('Single byte', f'{_MAX} 1', '1'),
               ('Very large items', f'2 {_MAX}', '0')],
              'If a shelf holds 15 bytes and each item needs 4, three items fit exactly within the allowance.',
              'Allow `count <= SIZE_MAX / bytes`. Keep the early return to avoid division by zero.',
              'The check proves the arithmetic fits. Actually obtaining that much memory is a separate question.',
              _numbers('fits', 'count bytes', 'size_t', '%d')),

        _step('C106.5', 'Fence off a slice',
              'The drawing code needs a slice starting at an offset. For a ten-byte buffer at offset 7 '
              'there are three bytes left. The tempting test `offset + length <= total` can wrap '
              'on a very large length.',
              'Input gives total bytes, offset and length. Return 1 only for a completely contained slice. '
              'Allow an empty slice at the end. Replace the addition with a safe check.',
              """
              #include <stddef.h>

              int inside(size_t total, size_t offset, size_t length) {
                  return @@;
              }
              """, 'offset + length <= total', 'offset <= total && length <= total - offset',
              [('End wraps to zero', f'8 1 {_MAX}', '0'), ('Exact tail', '10 7 3', '1'),
               ('Past tail', '10 7 4', '0'), ('Empty at end', '10 10 0', '1'),
               ('Empty beyond', '10 11 0', '0'), ('No storage', '0 0 0', '1')],
              'Check the starting offset before subtracting. An unsigned subtraction can wrap too.',
              'After `offset <= total` succeeds, compare `length` with `total - offset`.',
              'The first comparison makes the subtraction safe, and the second checks that every byte fits.',
              _numbers('inside', 'total offset length', 'size_t', '%d')),

        _step('C106.5', 'Validate the picture before drawing',
              'Each pixel needs two bytes. The stride is the distance in bytes between row starts. '
              'Two rows of three pixels with stride 8 occupy bytes 0–5 and 8–13. '
              'Only 14 bytes are needed because the last row needs no extra padding.',
              'Given width, height, stride and storage bytes, return 1 for a safe nonempty layout. '
              'Reject rows wider than the stride and any layout that would exceed storage. '
              'Handle values near `SIZE_MAX` without wrapping.',
              """
              #include <stddef.h>
              #include <stdint.h>

              int layout(size_t width, size_t height,
                         size_t stride, size_t bytes) {
                  if (width == 0 || height == 0) return 0;
                  if (width > SIZE_MAX / 2) return 0;
                  size_t row = width * 2;
                  @@
              }
              """, 'return row <= stride && height * stride <= bytes;',
              """
              if (row > stride || row > bytes) return 0;
              return height - 1 <= (bytes - row) / stride;
              """,
              [('Final padding omitted', '3 2 8 14', '1'), ('One byte short', '3 2 8 13', '0'),
               ('Rows overlap', '3 2 5 14', '0'), ('Just one row', '1 1 128 2', '1'),
               ('No rows', '3 0 8 14', '0'), ('No pixels', '0 2 4 8', '0'),
               ('No room for one row', '5 1 10 9', '0'), ('Tightly packed', '4 3 8 24', '1'),
               ('Width wraps', f'{_MAX // 2 + 1} 1 8 8', '0'),
               ('Height wraps', f'1 {_MAX // 2 + 1} 2 4', '0'), ('Zero stride', '1 1 0 2', '0')],
              'Check that a complete row fits in both stride and storage. This also proves stride is positive.',
              'Reserve `row` bytes for the last line. Compare `height - 1` with `(bytes - row) / stride`.',
              'You validated a two-dimensional image using one subtraction and one division. '
              'The proof came before the first address calculation.',
              _numbers('layout', 'width height stride bytes', 'size_t', '%d')),
    ]))


_CLIP = dedent("""
    #include <stdint.h>
    #include <stdlib.h>

    struct Clip {
        int *data;
        size_t used;
        size_t cap;
    };
""")
_CLONE = _main(r"""
    int sample;
    if (scanf("%d", &sample) != 1) return 1;
    int *copy = remember(&sample);
    sample = 0;
    if (copy == NULL) puts("missing");
    else if (copy == &sample) puts("borrowed");
    else {
        printf("%d\n", *copy);
        free(copy);
    }
""")
# Check that resetting the pointer also releases the allocation.
_TRACK_FREE = dedent("""
    #include <stdlib.h>
    static unsigned releases;
    void observe_free(void *p) {
        if (p) releases++;
        free(p);
    }
    #define free observe_free
""")
_DESTROY = _main(r"""
    size_t count;
    if (scanf("%zu", &count) != 1 || count > 8) return 1;
    struct Clip clip = {NULL, count, count};
    if (count) {
        clip.data = malloc(count * sizeof *clip.data);
        if (!clip.data) return 1;
    }
    destroy(&clip);
    destroy(&clip);
    if (releases != (count > 0)) {
        puts("expected one release per allocation");
        return 0;
    }
    printf("%s %zu %zu\n", clip.data == NULL ? "empty" : "live", clip.used, clip.cap);
""")
_WORD = calcsize('H')
_ELEMENT = calcsize('i')
# A nonzero failure number skips just that realloc. All successful calls use libc.
_RESIZE = dedent("""
    static unsigned calls, fail;
    void *try_realloc(void *old, size_t bytes) {
        calls++;
        if (calls == fail || bytes == 0 || bytes > 1024) return NULL;
        return realloc(old, bytes);
    }
""")
_RESERVE = _RESIZE + _main(r"""
    size_t want;
    if (scanf("%zu%u", &want, &fail) != 2 || want > 16) return 1;
    struct Clip clip = {malloc(2 * sizeof(int)), 1, 2};
    if (!clip.data) return 1;
    clip.data[0] = 42;
    int *before = clip.data;
    int ok = reserve(&clip, want);
    if (!clip.data) {
        puts("lost the original");
        if (fail == 1 && calls == 1) free(before);
        return 0;
    }
    printf("%d %zu %zu %d %u\n", ok, clip.used, clip.cap, clip.data[0], calls);
    free(clip.data);
""")
_TRANSFER = _main(r"""
    size_t n;
    if (scanf("%zu", &n) != 1 || n > 8) return 1;
    struct Clip src = {NULL, n, n}, dst = {0};
    if (n) {
        src.data = malloc(n * sizeof *src.data);
        if (!src.data) return 1;
        for (size_t i = 0; i < n; i++) src.data[i] = (int)i + 10;
    }
    int *original = src.data;
    transfer(&dst, &src);
    if (src.data || src.used || src.cap) puts("source still owns data");
    else if (dst.data != original || dst.used != n || dst.cap != n) puts("transfer incomplete");
    else {
        printf("%zu", dst.used);
        for (size_t i = 0; i < n; i++) printf(" %d", dst.data[i]);
        puts("");
    }
    free(original);
""")
_PUSH = _RESIZE + _main(r"""
    struct Clip clip = {0};
    int sample;
    if (scanf("%u", &fail) != 1) return 1;
    while (scanf("%d", &sample) == 1) {
        int ok = push(&clip, sample);
        putchar(ok ? '+' : '-');
        if (clip.used > clip.cap || clip.cap > 256 || (clip.cap && !clip.data)) {
            puts(" invalid clip");
            return 0;
        }
    }
    printf("|%zu/%zu", clip.used, clip.cap);
    for (size_t i = 0; i < clip.used; i++) printf(" %d", clip.data[i]);
    puts("");
    free(clip.data);
""")

UNITS.append(dict(
    topic='C107', title='Own a growing sound clip',
    intro='Record samples without knowing the final length. We will make memory requests fail on purpose '
          'so you can see whether the old recording survives.',
    lessons=[
        _step('C107.1', 'Keep the sound after the call',
              'The caller will reuse its input slot. Ask `malloc` for separate storage. '
              'The size is in bytes and `sizeof *copy` gives the size of one element. '
              'The returned address stays usable until its owner calls `free`.',
              'Return an independent copy of the integer at `source`. Return `NULL` if allocation fails. '
              'The checker changes the input to zero, reads your copy and releases it.',
              """
              #include <stdlib.h>

              int *remember(int *source) {
                  @@
              }
              """, 'int *copy = source;\nreturn copy;',
              """
              int *copy = malloc(sizeof *copy);
              if (copy == NULL) return NULL;
              *copy = *source;
              return copy;
              """,
              [('Keep the original', '42', '42'), ('Negative sample', '-7', '-7'),
               ('Zero still has its own slot', '0', '0')],
              'Copying an address leaves two names for the same slot. Start with `int *copy = malloc(sizeof *copy);`.',
              'Check `copy == NULL` before use. Put `*source` into `*copy`, then return the address `copy`.',
              'The local pointer disappears when the call ends. Its allocated integer lives until the caller releases it.',
              _CLONE),

        _step('C107.2', 'Leave an empty clip',
              'A clip holds a pointer, a live length and a capacity. With a pointer to a structure, '
              '`c->data` is shorthand for `(*c).data`. Calling `free(NULL)` is safe.',
              'After releasing the samples leave the clip empty, with a null pointer and both counts zero. '
              'The checker creates a clip of the given size and destroys it twice.',
              _CLIP + dedent("""
              void destroy(struct Clip *c) {
                  free(c->data);
                  c->data = NULL;
                  c->used = 0;
                  @@
              }
              """), '/* What still claims space? */', 'c->cap = 0;',
              [('Three live samples', '3', 'empty 0 0'), ('Already empty', '0', 'empty 0 0'),
               ('One sample', '1', 'empty 0 0')],
              'A capacity of three would tell the next caller there is still room for three writes.',
              'Reset the remaining field with `c->cap = 0;`.',
              'Destroying this object returns it to the same state as a brand-new clip. A repeated cleanup is safe.',
              _DESTROY, prelude=_TRACK_FREE),

        _step('C107.3', 'Pay for every element',
              'Our device records 16-bit samples. Ten samples need ten times the size of one sample. '
              '`sizeof *data` uses the pointed-to type without reading memory here. '
              'That works even when the pointer is currently null.',
              'Return the number of bytes needed for `count` samples. Return zero when the calculation '
              'would overflow. The guard is supplied. Fix the size it uses.',
              """
              #include <stddef.h>
              #include <stdint.h>

              size_t needed(size_t count) {
                  uint16_t *data = NULL;
                  size_t item = @@;
                  if (count > SIZE_MAX / item) return 0;
                  return count * item;
              }
              """, 'sizeof data', 'sizeof *data',
              [('Three samples', '3', str(3 * _WORD)), ('Empty', '0', '0'),
               ('Largest whole batch', str(_MAX // _WORD), str((_MAX // _WORD) * _WORD)),
               ('One too many', str(_MAX // _WORD + 1), '0')],
              'The starter measures an address. Which expression refers to one sample at that address?',
              'Use `sizeof *data` directly. The pointer itself may be a different size.',
              'Changing the element type now changes both the multiplication and its safety check together.',
              _numbers('needed', 'count', 'size_t', '%zu')),

        _step('C107.4', 'Survive a refused resize',
              'For a nonzero request, `realloc` can return a new address or fail with `NULL`. '
              'On failure the old block still belongs to you. Our `try_realloc` lets the test force that failure.',
              'The clip holds 42 in one of two slots. Input gives requested capacity (0–16) and a failure switch. '
              'Protect the old pointer if growth fails. Output is success, used, capacity, first sample and calls.',
              _CLIP + dedent("""
              void *try_realloc(void *old, size_t bytes);

              int reserve(struct Clip *c, size_t want) {
                  if (want <= c->cap) return 1;
                  @@
                  c->cap = want;
                  return 1;
              }
              """),
              """
              c->data = try_realloc(c->data, want * sizeof *c->data);
              if (c->data == NULL) return 0;
              """,
              """
              int *next = try_realloc(c->data, want * sizeof *c->data);
              if (next == NULL) return 0;
              c->data = next;
              """,
              [('Forced failure', '4 1', '0 1 2 42 1'), ('Growth', '4 0', '1 1 4 42 1'),
               ('No need to grow', '2 1', '1 1 2 42 0'), ('Keep existing space', '0 0', '1 1 2 42 0')],
              'If you assign `NULL` to `c->data`, which variable still holds the old address?',
              'Store the result in `int *next`. Return 0 on failure. Only then assign `c->data = next;`.',
              'The new address and capacity become visible together after success. Reacquire any pointers '
              'into the old allocation after a successful resize.',
              _RESERVE),

        _step('C107.6', 'Hand the clip to playback',
              'The recorder is done. Playback can take ownership without copying the samples. '
              'Copying the structure alone would leave two objects claiming the same allocation.',
              'The source and destination are distinct and the destination starts empty. '
              'Move the clip and leave the source empty. Keep the existing allocation alive. '
              'The printout shows the moved length and samples.',
              _CLIP + dedent("""
              void transfer(struct Clip *dst, struct Clip *src) {
                  *dst = *src;
                  @@
              }
              """), '/* Finish the handoff. */', 'src->data = NULL;\nsrc->used = 0;\nsrc->cap = 0;',
              [('Two owners?', '3', '3 10 11 12'), ('Empty clip', '0', '0'),
               ('Short clip', '1', '1 10'), ('Longer clip', '5', '5 10 11 12 13 14')],
              'Reset the source fields as in the cleanup step, but skip the call that releases the samples.',
              'Set `src->data` to `NULL` and both `src->used` and `src->cap` to zero.',
              'One object owns the storage before the transfer and one after it. Only the new owner should free it.',
              _TRANSFER),

        _step('C107.4', 'Keep recording through a failed request',
              'The recorder starts empty. On the first sample reserve one slot, then double capacity '
              'whenever full. A failed request drops only that sample. The next one can try again.',
              'Finish `push`. Input starts with the resize call to fail (0 for none), then the samples. '
              'The checker prints `+` or `-` per attempt, then `|used/cap` and the saved values. '
              'Keep the supplied overflow checks.',
              _CLIP + dedent("""
              void *try_realloc(void *old, size_t bytes);

              int push(struct Clip *c, int sample) {
                  if (c->used == c->cap) {
                      if (c->cap > SIZE_MAX / 2) return 0;
                      size_t next = c->cap * 2;
                      if (next == 0) next = 1;
                      if (next > SIZE_MAX / sizeof *c->data) return 0;
                      @@
                  }
                  c->data[c->used] = sample;
                  c->used++;
                  return 1;
              }
              """), 'return 0; /* Replace with a safe resize. */',
              """
              int *p = try_realloc(c->data, next * sizeof *c->data);
              if (p == NULL) return 0;
              c->data = p;
              c->cap = next;
              """,
              [('Retry after a drop', '2 10 20 30', '+-+|2/2 10 30'), ('No input', '0', '|0/0'),
               ('No room at first', '1 9 -2', '-+|1/1 -2'), ('First sample', '0 4', '+|1/1 4'),
               ('Grow again', '0 7 0 9 4 5', '+++++|5/8 7 0 9 4 5'),
               ('Failure at the end', '3 6 8 0', '++-|2/2 6 8'),
               ('Use spare capacity', '4 1 2 3 4', '++++|4/4 1 2 3 4')],
              'Use the reserve pattern from earlier. Passing a null old pointer requests a fresh allocation.',
              'Ask `try_realloc` for `next * sizeof *c->data` bytes. If the temporary pointer is null '
              'return 0. Otherwise publish the new pointer and capacity before the supplied write.',
              'You now have a growable recording. Try following the path of the original sample '
              'through a successful resize, a failed one and a retry.',
              _PUSH),
    ]))


_GRID = _main(r"""
    size_t n;
    int rows[3][4] = {{0}};
    if (scanf("%zu", &n) != 1 || n > 3) return 1;
    printf("%zu\n", storage(rows, n));
""")
_BEAT = _main(r"""
    size_t y, x;
    int notes[2][4] = {{7, 0, 9, 0}, {1, 2, 4, 8}};
    if (scanf("%zu%zu", &y, &x) != 2) return 1;
    printf("%d\n", beat(notes, y, x));
""")
_LIGHT = _main(r"""
    size_t pitch, y, x;
    int lights[10] = {0};
    if (scanf("%zu%zu%zu", &pitch, &y, &x) != 3 || pitch < 3 || pitch > 5) return 1;
    if (y >= 2 || x >= 3) return 1;
    mark(lights, pitch, y, x);
    for (size_t i = 0; i < 2 * pitch; i++) printf("%d", lights[i]);
    puts("");
""")
_ALLOC = dedent("""
    static unsigned calls, fail, live;
    void *try_malloc(size_t bytes) {
        calls++;
        if (calls == fail || bytes == 0 || bytes > 1024) return NULL;
        void *p = malloc(bytes);
        if (p) live++;
        return p;
    }

    void release(int *p) {
        if (p) live--;
        free(p);
    }
""")
_NEW_ROW = _ALLOC + _main(r"""
    size_t n;
    int spare = 77;
    int *row = &spare;
    if (scanf("%zu%u", &n, &fail) != 2 || n == 0 || n > 8) return 1;
    int ok = make_row(&row, n);
    if (!ok && row == &spare && live == 0) puts("unchanged");
    else if (ok && row && row != &spare && live == 1) {
        for (size_t i = 0; i < n; i++) row[i] = (int)i + 10;
        printf("new %d\n", row[n - 1]);
        release(row);
    } else puts("wrong owner");
""")
_SUM_ROW = _main(r"""
    int drums[] = {2, 1, 4}, bass[] = {8}, lead[] = {3, 9};
    int *rows[] = {drums, NULL, bass, lead};
    size_t lengths[] = {3, 0, 1, 2};
    size_t r;
    if (scanf("%zu", &r) != 1 || r > 3) return 1;
    printf("%d\n", row_total(rows, lengths, r));
""")
_BUILD = _ALLOC + _main(r"""
    size_t lengths[3];
    int *rows[3] = {NULL, NULL, NULL};
    if (scanf("%u%zu%zu%zu", &fail, &lengths[0], &lengths[1], &lengths[2]) != 4) return 1;
    for (size_t i = 0; i < 3; i++) if (lengths[i] > 8) return 1;
    if (!build(rows, lengths, 3)) {
        printf("stopped %u live\n", live);
        return 0;
    }
    printf("ready %u live", live);
    for (size_t i = 0; i < 3; i++) {
        if ((lengths[i] == 0) != (rows[i] == NULL)) {
            puts(" missing or extra row");
            return 0;
        }
        int total = 0;
        for (size_t j = 0; j < lengths[i]; j++) total += rows[i][j];
        printf(" %d", total);
        release(rows[i]);
    }
    printf(" | %u live\n", live);
""")

UNITS.append(dict(
    topic='C108', title='Build a beat sequencer',
    intro='Each instrument plays a row of beats. Start with a rectangular pattern, then give the drums '
          'and bass different lengths. Follow the addresses to see what changes.',
    lessons=[
        _step('C108.1', 'How big is a row?',
              'Read `int (*rows)[4]` from the name out. It is a pointer to an array of four integers. '
              'One dereference, `*rows`, gives a whole row. A second one gives the first integer.',
              'Return the space in bytes for `n` complete rows, with `n` from 0 to 3. '
              'Fix the operand of `sizeof` to measure one row.',
              """
              #include <stddef.h>

              size_t storage(int (*rows)[4], size_t n) {
                  return n * sizeof @@;
              }
              """, '**rows', '*rows',
              [('One instrument', '1', str(4 * _ELEMENT)), ('Three instruments', '3', str(12 * _ELEMENT)),
               ('No instruments', '0', '0'), ('Duet', '2', str(8 * _ELEMENT))],
              'Each extra star takes you one level deeper. How many are needed for the four-element object?',
              'Use `sizeof *rows`. The size of that array already includes all four elements.',
              'The parentheses matter. `int *rows[4]` would declare four pointers, a different arrangement.',
              _GRID),

        _step('C108.2', 'Read a beat by its coordinates',
              'The first row plays `7 0 9 0` and the second plays `1 2 4 8`. '
              'Each index starts at zero. C uses the row type to step over four integers at a time.',
              'Use the given row and column. Input `1 2` asks for the third beat in the second row. '
              'Keep the bounds check.',
              """
              #include <stddef.h>

              int beat(int (*notes)[4], size_t row, size_t col) {
                  if (row >= 2 || col >= 4) return -1;
                  return notes[@@][col];
              }
              """, '0', 'row',
              [('Bass, third beat', '1 2', '4'), ('Drums, third beat', '0 2', '9'),
               ('Rest', '0 3', '0'), ('Final beat', '1 3', '8'), ('Past the end', '0 4', '-1')],
              'The first pair of brackets chooses the instrument. The second chooses its beat.',
              'Read `notes[row][col]` after the existing check.',
              'The row width is part of the parameter type. A pointer to a pointer would require '
              'an actual table of addresses.',
              _BEAT),

        _step('C108.3', 'Light up the right pad',
              'Our controller has two rows of three lights. Each row may be followed by spare cells. '
              '`pitch` counts all cells from one row start to the next, including the spare ones.',
              'Input gives pitch, row and column. Set the selected light to 1. Coordinates are valid. '
              'The output shows all stored cells, including padding that must stay zero.',
              """
              #include <stddef.h>

              void mark(int *cells, size_t pitch, size_t row, size_t col) {
                  if (pitch < 3) return;
                  cells[@@] = 1;
              }
              """, 'row * 3 + col', 'row * pitch + col',
              [('One spare per row', '4 1 0', '00001000'), ('No padding', '3 1 2', '000001'),
               ('First row', '5 0 2', '0010000000'), ('Two spare cells', '5 1 2', '0000000100'),
               ('Middle light', '4 1 1', '00000100')],
              'With pitch 4 the second row begins at index 4, after the spare cell at index 3.',
              'Find the row start with `row * pitch` and add `col` to move across it.',
              'A flat view can select a smaller rectangle while keeping its parent’s full row pitch.',
              _LIGHT),

        _step('C108.4', 'Give the caller a fresh row',
              'The caller holds `int *row` and passes `&row`. The parameter `int **out` points to '
              'that pointer slot. Writing `*out` changes which block the caller sees.',
              'Allocate a row of 1 to 8 integers with `try_malloc`. Input gives length and a failure switch. '
              'On failure leave the old pointer alone. On success the checker fills the row from 10 upwards '
              'and prints the last value.',
              """
              #include <stdlib.h>

              void *try_malloc(size_t bytes);

              int make_row(int **out, size_t n) {
                  int *row = try_malloc(n * sizeof *row);
                  @@
                  *out = row;
                  return 1;
              }
              """, 'if (row == NULL) {\n    *out = NULL;\n    return 0;\n}', 'if (row == NULL) return 0;',
              [('Refused allocation', '3 1', 'unchanged'), ('Three beats', '3 0', 'new 12'),
               ('One beat', '1 0', 'new 10'), ('Full row', '8 0', 'new 17')],
              'There should be exactly one write through `out`, and only on success.',
              'If `row == NULL` just return 0. The supplied lines already handle success.',
              'The same publish-on-success rule now protects an address. Here the old pointer '
              'borrows a spare slot, so the caller has nothing to release before the handoff.',
              _NEW_ROW),

        _step('C108.5', 'Let instruments play different lengths',
              'The pointer table now has four rows. Drums play `2 1 4`, the next row is empty, '
              'bass plays `8` and lead plays `3 9`. An empty row has length zero and a null pointer.',
              'Input selects a row by index. Add all its beats, including the last one. '
              'Make sure an empty row never attempts a read.',
              """
              #include <stddef.h>

              int row_total(int **rows, const size_t *lengths, size_t r) {
                  int total = 0;
                  for (size_t i = 0; @@; i++) {
                      total += rows[r][i];
                  }
                  return total;
              }
              """, 'i + 1 < lengths[r]', 'i < lengths[r]',
              [('Drums', '0', '7'), ('Silent row', '1', '0'), ('Single beat', '2', '8'), ('Lead', '3', '12')],
              '`+=` adds to the current total. Trace the loop test with a length of 1.',
              'Test `i < lengths[r]` before each read. With length zero the first test fails.',
              'The indexing looks just like a rectangle, but each row now has its own pointer and length.',
              _SUM_ROW),

        _step('C108.5', 'Clean up an interrupted sound check',
              'The sequencer builds three independent rows. Empty rows stay null. The supplied loop '
              'fills each nonempty row with beats 1 through its length. A later allocation can still fail.',
              'Input gives the allocation to fail (0 for none), then three lengths from 0 to 8. '
              'On failure release every earlier row using `release`, which accepts `NULL`. '
              'On success the checker totals the beats and releases the rows. Finish with zero live blocks.',
              """
              #include <stdlib.h>

              void *try_malloc(size_t bytes);
              void release(int *p);

              int build(int **rows, const size_t *lengths, size_t n) {
                  for (size_t i = 0; i < n; i++) {
                      if (lengths[i] == 0) continue;
                      rows[i] = try_malloc(lengths[i] * sizeof *rows[i]);
                      if (rows[i] == NULL) {
                          @@
                          return 0;
                      }
                      for (size_t j = 0; j < lengths[i]; j++) {
                          rows[i][j] = (int)j + 1;
                      }
                  }
                  return 1;
              }
              """, '/* Undo earlier allocations here. */',
              """
              for (size_t k = 0; k < i; k++) {
                  release(rows[k]);
                  rows[k] = NULL;
              }
              """,
              [('Third allocation fails', '3 2 1 3', 'stopped 0 live'),
               ('Different lengths', '0 2 1 3', 'ready 3 live 3 1 6 | 0 live'),
               ('First fails', '1 1 2 3', 'stopped 0 live'), ('Second fails', '2 2 2 2', 'stopped 0 live'),
               ('Skip a silent row', '2 2 0 3', 'stopped 0 live'),
               ('Only one row needs storage', '2 0 4 0', 'ready 1 live 0 10 0 | 0 live'),
               ('All silent', '0 0 0 0', 'ready 0 live 0 0 0 | 0 live')],
              'If row 2 fails, rows 0 and 1 are your responsibility. Apply that pattern to a general index `i`.',
              'Loop with `size_t k = 0; k < i; k++`. Run `release(rows[k]);` and set each released slot to `NULL`.',
              'The first eight C units fit together here. You used a half-open range, pointers, '
              'careful sizing and an explicit owner to recover from failure halfway through a build.',
              _BUILD),
    ]))
