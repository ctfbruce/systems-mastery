"""Clean practice copies, interruption-free challenge offers and versioned attempts."""
from datetime import datetime
import json
import secrets
from statistics import median
import time

import catalogue
import coach
import evidence
import pathways
from grader import grade, experiment
from training import CATALOGUE, Problem, Conflict, MAX_SOURCE, stamp

TIMERS={'Quick draw':45,'Speed round':300,'Investigation':720,'Wildcard':1500}
RULE_MINUTE = 35


def menu(course):
    with course.db() as db:
        p=coach.profile(course,db,CATALOGUE)
        drafts=[dict(r) for r in db.execute('SELECT id,exercise,born,closed,blind,timer FROM drafts ORDER BY id DESC')]
    return dict(tasks=p['deck'],settings=p['settings'],subjects=catalogue.SUBJECTS,skills=catalogue.SKILLS,
                topics={k:t['title'] for k,t in catalogue.TOPICS.items()},drafts=drafts)


def offer(course,forced=False):
    with course.db() as db:
        freq=coach.prefs(db)['frequency']
        if not forced and (freq=='Off' or secrets.randbelow({'Rare':12,'Occasional':5,'Often':1}[freq])):
            return {}
        p=coach.profile(course,db,CATALOGUE)
        groups={k:[] for k in TIMERS}
        for t in p['deck']:
            if t['origin'] in ('steps','build','lab','contest') or t['reserved'] or not t['ready'] or t['kind'] not in ('quiz','response','code','shell') or t['minutes']>30:
                continue
            group=('Quick draw' if t['kind']=='quiz' else 'Speed round' if t['minutes']<=5
                   else 'Investigation' if t['minutes']<=15 else 'Wildcard')
            if group=='Speed round' and not t['independent'] and t['type']!='Debugging':
                continue
            if t['last']==str(course.clock()) and not forced:
                continue
            groups[group].append(t)
        choices=[g for g in groups if groups[g]]
        if not choices:
            return {}
        group=secrets.choice(choices)
        t=secrets.choice(groups[group][:6])
        return dict(group=group,id=t['id'],timer=TIMERS[group],last=t['last'])


def begin(course,p):
    task=CATALOGUE.get(p['id'])
    if not task:
        raise Problem('Unknown exercise.')
    timer=task['minutes']*60 if task.get('clocked') else TIMERS.get(p.get('group'))
    with course.db() as db:
        db.execute('BEGIN IMMEDIATE')
        if task['origin'] in ('diagnostic','return'):
            previous=pathways.start(course,db,task)
            if previous:
                return dict(id=previous)
            p=dict(blind=task['origin']=='return')
            timer=None
        if task.get('transferFrom'):
            resume=db.execute("SELECT id FROM drafts WHERE exercise=? AND kind='delayed' AND NOT closed",
                              (task['id'],)).fetchone()
            if resume:
                return dict(id=resume[0])
        source='' if p.get('blank') else task.get('starter','')
        key=evidence.remember(db,task)
        if p.get('lesson'):
            from progression import paired_id
            from guided.paired import KEEP_SOURCE
            item=p['lesson']
            if (not isinstance(item, str) or paired_id(item)!=task['id'] or task.get('transferFrom')
                    or timer or p.get('blind') or p.get('inline') or p.get('blank')):
                raise Problem('Choose a lesson with a paired exercise.')
            if task['id'] not in KEEP_SOURCE and task['origin']!='lab':
                source=''
            if not p.get('retry'):
                previous=db.execute("""SELECT id FROM drafts WHERE definition=? AND blind=0
                    AND timer IS NULL ORDER BY closed, id DESC LIMIT 1""",(key,)).fetchone()
                if previous:
                    return dict(id=previous[0])
        if task['origin'] in ('steps','build'):
            # Opening a step twice must resume the same versioned copy, even
            # when the two tabs open concurrently. A retry is always explicit.
            if p.get('resume'):
                import guided
                definitions = [k for k, ex in guided.index()[2].items() if ex == task['id']]
                marks = ','.join('?' for _ in definitions)
                previous=db.execute(f"SELECT id FROM drafts WHERE definition IN ({marks}) ORDER BY id DESC LIMIT 1",
                                    definitions).fetchone()
                if previous:
                    return dict(id=previous[0])
            timer=None
            p=dict(blank=p.get('blank'))
        if p.get('inline'):
            if task.get('transferFrom') or not task.get('lecture') or task['kind'] not in ('code','shell','quiz'):
                raise Problem('This exercise has no inline editor.')
            if p['inline']!=key:
                raise Conflict('This exercise changed. Copy your draft before reloading the lecture.')
            existing=db.execute("SELECT id FROM drafts WHERE definition=? AND kind='inline' AND closed=0",
                                (key,)).fetchone()
            if existing:
                raise Conflict('Another tab started this exercise. Copy your text and reload.')
        blind=bool(p.get('blind') or timer)
        kind='inline' if p.get('inline') else task['kind']
        if p.get('lesson'):
            kind='lesson'
        if task['origin'] in ('steps','build'):
            if task.get('build'):
                kind='build'
            elif p.get('blank'):
                kind='scratch'
            else:
                # An old 'step' draft always had a guided starter. Keep that
                # distinction even if a lesson now opens on a blank editor.
                kind='step' if task.get('guided') else 'independent'
        if task.get('transferFrom') and blind and kind!='inline':
            due=evidence.transfer_dates(db,CATALOGUE).get(task['id'])
            if due and course.clock()>=due:
                kind='delayed'
        cur=db.execute("""INSERT INTO drafts(exercise,definition,born,kind,source,blind,timer)
            VALUES(?,?,?,?,?,?,?)""",(task['id'],key,stamp(),kind,source,int(blind),timer))
        return dict(id=cur.lastrowid)


