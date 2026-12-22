"""S106–S110. Build monitors, wiring, queues and processors against small reference models."""

from itertools import product
from random import Random
from textwrap import dedent, indent


def _ports(direction, ports):
    for name, width in ports:
        size = '' if width == 1 else f' [{width-1}:0]'
        yield f'{direction} logic{size} {name}'


def _step(skill, title, explain, prompt, hints, takeaway, inputs, outputs, rows,
          body, edits, *, seq=False, hold=True, helper='', version=1, parameter_checks=None):
    """Keep the runnable scaffold and worked circuit together, with explicit edit sites."""
    pins = ([('clk', 1)] if seq else []) + inputs
    ports = [*_ports('input', pins), *_ports('output', outputs)]
    header = 'module dut(\n    ' + ',\n    '.join(ports) + '\n);\n'
    solution = dedent(helper).lstrip() + header + indent(dedent(body).strip(), '    ') + '\nendmodule\n'
    starter = solution
    for old, replacement in edits:
        if starter.count(old) != 1:
            raise ValueError(f'{skill} · ambiguous edit to {old!r}')
        starter = starter.replace(old, replacement)
    step = dict(skill=skill, title=title, explain=explain, prompt=prompt, hints=hints,
                takeaway=takeaway, inputs=inputs, outputs=outputs, rows=list(rows), version=version,
                seq=seq, hold=seq and hold, starter=starter, solution=solution)
    if parameter_checks:
        step['parameterChecks'] = parameter_checks
    return step


# S106 · Keep the history the promise actually needs.
def _deadlines():
    pending = 0
    for rst, req, ack in [(1, 0, 0), (0, 1, 1), (0, 0, 0), (0, 0, 0),
                          *product((0, 1), repeat=3), (0, 0, 0),
                          (0, 1, 0), (1, 1, 0), (0, 0, 0), (0, 1, 0),
                          (0, 1, 1), (0, 0, 1), (0, 0, 1)]:
        yield rst, req, ack, int(pending and not ack and not rst)
        pending = 0 if rst else req


def _offers(sticky):
    # Start with a short, legible counterexample. Then cover every pair of small offers.
    events = [(1, 0, 0, 0), (0, 1, 0, 9), (0, 1, 1, 7), (0, 1, 1, 4),
              (1, 0, 0, 0), (0, 1, 0, 3), (0, 1, 0, 3), (0, 1, 1, 3),
              (0, 1, 0, 255), (0, 0, 0, 255), (1, 1, 1, 7), (0, 0, 0, 0)]
    for a, b in product(product((0, 1), (0, 1), (0, 128)), repeat=2):
        events.extend([(1, 1, 0, 42), (0, *a), (0, *b), (0, 1, 1, 19)])
    held = None
    fault = seen = 0
    for rst, valid, ready, data in events:
        broken = int(not rst and held is not None and (not valid or data != held))
        held = data if valid and not ready and not rst else None
        fault = 0 if rst else fault | broken
        seen = 0 if rst else seen | (valid & ready)
        yield (rst, valid, ready, data, fault, seen) if sticky else (rst, valid, ready, data, broken)


_REQUEST = [('rst', 1), ('req', 1), ('ack', 1)]
_OFFER = [('rst', 1), ('valid', 1), ('ready', 1), ('data', 8)]
_HISTORY = """
    logic waiting;
    logic [7:0] saved;
    wire broken = waiting && (!valid || data != saved);

    always_ff @(posedge clk) begin
        if (rst) begin
            waiting <= 0;
            saved <= 0;
            bad <= 0;
        end else begin
            waiting <= valid && !ready;
            saved <= data;
            bad <= broken;
        end
    end
"""


