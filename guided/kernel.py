"""A music player in miniature. Each model runs in the ordinary C sandbox."""

from textwrap import dedent, indent


def _step(skill, title, explain, prompt, code, start, finish, cases, hint, nudge, takeaway, harness):
    """Keep the unchanged parts of a small edit identical in both versions."""
    template = dedent(code).strip() + '\n'
    assert template.count('@@') == 1
    line = template.partition('@@')[0].splitlines()[-1]
    margin = ' ' * (len(line) - len(line.lstrip()))

    def fill(fragment):
        body = dedent(fragment).strip().replace('\n', '\n' + margin)
        return template.replace('@@', body)

    return dict(skill=skill, title=title, explain=explain, prompt=prompt,
                starter=fill(start), solution=fill(finish), cases=cases,
                hints=[hint, nudge], takeaway=takeaway, harness=harness)


def _main(code):
    return '#include <stdio.h>\nint main(void) {\n' + indent(dedent(code).strip(), '    ') + '\n}\n'


def _call(name, args, unsigned=False, result='%d', reject=''):
    """One integer per argument, in function order. Permit hand-written input too."""
    fields = args.split()
    kind, fmt = ('unsigned', '%u') if unsigned else ('int', '%d')
    names = ', '.join(fields)
    addresses = ', '.join('&' + arg for arg in fields)
    guard = f' || {reject}' if reject else ''
    return _main(f"""
        {kind} {names};
        if (scanf("{fmt * len(fields)}", {addresses}) != {len(fields)}{guard}) return 1;
        printf("{result}\\n", {name}({names}));
    """)


_CALLS = dict(
    topic='L105', after='C101', title='Give a music player two syscalls',
    intro='How does a song reach the speakers? Start with the request a program makes to the kernel. '
          'Our pretend machine has a volume knob and eight audio slots. You can run its whole interface '
          'in C. Its numbers are invented and your real sound settings stay put.',
    lessons=[
        _step('L105.7', 'Pick up line four',
              'A system call, or syscall, asks the operating system to do a job. The kernel receives '
              'a number that selects the job. Here job 4 sets the volume. The checker calls your '
              'function and prints its answer.',
              'Fix one digit. Return 1 for job 4 and 0 for every other number.',
              """
              int is_volume(int number) {
                  return number == @@;
              }
              """, '1', '4',
              [('Set volume', '4', '1'), ('Old number', '1', '0'), ('Another job', '7', '0'),
               ('No such job', '-4', '0')],
              'The comparison `==` answers a yes-or-no question.',
              'Change the number to the right of `==` to 4.',
              'You just chose a job by number. Linux calls this dispatch. Its numbers depend on the '
              'machine interface used by the program.',
              _call('is_volume', 'number')),

        _step('C101.4', 'Turn it up to nine',
              'The caller also sends an argument, the level it wants. Suppose the player asks for '
              'volume 10 on a knob marked 0 through 9. Our kernel reports a bad argument with −22.',
              'Return the level unchanged from 0 to 9 inclusive. Reject both louder and quieter '
              'requests with `-22`. Try −1 in your head.',
              """
              int volume(int level) {
                  if (@@) return -22;
                  return level;
              }
              """, 'level > 9', 'level < 0 || level > 9',
              [('Below mute', '-1', '-22'), ('Mute', '0', '0'), ('Middle', '5', '5'),
               ('Last click', '9', '9'), ('Too loud', '10', '-22')],
              'Write down the two regions outside the knob. Either one should reject the request.',
              'Join `level < 0` and `level > 9` with `||`, C for “or”.',
              'The caller can send a value the knob cannot represent. Checking the argument protects '
              'the device rule even when the caller makes a mistake.',
              _call('volume', 'level')),

        _step('L105.5', 'Read the error slip',
              'Our raw result is a level or a negative error. A small library function can give the '
              'app a positive error number. For example, a result of −22 carries error number 22.',
              'Return the positive error number for any negative input and 0 on success. '
              'The inputs range from −100 to 100.',
              """
              int error_number(int raw) {
                  if (raw < 0) return @@;
                  return 0;
              }
              """, 'raw', '-raw',
              [('Bad level', '-22', '22'), ('Unknown job', '-38', '38'),
               ('Another error', '-7', '7'), ('Mute succeeds', '0', '0'), ('A level', '8', '0')],
              'Look at the sign in the first failing example. The size of the number is already right.',
              'C spells the opposite of `raw` as `-raw`.',
              'Many Linux C library wrappers return −1 on failure and save the positive code in '
              '`errno`. Our helper reports 0 on success for display. Real `errno` can keep an older value.',
              _call('error_number', 'raw', reject='raw < -100 || raw > 100')),

        _step('L105.7', 'Ask for space',
              'A full player has eight audio slots in use. Job 7 asks how many slots are free. '
              'A number we have never heard of must get its own error, even when the player is empty.',
              'For job 7 return the number of free slots. Keep `-38` for any other job here. '
              'The checker supplies the job number and the number of slots in use, from 0 to 8.',
              """
              int query(int number, int used) {
                  if (number == 7) return @@;
                  return -38;
              }
              """, 'used', '8 - used',
              [('Two slots busy', '7 2', '6'), ('All available', '7 0', '8'),
               ('No room', '7 8', '0'), ('Wrong job', '8 2', '-38')],
              'If two of eight slots are busy, how many could accept a new sound?',
              'Subtract `used` from the total of eight.',
              'A return value of 0 can be a completely successful answer. Negative results carry '
              'errors in this little interface.',
              _call('query', 'number used')),

        _step('L105.7', 'Wire up the player',
              'Now one function routes both jobs. Callers send a job number and a level. '
              'The kernel already knows how many slots are in use. The checker prints the app’s '
              'result and error number, so raw −22 appears as `-1 22`.',
              'Fix `dispatch`. For job 4 return the level if it is 0–9, otherwise −22. For job 7 '
              'ignore the level and report free slots out of eight. Return −38 for unknown jobs. '
              'Input order is `number level used`.',
              """
              int dispatch(int number, int level, int used) {
                  @@
              }
              """,
              """
              if (number == 4) return level;
              if (number == 7) return used;
              return 0;
              """,
              """
              if (number == 4) {
                  if (level < 0 || level > 9) return -22;
                  return level;
              }
              if (number == 7) return 8 - used;
              return -38;
              """,
              [('Volume too high', '4 10 0', '-1 22'), ('Volume below zero', '4 -1 1', '-1 22'),
               ('Last click', '4 9 2', '9 0'), ('Quiet', '4 0 8', '0 0'),
               ('Room for five', '7 81 3', '5 0'), ('Full queue', '7 -3 8', '0 0'),
               ('Empty queue', '7 9 0', '8 0'), ('Unknown job wins', '11 99 1', '-1 38')],
              'Make the level check inside the job 4 branch. Should a bad level affect job 7?',
              'Give job 4 braces for its two returns, use `8 - used` for job 7 and let unknown '
              'jobs fall through to a final error return.',
              'Your interface now has a caller, a dispatcher and error handling. In L105 you can '
              'follow those same roles across a real Linux syscall boundary.',
              _main(r"""
                  int number, level, used;
                  if (scanf("%d%d%d", &number, &level, &used) != 3) return 1;
                  if (used < 0 || used > 8) return 1;
                  int raw = dispatch(number, level, used);
                  if (raw < 0) printf("-1 %u\n", 0u - (unsigned)raw);
                  else printf("%d 0\n", raw);
              """)),
    ],
)


