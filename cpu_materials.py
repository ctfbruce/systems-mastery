"""Read the optional CPU64 course as data. Never import or run its code."""
from functools import lru_cache
import os
from pathlib import Path
import re
import subprocess

try:
    import tomllib
except ImportError:  # The rest of the site can run on Python 3.10.
    tomllib = None

from training import Problem


_GROUPS = {
    '01_logic': 'Digital logic', '02_core': 'Building a core',
    '03_platform': 'Privilege and memory', '04_backend': 'Out-of-order execution',
    '05_multicore': 'Multicore', '06_system': 'Virtualization and trust',
}
_PART = r'[a-z][a-z0-9_-]*'
_CASE = r'[A-Za-z0-9_][A-Za-z0-9_-]*'
_POPPLER = 'Install poppler-utils for page previews. The original PDF and text are still available.'
_MISSING = ('CPU64 course unavailable. Set MASTERY_CPU_COURSE to the checkout '
            'containing course/levels.toml and restart the app.')


def root():
    override = os.environ.get('MASTERY_CPU_COURSE')
    try:
        return Path(override).expanduser() if override else Path(__file__).resolve().parent.parent / 'cpu64-course'
    except RuntimeError as exc:
        raise Problem(_MISSING) from exc


def _file(base, relative, optional=False):
    """Only regular files below the configured checkout, with no symlink components."""
    path = base / relative
    try:
        if not path.is_relative_to(base) or path.resolve() != path:
            raise ValueError('Invalid path')
        if optional and not path.exists():
            return None
        if path.is_file() and path.stat().st_size <= (64 << 20 if path.suffix == '.pdf' else 1 << 20):
            return path
    except (OSError, RuntimeError, ValueError) as exc:
        raise Problem('Cannot access the requested CPU64 material.') from exc
    raise Problem('A required CPU64 course file is missing or too large.')


def _text(base, relative):
    try:
        return _file(base, relative).read_text(encoding='utf-8')
    except (OSError, UnicodeError) as exc:
        raise Problem('Cannot read the CPU64 course text.') from exc


@lru_cache(maxsize=64)
def _manifest(text):
    return tomllib.loads(text)


def _local(base, folder, name, kind, optional=False):
    # Explicit roles prevent a manifest from linking a solution or arbitrary file.
    patterns = {'code': r'(?:[a-z0-9_]+_)?code\.(?:sv|S|c|h|py)',
                'test': r'(?:[a-z0-9_]+_)?(?:test|grade)\.(?:py|sv)',
                'theory': r'(?:[a-z0-9_]+_)?theory\.md'}
    if not re.fullmatch(r'(?:[a-z0-9_-]+/)?' + patterns[kind], name):
        raise Problem('Unexpected CPU64 material name.')
    path = _file(base, folder / name, optional=optional)
    return path.relative_to(base).as_posix() if path else None


def _cases(cfg):
    cases = cfg['cases']
    if isinstance(cases, list):
        cases = dict.fromkeys(cases, '')
    full = set(cfg.get('full_cases', []))
    if not cases or not full.issubset(cases):
        raise Problem('Check the CPU64 case list.')
    result = []
    for name, hint in cases.items():
        if not re.fullmatch(_CASE, name) or not isinstance(hint, str):
            raise Problem('Invalid CPU64 case or hint.')
        result.append(dict(id=name, hint=hint, full=name in full))
    return result


