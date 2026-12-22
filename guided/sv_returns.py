"""Unscaffolded SystemVerilog variations for the delayed practice queue.

The editor receives a port declaration. Expected values come from arithmetic,
lists and event schedules, independently of the worked circuits below.
"""
from itertools import product
from random import Random
from textwrap import dedent, indent


def _variation(n, title, minutes, inputs, outputs, prompt, hints, explain, rows, body, *,
               helper='', parameter_checks=None, version=1):
    source = f'build-s{n}'
    skill = f'S{n}.6'
    seq = ('rst', 1) in inputs
    pins = ([('clk', 1)] if seq else []) + inputs

    def declaration(direction, port):
        name, width = port
        size = f' [{width-1}:0]' if width > 1 else ''
        return f'{direction} logic{size} {name}'

    ports = [declaration('input', port) for port in pins] + [declaration('output', port) for port in outputs]
    header = 'module dut(\n    ' + ',\n    '.join(ports) + '\n);\n'

    def names(ports):
        return ', '.join(f'`{k}[{w-1}:0]`' if w > 1 else f'`{k}`' for k, w in ports)

    timing = ('Use the rising edge of `clk`. Synchronous active-high `rst` wins over all inputs. '
              'Outputs show the new values after the edge and hold until the next rise.' if seq
              else 'Use combinational logic. Each input row stands alone.')
    interface = f'Module `dut` takes {names(pins)} and drives {names(outputs)}. {timing}'
    task = dict(
        id=f'changed-s{n}', version=version, skill=skill, kind='sv', type='Variation', title=title, minutes=minutes,
        difficulty='Foundation' if n < 105 else 'Intermediate' if n < 109 else 'Advanced',
        transferFrom=source, requires=[source], evidence={skill: ['implementation']}, privateChecks=True,
        prompt=prompt+'\n\n'+interface, hints=hints, explain=explain,
        inputs=inputs, outputs=outputs, seq=seq, hold=seq, rows=list(rows),
        starter=header+'endmodule\n',
        solution=dedent(helper).lstrip()+header+indent(dedent(body).strip(), '    ')+'\nendmodule\n')
    if parameter_checks:
        task['parameterChecks'] = parameter_checks
    return task


def _adder():
    for a, b, cin in product(range(4), range(4), range(2)):
        total = a + b + cin
        yield (a & 1, a >> 1, b & 1, b >> 1, cin, total & 1, (total >> 1) & 1, total >> 2)


def _alu():
    for a, b in product(range(16), repeat=2):
        yield a, b, 0, (a + b) % 16, (a + b) // 16
        yield a, b, 1, (a * 2) % 16 + a // 8, a // 8
        yield a, b, 2, a // 2 + (a % 2) * 8, a % 2
        yield a, b, 3, a ^ b, 0


def _dimmer():
    for setting in range(16):
        # For two complete periods change the request during every pause.
        # Only the transition from phase 7 to phase 0 can adopt it.
        yield 1, 1, setting, 0, int(setting > 0)
        for brightness in (setting, 15-setting):
            for phase in range(8):
                yield 0, 0, 15-brightness, phase, int(phase < brightness)
                next_phase = (phase + 1) % 8
                yield 0, 1, 15-brightness, next_phase, int(
                    next_phase < (brightness if next_phase else 15-brightness))
        # Reset from the middle of a period, with the clock enable low.
        yield 0, 1, 0, 1, int(1 < setting)
        yield 1, 0, 0, 0, 0


def _watchdog():
    events = [(1, 1, 1, 1)]
    # Acknowledge on, before and after the third stall. Stay stalled long
    # enough to catch a counter that wraps or incorrectly relatches.
    for clear in range(1, 7):
        events.extend((0, 1, 0, int(i == clear)) for i in range(1, 9))
        events.extend([(0, 1, 1, 0), (0, 0, 1, 1)])
    for trace in product(((1, 0, 0), (1, 0, 1), (1, 1, 0), (0, 0, 0)), repeat=4):
        events.append((1, 1, 0, 0))
        events.extend((0, *event) for event in trace)
        events.extend([(0, 0, 0, 0), (0, 1, 1, 1)])
    streak = alarm = 0
    for rst, valid, ready, ack in events:
        streak = streak + 1 if not rst and valid and not ready else 0
        alarm = int(streak == 3 or (alarm and not ack and not rst))
        yield rst, valid, ready, ack, min(streak, 3), alarm