def load(db,num,revision=None,*,read_only=False):
    row=db.execute('SELECT * FROM drafts WHERE id=?',(int(num),)).fetchone()
    if not row:
        raise Problem('Practice copy not found.')
    if revision is not None and (row['revision']!=revision or (row['closed'] and not read_only)):
        raise Conflict('This copy changed. Save a local draft before reloading.')
    return row,evidence.definition(db,row['definition'])


def guided_copy(t,d):
    # Kernel models teach an analogy. They cannot certify kernel engineering.
    if t['origin']=='steps' and d['kind']=='scratch' and t['unit'][0]!='K':
        return False
    return bool(t.get('guided') or t['id'].startswith('bench-c'))


def elapsed(d):
    return max(1,int(time.time()-datetime.fromisoformat(d['born']).timestamp()))


def rule_change(db, num):
    return db.execute('SELECT at,baseline,early FROM round_changes WHERE draft=?',(num,)).fetchone()


def prior_metrics(db,d,result):
    """Compare only complete, measured runs against this exact frozen contract."""
    meter=result.get('metrics')
    if not meter or not result['ok'] or meter['cases']!=result['total']:
        return
    previous=[]
    for row in db.execute("""SELECT outcome FROM drafts WHERE definition=? AND closed=1
            AND hints=0 AND revealed=0 ORDER BY id DESC LIMIT 10""",(d['definition'],)):
        prior=json.loads(row[0] or '{}')
        sample=prior.get('metrics')
        if sample and sample['cases']==result['total'] and prior.get('ok') and not prior.get('assisted'):
            previous.append(sample['elapsedNs'])
    if previous:
        meter.update(priorNs=round(median(previous)), priorRuns=len(previous))


