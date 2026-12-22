"""Independent builds for S101–S106. Reuse the ports and change the design contract."""

from itertools import product
from textwrap import dedent, indent


def _adder():
    for a, b, cin in product(range(2), repeat=3):
        # A low voltage on either carry pin represents a carry of one.
        total = a + b + (1 - cin)
        yield a, b, cin, total % 2, 1 - total // 2


def _alu():
    for a, b in product(range(16), repeat=2):
        yield a, b, 0, min(a+b, 15), int(a+b > 15)
        yield a, b, 1, a & (15-b), 0
        yield a, b, 2, a | b, 0
        yield a, b, 3, (a % 4)*4 + a//4, 0


def _light():
    # Each character describes one interval, starting with phase zero.
    pulse = ('0000', '1000', '1010', '1110', '1111', '1111', '1111', '1111')
    events = [(1, 7)] + [(0, 2)]*5
    for setting in range(8):
        events.extend([(1, setting)] + [(0, setting)]*9)
    # Exercise every duty change, including blanking, at each phase.
    for old, new, phase in product(range(1, 8), range(8), range(4)):
        events.extend([(1, new)] + [(0, old)]*(phase+4) + [(0, new), (0, 1)])
    ticks = 0
    for rst, duty in events:
        if rst or duty == 0:
            ticks, led = 0, 0
        else:
            led = int(pulse[duty][ticks % 4])
            ticks += 1
        yield rst, duty, ticks % 4, led


def _recovery():
    wait, take = (1, 0), (1, 1)
    groups = [(wait, wait, take, take), (wait,)*6 + (take,), (wait,)*3 + ((0, 1), take)]
    groups.extend(product(product(range(2), repeat=2), repeat=4))
    for group in groups:
        yield 1, 1, 0, 0, 0
        run = 0
        for valid, ready in group:
            recovered = (valid, ready) == take and run >= 2
            run = run+1 if (valid, ready) == wait else 0
            yield 0, valid, ready, min(run, 3), int(recovered)


def _requests():
    yield 1, 1, 255
    yield 0, 0, 0
    # Every byte, no idle gaps. Vary both pins throughout each busy period.
    for byte in range(256):
        yield 0, 1, byte
        for i in range(1, 11):
            yield 0, int((i+byte) % 3 == 0), (byte + i*31) % 256
    yield 0, 0, 0
    # A start entering the second stop period does not queue another frame.
    yield 0, 1, 150
    for i in range(1, 11):
        yield 0, int(i == 10), 255
    yield 0, 0, 0
    # Abort at every boundary and exercise both idle and immediate restart.
    for cut in range(1, 12):
        yield 0, 1, 85
        for _ in range(cut-1):
            yield 0, 0, 0
        yield 1, 1, 170
    yield 0, 1, 170
    for _ in range(13):
        yield 0, 0, 0


def _frames():
    # A list of symbols gives a timing oracle independent of the RTL states.
    symbols = []
    for rst, start, byte in _requests():
        if rst:
            symbols = []
        elif start and not symbols:
            symbols = [0, *((byte >> i) & 1 for i in range(8)), 1, 1]
        busy = int(bool(symbols))
        yield rst, start, byte, symbols.pop(0) if busy else 1, busy


def _offers():
    wait, take = (1, 0, 9), (1, 1, 9)
    reset = (1, 1, 1, 17)
    yield reset
    # A quick acceptance alone cannot demonstrate a clean delayed transfer.
    yield 0, 1, 1, 9
    yield 0, *wait
    yield 0, *wait
    yield 0, *take
    groups = [
        (wait, (1, 0, 7), wait, take, wait, take),
        (wait, (0, 0, 9), take, wait, take),
        (wait, take, wait, (1, 1, 8)),
        (wait,)*6 + (take,),
    ]
    events = ((0, 0, 9), (0, 1, 9), wait, take, (1, 0, 7), (1, 1, 7))
    groups.extend(product(events, repeat=3))
    for bit in range(8):
        groups.append((wait, (1, 0, 9 ^ (1 << bit)), take))
        groups.append((wait, (1, 1, 9 ^ (1 << bit))))
    for group in groups:
        yield reset
        for row in group:
            yield 0, *row
    yield 0, *wait
    yield 1, 1, 0, 255
    yield 0, 1, 1, 0