def _serial():
    # Model a frame as a list of bit periods. During each frame vary the
    # external byte and attempt another start even on the final busy edge.
    yield 1, 1, 255, 1, 0
    for byte in range(256):
        bits = [(byte >> i) & 1 for i in range(8)]
        frame = [0, *bits, sum(bits) % 2, 1]
        for i, bit in enumerate(frame):
            yield 0, int(i in (0, 3, 9, 10)), (byte + 17*i) % 256, bit, 1
        yield 0, 1, 42, 1, 0
    for cut in range(1, 12):
        yield 0, 0, 71, 1, 0
        for i, bit in enumerate([0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 1][:cut]):
            yield 0, int(i == 0), 1, bit, 1
        yield 1, 1, 255, 1, 0


def _deadlines():
    for sequence in product(product(range(2), repeat=2), repeat=4):
        due = set()
        bad = seen = 0
        yield 1, 1, 1, bad, seen
        for t, (req, ack) in enumerate((*sequence, (0, 0), (0, 0))):
            if req:
                due.add(t+2)
            if ack != (t in due):
                bad = 1
            elif ack:
                seen = 1
            yield 0, req, ack, bad, seen
    # Reset cancels both in-flight requests and ignores a fresh one.
    yield from [(1, 0, 0, 0, 0), (0, 1, 0, 0, 0), (0, 1, 0, 0, 0),
                (1, 1, 0, 0, 0), (0, 0, 0, 0, 0), (0, 0, 0, 0, 0)]


def _increments():
    for a, ena, b, enb in product(range(2), range(2), range(32), range(2)):
        yield a, ena, b, enb, (a+ena) % 2, (a+ena) // 2, (b+enb) % 32, (b+enb) // 32


