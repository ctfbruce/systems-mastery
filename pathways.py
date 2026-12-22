"""Small verified shortcuts, linked to the exact attempt that earned them."""
from datetime import timedelta
import json
from functools import lru_cache

from catalogue import SKILLS, ROOT, TOPICS, LANES, lecture_path
from week.challenges import CHECKS

MIGRATION = (
    "ALTER TABLE drafts ADD COLUMN prediction TEXT",
    '''CREATE TABLE placements(day INTEGER PRIMARY KEY, attempt INTEGER UNIQUE,
           draft INTEGER UNIQUE, scheduled TEXT, optional TEXT)''',
    '''CREATE TABLE recognition(id INTEGER PRIMARY KEY, card TEXT, body TEXT,
           started INTEGER, prediction TEXT, choice INTEGER, finished INTEGER, day TEXT)''',
    '''CREATE UNIQUE INDEX one_open_round ON recognition((1)) WHERE finished IS NULL''',
    '''CREATE TABLE diagnostic_signals(attempt INTEGER PRIMARY KEY, family TEXT)''',
)


def covered(db):
    return {k for row in db.execute('SELECT optional FROM placements') for k in json.loads(row[0])}


def placements(db, today, passed):
    records={r['day']:r for r in db.execute('SELECT * FROM placements')}
    drafts={k:num for k,num in db.execute('''SELECT exercise,max(id) FROM drafts
            WHERE NOT closed AND exercise LIKE 'placement-%' GROUP BY exercise''')}
    result={}
    for t in CHECKS:
        day=t['day']
        row=records.get(day)
        info=dict(title=t['title'],id=t['id'],draft=drafts.get(t['id']),minutes=t['minutes'],
                  replaces=[k for k in t['replaces'] if k not in passed])
        if row:
            review=f'revisit-{day}'
            done=db.execute("""SELECT max(EXISTS(SELECT 1 FROM facets f
                       JOIN observations o ON o.attempt=f.attempt
                       JOIN drafts d ON o.run=('draft:'||d.id)
                       WHERE f.attempt=a.id AND f.dimension='transfer' AND d.kind='delayed'))
                       FROM attempts a WHERE exercise=? AND ok AND NOT assisted
                       AND mode='practice' AND substr(at,1,10)>=?""",(review,row['scheduled'])).fetchone()[0]
            info.update(optional=json.loads(row['optional']),scheduled=row['scheduled'],
                        draft=row['draft'],finished=True,review=review,returned=done is not None,retained=bool(done),
                        due=done is None and row['scheduled']<=str(today))
        result[day]=info
    return result


def start(course,db,t):
    from training import Problem,TASK_DAY
    day=t['day']
    r=placements(db,course.clock(),course.done(db))[day]
    if t['origin']=='diagnostic':
        active=TASK_DAY.get(course.first(course.done(db)|covered(db)))
        if day!=active:
            raise Problem('Try the diagnostic on the current course day.')
        if r['draft']:
            return r['draft']
    else:
        if not r.get('due'):
            raise Problem('This changed problem opens on its scheduled review day.')
        draft=db.execute('SELECT id FROM drafts WHERE exercise=? AND NOT closed',(t['id'],)).fetchone()
        if draft:
            return draft[0]
    return None


def finish(course,db,t,result,num):
    """Called inside the same transaction as an accepted diagnostic submission."""
    from training import TASK_DAY, CATALOGUE
    passed=course.done(db)
    current=TASK_DAY.get(course.first(passed|covered(db)))
    day=t['day']
    if current!=day or t['version']!=CATALOGUE[t['id']]['version']:
        return
    optional=[] if result['assisted'] else [k for k in t['replaces'] if k not in passed]
    due=str(course.clock()+timedelta(days=7))
    db.execute('INSERT INTO placements VALUES(?,?,?,?,?)',
               (day,result['attempt'],num,due,json.dumps(optional)))
    course.schedule_if_complete(db,day)
    result.update(optional=optional,scheduled=due)


def probe(db,d,t,p):
    """One hint then a prediction before the second explanation. Reveal is opt-in."""
    from training import Problem
    if d['hints']==0:
        if not db.execute("SELECT 1 FROM observations WHERE run=?",(f"draft:{d['id']}",)).fetchone():
            raise Problem('Try the exercise first or choose the guided route.')
    elif d['hints']==1:
        raw=p.get('prediction')
        if not isinstance(raw,str) or not 0<len(raw.strip())<=100:
            raise Problem('Make a short prediction first.')
        db.execute('UPDATE drafts SET prediction=? WHERE id=?',(raw.strip(),d['id']))


def info(d,t):
    item=dict(day=t['day'],replaces=t['replaces'])
    if d['hints']:
        item['question']=t['question']
    if d['hints']>1:
        item['prediction']=d['prediction']
        item['answer']=t['prediction']
        item['matched']=d['prediction'].casefold().split()==t['prediction'].casefold().split()
    return item


@lru_cache(maxsize=None)
def bank(name):
    return json.loads((ROOT/'content'/(name+'.json')).read_text())


