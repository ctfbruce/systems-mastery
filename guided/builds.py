"""Independent builds follow supported projects in the same editor.

These deliberately revisit a known contract. A fresh problem a week later
is a separate task and the only one eligible for transfer evidence.
"""
import re

from .c_briefs import BRIEFS


# Explicit ports, timing and behaviour, with no required internal architecture.
CIRCUITS = {
    'S101': ('One-bit addition', 6,
        'Build a combinational full adder. For each of the eight inputs, the unsigned '
        'two-bit value `{carry, sum}` must equal `a + b + cin`.'),
    'S102': ('Four ALU operations', 10,
        'Select the result with `op`. For 0, add the two unsigned four-bit inputs. '
        'Return the low four bits in `y` and bit 4 in `carry`. For 1, 2 and 3 return '
        'bitwise AND, bitwise XOR and a copy of `a` respectively. Clear carry in all three cases.'),
    'S103': ('A programmable dimmer', 10,
        'Clear `phase` on reset. Otherwise advance through 0, 1, 2, 3, 0 at successive edges. '
        'The LED is a live comparison. Light it exactly when the current phase is less than '
        'the unsigned duty setting, including during reset. Values 4–7 keep it on.'),
    'S104': ('A backpressure alarm', 12,
        'Report the number of consecutive rising edges with `valid` high and `ready` low. '
        'Saturate `age` at 3. Set `alarm` exactly when the new age is 3. Reset, idle '
        'or a successful transfer clears both outputs.'),
    'S105': ('Serial transmitter', 25,
        'While idle drive `tx=1` and `busy=0`. Accept `start` only on an idle edge and '
        'sample `data` then. Beginning on that edge, send one low start bit, eight saved '
        'bits least significant first, and a high stop bit, each lasting one clock. '
        'Assert `busy` for all ten periods. Ignore starts while busy, including the edge '
        'that returns to idle after stop. Reset aborts a frame and restores idle.'),
    'S106': ('A protocol monitor', 18,
        'Record any transfer (`valid` and `ready` sampled high) in `seen`. If a byte '
        'is offered but stalled, the very next edge must still show `valid` and the same '
        'byte, even if it is accepted then. Record any violation in `bad`. Both flags '
        'stick independently. Reset clears both and cancels any outstanding obligation.'),
    'S107': ('A width-independent component', 20,
        'Implement `increment` for any positive width `W`. Output the low W bits '
        'of unsigned `x+1` on `y` and the overflow on `carry`. Wire two instances in '
        '`dut`, one for `a` and one for `b`, driving their corresponding results and '
        'carries. The checker exercises the helper directly at widths 1, 3, 5, 6, 9 '
        'and 17. It checks behavior. Inspect the wiring yourself to confirm reuse.'),
    'S108': ('An elastic two-byte queue', 30,
        'On each edge, if `take` and the old queue is nonempty, remove the oldest '
        'byte. If `offer` and there is now space, append `data`. A simultaneous pop and '
        'push works even from full. An empty queue never bypasses a new byte to the output.\n\n'
        'Report both decisions on `popped` and `accepted`. Report the removed byte on '
        '`sent`, and the new length and oldest remaining byte on `count` and `front`. '
        'Use zero for absent bytes. Reset empties the queue and clears all outputs.'),
    'S109': ('An instruction-driven core', 40,
        'Execute one external `inst` per rising edge. Bits 15–12 are the opcode, 11–9 select '
        '`d`, 8–6 select `s` and 5–0 form a signed six-bit immediate. Keep eight 32-bit '
        'registers. Ignore writes to r0 and all unused instruction fields. Show r1 as '
        '`counter` and r2 as `total`. Reset clears every register, `pc` and `halted`.\n\n'
        'Advance the byte PC by 2 unless halted. Wrap arithmetic to the destination width.\n\n'
        '- Op 0 writes r[s] plus the signed immediate to r[d].\n'
        '- Op 1 writes r[d] plus r[s] to r[d].\n'
        '- Op 4 adds twice the signed immediate to the advanced PC if r[d] is nonzero.\n'
        '- Op 5 raises `halted` and freezes the current PC and registers until reset.\n\n'
        'Only these opcodes occur. No instruction memory is needed.'),
    'S110': ('A two-stage pipeline', 40,
        'Maintain eight 32-bit registers, with r0 always zero. On each unstalled edge '
        'retire any pending write, then accept a new operation only when `valid` is high, '
        '`kill` is low and `d` is nonzero. Its result is r[s] plus signed six-bit `imm` '
        'modulo 2³², using the value just retired on a dependency. Commit it to r[d] '
        'on the next unstalled edge. A kill applies only to new work.\n\n'
        'Report each retirement with `wrote`, `dst` and `result`. Otherwise drive all '
        'three low, including on stalls. A stall preserves pending work and registers '
        'and ignores incoming work. Reset clears registers, pending work and outputs.'),
    'S111': ('A predictor scoreboard', 30,
        'On each valid edge, set bit `{prior,taken}` of the eight-bit coverage mask `seen`. '
        'Raise `complete` as soon as every bit has been seen. Also predict a two-bit '
        'counter that advances by one if taken, retreats by one otherwise, saturating '
        'at 3 and 0. Compare that prediction with `reply` exactly one edge later even '
        'in an idle cycle. Ignore unsolicited replies. Latch `failed` on any mismatch. '
        'Reset clears all records and cancels pending checks.'),
}