_FILES = dict(
    topic='L106', after='C102', title='Play one song through two handles',
    intro='Two controls can move the same playback position. Use four array slots to see how Linux '
          'file descriptors can share a position, then make your own three-byte player. '
          'The song and its open files live entirely in arrays.',
    lessons=[
        _step('L106.1', 'Find the right handle',
              'A file descriptor, often called `fd`, is an integer index. Our four slots store '
              'open file IDs. Descriptors 0 and 2 both point to file ID 1. A slot holding −1 is closed.',
              'Look up the requested descriptor instead of always using the first one. '
              'Leave the bounds check before the lookup.',
              """
              int file_id(int fd) {
                  int slots[4] = {1, 0, 1, -1};
                  if (fd < 0 || fd >= 4) return -1;
                  return slots[@@];
              }
              """, '0', 'fd',
              [('Second slot', '1', '0'), ('First slot', '0', '1'), ('Twin', '2', '1'),
               ('Closed', '3', '-1'), ('Before start', '-1', '-1'), ('Past end', '4', '-1')],
              'Which part of `slots[0]` picks the first slot?',
              'Use `fd` between the square brackets.',
              'Two different indices can hold the same ID. That is how our table draws two '
              'arrows to the same open file description.',
              _call('file_id', 'fd')),

        _step('L106.2', 'Find the bookmark',
              'Each open file description has a position. The two descriptions here play the '
              'same song independently. One has reached byte 5, the other byte 9. Which one moves '
              'if you press play on handle 2?',
              'Look up the file ID, then return its position. Keep −1 for a closed or invalid handle.',
              """
              int tell(int fd) {
                  int slots[4] = {1, 0, 1, -1};
                  int position[2] = {5, 9};
                  if (fd < 0 || fd >= 4) return -1;
                  int id = slots[fd];
                  if (id < 0) return -1;
                  return position[@@];
              }
              """, '0', 'id',
              [('Handle 2', '2', '9'), ('Its twin', '0', '9'), ('Independent open', '1', '5'),
               ('Closed handle', '3', '-1'), ('Outside the table', '-1', '-1')],
              'The position array has only two elements. A descriptor of 2 cannot index it.',
              'Use `position[id]` to follow the second arrow.',
              'Sharing the song and sharing a bookmark are different choices. Opening a file twice '
              'gives each open its own position.',
              _call('tell', 'fd')),

        _step('L106.2', 'Advance exactly once',
              'Our song has bytes at positions 0, 1 and 2. Reading one records the old index and '
              'moves the bookmark forward. The caller sees changes you make to its array.',
              'Fix the update so a read advances by one. Input is `id first_position second_position`. '
              'The checker prints the byte index read, or −1 at the end, followed by both new positions.',
              """
              int read_one(int id, int position[]) {
                  if (id < 0 || id >= 2) return -1;
                  int old = position[id];
                  if (old >= 3) return -1;
                  position[id] = @@;
                  return old;
              }
              """, 'old', 'old + 1',
              [('First sound', '1 0 0', '0 0 1'), ('Final byte', '0 2 1', '2 3 1'),
               ('Middle', '1 3 1', '1 3 2'), ('Song over', '0 3 2', '-1 3 2')],
              'The returned index and the stored index differ by one after a successful read.',
              'Assign `old + 1` to the selected position. Leave `return old` alone.',
              'The model returns a byte index to make the movement visible. A real `read` reports '
              'a byte count, with 0 for end of file on a positive-length regular file read.',
              _main(r"""
                  int id, p[2];
                  if (scanf("%d%d%d", &id, &p[0], &p[1]) != 3) return 1;
                  int byte = read_one(id, p);
                  printf("%d %d %d\n", byte, p[0], p[1]);
              """)),

        _step('L106.6', 'Reuse an empty slot',
              'Closing a handle leaves a hole. A duplicate can use the lowest free slot, even '
              'when that slot used to point somewhere else. Our loop already finds the hole.',
              'Make the duplicate share the original file ID. Input is the descriptor to duplicate '
              'followed by the four slots. The checker prints the new descriptor, or −1 on failure, '
              'and the updated table.',
              """
              int duplicate(int fd, int slots[]) {
                  if (fd < 0 || fd >= 4 || slots[fd] < 0) return -1;
                  for (int i = 0; i < 4; i++) {
                      if (slots[i] < 0) {
                          slots[i] = @@;
                          return i;
                      }
                  }
                  return -1;
              }
              """, 'fd', 'slots[fd]',
              [('Reuse slot zero', '2 -1 0 1 -1', '0 1 0 1 -1'),
               ('Last opening', '1 1 0 1 -1', '3 1 0 1 0'),
               ('No room', '0 1 0 1 1', '-1 1 0 1 1'),
               ('Closed source', '3 1 0 1 -1', '-1 1 0 1 -1'),
               ('Bad source', '4 0 1 -1 0', '-1 0 1 -1 0')],
              'The old descriptor names a slot. What value was stored in it?',
              'Assign `slots[fd]` into `slots[i]`. A duplicate adds an arrow to the same file.',
              'You can now explain why keeping a closed descriptor number is risky. A future '
              'duplicate may give that number a new meaning.',
              _main(r"""
                  int fd, s[4];
                  if (scanf("%d%d%d%d%d", &fd, &s[0], &s[1], &s[2], &s[3]) != 5) return 1;
                  int copy = duplicate(fd, s);
                  printf("%d %d %d %d %d\n", copy, s[0], s[1], s[2], s[3]);
              """)),

        _step('L106.2', 'Run the three-byte player',
              'Each input number presses play on one handle. Slots `{1, 0, 1, -1}` point to '
              'two positions starting at 0. Predict `0 2 1` before running. Which press repeats '
              'the first byte?',
              'For each press, return the old byte index and advance its position once. Return −1 '
              'at position 3 and −2 for a bad or closed handle. Failed reads leave both positions '
              'alone. Each output line shows one result.',
              """
              int play(int fd, int slots[], int position[]) {
                  if (fd < 0 || fd >= 4) return -2;
                  int id = slots[fd];
                  if (id < 0) return -2;
                  @@
              }
              """, 'return position[id];',
              """
              int byte = position[id];
              if (byte >= 3) return -1;
              position[id] = byte + 1;
              return byte;
              """,
              [('Twins and a fresh start', '0 2 1', '0\n1\n0'),
               ('Hear both endings', '2 1 0 1 2 0 1 1', '0\n0\n1\n1\n2\n-1\n2\n-1'),
               ('Skip broken buttons', '-1 3 1 4 1 2', '-2\n-2\n0\n-2\n1\n0'),
               ('Hold one button', '0 0 0 0 2', '0\n1\n2\n-1\n-1')],
              'Make a column for each position and track which column each press reaches.',
              'Save the old `position[id]`. Guard its end, increment that one element, and return '
              'the saved number.',
              'Handles 0 and 2 made one stream of positions. Handle 1 started its own. In L106 '
              'you can hear the same rhythm in a sequence of real one-byte reads.',
              _main(r"""
                  int fd, slots[4] = {1, 0, 1, -1}, position[2] = {0, 0};
                  while (scanf("%d", &fd) == 1)
                      printf("%d\n", play(fd, slots, position));
              """)),
    ],
)


