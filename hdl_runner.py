"""Simulate a learner's SystemVerilog against trusted, unsigned port vectors.

Only inputs enter the simulator. Python compares every sampled output against
the answer key, including X/Z states. Keep both stages isolated even locally.
"""
from pathlib import Path
import os
import re
import secrets
import shutil
import signal
import subprocess
import tempfile

import grader
import isolation


_SETUP = ('Install Icarus Verilog (iverilog and vvp). On Debian or Ubuntu run '
          './tools/install-iverilog in the project folder, then retry.')
_SANDBOX = 'Cannot start the isolated simulator. Check Bubblewrap, prlimit and user namespaces.'
_MAX_ROWS = 4096


def _toolchain():
    # Resolve only on the server. Neither a task nor a request can pick a binary.
    local = Path.home() / '.local/opt/systems-mastery/iverilog/usr/bin/iverilog'
    system = shutil.which('iverilog')
    for compiler in ([Path(system).resolve()] if system else []) + [local]:
        simulator = compiler.with_name('vvp')
        if not all(p.is_file() and os.access(p, os.X_OK) for p in (compiler, simulator)):
            continue
        prefix = compiler.parent.parent
        for ivl in (prefix/'lib/ivl', prefix/'lib64/ivl', *prefix.glob('lib/*/ivl')):
            if (all(os.access(ivl/f, os.X_OK) for f in ('ivl', 'ivlpp'))
                    and all((ivl/f).is_file() for f in ('vvp.conf', 'vvp.tgt', 'system.vpi'))):
                return compiler, simulator, ivl


def available():
    return bool(_toolchain() and all(os.access(p, os.X_OK) for p in isolation._TOOLCHAIN[:2]))


def validate(inputs, outputs, seq, rows):
    """Validate the trusted port schema and every unsigned reference vector."""
    ports = [*inputs, *outputs]
    if not outputs or len(ports) > 32 or not 1 <= len(rows) <= _MAX_ROWS:
        raise ValueError('Expected outputs, at most 32 ports and 1–4096 vectors.')
    names = {'clk'} if seq else set()
    for name, width in ports:
        if (not re.fullmatch(r'[a-zA-Z_][a-zA-Z0-9_]*', name) or name in names
                or type(width) is not int or not 1 <= width <= 32):
            raise ValueError('Use unique SystemVerilog port names with widths of 1–32 bits.')
        names.add(name)
    for row in rows:
        if len(row) != len(ports) or any(
                not isinstance(x, int) or not 0 <= x < (1 << width)
                for x, (_, width) in zip(row, ports)):
            raise ValueError('Each vector needs one unsigned value fitting each port.')


def _custom(stdin, inputs):
    lines = [line.split() for line in stdin.splitlines() if line.strip()]
    if len(lines) > _MAX_ROWS:
        raise ValueError
    rows = []
    for line in lines:
        if len(line) != len(inputs):
            raise ValueError
        row = []
        for v, (_, width) in zip(line, inputs):
            n = int(v, 0 if v.lower().startswith(('0x', '0b')) else 10)
            if not 0 <= n < (1 << width):
                raise ValueError
            row.append(n)
        rows.append(row)
    return rows


def _source_error(source):
    try:
        if not isinstance(source, str) or not source.strip():
            return 'Write a module named dut before running the simulation.'
        if len(source.encode()) > grader._MAX_SOURCE or '\x00' in source:
            return 'Use a SystemVerilog text file up to 128 KiB without embedded zero bytes.'
    except UnicodeError:
        return 'The source must be valid UTF-8.'
    # Restrict the exercise to design code. The generated bench owns files,
    # simulator control and printing. Comments may mention these freely.
    for token in re.findall(r'//[^\r\n]*|/\*.*?\*/|["\\`]|\$\w*', source, re.S):
        if token.startswith('/') or token in ('$bits', '$signed', '$unsigned', '$clog2'):
            continue
        return (f'Leave {token} to the testbench. Use plain RTL without directives, '
                'quoted strings, escaped names or system tasks.')
    return ''


def _connections(ports, bus):
    offset = sum(width for _, width in ports)
    for name, width in ports:
        offset -= width
        yield f'.{name}({bus}[{offset} +: {width}])'


