"""Local CPU course workspace. Learner files and check history live in the profile."""
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from threading import Lock
import json

import cpu_materials as materials
import cpu_runner
from training import Conflict, Problem, digest

_busy = Lock()
MAX_FILE = 128 * 1024


def _now():
    return datetime.now().astimezone().isoformat(timespec='microseconds')


@contextmanager
def _storage(course):
    with course.db() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS cpu_files(
                path TEXT PRIMARY KEY, source TEXT NOT NULL, saved TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS cpu_checks(
                id INTEGER PRIMARY KEY, target TEXT NOT NULL, selected TEXT,
                reference INTEGER NOT NULL, status TEXT NOT NULL,
                signature TEXT NOT NULL, log TEXT NOT NULL, checked TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS cpu_history ON cpu_checks(target, id);
        """)
        yield db


def _read(root, path, maximum=MAX_FILE):
    if not path or not isinstance(path, str) or Path(path).is_absolute():
        raise Problem('The course file is unavailable.')
    file = (root / path).resolve()
    if not file.is_relative_to((root / 'course').resolve()) or not file.is_relative_to(root.resolve()):
        raise Problem('Invalid course file.')
    try:
        if not file.is_file() or file.stat().st_size > maximum:
            raise Problem('The course file is missing or too large to open.')
        return file.read_text(encoding='utf-8')
    except (OSError, UnicodeError) as error:
        raise Problem('Could not read the CPU course file.') from error


class Workspace:
    def __init__(self, db, root, levels):
        self.root = root
        self.levels = {level['id']: level for level in levels}
        self.files = {f['id']: f for level in levels for f in level['files']}
        self.saved = {path: source for path, source in db.execute('SELECT path,source FROM cpu_files')}
        self.content = {}
        self.revisions = {}

    def file(self, key):
        if not isinstance(key, str) or key not in self.files:
            raise Problem('Choose a CPU level or part from the course.')
        return self.files[key]

    def source(self, key):
        if key not in self.content:
            path = self.file(key)['path']
            self.content[key] = self.saved[path] if path in self.saved else _read(self.root, path)
        return self.content[key]

    def revision(self, key):
        if key not in self.revisions:
            self.revisions[key] = digest(self.source(key))
        return self.revisions[key]

    def validate(self, payload):
        key = payload['id']
        self.file(key)
        if self.revision(key) != payload['revision']:
            raise Conflict('This CPU file has changed. Download your edits, then reload the saved copy.')
        return key

    def signature(self, key):
        # Include prerequisite and sibling inputs. If an input changes, the
        # earlier result remains in history but stops counting as a current pass.
        required = set()

        def include(target):
            if target in required:
                return
            required.add(target)
            file = self.file(target)
            level = self.levels[target.partition('.')[0]]
            if target == level['id']:
                required.update(item['id'] for item in level['files'])
                deps = level['deps']
            else:
                for dep in file.get('depends', []):
                    include(dep)
                deps = file.get('unit_deps') or level['deps']
            for dep in deps:
                include(str(dep))

        include(key)
        return digest(json.dumps([(k, self.file(k)['path'], self.revision(k), self.file(k)['cases'])
                                  for k in sorted(required)], sort_keys=True))

    def inputs(self):
        # Snapshot before grading, including unsaved-to-profile course files.
        # The runner overlays this set only in its private mount namespace.
        return {file['path']: self.source(key) for key, file in self.files.items()}


def _history(db, work, target):
    sig = work.signature(target)
    rows = db.execute("""SELECT target,selected,reference,status,log,checked,signature
                         FROM cpu_checks WHERE target=? ORDER BY id DESC LIMIT 8""", (target,))
    return [dict(row, current=row['signature'] == sig) for row in rows]


def index(course):
    try:
        root = materials.root()
        levels = materials.catalog(root)
        with _storage(course) as db:
            work = Workspace(db, root, levels)
            passed = set()
            last = db.execute('SELECT target,checked FROM cpu_checks ORDER BY id DESC LIMIT 1').fetchone()
            for target, sig in db.execute("""SELECT DISTINCT target,signature FROM cpu_checks
                                            WHERE selected IS NULL AND reference=0 AND status='passed'"""):
                if target in work.files and target not in passed and work.signature(target) == sig:
                    passed.add(target)
            saved = db.execute('SELECT path,saved FROM cpu_files ORDER BY saved DESC,rowid DESC LIMIT 1').fetchone()
            resume = next((k for k, f in work.files.items() if saved and saved[0] == f['path']), None)
            if last and last[0] in work.files and (
                    not resume or datetime.fromisoformat(last[1]) >= datetime.fromisoformat(saved[1])):
                resume = last[0]
            if resume and resume.split('.')[0] in passed:
                resume = next((s['first']['target'] for s in levels if s['id'] not in passed), resume)
            return dict(available=True, levels=levels, tools=cpu_runner.tools(root),
                        passed=sorted(passed), resume=resume or levels[0]['first']['target'])
    except (Problem, OSError) as error:
        return dict(available=False, message=str(error), levels=[])


def open_file(course, key):
    root = materials.root()
    levels = materials.catalog(root)
    with _storage(course) as db:
        work = Workspace(db, root, levels)
        file = work.file(key)
        result = dict(file=file, level=work.levels[key.partition('.')[0]], source=work.source(key),
                      revision=work.revision(key), edited=file['path'] in work.saved,
                      history=_history(db, work, key))
    result['theory'] = materials.theory(root, file['pdf'])
    return result


def inspect_file(key):
    root = materials.root()
    for level in materials.catalog(root):
        for file in level['files']:
            if file['id'] == key:
                return dict(source=_read(root, file['path']),
                            test=_read(root, file['test'], 512 * 1024) if file.get('test') else '')
    raise Problem('Unknown CPU file.')


def save(course, payload):
    root = materials.root()
    levels = materials.catalog(root)
    text = payload['source']
    if not isinstance(text, str) or '\x00' in text or len(text.encode()) > MAX_FILE:
        raise Problem('Keep the source under 128 KiB with no null bytes.')
    with _storage(course) as db:
        db.execute('BEGIN IMMEDIATE')
        work = Workspace(db, root, levels)
        key = work.validate(payload)
        db.execute('INSERT OR REPLACE INTO cpu_files(path,source,saved) VALUES(?,?,?)',
                   (work.file(key)['path'], text, _now()))
        return dict(revision=digest(text))


def grade(course, payload):
    root = materials.root()
    levels = materials.catalog(root)
    case = payload.get('case')
    reference = payload.get('reference', False)
    whole = payload.get('whole', False)
    if not isinstance(reference, bool) or not isinstance(whole, bool) or (whole and case is not None):
        raise Problem('Invalid grading options.')
    with _storage(course) as db:
        work = Workspace(db, root, levels)
        key = work.validate(payload)
        target = key.partition('.')[0] if whole else key
        file = work.file(target)
        if case is not None and case not in [c['id'] for c in file['cases'] if not c['full']]:
            raise Problem('Choose a quick case from this file.')
        if not any(not c['full'] for c in file['cases']):
            raise Problem('This exercise has no quick cases.')
        sig = work.signature(target)
        sources = work.inputs()
    if not _busy.acquire(blocking=False):
        raise Problem('A CPU check is still running. Let it finish before starting another.')
    try:
        result = cpu_runner.run(root, target, case, reference, sources)
    finally:
        _busy.release()
    with _storage(course) as db:
        db.execute('BEGIN IMMEDIATE')
        current = Workspace(db, root, levels).signature(target) == sig
        run = dict(target=target, selected=case, reference=reference, status=result['status'],
                   signature=sig, log=result['log'][:32768], checked=_now())
        db.execute("""INSERT INTO cpu_checks(target,selected,reference,status,signature,log,checked)
                      VALUES(:target,:selected,:reference,:status,:signature,:log,:checked)""", run)
        return dict(run, current=current)


def change(course, payload):
    if payload['op'] == 'save':
        return save(course, payload)
    if payload['op'] == 'grade':
        return grade(course, payload)
    raise Problem('Unknown CPU workspace operation.')