def _c(key, catalogue):
    if key == 'C111':
        # The historical lecture bench tests decoding (C104). Require a real
        # link of two separately compiled objects to practise this chapter.
        base = catalogue['two-objects']
        commands = base['solution'].rsplit('EOF\n', 1)[1]
        setup = base['solution'][:-len(commands)]
        return dict(base, prelude=setup, solution=commands, starter='',
                    title='Compile a library and link its client',
                    prompt=('Write a Bash build script. The workspace already contains `tally.h`, '
                            '`tally.c` and `client.c`. The client reads two integers and prints '
                            'their difference using the library. Inspect the provided files below.\n\n'
                            'Compile each C source separately as C17 with GCC to create `tally.o` '
                            'and `client.o`. Link those objects into `seats`. Run it once with '
                            'standard input and print only its output. The grader will relink the objects '
                            'in reverse order and run another case.'))
    t = dict(catalogue['bench-'+key.lower()], **BRIEFS[key])
    t.update(starter='', title=t['title'].removesuffix(' · Bench'))
    if 'files' in t:
        t['files'] = {k:v for k,v in t['files'].items() if k != 'main'}
    if key == 'C117':
        from .mailbox_build import strengthen
        return strengthen(t)
    if key == 'C118':
        from .ring_build import strengthen
        return strengthen(t)
    if key == 'C123':
        from .pipeline_build import strengthen
        return strengthen(t)
    return t


def tasks(catalogue):
    for project in list(catalogue.values()):
        if project['origin'] != 'steps' or not project['project']:
            continue
        key = project['unit']
        if key.startswith('K'):
            continue
        if key.startswith('S'):
            title, minutes, prompt = CIRCUITS[key]
            # Preserve every public declaration (S107 has two), no body.
            headers = re.findall(r'^module\s+[^;]+;', project['starter'], re.M)
            if len(headers) != (2 if key == 'S107' else 1):
                raise ValueError('Check port declarations for '+key)
            starter = '\n\n'.join(h+'\n\nendmodule' for h in headers)+'\n'
            if project.get('seq'):
                prompt += '\n\nUse the rising edge of `clk`. Synchronous active-high `rst` has priority.'
            task = dict(project, title=title, minutes=minutes, prompt=prompt, starter=starter,
                        theory='Start from the ports. Decide which outputs need stored state, then check your design against the specification.')
        else:
            task = _c(key, catalogue)
            task.pop('lecture', None)
            task['theory'] = ('Build from a blank file. Check one ordinary case and one boundary '
                              'case before submitting. Hints and worked code mark this attempt as assisted.')
            if key == 'C101':
                task['theory'] = ('The checker acts as your caller. It supplies three numbers and uses '
                                  'the value you `return`. Give your function the exact name and '
                                  'parameter types below. Leave out `main` and printing.')
            elif key == 'C102':
                task['theory'] = ('An array parameter lets a function work with storage owned by its caller. '
                                  'Writing `starts[i]` changes the caller’s array. The `const` on '
                                  '`line` means you can read each byte but must leave it unchanged. '
                                  'Use `size_t` from `<stddef.h>` for sizes and indices. It is unsigned, '
                                  'so subtracting one from zero produces a very large value.')
            elif key == 'C103':
                task['theory'] = ('Each function has a separate job. First check the difference between '
                                  'passing a value and passing its address. Then search a bounded range, '
                                  'parse one number and combine those parts. Read the pointer examples '
                                  'in C103 below if the declarations are unfamiliar.')
            elif key == 'C114':
                task['theory'] = ('Imagine inserting 2, 7 and 12, then deleting 2. All three keys '
                                  'start their search at slot 2. How can you still find 12? '
                                  'Now update 12. Check that exactly one copy remains.')
            elif key == 'C123':
                task['theory'] = ('Practise the ledger on its own in the chapter check if needed. '
                                  'Here you write both worker loops too. Start by drawing who owns '
                                  'each event between reading it and recording its verdict.')
        task.pop('supported', None)
        task.update(id='build-'+key.lower(), version=1, type='Independent build',
                    unit=key, stepTopic=key, guided=False, project=False, build=True,
                    privateChecks=True, requires=[project['id']], difficulty=project['difficulty'])
        yield task
