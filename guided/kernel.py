"""Kernel interfaces and mechanisms modelled in the isolated C runner."""

from textwrap import dedent

from .c_tools import _main, _step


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
    topic='L105', after='C101', title='Dispatch two system calls',
    intro='A process submits I/O requests to a device queue. It needs to validate a request’s '
          'priority and check how many queue slots remain. Implement both operations as C functions. '
          'The call numbers and queue size are specific to this model.',
    lessons=[
        _step('L105.7', 'Identify the requested operation',
              'A system call, or syscall, lets a program request a kernel service. The kernel uses '
              'the call number to select the operation. In this model, call 4 checks I/O priority.',
              'Change the comparison to return 1 for call 4 and 0 for every other number. '
              'The checker calls your function and prints the result.',
              """
              int is_priority_check(int number) {
                  return number == @@;
              }
              """, '1', '4',
              [('Check priority', '4', '1'), ('Unsupported call', '1', '0'), ('Queue query', '7', '0'),
               ('Negative call number', '-4', '0')],
              'The expression `number == 1` tests whether the caller supplied 1.',
              'Compare `number` with 4 using `==`.',
              'Selecting a handler by call number is called dispatch. On Linux the numbers depend '
              'on the calling convention for your architecture.',
              _call('is_priority_check', 'number')),

        _step('C101.4', 'Validate an I/O priority',
              'The caller supplies an integer priority. The device accepts 0 through 9. A request '
              'can carry any integer, so the kernel must check both limits before accepting it.',
              'Return a valid priority unchanged. Return `-22` for an invalid argument. '
              'Predict the result for −1, 0, 9 and 10 before running the checks.',
              """
              int check_priority(int priority) {
                  if (@@) return -22;
                  return priority;
              }
              """, 'priority > 9', 'priority < 0 || priority > 9',
              [('Below minimum', '-1', '-22'), ('Minimum', '0', '0'), ('Within range', '5', '5'),
               ('Maximum', '9', '9'), ('Above maximum', '10', '-22')],
              'The code already rejects values greater than 9. Which other values are invalid?',
              'Join `priority < 0` and `priority > 9` using `||`, the logical OR operator.',
              'The kernel validates an argument at the interface. This gives every caller '
              'the same range check, even when several programs share the device.',
              _call('check_priority', 'priority')),

        _step('L105.5', 'Decode a syscall error',
              'The raw result is a valid priority or a negative error code. A C library wrapper '
              'can expose the corresponding positive error number. For example, −22 represents '
              'error 22, an invalid argument in this model.',
              'Return the positive error number for any negative input and 0 on success. '
              'The inputs range from −100 to 100.',
              """
              int error_number(int raw) {
                  if (raw < 0) return @@;
                  return 0;
              }
              """, 'raw', '-raw',
              [('Invalid priority', '-22', '22'), ('Unknown call', '-38', '38'),
               ('Other error', '-7', '7'), ('Zero result', '0', '0'), ('Valid priority', '8', '0')],
              'The first failing case has the correct magnitude. Check the sign.',
              'Use `-raw` to negate the value when `raw < 0`.',
              'Many Linux C library wrappers return −1 on failure and save the positive code in '
              '`errno`. Our helper reports 0 on success. Real `errno` can keep an older value.',
              _call('error_number', 'raw', reject='raw < -100 || raw > 100')),

        _step('L105.7', 'Query free queue slots',
              'The device queue holds eight requests. Call 7 reports how many slots are free. '
              'A full queue and an unsupported operation need distinct results.',
              'For call 7 return the free slot count. Return `-38` for other calls here. '
              'Input is the call number and the number of slots in use, from 0 to 8.',
              """
              int query(int number, int used) {
                  if (number == 7) return @@;
                  return -38;
              }
              """, 'used', '8 - used',
              [('Two slots busy', '7 2', '6'), ('All available', '7 0', '8'),
               ('Full queue', '7 8', '0'), ('Unsupported call', '8 2', '-38')],
              'Two requests occupy two slots. How much of the eight-slot queue remains available?',
              'Subtract `used` from the capacity of eight.',
              'A result of 0 means the query succeeded and the queue was full. Negative results '
              'indicate failures.',
              _call('query', 'number used')),

        _step('L105.7', 'Implement a syscall dispatcher',
              'Dispatch on the call number before interpreting its argument. The checker converts '
              'a negative result into a return value of −1 and a positive error number. For '
              'example, raw −22 appears as `-1 22`.',
              'Input is `number priority used`. For call 4 return a priority of 0–9 unchanged '
              'and reject other priorities with −22. For call 7 ignore priority and return the '
              'number of free slots out of eight. Return −38 for unknown calls.',
              """
              int dispatch(int number, int priority, int used) {
                  @@
              }
              """,
              """
              if (number == 4) return priority;
              if (number == 7) return used;
              return 0;
              """,
              """
              if (number == 4) {
                  if (priority < 0 || priority > 9) return -22;
                  return priority;
              }
              if (number == 7) return 8 - used;
              return -38;
              """,
              [('Above maximum', '4 10 0', '-1 22'), ('Negative priority', '4 -1 1', '-1 22'),
               ('Maximum priority', '4 9 2', '9 0'), ('Minimum priority', '4 0 8', '0 0'),
               ('Five free slots', '7 81 3', '5 0'), ('Full queue', '7 -3 8', '0 0'),
               ('Empty queue', '7 9 0', '8 0'), ('Unknown call', '11 99 1', '-1 38')],
              'Put the priority check inside the call 4 branch. Does call 7 use that argument?',
              'Use braces around the two returns for call 4. Return `8 - used` for call 7 '
              'and return the unknown-call error if neither branch matched.',
              'A kernel dispatcher selects the handler and the handler validates its own '
              'arguments. In L105, trace these steps from a Linux syscall number to its handler.',
              _main(r"""
                  int number, priority, used;
                  if (scanf("%d%d%d", &number, &priority, &used) != 3) return 1;
                  if (used < 0 || used > 8) return 1;
                  int raw = dispatch(number, priority, used);
                  if (raw < 0) printf("-1 %u\n", 0u - (unsigned)raw);
                  else printf("%d 0\n", raw);
              """)),
    ],
)