def connections(db,topic=None):
    """Only refer to a particular encounter when the source skill was verified."""
    from catalogue import DISPLAY
    prior={}
    for row in db.execute("""SELECT f.skill,a.at,a.id,f.dimension,a.exercise,a.assisted FROM facets f
        JOIN attempts a ON f.attempt=a.id JOIN observations o ON a.id=o.attempt
        WHERE o.verified AND o.counted AND a.ok AND (NOT a.assisted OR a.exercise LIKE 'bench-c%'
            OR a.exercise GLOB 'step-[cks][0-9]*')
        AND f.dimension IN ('implementation','diagnosis','tracing','understanding')
        ORDER BY f.dimension='implementation',a.id"""):
        prior[DISPLAY.get(row['skill'])]=row
    out=[]
    for bridge in bank('bridges'):
        skill,target=bridge['from'],bridge['to']
        if topic and topic!=target:
            continue
        src=prior.get(skill)
        item=dict(bridge,sourceName=SKILLS[skill],targetName=TOPICS[target]['title'],
                  route=('lecture/' if lecture_path(target) else 'map/')+target)
        if src:
            item.update(date=src['at'][:10],attempt=src['id'],dimension=src['dimension'],
                        guided=src['exercise'].startswith('bench-c') or bool(src['assisted']))
        out.append(item)
    return sorted(out,key=lambda x:x.get('attempt',0),reverse=True)


SUBJECT_FILES={k:v[0] for k,v in LANES.items()}


def builds(catalogue):
    """Executable contracts by topic, including ordinary exercises without a lecture link."""
    choices={}
    for task in catalogue.values():
        if task['kind'] not in ('code','shell','sv') or task['origin'] in ('diagnostic','return','skill','build','lab','contest'):
            continue
        if task['origin']=='steps' and (not task['project'] or task['kind']!='sv'):
            continue
        for topic in {s[:4] for s,dims in task['evidence'].items()
                      if set(dims).intersection(('implementation','diagnosis'))}:
            choices.setdefault(topic,[]).append(task)
    return choices


def primary_checks(catalogue):
    """Use the same exercise for the chapter, its editor and its delayed variant."""
    first = {'L101': 'two-words', 'H102': 'pair-kind', 'A101': 'lab-5-streak',
             'A119': 'step-count', 'C111': 'two-objects'}
    result = {}
    for key, tasks in builds(catalogue).items():
        choices = [t for t in tasks if not t.get('transferFrom')]
        if choices:
            result[key] = min(choices, key=lambda t: (first.get(key) != t['id'],
                              t.get('lecture') != key, t['minutes'], t['id']))['id']
    return result


def study_progress(rows,catalogue):
    """Advance practice through completed work. This never grants a skill.

    Self-checked projects bridge only topics without an executable contract.
    A correct guided build opens the next topic even while a cold test is due.
    """
    contracts=builds(catalogue)
    studied=set()
    foundations={'C101':set(),'C102':set()}
    applied={'C101':{'C101.4','C101.6','C101.8'},'C102':{'C102.3','C102.4','C102.5'}}
    for r in rows:
        key=r['exercise']
        task=catalogue.get(key)
        if not task or task['origin'] in ('skill','lab','contest'):
            continue
        if task['origin']=='steps' and (not task['project'] or task['unit'].startswith('K')):
            continue
        if key.startswith('challenge-') and r['mode']=='practice':
            topic=key.removeprefix('challenge-').upper()
            # Preserve study unlocked by a project before its first graded lab.
            # It still grants no verified skill or practical credit.
            if (r['version']==task.get('legacyStudyVersion') or
                    (topic not in contracts and r['version']==task['version'])):
                studied.add(topic)
        elif (r['version']==task['version'] and r['counted'] and r['ok']
              and task['kind'] in ('code','shell','sv')):
            if task['origin'] in ('steps','build'):
                studied.add(task['stepTopic'])
                continue
            for skill,dim in r['facets']:
                if dim not in ('implementation','diagnosis'):
                    continue
                topic=skill[:4]
                if topic in foundations:
                    foundations[topic].add(skill)
                    if len(foundations[topic])<2 or foundations[topic].isdisjoint(applied[topic]):
                        continue
                studied.add(topic)

    @lru_cache(None)
    def ready(k):
        return all(q in studied and ready(q) for q in TOPICS[k]['requires'])
    return studied,[k for k in TOPICS if ready(k)]


def reading_frontier(rows,catalogue):
    studied,ready=study_progress(rows,catalogue)
    return [k for k in ready if k not in studied]


def introduction(db,course,k):
    """Two authored changes of perspective, followed by a project or a graded build."""
    import coach
    import evidence
    from training import CATALOGUE
    rows=evidence.events(db)
    state=coach.aggregate(rows,course.clock(),CATALOGUE)
    practical={s for (s,d),f in state.items() if s.startswith(k+'.') and d in
               ('diagnosis','implementation') and f['status'] in coach.POSITIVE}
    tasks=builds(CATALOGUE).get(k,[])
    solved={r['exercise'] for r in rows if r['ok'] and r['counted'] and
            CATALOGUE.get(r['exercise'],{}).get('version')==r['version']}
    # Reserve unseen changes for delayed, blind attempts.
    tasks=[t for t in tasks if not t.get('transferFrom')] or tasks
    def priority(t):
        missing=sum(s.startswith(k+'.') and s not in practical for s in t['evidence'])
        return (t['id'] in solved, k=='A119' and t['id']!='step-count',
                k=='H102' and t['id']!='pair-kind', k=='L101' and t['id']!='two-words',
                t['skill'][:4]!=k, -missing, t.get('lecture')!=k, t['minutes'])
    build=min(tasks,key=priority) if tasks else None
    repeated=any(r['exercise']=='challenge-'+k.lower() and r['mode']=='practice' for r in rows)
    project=('return-' if repeated else 'challenge-')+k.lower()
    return dict(steps=bank('openers-'+SUBJECT_FILES[k[0]])[k],covered=len(practical),
                independent=CATALOGUE[project]['prompt'],project=project,
                guided=bool(build and build.get('guided')),
                build=build['id'] if build else None,buildTitle=build['title'] if build else None)
