"""New S107–S111 contracts on the established ports and immutable build IDs."""
from itertools import chain, product
from random import Random
import re
from textwrap import dedent, indent

from .sv_advanced import _word


def _build(original, title, minutes, theory, prompt, hints, explain, rows, *bodies):
    headers = re.findall(r'^module\s+[^;]+;', original['starter'], re.M)
    if len(headers) != len(bodies):
        raise ValueError(f"Check the ports of {original['id']}")
    solution = '\n\n'.join(header + '\n' + indent(dedent(body).strip(), '    ') + '\nendmodule'
                           for header, body in zip(headers, bodies)) + '\n'
    if original['seq']:
        prompt += ('\n\nUse rising edges of `clk`. Synchronous active-high `rst` wins over all other '
                   'inputs. Outputs show the new values after each edge and hold until the next rise.')
    return dict(original, version=2, title=title, minutes=minutes, theory=theory,
                prompt=prompt, hints=hints, explain=explain, rows=list(rows), solution=solution)


def _cascade(build):
    def rows():
        for a, b in product(range(8), range(64)):
            value = 8*b + a + 1
            yield a, b, value % 8, int(a == 7), value // 8 % 64, value // 512

    return _build(build, 'Carry into the next counter', 22,
        'A nine-bit counter is split across two components. The lower three bits advance on '
        'every tick. When should the upper six bits move? Build the combinational next value.',
        'Write `increment` for any positive width W. Add one to unsigned `x`, drive the low W '
        'bits on `y` and put the overflow in `carry`.\n\n'
        'In `dut`, combine two instances into one nine-bit incrementer. The input word is '
        '`{b, a}`. Add one to it. Drive the low three bits on `ya`, the next six on `yb` '
        'and the full overflow on `cb`. Show the carry out of the low three bits on `ca`. '
        'For a=6 and b=63, the upper part stays at 63 and neither carry is set.\n\n'
        'The checker also calls the helper at widths 1, 3, 5, 6, 9 and 17. It checks values. '
        'Trace the instance connections yourself to confirm reuse.',
        ['Draw the transitions 510 → 511 and 511 → 0. Which one crosses a three-bit boundary?',
         'Use the low carry to choose between b and the candidate upper increment. '
         'The high overflow counts only when you select the increment.'],
        'The high part can calculate its candidate while the low part works. The low carry '
        'selects which candidate to keep. Even a high part of 63 can stay put.',
        rows(),
        """
        assign {carry, y} = {1'b0, x} + 1'b1;
        """,
        """
        wire [5:0] advanced;
        wire high_carry;
        increment #(.W(3)) low(.x(a), .y(ya), .carry(ca));
        increment #(.W(6)) high(.x(b), .y(advanced), .carry(high_carry));
        assign yb = ca ? advanced : b;
        assign cb = ca && high_carry;
        """)


def _fifo_rows(build):
    # Pop after append in this model. A full queue can temporarily hold a
    # third item in the Python list when the old head is about to leave.
    first = [(1, 1, 1, 8), (0, 1, 1, 42), (0, 0, 1, 7),
             (0, 1, 0, 10), (0, 1, 0, 20), (0, 1, 1, 30), (0, 0, 1, 0)]
    rng = Random(10802)
    more = [(int(i % 47 == 0), rng.randrange(2), rng.randrange(2), rng.randrange(256))
            for i in range(350)]
    queue = []
    for rst, offer, take, data in chain(first, (r[:4] for r in build['rows']), more):
        accepted = popped = sent = 0
        if rst:
            queue.clear()
        else:
            if offer and (take or len(queue) < 2):
                queue.append(data)
                accepted = 1
            if take and queue:
                sent = queue.pop(0)
                popped = 1
        yield rst, offer, take, data, len(queue), queue[0] if queue else 0, accepted, popped, sent


