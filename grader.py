"""A bounded Linux C17 grader for the learner's own local exercises.

Compile once in a private directory. Each test receives a fresh process with
only the executable, system libraries and the three standard streams. Both
stages use Bubblewrap. Never fall back to running a submission on the host.
The harness and test definitions are trusted course content. Keep this runner
local and single-user, outside the trust boundary of a public judge.
"""

from pathlib import Path
import re
import signal
import subprocess
import tempfile
import threading
import time

_MIB = 1024 * 1024
_MAX_SOURCE = 128 * 1024
_MAX_OUTPUT = 64 * 1024
_DIAGNOSTICS = 12 * 1024
_TOOLCHAIN = ("/usr/bin/bwrap", "/usr/bin/prlimit", "/usr/bin/gcc")
_ENV = {"PATH": "/usr/bin", "LC_ALL": "C", "HOME": "/tmp", "TMPDIR": "/tmp"}
# Serialize the web server's compiler work even if several clicks arrive at once.
_SLOT = threading.BoundedSemaphore(1)


def _command(work: Path, compile_stage: bool, environment='gcc', *, measure=False) -> list[str]:
    # No Python preexec_fn here. The app can be serving other threads.
    bwrap, limits, cc = _TOOLCHAIN
    args = [
        bwrap, "--unshare-all", "--unshare-user", "--disable-userns",
        "--die-with-parent", "--new-session", "--cap-drop", "ALL",
        "--ro-bind", "/dev/null", "/dev/null", "--symlink", "usr/lib", "/lib",
    ]
    if Path("/usr/lib64").is_dir():
        args += ["--symlink", "usr/lib64", "/lib64"]
    if compile_stage:
        args += [
            "--ro-bind", "/usr", "/usr",
            "--size", str(16 * _MIB), "--tmpfs", "/tmp",
            "--bind", str(work), "/work", "--chdir", "/work",
        ]
        target = [
            cc, "-std=c17", "-Wall", "-Wextra", "-Wpedantic", "-Werror",
            "-fdiagnostics-color=never", "-fmax-errors=5", "solution.c", "-o", "exercise",
        ]
        if (work/'unit.c').is_file():
            target[target.index('solution.c')]='unit.c'
        if environment in ('threads','event-stream'):
            target.insert(1,'-pthread')
        if environment=='event-stream':
            target += ['stream_workers.c','-Wl,--wrap=pthread_create,--wrap=pthread_join']
        if measure:
            target.append('run_metrics.c')
        if environment in ('dp','dp-work'):
            target.insert(1,'-finstrument-functions')
        if environment in ('work-budget','dp-work'):
            target.insert(1,'-fsanitize-coverage=trace-pc')
        cpu, memory, output, processes = "3:4", 384 * _MIB, 4 * _MIB, 16
    else:
        # The learner program cannot modify the executable, any of the tests,
        # the compiler workspace or files produced by other invocations.
        args += ["--ro-bind", "/usr/lib", "/usr/lib"]
        if Path("/usr/lib64").is_dir():
            args += ["--ro-bind", "/usr/lib64", "/usr/lib64"]
        args += ["--ro-bind", limits, "/limit", "--ro-bind", str(work / "exercise"), "/exercise"]
        limits, target = "/limit", ["/exercise"]
        cpu, memory, output, processes = "1:2", 128 * _MIB, _MAX_OUTPUT, 0
        if environment=='scratch':
            args+=['--size',str(4*_MIB),'--tmpfs','/tmp']
        if environment in ('threads','event-stream'):
            processes=6

    return args + [
        "--remount-ro", "/", "--", limits, "--core=0", "--nofile=64",
        f"--cpu={cpu}", f"--as={memory}", f"--fsize={output}",
        f"--nproc={processes}", "--", *target,
    ]


def _run(cmd: list[str], stdin: str | bytes, timeout: float) -> tuple[int | None, bytes, bytes]:
    # Regular files let RLIMIT_FSIZE stop output floods. A captured pipe would
    # let communicate() allocate until the host ran out of memory.
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        try:
            result = subprocess.run(
                cmd, env=_ENV, input=stdin.encode() if isinstance(stdin,str) else stdin, stdout=out, stderr=err,
                pipesize=4096 if isinstance(stdin,bytes) else -1,
                timeout=timeout, start_new_session=True, check=False,
            )
            status = result.returncode
        except subprocess.TimeoutExpired:
            # run() kills and waits for Bubblewrap. Its parent-death signal and
            # fresh PID namespace ensure a sleeping child cannot outlive it.
            status = None
        out.seek(0)
        err.seek(0)
        return status, out.read(_MAX_OUTPUT), err.read(_MAX_OUTPUT)


