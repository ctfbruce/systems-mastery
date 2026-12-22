"""Run one quick check with the external CPU course's own grader, offline.

The course is trusted instructional material. Its Python entry point and all
learner programs run inside the same disposable Bubblewrap namespace. Never
import that checkout into the web server or create build products in it.
"""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import grader
import isolation


_LOCAL = Path.home() / '.local/opt/systems-mastery'
_RISCV = tuple('riscv64-unknown-elf-'+name for name in ('as', 'ld', 'objcopy', 'nm'))
_TARGET = re.compile(r'[0-9]{1,3}(?:\.[a-z][a-z0-9_-]{0,79})?')
_CASE = re.compile(r'[A-Za-z0-9_][A-Za-z0-9_-]{0,119}')
_SOURCE = re.compile(r'course/[0-9]{2}_[a-z0-9_]+/level_[0-9]{3}/(?:[a-zA-Z0-9_-]+/)*'
                     r'(?:[a-zA-Z0-9_-]+_)?code\.(?:sv|v|S|c|h|py)')
_REFERENCE = ('config', 'rtl', 'scripts', 'firmware', 'sim', 'tests', 'third_party')
_FILES = set('.py .toml .sv .svh .v .vh .c .h .cpp .S .inc .before .after .pyfrag .ld '
             '.vlt .f .dts .dtsi .mk .in .fragment .patch .sh .litmus .cat .err .out'.split())
_SUPPORT = {'README.md', 'theory.md', 'theory.pdf', 'review.md', 'production-bindings.md',
            'hardware_cost.tcl', 'cpu64.yaml', 'test_config.yaml', 'requirements.txt',
            'RISCV_TESTS_LICENSE', 'LICENCE', 'LICENSE.txt', 'removed.txt',
            'sources.json', 'manifest.json', 'upstream_riscv_tests.json',
            'hardware_cost.json', 'spike-observers.json', 'spike-interrupt-boundary.json',
            'oracle.json', 'inputs.json', 'sail.json'}
_BUILD = '/cpu/reference/build'
_WALL = 240


def _installed(prefix, *names):
    return all((prefix/'bin'/name).is_file() and os.access(prefix/'bin'/name, os.X_OK)
               for name in names)


def _prefixes(root):
    # Relocated Debian packages need their original directory layouts. Only
    # expose the selected binaries and support files, never an entire .tools.
    local = root / 'reference/.tools'
    iv = next((p for p in (local/'root/usr', local/'icarus/usr', _LOCAL/'iverilog/usr')
               if _installed(p, 'iverilog', 'vvp') and any(p.glob('lib/*/ivl/ivl'))), None)
    vl = next((p for p in (local/'root/usr', _LOCAL/'verilator/usr')
               if _installed(p, 'verilator', 'verilator_bin')
               and (p/'share/verilator/include/verilated.mk').is_file()), None)
    rv = next((p for p in (local/'root/usr', _LOCAL/'binutils-riscv64-unknown-elf/usr')
               if _installed(p, *_RISCV)), None)
    return iv, vl, rv


def tools(root: Path) -> dict:
    iv, vl, rv = _prefixes(root)
    usr = Path('/usr')
    return {
        'Icarus Verilog': bool(iv) or _installed(usr, 'iverilog', 'vvp'),
        'Verilator': (bool(vl) or _installed(usr, 'verilator')) and _installed(usr, 'perl', 'g++', 'make'),
        'GCC': _installed(usr, 'gcc', 'cc'),
        'RISC-V binutils': bool(rv) or _installed(usr, *_RISCV),
        'Bubblewrap': _installed(usr, 'bwrap', 'prlimit'),
        'Python 3.11+': _installed(usr, 'python3') and sys.version_info >= (3, 11),
    }


