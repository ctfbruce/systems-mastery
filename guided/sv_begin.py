"""Five small builds, from a switch to a serial line. Each edit is runnable."""

from itertools import product
from textwrap import dedent, indent


def _lesson(skill, title, inputs, outputs, rows, *, explain, prompt, body,
            edit, hints, takeaway, seq=False, hold=False):
    """Keep the port contract and the two versions of the design in sync.

    A bare port name denotes one bit. The edit replaces one piece of the
    worked design with the learner's starting point, including any comments.
    """
    def ports(names):
        return [(p, 1) if isinstance(p, str) else p for p in names]

    inputs, outputs = ports(inputs), ports(outputs)
    lines = ['input logic clk'] if seq else []
    for direction, names in [('input', inputs), ('output', outputs)]:
        for name, width in names:
            size = f' [{width-1}:0]' if width > 1 else ''
            lines.append(f'{direction} logic{size} {name}')
    header = 'module dut(\n  ' + ',\n  '.join(lines) + '\n);\n'
    solution = header + indent(dedent(body).strip(), '  ') + '\nendmodule\n'
    starter = solution
    for old, new in edit if isinstance(edit, list) else [edit]:
        if starter.count(old) != 1:
            raise ValueError(f'{skill} needs one matching edit site for {old!r}')
        starter = starter.replace(old, new)
    return dict(skill=skill, title=title, inputs=inputs, outputs=outputs,
                rows=list(rows), seq=seq, hold=hold, explain=explain, prompt=prompt,
                starter=starter, solution=solution,
                hints=hints, takeaway=takeaway)


_BITS = (0, 1)
_PAIRS = list(product(_BITS, repeat=2))
_WORDS = range(16)


