"""Week one, study history, spacing and learner-owned workspaces."""
import contextlib
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import threading

import coach
import pathways
import missteps
import catalogue
import evidence
from pace import plan
from week.labs_start import LABS as EARLY_LABS
from week.labs_mid import LABS as MID_LABS
from week.labs_end import LABS as LATE_LABS
from week.start import DAYS as START
from week.finish import DAYS as FINISH
from grader import experiment, grade

ROOT = Path(__file__).resolve().parent
DAYS = START + FINISH
TASKS = {t['id']: t for d in DAYS for t in d['tasks']}
TASK_DAY = {t['id']: d['day'] for d in DAYS for t in d['tasks']}
LABS = {**EARLY_LABS, **MID_LABS, **LATE_LABS}
WORKSHOPS = {t['id']: t for labs in LABS.values() for t in labs}
EXERCISES = {**TASKS, **WORKSHOPS}
TASK_DAY.update({t['id']: day for day,labs in LABS.items() for t in labs})
VERSION = 1
INTERVALS = (1, 3, 7, 21, 60)
DAILY_LIMIT = 8
MAX_SOURCE = 32 * 1024
WRITE_LOCK = threading.RLock()
RUN_SLOT = threading.BoundedSemaphore(1)
TITLES = ['Scoreboard', 'Functions', 'Loops', 'Transfer', 'Arrays', 'Fields', 'Final lab']


def storage():
    root = Path(os.environ.get('XDG_DATA_HOME', Path.home() / '.local/share'))
    return Path(os.environ.get('MASTERY_HOME', root / 'systems-mastery')).expanduser().absolute()


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def stamp():
    return dt.datetime.now().astimezone().isoformat(timespec='seconds')


def make_cards():
    cards = {}
    for day in DAYS:
        for quiz in day['review']:
            # Use prompt identity instead of an array position when the deck is reordered.
            k = 'recall-' + digest(quiz['question'])[:16]
            if k in cards:
                raise ValueError('Duplicate review prompt')
            cards[k] = dict(quiz, day=day['day'])
    return cards


CARDS = make_cards()
MAPPING = json.loads((ROOT/'map/ids.json').read_text())
SKILL_IDS = {k:v['id'] for k,v in MAPPING.items()}
DISPLAY = {v:k for k,v in SKILL_IDS.items()}


def validate():
    if [d['day'] for d in DAYS] != list(range(1, 8)):
        raise ValueError('Expected seven study days')
    if len(TASKS) != sum(len(d['tasks']) for d in DAYS):
        raise ValueError('Duplicate exercise ID')
    if set(LABS) != set(range(1, 8)) or len(EXERCISES) != len(TASKS) + sum(map(len,LABS.values())):
        raise ValueError('Missing workshops or duplicate identifiers')
    for d in DAYS:
        # Legacy lesson lengths are relative weights. pace.plan computes actual estimates.
        for b in (1, 2):
            if sum(t['minutes'] for t in d['tasks'] if t['block']==b)!=75:
                raise ValueError(f"Day {d['day']}, block {b} weights must sum to 75")
        if len(d['review']) != 4:
            raise ValueError('Each day needs four recall questions')
        for t in d['tasks'] + LABS[d['day']]:
            if t.get('workshop') and (not t['minutes'] or len(t['repair'])!=3 or not all(t['repair'])):
                raise ValueError(t['id'])
            if t['skill'] not in SKILL_IDS or not re.fullmatch('[a-z0-9-]+',t['id']):
                raise ValueError(t['id'])
            if t['kind'] not in ('code','quiz') or not t['hints'] or not t['explain']:
                raise ValueError(t['id'])
            if t['kind']=='code' and (not t['cases'] or not t['solution']):
                raise ValueError(t['id'])
        for q in d['review']+[t for t in d['tasks'] if t['kind']=='quiz']:
            if not 0<=q['answer']<len(q['choices']):
                raise ValueError(q['question'])


validate()
CATALOGUE = catalogue.build(EXERCISES,TASK_DAY,CARDS)


class Problem(ValueError):
    """A request that requires a correction by the learner."""


class Conflict(Problem):
    """A different editor has changed the current program."""