def _level(base, group, number):
    key = str(number)
    stem = f'{number:03}'
    folder = Path('course') / group / ('level_' + stem)
    cfg = _manifest(_text(base, folder / 'level.toml'))
    sheet = folder / (stem + '_theory.md')
    opening = _text(base, sheet).partition('<!-- page -->')[0]
    start = re.search(rf'\bgrader\.py\s+({key}(?:\.{_PART})?)\s+--case(?:=|\s+)({_CASE})', opening)
    if not start:
        raise Problem(f'CPU64 level {key} lacks an opening exercise.')
    first = dict(target=start[1], case=start[2])
    engine = cfg.get('engine', 'python' if cfg.get('runner') == 'python' else 'iverilog')
    suffix = 'py' if cfg.get('runner') == 'python' else 'sv'
    files = []
    known = set()
    for unit in [cfg, *cfg.get('parts', [])]:
        part = unit is not cfg
        slug = unit['slug'] if part else ''
        if part and (not re.fullmatch(_PART, slug) or slug in known):
            raise Problem(f'Invalid part in CPU64 level {key}.')
        target = key + '.' + slug if part else key
        depends = unit.get('depends', [])
        if not set(depends) <= known:
            raise Problem(f'Invalid part dependency in CPU64 level {key}.')
        if part:
            known.add(slug)
        name = unit['code'] if part else f'{stem}_code.{cfg.get("extension", "sv")}'
        driver = (unit.get('driver') or unit.get('test')) if part else f'{stem}_test.{suffix}'
        doc = _local(base, folder, unit['theory'], 'theory') if part and 'theory' in unit else None
        if doc and not _file(base, Path(doc).with_suffix('.pdf'), optional=True):
            doc = None
        if not isinstance(unit['title'], str) or unit.get('engine', engine) not in ('iverilog', 'verilator', 'python'):
            raise Problem(f'Invalid title or engine in CPU64 level {key}.')
        files.append(dict(
            id=target, title=unit['title'], path=_local(base, folder, name, 'code'),
            test=_local(base, folder, driver, 'test', optional=True) if driver else None,
            cases=_cases(unit), engine=unit.get('engine', engine),
            depends=[key + '.' + d for d in depends], unit_deps=list(unit.get('unit_deps', [])),
            pdf=target if doc else key, sheet=doc or sheet.as_posix()))
    if not any(f['id'] == first['target'] and c['id'] == first['case'] and not c['full']
               for f in files for c in f['cases']):
        raise Problem(f'CPU64 level {key} has an unknown or full-only opening case.')
    return dict(id=key, title=cfg['title'], group=_GROUPS[group], deps=list(cfg['deps']),
                first=first, files=files)


def _levels(base, only=None):
    """Use the main handout for opening commands even when a part has its own sheet."""
    try:
        if not (base / 'course/levels.toml').is_file():
            raise Problem(_MISSING)
        if tomllib is None:
            raise Problem('CPU64 course browsing requires Python 3.11 or newer.')
        topics = _manifest(_text(base, 'course/levels.toml'))['topics']
        seen = set()
        for group, (start, end) in topics.items():
            if group not in _GROUPS or not 1 <= start <= end <= 999:
                raise Problem('Invalid CPU64 topic group or range.')
            for n in range(start, end + 1):
                if n in seen:
                    raise Problem('Duplicate CPU64 level number.')
                if only is None or n == only:
                    level = _level(base, group, n)
                    prerequisites = level['deps'] + [d for f in level['files'] for d in f['unit_deps']]
                    if any(type(d) is not int or d not in seen for d in prerequisites):
                        raise Problem(f'Invalid dependency in CPU64 level {n}.')
                    yield level
                seen.add(n)
        if not seen:
            raise Problem(_MISSING)
    except Problem:
        raise
    except (OSError, KeyError, TypeError, AttributeError, ValueError, RecursionError) as exc:
        raise Problem('Check the CPU64 course manifests and files.') from exc


def catalog(root: Path):
    return list(_levels(root.resolve()))


def _sheet(base, target):
    if not isinstance(target, str) or not re.fullmatch(rf'[1-9][0-9]{{0,2}}(?:\.{_PART})?', target):
        raise Problem('Invalid CPU64 handout.')
    for level in _levels(base, int(target.partition('.')[0])):
        for item in level['files']:
            if item['id'] == target:
                return Path(item['sheet']), item['pdf']
    raise Problem('Unknown CPU64 handout.')


def _companions(base, sheet):
    """Provide just the reviewed contracts for this level, never a path API."""
    folder = Path(*sheet.parts[:3])
    number = int(folder.name.removeprefix('level_'))
    rtl = Path('reference/rtl')
    items = []

    def add(path, label, *, ports=False):
        # Optional companions may be absent on older course releases. A bad
        # link must neither expose its target nor disable the regular handout.
        try:
            source = _file(base, path, optional=True)
            if not source or source.stat().st_size > 64 * 1024:
                return
            text = source.read_text(encoding='utf-8')
        except (Problem, OSError, UnicodeError):
            return
        if ports:
            # The helper's implementation is a later assignment. Keep just
            # the ANSI module declaration including any parameter list.
            header = re.search(r'(?m)^module\s+' + re.escape(path.stem) + r'\s*#?\s*\([^;]*\)\s*;', text)
            if not header:
                return
            text = header[0]
        items.append(dict(label=label, path=path.as_posix(), text=text))

    add(folder/'README.md', 'Level guide')
    if number in (14, 15):
        add(rtl/'teaching/rv64i_pipeline_pkg.sv', 'Pipeline records')
    if 10 <= number <= 16:
        add(rtl/'teaching/rv64i_pkg.sv', 'Decode types')
    if number == 14:
        for module in ('hazard', 'forward', 'predictor'):
            add(rtl/f'teaching/rv64i_{module}.sv', 'Ports only', ports=True)
    if number in (17, 18, 19, 20, 21, 25, 29, 47):
        add(rtl/'cpu_pkg.sv', 'Bus types')
    if number in (17, 18, 19, 25, 26, 27, 48):
        add(rtl/'hybrid/rv64_cva6_pkg.sv', 'Core configuration')
    if number in (29, 30, 44):
        add(rtl/'cache/rv_coherence_pkg.sv', 'Coherence types')
    if number in (29, 40, 44):
        add(rtl/'cache/rv_l1_pkg.sv', 'L1 transactions')
    if number == 29:
        for module in ('io', 'jobs'):
            add(rtl/f'cache/rv_l1_miss_{module}.sv', 'Ports only', ports=True)
    if number in (35, 38, 41):
        add(rtl/'ooo/rv64_ooo_pkg.sv', 'Backend types')
    if number == 36:
        add(rtl/'ooo/rv64_issue_pkg.sv', 'Issue types')
    if number == 40:
        add(folder/'course_lsq_link.sv', 'Queue interface')
        add(folder/'hybrid_adapter.sv', 'Queue wiring')
        add(rtl/'ooo/load-store-queue.md', 'Queue contract')
        add(Path('reference/docs/l1d-fixed-probe.md'), 'Probe contract')
    if number == 51:
        add(Path('reference/firmware/keystone/sim_handoff.h'), 'Handoff layout')
    return items