def _bench(top, inputs, outputs, seq, hold, n, subject='dut'):
    # One row per observation, in port order from the high bit down.
    ports = [*_connections(inputs, 'drive'), *_connections(outputs, 'sense')]
    if seq:
        ports.append('.clk(clock)')
    hi = max(1, sum(w for _, w in inputs)) - 1
    ho = sum(w for _, w in outputs) - 1
    return f'''module {top};
    reg [{hi}:0] vectors[0:{n-1}];
    reg [{hi}:0] drive;
    wire [{ho}:0] sense;
    reg [{ho}:0] before_edge;
    reg clock;
    integer i, fd;
    {subject} design_under_test({', '.join(ports)});
    initial begin
        $readmemb("/inputs", vectors);
        fd = $fopen("/samples", "w");
        if (!fd) $fatal(1, "Cannot record samples");
        clock = 0;
        for (i=0; i<{n}; i=i+1) begin
            drive = vectors[i];
            {'#4; before_edge = sense; #1; clock = 1;' if seq else ''}
            #1;
            $fdisplay(fd, "%b", {'{before_edge, sense}' if hold else 'sense'});
            {'#4; clock = 0; #1;' if seq else ''}
        end
        $fclose(fd);
        $finish(0);
    end
endmodule
'''


def _stage(tools, work, top, compile_stage, *, blif=False):
    compiler, simulator, ivl = tools
    command = isolation.base() + ['--ro-bind', str(ivl), '/ivl']
    if blif:
        tool, files, output = compiler, ('solution.sv',), 'circuit'
        args = ['-B', '/ivl', '-g2012', '-S', '-t', 'blif', '-s', top,
                '-o', '/circuit', '/solution.sv']
    elif compile_stage:
        tool, files, output = compiler, ('solution.sv', 'bench.sv'), 'circuit'
        args = ['-B', '/ivl', '-g2012', '-Wall', '-s', top, '-o', '/circuit',
                '/solution.sv', '/bench.sv']
    else:
        tool, files, output = simulator, ('circuit', 'inputs'), 'samples'
        args = ['-M', '/ivl', '-n', '/circuit']
    for name in files:
        command += ['--ro-bind', str(work/name), '/'+name]
    # Bind just one output file per invocation. The compiler cannot change the
    # inputs or samples and the simulator cannot change the executable.
    (work/output).touch()
    command += ['--ro-bind', str(tool), '/tool', '--bind', str(work/output), '/'+output]
    limits = isolation.bounded('3:4', 384, 16) if compile_stage else isolation.bounded('2:3', 192, 0)
    # A 4096-row trace can exceed the standard 64 KiB console limit.
    limits = [f'--fsize={9*grader._MIB}' if x.startswith('--fsize=') else x for x in limits]
    return grader._run(command + limits + ['/tool', *args], '', 6 if compile_stage else 4)


def _simulate(tools, work, source, inputs, outputs, seq, hold, rows, report, subject='dut'):
    top = 'bench_' + secrets.token_hex(8)
    (work/'solution.sv').write_text(source + '\n', encoding='utf8')
    (work/'bench.sv').write_text(_bench(top, inputs, outputs, seq, hold, len(rows), subject))
    with (work/'inputs').open('w') as f:
        for row in rows:
            bits = ''.join(f'{int(x):0{w}b}' for x, (_, w) in zip(row, inputs))
            f.write((bits or '0') + '\n')
    for compiling in (True, False):
        status, out, err = _stage(tools, work, top, compiling)
        diag = grader._text(err + out, grader._DIAGNOSTICS).replace(top, 'bench')
        if compiling and status == 0:
            # Icarus 12 expands constant selects in always_comb sensitivity
            # lists. This message about an internal optimization alarms beginners.
            diag = '\n'.join(s for s in diag.splitlines()
                             if 'sorry: constant selects in always_* processes' not in s)
        if diag:
            report['diagnostics'] = diag
        if status and (err.startswith((b'bwrap:', b'prlimit:')) or b'loading shared libraries' in err):
            report.update(unavailable=True, error=_SANDBOX if b'loading shared' not in err else _SETUP)
            return
        sig = -status if status and status < 0 else (status or 0) - 128
        if status is None or sig in (signal.SIGKILL, signal.SIGXCPU):
            report['error'] = ('Compilation timed out. Check generation bounds.' if compiling else
                               'Simulation timed out. Check for loops and combinational feedback.')
            return
        if status:
            report['error'] = ('Compilation failed. Read the first diagnostic for solution.sv.'
                               if compiling else 'Simulation stopped before all outputs were sampled.')
            return
        if not compiling and re.search(r'^(ERROR|FATAL):', diag, re.M):
            report['error'] = 'Simulation reported an error. Check the first failing assertion.'
            return
        if compiling and re.search(r'Port .* expects \d+ bits?, got', diag):
            report['error'] = 'Match the width of every input and output in the starter module.'
            return
    samples = (work/'samples').read_text(encoding='ascii', errors='replace').splitlines()
    width = sum(w for _, w in outputs) * (2 if hold else 1)
    if len(samples) != len(rows) or any(
            len(bits) != width or not re.fullmatch('[01xz]+', bits) for bits in samples):
        report['error'] = 'Incomplete simulation. Keep the ports and let the testbench drive the circuit.'
        return
    return samples