_SCHEDULER = dict(
    topic='L117', after='C103', title='Who gets the next beat?',
    intro='The player needs CPU time to decode music. Three other jobs want a turn too. '
          'Build a scheduler for one pretend CPU, one tick at a time. Its simple round-robin rule '
          'lets you predict each turn by hand. Linux has several scheduling policies.',
    lessons=[
        _step('L117.1', 'Waiting or running?',
              'Picture four chairs beside a drum kit. A job that can play is ready. Only one can '
              'be at the drums. We label the states 0 asleep, 1 ready, 2 running and 3 finished.',
              'A new turn is available. Return 1 only for a job waiting in the ready state. '
              'Change one digit.',
              """
              int waiting(int state) {
                  return state == @@;
              }
              """, '2', '1',
              [('Ready', '1', '1'), ('At the drums', '2', '0'), ('Asleep', '0', '0'),
               ('Finished', '3', '0')],
              'A job already at the drums has its turn.',
              'Compare `state` with the label for ready, 1.',
              'A wakeup can make a task ready long before it runs. A real trace needs switch '
              'events to tell you when the task actually reached the CPU.',
              _call('waiting', 'state')),

        _step('L117.2', 'Time the wait',
              'The decoder slept until tick 4 when the next clip arrived. At tick 7 the scheduler '
              'gave it the CPU. Only the three ticks after waking count as ready-queue delay.',
              'Given wake and start ticks in the range 0–1000, return the wait after waking. '
              'Keep −1 if the events are out of order.',
              """
              int delay(int wake, int start) {
                  if (start < wake) return -1;
                  return @@;
              }
              """, 'start', 'start - wake',
              [('Three ticks waiting', '4 7', '3'), ('Straight to work', '9 9', '0'),
               ('Earlier start', '8 2', '-1'), ('Wake at zero', '0 21', '21')],
              'A tick number is a point in time. A delay is the distance between two points.',
              'The later event is `start`. Subtract `wake` from it.',
              'The time spent sleeping before tick 4 belongs to a different interval. A slow '
              'decoder may simply have waited a long time for its turn.',
              _call('delay', 'wake start', reject='wake < 0 || start < 0 || wake > 1000 || start > 1000')),

        _step('L117.1', 'Go around the circle',
              'Our cursor names the first chair to check. The next three follow around the '
              'circle. For cursor 3, the sums 3, 4, 5, 6 must become chair numbers 3, 0, 1, 2.',
              'Use the cursor and step to search all four chairs, wrapping at 4. Input is '
              '`cursor` followed by states for chairs 0–3. Return the first ready chair or −1. '
              '`const` means this search can only read the states.',
              """
              int choose(int cursor, const int state[]) {
                  for (int step = 0; step < 4; step++) {
                      int chair = @@;
                      if (state[chair] == 1) return chair;
                  }
                  return -1;
              }
              """, 'cursor', '(cursor + step) % 4',
              [('Past the end', '3 1 1 0 0', '0'), ('Start here', '2 1 0 1 1', '2'),
               ('Fourth chair checked', '1 1 0 0 3', '0'), ('No ready job', '3 3 0 0 0', '-1'),
               ('Skip a finished job', '0 3 0 1 1', '2')],
              'Each loop step adds one to the starting chair. Keep the result between 0 and 3.',
              'Add `cursor + step` in parentheses. Use `% 4` to take the remainder.',
              'One lap is enough to distinguish an idle CPU from one with work waiting. '
              'A search for a ready job must also stop when everyone sleeps.',
              _main(r"""
                  int c, s[4];
                  if (scanf("%d%d%d%d%d", &c, &s[0], &s[1], &s[2], &s[3]) != 5 ||
                      c < 0 || c > 3) return 1;
                  printf("%d\n", choose(c, s));
              """)),

        _step('C103.1', 'Hand over the cursor',
              'After a turn, begin the next search at the chair after the winner. The caller '
              'hands us the address of its cursor. Writing `*cursor` moves the bookmark it will '
              'use next time.',
              'Fix the update. Input is `old_cursor winner`. Printout is the new cursor. '
              'Winner −1 means nobody played, so leave the old cursor alone.',
              """
              void advance(int *cursor, int winner) {
                  if (winner < 0) return;
                  *cursor = @@;
              }
              """, 'winner', '(winner + 1) % 4',
              [('Winner skipped two seats', '0 2', '3'), ('Wrap around', '2 3', '0'),
               ('No winner', '2 -1', '2'), ('First chair', '0 0', '1')],
              'Advance from the chair that actually played. The search may have skipped several.',
              'Take the remainder of `winner + 1` after division by 4.',
              'The winner is passed by value. The cursor is shared through a pointer. '
              'Now the next call can pick up where the music stopped.',
              _main(r"""
                  int cursor, winner;
                  if (scanf("%d%d", &cursor, &winner) != 2) return 1;
                  if (winner < -1 || winner >= 4) return 1;
                  advance(&cursor, winner);
                  printf("%d\n", cursor);
              """)),

        _step('L117.1', 'Schedule a four-beat bar',
              'Replace each state with the beats of work left. Any positive count means ready. '
              'A turn uses one beat. The checker calls `tick` four times to see whether your '
              'scheduler remembers its choices.',
              'Input is `cursor` and four counts. Each tick, pick the first ready chair from the '
              'cursor, consume one beat, advance past the winner and return its chair. If idle, '
              'return −1 and change nothing. Output gives four winners, then the final cursor and counts.',
              """
              int tick(int *cursor, int left[]) {
                  for (int step = 0; step < 4; step++) {
                      int chair = (*cursor + step) % 4;
                      if (left[chair] > 0) {
                          @@
                          return chair;
                      }
                  }
                  return -1;
              }
              """, '/* Record one beat of work and move the cursor. */',
              """
              left[chair]--;
              *cursor = (chair + 1) % 4;
              """,
              [('Give everyone a turn', '0 2 1 0 1', '0 1 3 0\n1 0 0 0 0'),
               ('Nobody ready', '3 0 0 0 0', '-1 -1 -1 -1\n3 0 0 0 0'),
               ('Solo', '1 0 0 5 0', '2 2 2 2\n3 0 0 1 0'),
               ('Start on the last chair', '3 2 0 2 3', '3 0 2 3\n0 1 0 1 1'),
               ('Stop after one', '0 0 0 0 1', '3 -1 -1 -1\n0 0 0 0 0')],
              'Trace one tick on paper. Lower the count at the winning chair and circle the '
              'next chair before doing a second tick.',
              'Before returning, subtract one from `left[chair]` and assign `(chair + 1) % 4` '
              'through the pointer.',
              'You wrote a round-robin scheduler. L117 adds a harder question. If CPU time '
              'has different weights, whose turn would be fair?',
              _main(r"""
                  int c, a[4];
                  if (scanf("%d%d%d%d%d", &c, &a[0], &a[1], &a[2], &a[3]) != 5 ||
                      c < 0 || c > 3) return 1;
                  for (int i = 0; i < 4; i++) {
                      if (c < 0 || c > 3) return 1;
                      printf("%d%c", tick(&c, a), i == 3 ? '\n' : ' ');
                  }
                  printf("%d %d %d %d %d\n", c, a[0], a[1], a[2], a[3]);
              """)),
    ],
)