def _fifo(build):
    return _build(build, 'Pass a byte straight through', 30,
        'An idle receiver should not have to wait an extra cycle when the first byte arrives. '
        'Add a direct path to a two-slot queue. An older byte always has priority.',
        'Store at most two bytes in arrival order. At an edge `offer` presents `data` and '
        '`take` asks for a byte. With both high on an empty queue, accept and send the new '
        'byte immediately. The queue stays empty.\n\n'
        'Otherwise a take removes the oldest stored byte if present. An offer appends the '
        'incoming byte if space exists after the removal. When full, simultaneous requests '
        'therefore replace the head with the old tail and place the new byte last.\n\n'
        'Report successful actions for this edge on `accepted` and `popped`. Show the departing '
        'byte on `sent`, the new occupancy on `count` and the new oldest byte on `front`. '
        'Show zero for absent bytes. Reset empties the queue and clears all outputs.',
        ['Trace both requests at lengths 0, 1 and 2. The length stays constant in all three '
         'cases. Which byte leaves in each case?',
         'Separate direct delivery from changes to storage. A direct transfer sets both event '
         'flags. When storage is occupied, the outgoing byte is always the old head.'],
        'Bypass saves a cycle only on an empty queue. Starting with 10 and 20, a simultaneous '
        'take and offer of 30 sends 10 and leaves 20 first.',
        _fifo_rows(build),
        """
        logic [7:0] head, tail;
        wire bypass = count == 0 && take && offer;
        wire pop = take && count != 0;
        wire push = offer && !bypass && (count < 2 || pop);
        assign front = count == 0 ? 0 : head;
        always_ff @(posedge clk) begin
            if (rst) begin
                count <= 0;
                head <= 0;
                tail <= 0;
                accepted <= 0;
                popped <= 0;
                sent <= 0;
            end else begin
                accepted <= bypass || push;
                popped <= bypass || pop;
                sent <= bypass ? data : pop ? head : 0;
                count <= count + push - pop;
                if (pop && count == 2) head <= tail;
                if (push) begin
                    if (count == 0 || (count == 1 && pop)) head <= data;
                    else tail <= data;
                end
            end
        end
        """)


def _xor_rows(build):
    # First expose the result, then branch on it. Equality is the only
    # path that reaches the marker write at byte 8.
    mask = 2**32 - 1
    for a, b in [(5, 3), (5, 5), (-32, 31), (-1, -1), (0, -1)]:
        left, right, diff = a & mask, b & mask, (a ^ b) & mask
        yield 1, _word(6, 1, 3, 0), 0, 0, 0, 0
        yield 0, _word(0, 1, 0, a), 2, left, 0, 0
        yield 0, _word(0, 2, 0, b), 4, left, right, 0
        yield 0, _word(6, 1, 2, 0), 6, diff, right, 0
        yield 0, _word(4, 1, 2, 1), 10 if diff else 8, diff, right, 0
        if not diff:
            right = 1
            yield 0, _word(0, 2, 0, 1), 10, diff, right, 0
        yield 0, _word(5, 0, 0, 0), 10, diff, right, 1
        yield 0, _word(6, 1, 2, 0), 10, diff, right, 1

    # Preserve all of the original instruction streams and reset boundaries.
    yield from build['rows']
    for d, s in product(range(8), repeat=2):
        regs = [0]*8
        yield 1, _word(5, 0, 0, 0), 0, 0, 0, 0
        for pc, dest, value in ((2, d, 21), (4, s, -9)):
            if dest:
                regs[dest] = value & mask
            yield 0, _word(0, dest, 0, value), pc, regs[1], regs[2], 0
        if d:
            regs[d] ^= regs[s]
        yield 0, _word(6, d, s, d*8+s-32), 6, regs[1], regs[2], 0
        # Expose both operand registers, including hidden words and r0.
        regs[1] = regs[d]
        yield 0, _word(0, 1, d, 0), 8, regs[1], regs[2], 0
        regs[2] = regs[s]
        yield 0, _word(0, 2, s, 0), 10, regs[1], regs[2], 0
        yield 0, _word(5, 0, 0, 0), 10, regs[1], regs[2], 1


