"""Remove repeated scaffolds and add measured design and verification work."""
from itertools import product
from random import Random
from textwrap import dedent, indent

from . import sv_begin, sv_advanced, sv_verification
from .sv_advanced import _ports


# Keep the worked introduction to each new construct. On its next use the
# learner chooses the statements. These edits preserve the executable contract.
_PORTS_ONLY = {
    'S101': {4: 3, 5: 5},
    'S102': {2: 4, 3: 4, 4: 6},
    'S103': {3: 5, 4: 6},
    'S104': {2: 3, 3: 5, 4: 6},
    'S105': {2: 7, 4: 7},
    'S106': {2: 5, 4: 6},
    'S107': {5: 7},
    'S108': {1: 4, 2: 6, 3: 4, 4: 5},
    'S109': {1: 4, 2: 4, 4: 12, 5: 6},
    'S110': {2: 4, 3: 7, 5: 9},
    'S111': {3: 6, 4: 9, 5: 7},
}
CHANGES = {}
for _unit in sv_begin.UNITS + sv_advanced.UNITS + sv_verification.UNITS:
    for _n, _minutes in _PORTS_ONLY[_unit['topic']].items():
        _head, _end, _ = _unit['lessons'][_n-1]['starter'].partition('\n);')
        if not _end or not _head.startswith('module dut('):
            raise ValueError(f"Expected a single dut for {_unit['topic']}.{_n}")
        CHANGES[f"step-{_unit['topic'].lower()}-{_n}"] = dict(
            starter=_head + _end + '\n\nendmodule\n', minutes=_minutes)

CHANGES['step-s101-4'].update(
    prompt='Write the whole line between `);` and `endmodule`. Turn on `different` for 01 and 10 only. '
           'Predict the result for 11 before running all four pairs.',
    hints=['Use the form `assign output_name = expression;`. Which two inputs are being compared?',
           'Use a caret `^` between the sensor inputs. End the assignment with a semicolon.'])
CHANGES['step-s101-5'].update(
    prompt='Drive both `sum` and `carry` so `2*carry + sum` counts the high inputs. '
           'For two high inputs, which output turns off?')
CHANGES['step-s102-2'].update(hints=[
    'The right-hand pair of x becomes the left-hand pair of the result.',
    'Inside the braces, place `x[1:0]` before `x[3:2]`.'])
CHANGES['step-s102-4'].update(
    theory='Four bits hold 0 through 15. Make room for a carry by putting a zero in front of each input. '
           'For example, `{1\'b0, a}` is five bits wide. A five-bit wire such as `logic [4:0] total` '
           'can hold the whole sum. Or concatenate the two outputs on the left of an assignment.')
CHANGES['step-s103-3'].update(hints=[
    'Use `always_ff @(posedge clk)`. Test reset before checking the enable input.',
    'Use `<=` to write zero on reset. Follow that branch with `else if (en)` to load the new value.'])
CHANGES['step-s104-3'].update(hints=[
    'On a waiting edge, valid is high but ready is low. The saved word should stay put.',
    'Inside the clocked block handle reset first. Only write the payload when `valid && ready`.'])
CHANGES['step-s105-2'].update(
    prompt='Use rising edges. Reset clears both outputs. When idle, accept `start` even if `finish` is high. '
           'Save `data` and raise `busy`. While busy, ignore starts. A finish while busy clears only `busy`. '
           'Predict what survives a start and a finish together in each state.',
    hints=['Try a request for byte 9 while byte 5 is busy. Which byte belongs to the active frame?',
           'After reset, split on old `busy`. In the busy branch only finish matters. In the idle branch only start matters.'])
CHANGES['step-s109-4'].update(
    theory='Combine the register file you just built with the decoder. Both reads use the values before '
           'the edge. If r3 holds 9 and ADD names r3 as both operands, the new value should be 18. '
           'Start by clearing the array and connecting the probe. Add one instruction at a time.',
    hints=['Use `logic [31:0] regs [0:7]` and a continuous read at `regs[probe]`. Clear all eight words '
           'inside one rising-edge block with `for (int i=0; i<8; i++)`.',
           'Use fields 15–12, 11–9 and 8–6 for op, d and s. Guard both writes with `d != 0`. '
           'Always read r[s]. Add either the sign-extended low six bits or old r[d].'])
CHANGES['step-s111-5'].update(hints=[
    'Index the eight possible requests with a three-bit value `{prior, taken}`.',
    "Shift `8'b1` left by that index. OR the resulting bit into the old mask on valid edges. "
    "A continuous reduction AND, `&seen`, reports when the updated mask is full."])


