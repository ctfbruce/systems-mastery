"""Discover authored Markdown on demand. Never import or execute companion files."""
import json
import re
from pathlib import Path
from catalogue import TOPICS, PILOTS, SUBJECTS, ROOT, lecture_path, freeze
from training import CATALOGUE, Problem, Conflict, stamp
from lesson_theory import THEORY
import studio
import pathways
import guided


def library(course):
    from progression import lab_progress, lesson_ids, paired_unit
    with course.db() as db:
        passed=lab_progress(db)
        seen={r['topic']:dict(section=r['section'],marks=json.loads(r['marks']),updated=r['updated'])
              for r in db.execute('SELECT topic,section,marks,updated FROM reading')}
    items={}
    for k,t in TOPICS.items():
        path=lecture_path(k)
        if path:
            with path.open(encoding='utf8') as f:
                title=f.readline().strip().lstrip('# ').split(' · ',1)[-1]
            items[k]=dict(title=title,topic=t['title'],pilot=PILOTS.get(k),requires=t['requires'],
                          reading=seen.get(k),**guided.links(k))
            if paired_unit(k):
                sequence=lesson_ids()[k]
                if k in passed:
                    sequence=sequence[sequence.index(k):]
                items[k]['paired']=next((item for item in sequence if item not in passed), k)
    return dict(items=items,subjects=SUBJECTS)


def article(course,k):
    if k not in TOPICS or not (path:=lecture_path(k)):
        raise Problem('Lecture unavailable.')
    from progression import lab_progress, paired_unit
    from guided.paired import context
    with course.db() as db:
        lesson=context(k, lab_progress(db)) if paired_unit(k) else {}
        bridges=pathways.connections(db,k)
        intro=pathways.introduction(db,course,k)
        r=db.execute("SELECT * FROM reading WHERE topic=?",(k,)).fetchone()
        drafts={x['definition']:x for x in db.execute(
            "SELECT definition,id,revision,source FROM drafts WHERE kind='inline' AND closed=0")}
        previous={x['definition']:x for x in db.execute(
            """SELECT definition,id,hints,revealed,closed FROM drafts
               WHERE exercise LIKE ? AND (closed OR NOT blind) ORDER BY id""",
            ('skill-'+k.lower()+'-%',))}
    checks=[]
    skills=[]
    for t in CATALOGUE.values():
        if t['origin']=='skill' and t['skill'].startswith(k+'.'):
            item={a:t[a] for a in ('id','skill','title','type','minutes','scope')}
            copy=previous.get(freeze(t)[0])
            if copy:
                item['status']=('In progress' if not copy['closed'] else
                                'Passed with support' if copy['hints'] or copy['revealed']
                                else 'Passed without hints')
            skills.append(item)
        if t.get('lecture')!=k or t.get('transferFrom'):
            continue
        check={a:t[a] for a in ('id','kind','title','skill','prompt','choices','starter','harness','minutes','prelude','guided','examples') if a in t}
        if t.get('privateChecks'):
            check.pop('harness',None)
        key,_=freeze(t)
        check['key']=key
        if key in drafts:
            d=drafts[key]
            check.update(copy=d['id'],revision=d['revision'],starter=d['source'])
        checks.append(check)
    from progression import checks as paired_checks
    return dict(intro=intro,pairedCheck=paired_checks().get(k),lessonTheory=THEORY.get(k),**lesson,
                bridges=bridges,topic=k,title=TOPICS[k]['title'],body=path.read_text(),pilot=PILOTS.get(k),
                requires=TOPICS[k]['requires'],related=[a for a,t in TOPICS.items() if k in t['requires']],
                checks=checks,skillChecks=sorted(skills,key=lambda t:int(t['skill'].split('.')[1])),
                section=r['section'] if r else '',marks=json.loads(r['marks']) if r else [],
                notes=r['notes'] if r else '',revision=r['revision'] if r else 0)


def note(course,p):
    k=p['topic']
    if k not in TOPICS or len(p['section'])>300 or not isinstance(p['notes'],str) or len(p['notes'])>24000 or not isinstance(p['marks'],list) or len(p['marks'])>250 or any(not isinstance(s,str) or len(s)>300 for s in p['marks']):
        raise Problem('Check the note and bookmarks.')
    with course.db() as db:
        db.execute('BEGIN IMMEDIATE')
        rev=db.execute("SELECT revision FROM reading WHERE topic=?",(k,)).fetchone()
        if (rev[0] if rev else 0)!=p['revision']:
            raise Conflict('This lecture changed in another tab. Copy your notes before reloading.')
        db.execute('INSERT OR REPLACE INTO reading VALUES(?,?,?,?,?,?)',(k,p['section'],p['notes'],
            json.dumps(p['marks']),p['revision']+1,stamp()))
        if p.get('seconds'):
            db.execute('INSERT INTO activity(day,kind,ref,seconds) VALUES(?,?,?,?)',
                       (str(course.clock()),'Reading',k,max(0,min(180,int(p['seconds'])))))
    return dict(revision=p['revision']+1)


def companion(name):
    nested={'Makefile':'C111','archive.h':'C120','client.c':'C120','relay.c':'C122','pipeline.c':'C123'}
    if name in nested:
        base=ROOT/'lectures/c/examples'/nested[name]
    elif name=='README.md':
        base=ROOT/'lectures/linux'
    else:
        base=ROOT/('lectures/c/checks' if name.startswith('C') else 'lectures/linux/examples')
    f=base/name
    if not re.fullmatch(r'(?:[\w-]+\.(?:c|sh|h|txt)|Makefile|README\.md)',name) or not f.is_file() or f.is_symlink() or f.stat().st_size>131072:
        raise Problem('Example unavailable.')
    return dict(name=name,body=f.read_text())


def validate():
    problems=[]
    for k in TOPICS:
        path=lecture_path(k)
        if not path:
            continue
        raw=path.read_text()
        if not raw.startswith('# '+k+' '):
            problems.append(f'{path.name} · identifier mismatch')
        if raw.count('<details>')!=raw.count('</details>'):
            problems.append(f'{path.name} · unbalanced details')
        for href in re.findall(r'\]\(([^ )]+)',raw):
            if href.startswith('#steps/'):
                target=href.removeprefix('#steps/')
                if CATALOGUE.get(target,{}).get('origin') not in ('steps','build'):
                    problems.append(f'{k} · unknown lesson {href}')
            if href.startswith(('https://','http://','#')):
                continue
            target=(path.parent/href.split('#')[0]).resolve()
            if not target.is_relative_to(ROOT) or not target.is_file():
                problems.append(f'{k} · broken link {href}')
    return problems