def _decode(bits, outputs):
    values = []
    for _, width in outputs:
        part, bits = bits[:width], bits[width:]
        values.append(part if 'x' in part or 'z' in part else int(part, 2))
    return values


def _show(ports, values):
    return '  '.join(f'{name}={x}' for (name, _), x in zip(ports, values))


def _summarize(inputs, outputs, seq, hold, rows, samples, report, compare):
    trace = []
    first = None
    for i, (row, bits) in enumerate(zip(rows, samples), 1):
        data = list(map(int, row[:len(inputs)]))
        expected = list(map(int, row[len(inputs):])) if compare else []
        phase = 'after' if seq else 'settled'
        if hold:
            mid = len(bits) // 2
            before, bits = bits[:mid], bits[mid:]
            if i > 1:
                previous = list(map(int, rows[i-2][len(inputs):]))
                # A wire from D to Q can pass every post-edge check. A register
                # must still hold the preceding sample just before the edge.
                if _decode(before, outputs) != previous:
                    phase, bits, expected = 'before', before, previous
        actual = _decode(bits, outputs)
        ok = actual == expected if compare else None
        if ok is False and first is None:
            first = i
        trace.append(dict(index=i, phase=phase, inputs=data, expected=expected, actual=actual, ok=ok))
    # Show the lead-up to the first divergence, even for long traces. Count all
    # checks but keep saved attempts small enough to browse on a phone.
    start = max(0, min(len(trace) - 32, (first or 1) - 9))
    report['trace'] = dict(seq=seq, inputs=list(map(list, inputs)), outputs=list(map(list, outputs)),
                           rows=trace[start:start+32])
    if not compare:
        report['output'] = '\n'.join(_show(outputs, r['actual']) for r in trace[:128])
        if len(trace) > 128:
            report['output'] += '\n… [showing first 128 samples]'
        return
    report.update(ok=first is None, passed=sum(r['ok'] for r in trace))
    # Existing feedback uses results[-1] as the first failing case.
    end = first or len(trace)
    for r in trace[max(0, end-12):end]:
        label = ('Cycle ' if seq else 'Vector ') + str(r['index'])
        reason = ''
        if not r['ok']:
            name, value = next((p[0], x) for p, x, y in zip(outputs, r['actual'], r['expected']) if x != y)
            if r['phase'] == 'before':
                label += ' · before the edge'
                reason = f'{name} changed too early. Hold the previous value until the rising edge.'
            elif isinstance(value, str):
                reason = f'{name} has unknown (x) or undriven (z) bits. Check reset and every branch.'
            else:
                reason = f'Compare {name} ' + ('after the rising edge.' if seq else 'for this input.')
        report['results'].append(dict(label=label,
              input=_show(inputs, r['inputs']), actual=_show(outputs, r['actual']),
              expected=_show(outputs, r['expected']), ok=r['ok'], reason=reason))