def _cpu(build):
    return _build(build, 'Branch on a difference', 42,
        'Add one instruction to the small processor. XOR compares two bit patterns. Its result '
        'is zero exactly when the words match, so a branch can act on the comparison.',
        'Execute one external 16-bit `inst` per rising edge. Bits 15–12 are the opcode, '
        '11–9 select d, 8–6 select s and 5–0 hold a signed six-bit immediate. Use eight '
        '32-bit registers. Read old values. Keep r0 zero, discard writes to it and ignore '
        'unused fields. Show r1 on `counter` and r2 on `total`. Reset clears all registers, '
        '`pc` and `halted`.\n\n'
        'Advance the byte PC by two except on HALT or while halted. Keep the low 16 bits of '
        'addresses and the low 32 bits of arithmetic results. Only these opcodes occur.\n\n'
        '- Op 0 writes r[s] plus the signed immediate to r[d].\n'
        '- Op 1 writes r[d] plus r[s] to r[d].\n'
        '- Op 4 adds twice the signed immediate to the advanced PC if r[d] is nonzero.\n'
        '- Op 5 raises `halted` and freezes the current PC and registers until reset.\n'
        '- Op 6 writes bitwise XOR of r[d] and r[s] to r[d]. The immediate is ignored.',
        ['After reset try `0 0x0205`, `0 0x0403` and `0 0x6280` on separate lines. '
         'The third edge should leave r1 at 6 and r2 at 3.',
         'ADD and XOR read the same two registers and need the same write guard. Use `^` '
         'between the operands. A branch immediately following XOR tests the updated register.'],
        'XOR of a register with itself clears it. A following BNZ then falls through. '
        'Comparing 5 and 3 instead leaves 6, so the branch jumps.',
        _xor_rows(build),
        """
        logic [31:0] regs [0:7];
        wire [3:0] op = inst[15:12];
        wire [2:0] d = inst[11:9];
        wire [2:0] s = inst[8:6];
        wire [31:0] imm = {{26{inst[5]}}, inst[5:0]};
        wire take = op == 4 && regs[d] != 0;
        assign counter = regs[1];
        assign total = regs[2];
        always_ff @(posedge clk) begin
            if (rst) begin
                for (int i = 0; i < 8; i++) regs[i] <= 0;
                pc <= 0;
                halted <= 0;
            end else if (!halted) begin
                if (op == 5) halted <= 1;
                else begin
                    pc <= pc + 16'd2 + (take ? imm[15:0] << 1 : 0);
                    if (d != 0) begin
                        case (op)
                            0: regs[d] <= regs[s] + imm;
                            1: regs[d] <= regs[d] + regs[s];
                            6: regs[d] <= regs[d] ^ regs[s];
                            default: ;
                        endcase
                    end
                end
            end
        end
        """)


def _pipeline_rows(build):
    # rst, stall, kill, valid, d, s, immediate
    first = [(1, 0, 0, 0, 0, 0, 0), (0, 0, 0, 1, 1, 0, 5),
             (0, 1, 1, 1, 2, 1, 7), (0, 1, 0, 0, 3, 0, 0),
             (0, 0, 0, 0, 0, 0, 0), (0, 0, 0, 1, 2, 1, 7),
             (0, 0, 0, 1, 3, 2, 1), (0, 0, 0, 1, 4, 3, 63),
             (0, 0, 1, 0, 0, 0, 0), (0, 0, 1, 0, 0, 0, 0),
             (0, 0, 0, 1, 0, 1, 0), (0, 0, 0, 1, 1, 1, 1),
             (0, 0, 0, 0, 0, 0, 0)]
    rng = Random(11002)
    more = [(int(i % 97 == 0), int(rng.randrange(4) == 0), int(rng.randrange(5) == 0),
             rng.randrange(2), rng.randrange(8), rng.randrange(8), rng.randrange(64))
            for i in range(500)]
    more.extend([(0, 0, 0, 1, 1, 0, 0), (0, 0, 0, 0, 0, 0, 0)])
    for command in chain(first, (r[:7] for r in build['rows']), more):
        rst, stall, kill, valid, d, s, imm = command
        result = (0, 0, 0)
        if rst:
            regs = [0]*8
            pending = None
            cancel = False
        else:
            cancel |= bool(kill)
            if not stall:
                if pending:
                    dst, value = pending
                    regs[dst] = value
                    result = (1, dst, value)
                pending = None
                if valid:
                    if d and not cancel:
                        delta = imm if imm < 32 else imm - 64
                        pending = d, (regs[s] + delta) % 2**32
                    cancel = False
        yield *command, *result


def _pipeline(build):
    return _build(build, 'Remember a cancellation through a stall', 42,
        'A redirect can arrive while an older operation is frozen. Remember the request until '
        'a younger instruction actually arrives. Reuse the sticky flag idea from the watchdog.',
        'Build a two-stage ADDI pipeline. Keep eight 32-bit registers, with r0 always zero. '
        'On each unstalled edge retire the pending write if any. Then process the incoming '
        'command. A valid command with d nonzero and no cancellation saves r[s] plus signed '
        'six-bit `imm` for r[d], modulo 2³². Use the value just retired on a dependency. '
        'Commit the saved write on the next unstalled edge. Otherwise leave the slot empty.\n\n'
        'A high `kill` asks to discard the first valid command on an unstalled edge, including '
        'the current one. Remember it through stalls and idle edges. Multiple requests before '
        'that command count as one. Even a valid command with d=0 consumes the cancellation. '
        'The older write still retires.\n\n'
        'During `stall`, preserve the pending write and registers. Only `kill` can add a '
        'cancellation. Report each retirement with `wrote=1`, `dst` and `result`. Otherwise '
        'drive all three low. Reset clears every register, output and pending action.',
        ['After accepting r1 = 5, stall and raise kill. Release with no command, then offer '
         'r2 = r1 + 7. Which operation retires on release? Which one must disappear?',
         'Use one bit for a waiting cancellation. Combine it with the current kill. '
         'Keep that request only when stalled or invalid. Gate new work with the combined request.'],
        'A pending write belongs to an older instruction. A pending cancellation belongs to '
        'a future one. They can coexist through a stall and disappear on different edges.',
        _pipeline_rows(build),
        """
        logic [31:0] regs [0:7];
        logic pending, waiting;
        logic [2:0] pd;
        logic [31:0] saved;
        wire cancel = waiting || kill;
        wire [31:0] operand = pending && pd == s ? saved : regs[s];
        wire [31:0] delta = {{26{imm[5]}}, imm};
        always_ff @(posedge clk) begin
            if (rst) begin
                for (int i = 0; i < 8; i++) regs[i] <= 0;
                waiting <= 0;
                pending <= 0;
                pd <= 0;
                saved <= 0;
                wrote <= 0;
                dst <= 0;
                result <= 0;
            end else begin
                waiting <= cancel && (stall || !valid);
                wrote <= !stall && pending;
                dst <= !stall && pending ? pd : 0;
                result <= !stall && pending ? saved : 0;
                if (!stall) begin
                    if (pending) regs[pd] <= saved;
                    pending <= valid && !cancel && d != 0;
                    pd <= d;
                    saved <= operand + delta;
                end
            end
        end
        """)