_FRAMES = dict(
    topic='L122', after='C104', title='Find room for eight frames',
    intro='The decoder needs a place to put samples. Imagine physical memory as eight equal-sized '
          'frames, numbered 0 through 7. You will use one bit per frame to model the alignment '
          'and size rules of a buddy allocator. The real kernel tracks free blocks in lists.',
    lessons=[
        _step('L122.2', 'Double the block',
              'A frame can hold one page. An order-0 block holds one frame, order 1 holds two, '
              'and order 2 holds four. In C each one-place left shift doubles the value of `1u`, '
              'an unsigned one.',
              'For orders 0 through 3, shift one by the order to return the number of frames.',
              """
              unsigned frames(unsigned order) {
                  return 1u @@ order;
              }
              """, '+', '<<',
              [('Order two', '2', '4'), ('One frame', '0', '1'), ('A pair', '1', '2'),
               ('All eight', '3', '8')],
              'Count the doublings in 1, 2, 4, 8. Adding the order only works for the first two.',
              'The operator for shifting left is `<<`.',
              'Orders count doublings. A free block at order 3 represents eight frames, '
              'and splitting it once gives two order-2 blocks.',
              _call('frames', 'order', unsigned=True, result='%u', reject='order > 3')),

        _step('L122.3', 'Fit a three-frame sound',
              'A request for three frames needs a block of four. Starting with one frame, '
              'double the candidate until it can fit the request. Stop as soon as it fits.',
              'Fix the loop test so requests for 1–8 frames get the smallest power of two that '
              'fits. The checker prints the block size in frames.',
              """
              unsigned span(unsigned need) {
                  unsigned size = 1;
                  while (size @@ need && size < 8) size *= 2;
                  return size;
              }
              """, '<=', '<',
              [('An exact pair', '2', '2'), ('One frame', '1', '1'), ('Round up', '3', '4'),
               ('An exact four', '4', '4'), ('One more', '5', '8'), ('Whole pool', '8', '8')],
              'Try the request 2 with `size` already at 2. Should another doubling happen?',
              'Keep doubling only while `size < need` and within the eight-frame limit.',
              'A three-frame sample occupies a whole four-frame block. Even the unused '
              'fourth frame belongs to that allocation until release.',
              _call('span', 'need', unsigned=True, result='%u')),

        _step('L122.4', 'Find the other half',
              'Split frames 0–3 into two blocks starting at 0 and 2. They are buddies. '
              'The block starting at 4 touches 2–3 but belongs to a different parent. '
              'Buddy bases differ in exactly the bit equal to their block size.',
              'Given the aligned base and the size (1, 2 or 4), flip that bit to return the '
              'buddy’s base. Leave the other bits alone.',
              """
              unsigned buddy(unsigned base, unsigned size) {
                  return base @@ size;
              }
              """, '+', '^',
              [('Right half goes left', '2 2', '0'), ('Left half goes right', '4 2', '6'),
               ('End frame', '7 1', '6'), ('Upper four', '4 4', '0'),
               ('Lower four', '0 4', '4'), ('Upper pair', '6 2', '4')],
              'For size 2, base 0 must turn into 2 and base 2 must turn back into 0.',
              'Exclusive OR, spelled `^`, toggles just the positions where the second operand has a 1.',
              'Two equally sized free blocks can merge only when they are buddies. '
              'That alignment rule will shape your search for space.',
              _call('buddy', 'base size', unsigned=True, result='%u')),

        _step('C104.5', 'Light up a whole block',
              'A bitmap puts frame 0 on the right. A 1 means occupied. For a two-frame block, '
              '`(1u << 2) - 1u` produces binary `11`. A block starting at frame 2 needs `1100`, '
              'which is 12 in decimal.',
              'Shift the low bits to the requested base. Input is an aligned base and block size '
              'within the eight frames. The checker prints your mask in decimal.',
              """
              unsigned block(unsigned base, unsigned size) {
                  unsigned low = (1u << size) - 1u;
                  return low @@ base;
              }
              """, '+', '<<',
              [('Middle pair', '2 2', '12'), ('First four', '0 4', '15'),
               ('Last four', '4 4', '240'), ('Top bit', '7 1', '128'), ('All bits', '0 8', '255')],
              'Start with binary `11`. Move both ones together by the number of places in `base`.',
              'Use the same shift operator as in `1u << size`, this time on `low`.',
              'Now `used & mask` detects even one busy frame in the block. A zero result '
              'means the whole candidate is free.',
              _call('block', 'base size', unsigned=True, result='%u',
                    reject='base >= 8 || size == 0 || size > 8 - base')),

        _step('L122.7', 'Reserve a sample buffer',
              'Compare two pools. Mask 15 occupies the low four frames. Mask 85 occupies '
              'alternating frames. Both have four free frames. Can each supply a pair?',
              'Input is an occupied mask from 0–255 and a request for 1–8 frames. Take the first '
              'free aligned block of the rounded size. Set all its bits. Return the base, or −1 '
              'with no change on failure. The checker also prints the final mask.',
              """
              int reserve(unsigned *used, unsigned need) {
                  unsigned size = 1;
                  while (size < need && size < 8) size *= 2;
                  for (unsigned base = 0; base < 8; base += size) {
                      unsigned mask = ((1u << size) - 1u) << base;
                      @@
                  }
                  return -1;
              }
              """,
              """
              if (*used == 0) {
                  *used = mask;
                  return (int)base;
              }
              """,
              """
              if ((*used & mask) == 0) {
                  *used |= mask;
                  return (int)base;
              }
              """,
              [('Low four busy', '15 2', '4 63'), ('Same free count, scattered', '85 2', '-1 85'),
               ('Round three up', '1 3', '4 241'), ('Exact fit', '0 4', '0 15'),
               ('Only an unaligned run', '249 2', '-1 249'), ('Last frame', '127 1', '7 255'),
               ('All occupied', '255 1', '-1 255'), ('Whole pool', '0 5', '0 255'),
               ('Keep the other half', '240 3', '0 255')],
              'The current test insists the entire pool is empty. Which bits tell you whether '
              'the proposed block alone is empty?',
              'Check `(*used & mask) == 0`. Bitwise OR keeps existing bits and sets the '
              'new ones. Store `*used | mask` back into `*used`.',
              'A free-frame count misses fragmentation. In L122 you can replace this eight-bit '
              'search with explicit block splitting and merging and check the same alignment rule.',
              _main(r"""
                  unsigned used, need;
                  if (scanf("%u%u", &used, &need) != 2) return 1;
                  int base = reserve(&used, need);
                  printf("%d %u\n", base, used);
              """)),
    ],
)