def view(course,num):
    with course.db() as db:
        d,t=load(db,num)
        obj={k:t[k] for k in ('id','title','version','kind','type','skill','prompt','theory','choices','harness',
                              'examples','minutes','lecture','rubric','requires','environment','files','clocked','prelude',
                              'scope','notebook','literal') if k in t}
        if t['origin']=='skill':
            obj['lecture']=t['skill'][:4]
            if d['closed'] and t['scope']=='P' and t['notebook'] in CATALOGUE:
                obj['fullTask']=CATALOGUE[t['notebook']]['prompt']
        obj['guided']=guided_copy(t,d)
        if d['kind']=='lesson':
            from guided.paired import presentation
            obj.update(presentation(t,d))
            obj['lessonKey']=t['id'] if t['origin']=='lab' else t['skill'][:4]
            obj.pop('harness',None)
        if t['origin']=='contest':
            obj.update(contest=True)
            if t.get('change'):
                change=rule_change(db,num)
                obj['changeMinute']=RULE_MINUTE
                if change:
                    obj.update(change=t['change'],baseline=change['baseline'],early=bool(change['early']))
        if t['origin'] in ('steps','build'):
            obj.update({k:t[k] for k in ('unit','stepTopic','project','build','supported','bridge','inputs','outputs','seq','hold') if k in t})
            obj['fromSpec']=not t['guided']
            obj['scratch']=d['kind']=='scratch'
            obj['attempted']=bool(db.execute('SELECT 1 FROM observations WHERE run=?',(f'draft:{num}',)).fetchone())
            if 'files' in obj:
                obj['files'].pop('main',None)
            if not obj['scratch'] or d['hints'] or d['closed']:
                obj['starter']=t['starter']
            if not obj['scratch'] and not t.get('build') and d['source']==t['starter']:
                # Long projects can have a complete driver above a one-line edit.
                lines=zip(t['starter'].splitlines(), t['solution'].splitlines())
                obj['editLine']=next((i for i,(x,y) in enumerate(lines,1) if x!=y),1)
            if t['kind']=='sv':
                obj['sample']='\n'.join(' '.join(map(str,row[:len(t['inputs'])])) for row in t['rows'][:5])
        elif t['kind']=='sv':
            obj.update({k:t[k] for k in ('inputs','outputs','seq','hold') if k in t})
        if d['closed'] and (t.get('build') or d['kind']=='lesson'):
            due=evidence.transfer_dates(db,CATALOGUE)
            dates=[day for key,day in due.items() if CATALOGUE[key]['transferFrom']==t['id']]
            if dates:
                obj['returnDue']=str(min(dates))
        if t.get('privateChecks') or t.get('transferFrom'):
            obj.pop('harness',None)
        if d['blind'] and not d['closed']:
            obj.update(title='Mystery problem',skill='',theory='',lecture='',requires=[],type='Blind challenge')
            if t['origin']=='contest':
                obj.update(title=t['title'],type='Timed programming round')
            obj.pop('notebook',None)
        obj.update(draft=d['id'],revision=d['revision'],source=d['source'],born=d['born'],
                   timer=d['timer'],blind=d['blind'],done=bool(d['closed']),hints=t['hints'][:d['hints']],
                   maxHints=len(t['hints']),outcome=json.loads(d['outcome'] or 'null'))
        if t['origin']=='diagnostic':
            obj['placement']=pathways.info(d,t)
            obj['attempted']=bool(db.execute('SELECT 1 FROM observations WHERE run=?',(f'draft:{num}',)).fetchone())
        if t['origin']=='return':
            obj['returnDay']=t['day']
        if d['closed'] or d['revealed']:
            variants=[k for k in t.get('variants',[])+t.get('transfer',[])
                      if not CATALOGUE.get(k,{}).get('transferFrom')]
            obj.update(solution=t.get('solution',''),answer=t.get('answer'),explain=t['explain'],
                       variants=variants,mistakes=t.get('mistakes',[]))
            if t['origin']=='contest' and d['closed']:
                guide=CATALOGUE.get('round-'+t['id'][-2:])
                if guide:
                    obj['examiner']=guide['explain']
        if d['hints'] or obj['outcome']:
            obj['remedial']=t.get('remedial',[])
            obj['repair']=t.get('repair')
        return obj