def _verdicts(build):
    answers = (0, 1, 0, 2, 1, 3, 2, 3)

    def retries():
        for again in range(8):
            yield 1, 0, 0, 0, 0
            for trial in range(8):
                yield 0, 1, *divmod(trial, 2), answers[trial-1] if trial else 0
            yield 0, 1, *divmod(again, 2), answers[7]  # complete
            yield 0, 1, *divmod(again, 2), answers[again] ^ 1  # reopen
            yield 0, 0, 0, 0, answers[again]  # repair
            yield 0, 0, 3, 1, 3  # ignore

    for rst, valid, prior, taken, reply in chain(retries(), (r[:5] for r in build['rows'])):
        if rst:
            confirmed = set()
            failed = 0
            due = None
        else:
            if due is not None:
                if reply == answers[due]:
                    confirmed.add(due)
                else:
                    confirmed.discard(due)
                    failed = 1
            due = 2*prior + taken if valid else None
        yield rst, valid, prior, taken, reply, failed, sum(1 << n for n in confirmed), int(len(confirmed) == 8)


def _scoreboard(build):
    return _build(build, 'Reopen a failing predictor case', 30,
        'A predictor just failed a case it passed yesterday. Keep the most recent verdict '
        'for each case and a separate permanent record of any failure since reset.',
        'Each valid edge launches a trial identified by `{prior, taken}` (binary 000 through '
        '111). Expect the two-bit prior plus one for taken, minus one otherwise, clamped to '
        '0 through 3. Compare with `reply` exactly one rising edge later, even in a gap. '
        'Ignore replies with no trial due.\n\n'
        'Only a comparison changes `seen`. Set the bit for the original trial on a correct '
        'reply and clear it on a wrong one. Preserve all other bits. A retry can restore a bit. '
        'Raise `complete` exactly when all eight bits are set. Record any mismatch in '
        '`failed` until reset, even after a successful retry. Reset clears all outputs, '
        'cancels pending work and ignores requests on that edge.',
        ['Send trial 7 three times with replies 3, 0 and 3. Its bit should rise, fall and '
         'rise again. The failure flag should stay high after the second reply.',
         'Save valid and the three-bit index for one edge. On a due edge write the comparison '
         'result into `seen[index]`. Test all eight bits with reduction AND.'],
        'Complete can be high alongside failed. Every case passed most recently, yet a '
        'prior mismatch still deserves investigation.',
        _verdicts(build),
        """
        logic pending;
        logic [2:0] index;
        wire [1:0] old = index[2:1];
        wire [1:0] expected = index[0] ? (old == 3 ? 2'd3 : old + 2'd1)
                                      : (old == 0 ? 2'd0 : old - 2'd1);
        assign complete = &seen;
        always_ff @(posedge clk) begin
            if (rst) begin
                pending <= 0;
                index <= 0;
                seen <= 0;
                failed <= 0;
            end else begin
                pending <= valid;
                index <= {prior, taken};
                if (pending) begin
                    seen[index] <= reply == expected;
                    if (reply != expected) failed <= 1;
                end
            end
        end
        """)


def strengthen(build):
    """Return a new definition while preserving all existing task identities."""
    return {'S107': _cascade, 'S108': _fifo, 'S109': _cpu,
            'S110': _pipeline, 'S111': _scoreboard}[build['unit']](build)