def pdf(root: Path, target):
    base = root.resolve()
    relative = Path('course/theory.pdf') if target == 'book' else _sheet(base, target)[0].with_suffix('.pdf')
    return _file(base, relative)


def _tool(args):
    try:
        return subprocess.run(args, check=True, timeout=10, env={'LC_ALL': 'C', 'PATH': '/usr/bin:/bin'},
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout
    except OSError as exc:
        raise Problem(_POPPLER) from exc
    except subprocess.TimeoutExpired as exc:
        raise Problem('PDF preview timed out. Open the PDF or read the text.') from exc
    except subprocess.CalledProcessError as exc:
        raise Problem('Cannot preview this PDF. Check the course download or read the text.') from exc


def _revision(path):
    try:
        st = path.stat()
        return st.st_ino, st.st_mtime_ns, st.st_size
    except OSError as exc:
        raise Problem('The selected CPU64 PDF is unavailable.') from exc


@lru_cache(maxsize=80)
def _count(path, revision):
    info = _tool(['/usr/bin/pdfinfo', str(path)])
    match = re.search(rb'^Pages:\s+([1-9][0-9]*)\s*$', info, re.M)
    if not match:
        raise Problem('Cannot count the pages in this PDF.')
    return int(match[1])


@lru_cache(maxsize=8)
def _render(path, revision, number):
    data = _tool(['/usr/bin/pdftoppm', '-png', '-singlefile', '-f', str(number), '-l', str(number),
                  '-scale-to', '2036', str(path)])
    if not data.startswith(b'\x89PNG\r\n\x1a\n'):
        raise Problem('Cannot render this page. Open the original PDF.')
    return data


def page(root: Path, target, number: int):
    if type(number) is not int or number < 1:
        raise Problem('Page numbers start at 1.')
    path = pdf(root, target)
    revision = _revision(path)
    if number > _count(path, revision):
        raise Problem('Page outside this PDF.')
    return _render(path, revision, number)


def theory(root: Path, target):
    base = root.resolve()
    companions = []
    if target == 'book':
        # The printed book groups all companion sheets after the main chapters.
        files = [f for level in _levels(base) for f in level['files'] if f['id'] == f['pdf']]
        sheets = sorted(files, key=lambda f: '.' in f['id'])
        parts = [_text(base, f['sheet']) for f in sheets]
        if _file(base, 'course/REFERENCE.md', optional=True):
            parts.append(_text(base, 'course/REFERENCE.md'))
        text, owner = '\n\n'.join(parts), 'book'
        relative = Path('course/theory.pdf')
    else:
        sheet, owner = _sheet(base, target)
        text, relative = _text(base, sheet), sheet.with_suffix('.pdf')
        companions = _companions(base, sheet)
    path = _file(base, relative, optional=True)
    if not path:
        return dict(pages=0, text=text, pdf=None, companions=companions,
                    renderable=False, error='PDF missing. Showing the Markdown source.')
    try:
        if not os.access('/usr/bin/pdftoppm', os.X_OK):
            raise Problem(_POPPLER)
        pages = _count(path, _revision(path))
        return dict(pages=pages, text=text, pdf=owner, companions=companions, renderable=True, error='')
    except Problem as exc:
        return dict(pages=0, text=text, pdf=owner, companions=companions, renderable=False, error=str(exc))
