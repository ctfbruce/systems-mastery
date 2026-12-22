"""One blind 90-second decision at a time. Only the selected strategy is graded."""
from datetime import date, timedelta
import json
import secrets
import time
from pathways import bank
from catalogue import SKILLS
from training import Problem, Conflict


def public(row):
    card=json.loads(row['body'])
    base=dict(id=row['id'],started=row['started'],prompt=card['prompt'],follow=card['follow'],
              prediction=row['prediction'])
    if row['prediction'] is not None:
        base.update(choices=card['choices'])
    if row['finished'] is not None:
        base.update(day=row['day'],elapsed=row['finished']-row['started'],answer=card['answer'],
                    choice=row['choice'],why=card['why'],example=card['example'],skill=card['skill'],
                    name=SKILLS[card['skill']],ok=row['choice']==card['answer'])
    return base


def due(card,history,today):
    prior=history.get(card['id'],[])
    if not prior:
        return 0
    # Reconstruct due dates from the log, including histories created before
    # the fix. An extra drill cannot advance or defer an existing review.
    intervals=(1,3,7,21,60)
    stage=0
    scheduled=None
    for answer in reversed(prior):
        day=date.fromisoformat(answer['day'])
        if not answer['ok']:
            stage=0
            scheduled=day+timedelta(days=1)
        elif scheduled is None or day>=scheduled:
            scheduled=day+timedelta(days=intervals[stage])
            stage=min(stage+1,len(intervals)-1)
    return (today-scheduled).days


def draw(db,course,mix):
    from training import TASK_DAY
    from pathways import covered
    from catalogue import DISPLAY
    from collections import defaultdict
    history=defaultdict(list)
    for r in db.execute('SELECT * FROM recognition WHERE finished IS NOT NULL ORDER BY id DESC'):
        history[r['card']].append(public(r))
    known={DISPLAY.get(r[0],'')[:4] for r in db.execute("""
        SELECT DISTINCT f.skill FROM facets f JOIN observations o ON o.attempt=f.attempt
        JOIN attempts a ON a.id=f.attempt WHERE o.counted AND a.ok AND
        (NOT a.assisted OR a.exercise GLOB 'step-[cs][0-9]*')""")}
    known.update(r[0] for r in db.execute('SELECT topic FROM reading'))
    known.add('C101')
    if TASK_DAY.get(course.first(course.done(db)|covered(db)),8)>=5:
        known.add('C102')
    cards=[c for c in bank('recognition') if mix or c['skill'][:4] in known or
           (c['id'] in history and due(c,history,course.clock())>=0)]
    def rank(c):
        past=history.get(c['id'])
        late=due(c,history,course.clock())
        # Misses return tomorrow. Draw unseen material before recycling an early card.
        return (3 if past and late>=0 and not past[0]['ok'] else 2 if late>=0 else 1,
                late if late>=0 else -past[0]['id'],secrets.randbits(24))
    c=dict(max(cards,key=rank))
    order=list(range(len(c['choices'])))
    secrets.SystemRandom().shuffle(order)
    c.update(answer=order.index(c['answer']),choices=[c['choices'][i] for i in order])
    return c


def overview(course):
    with course.db() as db:
        row=db.execute('SELECT * FROM recognition WHERE finished IS NULL').fetchone()
        recent=db.execute('SELECT * FROM recognition WHERE finished IS NOT NULL ORDER BY id DESC LIMIT 12')
        return dict(current=public(row) if row else None,history=[public(r) for r in recent],
                    total=len(bank('recognition')))


def change(course,p):
    with course.db() as db:
        db.execute('BEGIN IMMEDIATE')
        r=db.execute('SELECT * FROM recognition WHERE finished IS NULL').fetchone()
        op=p.get('op')
        now=int(time.time())
        if op=='start':
            if r:
                return public(r)
            c=draw(db,course,p.get('mix') is True)
            num=db.execute('INSERT INTO recognition(card,body,started) VALUES(?,?,?)',
                           (c['id'],json.dumps(c),now)).lastrowid
        else:
            if not r or type(p.get('id')) is not int or p['id']!=r['id']:
                raise Conflict('Reload your round to see the latest answer.')
            num=r['id']
            if op=='predict' and r['prediction'] is None:
                text=p.get('text')
                if not isinstance(text,str) or not 0<len(text.strip())<=1200:
                    raise Problem('Write a short idea or describe where you got stuck.')
                db.execute('UPDATE recognition SET prediction=? WHERE id=?',(text.strip(),num))
            elif op=='answer' and r['prediction'] is not None:
                n=p.get('choice')
                if type(n)!=int or n not in range(len(json.loads(r['body'])['choices'])):
                    raise Problem('Choose the most defensible approach.')
                now=max(now,r['started'])
                db.execute('UPDATE recognition SET choice=?,finished=?,day=? WHERE id=?',
                           (n,now,str(course.clock()),num))
                db.execute('INSERT INTO activity(day,kind,ref,seconds) VALUES(?,?,?,?)',
                           (str(course.clock()),'Recognition',r['card'],min(now-r['started'],90)))
            else:
                raise Conflict('Reload the round before continuing.')
        return public(db.execute('SELECT * FROM recognition WHERE id=?',(num,)).fetchone())