def _text(data: bytes, limit: int = 4096) -> str:
    suffix = "\n… [truncated]" if len(data) > limit else ""
    return data[:limit].decode("utf-8", errors="replace") + suffix


def _lines(data: bytes) -> list[bytes]:
    return [line.strip() for line in data.splitlines()]


def _failure(status: int | None, stdout: bytes, stderr: bytes, expected: str | None, *, exact=False) -> str:
    # Bubblewrap usually translates a fatal signal to 128 + signum.
    sig = -status if status and status < 0 else (status or 0) - 128
    if status is None or sig in (signal.SIGXCPU, signal.SIGKILL):
        return "Time limit reached. Check that every loop makes progress and stops at EOF."
    if sig == signal.SIGXFSZ or max(len(stdout), len(stderr)) >= _MAX_OUTPUT:
        return "Output limit reached (64 KiB). Check whether a loop keeps printing."
    if sig in (signal.SIGABRT, signal.SIGFPE, signal.SIGSEGV, signal.SIGILL, signal.SIGBUS):
        return f"Program stopped with status {status} (possible {signal.Signals(sig).name})."
    if status == 65 and stderr.startswith(b'Work budget exceeded'):
        return "Work budget exceeded. Look for repeated work in your loops and check the counts below."
    if status:
        return f"Program exited with status {status}. Expected a successful exit."
    if exact and expected is not None and stdout != expected.encode():
        return "Output mismatch. Compare every byte, including spaces and final newlines."
    if expected is not None and _lines(stdout) != _lines(expected.encode()):
        return "Output mismatch. Compare the expected and actual lines."
    return ""


def grade(source: str, cases: list[tuple[str, str, str]], harness: str = "", *, reducer=None, environment='gcc', files=None, measure=False) -> dict:
    """Return a JSON-ready report for (label, input, expected output) cases."""
    return _suite(source, cases, harness, reducer=reducer, environment=environment, files=files, measure=measure)


def experiment(source: str, stdin: str, harness: str = "", *, environment='gcc', files=None) -> dict:
    """Run one learner-chosen input. There is no answer key or pass credit."""
    result = _suite(source, [("Custom input", stdin, "")], harness, compare=False, environment=environment, files=files)
    sample = next(iter(result["results"]), {})
    return dict(output=sample.get("actual", ""), diagnostics=result["diagnostics"],
                error=result["error"] or sample.get("reason", ""))


def _sample(report, err, environment):
    """Stderr is untrusted. Parse fixed-width numeric diagnostics, never use them as proof."""
    match = re.search(rb'\nSM_PERF (\d{1,12}) (\d{1,9})\n\Z', err)
    if not match:
        return err
    err = err[:match.start()]
    nanos, kib = map(int, match.groups())
    meter = report.setdefault('metrics', dict(cases=0, elapsedNs=0, peakKiB=0))
    meter['cases'] += 1
    meter['elapsedNs'] += nanos
    meter['peakKiB'] = max(meter['peakKiB'], kib)
    if environment in ('work-budget','dp-work'):
        work = re.search(rb'Work used (\d{1,12}) / (\d{1,12}) block visits\.\n\Z', err)
        if work:
            visits, ceiling = map(int, work.groups())
            meter.update(work=max(meter.get('work',0),visits), limit=ceiling)
    return err


def _event_result(data, status, out, err, expected):
    """Check the actual wire bytes, status and transcript, including a partial final record."""
    counts = re.search(rb'\nSM_WORKERS (\d{1,10}) (\d{1,10})\n\Z', err)
    if counts:
        err = err[:counts.start()]
    want_status = 2 if len(data) % 9 else 0
    reason = _failure(0 if status==want_status else status, out, err, expected, exact=True)
    if status in (0, 2) and status!=want_status:
        reason = f'Expected exit {want_status} after {len(data)} bytes. Got {status}.'
    elif reason.startswith('Output mismatch'):
        # Late differences can be far beyond the bounded output preview.
        from itertools import zip_longest
        lines = zip_longest(expected.encode().splitlines(True), out.splitlines(True))
        row, (want, got) = next((i,pair) for i,pair in enumerate(lines) if pair[0]!=pair[1])
        chunk = data[9*row:9*(row+1)].hex(' ')
        reason = (f'Output mismatch at position {row}, bytes [{chunk}]. '
                  f'Expected {want!r}, got {got[:96] if got else got!r}.')
    elif not reason and expected is not None:
        started, joined = map(int, counts.groups()) if counts else (0, 0)
        if started<2 or joined!=started:
            reason = (f'Observed {started} successful pthread_create and {joined} pthread_join calls. '
                      'Start both workers and join every worker before returning from main.')
    return reason, err


