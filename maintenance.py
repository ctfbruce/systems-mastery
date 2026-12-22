"""Profile operations and author checks. No learner database needed for validation."""
from pathlib import Path
import shutil
import sqlite3

from training import CATALOGUE, Problem


def copy_profile(source,target):
    src=Path(source).expanduser().resolve()
    dst=Path(target).expanduser().resolve()
    if not (src/'progress.sqlite3').is_file():
        raise Problem('Choose a Systems Mastery profile with progress.sqlite3.')
    if dst.exists() or dst.is_relative_to(src):
        raise Problem('Choose a new directory outside the source. Existing files are never replaced.')
    if any(p.is_symlink() for p in src.rglob('*')):
        raise Problem('Profile contains symbolic links. Back up their targets separately first.')
    # SQLite backup includes committed WAL pages. Copy regular work/draft files
    # separately. Stop editors first for a consistent cross-file snapshot.
    dst.mkdir(mode=0o700,parents=True)
    try:
        for f in src.iterdir():
            if f.name in {'progress.sqlite3','progress.sqlite3-shm','progress.sqlite3-wal','progress.sqlite3-journal'}:
                continue
            if f.is_dir():
                shutil.copytree(f,dst/f.name)
            else:
                shutil.copy2(f,dst/f.name)
        reader=sqlite3.connect((src/'progress.sqlite3').as_uri()+'?mode=ro',uri=True)
        writer=sqlite3.connect(dst/'progress.sqlite3')
        try:
            reader.backup(writer)
            if writer.execute('PRAGMA integrity_check').fetchone()[0]!='ok':
                raise Problem('Backup did not pass integrity check.')
        finally:
            reader.close()
            writer.close()
    except Exception:
        shutil.rmtree(dst)
        raise
    return dst


def validate(grade=False):
    import hdl_runner
    import reading
    import runner
    issues=reading.validate()
    checked=0
    responses=0
    skipped_sv=0
    simulator=grade and hdl_runner.available()
    for k,t in CATALOGUE.items():
        if grade and t['kind']=='response':
            key=t['solution']
            if not runner.assess(t,key)['ok'] or runner.assess(t,key+' extra')['ok']:
                issues.append(f'{k} · incorrect short-answer comparison')
            responses+=1
        if not grade or t['kind'] not in ('code','shell','guest','sv'):
            continue
        if t['kind']=='sv' and not simulator:
            skipped_sv+=1
            continue
        if t['kind']=='guest':
            import os
            if not os.getenv('MASTERY_VM_KERNEL'):
                print(k,'requires a disposable VM kernel. Skipping.')
                continue
        sample=runner.assess(t,t['solution'])
        if not sample['ok']:
            issues.append(f'{k} · reference failed · {sample.get("error","")} {sample.get("diagnostics","")[:200]}')
        if t['starter'].strip():
            trial=runner.assess(t,t['starter'])
            if trial['ok']:
                issues.append(f'{k} · starter passes all checks')
            elif t['origin']=='steps' and (trial.get('error') or not trial.get('results')):
                issues.append(f'{k} · starter needs a runnable counterexample')
        checked+=1
    if issues:
        raise Problem('\n'.join(issues))
    print(len(CATALOGUE),'entries validated,',checked,'executable exercises checked.')
    if skipped_sv:
        print(skipped_sv,'circuit exercises skipped. See docs/systemverilog-tools.md to enable simulation.')
    if responses:
        print(responses,'short answers checked.')

