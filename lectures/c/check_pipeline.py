"""Check a trusted local C123 executable. Runs with your account's permissions."""

import argparse
from itertools import zip_longest
from pathlib import Path
from random import Random
import struct
import subprocess
from tempfile import TemporaryFile

WIRE = struct.Struct('<IHBH')


def feeds(seed):
    yield 'empty', b''
    yield 'one event', WIRE.pack(10, 7, 1, 65535)
    # An invalid event or repeated sequence number must still produce a row.
    cases = [
        (10, 7, 1, 65535), (11, 7, 1, 1), (12, 64, 2, 1),
        (11, 7, 2, 65535), (14, 7, 2, 1), (0xffffffff, 63, 2, 0),
        (2, 63, 1, 513), (2, 63, 0, 3), (2, 63, 255, 4),
        (3, 63, 2, 512), (4, 0xffff, 1, 0),
    ]
    block = b''.join(WIRE.pack(*event) for event in cases)
    for tail in range(9):
        yield f'boundary events + {tail} trailing bytes', block + block[:tail]
    rng = Random(seed)
    yield f'replay seed {seed}', b''.join(
        WIRE.pack(rng.randrange(17), rng.randrange(66), rng.choice((1, 2, 1, 2, 4)),
                  rng.randrange(65536)) for _ in range(4096)
    )


def transcript(data):
    balances = [0] * 64
    complete, tail = divmod(len(data), WIRE.size)
    for i in range(complete):
        seq, channel, kind, units = WIRE.unpack_from(data, i * WIRE.size)
        verdict = 'INVALID'
        if channel < 64 and kind in (1, 2):
            proposed = balances[channel] + (units if kind == 1 else -units)
            verdict = 'REFUSED'
            if 0 <= proposed <= 65535:
                verdict = 'APPLIED'
                balances[channel] = proposed
        after = balances[channel] if channel < 64 else '-'
        yield f'{i} {seq} {verdict} {after}\n'.encode('ascii')
    if tail:
        yield f'TAIL {tail}\n'.encode('ascii')


def check(program, label, data):
    # Stream output to disk so a long run doesn't fill Python's memory.
    with TemporaryFile() as output, TemporaryFile() as diagnostics:
        try:
            run = subprocess.run([program], input=data, stdout=output, stderr=diagnostics,
                                 timeout=5)
        except subprocess.TimeoutExpired:
            raise SystemExit(f'{label}: still running five seconds after start. Check EOF and joins.')
        output.seek(0)
        actual = iter(lambda: output.readline(256), b'')
        for row, (want, got) in enumerate(zip_longest(transcript(data), actual)):
            if want != got:
                offset = row * WIRE.size
                event = data[offset:offset + WIRE.size].hex(' ')
                raise SystemExit(f'{label}, row {row}, wire [{event}]\n'
                                 f'expected {want!r}\nreceived {got!r}')
        expected_exit = 2 if len(data) % WIRE.size else 0
        if run.returncode != expected_exit:
            diagnostics.seek(0)
            raise SystemExit(f'{label}: exit {run.returncode}, expected {expected_exit}\n'
                             f'{diagnostics.read(512).decode(errors="replace")}')
    print(f'PASS · {label}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('--seed', type=int, default=17)
    args = parser.parse_args()
    for name, stream in feeds(args.seed):
        check(args.executable.resolve(), name, stream)
    print('Transcript and exit checks complete. Review concurrency and cancellation separately.')