def update(course,p):
    op=p.get('op')
    num=int(p['draft'])
    if type(p.get('revision')) is not int:
        raise Conflict('Reload the current copy.')
    with course.db() as db:
        db.execute('BEGIN IMMEDIATE')
        d,t=load(db,num,p['revision'],read_only=op=='run')
        if d['closed'] and t['origin'] not in ('steps','build'):
            raise Conflict('This copy is closed. Start a fresh copy to run it.')
        if op=='save':
            text=p['source']
            if not isinstance(text,str) or len(text.encode())>MAX_SOURCE or '\0' in text:
                raise Problem('Use plain text up to 32 KiB.')
            db.execute('UPDATE drafts SET source=?,revision=revision+1,outcome=NULL WHERE id=?',(text,num))
            return dict(revision=d['revision']+1)
        pending=bool(t.get('change') and t['origin']=='contest' and not rule_change(db,num))
        if op=='change':
            if not pending:
                raise Problem('No new rule for this draft.')
            db.execute('INSERT INTO round_changes(draft,at,baseline,early) VALUES(?,?,?,?)',
                       (num,stamp(),d['source'],int(elapsed(d)<RULE_MINUTE*60)))
            db.execute('UPDATE drafts SET revision=revision+1,outcome=NULL WHERE id=?',(num,))
        elif op=='hint':
            if t['origin']=='diagnostic':
                pathways.probe(db,d,t,p)
            db.execute('UPDATE drafts SET hints=min(hints+1,?), revision=revision+1 WHERE id=?',(len(t['hints']),num))
        elif op=='reveal':
            if pending:
                raise Problem('Save your baseline before opening the second requirement.')
            if not db.execute('SELECT 1 FROM observations WHERE run=?',(f'draft:{num}',)).fetchone():
                raise Problem('Make one attempt before opening the solution.')
            db.execute('UPDATE drafts SET revealed=1, revision=revision+1 WHERE id=?',(num,))
    if op in ('hint','reveal','change'):
        return view(course,num)
    if op not in ('run','submit','check'):
        raise Problem('Unknown practice operation.')
    answer=d['source']
    verified=t['kind'] not in ('journal','experiment')
    if op=='run' and t.get('clocked') and t['kind']=='journal':
        from runner import assess
        inp=p.get('stdin','')
        if not isinstance(inp,str) or len(inp.encode())>8192:
            raise Problem('Input must fit in 8 KiB.')
        return assess({'kind':'code'},answer,inp)
    if t['kind']=='response' and (not answer.strip() or op=='run'):
        raise Problem('Enter your answer and choose Check answer.')
    if t['kind']=='quiz':
        answer=p.get('choice')
        if type(answer) is not int or not 0<=answer<len(t['choices']):
            raise Problem('Choose an answer first.')
        result=dict(ok=answer==t['answer'],selection=answer,choices=t['choices'],question=t['prompt'])
    elif t['kind']=='journal':
        if not answer.strip():
            raise Problem('Record your reasoning first.')
        result=dict(ok=False,unverified=True,explain=t['explain'])
    else:
        stdin=p.get('stdin','')
        if not isinstance(stdin,str) or len(stdin.encode())>8192:
            raise Problem('Use at most 8 KiB of input.')
        from runner import assess
        target=dict(t,cases=t['cases'][:t['baselineCases']]) if pending else t
        result=assess(target,answer,stdin if op=='run' else None)
        if op=='run':
            return result
        if result.get('unavailable'):
            raise Problem(result['error'])
        if pending:
            # A successful baseline test is feedback only. Require the full suite to submit.
            result['baseline']=True
            op='check'
        if t['origin']=='contest':
            result.pop('reduced',None)
            for i,case in enumerate(result.get('results',[])):
                if i>=len(t['examples']):
                    case.update(hidden=True)
                    for field in ('input','expected','actual'):
                        case.pop(field,None)
                    # Never replay learner prints of a private fixture.
                    if not case['ok'] and not case['reason'].startswith('Work budget exceeded'):
                        result['diagnostics']=''
    closed=op=='submit' and (result['ok'] or result.get('unverified'))
    guided=guided_copy(t,d)
    assisted=bool(d['hints'] or d['revealed'] or guided)
    with course.db() as db:
        db.execute('BEGIN IMMEDIATE')
        load(db,num,p['revision'])
        if not pending:
            prior_metrics(db,d,result)
        if d['timer'] and closed:
            result.update(elapsed=elapsed(d),limit=d['timer'])
            if t['origin']=='contest' and t.get('change'):
                result['earlyChange']=bool(rule_change(db,num)['early'])
            if result['ok'] and not assisted:
                past=[json.loads(row[0])['elapsed'] for row in db.execute('''SELECT outcome FROM drafts
                    WHERE definition=? AND timer=? AND closed=1 AND hints=0 AND revealed=0''',
                    (d['definition'],d['timer'])) if json.loads(row[0]).get('ok')]
                if len(past)>=2:
                    result['median']=round(median(past))
                    result['samples']=len(past)
        result['guided']=guided
        result['assisted']=assisted
        result['attempt']=course.log(db,t['id'],'practice' if op=='submit' else 'trial',assisted,
                    answer,result,p.get('seconds',0),task=t,run=f'draft:{num}',
                    verified=verified)
        if closed and t.get('transferFrom'):
            result['transfer']=bool(db.execute("SELECT 1 FROM facets WHERE attempt=? AND dimension='transfer'",
                                              (result['attempt'],)).fetchone())
        if t['origin']=='diagnostic' and closed:
            pathways.finish(course,db,t,result,num)
        db.execute('UPDATE drafts SET closed=?,outcome=?,revision=revision+1 WHERE id=?',
                   (int(bool(closed)),json.dumps(result),num))
    return view(course,num)