def _task(skill, slug, title, minutes, inputs, outputs, rows, theory, prompt, hints, explain,
          solution, *, requires, starter='', seq=False, **fields):
    unit = skill[:4]
    pins = ([('clk', 1)] if seq else []) + inputs
    ports = [*_ports('input', pins), *_ports('output', outputs)]
    header = 'module dut(\n    ' + ',\n    '.join(ports) + '\n);\n'

    def circuit(body):
        return header + indent(dedent(body).strip(), '    ') + '\nendmodule\n'

    return dict(id=f'bridge-{unit.lower()}-{slug}', unit=unit, stepTopic=unit,
                skill=skill, title=title, minutes=minutes, kind='sv', type='Practice', project=False,
                difficulty='Advanced' if unit >= 'S109' else 'Intermediate',
                guided=bool(starter), privateChecks=True, inputs=inputs, outputs=outputs,
                seq=seq, hold=seq, rows=list(rows), theory=theory, prompt=prompt, hints=hints,
                explain=explain, solution=circuit(solution), starter=circuit(starter),
                evidence={skill: ['implementation']}, requires=[requires], **fields)


def _budgets():
    # Registered inputs, two independent XOR networks and one joining XOR.
    yield 1, 2, 480, 490, 10
    for left, right in product(range(8), repeat=2):
        minimum = 90 + (max(left, right) + 1)*110 + 70
        for period in (minimum - 1, minimum, minimum + 1, 500, 1000):
            yield left, right, period, minimum, max(0, minimum - period)


def _timing():
    yield _task('S107.4', 'budget', 'Which signal sets the pace?', 8,
        [('left', 3), ('right', 3), ('period', 11)], [('minimum', 11), ('short_by', 11)],
        _budgets(),
        'Synthesis turns a circuit description into connected gates. A netlist records those connections. '
        'In a four-bit parity tree, two XORs work in parallel and feed one last XOR. There are three '
        'gates, but a signal goes through only two. The longest path limits the clock.\n\n'
        'Use a simple timing model in picoseconds (ps). After a clock edge, the launching register takes '
        '90 ps to respond. Each XOR and its wire take 110 ps. The receiving register needs stable data '
        '70 ps before the next edge. For two levels, the minimum period is 90 + 220 + 70 = 380 ps.',
        'Make a combinational timing calculator. `left` and `right` count XOR levels on two parallel '
        'paths. Both feed one more XOR. Return the minimum clock period in ps on `minimum`. If `period` '
        'is too short, return the missing ps on `short_by`. Otherwise return zero. Predict the result '
        'for levels 1 and 2 with a 480 ps period.',
        ['The joining gate waits for the later input. If one side takes two levels, adding a first '
         'level on the other side should leave the result unchanged.',
         'Use `left > right ? left : right`. Add one before multiplying by 110. Guard the subtraction '
         'so a period longer than required cannot wrap an unsigned result.'],
        'For 1 and 2 the longest path has three XORs, so 490 ps is required and 480 ps falls short by 10. '
        'A real design also needs routing, clock uncertainty and hold checks.',
        """
        wire [2:0] slower = left > right ? left : right;
        assign minimum = 90 + (slower + 1) * 110 + 70;
        assign short_by = period < minimum ? minimum - period : 0;
        """, requires='step-s107-4', before='step-s107-5')

    yield _task('S107.4', 'parity', 'Fit byte parity into 500 ps', 12,
        [('x', 8)], [('y', 1)], [(x, x.bit_count() % 2) for x in range(256)],
        'Run the starter once. Every byte gives the correct parity, yet the last bit may arrive late. '
        'The checker synthesizes your source with Icarus, reads the resulting BLIF gate netlist and '
        'follows the longest path. It measures logic depth. The times use our teaching model.\n\n'
        'In a four-bit example `(a ^ b) ^ (c ^ d)` keeps two gates busy at once. Parentheses can '
        'change which gates run in parallel without changing the truth table.',
        'Set `y` to 1 for an odd number of ones in `x`. Meet a 500 ps period between two external '
        'registers. Use continuous assignments, wires and two-input XORs only. Each gate and its wire '
        'take 110 ps, with 90 ps launch and 70 ps setup. How many levels can you afford?\n\n'
        'Use explicit pairs such as `x[0] ^ x[1]`. The reduction `^x` can synthesize to a single '
        'eight-input gate, which this model cannot price. Try signals checks values only. Run & check '
        'also measures the circuit.',
        ['Start with four independent pairs. How many values are left to combine?',
         'Combine two pair results to get the parity of four bits. Do the same for the other four. '
         'One more XOR joins the two halves.'],
        'The seven-gate chain needs 930 ps. A balanced tree still uses seven XORs, but its longest '
        'path has three levels. At 490 ps that leaves 10 ps setup slack. This estimate says nothing '
        'about a particular chip until its cells and routing have been timed.',
        """
        wire l0 = x[0] ^ x[1];
        wire l1 = x[2] ^ x[3];
        wire r0 = x[4] ^ x[5];
        wire r1 = x[6] ^ x[7];
        assign y = (l0 ^ l1) ^ (r0 ^ r1);
        """, starter="assign y = x[0] ^ x[1] ^ x[2] ^ x[3] ^ x[4] ^ x[5] ^ x[6] ^ x[7];",
        requires='step-s107-5', before='step-s107-6', synthesis='xor-blif-v1')