_FILES = dict(
    topic='L106', after='C102', title='Track shared file offsets',
    intro='Two descriptors can read from the same file offset. A separate open of the same file '
          'gets its own offset. Model the descriptor table and predict the byte index each read '
          'will consume.',
    lessons=[
        _step('L106.1', 'Look up a file descriptor',
              'A file descriptor, or `fd`, indexes a process table. Its entry refers to an open '
              'file description, a kernel object that tracks the file offset. Our table uses '
              'integer IDs for these objects and −1 for a closed slot.',
              'Return the ID stored at the requested index. Leave the bounds check before the lookup.',
              """
              int file_id(int fd) {
                  int slots[4] = {1, 0, 1, -1};
                  if (fd < 0 || fd >= 4) return -1;
                  return slots[@@];
              }
              """, '0', 'fd',
              [('Second slot', '1', '0'), ('First slot', '0', '1'), ('Duplicate', '2', '1'),
               ('Closed', '3', '-1'), ('Negative index', '-1', '-1'), ('Past end', '4', '-1')],
              'The index in `slots[0]` always selects the first descriptor.',
              'Use `fd` between the square brackets.',
              'Descriptors 0 and 2 both hold ID 1. A change to that open file description '
              'will be visible through either descriptor.',
              _call('file_id', 'fd')),

        _step('L106.2', 'Read the current offset',
              'Two opens of the same file have reached offsets 5 and 9. The descriptor table '
              'selects the open file description, and the second array holds its offset. '
              'Which offset will descriptor 2 use?',
              'Look up the ID, then return its offset. Return −1 for a closed or invalid descriptor.',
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
              [('Descriptor 2', '2', '9'), ('Shared offset', '0', '9'), ('Independent open', '1', '5'),
               ('Closed descriptor', '3', '-1'), ('Outside the table', '-1', '-1')],
              'The position array has only two elements. A descriptor of 2 cannot index it.',
              'Index the position array with the ID you read from `slots[fd]`.',
              'Opening a file twice creates two independent offsets. Duplicating a descriptor '
              'shares an existing offset.',
              _call('tell', 'fd')),

        _step('L106.2', 'Advance after a one-byte read',
              'A three-byte file has data at offsets 0, 1 and 2. On a successful one-byte read '
              'the next offset advances by one. The caller sees changes to its array.',
              'Input is `id first_position second_position`. Advance the selected offset once. '
              'The checker prints the index read, or −1 at end of file, then both updated offsets.',
              """
              int read_one(int id, int position[]) {
                  if (id < 0 || id >= 2) return -1;
                  int old = position[id];
                  if (old >= 3) return -1;
                  position[id] = @@;
                  return old;
              }
              """, 'old', 'old + 1',
              [('First byte', '1 0 0', '0 0 1'), ('Final byte', '0 2 1', '2 3 1'),
               ('Middle byte', '1 3 1', '1 3 2'), ('End of file', '0 3 2', '-1 3 2')],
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

        _step('L106.6', 'Duplicate a descriptor',
              'Closing a descriptor frees its table slot. A duplicate uses the lowest free slot '
              'and refers to the same open file description as the source.',
              'Copy the source ID into the free slot. Input is the source descriptor followed '
              'by the four slots. The checker prints the new descriptor, or −1 on failure, '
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
              'Distinguish the descriptor number from the ID stored at that index.',
              'Assign `slots[fd]` to `slots[i]`.',
              'After a close, the kernel can reuse the descriptor number. A program that saved '
              'the old number may now access a different file.',
              _main(r"""
                  int fd, s[4];
                  if (scanf("%d%d%d%d%d", &fd, &s[0], &s[1], &s[2], &s[3]) != 5) return 1;
                  int copy = duplicate(fd, s);
                  printf("%d %d %d %d %d\n", copy, s[0], s[1], s[2], s[3]);
              """)),

        _step('L106.2', 'Trace reads through shared descriptors',
              'Each input descriptor requests one byte. Table `{1, 0, 1, -1}` refers to two '
              'open file descriptions, both starting at offset 0. For `0 2 1`, which read '
              'returns to byte 0?',
              'Return the old offset and advance it once. Return −1 at offset 3 or −2 for an '
              'invalid or closed descriptor. Keep both offsets unchanged on failure. '
              'Each output line shows one result.',
              """
              int read_offset(int fd, int slots[], int position[]) {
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
              [('Shared then independent', '0 2 1', '0\n1\n0'),
               ('Both offsets reach EOF', '2 1 0 1 2 0 1 1', '0\n0\n1\n1\n2\n-1\n2\n-1'),
               ('Invalid and closed descriptors', '-1 3 1 4 1 2', '-2\n-2\n0\n-2\n1\n0'),
               ('Shared EOF', '0 0 0 0 2', '0\n1\n2\n-1\n-1')],
              'Track one column per open file description. Which column does `slots[fd]` select?',
              'Save the old `position[id]`. Check for end of file before updating that element. '
              'Return the saved offset on success.',
              'Descriptors 0 and 2 advanced one shared offset. Descriptor 1 used a separate '
              'offset. In L106, verify the same sequence with `open`, `dup` and `read`.',
              _main(r"""
                  int fd, slots[4] = {1, 0, 1, -1}, position[2] = {0, 0};
                  while (scanf("%d", &fd) == 1)
                      printf("%d\n", read_offset(fd, slots, position));
              """)),
    ],
)


_SCHEDULER = dict(
    topic='L117', after='C103', title='Schedule four tasks on one CPU',
    intro='When several tasks are ready, a scheduler selects one to run. Implement round-robin '
          'scheduling with one CPU tick per dispatch. Track the task IDs to see how the starting '
          'point affects the order of execution.',
    lessons=[
        _step('L117.1', 'Distinguish ready from running',
              'A ready task can run as soon as the CPU becomes available. A running task already '
              'has the CPU. This model uses state codes 0 sleeping, 1 ready, 2 running and 3 finished.',
              'Return 1 only for a ready task waiting for CPU time. Return 0 for all other states.',
              """
              int waiting(int state) {
                  return state == @@;
              }
              """, '2', '1',
              [('Ready', '1', '1'), ('Running', '2', '0'), ('Sleeping', '0', '0'),
               ('Finished', '3', '0')],
              'A task in state 2 is already executing on the CPU.',
              'Compare `state` with the code for ready, 1.',
              'A wakeup can make a task ready long before it runs. A real trace needs switch '
              'events to tell you when the task actually reached the CPU.',
              _call('waiting', 'state')),

        _step('L117.2', 'Measure scheduling delay',
              'A task waiting for I/O wakes at tick 4. The scheduler starts it at tick 7. '
              'The three ticks between these events measure its time waiting for the CPU.',
              'Given wake and start ticks in the range 0–1000, return the wait after waking. '
              'Keep −1 if the events are out of order.',
              """
              int delay(int wake, int start) {
                  if (start < wake) return -1;
                  return @@;
              }
              """, 'start', 'start - wake',
              [('Three ticks waiting', '4 7', '3'), ('Immediate dispatch', '9 9', '0'),
               ('Earlier start', '8 2', '-1'), ('Wake at zero', '0 21', '21')],
              'A tick number is a point in time. A delay is the distance between two points.',
              'The later event is `start`. Subtract `wake` from it.',
              'Time spent blocked on I/O and time spent waiting for the CPU have different '
              'causes. Record both timestamps to isolate scheduling delay.',
              _call('delay', 'wake start', reject='wake < 0 || start < 0 || wake > 1000 || start > 1000')),

        _step('L117.1', 'Scan the task table',
              'A cursor stores the first task ID to check. Starting at 3, the scheduler '
              'checks task IDs 3, 0, 1, 2. It stops when it finds a ready task.',
              'Input is `cursor` followed by states for task IDs 0–3. Scan at most four entries '
              'and return the first ready ID, or −1 if none is ready. `const` makes the '
              'states read-only through this parameter.',
              """
              int choose(int cursor, const int state[]) {
                  for (int step = 0; step < 4; step++) {
                      int id = @@;
                      if (state[id] == 1) return id;
                  }
                  return -1;
              }
              """, 'cursor', '(cursor + step) % 4',
              [('Wrap to ID 0', '3 1 1 0 0', '0'), ('First candidate ready', '2 1 0 1 1', '2'),
               ('Last candidate ready', '1 1 0 0 3', '0'), ('No ready tasks', '3 3 0 0 0', '-1'),
               ('Skip finished task', '0 3 0 1 1', '2')],
              'Add the current step to the starting ID. How can you map the sum back into 0–3?',
              'Group `cursor + step` in parentheses and take the remainder using `% 4`.',
              'A bounded scan checks each task at most once. If all four are unavailable, '
              'the scheduler reports an idle CPU.',
              _main(r"""
                  int c, s[4];
                  if (scanf("%d%d%d%d%d", &c, &s[0], &s[1], &s[2], &s[3]) != 5 ||
                      c < 0 || c > 3) return 1;
                  printf("%d\n", choose(c, s));
              """)),

        _step('C103.1', 'Update the scheduling cursor',
              'The next scan starts after the selected task. The caller passes the address '
              'of its cursor. Assigning to `*cursor` changes where the next call starts.',
              'Input is `old_cursor selected`. Store the next starting ID and wrap after ID 3. '
              'If the selected ID is −1, leave the cursor unchanged. Output is the updated cursor.',
              """
              void advance(int *cursor, int selected) {
                  if (selected < 0) return;
                  *cursor = @@;
              }
              """, 'selected', '(selected + 1) % 4',
              [('Skip two tasks', '0 2', '3'), ('Wrap to zero', '2 3', '0'),
               ('Idle CPU', '2 -1', '2'), ('Task 0 selected', '0 0', '1')],
              'Advance from the selected ID. The scan may have skipped the original cursor.',
              'Take the remainder of `selected + 1` after division by 4.',
              'The selected ID is passed by value. The cursor is shared through a pointer, '
              'so its new value persists across calls.',
              _main(r"""
                  int cursor, selected;
                  if (scanf("%d%d", &cursor, &selected) != 2) return 1;
                  if (selected < -1 || selected >= 4) return 1;
                  advance(&cursor, selected);
                  printf("%d\n", cursor);
              """)),

        _step('L117.1', 'Trace four dispatch decisions',
              'Each task now has a count of CPU ticks remaining. A positive count means ready. '
              'The checker calls `tick` four times on the same task table.',
              'Input is `cursor` and four counts. On each tick, select the first ready task, '
              'decrement its count, advance the cursor past it and return its ID. If idle, '
              'return −1 without changing state. Output shows the four IDs, then the final '
              'cursor and counts.',
              """
              int tick(int *cursor, int left[]) {
                  for (int step = 0; step < 4; step++) {
                      int id = (*cursor + step) % 4;
                      if (left[id] > 0) {
                          @@
                          return id;
                      }
                  }
                  return -1;
              }
              """, '/* Consume one CPU tick and advance the cursor. */',
              """
              left[id]--;
              *cursor = (id + 1) % 4;
              """,
              [('Three ready tasks', '0 2 1 0 1', '0 1 3 0\n1 0 0 0 0'),
               ('Idle CPU', '3 0 0 0 0', '-1 -1 -1 -1\n3 0 0 0 0'),
               ('One ready task', '1 0 0 5 0', '2 2 2 2\n3 0 0 1 0'),
               ('Start at task 3', '3 2 0 2 3', '3 0 2 3\n0 1 0 1 1'),
               ('Idle after one tick', '0 0 0 0 1', '3 -1 -1 -1\n0 0 0 0 0')],
              'Trace one tick. Which count changes, and where should the next scan start?',
              'Subtract one from `left[id]` and store `(id + 1) % 4` through the cursor pointer.',
              'Compare `0 2 1 0 1` and `1 2 1 0 1`. Both runs finish with all counts zero and '
              'cursor 1. Their dispatch orders are `0 1 3 0` and `1 3 0 0`. How does changing '
              'the initial cursor affect task 1’s wait even when the final counts are identical?',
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
    topic='L122', after='C104', title='Allocate physical page frames',
    intro='A device needs a contiguous region of physical memory. Model eight page frames, '
          'numbered 0 through 7. One bit per frame is enough to test the size and alignment '
          'constraints of a buddy allocator. Linux tracks free blocks in lists.',
    lessons=[
        _step('L122.2', 'Convert block order to frame count',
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

        _step('L122.3', 'Round up a frame request',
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
              'A three-frame request reserves all four frames of an order-2 block. The unused '
              'frame stays unavailable until the block is released.',
              _call('span', 'need', unsigned=True, result='%u')),

        _step('L122.4', 'Compute the buddy block address',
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
              [('Upper to lower half', '2 2', '0'), ('Lower to upper half', '4 2', '6'),
               ('End frame', '7 1', '6'), ('Upper four', '4 4', '0'),
               ('Lower four', '0 4', '4'), ('Upper pair', '6 2', '4')],
              'For size 2, base 0 must turn into 2 and base 2 must turn back into 0.',
              'Exclusive OR, spelled `^`, toggles just the positions where the second operand has a 1.',
              'Two equally sized free blocks can merge only when they are buddies. '
              'That alignment rule will shape your search for space.',
              _call('buddy', 'base size', unsigned=True, result='%u')),

        _step('C104.5', 'Construct a block mask',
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

        _step('L122.7', 'Reserve a contiguous buffer',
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
              'The free-frame count hides fragmentation. In L122 you can replace this eight-bit '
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
    topic='L120', after='C104', title='Translate virtual addresses',
    intro='A process reads virtual address 6. The data is at physical address 10. Trace how '
          'two levels of page tables map one address to the other. This model uses six-bit '
          'virtual addresses and four-byte pages.',
    lessons=[
        _step('L120.2', 'Extract the page offset',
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

        _step('L120.2', 'Decode the two table indices',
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

        _step('L120.4', 'Check page permissions',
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

        _step('L120.2', 'Compute the physical address',
              'Frame 2 starts at physical address 8 because each frame holds four bytes. '
              'Adding the page offset selects a byte inside that frame.',
              'Input is the frame number (0–7) and the original virtual address (0–63). '
              'Return the physical byte number. Keep only the original offset.',
              """
              unsigned physical(unsigned frame, unsigned address) {
                  unsigned start = frame * 4;
                  return start + @@;
              }
              """, 'address', '(address & 3u)',
              [('Frame 2, offset 2', '2 6', '10'), ('Last byte of memory', '7 63', '31'),
               ('First physical frame', '0 47', '3'), ('Exact boundary', '5 16', '20'),
               ('One byte in', '1 1', '5')],
              'At address 6 the offset is only 2. Adding the whole virtual address gives 14.',
              'Add `(address & 3u)` to the frame start. Keep the parentheses.',
              'The table translated the page number. The last two bits came straight through.',
              _call('physical', 'frame address', unsigned=True, result='%u')),

        _step('L120.2', 'Implement a two-level page walk',
              'A root entry gives the start of a four-entry table in `leaf`. A negative entry '
              'means the table is missing. Root entries 0 and 3 share a table, so virtual '
              'addresses 6 and 54 map to the same physical byte.',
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
              [('Virtual 6 to physical 10', '6 0', '10'), ('Alias', '54 0', '10'),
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
    topic='L132', after='C105', title='Handle device completions',
    intro='A device can finish several requests before it sends one interrupt to the CPU. '
          'Track four buffers with four bits. The interrupt handler records completions and a '
          'worker releases buffers later. This model runs serially. Real drivers also need '
          'synchronization and device-specific acknowledgement rules.',
    lessons=[
        _step('L132.2', 'Identify enabled interrupts',
              'The device sets a pending bit when it finishes a buffer. An enable mask tells '
              'the handler which pending bits to process. Binary `1101` and `0111` share '
              'bits 0 and 2, giving `0101` or 5.',
              'Fix one operator. Return the bits present in both `pending` and `enabled`. '
              'Inputs and output are decimal masks from 0 to 15.',
              """
              unsigned visible(unsigned pending, unsigned enabled) {
                  return pending @@ enabled;
              }
              """, '|', '&',
              [('Two bits in common', '13 7', '5'), ('All disabled', '15 0', '0'),
               ('No pending bits', '0 15', '0'), ('All enabled', '9 15', '9'),
               ('Disjoint masks', '5 10', '0')],
              'The current operator sets a bit if either input has it. You need both inputs.',
              'One ampersand, `&`, compares the inputs bit by bit.',
              'A disabled bit can still be pending. The device may have completed a request '
              'that the handler has yet to process.',
              _call('visible', 'pending enabled', unsigned=True, result='%u')),

        _step('L132.2', 'Acknowledge selected completions',
              'The pending mask is 13. The handler has processed bits 0 and 2, mask 5. '
              'Bit 3 must stay set, leaving 8. In C, `~` flips every bit of an unsigned value.',
              'Given `pending taken`, clear only the taken bits. Clearing a bit that was '
              'already zero must leave it at zero.',
              """
              unsigned acknowledge(unsigned pending, unsigned taken) {
                  return pending & @@;
              }
              """, 'taken', '~taken',
              [('Preserve disabled bit', '13 5', '8'), ('Empty selection', '9 0', '9'),
               ('Everything handled', '7 7', '0'), ('Already clear', '10 5', '10'),
               ('Partly stale mask', '3 6', '1')],
              'A bit survives when it was pending and absent from the taken set.',
              'Use `~taken` to put zeroes where the taken bits used to be.',
              'This C operation updates a copy of the state. For a real device, check which '
              'register to write and what each written bit means.',
              _call('acknowledge', 'pending taken', unsigned=True, result='%u')),

        _step('L132.7', 'Count completed buffers',
              'One interrupt can cover multiple completions. Each set bit represents one '
              'completed buffer. For binary `1101`, buffers 0, 2 and 3 have completed.',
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
              [('Three completions', '13', '3'), ('Highest buffer alone', '8', '1'),
               ('No completions', '0', '0'), ('Full batch', '15', '4'), ('First and last', '9', '2')],
              'A mask of 8 means only buffer 3 finished. The value 8 identifies the bit.',
              'Every time the condition succeeds, add 1 to `count`.',
              'A count of interrupts alone cannot tell you how many requests finished. '
              'Batching can change one count while the other stays the same.',
              _call('completed', 'mask', unsigned=True, result='%u')),

        _step('L132.2', 'Defer processing to a worker',
              'The interrupt handler copies enabled pending bits into a waiting mask and '
              'acknowledges those bits. A worker can process the completed buffers later.',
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
              [('Merge pending work', '13 7 2', '1 8 7'), ('No new work', '1 2 8', '0 1 8'),
               ('No previous work', '7 15 0', '1 0 7'), ('Disabled', '15 0 0', '0 15 0'),
               ('Repeated bit', '1 1 1', '1 0 1'), ('Disjoint bits', '2 2 8', '1 0 10')],
              'If the waiting mask is 2, replacing it with mask 5 drops the completion '
              'for buffer 1.',
              'Bitwise OR combines sets. `*waiting |= taken` keeps both earlier and new bits.',
              'The interrupt has recorded a handoff. Our single-threaded model can do that '
              'with ordinary assignments. Real interrupt and worker code need coordinated access.',
              _main(r"""
                  unsigned pending, enabled, waiting;
                  if (scanf("%u%u%u", &pending, &enabled, &waiting) != 3) return 1;
                  int hit = interrupt(&pending, enabled, &waiting);
                  printf("%d %u %u\n", hit, pending, waiting);
              """)),

        _step('L132.4', 'Release buffers within a budget',
              'Each waiting bit identifies a busy buffer that the device has finished using. '
              'It stays reserved until the worker processes the completion. A budget limits '
              'how many buffers the worker can release in one call.',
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
              [('One completion deferred', '15 13 2', '2 10 8'), ('No budget', '15 5 0', '0 15 5'),
               ('All released', '9 9 4', '2 0 0'), ('One request in progress', '10 2 3', '1 8 0'),
               ('Nothing ready', '7 0 1', '0 7 0'), ('Lower bit first', '11 10 1', '1 9 8')],
              'For `15 13 2`, clear bits 0 and 2. Device I/O is still in progress for buffer 1. '
              'Buffer 3 awaits processing. Both must stay busy.',
              'Use `&= ~bit` through each pointer, then add one to the count. '
              'The loop already enforces the budget.',
              'Each bit can represent a single completion because that buffer cannot be reused '
              'until the worker releases it. In L132, follow the same ownership changes through '
              'a real device queue.',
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
    topic='L105', after='C106', title='Load an ELF segment into memory',
    intro='An ELF executable describes how its bytes map into a process’s address space. '
          'Use two arrays to model the file and the memory image of one segment. This exercise '
          'checks the resulting bytes without mapping pages or executing code.',
    lessons=[
        _step('L105.1', 'Identify a loadable segment',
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
              'An executable can have several loadable segments. Other program headers '
              'describe properties such as the path to the interpreter.',
              _call('loadable', 'type', unsigned=True)),

        _step('L105.1', 'Calculate the zero-filled length',
              'A segment can reserve more bytes in memory than it stores on disk. With three '
              'file bytes and five memory bytes, the last two must start at zero. A program '
              'can use that space for a zero-initialized global buffer.',
              'Return how many zero bytes to add. Reject an impossible segment with −1 before '
              'subtracting. Both lengths are from 0 to 8.',
              """
              int zero_count(unsigned file_bytes, unsigned memory_bytes) {
                  if (@@) return -1;
                  return (int)(memory_bytes - file_bytes);
              }
              """, 'file_bytes >= memory_bytes', 'file_bytes > memory_bytes',
              [('Exact fit', '4 4', '0'), ('Two zero-filled bytes', '3 5', '2'),
               ('No room', '5 4', '-1'), ('All zeroes', '0 8', '8'), ('Empty', '0 0', '0')],
              'Two equal lengths leave no extra bytes and no missing bytes. Is that an error?',
              'Reject only when `file_bytes > memory_bytes`.',
              'The file length and the memory length answer two different questions. ELF '
              'names these fields `p_filesz` and `p_memsz`.',
              _call('zero_count', 'file_bytes memory_bytes', unsigned=True)),

        _step('C106.5', 'Guard against unsigned wraparound',
              'A four-byte range at offset 2 fits a six-byte file exactly. For larger lengths, '
              'addition can wrap. With 32-bit unsigned integers, 1 plus 4294967295 gives 0. '
              'Checking that sum could accept an invalid range.',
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

        _step('L105.1', 'Zero the segment tail',
              'The file contains bytes `7 0 5 2`. The checker initializes memory to 9 so that '
              'unintended writes are visible. The first loop copies the specified number of '
              'bytes, including any embedded zero.',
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
              [('Data and zero-fill', '3 6', '7 0 5 0 0 0 9 9'), ('Exact fit', '2 2', '7 0 9 9 9 9 9 9'),
               ('Zero-fill only', '0 8', '0 0 0 0 0 0 0 0'), ('All data', '4 4', '7 0 5 2 9 9 9 9'),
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
              'The loader validates both ranges before modifying memory. In L105, compare '
              '`p_filesz` and `p_memsz` in real ELF LOAD records. Which segments need '
              'zero-filled bytes when Linux maps them?',
              _image_check(r"""
                  unsigned offset, dest, n, size;
                  if (scanf("%u%u%u%u", &offset, &dest, &n, &size) != 4) return 1;
                  int ok = load(ram, offset, dest, n, size);
                  printf("%d ", ok);
              """)),
    ],
)


UNITS = [_CALLS, _FILES, _SCHEDULER, _FRAMES, _PAGES, _INTERRUPTS, _LOADER]