_PAGES = dict(
    topic='L120', after='C104', title='Follow a byte through two tables',
    intro='Your player asks for byte 6. The sample actually lives at byte 10 of physical memory. '
          'Build a tiny page-table walker to explain why. We use six-bit virtual addresses and '
          'four-byte pages so the entire machine fits on paper.',
    lessons=[
        _step('L120.2', 'Keep the place on the page',
              'A virtual address is a byte number the program uses. Every group of four bytes '
              'forms a page. Addresses 4, 5, 6, 7 have offsets 0, 1, 2, 3 inside their page. '
              'Only the low two bits matter for this offset.',
              'Change the mask to return the offset for any address from 0 to 63. '
              'Try address 6, binary `000110`.',
              """
              unsigned offset(unsigned address) {
                  return address & @@;
              }
              """, '1u', '3u',
              [('Byte 6', '6', '2'), ('End of a page', '7', '3'), ('Fresh page', '8', '0'),
               ('Second byte', '1', '1'), ('Last address', '63', '3')],
              'A one-bit mask can only return 0 or 1. You need four possible values.',
              'Two ones in binary make 3 in decimal. Use `3u` for the mask.',
              'A page can move to another frame, but byte 2 of the page remains byte 2 '
              'of that frame.',
              _call('offset', 'address', unsigned=True, result='%u')),

        _step('L120.2', 'Read two directions',
              'Read a six-bit address in pairs. For `10 01 11` the first pair picks directory '
              'entry 2, the middle pair picks table entry 1, and the final pair picks byte 3. '
              'The directory expression is supplied.',
              'Extract the middle pair from an address in 0–63. The checker prints the directory '
              'index followed by your table index. Decimal 39 is `10 01 11`.',
              """
              unsigned table_index(unsigned address) {
                  return @@;
              }
              """, 'address >> 2', '(address >> 2) & 3u',
              [('Three different pairs', '39', '2 1'), ('High bits only', '48', '3 0'),
               ('Low bits only', '3', '0 0'), ('Middle pair', '8', '0 2'),
               ('Last byte', '63', '3 3')],
              'Shifting right twice removes the byte offset. The directory bits are still there.',
              'Keep the low two bits after shifting by writing `(address >> 2) & 3u`.',
              'A shift brings a field to the right edge. A mask trims off the fields above it.',
              _main(r"""
                  unsigned address;
                  if (scanf("%u", &address) != 1) return 1;
                  printf("%u %u\n", address >> 4, table_index(address));
              """)),

        _step('L120.4', 'Spot a forbidden write',
              'Each final table entry packs the frame number above two flags. Mask 1 means '
              'present. Mask 2 means writable. Entry 9, binary `1001`, is present, read-only, '
              'and points to frame 2.',
              'Input is `entry writing` where 1 means write and 0 means read. Reject an absent '
              'page with −1 first. Then reject a write to a read-only page with −2. Otherwise '
              'return the frame number.',
              """
              int frame(unsigned entry, unsigned writing) {
                  if ((entry & 1u) == 0) return -1;
                  if (@@) return -2;
                  return (int)(entry >> 2);
              }
              """, 'writing', 'writing && (entry & 2u) == 0',
              [('Allowed write', '19 1', '4'), ('Read the same frame', '19 0', '4'),
               ('Protected write', '9 1', '-2'), ('Allowed read', '9 0', '2'),
               ('Absent even with write bit', '2 1', '-1'), ('Absent on read', '0 0', '-1'),
               ('Frame zero', '3 1', '0')],
              'A write alone does not imply an error. Which flag would allow it?',
              'Use `writing && (entry & 2u) == 0`. The parentheses make the mask happen '
              'before the comparison.',
              'You can now distinguish a missing mapping from a permission problem. A real '
              'fault handler may resolve some faults and retry the instruction.',
              _call('frame', 'entry writing', unsigned=True)),

        _step('L120.2', 'Land on a physical byte',
              'Frame 2 starts at physical byte 8 because each frame holds four bytes. '
              'The offset tells you how far to walk from that start.',
              'Input is the frame number (0–7) and the original virtual address (0–63). '
              'Return the physical byte number. Keep only the original offset.',
              """
              unsigned physical(unsigned frame, unsigned address) {
                  unsigned start = frame * 4;
                  return start + @@;
              }
              """, 'address', '(address & 3u)',
              [('The opening puzzle', '2 6', '10'), ('Last byte of memory', '7 63', '31'),
               ('First physical frame', '0 47', '3'), ('Exact boundary', '5 16', '20'),
               ('One byte in', '1 1', '5')],
              'At address 6 the offset is only 2. Adding the whole virtual address gives 14.',
              'Add `(address & 3u)` to the frame start. Keep the parentheses.',
              'The table translated the page number. The last two bits came straight through.',
              _call('physical', 'frame address', unsigned=True, result='%u')),

        _step('L120.2', 'Walk the player’s address space',
              'A root entry tells you where a four-entry table starts in `leaf`. A negative '
              'root means the table is missing. Root entries 0 and 3 share their table, so '
              'addresses 6 and 54 should reach the same sound.',
              'Finish `walk(address, writing)`. Look up the middle pair within the selected table. '
              'Return −1 for an absent page, −2 for a forbidden write, or the physical byte number. '
              'Bit 0 means present and bit 1 allows writes.',
              """
              int walk(unsigned address, unsigned writing) {
                  int root[4] = {4, -1, 0, 4};
                  unsigned leaf[8] = {13, 7, 0, 3, 19, 9, 2, 31};
                  if (address >= 64) return -1;
                  int start = root[address >> 4];
                  if (start < 0) return -1;

                  @@
              }
              """,
              """
              unsigned entry = leaf[start];
              if (writing) return -2;
              return (int)entry;
              """,
              """
              unsigned index = (address >> 2) & 3u;
              unsigned entry = leaf[start + index];
              if ((entry & 1u) == 0) return -1;
              if (writing && (entry & 2u) == 0) return -2;
              unsigned frame = entry >> 2;
              return (int)(frame * 4 + (address & 3u));
              """,
              [('Byte 6 lives at 10', '6 0', '10'), ('Alias', '54 0', '10'),
               ('Protected write', '6 1', '-2'), ('Writable page', '15 1', '31'),
               ('Root missing', '19 0', '-1'), ('Leaf missing', '40 0', '-1'),
               ('Presence before permission', '8 1', '-1'), ('Other table', '32 0', '12'),
               ('Frame zero', '47 1', '3'), ('Last virtual byte', '63 0', '31'),
               ('Address too large', '64 0', '-1')],
              'For address 6 the table starts at 4 and the middle pair is 1. Entry 5 holds 9. '
              'Trace the read and the write separately.',
              'Fetch `leaf[start + ((address >> 2) & 3u)]`. Check presence before write access. '
              'Multiply `entry >> 2` by four and add the low two bits of the address.',
              'You have built a two-level translation with permissions and aliases. L120 '
              'extends the walk to larger tables, cached translations and huge pages.',
              _call('walk', 'address writing', unsigned=True)),
    ],
)