def _suite(source, cases, harness, compare=True, reducer=None, environment='gcc', files=None, measure=False):
    report = dict(ok=False, passed=0, total=len(cases), results=[], error="", diagnostics="")
    if not cases:
        report["error"] = "This exercise has no checks configured."
        return report
    if not source.strip():
        report["error"] = "Write some C code before running the checks."
        return report
    try:
        size = len(source.encode())
    except UnicodeEncodeError:
        report["error"] = "The source must be valid UTF-8."
        return report
    if size > _MAX_SOURCE or "\x00" in source:
        report["error"] = "Use a C text file up to 128 KiB without embedded zero bytes."
        return report
    if not _SLOT.acquire(timeout=0.25):
        report["error"] = "Another check is running. Try again when it finishes."
        return report
    try:
        with tempfile.TemporaryDirectory(prefix="mastery-c-") as tmp:
            work = Path(tmp)
            for name,body in (files or {}).items():
                if name=='main':
                    continue
                if Path(name).name!=name or Path(name).suffix not in ('.h','.c') or name in ('solution.c','unit.c'):
                    report['error']='Invalid supporting file.'
                    return report
                (work/name).write_text(body,encoding='utf8')
            text = source + ('\n#line 1 "grader.c"\n' + harness if harness else "")
            (work / "solution.c").write_text(text, encoding="utf-8")
            if (work/'prelude.h').is_file():
                # The provided interface comes first. solution.c stays as the learner wrote it,
                # so each diagnostic quotes the learner's own line.
                (work/'unit.c').write_text('#include "prelude.h"\n#include "solution.c"\n', encoding='utf-8')
            if measure:
                (work/'run_metrics.c').write_bytes((Path(__file__).parent/'labs/run_metrics.c').read_bytes())
            if environment=='event-stream':
                (work/'stream_workers.c').write_bytes((Path(__file__).parent/'labs/stream_workers.c').read_bytes())
            status, out, err = _run(_command(work, True, environment, measure=measure), "", 6)
            report["diagnostics"] = _text(err or out, _DIAGNOSTICS).replace('In file included from unit.c:2:\n', '')
            if status is None:
                report["error"] = "Compilation exceeded six seconds."
                return report
            if status:
                report["error"] = (
                    "Cannot start the isolated compiler. Check Bubblewrap and user namespaces."
                    if err.startswith((b"bwrap:", b"prlimit:"))
                    else "Compilation failed. Read the first diagnostic for solution.c."
                )
                return report

            command = _command(work, False, environment)
            deadline = time.monotonic() + 12
            for label, stdin, expected in cases:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    report["error"] = "The test suite exceeded its 12-second budget."
                    return report
                try:
                    data = bytes.fromhex(stdin) if environment=='event-stream' else stdin
                except ValueError:
                    report['error']='Enter pairs of hexadecimal digits, with optional spaces between bytes.'
                    return report
                status, out, err = _run(command, data, min(remaining, 2))
                if measure:
                    err = _sample(report, err, environment)
                if status and err.startswith((b"bwrap:", b"limit:")):
                    report["diagnostics"] = _text(err, _DIAGNOSTICS)
                    report["error"] = "Cannot start the isolated test program."
                    return report
                want = expected if compare else None
                if environment=='event-stream':
                    reason, err = _event_result(data, status, out, err, want)
                else:
                    reason = _failure(status, out, err, want)
                if not compare and err:
                    report["diagnostics"] = _text(err, _DIAGNOSTICS)
                report["results"].append(dict(
                    label=label, ok=not reason, input=_text(stdin.encode()),
                    expected=_text(expected.encode()), actual=_text(out), reason=reason,
                ))
                if reason:
                    if reducer and reason.startswith("Output mismatch"):
                        for shorter in reducer((label,stdin,expected)):
                            left=deadline-time.monotonic()
                            if left<=0:
                                break
                            code,actual,_=_run(command,shorter[1],min(2,left))
                            if code==0 and _lines(actual)!=_lines(shorter[2].encode()):
                                report['reduced']=dict(input=shorter[1],expected=shorter[2],actual=_text(actual))
                                break
                    if err:
                        report["diagnostics"] = _text(err, _DIAGNOSTICS)
                    return report
                report["passed"] += 1
            report["ok"] = True
    except (OSError, subprocess.SubprocessError) as exc:
        report["error"] = "The C runner could not start. Check GCC, Bubblewrap and prlimit."
        report["diagnostics"] = str(exc)[:_DIAGNOSTICS]
    finally:
        _SLOT.release()
    return report