def _monitor():
    # Record every byte in the current wait, including any corrupt replacements.
    history = []
    bad = seen = 0
    for rst, valid, ready, data in _offers():
        if rst:
            history = []
            bad = seen = 0
        else:
            if history:
                if not valid or data != history[0]:
                    bad = 1
                if valid and ready and all(previous == data for previous in history):
                    seen = 1
            if valid and not ready:
                history.append(data)
            else:
                history = []
        yield rst, valid, ready, data, bad, seen


def _build(base, title, minutes, rows, theory, prompt, hints, explain, body):
    header, _, _ = base['starter'].partition('endmodule')
    margin = header.splitlines()[1].split('input')[0]
    solution = header.rstrip() + '\n' + indent(dedent(body).strip(), margin) + '\nendmodule\n'
    if base['seq']:
        timing = ('Use rising edges of `clk`. Synchronous active-high `rst` has priority. '
                  'Outputs show the new values after each edge and hold until the next rise.')
    else:
        timing = 'Use combinational logic. Each input row stands alone.'
    return dict(base, version=2, title=title, minutes=minutes, theory=theory,
                prompt=prompt + '\n\n' + timing, hints=hints, explain=explain,
                rows=list(rows()), hold=base['seq'], solution=solution)


def strengthen(build):
    unit = build['unit']
    if unit == 'S101':
        return _build(build, 'Connect two active-low carry pins', 9, _adder,
            'An active-low signal represents a yes with voltage level 0. A board may label both '
            'carry pins this way. First work out the number each input represents. Then decide '
            'which levels to drive on the output pins.',
            'Build a one-bit adder. Inputs `a` and `b` represent their usual values. A low `cin` '
            'adds one extra unit and a high `cin` adds none. Drive `sum` high for an odd total. '
            'Drive `carry` low when the total is two or three and high otherwise.\n\n'
            'For `a=1, b=0, cin=0` the total is two. Both output pins should be low. '
            'Check all eight rows.',
            ['Use `~` to translate the incoming carry before combining it with the two data bits.',
             'Find the ordinary sum and carry first. Invert only the outgoing carry when '
             'connecting those two results to the output pins.'],
            'Both pins use zero for a present carry. Translating at the input and the output '
            'keeps the usual counting rule intact. A carry output can now connect directly to '
            'another adder with this convention.',
            """
            logic incoming, pair_sum;
            assign incoming = ~cin;
            assign pair_sum = a ^ b;
            assign sum = pair_sum ^ incoming;
            assign carry = ~((a & b) | (pair_sum & incoming));
            """)

    if unit == 'S102':
        return _build(build, 'Limit a sum and edit a control word', 14, _alu,
            'A four-bit brightness control reaches its maximum at 15. Increasing the request '
            'past that limit should keep it bright. The other operations work on individual '
            'control bits and pairs of bits.',
            'Drive four-bit `y` and one-bit `carry` from unsigned four-bit `a` and `b`. '
            'Use this operation table.\n\n'
            '- `op=0` adds a and b. If the total exceeds 15, output 15 and raise carry. '
            'Otherwise output the exact total and clear carry.\n'
            '- `op=1` starts with a and clears every bit where b has a one.\n'
            '- `op=2` starts with a and sets every bit where b has a one.\n'
            '- `op=3` swaps the high pair of bits in a with its low pair, preserving order '
            'within each pair. For example, 1001 becomes 0110.\n\n'
            'Clear carry for operations 1, 2 and 3. Check the boundary between totals 15 and 16.',
            ['Use five bits for the addition. The top bit tells you when to select the maximum '
             'instead of the low four bits.',
             'For clearing use AND with the inverted mask. For setting use OR. Put the low '
             'pair first in braces to move it into the high positions.'],
            'The fifth bit identifies every total from 16 through 30. It selects the limit and '
            'drives the overflow indicator. The default carry assignment also covers all bit operations.',
            """
            logic [4:0] total;
            assign total = {1'b0, a} + {1'b0, b};
            always_comb begin
              carry = 1'b0;
              case (op)
                2'd0: begin
                  carry = total[4];
                  y = total[4] ? 4'd15 : total[3:0];
                end
                2'd1: y = a & ~b;
                2'd2: y = a | b;
                default: y = {a[1:0], a[3:2]};
              endcase
            end
            """)

    if unit == 'S103':
        return _build(build, 'Spread the bright intervals apart', 15, _light,
            'At half brightness the pattern on, off, on, off has the same bright time as '
            'on, on, off, off. Here the two bright intervals are separated. The phase tells '
            'you which interval to produce on the next edge.',
            'Reset clears `phase` and `led`. A sampled `duty` of zero also clears both. '
            'Otherwise advance the two-bit phase by one, wrapping three to zero. Set the LED '
            'for the coming interval using the phase from just before that edge.\n\n'
            'Old phases 0, 1, 2 and 3 have thresholds 0, 2, 1 and 3 respectively. Light `led` '
            'exactly when the threshold is below the three-bit unsigned setting `duty` on this '
            'edge. Settings 4 through 7 light every interval outside reset.\n\n'
            'After reset, four edges at duty 2 should show `(phase, led)` equal to '
            '`(1,1) (2,0) (3,1) (0,0)`. A setting change between edges cannot change either output.',
            ['Write both registers in the same clocked block. The right side of each `<=` uses the '
             'old phase. An idle setting must restart the pattern at phase zero.',
             'Write the four thresholds as two-bit values. Swapping the two bits of the old phase '
             'produces exactly that order. Compare this number with duty when updating the LED.'],
            'The sequence 00, 10, 01, 11 is the ordinary two-bit count with its bit order reversed. '
            'The LED register samples that comparison before the phase advances.',
            """
            always_ff @(posedge clk) begin
              if (rst | (duty == 3'd0)) begin
                phase <= 2'd0;
                led <= 1'b0;
              end else begin
                phase <= phase + 2'd1;
                led <= {phase[0], phase[1]} < duty;
              end
            end
            """)

    if unit == 'S104':
        return _build(build, 'Report recovery after a long wait', 14, _recovery,
            'A performance counter needs one event per slow transfer. Waiting alone gives no '
            'event. On the accepting edge, the old wait length tells you whether this transfer was slow.',
            'On every stall (`valid=1` and `ready=0`) increase `age` by one, stopping at three. '
            'All other edges clear age. Pulse `alarm` for one clock only when a transfer '
            '(`valid=1` and `ready=1`) immediately follows at least two consecutive stalls. '
            'The alarm appears together with a cleared age. Idle breaks a wait without a pulse. '
            'Reset clears both outputs.\n\n'
            'For two stalls followed by two transfers, predict `(age, alarm)` after each edge.',
            ['Track the run of stalls in one register. A transfer and an idle edge both clear '
             'that register, but only a transfer can raise the pulse.',
             'The old ages two and three share a high bit. Combine `age[1]` with the transfer '
             'condition. Assign the pulse on every edge so it goes away on the next one.'],
            'The trace is (1,0), (2,0), (0,1), (0,0). Using the old age at the accepting edge '
            'keeps the event visible after the wait counter has cleared.',
            """
            always_ff @(posedge clk) begin
              if (rst) begin
                age <= 2'd0;
                alarm <= 1'b0;
              end else begin
                alarm <= valid & ready & age[1];
                if (!valid | ready) age <= 2'd0;
                else if (age < 2'd3) age <= age + 2'd1;
              end
            end
            """)

    if unit == 'S105':
        return _build(build, 'Send consecutive frames with two stop bits', 30, _frames,
            'A serial receiver needs two full high stop periods. The next low start may follow '
            'them immediately. Label the periods before choosing a state for each boundary.',
            'Build an 8N2 transmitter. One clock period carries one bit. Idle means `tx=1` and '
            '`busy=0`. On an idle edge with `start=1` capture `data` and begin a low start bit '
            'immediately. Then send the eight saved bits least significant first, followed by '
            'two high stop bits. There is no parity bit. Keep `busy=1` for all eleven periods.\n\n'
            'Ignore changes to the input byte and start requests during the frame, including the '
            'edge that begins the second stop bit. On the edge that ends the second stop bit, '
            'accept a new request immediately if `start=1`. In that case `busy` stays high and '
            '`tx` goes low for the new start. Otherwise return to idle. Reset aborts any frame '
            'and returns to idle.',
            ['Draw one start, eight data and two stop periods. The final stop period still has '
             'busy high. Only the edge after that period can accept a new byte.',
             'Five named states fit in three bits. Let IDLE and the second stop state use the '
             'same acceptance decision. Capture the byte and clear the bit index together.'],
            'A second stop state holds the line high for one extra period. Making the acceptance '
            'decision there allows the next frame to start without a gap. The byte is read '
            'only on acceptance, so changes to the input cannot corrupt the frame.',
            """
            localparam logic [2:0] IDLE = 0, START = 1, DATA = 2, STOP1 = 3, STOP2 = 4;
            logic [2:0] state, index;
            logic [7:0] saved;

            always_ff @(posedge clk) begin
              if (rst) state <= IDLE;
              else if ((state == IDLE) | (state == STOP2)) begin
                if (start) begin
                  saved <= data;
                  index <= 3'd0;
                  state <= START;
                end else state <= IDLE;
              end else case (state)
                START: state <= DATA;
                DATA: begin
                  if (index == 3'd7) state <= STOP1;
                  else begin
                    saved <= saved >> 1;
                    index <= index + 3'd1;
                  end
                end
                STOP1: state <= STOP2;
                default: state <= IDLE;
              endcase
            end
            assign busy = (state != IDLE);
            assign tx = (state == START) ? 1'b0 :
                        (state == DATA) ? saved[0] : 1'b1;
            """)

    if unit == 'S106':
        return _build(build, 'Record a clean transfer after a stall', 23, _monitor,
            'A passing trace should show that a stalled byte actually made it through unchanged. '
            'A transfer with no preceding wait tells you nothing about that property. Keep the '
            'history of the current wait separate from the two recorded outcomes.',
            'A wait starts when `valid=1` and `ready=0`. Save the offered byte. From the next '
            'edge until acceptance, `valid` must stay high and `data` must equal that first '
            'byte. Check the accepting edge too. Record any violation in `bad` immediately.\n\n'
            'End a wait on a transfer (`valid=1` and `ready=1`) or a drop of `valid`. Record '
            '`seen` only for a transfer ending a wait that stayed valid with the same byte '
            'throughout. Restoring a changed byte cannot repair that wait. An immediate transfer '
            'with no wait sets neither flag.\n\n'
            'Both flags stay set independently. A later clean wait can set `seen` even after '
            'an earlier fault. Reset clears the flags and cancels any wait.',
            ['Trace a wait with bytes 9, 7, 9 followed by acceptance of 9. A comparison of just '
             'the last two samples would lose the fault in the middle.',
             'Remember the first byte and a per-wait fault bit. On acceptance require both a clean '
             'history and a match now. Clear the per-wait fault bit when a new wait starts.'],
            'The per-wait bit preserves a temporary corruption. The sticky flags preserve results '
            'across different waits. A failed wait followed by a clean one can leave both flags high.',
            """
            logic waiting, changed;
            logic [7:0] saved;

            always_ff @(posedge clk) begin
                if (rst) begin
                    waiting <= 0;
                    changed <= 0;
                    saved <= 0;
                    seen <= 0;
                    bad <= 0;
                end else if (!waiting) begin
                    if (valid && !ready) begin
                        waiting <= 1;
                        saved <= data;
                        changed <= 0;
                    end
                end else begin
                    if (!valid || data != saved) begin
                        bad <= 1;
                        changed <= 1;
                    end
                    if (!valid || ready) waiting <= 0;
                    if (valid && ready && !changed && data == saved) seen <= 1;
                end
            end
            """)
    raise ValueError('Expected S101 through S106, got ' + unit)