_INTERRUPTS = dict(
    topic='L132', after='C105', title='Ring once for three sounds',
    intro='A sound device can finish several buffers before it rings the CPU’s doorbell. Model '
          'four buffers with four bits. An interrupt handler will record the news and a worker '
          'will release buffers later. This paper device runs one action at a time. Real devices '
          'also need their own acknowledgement protocol and synchronization.',
    lessons=[
        _step('L132.2', 'Which bells can you hear?',
              'The device raises a pending bit for each finished buffer. An enable mask chooses '
              'which bits can call for attention now. Binary `1101` and `0111` have bits 0 and 2 '
              'in common. That gives `0101`, or 5.',
              'Fix one operator. Return the bits present in both `pending` and `enabled`. '
              'Inputs and output are decimal masks from 0 to 15.',
              """
              unsigned visible(unsigned pending, unsigned enabled) {
                  return pending @@ enabled;
              }
              """, '|', '&',
              [('Two in common', '13 7', '5'), ('All muted', '15 0', '0'),
               ('No news', '0 15', '0'), ('Everything enabled', '9 15', '9'),
               ('Different buffers', '5 10', '0')],
              'The current operator lights a bit if either input has it. Look for the intersection.',
              'One ampersand, `&`, compares the inputs bit by bit.',
              'A muted bit can still be pending. The device may have finished work that the '
              'handler has yet to collect.',
              _call('visible', 'pending enabled', unsigned=True, result='%u')),

        _step('L132.2', 'Clear just the news you took',
              'Suppose pending is 13 and the handler has taken bits 0 and 2, mask 5. '
              'Bit 3 must survive, leaving 8. In C, `~` flips every bit of an unsigned value.',
              'Given `pending taken`, clear only the taken bits. Clearing a bit that was '
              'already zero must leave it at zero.',
              """
              unsigned acknowledge(unsigned pending, unsigned taken) {
                  return pending & @@;
              }
              """, 'taken', '~taken',
              [('Preserve the muted bit', '13 5', '8'), ('Take nothing', '9 0', '9'),
               ('Everything handled', '7 7', '0'), ('Already clear', '10 5', '10'),
               ('Partly stale mask', '3 6', '1')],
              'A bit survives when it was pending and absent from the taken set.',
              'Use `~taken` to put zeroes where the taken bits used to be.',
              'This C operation updates a copy of the state. For a real device, check which '
              'register to write and what each written bit means.',
              _call('acknowledge', 'pending taken', unsigned=True, result='%u')),

        _step('L132.7', 'Count the finished buffers',
              'One interrupt can cover multiple completions. A bit is a yes-or-no answer for one '
              'buffer. For binary `1101` the answers are yes, no, yes, yes, so the total is 3.',
              'Count the set bits in the low four positions. Fix the update so a single buffer '
              'always adds exactly one to the count.',
              """
              unsigned completed(unsigned mask) {
                  unsigned count = 0;
                  for (unsigned i = 0; i < 4; i++) {
                      unsigned bit = 1u << i;
                      if (mask & bit) count += @@;
                  }
                  return count;
              }
              """, 'bit', '1',
              [('One ring, three completions', '13', '3'), ('Highest buffer alone', '8', '1'),
               ('Silent', '0', '0'), ('Full batch', '15', '4'), ('First and last', '9', '2')],
              'A mask of 8 means only buffer 3 finished. The value 8 identifies the bit.',
              'Every time the condition succeeds, add 1 to `count`.',
              'A count of interrupts alone cannot tell you how many requests finished. '
              'Batching can change one count while the other stays the same.',
              _call('completed', 'mask', unsigned=True, result='%u')),

        _step('L132.2', 'Leave a note for the worker',
              'Keep the interrupt handler short. It collects enabled pending bits, adds them to '
              'a waiting mask and acknowledges just those bits. A worker can do the slower job later.',
              'Input is `pending enabled waiting`. Keep earlier waiting bits when adding new ones. '
              'Output gives 1 if the handler found work or 0 otherwise, then the remaining pending '
              'mask and the new waiting mask.',
              """
              int interrupt(unsigned *pending, unsigned enabled, unsigned *waiting) {
                  unsigned taken = *pending & enabled;
                  if (taken == 0) return 0;
                  @@
                  *pending &= ~taken;
                  return 1;
              }
              """, '*waiting = taken;', '*waiting |= taken;',
              [('Old and new notes', '13 7 2', '1 8 7'), ('Older note alone', '1 2 8', '0 1 8'),
               ('No previous work', '7 15 0', '1 0 7'), ('Muted', '15 0 0', '0 15 0'),
               ('Same note twice', '1 1 1', '1 0 1'), ('Far apart', '2 2 8', '1 0 10')],
              'Try a worker already waiting on mask 2. Replacing that with mask 5 would lose '
              'the earlier buffer.',
              'Bitwise OR combines sets. `*waiting |= taken` keeps both earlier and new bits.',
              'The interrupt has recorded a handoff. Our single-threaded model can do that '
              'with ordinary assignments. Real interrupt and worker code need coordinated access.',
              _main(r"""
                  unsigned pending, enabled, waiting;
                  if (scanf("%u%u%u", &pending, &enabled, &waiting) != 3) return 1;
                  int hit = interrupt(&pending, enabled, &waiting);
                  printf("%d %u %u\n", hit, pending, waiting);
              """)),

        _step('L132.4', 'Give buffers back safely',
              'Busy buffers stay reserved until the worker finishes. Each waiting bit names a '
              'busy buffer the device has finished. The worker can process only a small budget '
              'per turn. Which buffers must still belong to it afterward?',
              'Input is `busy waiting budget`. Process waiting bits from low to high up to the '
              'budget. Clear each processed bit from both masks and leave the rest untouched. '
              'Output shows the count released, remaining busy mask and remaining waiting mask.',
              """
              unsigned release(unsigned *busy, unsigned *waiting, unsigned budget) {
                  unsigned count = 0;
                  for (unsigned i = 0; i < 4 && count < budget; i++) {
                      unsigned bit = 1u << i;
                      if (*waiting & bit) {
                          @@
                      }
                  }
                  return count;
              }
              """,
              """
              *busy = 0;
              count++;
              """,
              """
              *waiting &= ~bit;
              *busy &= ~bit;
              count++;
              """,
              [('Leave one for later', '15 13 2', '2 10 8'), ('No budget', '15 5 0', '0 15 5'),
               ('All released', '9 9 4', '2 0 0'), ('One still playing', '10 2 3', '1 8 0'),
               ('Nothing ready', '7 0 1', '0 7 0'), ('Lower bit first', '11 10 1', '1 9 8')],
              'For `15 13 2`, cross off bits 0 and 2. Bit 1 is playing. Bit 3 is waiting. '
              'Both must still be busy.',
              'Use `&= ~bit` through each pointer, then add one to the count. '
              'The loop already enforces the budget.',
              'You separated notification from completion and reuse. A single bit can remember '
              'a pending buffer only because the device cannot use it again before release. '
              'L132 follows a real queue through that handoff.',
              _main(r"""
                  unsigned busy, waiting, budget;
                  if (scanf("%u%u%u", &busy, &waiting, &budget) != 3) return 1;
                  if ((waiting & ~busy) != 0) return 1;
                  unsigned count = release(&busy, &waiting, budget);
                  printf("%u %u %u\n", count, busy, waiting);
              """)),
    ],
)