def _enable_check(width):
    size = 1 << width
    return dict(module='step_count', width=width, inputs=[('x', width), ('en', 1)],
                outputs=[('y', width), ('carry', 1)],
                rows=[(x, en, (x+en) % size, (x+en) // size)
                      for x in range(size) for en in range(2)])


def _fifo():
    events = [(1, 1, 1, 7), (0, 1, 1, 40), (0, 1, 0, 10), (0, 1, 0, 0),
              (0, 1, 0, 99), (0, 1, 1, 255), (0, 1, 1, 1), (0, 1, 1, 2),
              (0, 0, 1, 0), (0, 0, 1, 0), (0, 0, 1, 0), (0, 0, 1, 0)]
    # Every four-edge pattern of requests from empty, then drain the queue.
    rng = Random(108)
    for sequence in product(product(range(2), repeat=2), repeat=4):
        events.append((1, 1, 1, 255))
        events.extend((0, offer, take, rng.randrange(256)) for offer, take in sequence)
        events.extend([(0, 0, 1, 0)] * 3)
    events.extend((int(i % 83 == 0), rng.randrange(2), rng.randrange(2), rng.randrange(256))
                  for i in range(500))
    queue = []
    departures = 0
    for rst, offer, take, data in events:
        if rst:
            departures = 0
            queue.clear()
        popped = int(not rst and take and bool(queue))
        sent = queue.pop(0) if popped else 0
        departures += popped
        accepted = int(not rst and offer and len(queue) < 3)
        if accepted:
            queue.append(data)
        yield (rst, offer, take, data, accepted, popped, sent, len(queue),
               queue[0] if queue else 0, departures % 3, (departures+len(queue)) % 3)


def _instructions():
    # Every item is an externally supplied operation, independent of the
    # observed PC. These streams include a zero-trip loop and a negative jump.
    for bound in (0, 1, 3, 17):
        yield None
        yield 0, 1, 0, bound
        yield 4, 1, 0, 1
        for _ in range(bound):
            yield 1, 2, 1, 0
            yield 0, 1, 1, -1
            yield 4, 1, 0, -3
        yield 5, 0, 0, 0
        yield 0, 2, 0, 7
    for reg in range(8):
        yield None
        yield 0, reg, 0, -32
        yield 4, reg, 0, 0  # A taken branch can land on the next word.
        yield 4, reg, 7, -32
        yield 0, 1, reg, 31
        yield 1, 1, 1, 3
        yield 0, 2, 0, -1
        yield 1, 2, reg, -31
        yield 4, 0, reg, 29
    rng = Random(109)
    for i in range(400):
        if i % 89 == 0:
            yield None
        yield rng.choice((0, 0, 1, 4)), rng.randrange(8), rng.randrange(8), rng.randrange(-32, 32)


def _processor():
    for i, event in enumerate(_instructions()):
        if event is None:
            pc = halted = branches = 0
            registers = [0] * 8
            yield 1, 1, 0x5000, 0, 0, 0, 0, 0
            continue
        op, dst, src, imm = event
        word = op * 4096 + dst * 512 + src * 64 + (imm % 64)
        # Identical input words in fetch gaps must have no effect.
        if i % 3 == 0 or op == 4:
            yield 0, 0, word, pc, registers[1], registers[2], branches, halted
        if not halted:
            if op == 5:
                halted = 1
            else:
                branch = op == 4 and registers[dst] != 0
                pc = (pc + 2 + (imm*2 if branch else 0)) % 65536
                branches += int(branch)
                if dst and op in (0, 1):
                    value = imm if op == 0 else registers[dst]
                    registers[dst] = (value + registers[src]) % 2**32
        yield 0, 1, word, pc, registers[1], registers[2], branches, halted


def _pipeline():
    # Retire a dependent producer under a held request, then retry its
    # consumer. Mix in killed work and an unrelated source on each side.
    events = [(1, 0, 0, 1, 1, 0, 1), (0, 0, 0, 1, 1, 0, 3), (0, 1, 0, 1, 2, 1, 1),
              (0, 0, 0, 1, 2, 1, 1), (0, 0, 0, 1, 2, 1, 1), (0, 0, 0, 1, 3, 1, 63),
              (0, 0, 1, 1, 2, 3, 5), (0, 0, 0, 1, 0, 2, 5), (0, 0, 0, 1, 4, 0, 32)]
    rng = Random(110)
    for i in range(500):
        events.append((int(i % 87 == 86), int(rng.randrange(5) == 0), int(rng.randrange(7) == 0),
                       int(rng.randrange(6) != 0), rng.randrange(8), rng.randrange(8), rng.randrange(64)))
    events.append((0, 0, 0, 0, 0, 0, 0))
    regs = [0] * 8
    pending = None
    for rst, stall, kill, valid, d, s, imm in events:
        accepted = 0
        write = None
        if rst:
            regs = [0] * 8
            pending = None
        elif not stall:
            write, pending = pending, None
            if write:
                regs[write[0]] = write[1]
            if valid and not kill and d and (not write or s != write[0]):
                accepted = 1
                delta = imm - 64 if imm >= 32 else imm
                pending = d, (regs[s] + delta) % 2**32
        yield rst, stall, kill, valid, d, s, imm, accepted, int(bool(write)), *(write or (0, 0))


def _responses():
    # Sweep every trial twice. Only the eighth reply changes between sweeps.
    for wrap in (False, True):
        yield 1, 0, 0, 0, 0
        replies = [0, 1, 0, 2, 1, 3, 2, 0 if wrap else 3]
        for i in range(10):
            yield 0, int(i < 8), (i // 2) % 4, i % 2, replies[i-2] if i >= 2 else 2
        # Keep checking after all eight bins fill. The first extra reply is
        # correct (3 + 1 saturates at 3), the second is wrong (2 - 1 is 1).
        yield from [(0, 1, 3, 1, 0), (0, 1, 2, 0, 0), (0, 0, 0, 0, 3),
                    (0, 0, 0, 0, 2), (0, 0, 0, 0, 1)]
    for prior, taken, reply in product(range(4), range(2), range(4)):
        yield 1, 1, 0, 1, 0
        yield 0, 1, prior, taken, 0
        yield 0, 0, 3, 1, 3
        yield 0, 1, 0, 0, reply
        yield 0, 0, 3, 0, 3
        yield 0, 0, 3, 0, 0
    yield from [(1, 0, 0, 0, 0), (0, 1, 3, 1, 0), (0, 1, 0, 1, 0),
                (1, 1, 2, 1, 0), (0, 0, 2, 1, 3), (0, 0, 0, 1, 2)]


def _scoreboard():
    scheduled = {}
    seen = failed = 0
    for t, (rst, valid, prior, taken, reply) in enumerate(_responses()):
        checked = 0
        if rst:
            scheduled.clear()
            seen = failed = 0
        else:
            if t in scheduled:
                slot, expected = scheduled.pop(t)
                checked = 1
                failed |= int(reply != expected)
                seen |= 1 << slot
            if valid:
                value = max(0, min(3, prior + (1 if taken else -1)))
                scheduled[t+2] = (2*prior + taken, value)
        yield rst, valid, prior, taken, reply, checked, failed, seen, int(seen == 255)


def tasks():
    yield _variation(101, 'Add across two columns', 7,
        [('a0', 1), ('a1', 1), ('b0', 1), ('b1', 1), ('cin', 1)],
        [('low', 1), ('high', 1), ('carry', 1)],
        'Two counters each show two bits. In each pair, bit 0 is worth one and bit 1 is worth two. '
        'Add both counters and one extra bit `cin`. The result must satisfy '
        '`4*carry + 2*high + low = 2*a1 + a0 + 2*b1 + b0 + cin`.',
        ['Start with the three wires worth one. When do they send a carry to the next column?',
         'In the second column, combine the two high wires with the carry from the first.'],
        'Two ones in the low column contribute one unit in the high column. A carry out of that '
        'second column has weight four. The largest result is seven.', _adder(), """
        wire middle = (a0 & b0) | ((a0 ^ b0) & cin);
        assign low = a0 ^ b0 ^ cin;
        assign high = a1 ^ b1 ^ middle;
        assign carry = (a1 & b1) | ((a1 ^ b1) & middle);
        """)

    yield _variation(102, 'Turn the bits around', 10,
        [('a', 4), ('b', 4), ('op', 2)], [('y', 4), ('carry', 1)],
        'Build a four-bit ALU. For `op=0`, return the low four bits of a+b in `y` and the fifth bit '
        'in `carry`. For 1 rotate a left by one bit. For 2 rotate a right by one bit. In either '
        'rotation, the bit that leaves one end enters the other end and appears on `carry`. '
        'For 3 return a XOR b with carry zero.',
        ['Sketch a rotation of 1001. Mark the original bit that crosses the boundary.',
         'Use braces to join a three-bit slice and one bit. Give every operation both outputs.'],
        'The left rotation moves the old top bit to both bit zero and carry. The right rotation '
        'moves the old low bit to both bit three and carry. Only addition needs an extra arithmetic bit.',
        _alu(), """
        always_comb begin
            case (op)
                0: {carry, y} = {1'b0, a} + {1'b0, b};
                1: {carry, y} = {a[3], a[2:0], a[3]};
                2: {carry, y} = {a[0], a[0], a[3:1]};
                default: {carry, y} = {1'b0, a ^ b};
            endcase
        end
        """)

    yield _variation(103, 'Change brightness between periods', 12,
        [('rst', 1), ('tick', 1), ('duty', 4)], [('phase', 3), ('led', 1)],
        'Build an eight-step dimmer. Reset sets `phase` to zero and saves the current `duty`. '
        'With `tick=1` advance one step, wrapping 7 to 0. Only a wrap saves a new duty after reset. '
        'With `tick=0` hold both registers. Light `led` whenever the new phase is below the saved duty, '
        'including on reset. A saved setting of 8 or more lights all phases.',
        ['A duty change at phase three should wait. Which edge starts a new period?',
         'Compare the old phase with seven inside the enabled branch. Compare the output phase with the saved duty.'],
        'The phase and brightness registers change together at a period boundary. Comparing the current '
        'registers also keeps the light stable when a tick is skipped.', _dimmer(), """
        logic [3:0] brightness;
        always_ff @(posedge clk) begin
            if (rst) begin
                phase <= 0;
                brightness <= duty;
            end else if (tick) begin
                phase <= phase + 3'd1;
                if (phase == 7) brightness <= duty;
            end
        end
        assign led = phase < brightness;
        """)

    yield _variation(104, 'Keep a timeout until acknowledged', 12,
        [('rst', 1), ('valid', 1), ('ready', 1), ('ack', 1)], [('age', 2), ('alarm', 1)],
        'A stall is an edge with `valid=1` and `ready=0`. Count consecutive stalls in `age`, '
        'stopping at three. Any other edge clears the count. Raise `alarm` on the third stall '
        'of a run, even with `ack=1`. Hold it until an acknowledgement. An acknowledgement during '
        'a longer stall clears the alarm without restarting the count. Another timeout needs a fresh '
        'run of stalls. Reset clears both outputs.',
        ['Distinguish reaching three from staying at three.',
         'On a stalled edge the previous count tells you whether this is the third stall. Give that event priority over ack.'],
        'The event occurs as age moves from two to three. Saturation prevents a long stall from '
        'repeating the event after the alarm has been acknowledged.', _watchdog(), """
        wire stall = valid && !ready;
        always_ff @(posedge clk) begin
            if (rst) begin
                age <= 0;
                alarm <= 0;
            end else begin
                if (!stall) age <= 0;
                else if (age < 3) age <= age + 1;
                if (stall && age == 2) alarm <= 1;
                else if (ack) alarm <= 0;
            end
        end
        """)

    yield _variation(105, 'Send a byte with even parity', 18,
        [('rst', 1), ('start', 1), ('data', 8)], [('tx', 1), ('busy', 1)],
        'Build an 8E1 UART transmitter. One clock lasts one bit period. Reset aborts to idle '
        '(`tx=1`, `busy=0`). An idle edge with start low stays idle. On an idle edge with start high, '
        'capture `data` and send a low start bit immediately. Send the eight saved bits low bit first, '
        'then a parity bit that makes the total number of ones across data and parity even, then a high '
        'stop bit. Keep `busy=1` for all eleven periods. Ignore requests while busy. The edge after '
        'the stop bit always returns to idle. A new frame can start on the following edge.',
        ['Sketch eleven boxes. Mark what the wire should show for data 1 and data 3.',
         'Reduction XOR gives the parity bit. Save it when accepting the byte so changing inputs cannot disturb the frame.'],
        'The frame can be a shift register. Its low bit is the line. Each busy edge shifts in an idle '
        'one and uses up one period. Capturing all eleven bits together freezes the byte and its parity.',
        _serial(), """
        logic [10:0] frame;
        logic [3:0] left;
        always_ff @(posedge clk) begin
            if (rst) begin
                frame <= '1;
                left <= 0;
            end else if (busy) begin
                frame <= {1'b1, frame[10:1]};
                left <= left - 1;
            end else if (start) begin
                frame <= {1'b1, ^data, data, 1'b0};
                left <= 11;
            end
        end
        assign busy = left != 0;
        assign tx = frame[0];
        """)

    yield _variation(106, 'Audit a two-edge reply contract', 14,
        [('rst', 1), ('req', 1), ('ack', 1)], [('bad', 1), ('seen', 1)],
        'Every high `req` requires a high `ack` exactly two rising edges later. Consecutive requests '
        'are legal. Latch `bad` on a missing or unexpected acknowledgement. Latch `seen` on a correctly '
        'timed high acknowledgement. Both flags persist independently. Reset clears both flags and '
        'cancels all requests, including any on the reset edge. No acknowledgement is due in the '
        'first two edges after reset.',
        ['Draw two requests followed by a quiet edge. Which reply is due on that quiet edge?',
         'Keep two bits of request history. Compare the oldest bit with the current reply before shifting.'],
        'Each edge makes a promise, including a quiet edge that promises no reply. Shifting two bits '
        'tracks overlapping obligations. The two sticky flags distinguish a clean trial from an empty one.',
        _deadlines(), """
        logic [1:0] history;
        always_ff @(posedge clk) begin
            if (rst) begin
                history <= 0;
                bad <= 0;
                seen <= 0;
            end else begin
                history <= {history[0], req};
                bad <= bad || (ack != history[1]);
                seen <= seen || (ack && history[1]);
            end
        end
        """)

    yield _variation(107, 'Advance two independent counters', 16,
        [('a', 1), ('ena', 1), ('b', 5), ('enb', 1)],
        [('ya', 1), ('ca', 1), ('yb', 5), ('cb', 1)],
        'Build a combinational module `step_count` with parameter `W`, W-bit input `x`, one-bit '
        'input `en`, W-bit output `y` and one-bit output `carry`. Add en to unsigned x. Put the low '
        'W bits in y and the overflow bit in carry. A disabled counter passes through with no carry.\n\n'
        'Inside `dut` use it at width one for (a, ena) driving (ya, ca) and width five for '
        '(b, enb) driving (yb, cb). The simulator tests `step_count` directly at widths 1, 3, 5 and 8. '
        'It checks output values. Verify the wiring of the two instances yourself.',
        ['Think of enable as the incoming carry of the lowest cell.',
         'For width W there are W sum bits and W+1 carry positions. The final carry is separate from the low result.'],
        'The helper uses the same cell for every position. At width one the very first cell also '
        'produces the final carry. Read the two instantiations to check that the design really is shared.',
        _increments(), """
        step_count #(.W(1)) one(.x(a), .en(ena), .y(ya), .carry(ca));
        step_count #(.W(5)) five(.x(b), .en(enb), .y(yb), .carry(cb));
        """, helper="""
        module step_count #(parameter int W=1)(
            input logic [W-1:0] x, input logic en,
            output logic [W-1:0] y, output logic carry
        );
            wire [W:0] c;
            assign c[0] = en;
            for (genvar i=0; i<W; i++) begin : position
                assign y[i] = x[i] ^ c[i];
                assign c[i+1] = x[i] && c[i];
            end
            assign carry = c[W];
        endmodule

        """, version=2, parameter_checks=[_enable_check(w) for w in (1, 3, 5, 8)])

    yield _variation(108, 'A three-slot circular FIFO', 22,
        [('rst', 1), ('offer', 1), ('take', 1), ('data', 8)],
        [('accepted', 1), ('popped', 1), ('sent', 8), ('count', 2),
         ('front', 8), ('read_slot', 2), ('write_slot', 2)],
        'Store up to three bytes in arrival order. On `take` pop the oldest byte if one was present '
        'before the edge. On `offer` accept `data` if room exists after that pop. This allows replacement '
        'while full. An empty queue receiving both requests only accepts.\n\n'
        'Report each successful transfer in `popped` or `accepted` on that edge. Show the departing byte '
        'in `sent` and the new occupancy and oldest byte in `count` and `front`. Show zero for absent bytes. '
        'Advance `read_slot` on a pop and `write_slot` on acceptance. Each cycles through 0, 1, 2, 0 '
        'and points to the next slot to use. Reset empties the queue and clears every output.',
        ['Write down the two slot indices for an empty queue and after three pushes. Which signal distinguishes them?',
         'On replacement both pointers advance. Capture the old byte before the new byte occupies its slot.'],
        'The count separates full from empty even when the pointers agree. Nonblocking assignments let '
        'the outgoing byte see the previous slot contents while the write schedules its replacement.',
        _fifo(), """
        logic [7:0] slots [0:2];
        wire pop = take && count != 0;
        wire push = offer && (count < 3 || pop);
        assign front = count == 0 ? 8'b0 : slots[read_slot];
        always_ff @(posedge clk) begin
            if (rst) begin
                accepted <= 0;
                popped <= 0;
                sent <= 0;
                count <= 0;
                read_slot <= 0;
                write_slot <= 0;
            end else begin
                accepted <= push;
                popped <= pop;
                sent <= pop ? slots[read_slot] : 0;
                count <= count + push - pop;
                if (pop) read_slot <= read_slot == 2 ? 0 : read_slot + 1;
                if (push) begin
                    slots[write_slot] <= data;
                    write_slot <= write_slot == 2 ? 0 : write_slot + 1;
                end
            end
        end
        """)

    yield _variation(109, 'Count branches across fetch gaps', 25,
        [('rst', 1), ('valid', 1), ('word', 16)],
        [('pc', 16), ('counter', 32), ('total', 32), ('branches', 16), ('halted', 1)],
        'Execute the external `word` only when `valid` is high. A gap holds all state. Split each word '
        'from high to low into opcode (4 bits), d (3), s (3) and a signed six-bit immediate. '
        'Use eight 32-bit registers. Ignore writes to r0. Show r1 on `counter` and r2 on `total`.\n\n'
        'Op 0 writes r[s] + immediate to r[d]. Op 1 writes old r[d] + old r[s] to r[d]. Both wrap '
        'at 32 bits. Op 4 branches if r[d] is nonzero. For these three ops advance the byte `pc` by two. '
        'On a taken branch also add twice the immediate to that next address and increment `branches`. '
        'Keep the low 16 bits of `pc` and `branches`.\n\n'
        'Op 5 sets `halted` and freezes the current PC, registers and branch count until reset. '
        'Only these four opcodes occur. Ignore unused fields. Reset clears all registers and outputs.',
        ['Trace a branch that skips over a halt. What happens if its word first arrives with valid low?',
         'A taken branch updates two counters. Even displacement zero counts as taken when the register is nonzero.'],
        'The branch predicate controls both the displacement and the count. The valid gate covers every '
        'update, so the same word can sit on the input through a gap without executing twice.',
        _processor(), """
        logic [31:0] regs [0:7];
        wire [3:0] op = word[15:12];
        wire [2:0] d = word[11:9];
        wire [2:0] s = word[8:6];
        wire [31:0] imm = {{26{word[5]}}, word[5:0]};
        assign counter = regs[1];
        assign total = regs[2];
        always_ff @(posedge clk) begin
            if (rst) begin
                pc <= 0;
                branches <= 0;
                halted <= 0;
                for (int i=0; i<8; i++) regs[i] <= 0;
            end else if (valid && !halted) begin
                if (op == 5) halted <= 1;
                else begin
                    pc <= pc + 16'd2;
                    case (op)
                        0: if (d != 0) regs[d] <= regs[s] + imm;
                        1: if (d != 0) regs[d] <= regs[d] + regs[s];
                        4: if (regs[d] != 0) begin
                            pc <= pc + 16'd2 + (imm[15:0] << 1);
                            branches <= branches + 1;
                        end
                    endcase
                end
            end
        end
        """)

    yield _variation(110, 'Resolve a dependency by waiting', 25,
        [('rst', 1), ('stall', 1), ('kill', 1), ('valid', 1), ('d', 3), ('s', 3), ('imm', 6)],
        [('accepted', 1), ('wrote', 1), ('dst', 3), ('result', 32)],
        'Implement a two-stage ADDI pipeline with eight 32-bit registers and one pending write. '
        'Accepting work saves r[s] + signed six-bit `imm` modulo 2³² for r[d]. Register zero stays zero. '
        'Reset clears registers, pending work and outputs. On `stall` preserve registers and pending work, '
        'ignore incoming work and report zeros.\n\n'
        'On every free edge commit the pending write, even on `kill`. Report that commit with `wrote=1`, '
        '`dst` and `result`, or zeros if none. Also accept incoming work when `valid`, unless `kill`, '
        'd is zero, or s equals the destination committing on this edge. That dependency costs a cycle. '
        'Report `accepted` for this edge. Any rejection leaves the pending slot empty. The sender must retry.',
        ['Draw two rows for a producer and its consumer. The producer commits exactly when the consumer first asks to read it.',
         'Keep one valid bit with the saved destination and result. When free, replace that bit with the acceptance decision.'],
        'Commit and acceptance are separate events. A dependency blocks acceptance while the older write '
        'retires. By the retry, the register file contains the value the consumer needs.',
        _pipeline(), """
        logic [31:0] regs [0:7];
        logic pending;
        logic [2:0] pd;
        logic [31:0] saved;
        wire take = valid && !kill && d != 0 && !(pending && s == pd);
        always_ff @(posedge clk) begin
            accepted <= 0;
            wrote <= 0;
            dst <= 0;
            result <= 0;
            if (rst) begin
                pending <= 0;
                for (int i=0; i<8; i++) regs[i] <= 0;
            end else if (!stall) begin
                if (pending) begin
                    regs[pd] <= saved;
                    wrote <= 1;
                    dst <= pd;
                    result <= saved;
                end
                accepted <= take;
                pending <= take;
                if (take) begin
                    pd <= d;
                    saved <= regs[s] + {{26{imm[5]}}, imm};
                end
            end
        end
        """)

    yield _variation(111, 'Check a predictor two clocks later', 25,
        [('rst', 1), ('valid', 1), ('prior', 2), ('taken', 1), ('reply', 2)],
        [('checked', 1), ('failed', 1), ('seen', 8), ('complete', 1)],
        'Build a scoreboard for a two-bit branch predictor. Each `valid` edge supplies an independent '
        'trial. Predict `prior` plus one for taken or minus one otherwise, clamped to 0 through 3. '
        'Compare `reply` with that prediction exactly two rising edges later, even in a gap. '
        'Trials may arrive on consecutive edges. Ignore replies with no trial due.\n\n'
        'Show `checked=1` only on a comparison. Latch `failed` on any mismatch. On each comparison '
        'set the `seen` bit indexed by the original `{prior, taken}`, even on a mismatch. Keep all other '
        'bits. Assert `complete` when all eight bits are set. Keep checking replies after that. '
        'Reset clears all outputs, cancels pending trials and ignores the current request and reply.',
        ['Give each request its own line on paper. Move its comparison two columns to the right, including empty columns.',
         'Delay both the valid bit and the original three-bit trial. Use the delayed trial for prediction and coverage.'],
        'Each slot holds a trial and a valid bit. Advancing both on every edge preserves gaps. A mismatch '
        'still exercises a case, so full coverage and failure can be true together.',
        _scoreboard(), """
        logic [1:0] due;
        logic [2:0] newest, oldest;
        wire [1:0] base = oldest[2:1];
        wire [1:0] expected = oldest[0] ? (base == 3 ? 2'd3 : base + 2'd1)
                                        : (base == 0 ? 2'd0 : base - 2'd1);
        assign complete = &seen;
        always_ff @(posedge clk) begin
            if (rst) begin
                due <= 0;
                checked <= 0;
                failed <= 0;
                seen <= 0;
            end else begin
                due <= {due[0], valid};
                newest <= {prior, taken};
                oldest <= newest;
                checked <= due[1];
                if (due[1]) begin
                    if (reply != expected) failed <= 1;
                    seen <= seen | (8'b1 << oldest);
                end
            end
        end
        """, version=2)
