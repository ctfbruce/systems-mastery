"""S107 synthesis check. Measure Icarus BLIF gates in a two-input XOR library.

For a second opinion save the reference as tree.sv and run
yosys -p 'read_verilog -sv tree.sv; hierarchy -top dut; proc; opt; stat; ltp'
Yosys 0.52 reports seven $xor cells and longest topological path length 3.
No external optimizer or timing data is needed for this teaching model.
"""
from pathlib import Path
import tempfile

import grader


def _network(text):
    """Read the small combinational subset emitted by the Icarus BLIF target."""
    nodes = {}
    table = None
    for line in text.splitlines():
        words = line.partition('#')[0].split()
        if not words:
            continue
        if words[0] == '.names':
            if len(words) not in (3, 4) or words[-1] in nodes or len(nodes) >= 256:
                raise ValueError
            table = []
            nodes[words[-1]] = words[1:-1], table
        elif words[0] in ('.model', '.inputs', '.outputs', '.end'):
            table = None
        elif words[0].startswith('.') or table is None or len(table) >= 2:
            raise ValueError
        else:
            table.append(' '.join(words))
    return nodes


def path_depth(text):
    # Every signal is a linear combination over XOR. A one-hot bit mask for
    # each input lets us check the resulting function as well as its depth.
    nodes = _network(text)
    values = {f'x[{n}]': (1 << n, 0) for n in range(8)}
    gates = 0
    while nodes:
        ready = [k for k, (pins, _) in nodes.items() if all(x in values for x in pins)]
        if not ready:
            raise ValueError  # cycle or undriven
        for k in ready:
            pins, table = nodes.pop(k)
            if k in values:
                raise ValueError
            mask, depth = values[pins[0]]
            if len(pins) == 2 and sorted(table) == ['01 1', '10 1']:
                other, level = values[pins[1]]
                mask ^= other
                depth = max(depth, level) + 1
                gates += 1
            elif len(pins) != 1 or table != ['1 1']:
                raise ValueError
            values[k] = mask, depth
    if 'y' not in values or values['y'][0] != 255:
        raise ValueError
    return gates, values['y'][1]


def _reject(report, reason, actual):
    report.update(ok=False, total=report['total'] + 1)
    report['results'].append(dict(ok=False, label='Synthesis · all 256 byte values passed',
                                  input='', reason=reason, actual=actual,
                                  expected='Two-input XOR network · at most 500 ps'))
    return report


def measure(tools, source, report):
    """Called only after simulation, inside the grader's concurrency limit."""
    import hdl_runner as h
    if not all((tools[2]/file).is_file() for file in ('blif-s.conf', 'blif.tgt')):
        report.update(unavailable=True, ok=False,
                      error='This lab needs the Icarus BLIF target. Install the full iverilog package.')
        return report
    with tempfile.TemporaryDirectory(prefix='mastery-xor-') as tmp:
        work = Path(tmp)
        (work/'solution.sv').write_text(source, encoding='utf8')
        status, out, err = h._stage(tools, work, 'dut', True, blif=True)
        if status and err.startswith((b'bwrap:', b'prlimit:')):
            report.update(ok=False, unavailable=True, error=h._SANDBOX)
            return report
        if status != 0:
            report['diagnostics'] = grader._text(err + out, grader._DIAGNOSTICS)
            return _reject(report, 'Use only wires and continuous two-input XOR assignments.',
                           'Synthesis timed out' if status is None else 'Synthesis failed')
        netlist = work/'circuit'
        try:
            if netlist.stat().st_size > 65536:
                raise ValueError
            gates, depth = path_depth(netlist.read_text(encoding='ascii'))
        except ValueError:
            return _reject(report, 'Write each pair explicitly, such as `x[0] ^ x[1]`. A wide reduction '
                           'or a lookup table has no defined delay in this library.',
                           'Could not express the netlist as wires and two-input XOR gates.')
    minimum = 90 + depth * 110 + 70
    report['measurement'] = (f'Icarus BLIF · {gates} XOR gates · longest path {depth} levels · '
                             f'{minimum} ps minimum period · {500 - minimum:+d} ps setup slack (model)')
    if minimum > 500:
        return _reject(report, 'The last arriving input sets the delay. Combine independent pairs '
                       'in parallel before joining the halves.', f'{depth} levels · {minimum} ps')
    return report