def _image_check(code):
    """Expose the whole memory image, including bytes beyond the segment."""
    return _main('unsigned char ram[8] = {9, 9, 9, 9, 9, 9, 9, 9};\n' + dedent(code).strip() + r"""
for (unsigned i = 0; i < 8; i++)
    printf("%u%c", (unsigned)ram[i], i == 7 ? '\n' : ' ');""")


_LOADER = dict(
    topic='L105', after='C106', title='Build the player’s first memory image',
    intro='Before your player can make a syscall, its program must reach memory. Linux uses '
          'instructions in an executable file format called ELF. Our loader models the bytes of '
          'one segment in an array. It never runs the bytes and leaves real page mapping to Linux.',
    lessons=[
        _step('L105.1', 'Find the load instruction',
              'An ELF program header is a record describing part of an executable. Its type '
              'tells the loader how to use it. The type `PT_LOAD` has value 1 and describes '
              'bytes that belong in the program’s memory image.',
              'Return 1 for a loadable segment and 0 for every other type. The checker passes '
              'just the type number.',
              """
              int loadable(unsigned type) {
                  return type == @@;
              }
              """, '0', '1',
              [('A load segment', '1', '1'), ('Unused record', '0', '0'),
               ('Interpreter path', '3', '0'), ('Other information', '4', '0')],
              'The value after `==` is the record type your loader recognizes.',
              'Set the comparison to `type == 1`.',
              'Real ELF files can have several loadable segments. Other record types have '
              'their own jobs, such as locating the program interpreter.',
              _call('loadable', 'type', unsigned=True)),

        _step('L105.1', 'Count the silent bytes',
              'A segment can reserve more bytes in memory than it stores on disk. With three '
              'stored bytes and five memory bytes, the last two must start at zero. An executable '
              'can use that space for a player’s empty work buffer.',
              'Return how many zero bytes to add. Reject an impossible segment with −1 before '
              'subtracting. Both lengths are from 0 to 8.',
              """
              int zero_count(unsigned file_bytes, unsigned memory_bytes) {
                  if (@@) return -1;
                  return (int)(memory_bytes - file_bytes);
              }
              """, 'file_bytes >= memory_bytes', 'file_bytes > memory_bytes',
              [('Exact fit', '4 4', '0'), ('Two silent bytes', '3 5', '2'),
               ('No room', '5 4', '-1'), ('All zeroes', '0 8', '8'), ('Empty', '0 0', '0')],
              'Two equal lengths leave no extra bytes and no missing bytes. Is that an error?',
              'Reject only when `file_bytes > memory_bytes`.',
              'The file length and the memory length answer two different questions. ELF '
              'names these fields `p_filesz` and `p_memsz`.',
              _call('zero_count', 'file_bytes memory_bytes', unsigned=True)),

        _step('C106.5', 'Catch a length that wraps',
              'Can four bytes fit starting at offset 2 of a six-byte file? Yes, exactly. '
              'A huge length is trickier. On this lab’s 32-bit unsigned integers, 1 plus '
              '4294967295 wraps to 0. Testing that sum could accept a nonsense request.',
              'Repair `fits(offset, length, total)` without adding the first two arguments. '
              'Return 1 if the range fits. An empty range at the end fits. An offset past '
              'the end always fails.',
              """
              int fits(unsigned offset, unsigned length, unsigned total) {
                  return offset <= total && @@;
              }
              """, 'offset + length <= total', 'length <= total - offset',
              [('Wrapped end', '1 4294967295 6', '0'), ('Exact fit', '2 4 6', '1'),
               ('Past by one', '2 5 6', '0'), ('Empty at end', '6 0 6', '1'),
               ('Empty too far', '7 0 6', '0'), ('All available', '0 4294967295 4294967295', '1'),
               ('One last byte', '4294967294 1 4294967295', '1')],
              'After checking the start, count how many bytes remain between the start and '
              'the end of the file.',
              'Use `length <= total - offset`. The first condition guards the subtraction '
              'because `&&` stops when its left side is false.',
              'The same range check works for the source file and the destination memory. '
              'Both checks belong before the first write.',
              _call('fits', 'offset length total', unsigned=True)),

        _step('L105.1', 'Fill only the tail',
              'The player’s file contains bytes `7 0 5 2`. Memory starts full of 9s so every '
              'accidental write is visible. The first loop already copies the requested bytes. '
              'An embedded zero is a real byte of data.',
              'Given valid file and memory lengths, fix the second loop to zero just the '
              'tail. For `3 6` expect `7 0 5 0 0 0 9 9`. Leave bytes outside the segment alone.',
              """
              void image(unsigned char ram[], unsigned file_bytes, unsigned memory_bytes) {
                  unsigned char file[4] = {7, 0, 5, 2};
                  for (unsigned i = 0; i < file_bytes; i++)
                      ram[i] = file[i];
                  for (unsigned i = @@; i < memory_bytes; i++)
                      ram[i] = 0;
              }
              """, '0', 'file_bytes',
              [('Data then silence', '3 6', '7 0 5 0 0 0 9 9'), ('Exact fit', '2 2', '7 0 9 9 9 9 9 9'),
               ('All silence', '0 8', '0 0 0 0 0 0 0 0'), ('All data', '4 4', '7 0 5 2 9 9 9 9'),
               ('No writes', '0 0', '9 9 9 9 9 9 9 9')],
              'Trace which indices the first loop has already written. Where does that loop stop?',
              'Start the second loop at `file_bytes` to keep everything the first loop wrote.',
              'The two half-open intervals meet exactly. You copied the file-backed prefix '
              'and zero-filled the remaining memory.',
              _image_check(r"""
                  unsigned file_bytes, memory_bytes;
                  if (scanf("%u%u", &file_bytes, &memory_bytes) != 2 ||
                      file_bytes > 4 || file_bytes > memory_bytes || memory_bytes > 8) return 1;
                  image(ram, file_bytes, memory_bytes);
              """)),

        _step('L105.1', 'Load one complete segment',
              'The file is still `7 0 5 2` and all eight memory bytes start at 9. Now the '
              'source and destination can begin at different offsets. The copy and zero-fill '
              'loops are ready. A temporary guard refuses all nonempty segments.',
              'Input is `offset dest file_bytes memory_bytes`. Accept when the source range fits '
              'the file, the destination range fits memory and the file bytes fit the segment. '
              'On failure return 0 before any write. The checker prints success followed by all '
              'eight memory bytes.',
              """
              int fits(unsigned start, unsigned length, unsigned total) {
                  return start <= total && length <= total - start;
              }

              int load(unsigned char ram[], unsigned offset, unsigned dest,
                       unsigned file_bytes, unsigned memory_bytes) {
                  unsigned char file[4] = {7, 0, 5, 2};
                  @@
                  for (unsigned i = 0; i < file_bytes; i++)
                      ram[dest + i] = file[offset + i];
                  for (unsigned i = file_bytes; i < memory_bytes; i++)
                      ram[dest + i] = 0;
                  return 1;
              }
              """,
              'if (offset > 4 || dest > 8 || file_bytes || memory_bytes) return 0;',
              """
              if (file_bytes > memory_bytes) return 0;
              if (!fits(offset, file_bytes, 4)) return 0;
              if (!fits(dest, memory_bytes, 8)) return 0;
              """,
              [('Two bytes plus two zeroes', '1 2 2 4', '1 9 9 0 5 0 0 9 9'),
               ('Both exact ends', '0 4 4 4', '1 9 9 9 9 7 0 5 2'),
               ('Only zero-fill', '4 7 0 1', '1 9 9 9 9 9 9 9 0'),
               ('Empty at both ends', '4 8 0 0', '1 9 9 9 9 9 9 9 9'),
               ('Truncated file', '3 0 2 2', '0 9 9 9 9 9 9 9 9'),
               ('Too short in memory', '1 1 3 2', '0 9 9 9 9 9 9 9 9'),
               ('Tail past memory', '0 6 2 3', '0 9 9 9 9 9 9 9 9'),
               ('Huge offset', '4294967295 0 1 1', '0 9 9 9 9 9 9 9 9'),
               ('Wrapped destination', '1 4 2 4294967295', '0 9 9 9 9 9 9 9 9'),
               ('Empty past file', '5 0 0 0', '0 9 9 9 9 9 9 9 9'),
               ('Empty past memory', '0 9 0 0', '0 9 9 9 9 9 9 9 9')],
              'There are three ways to refuse. Check the two lengths against one another, '
              'then use `fits` separately for the file and for memory.',
              'Reject `file_bytes > memory_bytes`, `!fits(offset, file_bytes, 4)` and '
              '`!fits(dest, memory_bytes, 8)` before either loop starts.',
              'Your player now has a memory image, a scheduler and a route to the sound device. '
              'In L105, compare the lengths in real ELF LOAD records and see how Linux '
              'maps them before execution begins.',
              _image_check(r"""
                  unsigned offset, dest, n, size;
                  if (scanf("%u%u%u%u", &offset, &dest, &n, &size) != 4) return 1;
                  int ok = load(ram, offset, dest, n, size);
                  printf("%d ", ok);
              """)),
    ],
)


UNITS = [_CALLS, _FILES, _SCHEDULER, _FRAMES, _PAGES, _INTERRUPTS, _LOADER]
