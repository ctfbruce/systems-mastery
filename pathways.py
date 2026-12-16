"""Small verified shortcuts, linked to the exact attempt that earned them."""
from datetime import timedelta
import json
from functools import lru_cache

from catalogue import SKILLS, ROOT, TOPICS, lecture_path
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
            done=db.execute("""SELECT 1 FROM attempts WHERE exercise=? AND ok AND NOT assisted
                       AND mode='practice' AND substr(at,1,10)>=?""",(review,row['scheduled'])).fetchone()
            info.update(optional=json.loads(row['optional']),scheduled=row['scheduled'],
                        draft=row['draft'],finished=True,review=review,retained=bool(done),
                        due=not done and row['scheduled']<=str(today))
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


@lru_cache(maxsize=6)
def bank(name):
    return json.loads((ROOT/'content'/(name+'.json')).read_text())


def connections(db,topic=None):
    """Only refer to a particular encounter when the source skill was verified."""
    from catalogue import DISPLAY
    prior={}
    for row in db.execute("""SELECT f.skill,a.at,a.id,f.dimension FROM facets f
        JOIN attempts a ON f.attempt=a.id JOIN observations o ON a.id=o.attempt
        WHERE o.verified AND o.counted AND a.ok AND NOT a.assisted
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
            item.update(date=src['at'][:10],attempt=src['id'],dimension=src['dimension'])
        out.append(item)
    return sorted(out,key=lambda x:x.get('attempt',0),reverse=True)


SUBJECT_FILES={'C':'c','A':'algorithms','L':'linux','H':'hardware'}


def builds(catalogue):
    """Executable contracts by topic, including ordinary exercises without a lecture link."""
    choices={}
    for task in catalogue.values():
        if task['kind'] not in ('code','shell') or task['origin'] in ('diagnostic','return'):
            continue
        for topic in {s[:4] for s,dims in task['evidence'].items()
                      if set(dims).intersection(('implementation','diagnosis'))}:
            choices.setdefault(topic,[]).append(task)
    return choices


def reading_frontier(rows,catalogue):
    """Reading can advance without granting verified skill or unlocking graded prerequisites."""
    contracts=builds(catalogue)
    studied=set()
    for r in rows:
        key=r['exercise']
        if key not in catalogue or r['version']!=catalogue[key]['version']:
            continue
        if key.startswith('challenge-') and r['mode']=='practice':
            topic=key.removeprefix('challenge-').upper()
            if topic not in contracts:
                studied.add(topic)
        elif r['counted'] and r['ok'] and not r['assisted'] and catalogue[key]['kind'] in ('code','shell'):
            studied.update(s[:4] for s,d in r['facets'] if d in ('implementation','diagnosis'))

    @lru_cache(None)
    def ready(k):
        return all(q in studied and ready(q) for q in TOPICS[k]['requires'])
    return [k for k in TOPICS if k not in studied and ready(k)]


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
    solved={r['exercise'] for r in rows if r['ok'] and r['counted'] and not r['assisted']}
    def priority(t):
        missing=sum(s.startswith(k+'.') and s not in practical for s in t['evidence'])
        return (t['id'] in solved, -missing, t.get('lecture')!=k, t['minutes'])
    build=min(tasks,key=priority) if tasks else None
    repeated=any(r['exercise']=='challenge-'+k.lower() and r['mode']=='practice' for r in rows)
    project=('return-' if repeated else 'challenge-')+k.lower()
    return dict(steps=bank('openers-'+SUBJECT_FILES[k[0]])[k],covered=len(practical),
                independent=CATALOGUE[project]['prompt'],project=project,
                build=build['id'] if build else None,buildTitle=build['title'] if build else None)