WIRES = dict(
    topic='S101', title='From one wire to a full adder',
    intro='Connect a switch to a lamp. Then build a one-bit adder by counting how many inputs are high.',
    lessons=[
        _lesson(
            'S101.1', 'Light your first lamp', ['button'], ['lamp'],
            [(0, 0), (1, 1), (0, 0)],
            explain="A `module` describes a circuit. Here each `logic` signal carries one bit, low (0) or high (1). "
                    "The simulator changes the `button` input. "
                    "`assign` continuously drives the `lamp` output with the value on the right of `=`. "
                    "The constant `1'b0` means one binary bit set to zero.",
            prompt="Replace just `1'b0` so the lamp follows the button. "
                   "Keep the semicolon. Predict the lamp for button values 0, 1, 0.",
            body="assign lamp = button;",
            edit=('= button;', "= 1'b0;"),
            hints=["The switch already has a name in the module’s input list.",
                   "Type `button` between the equals sign and the semicolon."],
            takeaway="Off, on, off. That line describes a connection that keeps working as the input changes.",
        ),
        _lesson(
            'S101.2', 'Flip the warning light', ['closed'], ['warning'],
            [(1, 0), (0, 1), (1, 0)],
            explain="A door sensor says `closed = 1` when latched. We want the warning on when the door is open. "
                    "Put `~` before a bit to invert it. A zero becomes one, and a one becomes zero.",
            prompt="Light `warning` only when `closed` is low. "
                   "What should happen when the sensor drops to zero?",
            body="assign warning = ~closed;",
            edit=('~closed', 'closed'),
            hints=["Try the two sensor positions separately. Each needs the opposite output.",
                   "Put a tilde immediately before `closed` on the assignment line."],
            takeaway="This is a NOT gate. With the door open, `closed` goes low and `warning` goes high.",
        ),
        _lesson(
            'S101.3', 'Require both keys', ['left_key', 'right_key'], ['go'],
            [(a, b, a & b) for a, b in _PAIRS],
            explain="An OR gate (`|`) outputs 1 when either or both inputs are high. AND (`&`) requires both. "
                    "A truth table lists all four input pairs and their outputs. Read 01 as left input low, right input high.",
            prompt="Set `go` high only when both keys are high. Which rows distinguish OR from AND?",
            body="assign go = left_key & right_key;",
            edit=(' & ', ' | '),
            hints=["Try 01. A lone right key should keep `go` low.",
                   "Replace the vertical bar between the keys with `&`."],
            takeaway="Both 01 and 10 expose the difference. Checking 00 and 11 alone would let the wrong gate pass.",
        ),
        _lesson(
            'S101.4', 'Spot a disagreement', ['a', 'b'], ['different'],
            [(a, b, int(a != b)) for a, b in _PAIRS],
            explain="Two sensors should agree. Exclusive OR, written `^` and called XOR, gives one when exactly "
                    "one of two bits is high. Compare XOR and OR on the pair 11.",
            prompt="Make `different` light on 01 and 10 only. Check the row where both sensors are high.",
            body="assign different = a ^ b;",
            edit=(' ^ ', ' | '),
            hints=["If both sensors read one, they agree.",
                   "Use the caret `^` between the two inputs."],
            takeaway="XOR answers two questions at once. Do these two bits differ? Is their total odd?",
        ),
        _lesson(
            'S101.5', 'Count the high inputs', ['a', 'b'], ['sum', 'carry'],
            [(a, b, (a+b) % 2, (a+b) // 2) for a, b in _PAIRS],
            explain="Adding two bits can give 0, 1 or 2. Write that count on two wires, `carry` on the left and `sum` on the right. "
                    "In binary, 10 means two. XOR already gives the low bit. "
                    "Each `assign` drives its own wire at the same time.",
            prompt="Connect `carry` so `2*carry + sum` equals the number of high inputs. "
                   "For `a=1` and `b=1`, which output must be zero?",
            body="""
                assign sum = a ^ b;
                assign carry = a & b;
            """,
            edit=('a & b', "1'b0"),
            hints=["Only one input pair produces a carry.",
                   "Reuse the two-key rule. Both inputs must be high."],
            takeaway="These gates form a half adder. Two high inputs produce `carry=1` and `sum=0`.",
        ),
        _lesson(
            'S101.6', 'Build a full adder', ['a', 'b', 'cin'], ['sum', 'carry'],
            [(*bits, sum(bits) % 2, sum(bits) // 2) for bits in product(_BITS, repeat=3)],
            explain="A full adder includes a third input, the carry-in `cin`. An internal signal (`logic pair_sum`) carries "
                    "the first pair’s low bit. Feed that bit and `cin` into a second half adder. "
                    "Either half can make a carry.",
            prompt="Finish the two output lines so `2*carry + sum` equals `a + b + cin`. "
                   "Try 011, 110 and 111 on paper before checking all eight rows.",
            body="""
                logic pair_sum;
                assign pair_sum = a ^ b;
                assign sum = pair_sum ^ cin;
                assign carry = (a & b) | (pair_sum & cin);
            """,
            edit=[("pair_sum ^ cin", "pair_sum"), ("(a & b) | (pair_sum & cin)", "a & b")],
            hints=["The final low bit is 1 when exactly one of `pair_sum` and `cin` is high.",
                   "Use XOR for the new sum. OR together the carry from `a & b` and the carry from `pair_sum & cin`."],
            takeaway="Eight rows cover every binary input to this cell. A neighbouring cell can use its carry as `cin`.",
        ),
    ],
)


def _words():
    """Lead with hand-worked examples, then exhaust the two unsigned buses."""
    examples = [(15, 1), (10, 3), (0, 0), (13, 6)]
    yield from examples
    for pair in product(_WORDS, repeat=2):
        if pair not in examples:
            yield pair


def _operations():
    for a, b in _words():
        for op, value in enumerate((a+b, a & b, a ^ b, a)):
            yield a, b, op, value % 16, value // 16


_BUSES = [('a', 4), ('b', 4)]

BUSES = dict(
    topic='S102', title='Four wires and an ALU',
    intro='Group four wires into a number. Give a miniature processor a choice of operations and keep the bit that can escape.',
    lessons=[
        _lesson(
            'S102.1', 'Pick out two wires', [('x', 4)], [('pair', 2)],
            [(x, x // 4) for x in _WORDS],
            explain="`logic [3:0] x` groups four bits into a bus. Positions 3, 2, 1, 0 have weights 8, 4, 2, 1. "
                    "`x[1:0]` reads the lower pair, including both endpoints. The simulator shows values in decimal.",
            prompt="Select the upper pair. For binary 1101 (decimal 13), return 11 (decimal 3).",
            body="assign pair = x[3:2];",
            edit=('[3:2]', '[1:0]'),
            hints=["Label the four positions 3, 2, 1, 0 over the word 1101.",
                   "Keep the declaration. Change only the assignment to use indices 3 down to 2."],
            takeaway="This slice is just two wires routed to the output. No clock or copying loop is needed.",
        ),
        _lesson(
            'S102.2', 'Swap the pairs', [('x', 4)], [('y', 4)],
            [(x, (x % 4)*4 + x//4) for x in _WORDS],
            explain="Braces join bits from left to right. `{high, low}` puts `high` on the left and `low` on the right. "
                    "This is called concatenation.",
            prompt="Exchange the upper and lower pairs of `x`. Keep the order within each pair. "
                   "What should 1101 become?",
            body="assign y = {x[1:0], x[3:2]};",
            edit=('{x[1:0], x[3:2]}', '{x[3:2], x[1:0]}'),
            hints=["The right-hand pair of the input must end up in the left-hand position of the output.",
                   "Move `x[1:0]` before the comma inside the braces."],
            takeaway="Swapping twice restores the original word. Try that check on 1001.",
        ),
        _lesson(
            'S102.3', 'Route one of two words', [*_BUSES, 'sel'], [('y', 4)],
            [(a, b, sel, (a, b)[sel]) for a, b in _words() for sel in _BITS],
            explain="A multiplexer chooses one input bus. In `test ? first : second`, a high test picks the first "
                    "value. A low test picks the second. The same choice routes all four bits.",
            prompt="Choose `a` when `sel` is 0 and `b` when it is 1. Test your prediction on 15 and 1.",
            body="assign y = sel ? b : a;",
            edit=('? b : a', '? a : b'),
            hints=["On a high selector the output should be 1 for `a=15` and `b=1`.",
                   "Put `b` after the question mark and `a` after the colon."],
            takeaway="The data buses stay four bits wide. A single control wire chooses which one reaches the output.",
        ),
        _lesson(
            'S102.4', 'Keep the fifth bit', _BUSES, [('y', 4), 'carry'],
            [(a, b, (a+b) % 16, (a+b) // 16) for a, b in _words()],
            explain="Four bits hold 0 through 15. Here `+` adds two values with a leading zero each, "
                    "so the full sum fits in `total[4:0]`. A single index such as `total[2]` reads one bit.",
            prompt="Give `y` the low four bits of `a+b`. Connect `carry` to the fifth bit. "
                   "For 15 + 1 expect `y=0` and `carry=1`.",
            body="""
                logic [4:0] total;
                assign total = {1'b0, a} + {1'b0, b};
                assign y = total[3:0];
                assign carry = total[4];
            """,
            edit=('total[4]', "1'b0"),
            hints=["Binary 10000 has a one in the position worth sixteen.",
                   "Count from the right, starting at index zero. The missing index is 4."],
            takeaway="The largest possible sum is thirty. Five wires capture it, even though just four reach `y`.",
        ),
        _lesson(
            'S102.5', 'Give each operation a code', [*_BUSES, ('op', 2)], [('y', 4)],
            [(a, b, op, y) for a, b in _words()
             for op, y in enumerate((a & b, a | b, a ^ b, 15-a))],
            explain="`always_comb` recalculates when inputs change. `begin` and `end` group its statements. "
                    "`case` selects a matching branch or `default`. `endcase` closes it. `2'd1` means decimal 1 on two bits. "
                    "`=` sets `y` immediately. The gates act on matching bit positions. `//` starts a comment.",
            prompt="Add a branch for code 2 that computes XOR. Keep 0 for AND, 1 for OR and the default for "
                   "inverting `a` (code 3). Predict code 2 on 1010 and 0011.",
            body="""
                always_comb begin
                  case (op)
                    2'd0: y = a & b;
                    2'd1: y = a | b;
                    2'd2: y = a ^ b;
                    default: y = ~a;
                  endcase
                end
            """,
            edit=("2'd2: y = a ^ b;", "// Add the XOR branch here."),
            hints=["Until code 2 has its own branch, it falls into `default`.",
                   "Copy the OR branch. Change the code to `2'd2` and the operator to `^`."],
            takeaway="1010 XOR 0011 is 1001. Every path assigns `y`, so no earlier result needs to be remembered.",
        ),
        _lesson(
            'S102.6', 'Build a four-operation ALU', [*_BUSES, ('op', 2)], [('y', 4), 'carry'],
            _operations(),
            explain="An arithmetic logic unit (ALU) puts arithmetic and logic behind one selector. "
                    "Braces also work on the left. `{carry, y}` receives a five-bit result with carry at the top. "
                    "Assigning a default before the case lets the selected branch override it.",
            prompt="Implement this new operation table. Code 0 adds `a+b` with carry, 1 computes AND, "
                   "2 computes XOR and 3 copies `a`. Clear carry outside addition. "
                   "Try 15 + 1, then 15 AND 1. Should the carry survive?",
            body="""
                always_comb begin
                  carry = 1'b0;
                  case (op)
                    2'd0: {carry, y} = {1'b0, a} + {1'b0, b};
                    2'd1: y = a & b;
                    2'd2: y = a ^ b;
                    default: y = a;
                  endcase
                end
            """,
            edit=("2'd0: {carry, y} = {1'b0, a} + {1'b0, b};\n"
                  "      2'd1: y = a & b;\n"
                  "      2'd2: y = a ^ b;",
                  "2'd0: y = a + b;  // Keep the carry too.\n"
                  "      // Add the two logic operations."),
            hints=["Use the first branch for a five-bit addition. The others need to drive only `y`.",
                   "Receive the sum in `{carry, y}`. Put a zero in front of each operand. "
                   "Use `&` for code 1 and `^` for code 2."],
            takeaway="All 1,024 combinations of two four-bit inputs and a two-bit operation have been checked. "
                     "Try 10 and 3 for four distinct results.",
        ),
    ],
)


def _ticks(pulses=False):
    """Count completed, enabled ticks since reset, including pauses near wrap."""
    count = 0
    for rst, en in [
        (1, 1), (0, 1), (0, 1), (0, 1), (0, 0), (0, 1), (0, 0),
        (0, 1), (0, 0), (0, 1), (0, 1), (1, 1), (0, 0), *[(0, 1)]*9,
    ]:
        count = 0 if rst else count + en
        row = (rst, en, count % 4)
        if pulses:
            row += (int(bool(en and not rst and count % 4 == 0)),)
        yield row


def _brightness():
    elapsed = 0
    for rst, duty in [(1, 0), *((0, x) for x in range(8) for _ in range(4)),
                      (0, 1), (0, 2), (1, 1), (0, 2), (0, 2), (0, 4), (0, 0)]:
        elapsed = 0 if rst else elapsed + 1
        phase = elapsed % 4
        yield rst, duty, phase, int(phase < duty)


CLOCKS = dict(
    topic='S103', title='A clock, a timer and a dimmer',
    intro='Store a value between clock edges, generate a periodic pulse and control the brightness of an LED.',
    lessons=[
        _lesson(
            'S103.1', 'Catch a bit on the edge', ['d'], ['q'],
            [(d, d) for d in (0, 1, 1, 0, 1, 0, 0)], seq=True, hold=True,
            explain="A clock is a repeating low and high signal. `always_ff @(posedge clk)` runs when it rises. "
                    "The nonblocking assignment `q <= d` captures `d` in a register at that edge. The register holds its value between edges. "
                    "Each row shows inputs offered before the rise and outputs just after it.",
            prompt="Make the register `q` capture `d` on each rising edge. "
                   "For 0, 1, 1 at the input, predict the three samples of `q`.",
            body="""
                always_ff @(posedge clk)
                  q <= d;
            """,
            edit=('q <= d;', "q <= 1'b0;"),
            hints=["The clock already decides when to capture. You choose the data.",
                   "Change the constant after `<=` to `d`. Here `<=` is a nonblocking assignment."],
            takeaway="The three samples are 0, 1, 1. Between rises the register holds its value even if the input moves.",
        ),
        _lesson(
            'S103.2', 'Make reset win', ['rst', 'd'], ['q'],
            [(rst, d, 0 if rst else d) for rst, d in
             [(1, 0), (0, 1), (1, 1), (1, 0), (0, 0), (0, 1), (0, 0)]],
            seq=True, hold=True,
            explain="A synchronous reset takes effect at the next rising edge. Inside the clocked block, "
                    "`if (rst)` picks the first assignment when reset is high. The `else` picks the ordinary update. "
                    "`begin` and `end` group the lines together.",
            prompt="Repair the reset branch. An edge with `rst=1` must write zero even if `d=1`. "
                   "An edge with `rst=0` should capture `d`.",
            body="""
                always_ff @(posedge clk) begin
                  if (rst) q <= 1'b0;
                  else q <= d;
                end
            """,
            edit=("if (rst) q <= 1'b0;", "if (rst) q <= d;"),
            hints=["Compare the rows where both inputs are high and where only data is high.",
                   "Give the first branch a fixed zero, written `1'b0`."],
            takeaway="The first branch sets the priority. A new data bit has to wait until an edge with reset low.",
        ),
        _lesson(
            'S103.3', 'Hold a register value', ['rst', 'en', ('d', 4)], [('q', 4)],
            [(1, 1, 15, 0), (0, 1, 9, 9), (0, 0, 2, 9), (0, 0, 15, 9),
             (0, 1, 0, 0), (0, 1, 4, 4), (1, 0, 8, 0), (0, 0, 6, 0), (0, 1, 15, 15)],
            seq=True, hold=True,
            explain="An enable is permission to update. If no assignment to a register runs at a rising edge, "
                    "that register keeps its old value. Add a condition with `else if (en)`.",
            prompt="Reset `q` to zero first. Otherwise load `d` only on enabled edges. "
                   "After loading 9, what should a disabled edge offering 2 display?",
            body="""
                always_ff @(posedge clk) begin
                  if (rst) q <= 4'd0;
                  else if (en) q <= d;
                end
            """,
            edit=('else if (en)', 'else'),
            hints=["The reset line is already right. Restrict the line that accepts new data.",
                   "Change `else` to `else if (en)`. Leave out a final else."],
            takeaway="The register holds 9. Omitting the last assignment in a clocked block describes a hold.",
        ),
        _lesson(
            'S103.4', 'Build a two-bit counter', ['rst', 'en'], [('phase', 2)],
            _ticks(), seq=True, hold=True,
            explain="Feed the current register value back through an adder. The right side of `<=` sees the old "
                    "value at the edge. A two-bit register keeps just the low two bits, so 11 plus 1 wraps to 00.",
            prompt="Start at zero on reset. Advance `phase` by one on enabled edges only. "
                   "Predict the values after three advances, one pause and one more advance.",
            body="""
                always_ff @(posedge clk) begin
                  if (rst) phase <= 2'd0;
                  else if (en) phase <= phase + 2'd1;
                end
            """,
            edit=("phase + 2'd1", "2'd1"),
            hints=["The starter writes a fixed value. A counter needs to use the value it has now.",
                   "Add `phase +` before the one in the enabled branch."],
            takeaway="The trace reads 1, 2, 3, 3, 0. The narrow register supplies the wrap for free.",
        ),
        _lesson(
            'S103.5', 'Pulse every four ticks', ['rst', 'en'], [('phase', 2), 'pulse'],
            _ticks(pulses=True), seq=True, hold=True,
            explain="An equality test (`==`) produces one bit. All nonblocking assignments on an edge read "
                    "the old register values. To pulse when the new phase is zero, ask which old phase advances into it.",
            prompt="Count enabled edges in `phase` from zero. Pulse at every wrap from three to zero. "
                   "Reset clears both. A pause holds phase and clears the pulse. What if you pause at three?",
            body="""
                always_ff @(posedge clk) begin
                  if (rst) begin
                    phase <= 2'd0;
                    pulse <= 1'b0;
                  end else begin
                    if (en) phase <= phase + 2'd1;
                    pulse <= en & (phase == 2'd3);
                  end
                end
            """,
            edit=("phase == 2'd3", "phase == 2'd0"),
            hints=["The phase increment and the pulse decision both use the same pre-edge snapshot.",
                   "The old phase before a wrap is 3. Compare it with `2'd3`."],
            takeaway="A pulse reports the transition from three to zero. The phase can remain at zero after the pulse disappears.",
        ),
        _lesson(
            'S103.6', 'Build a four-step dimmer', ['rst', ('duty', 3)], [('phase', 2), 'led'],
            _brightness(), seq=True,
            explain="Pulse-width modulation changes the bright fraction of each repeating period. "
                    "A two-bit phase visits 0, 1, 2 and 3. A three-bit setting can request all four bright samples. "
                    "A continuous assignment sees the updated phase after the edge. Use `<` for a strict comparison.",
            prompt="Set `phase` to zero on reset and advance at every rising edge with reset low, wrapping after three. "
                   "Light `led` whenever the current phase is below `duty`, including on reset. "
                   "Settings 4 through 7 stay bright. Which phases light for setting 2?",
            body="""
                always_ff @(posedge clk) begin
                  if (rst) phase <= 2'd0;
                  else phase <= phase + 2'd1;
                end
                assign led = phase < duty;
            """,
            edit=[("phase + 2'd1", "2'd0"), ("phase < duty", "1'b0")],
            hints=["Use the four-step counter without an enable. For setting 2, light phases 0 and 1.",
                   "Add `2'd1` to the old phase. Feed the comparison `phase < duty` directly to the lamp."],
            takeaway="Zero, one, two, three or four bright samples fit in a period. The extra setting bit makes full brightness possible.",
        ),
    ],
)


def _pipeline():
    previous = 0
    for rst, d in [(1, 1), (0, 0), (0, 1), (0, 0), (0, 0),
                   (0, 1), (0, 1), (1, 0), (0, 1), (0, 0)]:
        yield rst, d, 0 if rst else d, 0 if rst else previous
        previous = 0 if rst else d


def _captures():
    last = 0
    for rst, valid, ready, data in [
        (1, 1, 1, 15), (0, 1, 1, 5), (0, 1, 0, 9), (0, 1, 0, 9), (0, 1, 1, 9),
        (0, 0, 1, 1), (0, 0, 0, 4), (0, 1, 1, 0), (0, 1, 1, 15), (1, 0, 0, 3),
    ]:
        if rst:
            last = 0
        elif valid and ready:
            last = data
        yield rst, valid, ready, data, last


def _flags():
    pending = 0
    for rst, arrived, ack in [
        (1, 1, 1), (0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 0, 0),
        (0, 1, 0), (0, 1, 1), (0, 0, 1), (0, 0, 1), (0, 1, 0), (1, 1, 0),
    ]:
        pending = int(not rst and (arrived or (pending and not ack)))
        yield rst, arrived, ack, pending


def _waits():
    length = 0
    for rst, stalled in [(1, 1), *[(0, 1)]*6, (0, 0), (0, 1), (0, 0),
                         (0, 1), (0, 1), (1, 1), (0, 0)]:
        length = length + 1 if stalled and not rst else 0
        yield rst, stalled, min(length, 3)


def _watchdog():
    # Show two short waits, a long wait and a recovery in the first trace.
    samples = [(1, 1, 0), (0, 1, 0), (0, 1, 1), (0, 1, 0), (0, 1, 0),
               (0, 1, 1), *[(0, 1, 0)]*5, (0, 1, 1), (0, 0, 1),
               *[(0, 1, 0)]*3, (1, 1, 0), (0, 0, 0)]
    # Check every four-edge sequence of idle, wait and transfer.
    for window in product([(0, 0), (1, 0), (1, 1)], repeat=4):
        samples.append((1, 0, 0))
        samples.extend((0, valid, ready) for valid, ready in window)
    length = 0
    for rst, valid, ready in samples:
        length = length + 1 if valid and not (rst or ready) else 0
        yield rst, valid, ready, min(length, 3), int(length >= 3)


TRACES = dict(
    topic='S104', title='Reading traces and catching stalls',
    intro='Follow a word from sender to receiver. Learn where to look when it arrives too early, disappears or waits too long.',
    lessons=[
        _lesson(
            'S104.1', 'Find the missing delay', ['rst', 'd'], ['first', 'second'],
            _pipeline(), seq=True, hold=True,
            explain="Read a trace left to right. Find the first wrong sample, then look one edge back. "
                    "In a pair of registers, `first` captures the new input while `second` copies the previous `first`. "
                    "A one-cycle pulse should appear in each stage in turn.",
            prompt="Reset both stages to zero. Otherwise capture `d` in `first` and the old `first` in `second`. "
                   "If `d` goes 0, 1, 0 after reset, which stage is high on the final edge?",
            body="""
                always_ff @(posedge clk) begin
                  if (rst) begin
                    first <= 1'b0;
                    second <= 1'b0;
                  end else begin
                    first <= d;
                    second <= first;
                  end
                end
            """,
            edit=('second <= first;', 'second <= d;'),
            hints=["The starter raises both outputs together. Inspect the source each stage samples.",
                   "Drive `second` from `first` using `<=`. It sees the first stage’s old value."],
            takeaway="The second stage is high on the last edge. A one-cycle pulse makes a missing delay easy to spot.",
        ),
        _lesson(
            'S104.2', 'Detect a transfer', ['valid', 'ready'], ['take'],
            [(v, r, int(v and r)) for v, r in _PAIRS],
            explain="A sender raises `valid` when offering a word. A receiver raises `ready` when it has room. "
                    "If both are high at a rising edge, one word crosses. For now, just build the decision wire.",
            prompt="Raise `take` only when `valid` and `ready` are both high. Can a ready receiver act alone?",
            body="assign take = valid & ready;",
            edit=('valid & ready', 'ready'),
            hints=["Inspect the row with `valid=0` and `ready=1`.",
                   "The two-key gate from the first unit needs both inputs. Use `&`."],
            takeaway="An offer can wait and an empty receiver can wait. A transfer needs agreement at the same edge.",
        ),
        _lesson(
            'S104.3', 'Keep the last accepted word', ['rst', 'valid', 'ready', ('data', 4)], [('saved', 4)],
            _captures(), seq=True, hold=True,
            explain="While a word waits, the sender keeps the offer and payload stable through acceptance. "
                    "A receiver updates `saved` only on a transfer. Use the decision wire as a register enable.",
            prompt="Reset `saved` to zero. Save `data` when `valid` and `ready` are both high. Hold otherwise. "
                   "If 5 was accepted and 9 is waiting, what should you still see?",
            body="""
                logic take;
                assign take = valid & ready;
                always_ff @(posedge clk) begin
                  if (rst) saved <= 4'd0;
                  else if (take) saved <= data;
                end
            """,
            edit=('if (take)', 'if (valid)'),
            hints=["On the waiting edge, `valid` is one but `ready` is zero.",
                   "Guard the assignment with the existing `take` signal."],
            takeaway="The receiver shows 5 until the accepting edge. Read the data and its permission signal in the same trace column.",
        ),
        _lesson(
            'S104.4', 'Remember a brief event', ['rst', 'arrived', 'ack'], ['pending'],
            _flags(), seq=True, hold=True,
            explain="A one-cycle pulse can be easy for software to miss. A sticky flag remembers it until an acknowledgement "
                    "(`ack`). An `if` chain picks the first true branch. The order decides what survives a tie.",
            prompt="Reset always clears `pending`. Otherwise set it on arrival and clear on acknowledgement alone. "
                   "A fresh arrival must survive an acknowledgement on the same edge. Hold when neither occurs.",
            body="""
                always_ff @(posedge clk) begin
                  if (rst) pending <= 1'b0;
                  else if (arrived) pending <= 1'b1;
                  else if (ack) pending <= 1'b0;
                end
            """,
            edit=("else if (arrived) pending <= 1'b1;\n    else if (ack) pending <= 1'b0;",
                  "else if (ack) pending <= 1'b0;\n    else if (arrived) pending <= 1'b1;"),
            hints=["The first wrong row has both `arrived` and `ack` high. Which branch gets there first?",
                   "Move the entire arrival branch above the acknowledgement branch, keeping reset first."],
            takeaway="A set flag means at least one event awaits attention. It cannot tell you how many events came in.",
        ),
        _lesson(
            'S104.5', 'Stop the counter at three', ['rst', 'stalled'], [('age', 2)],
            _waits(), seq=True, hold=True,
            explain="A wrapping counter would make a long wait look short. A saturating counter stops at its maximum. "
                    "Logical NOT (`!`) tests for zero. Here `!stalled` is 1 when there is no wait.",
            prompt="Clear `age` on reset or a non-stalled edge. Count consecutive stalled edges up to three, then hold. "
                   "Predict the fourth wait before you check.",
            body="""
                always_ff @(posedge clk) begin
                  if (rst | !stalled) age <= 2'd0;
                  else if (age < 2'd3) age <= age + 2'd1;
                end
            """,
            edit=("else if (age < 2'd3)", "else"),
            hints=["Watch 1, 2, 3. The next increment would throw away the carry.",
                   "Add `if (age < 2'd3)` after `else` so the counter freezes at three."],
            takeaway="The fourth wait still reads three. That last value now means three or more.",
        ),
        _lesson(
            'S104.6', 'Build a stall watchdog', ['rst', 'valid', 'ready'], [('age', 2), 'alarm'],
            _watchdog(), seq=True, hold=True,
            explain="A watchdog calls attention to missing progress. A stall means there is an offer and the receiver "
                    "cannot accept it. A wire comparing the stored age sees the new age immediately after each rise.",
            prompt="Complete the two wires. Count consecutive `valid` offers with `ready` low. "
                   "Saturate at three. Light `alarm` from the third stalled edge onward. "
                   "Reset, idle or transfer clears both. Predict the alarm for four stalls and a transfer.",
            body="""
                logic stalled;
                assign stalled = valid & !ready;
                always_ff @(posedge clk) begin
                  if (rst | !stalled) age <= 2'd0;
                  else if (age < 2'd3) age <= age + 2'd1;
                end
                assign alarm = (age == 2'd3);
            """,
            edit=[("valid & !ready", "valid & ready"), ("(age == 2'd3)", "1'b0")],
            hints=["Start with the age trace. It should show 1, 2, 3, 3, 0. Then check the alarm.",
                   "Use `valid & !ready` to detect waiting. Compare `age` with `2'd3` to light the alarm."],
            takeaway="The alarm runs 0, 0, 1, 1, 0. This watchdog reports a current stall. A sticky flag could preserve its history.",
        ),
    ],
)


def _requests(with_data):
    busy = saved = 0
    for rst, start, finish, data in [
        (1, 1, 1, 65), (0, 1, 0, 150), (0, 0, 0, 2), (0, 1, 0, 33),
        (0, 1, 1, 34), (0, 1, 0, 255), (0, 0, 1, 0), (0, 0, 1, 1),
        (0, 1, 1, 0), (1, 0, 0, 17), (0, 1, 0, 1), (0, 0, 1, 0),
    ]:
        if rst:
            busy = saved = 0
        elif busy:
            busy = 1 - finish
        elif start:
            busy, saved = 1, data
        if with_data:
            yield rst, start, finish, data, busy, saved
        else:
            yield rst, start, finish, busy


def _shifts():
    value = 0
    for rst, load, en, data in [
        (1, 1, 1, 255), (0, 1, 0, 150), (0, 0, 1, 0), (0, 0, 0, 7),
        *[(0, 0, 1, 255)]*8, (0, 1, 1, 129), *[(0, 0, 1, 0)]*7,
        (1, 0, 0, 0), (0, 1, 0, 255), (0, 0, 1, 0),
    ]:
        if rst:
            value = 0
        elif load:
            value = data
        elif en:
            value //= 2
        yield rst, load, en, data, value, value % 2


def _indices():
    count = 0
    for rst, en in [(1, 1), *[(0, 1)]*7, (0, 0), (0, 1), (0, 0),
                    *[(0, 1)]*9, (1, 0), *[(0, 1)]*8]:
        count = 0 if rst else count + en
        yield rst, en, count % 8, int(bool(en and not rst and count % 8 == 0))


def _frames(width):
    """Model a whole frame as a list of expected (line, busy) samples."""
    mask = (1 << width) - 1
    offers = [(1, 1, mask), (0, 0, 0)]
    words = [0, 1] if width == 1 else [0x96, 0x01, 0x80, 0x00, 0xff, 0x55, 0xaa]
    for word in words:
        offers.append((0, 1, word))
        # Try another request during the payload and at the end of stop.
        for i in range(width + 2):
            offers.append((0, int(i in (1, width + 1)), mask ^ word))
    # Abort an in-flight frame. Then send another byte with start held high.
    offers += [(0, 1, mask), (0, 0, 0), (1, 1, 0), (0, 0, mask),
               *[(0, 1, 1)]*(width + 4), *[(0, 0, 0)]*(width + 3)]
    remaining = []
    for rst, start, data in offers:
        if rst:
            remaining.clear()
        elif not remaining and start:
            payload = [int(x) for x in reversed(f'{data:0{width}b}')]
            remaining = [(bit, 1) for bit in [0, *payload, 1]] + [(1, 0)]
        tx, busy = remaining.pop(0) if remaining else (1, 0)
        yield rst, start, data, tx, busy


_STATES = dedent("""
    localparam logic [1:0] IDLE = 0, START = 1, DATA = 2, STOP = 3;
    logic [1:0] state;
""")


SERIAL = dict(
    topic='S105', title='A state machine that sends a byte',
    intro='Send a whole byte down one wire. Start with a single busy bit, then watch a serial frame appear one clock at a time.',
    lessons=[
        _lesson(
            'S105.1', 'Take one request at a time', ['rst', 'start', 'finish'], ['busy'],
            _requests(False), seq=True, hold=True,
            explain="A state machine remembers where it is. One bit distinguishes idle (`busy=0`) from sending "
                    "(`busy=1`). The old state tells you which input matters at the edge.",
            prompt="Reset to idle. In idle, start makes the sender busy. While busy, ignore start and stay busy "
                   "until finish. If start and finish coincide while busy, which state comes next?",
            body="""
                always_ff @(posedge clk) begin
                  if (rst) busy <= 1'b0;
                  else if (busy) busy <= !finish;
                  else busy <= start;
                end
            """,
            edit=('busy <= !finish;', 'busy <= start;'),
            hints=["When already sending, a quiet start input should leave the sender busy.",
                   "In the busy branch, stay high when `finish` is low. Use `!finish`."],
            takeaway="A finish while busy returns to idle even when start is high. A later idle edge can accept a fresh request.",
        ),
        _lesson(
            'S105.2', 'Keep the byte you accepted',
            ['rst', 'start', 'finish', ('data', 8)], ['busy', ('saved', 8)],
            _requests(True), seq=True, hold=True,
            explain="The caller can change its data once a request is accepted. Take a snapshot of all eight bits "
                    "on the accepting edge. The `busy` tested inside the block still holds the pre-edge state.",
            prompt="Reset clears both outputs. On an idle start, save `data` and raise `busy` until finish. "
                   "Keep the byte through finish. What if a second request arrives while sending?",
            body="""
                always_ff @(posedge clk) begin
                  if (rst) begin
                    busy <= 1'b0;
                    saved <= 8'd0;
                  end else begin
                    if (busy) busy <= !finish;
                    else busy <= start;
                    if (start & !busy) saved <= data;
                  end
                end
            """,
            edit=('if (start & !busy)', 'if (start)'),
            hints=["Watch the first sample where the old busy bit and the new start request are both one.",
                   "Keep the request check and require `!busy` with `&`."],
            takeaway="The sender owns a stable copy of the byte. Changing the caller’s input cannot splice a new value into the old frame.",
        ),
        _lesson(
            'S105.3', 'Feed a wire from a byte',
            ['rst', 'load', 'en', ('data', 8)], [('q', 8), 'tx'],
            _shifts(), seq=True, hold=True,
            explain="`tx` shows bit zero. `<<` shifts left. A logical right shift `q >> 1` moves bit one "
                    "into bit zero and fills the high end with zero because `q` is unsigned. "
                    "Each hexadecimal digit represents four bits. In 0x96, 9 is 1001 and 6 is 0110, giving 150 in decimal.",
            prompt="Reset clears `q`. Load `data` before considering enable. Each enabled shift towards bit zero "
                   "fills the high end with zero. Show `q[0]` on `tx`. Predict it on loading 150 and on the first shift.",
            body="""
                always_ff @(posedge clk) begin
                  if (rst) q <= 8'd0;
                  else if (load) q <= data;
                  else if (en) q <= q >> 1;
                end
                assign tx = q[0];
            """,
            edit=('q >> 1', 'q << 1'),
            hints=["Reading the bits from right to left gives 0, 1, 1, 0, 1, 0, 0, 1.",
                   "Shift toward bit zero using `>>`."],
            takeaway="The first two bits are 0 and 1. The captured byte moves while the pin keeps observing the same position.",
        ),
        _lesson(
            'S105.4', 'Know when eight bits are done', ['rst', 'en'], [('index', 3), 'done'],
            _indices(), seq=True, hold=True,
            explain="An index names the bit currently being sent. It starts at zero. Each enabled edge retires "
                    "one bit and advances the index. The same timer trick can mark the final retirement.",
            prompt="Advance `index` on enabled edges. Pulse `done` when the index wraps from seven to zero. "
                   "A paused final bit must wait. Reset clears both outputs.",
            body="""
                always_ff @(posedge clk) begin
                  if (rst) begin
                    index <= 3'd0;
                    done <= 1'b0;
                  end else begin
                    if (en) index <= index + 3'd1;
                    done <= en & (index == 3'd7);
                  end
                end
            """,
            edit=("index == 3'd7", "index == 3'd6"),
            hints=["Write the indices under the eight bit positions, starting at zero.",
                   "The eighth bit has index 7. Compare the old index with `3'd7`."],
            takeaway="The pulse appears with the new index at zero. The decision used the previous index, seven.",
        ),
        _lesson(
            'S105.5', 'Frame a single data bit', ['rst', 'start', 'data'], ['tx', 'busy'],
            _frames(1), seq=True, hold=True,
            explain="A serial line sends one bit at a time and idles high. `localparam` names a constant state code. The state picks the line "
                    "level. `!=` means unequal. Only IDLE can accept a request. Each rising edge while busy advances one symbol.",
            prompt="An idle start captures `data` and enters START (low), then DATA "
                   "(saved bit), STOP (high), then IDLE (high). Keep busy high through STOP. "
                   "Reset returns to idle. For a zero bit, how long is the low stretch?",
            body=_STATES + dedent("""
                logic saved;
                always_ff @(posedge clk) begin
                  if (rst) state <= IDLE;
                  else case (state)
                    IDLE: if (start) begin
                      saved <= data;
                      state <= START;
                    end
                    START: state <= DATA;
                    DATA: state <= STOP;
                    default: state <= IDLE;
                  endcase
                end
                assign busy = (state != IDLE);
                assign tx = (state == START) ? 1'b0 :
                            (state == DATA) ? saved : 1'b1;
            """),
            edit=[("START: state <= DATA;", "START: state <= STOP;"),
                  ("DATA: state <= STOP;", "DATA: state <= IDLE;")],
            hints=["Trace the state names first. The low start symbol must be followed by the saved bit.",
                   "START should lead to DATA. DATA should lead to STOP. The default branch handles STOP."],
            takeaway="A zero bit extends the low stretch to two periods. The high stop period belongs to the frame, so busy stays high.",
        ),
        _lesson(
            'S105.6', 'Build an 8N1 UART transmitter',
            ['rst', 'start', ('data', 8)], ['tx', 'busy'],
            _frames(8), seq=True, hold=True,
            explain="A UART (universal asynchronous receiver/transmitter) sends bits over a serial line. Here one clock equals one bit period. "
                    "8N1 means eight data bits, no parity and one stop bit. The scaffold handles framing. "
                    "During DATA, the index names the bit on the wire right now.",
            prompt="Capture `data` on an idle start. Ignore requests while busy. Send a low start, eight saved bits "
                   "low bit first, then a high stop. Stay busy for those ten periods. Return to idle on the next edge. "
                   "Reset aborts to idle high. Try byte 150 and predict the last data bit.",
            body=_STATES + dedent("""
                logic [7:0] saved;
                logic [2:0] index;
                always_ff @(posedge clk) begin
                  if (rst) state <= IDLE;
                  else case (state)
                    IDLE: if (start) begin
                      saved <= data;
                      index <= 3'd0;
                      state <= START;
                    end
                    START: state <= DATA;
                    DATA: begin
                      if (index == 3'd7) state <= STOP;
                      else begin
                        saved <= saved >> 1;
                        index <= index + 3'd1;
                      end
                    end
                    default: state <= IDLE;
                  endcase
                end
                assign busy = (state != IDLE);
                assign tx = (state == START) ? 1'b0 :
                            (state == DATA) ? saved[0] : 1'b1;
            """),
            edit=[("if (index == 3'd7)", "if (index == 3'd0)"),
                  ("saved <= saved >> 1;", "// Expose the next bit."),
                  ("index <= index + 3'd1;", "// Advance the index.")],
            hints=["The first DATA period already shows bit zero. Leave DATA only after bit seven has had a full period.",
                   "At index 7 enter STOP. Otherwise shift `saved` right by one and increment `index` with two `<=` assignments."],
            takeaway="For 150 the last data bit is one. You can explain all ten periods from the stored byte. "
                     "A board would also need a clock or timing enable matched to the line rate.",
        ),
    ],
)


UNITS = [WIRES, BUSES, CLOCKS, TRACES, SERIAL]