def _execute_rows():
    yield 0x027f, 1, 1, 1, 0, 0, 0  # decrement to zero is still a write
    yield 0x1040, 0, 5, 0, 0, 0, 0  # ADD into r0 is discarded
    yield 0x423d, 1, 0, 0, 0, 1, 0  # branch on nonzero r1
    yield 0x5000, 0, 0, 0, 0, 0, 1
    rng = Random(109)
    for op, d, s in product((0, 1, 4, 5), range(8), range(8)):
        for imm in (-32, -1, 0, 1, 31, rng.randrange(-32, 32)):
            inst = op << 12 | d << 9 | s << 6 | (imm % 64)
            # Both read ports see the same register file, including r0.
            regs = [0] + [rng.getrandbits(32) for _ in range(7)]
            if imm == 0:
                regs[d] = 0
            a, b = regs[d], regs[s]
            write = op in (0, 1) and d != 0
            result = (b + (a if op else imm)) % 2**32 if write else 0
            yield inst, a, b, int(write), result, int(op == 4 and a != 0), int(op == 5)


def _control_rows():
    # Include both directions, wrapping, a halt followed by hostile inputs,
    # a mid-run reset and a fresh branch at byte address zero.
    script = [(1, 0, 1, 1), (0, 0, 1, 0), (0, 1, 0, 1), (0, 4, -2, 1),
              (0, 4, -2, 0), (0, 4, -32, 1), (0, 4, 31, 1), (0, 5, 4, 0),
              (0, 4, 20, 1), (0, 0, -1, 1), (1, 5, -2, 1), (0, 4, -3, 1)]
    for value in range(-32, 32):
        script += [(0, 4, value, 0), (0, 4, value, 1), (0, 1, value, 1)]
    script += [(0, 5, -3, 1), (0, 1, 31, 0), (1, 4, -2, 1), (0, 0, 0, 0)]
    pc = stopped = 0
    for rst, op, imm, nonzero in script:
        if rst:
            pc = stopped = 0
        elif not stopped:
            if op == 5:
                stopped = 1
            else:
                pc = (pc + 2 * (1 + (imm if op == 4 and nonzero else 0))) % 65536
        yield rst, op, imm % 64, nonzero, pc, stopped


def _processor():
    yield _task('S109.4', 'execute', 'Decide what the instruction changes', 12,
        [('inst', 16), ('old_d', 32), ('old_s', 32)],
        [('write', 1), ('value', 32), ('take', 1), ('stop', 1)], _execute_rows(),
        'Split the processor into decisions and storage. Imagine pausing just before an edge. The two '
        'register reads are already available. For an ADD, choose the value to write. For a branch, '
        'use a read to decide whether to jump. You can test all these decisions without a clock.',
        'Decode `inst` into op, d, s and signed immediate, with widths 4, 3, 3 and 6 from high to low. '
        '`old_d` and `old_s` already contain r[d] and r[s]. These are the only operations.\n\n'
        '- Op 0 writes old_s plus the signed immediate. Op 1 writes old_d plus old_s. '
        'Discard writes to d=0. Set `write` only on a real write. Set `value` to the low 32 bits of '
        'the result or zero if there is no write.\n'
        '- Assert `take` only for op 4 with old_d nonzero. Assert `stop` only for op 5.\n\n'
        'Predict all four outputs for `0x027f 1 1`. Does a zero result mean no write?',
        ['Check opcode bits 15–12 and d in bits 11–9. The register operands are supplied. '
         'There is no array to update.',
         'Treat ADDI with d=0 like a branch that is not taken. All outputs are zero. '
         'For a real ADDI, extend bit 5 before adding.'],
        'The decrement writes zero. Keeping write enable separate from the result lets a zero '
        'replace a nonzero register value. Attach these decisions to registers in the next circuit.',
        """
        wire [3:0] op = inst[15:12];
        wire [31:0] imm = {{26{inst[5]}}, inst[5:0]};
        assign write = (op == 0 || op == 1) && inst[11:9] != 0;
        assign value = write ? old_s + (op == 0 ? imm : old_d) : 0;
        assign take = op == 4 && old_d != 0;
        assign stop = op == 5;
        """, requires='step-s109-5', before='step-s109-6')

    yield _task('S109.6', 'control', 'Own the program counter', 10,
        [('rst', 1), ('op', 4), ('imm', 6), ('nonzero', 1)],
        [('pc', 16), ('halted', 1)], _control_rows(),
        'Rebuild the control part from its ports before starting the processor from scratch. '
        'A read port supplies `nonzero`, meaning r[d] is nonzero. An instruction can update the '
        'program counter (PC) without writing any register. HALT freezes both.',
        'Use rising edges. A synchronous reset clears both outputs and wins over HALT. Otherwise '
        'execute one decoded instruction unless already halted.\n\n'
        '- Ops 0 and 1 advance the byte PC by two.\n'
        '- Op 4 advances by two, then adds twice the signed six-bit `imm` if `nonzero` is high. '
        'Keep the low 16 bits.\n'
        '- Op 5 sets `halted` and leaves the PC unchanged until reset.\n\n'
        'Try two advances, a taken branch with `imm=62` (−2), then HALT. Which PC stays on screen?',
        ['Starting at zero, two advances reach byte 4. The branch starts its calculation at byte 6.',
         'Use one clocked block. After the reset case guard every update with `!halted`. '
         'On a branch, sign-extend the offset before shifting left.'],
        'The PC visits 2, 4, 2, 2. In the full processor, take `op` and `imm` from the instruction '
        'and compute `nonzero` from the register file. Freeze writes under the same halt condition.',
        """
        wire [15:0] delta = {{10{imm[5]}}, imm};
        always_ff @(posedge clk) begin
            if (rst) begin
                pc <= 0;
                halted <= 0;
            end else if (!halted) begin
                if (op == 5) halted <= 1;
                else if (op == 4 && nonzero) pc <= pc + 16'd2 + (delta << 1);
                else pc <= pc + 16'd2;
            end
        end
        """, seq=True, requires='step-s109-6', before='build-s109')