def _monitors():
    return [
        _step('S106.1', 'Two winners, one port',
              'Two clients share a port. Both may wait, either may win, but they cannot both win. '
              'An immediate `assert` runs its first action when a rule holds and the `else` action when it fails.',
              'Check grants `a` and `b` with an immediate assertion. Light `bad` only when both win. '
              'Predict the idle row first.',
              ['The condition inside `assert` describes a legal pair.',
               'Negate the case where both grants are high.'],
              'A failing row is a counterexample. The shortest one here needs just one sample.',
              [('a', 1), ('b', 1)], [('bad', 1)],
              [(a, b, a & b) for a, b in product(range(2), repeat=2)],
              """
              always_comb begin
                  assert (!(a && b)) bad = 0;
                  else bad = 1;
              end
              """, [('!(a && b)', '!(a || b)')]),
        _step('S106.2', 'Did the checker ever wake up?',
              'Assume each requester asks for at most one port. Only requests with exactly one bit set '
              'exercise the rule. For those, the grant must match the request. Other rows are out of scope.',
              'Drive `checked` for requests 01 and 10 only. Raise `bad` only when checked and the grant '
              'differs from the request.',
              ['XOR is high when two bits differ.',
               'Use `checked` to guard the comparison, including on an idle request with a stray grant.'],
              'An all-idle run can contain zero errors and zero useful checks. Coverage exposes that gap.',
              [('req', 2), ('grant', 2)], [('checked', 1), ('bad', 1)],
              [(r, g, int(r in (1, 2)), int(r in (1, 2) and g != r))
               for r, g in product(range(4), repeat=2)],
              """
              assign checked = req[1] ^ req[0];
              assign bad = checked && (grant != req);
              """, [('req[1] ^ req[0]', 'req[0]'), ('checked && (grant != req)', '(grant != req)')]),
        _step('S106.3', 'Track a one-cycle response deadline',
              'Every request needs an acknowledgement on the next rising edge. An earlier reply alone '
              'does not count. The supplied register records whether the previous edge had a request.',
              'Pulse `late` when the previous edge had a request and this edge has no acknowledgement. '
              'Reset clears history and the alarm. What happens one edge after `req=ack=1`?',
              ['At the edge, `pending` still holds the previous request.',
               'Combine that saved bit with the inverse of the current acknowledgement.'],
              'One edge can acknowledge the previous request and accept a new one. Check them separately.',
              _REQUEST, [('late', 1)], _deadlines(),
              """
              logic pending;
              always_ff @(posedge clk) begin
                  if (rst) begin
                      pending <= 0;
                      late <= 0;
                  end else begin
                      pending <= req;
                      late <= pending && !ack;
                  end
              end
              """, [('pending && !ack', 'req && !ack')], seq=True),
        _step('S106.4', 'Cancel on reset',
              'A reset cancels old requests and ignores new ones on the reset edge. '
              'Try a reset exactly when a reply falls due, with another request high.',
              'Repair reset. Normally flag `late` if the previous request lacks an acknowledgement now. '
              'Reset must suppress the alarm and cancel every request through the reset edge.',
              ['Inspect both the reset row and the first row after it.',
               'Clear the output and the saved request even if `req` is high.'],
              'Reset removes the obligation as well as its visible symptom.',
              _REQUEST, [('late', 1)], _deadlines(),
              """
              logic pending;
              always_ff @(posedge clk) begin
                  if (rst) begin
                      late <= 0;
                      pending <= 0;
                  end else begin
                      late <= pending && !ack;
                      pending <= req;
                  end
              end
              """, [('late <= 0;', 'late <= req && !ack;'), ('pending <= 0;', 'pending <= req;')], seq=True),
        _step('S106.5', 'Keep the byte on the accepting edge',
              'An offer that found `ready=0` must stay valid with the same byte at the next edge. '
              'Even a receiver that wakes up now is entitled to the old byte.',
              'After a stalled offer (`valid=1, ready=0`), pulse `bad` if valid drops or data changes on '
              'the next edge. Reset clears the alarm and any obligation.',
              ['Check the old `waiting` bit even when `ready` has just gone high.',
               'While waiting, either `!valid` or `data != saved` is a violation.'],
              'A producer may change bytes freely after acceptance. The previous stall decides when to compare.',
              _OFFER, [('bad', 1)], _offers(False), _HISTORY,
              [('waiting && (!valid || data != saved)', 'waiting && !ready && data != saved')], seq=True),
        _step('S106.6', 'Build a flight recorder',
              'A one-cycle failure can vanish before you look. Give each event a memory. '
              'A transfer counts whenever valid and ready coincide, even on an edge that breaks the promise.',
              'Latch `bad` if a stalled byte (valid without ready) changes or loses valid on the next '
              'edge. Latch `seen` for any valid and ready transfer. Synchronous reset clears both flags '
              'and history. Predict both flags for 9 stalled, 7 accepted, 4 accepted.',
              ['A sticky flag stays set if its old value or its triggering event is true.',
               'Qualify only the comparison with the saved wait. A transfer needs just current valid and ready.'],
              'A recorded transfer demonstrates activity. A recorded fault still needs a trace to explain its cause.',
              _OFFER, [('bad', 1), ('seen', 1)], _offers(True),
              """
              logic waiting;
              logic [7:0] saved;
              wire broken = waiting && (!valid || data != saved);
              always_ff @(posedge clk) begin
                  if (rst) begin
                      waiting <= 0;
                      saved <= 0;
                      bad <= 0;
                      seen <= 0;
                  end else begin
                      waiting <= valid && !ready;
                      saved <= data;
                      bad <= bad || broken;
                      seen <= seen || (valid && ready);
                  end
              end
              """, [('waiting <= valid && !ready;', 'waiting <= 0; // remember a stall'),
                    ('bad <= bad || broken;', 'bad <= broken; // keep the fault until reset'),
                    ('seen <= seen || (valid && ready);', 'seen <= 0; // remember a transfer')], seq=True)
    ]


# S107 · Exercise both the visible pair and independently sized instances.
def _prefixes(x, width, test):
    return sum(test(x & (2 ** n - 1), n) << (n - 1) for n in range(1, width + 1))


