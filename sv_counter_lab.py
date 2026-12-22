"""S111 live devices. Grade the requests actually sent, in any order.

The public rows are a demonstration trace for Try signals. The grader connects
an independently implemented device to the submitted driver inside Icarus.
Only the clock, reset and reply are visible at the learner's module boundary.
"""
from pathlib import Path
import secrets
import tempfile


_CYCLES = 17  # reset, then 16 edges including the final drain
_DEVICES = 12
_CORRECT = (0, 1, 0, 2, 1, 3, 2, 3)


def _reply(device, request, adjacent, started):
    if request is None:
        return 3 if device == 11 else 0
    wrong = (device == request + 1 or (device == 9 and adjacent)
             or (device == 10 and started and not adjacent))
    return _CORRECT[request] ^ (1 + device % 2 if wrong else 0)


def reference_trace():
    """A four-pause-four sweep, independent of any submitted source."""
    for device in range(_DEVICES):
        yield 1, 0, 0, 0, 0, 0
        trial = 0
        previous = None
        adjacent = started = False
        for tick in range(_CYCLES - 1):
            valid = tick < 9 and tick != 4
            reply = _reply(device, previous, adjacent, started)
            alarm = previous is not None and reply != _CORRECT[previous]
            yield 0, reply, int(valid), *divmod(trial, 2), int(alarm)
            adjacent = previous is not None
            started |= adjacent
            previous = trial if valid else None
            trial = (trial + valid) % 8


def _fixture(name):
    # The response settles between rising edges. Capture what was delivered
    # on the sampling edge so a learner can see it alongside their verdict.
    return f"""
module {name}(input wire clk, rst, input wire [3:0] model,
        output wire valid, output wire [1:0] prior, output wire taken,
        output wire alarm, output logic [1:0] sampled);
    logic previous_valid, started;
    wire [2:0] trial = {{prior, taken}};
    wire [1:0] correct = taken ? (prior == 3 ? 3 : prior + 1) : (prior == 0 ? 0 : prior - 1);
    wire corrupt = (model == trial + 1) || (model == 9 && previous_valid)
                || (model == 10 && started && !previous_valid);
    wire [1:0] mask = corrupt ? (model[0] ? 2 : 1) : 0;
    wire [1:0] reply = rst ? 0 : valid ? correct ^ mask : (model == 11 ? 3 : 0);
    dut test(.clk(clk), .rst(rst), .reply(reply),
             .valid(valid), .prior(prior), .taken(taken), .alarm(alarm));
    always @(posedge clk) begin
        sampled <= reply;
        previous_valid <= !rst && valid;
        started <= !rst && (started || valid);
    end
endmodule
"""


def _coverage(sent):
    if sent[-1] is not None:
        return 'Leave the last edge idle to sample the final reply.'
    tried = [i for i, request in enumerate(sent) if request is not None]
    for slot in range(8):
        if slot not in sent:
            return f'Send the missing request with prior={slot // 2} and taken={slot % 2}.'
    distances = [b-a for a, b in zip(tried, tried[1:])]
    if 1 not in distances:
        return 'Send at least two requests on consecutive edges.'
    if max(distances) == 1:
        return 'Insert an idle edge between two requests. A pause only at the end cannot exercise a restart.'


def assess(tools, source, task, report):
    import hdl_runner as h
    inputs = [('rst', 1), ('model', 4)]
    outputs = [*task['outputs'], ('sampled', 2)]
    stimuli = [(int(i == 0), m) for m in range(_DEVICES) for i in range(_CYCLES)]
    shell = 'fixture_' + secrets.token_hex(8)
    with tempfile.TemporaryDirectory(prefix='mastery-counter-') as tmp:
        samples = h._simulate(tools, Path(tmp), source + '\n' + _fixture(shell), inputs,
                              outputs, True, True, stimuli, report, subject=shell)
    if not samples:
        return report
    rows, pins = [], []
    coverage_errors = {}
    for (rst, device), bits in zip(stimuli, samples):
        if rst:
            sent = []
        before, after = bits[:7], bits[7:]
        # Strip the instrument's two-bit reply register from both pin samples.
        pins.append(before[:-2] + after[:-2])
        previous = sent[-1] if sent else None
        adjacent = len(sent) > 1 and sent[-2] is not None
        started = any(t is not None for t in sent[:-1])
        reply = 0 if rst else _reply(device, previous, adjacent, started)
        mismatch = previous is not None and reply != _CORRECT[previous]
        valid, prior, taken, _, sampled = h._decode(after, outputs)
        # Keep a failing trace for an undriven or unknown output. Generated
        # traffic is free except at reset. The verdict is checked on every edge.
        drive = [0 if rst or type(x) is not int else x for x in (valid, prior, taken)]
        rows.append((rst, reply, *drive, int(mismatch)))
        sent.append(2*drive[1] + drive[2] if drive[0] else None)
        if sampled != reply:
            coverage_errors[device] = 'Keep requests stable between edges. The device sampled a different request.'
        if len(sent) == _CYCLES:
            reason = _coverage(sent)
            if reason:
                coverage_errors.setdefault(device, reason)
    h._summarize(task['inputs'], task['outputs'], True, True, rows, pins, report, True)
    if report['ok'] and coverage_errors:
        device, reason = next(iter(coverage_errors.items()))
        report.update(ok=False, passed=len(rows)-len(coverage_errors))
        report['results'] = [dict(ok=False, label='Check your stimulus', reason=reason,
                                  input='', expected='All eight trials, adjacent requests, a gap and a drain',
                                  actual='The sequence missed part of the test plan')]
        window = slice(device * _CYCLES, (device + 1) * _CYCLES)
        h._summarize(task['inputs'], task['outputs'], True, False, rows[window],
                     [b[5:] for b in pins[window]], report, False)
    elif not report['ok']:
        first = next(row for row in report['trace']['rows'] if not row['ok'])
        mode, local = divmod(first['index'] - 1, _CYCLES)
        device = 'Correct device' if mode in (0, 11) else 'Faulty device'
        failed = report['results'][-1]
        failed['label'] = f'{device} · edge {local + 1} · {failed["label"]}'
        if first['phase'] == 'after' and first['actual'][:3] == first['expected'][:3]:
            failed['reason'] = ('Check the preceding request against this reply. A mismatch needs '
                                'an alarm on this edge only. Reset and unsolicited replies need zero.')
    else:
        report['measurement'] = ('12 devices · accepted both correct devices and detected all 10 faults. '
                                 'All eight requests, adjacent trials and a gap were exercised on every device.')
    return report