def _tool_mounts(root):
    args = []
    iv, vl, rv = _prefixes(root)
    if iv:
        dest = '/cpu/reference/.tools/icarus/usr/'
        for name in ('bin/iverilog', 'bin/vvp'):
            args += ['--ro-bind', str(iv/name), dest+name]
        for backend in iv.glob('lib/*/ivl'):
            args += ['--ro-bind', str(backend), dest+str(backend.relative_to(iv))]
    if vl:
        dest = '/cpu/reference/.tools/root/usr/'
        for name in ('bin/verilator', 'bin/verilator_bin', 'share/verilator'):
            args += ['--ro-bind', str(vl/name), dest+name]
    if rv:
        for name in _RISCV:
            args += ['--ro-bind', str(rv/'bin'/name), '/cpu/reference/.tools/root/usr/bin/'+name]
    if any(Path(p).resolve() != Path(p) for p in args[1::3]):
        raise ValueError('Use a real local CPU toolchain directory without symbolic links.')
    # On Debian /usr/bin/cc is a link through /etc/alternatives. Provide just
    # those aliases without mounting host configuration or credentials.
    for name, tool in (('cc', 'gcc'), ('c++', 'g++')):
        args += ['--symlink', '/usr/bin/'+tool, '/etc/alternatives/'+name]
    return args


def _selected(path):
    """Coalesce fully approved subtrees into one read-only mount each."""
    if (path.name.startswith('.') or path.name in ('build', '__pycache__') or path.is_symlink()
            or path.stem.lower() in ('credentials', 'secrets', 'password', 'token')):
        return []
    if path.is_dir():
        children = [(p, _selected(p)) for p in path.iterdir()]
        if all(items == [p] for p, items in children):
            return [path]
        return [item for _, items in children for item in items]
    if path.is_file() and (path.suffix in _FILES or path.name in _SUPPORT
                           or path.name.endswith(('_theory.md', '_theory.pdf'))):
        return [path]
    return []


def _mounts(root, tmp, sources):
    if len(sources) > 160:
        raise ValueError('Too many source files for one check.')
    args = ['--ro-bind', str(root/'grader.py'), '/cpu/grader.py']
    if (root/'reference/Makefile').is_file() and not (root/'reference/Makefile').is_symlink():
        args += ['--ro-bind', str(root/'reference/Makefile'), '/cpu/reference/Makefile']
    for rel in ('course', *(f'reference/{d}' for d in _REFERENCE)):
        for path in _selected(root/rel):
            args += ['--ro-bind', str(path), '/cpu/'+str(path.relative_to(root))]
    total = 0
    for index, (name, text) in enumerate(sources.items()):
        if (not isinstance(name, str) or not _SOURCE.fullmatch(name)
                or not isinstance(text, str) or '\0' in text):
            raise ValueError('Only plain-text CPU course starter files may be changed.')
        size = len(text.encode('utf8'))
        total += size
        if size > 128*1024 or total > 16*grader._MIB:
            raise ValueError('Keep each source within 128 KiB and all edits within 16 MiB.')
        if (not (root/name).is_file() or (root/name).resolve() != root/name
                or 'build' in Path(name).parts or '__pycache__' in Path(name).parts):
            raise ValueError('An edited starter is missing from the CPU course.')
        local = tmp/str(index)
        local.write_text(text, encoding='utf8')
        # An edited source replaces the checkout file for both relative paths
        # and the reference/course alias, even when it is a prerequisite.
        args += ['--ro-bind', str(local), '/cpu/'+name]
    return args