class Course:
    def __init__(self, home=None, clock=dt.date.today):
        self.home = Path(home or storage())
        self.clock = clock
        self.home.mkdir(mode=0o700, parents=True, exist_ok=True)
        with self.db() as db:
            db.executescript("""
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS attempts (
                  id INTEGER PRIMARY KEY, exercise TEXT NOT NULL, version INT NOT NULL,
                  at TEXT NOT NULL, mode TEXT NOT NULL, ok INT NOT NULL,
                  assisted INT NOT NULL, answer TEXT, result TEXT NOT NULL, seconds INT NOT NULL);
                CREATE INDEX IF NOT EXISTS by_exercise ON attempts(exercise, mode, ok);
                CREATE TABLE IF NOT EXISTS help (
                  exercise TEXT PRIMARY KEY, hints INT NOT NULL DEFAULT 0,
                  solution INT NOT NULL DEFAULT 0);
                CREATE TABLE IF NOT EXISTS reviews (
                  card TEXT PRIMARY KEY, stage INT NOT NULL, due TEXT NOT NULL,
                  misses INT NOT NULL DEFAULT 0);
                CREATE TABLE IF NOT EXISTS warmups (day INT PRIMARY KEY);
                CREATE TABLE IF NOT EXISTS notes (day INT PRIMARY KEY, body TEXT);
                CREATE TABLE IF NOT EXISTS adjustments (
                  day INT PRIMARY KEY, minutes INT NOT NULL, last_id INT NOT NULL);
                CREATE TABLE IF NOT EXISTS map_marks (skill TEXT PRIMARY KEY, level INT, day INT);
            """)
            evidence.migrate(db,CATALOGUE)

    @contextlib.contextmanager
    def db(self):
        db = sqlite3.connect(self.home/'progress.sqlite3', timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def done(db):
        return {r[0] for r in db.execute("SELECT DISTINCT exercise FROM attempts WHERE mode='submit' AND ok=1")}

    @staticmethod
    def first(done):
        return next((k for k in TASKS if k not in done), None)

    def allowed(self,db,k):
        passed=self.done(db)
        self.allowed_cached(k,passed|pathways.covered(db))
        return k in passed

    def allowed_cached(self,k,done):
        if k not in EXERCISES:
            raise Problem('Unknown exercise.')
        if k in WORKSHOPS:
            if not all(t['id'] in done for t in DAYS[TASK_DAY[k]-1]['tasks']):
                raise Problem("Finish this day's guided exercises before entering its workshops.")
            return k in done
        if k not in done and k != self.first(done):
            raise Problem('Finish the preceding exercise first. You can preview the week on Today.')
        return k in done

    def workspace(self,k):
        if k not in EXERCISES or EXERCISES[k]['kind']!='code':
            raise Problem('This exercise has no source file.')
        path = self.home/'work'/k/'main.c'
        with WRITE_LOCK:
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            if not path.exists():
                with path.open('x') as out:
                    out.write(EXERCISES[k]['starter'])
            if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_SOURCE:
                raise Problem('Use a regular main.c file up to 32 KiB.')
        return path

    def save(self,k,text,revision):
        if not isinstance(text,str) or len(text.encode())>MAX_SOURCE or '\0' in text:
            raise Problem('Source must be plain text up to 32 KiB.')
        with self.db() as db:
            self.allowed(db,k)
        with WRITE_LOCK:
            path=self.workspace(k)
            existing=path.read_text()
            if existing!=text:
                if digest(existing)!=revision:
                    raise Conflict('Another editor changed main.c. Copy your draft before reloading the disk version.')
                import tempfile
                with tempfile.NamedTemporaryFile(mode='w',dir=path.parent,delete=False) as f:
                    f.write(text)
                Path(f.name).replace(path)
        return digest(text)

    def state(self):
        with self.db() as db:
            passed=self.done(db)
            optional=pathways.covered(db)-passed
            route=passed|optional
            nxt=self.first(route)
            placement=pathways.placements(db,self.clock(),passed)
            patterns=missteps.patterns(db)
            active=TASK_DAY.get(nxt,7)
            warmed={r[0] for r in db.execute('SELECT day FROM warmups')}
            notes={r['day']:r['body'] for r in db.execute('SELECT * FROM notes')}
            help_seen={r['exercise']:r for r in db.execute('SELECT * FROM help')}
            adjustments={r['day']:r for r in db.execute('SELECT * FROM adjustments')}
            rows=list(db.execute("""SELECT a.id,a.exercise,a.at,a.mode,a.ok,a.assisted,a.seconds,o.verified
                       FROM attempts a LEFT JOIN observations o ON o.attempt=a.id ORDER BY a.id DESC"""))
            queue=coach.recall_queue(db,self.clock(),CARDS)
            future=[r[0] for r in db.execute('SELECT due FROM reviews WHERE due>? ORDER BY due',(self.clock().isoformat(),))]
            marks={DISPLAY[r[0]]:dict(level=r[1],when=r[2]) for r in db.execute('SELECT * FROM map_marks') if r[0] in DISPLAY}
        counts={}
        for r in rows:
            k=r['exercise']
            if r['mode'] not in ('check','submit'):
                continue
            item=counts.setdefault(k,{'attempts':0,'failures':0,'independent':False})
            item['attempts']+=1
            if not r['ok']:
                item['failures']+=1
            if r['mode']=='submit' and r['ok'] and not r['assisted']:
                item['independent']=True
        days=[]
        for d in DAYS:
            tasks=[]
            practice=[]
            unlocked=all(t['id'] in route for t in d['tasks'])
            for t in d['tasks'] + LABS[d['day']]:
                k=t['id']
                item={a:t[a] for a in ('id','title','minutes','skill','block','kind')}
                item.update(done=k in passed, optional=k in optional, assisted=k in help_seen, ready=(k==nxt or k in route))
                item.update(counts.get(k,{}))
                if k in WORKSHOPS:
                    item.update(workshop=True,ready=unlocked)
                    practice.append(item)
                else:
                    tasks.append(item)
            days.append(dict(placement=placement[d['day']],practice=practice,day=d['day'],title=d['title'],goal=d['goal'],label=TITLES[d['day']-1],
                             tasks=tasks,warm=d['day'] in warmed,note=notes.get(d['day'],'')))
        plan(days, [r for r in rows if r['mode'] in ('check','submit') or r['exercise'].startswith('placement-')], adjustments)
        # The ferry is C101's return problem. The bus is the prerequisite
        # checkpoint for arrays and hardware in the middle of this week.
        for skill in {t['skill'] for t in TASKS.values()}:
            linked=[k for k,t in TASKS.items() if t['skill']==skill and k!='ferry']
            if set(linked)<=passed and skill not in marks:
                marks[skill]=dict(level=1,course=True,assisted=any(k in help_seen for k in linked))
        history=[dict(r,title=(CATALOGUE.get(r['exercise']) or {}).get('title','Recall question')) for r in rows[:120]]
        return dict(days=days,optional=len(optional),patterns=patterns,active=active,next=nxt,done=len(passed & TASKS.keys()),total=len(TASKS),
                    labsDone=len(passed & WORKSHOPS.keys()),labsTotal=len(WORKSHOPS),home=str(self.home),
                    queue=queue[:DAILY_LIMIT],due=len(queue),upcoming=future[0] if future else None,
                    attempts=len(rows),history=history,marks=marks,today=str(self.clock()),
                    independent=sum(bool(c['independent']) for k,c in counts.items() if k in TASKS),
                    reviews=sum(r['mode']=='review' for r in rows))

    def programme(self):
        session=self.state()
        with self.db() as db:
            return coach.programme(self,db,CATALOGUE,session)

    def lesson(self, k):
        with self.db() as db:
            complete=self.allowed(db,k)
            row=db.execute("SELECT * FROM help WHERE exercise=?",(k,)).fetchone()
            last=db.execute("SELECT * FROM attempts WHERE exercise=? AND mode IN ('submit','check') ORDER BY id DESC LIMIT 1",(k,)).fetchone()
        t=EXERCISES[k]
        result={a:t[a] for a in ('id','title','theory','prompt','kind','block','minutes','skill','question','choices','starter','harness') if a in t}
        hints=row['hints'] if row else 0
        result.update(hints=t['hints'][:hints],maxHints=len(t['hints']),done=complete,day=TASK_DAY[k])
        if k in WORKSHOPS:
            result.update(workshop=True,repair=t['repair'])
        if complete or row and row['solution']:
            result.update(explain=t['explain'],solution=t.get('solution'),answer=t.get('answer'))
        if t['kind']=='code':
            path=self.workspace(k)
            source=path.read_text()
            result.update(source=source,path=str(path),revision=digest(source),total=len(t['cases']))
        if last:
            result['previous']=json.loads(last['result'])
            if t['kind']=='quiz':
                previous=result['previous']
                result['same']=previous.get('choices')==t['choices'] and previous.get('prompt')==t['prompt']
            else:
                result['same']=result['source']==last['answer']
        return result

    def help(self,k,solution=False):
        with self.db() as db:
            if not self.allowed(db,k):
                if solution and not db.execute("SELECT 1 FROM attempts WHERE exercise=? AND mode IN ('submit','check')",(k,)).fetchone():
                    raise Problem('Make one attempt first. A compiler diagnostic counts.')
                db.execute('INSERT OR IGNORE INTO help(exercise) VALUES(?)',(k,))
                if solution:
                    db.execute('UPDATE help SET solution=1 WHERE exercise=?',(k,))
                else:
                    db.execute('UPDATE help SET hints=min(hints+1,?) WHERE exercise=?',(len(EXERCISES[k]['hints']),k))
        return self.lesson(k)

    def log(self,db,k,mode,assisted,answer,result,seconds,*,task=None,run=None,verified=True):
        task=task or CATALOGUE[k]
        signal=missteps.observe(db,task,result) if verified else None
        at=self.clock().isoformat()+stamp()[10:]
        cur=db.execute('INSERT INTO attempts(exercise,version,at,mode,ok,assisted,answer,result,seconds) VALUES (?,?,?,?,?,?,?,?,?)',
                   (k,task["version"],at,mode,int(result['ok']),int(assisted),answer,json.dumps(result),min(86400,max(int(seconds),0))))

        row=db.execute('SELECT * FROM attempts WHERE id=?',(cur.lastrowid,)).fetchone()
        evidence.index(db,row,task,run,verified)
        if signal:
            db.execute("INSERT INTO diagnostic_signals VALUES(?,?)",(cur.lastrowid,signal))
        return cur.lastrowid

    def try_input(self,k,source,revision,stdin):
        if not isinstance(stdin,str) or len(stdin.encode())>8192:
            raise Problem('Use at most 8 KiB of input.')
        self.save(k,source,revision)
        if not RUN_SLOT.acquire(blocking=False):
            raise Problem('Another check is running. Try again in a few seconds.')
        try:
            return experiment(source,stdin,EXERCISES[k].get('harness',''))
        finally:
            RUN_SLOT.release()

    def attempt(self,k,mode,answer=None,revision=None,seconds=0):
        if mode not in ('check','submit'):
            raise Problem('Choose check or submit.')
        with self.db() as db:
            self.allowed(db,k)
        t=EXERCISES[k]
        if t['kind']=='code':
            if answer is None:
                answer=self.workspace(k).read_text()
            else:
                self.save(k,answer,revision)
            if not RUN_SLOT.acquire(blocking=False):
                raise Problem('Another check is running. Try again in a few seconds.')
            try:
                result=grade(answer,t['cases'],t.get('harness',''),reducer=missteps.reducer(t))
            finally:
                RUN_SLOT.release()
        else:
            if type(answer)!=int or not 0<=answer<len(t['choices']):
                raise Problem('Choose an answer first.')
            result=dict(ok=answer==t['answer'],selection=answer,question=t['question'],
                        choices=t['choices'],prompt=t['prompt'])
            if result['ok']:
                result['explain']=t['explain']
        with self.db() as db:
            db.execute('BEGIN IMMEDIATE')
            assisted=bool(db.execute('SELECT 1 FROM help WHERE exercise=?',(k,)).fetchone())
            self.log(db,k,mode,assisted,answer,result,seconds)
            if k in TASKS and mode=='submit' and result['ok']:
                self.schedule_if_complete(db,TASK_DAY[k])
        return result

    def schedule_if_complete(self,db,day):
        route=self.done(db)|pathways.covered(db)
        if all(t['id'] in route for t in DAYS[day-1]['tasks']):
            tomorrow=str(self.clock()+dt.timedelta(days=1))
            for key,q in CARDS.items():
                if q['day']==day:
                    db.execute('INSERT OR IGNORE INTO reviews(card,stage,due) VALUES(?,0,?)',(key,tomorrow))

    def review(self,k,answer=None):
        if k not in CARDS:
            raise Problem('Unknown card.')
        q=CARDS[k]
        with self.db() as db:
            db.execute('BEGIN IMMEDIATE')
            row=db.execute('SELECT * FROM reviews WHERE card=? AND due<=?',(k,str(self.clock()))).fetchone()
            if not row:
                raise Problem('This card is no longer due.')
            if answer is None:
                return {a:q[a] for a in ('question','choices','day')}
            if type(answer)!=int or not 0<=answer<len(q['choices']):
                raise Problem('Choose one of the options.')
            ok=q['answer']==answer
            stage=min(row['stage']+1,len(INTERVALS)-1) if ok else 0
            due=coach.spacing(db,k,self.clock(),ok,stage,row['misses'],INTERVALS)
            db.execute('UPDATE reviews SET stage=?,due=?,misses=misses+? WHERE card=?',(stage,due,int(not ok),k))
            result=dict(ok=ok,answer=q['answer'],explain=q['explain'],due=due,question=q['question'],choices=q['choices'])
            self.log(db,k,'review',False,answer,result,0)
        return result

    def adjust(self,day,minutes):
        if type(day)!=int or day not in range(1,8):
            raise Problem('Unknown session.')
        if minutes is not None and (type(minutes)!=int or not 0<=minutes<=1440):
            raise Problem('Choose a whole number of minutes between 0 and 1440.')
        with self.db() as db:
            db.execute('BEGIN IMMEDIATE')
            if minutes is None:
                db.execute('DELETE FROM adjustments WHERE day=?',(day,))
            else:
                last=db.execute('SELECT COALESCE(MAX(id),0) FROM attempts').fetchone()[0]
                db.execute('INSERT OR REPLACE INTO adjustments VALUES(?,?,?)',(day,minutes,last))

    def warmup(self,day):
        if type(day)!=int or day not in range(1,8):
            raise Problem('Unknown session.')
        with self.db() as db:
            db.execute('INSERT OR IGNORE INTO warmups VALUES(?)',(day,))

    def note(self,day,body):
        if type(day)!=int or day not in range(1,8) or not isinstance(body,str) or len(body)>3000:
            raise Problem('Use at most 3,000 characters for your note.')
        with self.db() as db:
            db.execute('INSERT OR REPLACE INTO notes VALUES(?,?)',(day,body))

    def map_marks(self,marks):
        if not isinstance(marks,dict):
            raise Problem('Expected a map progress file.')
        with self.db() as db:
            for k,v in marks.items():
                if k in SKILL_IDS and v is None:
                    db.execute('DELETE FROM map_marks WHERE skill=?',(SKILL_IDS[k],))
                elif (k in SKILL_IDS and isinstance(v,dict) and type(v.get('level'))==int and 0<=v['level']<=5
                      and type(v.get('when'))==int and 0<=v['when']<999999):
                    db.execute('INSERT OR REPLACE INTO map_marks VALUES(?,?,?)',(SKILL_IDS[k],v['level'],v['when']))
                else:
                    raise Problem('Invalid self-assessment entry.')

    def reflections(self):
        with self.db() as db:
            return [dict(r) for r in db.execute('SELECT * FROM reflections ORDER BY day DESC')]

    def reflect(self,p):
        body=p['body']
        if not isinstance(body,str) or len(body)>5000:
            raise Problem('Keep this note under 5,000 characters.')
        day=str(self.clock())
        with self.db() as db:
            db.execute('BEGIN IMMEDIATE')
            old=db.execute('SELECT revision FROM reflections WHERE day=?',(day,)).fetchone()
            rev=old[0] if old else 0
            if day!=p['day'] or rev!=p['revision']:
                raise Conflict('A newer reflection exists or the day changed. Copy your draft before reloading.')
            db.execute('INSERT OR REPLACE INTO reflections VALUES(?,?,?)',(day,body,rev+1))
            return dict(revision=rev+1)

    def archive(self,offset):
        with self.db() as db:
            rows=db.execute("""SELECT a.id,a.at,a.mode,a.ok,a.assisted,a.exercise,a.version,o.verified
                    FROM attempts a LEFT JOIN observations o ON o.attempt=a.id
                    ORDER BY a.id DESC LIMIT 120 OFFSET ?""",(max(0,offset),))
            return [dict(r,title=CATALOGUE.get(r['exercise'],{}).get('title',r['exercise'])) for r in rows]

    def snapshot(self,n):
        with self.db() as db:
            row=db.execute("""SELECT a.*,o.legacy,o.run,o.verified,o.counted,d.body FROM attempts a
                         LEFT JOIN observations o ON a.id=o.attempt LEFT JOIN definitions d ON d.hash=o.definition
                         WHERE a.id=?""",(n,)).fetchone()
        if not row:
            raise Problem('No such attempt.')
        obj=dict(row)
        task=json.loads(obj['body']) if obj['body'] else {}
        del obj['body']
        obj['title']=task.get('title',obj['exercise'])
        obj['prompt']=task.get('prompt','')
        obj['result']=json.loads(obj['result'])
        if obj['mode']=='review' or task.get('kind',EXERCISES.get(obj['exercise'],{}).get('kind'))=='quiz':
            obj['answer']=int(obj['answer'])
        return obj