def _parameter_checks(task):
    """Extra elaborations of combinational helpers, frozen with the exercise."""
    checks = task.get('parameterChecks', [])
    if not isinstance(checks, list) or len(checks) > 6:
        raise ValueError
    for check in checks:
        name, width = check['module'], check['width']
        if (not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', name) or
                type(width) is not int or not 1 <= width <= 32):
            raise ValueError
        inputs, outputs, rows = check['inputs'], check['outputs'], check['rows']
        validate(inputs, outputs, False, rows)
        yield f'{name} #(.W({width}))', inputs, outputs, rows


def _check_helper(tools, source, subject, inputs, outputs, rows):
    """Return the failing instance's trace and count, or None on success."""
    report = dict(error='', diagnostics='', ok=False, total=len(rows), passed=0, results=[])
    with tempfile.TemporaryDirectory(prefix='mastery-sv-') as tmp:
        samples = _simulate(tools, Path(tmp), source, inputs, outputs, False, False,
                            rows, report, subject)
    if not samples:
        if report.get('unavailable'):
            return report
        if report['error'].startswith(('Compilation failed', 'Match the width')):
            def ports(pins):
                return ', '.join(f'{name}[{w-1}:0]' if w > 1 else name for name, w in pins)
            report['error'] = (f'dut passed. Define the helper {subject} with inputs '
                               f'{ports(inputs)} and outputs {ports(outputs)}.')
        else:
            report['error'] = f'Check {subject}. ' + report['error']
        return report
    _summarize(inputs, outputs, False, False, rows, samples, report, True)
    if not report['ok']:
        failed = report['results'][-1]
        failed['label'] = f'{subject} · ' + failed['label']
        failed['reason'] = f'dut passed. Check {subject} separately. ' + failed['reason']
        return report


def assess(task, source, stdin=None):
    """Grade all authored vectors or simulate custom rows without earning credit."""
    compare = stdin is None
    report = dict(error='', diagnostics='')
    if compare:
        report.update(ok=False, total=0, passed=0, results=[])
    else:
        report['output'] = ''
    try:
        inputs, outputs, rows = task['inputs'], task['outputs'], task['rows']
        seq = bool(task.get('seq'))
        hold = compare and seq and bool(task.get('hold'))
        validate(inputs, outputs, seq, rows)
        checks = list(_parameter_checks(task)) if compare else []
    except (KeyError, TypeError, ValueError):
        return dict(report, error='Check the configured SystemVerilog ports and unsigned test vectors.',
                    unavailable=True)
    if compare:
        report['total'] = len(rows)
    elif not isinstance(stdin, str):
        return dict(report, error='Use plain text for input vectors.')
    elif stdin.strip():
        try:
            rows = _custom(stdin, inputs)
        except ValueError:
            names = ' '.join(name for name, _ in inputs)
            return dict(report, error=f'Use one row per sample with unsigned values in order ({names}).')
    error = _source_error(source)
    if error:
        return dict(report, error=error)
    tools = _toolchain()
    if not tools:
        return dict(report, error=_SETUP, unavailable=True)
    if not grader._SLOT.acquire(timeout=.25):
        return dict(report, error='Another check is running. Try again when it finishes.', unavailable=True)
    try:
        if compare and task.get('fixture') == 'counter-v1':
            from sv_counter_lab import assess as counter_lab
            return counter_lab(tools, source, task, report)
        with tempfile.TemporaryDirectory(prefix='mastery-sv-') as tmp:
            samples = _simulate(tools, Path(tmp), source, inputs, outputs, seq, hold, rows, report)
            if samples:
                _summarize(inputs, outputs, seq, hold, rows, samples, report, compare)
        if not report.get('ok'):
            return report
        if task.get('synthesis') == 'xor-blif-v1':
            from sv_xor_lab import measure
            return measure(tools, source, report)
        for check in checks:
            failure = _check_helper(tools, source, *check)
            if failure:
                return failure
    except (OSError, subprocess.SubprocessError) as exc:
        report.update(error=_SANDBOX, unavailable=True, diagnostics=str(exc)[:grader._DIAGNOSTICS])
        if compare:
            report.update(ok=False, passed=0)
    finally:
        grader._SLOT.release()
    return report