def _command(root, tmp, args, sources):
    if (not (root/'grader.py').is_file() or (root/'grader.py').is_symlink()
            or (root/'reference').is_symlink() or (root/'course').is_symlink()
            or not (root/'reference/rtl').is_dir()):
        raise ValueError('Open a complete CPU course with a grader, course and reference RTL.')
    cmd = isolation.base() + ['--dir', '/cpu/reference/rtl', '--symlink', '../course', '/cpu/reference/course']
    cmd += _mounts(root, tmp, sources) + _tool_mounts(root)
    cmd += ['--size', str(384*grader._MIB), '--tmpfs', _BUILD, '--chdir', '/cpu',
            '--setenv', 'TMPDIR', _BUILD, '--setenv', 'PYTHONDONTWRITEBYTECODE', '1',
            '--setenv', 'PYTHONUNBUFFERED', '1']
    # Compiler intermediates can exceed the normal 64 KiB stdout cap. Files
    # are individually capped and the entire build disappears with this job.
    cmd += ['--remount-ro', '/', '--', '/usr/bin/prlimit', '--core=0', '--nofile=256',
            '--cpu=120:125', f'--as={1536*grader._MIB}', f'--fsize={64*grader._MIB}',
            '--nproc=32', '--', '/usr/bin/python3', '-B', 'grader.py', *args]
    return cmd


def _resource_issue(log):
    """Identify missing offline fixtures without hiding ordinary test failures."""
    if re.search(r'Missing verilator|No such file or directory: .(?:verilator|riscv64-unknown-elf-(?:as|ld|objcopy|nm))\b', log, re.I):
        return 'Install the simulator and assembler with ./tools/install-cpu-tools.'
    if 'Icarus Verilog is missing' in log:
        return 'Install Icarus Verilog with ./tools/install-iverilog.'
    if re.search(r"git.*(?:fetch|clone|rev-parse)|build the Linux assets|CPU64_LINUX_ASSET_ROOT|"
                 r"run_heavy\.py|run_hybrid_reference\.py|CPU64 resource guard|"
                 r"(?:missing|requires?|unavailable|install|not found|No such file or directory).{0,70}"
                 r"(?:spike|keystone|qemu-system-riscv64|riscv64-unknown-elf-gcc|systemd|linux assets)|"
                 r"(?:spike|keystone|linux assets).{0,60}(?:not found|missing|unavailable)|"
                 r"Network is unreachable|Could not resolve host", log, re.I):
        return ('This case needs an external checkout, boot assets or a workstation resource guard. '
                'The offline web grader cannot provide them. See course/SETUP.md.')
    if re.search(r'Timed out after |No space left on device|Cannot allocate memory|'
                 r'resource unavailable:|MemoryError|std::bad_alloc', log, re.I):
        return 'A resource limit stopped the check. Try one quick case at a time.'
    return ''


def run(root: Path, target: str, case: str | None, reference: bool, sources: dict[str, str]) -> dict:
    """The only switches allowed here select a quick case and prerequisite mode."""
    if (not isinstance(target, str) or not _TARGET.fullmatch(target)
            or (case is not None and (not isinstance(case, str) or not _CASE.fullmatch(case)))
            or type(reference) is not bool or not isinstance(sources, dict)):
        return dict(status='blocked', log='Select one CPU level or part and an optional quick case.')
    args = [target]
    if case:
        args += ['--case', case]
    if reference:
        args += ['--reference-deps']
    try:
        with tempfile.TemporaryDirectory(prefix='mastery-cpu-') as tmp:
            cmd = _command(root.resolve(), Path(tmp), args, sources)
            code, out, err = grader._run(cmd, '', _WALL)
    except ValueError as exc:
        return dict(status='blocked', log=str(exc))
    except (OSError, RuntimeError, subprocess.SubprocessError):
        return dict(status='blocked', log='Could not start the isolated CPU grader. Check the checkout, '
                    'Bubblewrap, user namespaces and prlimit.')
    if code is None:
        return dict(status='blocked', log=f'The quick check exceeded {_WALL} seconds. Try a single case.')
    log = grader._text(out+err, 32*1024).strip()
    if code == 0:
        status = 'passed'
    elif issue := _resource_issue(log):
        status = 'blocked'
        log += '\n\n'+issue
    elif code != 1 or err.startswith((b'bwrap:', b'prlimit:')):
        status = 'blocked'
    else:
        status = 'failed'
    return dict(status=status, log=log or f'CPU grader exited with status {code}.')