def _testbench():
    # The sample button supplies replies for one possible stimulus sequence.
    # On submission each live device responds to the learner's own sequence.
    from sv_counter_lab import reference_trace
    return _task('S111.6', 'testbench', 'Write the testbench that exposes the fault', 26,
        [('rst', 1), ('reply', 2)], [('valid', 1), ('prior', 2), ('taken', 1), ('alarm', 1)],
        reference_trace(),
        'Now you control both the requests and the verdict. Your module `dut` is a testbench. '
        'The lab supplies a clock, reset and a device that responds to your requests. It will run '
        'your testbench on two correct devices and ten deliberately faulty ones. The same tests '
        'must accept both good devices and expose every fault.\n\n'
        'If you present `valid=1, prior=3, taken=1` just after edge 4, inspect `reply` at edge 5. '
        'A correct reply is 3. For a reply of 0, raise `alarm` just after edge 5, even if you are '
        'launching another trial on that edge.',
        'Write your own stimulus generator and checker. Drive all four outputs from rising edges '
        'and hold them between edges. Synchronous reset clears them all. Each run has one reset '
        'edge and 16 more rising edges.\n\n'
        '- Send every combination of two-bit `prior` and one-bit `taken` with `valid=1` in any order. '
        'Include two consecutive requests and an idle gap between requests. Leave the final edge idle '
        'to finish checking.\n'
        '- A request expects prior plus one if taken, minus one otherwise, clamped to 0 through 3. '
        'Set `alarm` high exactly on an edge receiving an incorrect reply to the preceding request. '
        'Drive it low otherwise. Ignore arbitrary replies to idle edges. Continue testing after a fault.\n\n'
        'Try signals lets you inject your own `rst reply` pairs. Run & check connects the devices '
        'and checks your coverage and every verdict.',
        ['First get a complete sweep on a correct device. One plan sends four requests, pauses for '
         'one edge and sends four more. Count elapsed edges separately from sent requests.',
         'In a rising-edge block, the old `valid`, `prior` and `taken` already describe the trial '
         'whose reply is ready to check. Use nonblocking assignments to send the next request.'],
        'You supplied the stimulus, a reference model and the comparison. The lab checked eight '
        'different wrong transitions, a fault on consecutive requests and a fault after a gap. '
        'These runs establish detection of those faults. Untried histories may expose others.',
        """
        logic [3:0] tick;
        logic [2:0] trial;
        wire issue = tick < 9 && tick != 4;
        wire [1:0] expected = taken ? (prior == 3 ? 2'd3 : prior + 2'd1)
                                    : (prior == 0 ? 2'd0 : prior - 2'd1);
        always_ff @(posedge clk) begin
            if (rst) begin
                tick <= 0;
                trial <= 0;
                valid <= 0;
                prior <= 0;
                taken <= 0;
                alarm <= 0;
            end else begin
                alarm <= valid && reply != expected;
                valid <= issue;
                {prior, taken} <= trial;
                if (issue) trial <= trial + 1;
                tick <= tick + 1;
            end
        end
        """, seq=True, requires='build-s111', after='build-s111', fixture='counter-v1')


def tasks(catalogue):
    yield from _timing()
    yield from _processor()
    yield _testbench()