def _increment_check(width):
    size = 1 << width
    if width <= 9:
        values = range(size)
    else:
        # Exercise every carry length and every walking one at a wider width.
        values = sorted({(1 << i) - 1 for i in range(width + 1)}
                        | {1 << i for i in range(width)} | {size - 2})
    return dict(module='increment', width=width, inputs=[('x', width)],
                outputs=[('y', width), ('carry', 1)],
                rows=[(x, (x + 1) % size, (x + 1) // size) for x in values])


def _wiring():
    return [
        _step('S107.1', 'One enable, six lamps',
              'Bitwise AND pairs equally positioned wires. A one-bit unsigned enable widened to six '
              'bits becomes 000001 when high. The repetition `{3{en}}` makes three copies instead.',
              'Replicate `en` to light the lamps selected by `x` when enabled and turn them all off '
              'otherwise. With `en=1`, should input 32 reach the lamps?',
              ['An enabled mask has a one in every position.',
               'Put six in the repetition count and AND the resulting vector with `x`.'],
              'One control wire can drive many gates. The replication sets the width of the mask.',
              [('en', 1), ('x', 6)], [('lamps', 6)],
              [(en, x, x if en else 0) for en, x in product(range(2), range(64))],
              'assign lamps = x & {6{en}};', [('{6{en}}', 'en')]),
        _step('S107.2', 'Different widths, same sign',
              'A parameter fixes a size before simulation. Two copies of `extend8` use different '
              'values of `W`. The top bit of a two’s-complement field supplies every new high bit.',
              'Use one width-parameterised helper to sign-extend a into ya and b into yb, both eight '
              'bits. Predict the byte for three-bit 100.',
              ['A field of width W needs 8−W extra bits. Its sign lives at index W−1.',
               'Replicate the sign bit in the high part of the concatenation. Keep the original field below.'],
              'Three-bit 100 means −4. Its eight-bit pattern 11111100 displays as unsigned 252.',
              [('a', 3), ('b', 5)], [('ya', 8), ('yb', 8)],
              [(a, b, (a if a < 4 else a - 8) % 256, (b if b < 16 else b - 32) % 256)
               for a, b in product(range(8), range(32))],
              """
              extend8 #(.W(3)) small_field(.x(a), .y(ya));
              extend8 #(.W(5)) large_field(.x(b), .y(yb));
              """, [('x[W-1]', "1'b0")], helper="""
              module extend8 #(parameter integer W = 3)(
                  input logic [W-1:0] x,
                  output logic [7:0] y
              );
                  assign y = {{(8-W){x[W-1]}}, x};
              endmodule

              """),
        _step('S107.3', 'Mirror the switches',
              'A module-level `for` with a `genvar` creates a set of wires before the clock ever runs. '
              'Each generated copy has a constant index. On five switches, 0 faces 4 and 1 faces 3.',
              'Reverse the five bits of x into y with a generate loop. Express the mirror index using '
              'width W. Predict where bit 2 goes.',
              ['Write the source and destination indices for one pair. What is their sum?',
               'The last index is W−1. Count back from it by i.'],
              'A generate loop creates all five connections at once. The centre bit maps to itself.',
              [('x', 5)], [('y', 5)], [(x, int(f'{x:05b}'[::-1], 2)) for x in range(32)],
              """
              localparam integer W = 5;
              for (genvar i = 0; i < W; i++) begin : mirror
                  assign y[i] = x[W-1-i];
              end
              """, [('x[W-1-i]', 'x[i]')]),
        _step('S107.4', 'Parity along a row',
              'Imagine a row of four cells. A cell receives the parity so far and toggles it if '
              'its bit is one. Four cells need five boundary wires, including a zero at the entrance.',
              'Wire a parity chain. Output bit i must show whether bits 0 through i of x contain an odd '
              'number of ones. Try input 0001.',
              ['A one at position 0 alone makes every output bit high.',
               'XOR the previous parity `p[i]` with the new bit.'],
              'Each link is short. The path to the final answer can still pass through every cell.',
              [('x', 4)], [('odd', 4)],
              [(x, _prefixes(x, 4, lambda prefix, _: prefix.bit_count() % 2)) for x in range(16)],
              """
              logic [4:0] p;
              assign p[0] = 0;
              for (genvar i = 0; i < 4; i++) begin : parity
                  assign p[i+1] = p[i] ^ x[i];
              end
              assign odd = p[4:1];
              """, [('p[i] ^ x[i]', 'x[i]')]),
        _step('S107.5', 'How far does the one travel?',
              'Add one to 00111 from the low end. Each one you cross passes the carry on. '
              'The first zero absorbs it. The same chain of boundary wires can carry this decision.',
              'Build the carry chain for x+1. Output bit i is the carry leaving bit i. Predict the five '
              'carries for 00111.',
              ['Inject a one to start the increment. A zero input bit always stops it.',
               'A carry leaves a cell only when both its incoming carry and the current bit are one.'],
              'For 00111 the carries leaving bits 0, 1 and 2 are high. The incremented word will be 01000.',
              [('x', 5)], [('carries', 5)],
              [(x, _prefixes(x, 5, lambda prefix, n: int(prefix + 1 == 2 ** n))) for x in range(32)],
              """
              logic [5:0] c;
              assign c[0] = 1;
              for (genvar i = 0; i < 5; i++) begin : carry
                  assign c[i+1] = c[i] & x[i];
              end
              assign carries = c[5:1];
              """, [('c[0] = 1;', 'c[0] = 0;'), ('c[i] & x[i]', 'c[i] | x[i]')]),
        _step('S107.6', 'Build a reusable incrementer',
              'Use one design for a three-bit counter and a six-bit counter. A sum bit flips '
              'when a carry enters. A carry leaves only when both incoming bits are one.',
              'Build `increment` with parameter `W`, W-bit input `x`, W-bit output `y` and one-bit output '
              '`carry`. Use generated cells to add one. Put the low W bits in `y` and overflow in `carry`.\n\n'
              'In `dut` connect `a` to a 3-bit instance driving `ya` and `ca`, and `b` to a 6-bit instance '
              'driving `yb` and `cb`. Predict both results for `7 7`. The checker also instantiates '
              '`increment` directly at widths 1, 3, 5, 6, 9 and 17. Simulation checks output values. '
              'Trace both instances yourself to confirm they use the shared cells.',
              ['First recover the carry chain. Then use the incoming carry for the sum in each cell.',
               'XOR makes the sum, AND makes the next carry. The carry beyond the final bit is c[W].'],
              '7 wraps to 0 in three bits and advances to 8 in six. An instance chooses a width at elaboration.',
              [('a', 3), ('b', 6)], [('ya', 3), ('ca', 1), ('yb', 6), ('cb', 1)],
              [(a, b, (a+1) % 8, (a+1) // 8, (b+1) % 64, (b+1) // 64)
               for a, b in product(range(8), range(64))],
              """
              increment #(.W(3)) short_count(.x(a), .y(ya), .carry(ca));
              increment #(.W(6)) long_count(.x(b), .y(yb), .carry(cb));
              """, [('y[i] = x[i] ^ c[i];', 'y[i] = x[i]; // sum'),
                    ('c[i+1] = x[i] & c[i];', 'c[i+1] = 0; // carry to neighbour'),
                    ('carry = c[W];', 'carry = 0; // final carry')], helper="""
              module increment #(parameter integer W = 4)(
                  input logic [W-1:0] x,
                  output logic [W-1:0] y,
                  output logic carry
              );
                  logic [W:0] c;
                  assign c[0] = 1;
                  for (genvar i = 0; i < W; i++) begin : add_bit
                      assign y[i] = x[i] ^ c[i];
                      assign c[i+1] = x[i] & c[i];
                  end
                  assign carry = c[W];
              endmodule

              """, version=3, parameter_checks=[_increment_check(w) for w in (1, 3, 5, 6, 9, 17)])
    ]


# S108 · A separate list model is the oracle for both storage exercises.
def _admit(count, offer, take):
    pop = int(take and count > 0)
    return int(offer and count - pop < 2), pop


def _transactions():
    yield from [(1, 1, 1, 5), (0, 1, 1, 17), (0, 1, 0, 36), (0, 1, 0, 83),
                (0, 1, 1, 83), (0, 0, 1, 9), (0, 1, 1, 0), (0, 0, 1, 255),
                (0, 0, 1, 9), (0, 1, 0, 7), (0, 1, 0, 8), (1, 1, 1, 9)]
    for commands in product(range(4), repeat=3):
        yield 1, 0, 0, 0
        for command, byte in zip(commands, (255, 0, 192)):
            yield 0, command // 2, command % 2, byte
        yield 0, 0, 1, 1
        yield 0, 0, 1, 2


def _fifo_rows(control):
    queue = []
    for rst, offer, take, byte in _transactions():
        if rst:
            queue.clear()
            push = pop = sent = 0
        else:
            push, pop = _admit(len(queue), offer, take)
            sent = queue.pop(0) if pop else 0
            if push:
                queue.append(byte)
        state = len(queue), queue[0] if queue else 0
        if control:
            yield rst, offer, take, byte, *state, push, pop, sent
        else:
            yield rst, push, pop, byte, *state


_STORAGE = """
    logic [7:0] head, tail;
    assign front = count == 0 ? 0 : head;
"""
_SLOTS = """
    always_ff @(posedge clk) begin
        if (rst) begin
            count <= 0;
            head <= 0;
            tail <= 0;
        end else begin
            count <= count + push - pop;
            if (pop && count == 2) head <= tail;
            if (push) begin
                if (count == pop) head <= data;
                else tail <= data;
            end
        end
    end
"""
_QUEUE = [('count', 2), ('front', 8)]


def _queues():
    return [
        _step('S108.1', 'Who decides the carry?',
              'Two ones generate a carry even with no input carry. Different bits propagate '
              'the incoming carry. Two zeros stop it. Use XOR for this definition of propagation.',
              'Add a, b and cin. Report whether a and b generate a carry (`g`) or pass through the '
              'incoming carry (`p`), plus the actual `cout`. Predict 1 + 1 + 0.',
              ['A generated carry always wins. A propagated one depends on cin.',
               'OR the generate term with the AND of propagate and cin.'],
              'The generate and propagate bits describe how this cell responds to either incoming carry.',
              [('a', 1), ('b', 1), ('cin', 1)], [('g', 1), ('p', 1), ('cout', 1)],
              [(a, b, c, a & b, a ^ b, (a+b+c) // 2) for a, b, c in product(range(2), repeat=3)],
              """
              assign g = a & b;
              assign p = a ^ b;
              assign cout = g | (p & cin);
              """, [('g | (p & cin)', 'p & cin')]),
        _step('S108.2', 'Summarise two cells',
              'The high cell can generate a carry directly. It can also pass on a carry generated '
              'by the low cell. To pass a carry from outside the whole pair, both cells must propagate.',
              'For two-bit a+b, report whether the pair always generates a carry or propagates cin '
              'unchanged. Also output the carry of a+b+cin. Trace 01 + 11 with cin=0.',
              ['Index 1 is the high cell. Under what condition can g[0] reach the output?',
               'OR g[1] with p[1] AND g[0]. Combine the two propagate bits with AND.'],
              'You can combine two groups by this same rule, building a tree instead of a long chain.',
              [('a', 2), ('b', 2), ('cin', 1)], [('generate_carry', 1), ('propagate', 1), ('cout', 1)],
              [(a, b, c, int(a+b >= 4), int(a+b == 3), (a+b+c) // 4)
               for a, b, c in product(range(4), range(4), range(2))],
              """
              wire [1:0] g = a & b;
              wire [1:0] p = a ^ b;
              assign generate_carry = g[1] | (p[1] & g[0]);
              assign propagate = p[1] & p[0];
              assign cout = generate_carry | (propagate & cin);
              """, [('g[1] | (p[1] & g[0])', 'g[1]'), ('p[1] & p[0]', 'p[1]')]),
        _step('S108.3', 'Two doors, one count',
              'A first-in first-out queue has two slots. The accepted transfers are already known. '
              'A push adds one item and a pop removes one. Both can happen on the same edge.',
              'Predict `remaining` after each accepted push adds one item and each accepted pop removes '
              'one. What if a full queue pushes and pops together?',
              ['A replacement leaves the occupancy unchanged.',
               'Start with count, add push and subtract pop.'],
              'The count alone cannot tell whether the queue just replaced an item or stood still.',
              [('count', 2), ('push', 1), ('pop', 1)], [('remaining', 2)],
              [(n, push, pop, n+push-pop) for n, push, pop in product(range(3), range(2), range(2))
               if pop <= n and n+push-pop <= 2],
              'assign remaining = count + push - pop;', [('count + push - pop', 'count + push')]),
        _step('S108.4', 'Make room on the same edge',
              'Decide which requests can actually transfer. A reader can take only an existing item. '
              'A writer can use a slot freed on this edge.',
              'For a two-slot queue, accept a take as `pop` only if an old item exists. Accept an offer '
              'as `push` if room will exist after that pop. Try both requests at counts 0 and 2.',
              ['Handle the reader first. An empty queue cannot bypass a new item directly to the reader.',
               'An offer fits when count is below two or a pop will occur.'],
              'The empty and full cases behave differently. Only a pre-existing item may leave.',
              [('count', 2), ('offer', 1), ('take', 1)], [('push', 1), ('pop', 1)],
              [(n, w, r, *_admit(n, w, r)) for n, w, r in product(range(3), range(2), range(2))],
              """
              assign pop = take && (count != 0);
              assign push = offer && (count < 2 || pop);
              """, [('take && (count != 0)', 'take'), ('(count < 2 || pop)', '(count < 2)')]),
        _step('S108.5', 'B moves to the front',
              'Inputs now name accepted actions. Imagine A at the head and B at the tail. When A '
              'leaves, B moves up even if C arrives. Nonblocking assignments can read old B and store C together.',
              'Store two bytes in arrival order. Pop the oldest, then append data on push. Both inputs '
              'are already accepted actions. Show the new count and front, using zero for an empty front. '
              'Reset empties the queue.',
              ['Check the old count. There is a second resident exactly when it is two.',
               'On that pop, copy the old tail to head. Keep the separate push logic.'],
              'After a simultaneous pop and push, the next front is the old tail. The new offer waits its turn.',
              [('rst', 1), ('push', 1), ('pop', 1), ('data', 8)], _QUEUE, _fifo_rows(False),
              _STORAGE + _SLOTS, [('head <= tail;', 'head <= data; // promote the second resident')], seq=True),
        _step('S108.6', 'Build a two-slot FIFO',
              'Combine admission and storage. The outputs describe both the edge just taken '
              'and the new contents. A request that cannot transfer has no effect.',
              'Build a two-byte FIFO. Pop only on take with an old item. Accept an offered byte if room '
              'exists after the pop. Report `popped`, `accepted`, the departing byte in `sent`, and the '
              'new count and front. Use zero for absent bytes. Reset empties the queue and clears every '
              'output.',
              ['Draw A,B with both requests high. Expect sent=A and new front=B. Now try just A.',
               'Use count minus pop to choose the free slot. Read head before the edge for the departing byte.'],
              'The next design will also preserve an older result while accepting a newer one on the same edge.',
              [('rst', 1), ('offer', 1), ('take', 1), ('data', 8)],
              _QUEUE + [('accepted', 1), ('popped', 1), ('sent', 8)], _fifo_rows(True),
              _STORAGE + """
    wire pop = take && count != 0;
    wire push = offer && (count < 2 || pop);
    always_ff @(posedge clk) begin
        if (rst) begin
            accepted <= 0;
            popped <= 0;
            sent <= 0;
        end else begin
            accepted <= push;
            popped <= pop;
            sent <= pop ? head : 0;
        end
    end
              """ + _SLOTS,
              [('take && count != 0;', 'take; // is there an item to take?'),
               ('(count < 2 || pop);', '(count < 2); // allow a replacement'),
               ('pop ? head : 0;', '0; // record the departing byte'),
               ('if (count == pop) head <= data;', 'if (count == 0) head <= data; // check remaining items')], seq=True)
    ]


# S109 · Use H103's real fields, arithmetic and byte addresses. No data memory.
def _word(op, d, s, imm):
    return (op << 12) | (d << 9) | (s << 6) | (imm % 64)


def _decode_rows():
    for op, d, s in product(range(16), range(8), range(8)):
        yield _word(op, d, s, (7*d + 11*s + op) % 64), op, d, s


def _register_rows():
    registers = [0] * 8
    for rst, en, dst, data, probe in [
            (1, 1, 0, 23, 0), (0, 1, 4, 9, 4), (0, 1, 0, 7, 0),
            (0, 0, 4, 3, 4), (0, 1, 2, 17, 4), (0, 0, 0, 2, 2),
            *((0, 1, i, 2**31+i, i) for i in range(8)),
            *((0, 0, i, 5, i) for i in reversed(range(8))),
            (1, 1, 1, 7, 1), *((0, 0, 0, 0, i) for i in range(8))]:
        if rst:
            registers = [0] * 8
        elif en and dst:
            registers[dst] = data
        yield rst, en, dst, data, probe, registers[probe]


def _arithmetic_rows():
    rng = Random(109)
    registers = [0] * 8
    yield 1, 0, 0, 0
    commands = [(0, 1, 0, 5), (1, 1, 1, 0), (0, 2, 0, -1), (0, 2, 2, 1),
                (0, 0, 1, 3), (1, 2, 1, 8)]
    commands.extend((rng.randrange(2), rng.randrange(8), rng.randrange(8), rng.randrange(-32, 32))
                    for _ in range(120))
    for op, d, s, imm in commands:
        if d:
            registers[d] = (registers[s] + (registers[d] if op else imm)) % 2**32
        yield 0, _word(op, d, s, imm), d, registers[d]
    for i in range(8):
        yield 0, 0, i, registers[i]
    yield 1, _word(0, 1, 0, 7), 1, 0


def _program_rows(program):
    """Fetch using the reference PC. Compare the learner's PC at every edge."""
    regs = [0] * 8
    pc = 0
    yield 1, _word(0, 1, 0, 7), 0, 0, 0, 0  # Reset wins over a write.
    for _ in range(128):
        op, d, s, imm = program[pc // 2]
        if op not in (0, 1, 4, 5) or not -32 <= imm <= 31:
            raise ValueError('Unsupported S109 instruction.')
        inst = _word(op, d, s, imm)
        if op == 5:
            # Changing inst after HALT must leave both visible registers alone.
            for word in (inst, _word(0, 1, 0, 7), _word(0, 2, 0, -1)):
                yield 0, word, pc, regs[1], regs[2], 1
            return
        pc += 2
        if op == 4:
            if regs[d]:
                pc += 2 * imm
        elif d:
            addend = imm if op == 0 else regs[d]
            regs[d] = (regs[s] + addend) % 2**32
        pc %= 2**16
        yield 0, inst, pc, regs[1], regs[2], 0
    raise ValueError('S109 test program did not halt.')


def _cpu_rows():
    # The lecture's loop, followed by a different instruction at the same PC.
    halt = (5, 0, 0, 0)
    loop = [(1, 2, 1, 0), (0, 1, 1, -1), (4, 1, 0, -3), halt]
    yield from _program_rows([(0, 1, 0, 3), *loop])
    yield from _program_rows([(0, 1, 0, 3), (0, 2, 1, -32), (1, 2, 2, 15),
                              (0, 0, 2, 7), (4, 0, 2, 1), (0, 1, 0, 31), halt])
    # Forward skip, countdown in r6, addition through r7 and a read of r0.
    yield from _program_rows([(0, 6, 0, 4), (4, 6, 0, 1), halt, (0, 7, 0, -1),
                              (1, 1, 7, 0), (0, 6, 6, -1), (4, 6, 7, -3),
                              (0, 2, 1, 4), (5, 1, 2, -4)])
    # Both displacement extremes. Branch on a negative register from word 1
    # to 33 and from word 34 to 3. Read back r0 after an attempted ADD to it.
    yield from _program_rows([(0, 3, 0, -1), (4, 3, 0, 31), halt, (0, 2, 1, 1),
                              (1, 0, 2, 0), (0, 1, 0, 1), *([halt] * 27),
                              (0, 1, 0, 31), (4, 3, 0, -32)])
    # Read every register into the visible pair, including directly after
    # reset. Double in place and vary ignored fields as well as operands.
    reads = [(0, 1, i, 0) for i in range(3, 8)]
    yield from _program_rows([*reads, *((0, i, 0, i) for i in range(8)),
                              *((1, i, i, -7) for i in range(8)),
                              *((1, 2, i, 9) for i in range(8)), *reads, halt])
    for limit in (1, 5, 17, 31):
        yield from _program_rows([(0, 1, 0, limit), *loop])
    # Interrupt a live program before the decrement. Restart with HALT at PC 0.
    yield 1, 0, 0, 0, 0, 0
    yield 0, _word(0, 1, 0, 4), 2, 4, 0, 0
    yield 0, _word(1, 2, 1, 0), 4, 4, 4, 0
    yield from _program_rows([halt])


_FIELDS = """
    wire [3:0] op = inst[15:12];
    wire [2:0] d = inst[11:9];
    wire [2:0] s = inst[8:6];
    wire [31:0] imm = {{26{inst[5]}}, inst[5:0]};
    logic [31:0] regs [0:7];
"""


def _processor():
    return [
        _step('S109.1', 'Cut out three fields',
              'A tiny instruction uses the H103 layout. From left to right, the 16 bits hold a '
              'four-bit opcode, three-bit destination, three-bit source and six remaining bits.',
              'Decode the 16-bit instruction from bit 15 down into a four-bit op, three-bit d and '
              'three-bit s. Ignore the low six bits.',
              ['After bits 15 through 12, the next field starts at 11.',
               'Destination ends at 9. Source starts at 8 and finishes just above the low six bits.'],
              'A decoder can see every field at once. The opcode decides which fields matter.',
              [('inst', 16)], [('op', 4), ('d', 3), ('s', 3)], _decode_rows(),
              """
              assign op = inst[15:12];
              assign d = inst[11:9];
              assign s = inst[8:6];
              """, [('inst[11:9]', 'inst[8:6]'), ('s = inst[8:6]', 's = inst[2:0]')]),
        _step('S109.2', 'Make −1 travel intact',
              'An immediate is a number embedded in the instruction. The low six bits here range '
              'from −32 to 31 in two’s complement. The ALU expects a 32-bit pattern.',
              'Sign-extend the low six bits of `inst` into a 32-bit immediate. What unsigned pattern will '
              'the trace show for −1?',
              ['The sign belongs to the field, even when the top bit of the instruction differs.',
               'Replicate bit 5 exactly 26 times above bits 5 through 0.'],
              'The trace prints 4294967295 for 32 ones. Adding this pattern subtracts one modulo 2³².',
              [('inst', 16)], [('imm', 32)],
              [(top | (i % 64), i % 2**32) for top, i in product((0, 0xffc0), range(-32, 32))],
              'assign imm = {{26{inst[5]}}, inst[5:0]};', [('inst[5]', 'inst[15]')]),
        _step('S109.3', 'Protect register zero',
              '`logic [31:0] regs [0:7]` is eight words of 32 bits each. Reset clears every word. '
              'The combinational probe reports the selected word, including any update just taken.',
              'Reset clears eight 32-bit registers. Otherwise write data to dst only when enabled and dst '
              'is nonzero. Show the register selected by probe after the edge.',
              ['With destination 0 and data 7, probing 0 must still return 0.',
               'Require both en and `dst != 0` at the write site.'],
              'Discarding all writes to r0 gives every instruction an easy way to read a constant zero.',
              [('rst', 1), ('en', 1), ('dst', 3), ('data', 32), ('probe', 3)], [('value', 32)],
              _register_rows(),
              """
              logic [31:0] regs [0:7];
              assign value = regs[probe];
              always_ff @(posedge clk) begin
                  if (rst) begin
                      for (int i = 0; i < 8; i++) regs[i] <= 0;
                  end else if (en && dst != 0) begin
                      regs[dst] <= data;
                  end
              end
              """, [('en && dst != 0', 'en')], seq=True, hold=False),
        _step('S109.4', 'Double a register in place',
              'Each edge executes one instruction. Opcode 0 (ADDI) writes r[s] plus the signed '
              'immediate to r[d]. Opcode 1 (ADD) writes old r[d] plus old r[s] to r[d].',
              'Decode op, d, s and signed immediate from 4, 3, 3 and 6 bits, high first. Write r[s] plus '
              'the immediate for op 0 or r[s] plus old r[d] for op 1 into r[d]. Reset clears all eight '
              'words, r0 stays zero. Show the probed register after the edge. Can r1 double itself?',
              ['Both additions read r[s]. Only ADD uses the previous destination as an operand.',
               'Use nonblocking writes so the right side sees the old values. Keep the guard on d.'],
              'ADD r1,r1 reads 5 twice and writes 10 once. The 32-bit destination discards any carry out.',
              [('rst', 1), ('inst', 16), ('probe', 3)], [('value', 32)], _arithmetic_rows(),
              _FIELDS + """
    assign value = regs[probe];
    always_ff @(posedge clk) begin
        if (rst) begin
            for (int i = 0; i < 8; i++) regs[i] <= 0;
        end else if (d != 0) begin
            if (op == 0) regs[d] <= regs[s] + imm;
            else regs[d] <= regs[d] + regs[s];
        end
    end
              """, [('regs[s] + imm', 'imm'), ('regs[d] + regs[s]', 'regs[s]')], seq=True, hold=False),
        _step('S109.5', 'Jump in the right units',
              'The program counter (PC) counts bytes. A branch offset counts two-byte instructions '
              'relative to the next PC. The supplied wire sign-extends the offset to sixteen bits.',
              'Advance pc by two bytes, then add twice the signed six-bit offset only for a taken branch. '
              'Keep the low 16 bits. Try pc=12, offset=62 (−2).',
              ['Appending a zero to a bit pattern doubles it modulo the result width.',
               'Use `disp << 1` on the taken path and zero on the other path.'],
              'At byte 12 a taken displacement of −2 lands at 10. A displacement of −1 loops at 12.',
              [('pc', 16), ('take', 1), ('offset', 6)], [('next_pc', 16)],
              [(pc, take, i % 64, (pc+2+2*take*i) % 65536)
               for pc, take, i in product((12, 0, 128, 65534), range(2), range(-32, 32))],
              """
              wire [15:0] disp = {{10{offset[5]}}, offset};
              assign next_pc = pc + 16'd2 + (take ? (disp << 1) : 0);
              """, [('(disp << 1)', 'disp')]),
        _step('S109.6', 'Run a program to HALT',
              'A separate program memory supplies `inst` before each rising edge. At byte 2 one '
              'program adds r1 into r2. Another writes r1−32 into r2. Decode the word on the pins '
              'to choose the action. The checker compares your next PC after every instruction.',
              'Execute one word per rising edge. Read `op, d, s, imm` as 4, 3, 3 and 6 bits, high '
              'first. Sign-extend `imm`. Op 0 writes `r[s]+imm` to r[d]. Op 1 writes `r[d]+r[s]` '
              'to r[d]. Keep 32 bits. Ignore writes to r0 and unused fields.\n\n'
              'Advance `pc` by 2 bytes. For op 4 add twice `imm` to that next address if r[d] is '
              'nonzero. Keep 16 bits. Op 5 sets `halted` and holds the current PC and registers '
              'until reset. Synchronous `rst` overrides everything and clears all eight registers, '
              '`pc` and `halted`. Show r1 on `counter` and r2 on `total`.',
              ['Try `1 0`, `0 0x0203` and `0 0x1440` on separate lines. After the ADD, both registers '
               'read 3. A second ADD should make r2 equal 6.',
               'The branch tests the register selected by d. At PC 6, word `0x423d` goes to 2 if r1 '
               'is nonzero and 8 otherwise.'],
              'For the first program r2 visits 3, 5 and 6. A second program begins with the same '
              'load and then produces −29. The instruction selects the operation at each address.',
              [('rst', 1), ('inst', 16)], [('pc', 16), ('counter', 32), ('total', 32), ('halted', 1)],
              _cpu_rows(), _FIELDS + """
    assign counter = regs[1];
    assign total = regs[2];
    wire take = (op == 4) && (regs[d] != 0);
    wire [15:0] target = pc + 16'd2 + (imm[15:0] << 1);

    always_ff @(posedge clk) begin
        if (rst) begin
            pc <= 0;
            halted <= 0;
            for (int i = 0; i < 8; i++) regs[i] <= 0;
        end else if (!halted) begin
            if (op == 5) halted <= 1;
            else begin
                pc <= take ? target : pc + 16'd2;
                if (d != 0 && op == 0) regs[d] <= regs[s] + imm;
                if (d != 0 && op == 1) regs[d] <= regs[d] + regs[s];
            end
        end
    end
              """, [('(regs[d] != 0);', "1'b0; // test the branch register"),
                    ("take ? target : pc + 16'd2;", "pc + 16'd2; // choose the address"),
                    ('regs[d] + regs[s];', 'regs[s]; // add the old destination')], seq=True, version=2)
    ]


# S110 · Compare against sequential execution with an explicitly delayed retirement.
def _stream():
    # rst, stall, kill, valid, d, s, signed addend
    yield from [
        (1, 0, 0, 0, 0, 0, 0),
        (0, 0, 0, 1, 1, 0, 5),
        (0, 0, 0, 1, 1, 1, 1),
        (0, 1, 0, 1, 2, 1, 4),
        (0, 1, 0, 1, 2, 1, 4),
        (0, 0, 0, 1, 2, 1, 4),
        (0, 0, 1, 1, 2, 0, 27),
        (0, 0, 0, 1, 3, 2, -10),
        (0, 0, 0, 0, 3, 1, 7),
        (0, 0, 0, 1, 0, 1, 22),
        (0, 0, 0, 1, 1, 0, -1),
        (0, 0, 0, 1, 1, 1, 1),
        (1, 1, 1, 1, 1, 1, 4),
    ]
    rng = Random(110)
    for _ in range(144):
        command = (int(rng.randrange(5) == 0), int(rng.randrange(4) > 0),
                   rng.randrange(8), rng.randrange(8), rng.randrange(-32, 32))
        if rng.randrange(4) == 0:
            yield 0, 1, *command
        yield 0, 0, *command
    for i in range(8):
        yield 0, 0, 0, 1, 7, i, 0
    yield 0, 0, 0, 0, 0, 0, 0


def _pipeline_rows():
    regs = [0] * 8
    pending = None
    for rst, stall, kill, valid, d, s, imm in _stream():
        writes = (0, 0, 0)
        if rst:
            regs = [0] * 8
            pending = None
        elif not stall:
            if pending:
                dst, src, amount = pending
                regs[dst] = (regs[src] + amount) % 2**32
                writes = 1, dst, regs[dst]
            pending = (d, s, imm) if valid and d and not kill else None
        yield rst, stall, kill, valid, d, s, imm % 64, *writes


def _slot_rows(stalls=False, squashes=False):
    if not (stalls or squashes):
        # A genuine zero and a bubble with stale data on its wires.
        yield from [(1, 0, 0, 0, 0), (0, 1, 0, 0, 0), (0, 0, 7, 1, 0), (0, 0, 0, 0, 0)]
    pending = None
    for rst, stall, kill, valid, _d, _s, amount in _stream():
        data = amount % 256
        args = [rst] + ([stall] if stalls else []) + ([kill] if squashes else []) + [valid, data]
        retiring = None
        if rst:
            pending = None
        elif not (stalls and stall):
            retiring = pending
            pending = data if valid and not (squashes and kill) else None
        yield *args, int(retiring is not None), retiring or 0


def _slot(control=None):
    pause = """
        end else if (stall) begin
            wrote <= 0;
            value <= 0;""" if control == 'stall' else ''
    accept = 'valid && !kill' if control == 'kill' else 'valid'
    return f"""
    logic pending;
    logic [7:0] saved;
    always_ff @(posedge clk) begin
        if (rst) begin
            pending <= 0;
            saved <= 0;
            wrote <= 0;
            value <= 0;{pause}
        end else begin
            wrote <= pending;
            value <= pending ? saved : 0;
            pending <= {accept};
            saved <= data;
        end
    end
    """


_PENDING = [('pending', 1), ('dst', 3), ('src', 3)]
_BYTE = [('valid', 1), ('data', 8)]
_RECEIPT = [('wrote', 1), ('value', 8)]


def _pipeline():
    return [
        _step('S110.1', 'A zero is still a result',
              'One edge captures an input. The next edge retires it, making it visible. An invalid slot '
              'is a bubble. A valid zero must still announce a write.',
              'One edge after valid input, report `wrote=1` and the saved byte, even zero. For an invalid '
              'input report both outputs zero one edge later. Reset clears the slot and outputs.',
              ['The data wires have no special value reserved for empty.',
               'Store the incoming valid bit with the byte. The output uses the previous flag.'],
              'Keeping validity beside data lets you insert an empty cycle without inventing a special number.',
              [('rst', 1)] + _BYTE, _RECEIPT, _slot_rows(),
              _slot(), [('pending <= valid;', 'pending <= data != 0;')], seq=True),
        _step('S110.2', 'Who needs the pending write?',
              'A new instruction reads register src. An older operation may have a result ready '
              'for dst. Their numbers matching matters only for a valid write to a real register.',
              'Raise `hazard` only for a pending write to the register named by src. Writes to '
              'destination zero disappear.',
              ['Check the pending flag even when src and dst match.',
               'Combine pending, nonzero destination and matching register numbers.'],
              'A stale number on an unused wire cannot create a true dependency.',
              _PENDING, [('hazard', 1)],
              [(p, d, s, int(p and d != 0 and d == s)) for p, d, s in product(range(2), range(8), range(8))],
              'assign hazard = pending && dst != 0 && dst == src;',
              [('pending && dst != 0 && dst == src', 'dst == src')]),
        _step('S110.3', 'Use a result before writeback',
              'The register file supplies `old_data`. The pending stage has `new_data`. '
              'Both are 32 bits. A bypass selects which value feeds an ADDI without waiting for a write.',
              'Add signed six-bit imm to old_data, forwarding new_data instead for a pending write to a '
              'matching nonzero source. Keep 32 bits. Predict a dependent +1 when old_data=3 and '
              'new_data=8.',
              ['The dependency test is already wired. Select before adding.',
               'Use new_data on a hazard. Keep old_data for every other case.'],
              'The dependent addition sees 8 and produces 9. The register file may still hold 3.',
              _PENDING + [('old_data', 32), ('new_data', 32), ('imm', 6)], [('sum', 32)],
              [(p, d, s, old if s else 0, new, i % 64,
                ((new if p and d == s and s else (old if s else 0)) + i) % 2**32)
               for (p, d, s), (old, new), i in product(
                   [(1, 1, 1), (0, 1, 1), (1, 0, 0), (1, 1, 0), (1, 7, 3), (1, 6, 6)],
                   [(3, 8), (2**32-1, 0), (0, 2**31)], [1, -1, 0, 31, -32])],
              """
              wire hazard = pending && dst != 0 && dst == src;
              wire [31:0] operand = hazard ? new_data : old_data;
              assign sum = operand + {{26{imm[5]}}, imm};
              """, [('hazard ? new_data : old_data', 'old_data')]),
        _step('S110.4', 'Stop without replaying',
              'A stalled pipeline keeps the pending byte and its valid bit. The write signal describes '
              'the current edge, so it must be quiet during the wait. Reset always wins.',
              'On each free edge retire the pending byte then capture valid and data. Stall holds the '
              'slot and suppresses retirement. Report wrote and value for a retired valid byte, both zero '
              'otherwise. Reset clears everything.',
              ['In a clocked block a register keeps its value when you omit its assignment.',
               'During a stall only update wrote and value, both to zero.'],
              'Holding the payload prevents loss. Suppressing the write prevents a duplicate side effect.',
              [('rst', 1), ('stall', 1)] + _BYTE, _RECEIPT, _slot_rows(stalls=True),
              _slot('stall'), [('else if (stall) begin', 'else if (stall) begin\n            pending <= 0;')],
              seq=True),
        _step('S110.5', 'Cancel only the younger operation',
              'A redirect kills the incoming operation. The older byte already waiting for '
              'writeback must retire normally on that edge. There are no stalls in this step.',
              'Retire the previous valid byte as wrote and value, reporting zeros for a bubble. Kill '
              'discards only the incoming byte, inserting a bubble for next time. Reset empties the slot '
              'and clears outputs.',
              ['Only one of the two validity bits belongs to the wrong path.',
               'Leave the old pending flag in the output logic. Save valid AND the inverse of kill.'],
              'A squash is selective. Cancelling an older write changes the program’s visible history.',
              [('rst', 1), ('kill', 1)] + _BYTE, _RECEIPT, _slot_rows(squashes=True),
              _slot('kill'), [('valid && !kill', 'valid')], seq=True),
        _step('S110.6', 'Build a stallable two-stage pipeline',
              'Execute decoded ADDI instructions in one stage and write them back in the next. '
              'The first stage reads old register values at the same edge as writeback. Forward a pending '
              'match. Each instruction writes r[d] = r[s] + signed six-bit imm. Discard writes to r0.',
              'Compute r[d] = r[s] + signed six-bit imm modulo 2³². On a free edge retire the pending '
              'write and capture new valid work, forwarding pending results. Ignore incoming killed '
              'operations and writes to r0. Stall freezes both stages. Report wrote, dst and result for '
              'each retirement, zeros otherwise. Reset clears all state.',
              ['Start with r1=5 then r1=r1+1. A stalled write of 6 must survive until release.',
               'Use the pending result when pd equals s and pending is valid. Guard movement with !stall '
               'and only accept valid, nonzero, un-killed destinations.'],
              'The write log matches a sequential interpreter even when execution overlaps writeback. '
              'Compare visible results in order before counting the saved cycles.',
              [('rst', 1), ('stall', 1), ('kill', 1), ('valid', 1), ('d', 3), ('s', 3), ('imm', 6)],
              [('wrote', 1), ('dst', 3), ('result', 32)], _pipeline_rows(),
              """
              logic [31:0] regs [0:7];
              logic pending;
              logic [2:0] pd;
              logic [31:0] saved;
              wire hit = pending && pd == s;
              wire [31:0] operand = hit ? saved : regs[s];
              wire [31:0] delta = {{26{imm[5]}}, imm};

              always_ff @(posedge clk) begin
                  if (rst) begin
                      for (int i = 0; i < 8; i++) regs[i] <= 0;
                      pending <= 0;
                      pd <= 0;
                      saved <= 0;
                      wrote <= 0;
                      dst <= 0;
                      result <= 0;
                  end else if (stall) begin
                      wrote <= 0;
                      dst <= 0;
                      result <= 0;
                  end else begin
                      wrote <= pending;
                      dst <= pending ? pd : 0;
                      result <= pending ? saved : 0;
                      if (pending) regs[pd] <= saved;

                      pending <= valid && !kill && d != 0;
                      pd <= d;
                      saved <= operand + delta;
                  end
              end
              """, [('hit ? saved : regs[s];', 'regs[s]; // select the newest value'),
                    ('else if (stall) begin', "else if (1'b0) begin // freeze on request"),
                    ('valid && !kill && d != 0;', 'valid; // reject cancelled writes and r0')], seq=True)
    ]


UNITS = [
    dict(topic='S106', title='Catch the first broken promise',
         intro='Write a checker for a stalled sender. Give it a clean transfer and a tiny counterexample.',
         lessons=_monitors()),
    dict(topic='S107', title='Build a circuit that scales',
         intro='Wire one cell, repeat it, then run the same incrementer at two widths side by side.',
         lessons=_wiring()),
    dict(topic='S108', title='From carry chains to queues',
         intro='Combine local decisions and keep two bytes in order while the receiver pauses.',
         lessons=_queues()),
    dict(topic='S109', title='A processor that runs a loop',
         intro='Follow a 16-bit instruction into a register file and watch your own CPU sum a countdown.',
         lessons=_processor()),
    dict(topic='S110', title='Keep a pipeline honest',
         intro='Overlap two instructions, then interrupt the stream. Check which writes actually survive.',
         lessons=_pipeline()),
]
