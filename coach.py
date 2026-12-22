"""Calendar-based recommendations. Evidence remains inspectable and categorical."""
from collections import defaultdict
from datetime import date, timedelta
import math
import json
from statistics import median
from sqlite3 import OperationalError

import evidence
import pathways
from catalogue import SUBJECTS, TOPICS, LEVELS, lecture_path

PRACTISED='Passed without hints'
GUIDED='Guided build passed'
INDEPENDENT='Independent transfer'
ASSISTED='Practised with assistance'
STALE='Insufficient recent evidence'
POSITIVE={PRACTISED,INDEPENDENT,'Retained'}
DEFAULTS={'frequency':'Occasional','budget':180,'priority':'C'}
# FSRS-6 parameters. Binary answers only supply Again or Good.
W=(.212,1.2931,2.3065,8.2956,6.4133,.8334,3.0194,.001,1.8722,.1666,.796,1.4835,
   .0614,.2629,1.6483,.6014,1.8729,.5425,.0912,.0658,.1542)


def retrievability(days,s):
    return (1+(.9**(-1/W[20])-1)*max(0,days)/s)**-W[20]


def spacing(db,card,today,ok,stage,misses,intervals):
    row=db.execute('SELECT * FROM memory WHERE card=?',(card,)).fetchone()
    g=3 if ok else 1
    def d0(grade):
        return W[4]-math.exp(W[5]*(grade-1))+1
    if row:
        s,d,last=row[1:]
        elapsed=(today-date.fromisoformat(last)).days
        r=retrievability(elapsed,s)
        if ok:
            s*=1+math.exp(W[8])*(11-d)*s**-W[9]*math.expm1(W[10]*(1-r))
        else:
            s=min(s,W[11]*d**-W[12]*((s+1)**W[13]-1)*math.exp((1-r)*W[14]))
        d=W[7]*d0(4)+(1-W[7])*(d-W[6]*(g-3)*(10-d)/9)
    else:
        s,d=W[g-1],d0(g)
    db.execute('INSERT OR REPLACE INTO memory VALUES(?,?,?,?)',
               (card,max(.1,s),min(10,max(1,d)),str(today)))
    # The original deck has a published cadence. Keep that cadence on clean
    # streaks, and shorten intervals after a lapse when stability is low.
    gap=intervals[stage]
    if ok and misses and stage>1:
        gap=min(gap,max(2,round(s)))
    return str(today+timedelta(days=gap))


def recall_queue(db,today,cards):
    rows=db.execute('''SELECT r.*,m.stability,m.last FROM reviews r LEFT JOIN memory m
        ON m.card=r.card WHERE due<=? ORDER BY due,r.rowid''',(str(today),))
    rank=[]
    for x in rows:
        if x['card'] in cards:
            overdue=(today-date.fromisoformat(x['due'])).days
            risk=1-retrievability((today-date.fromisoformat(x['last'])).days,x['stability']) if x['last'] else .2
            rank.append((risk+min(3,x['misses'])*.1+overdue*.07,x['card']))
    return [k for _,k in sorted(rank,key=lambda x:-x[0])]


def prefs(db):
    return DEFAULTS | {k: json.loads(v) for k,v in db.execute('SELECT * FROM preferences') if k in DEFAULTS}


def settings(db,p):
    if (p.get('frequency') not in ('Off','Rare','Occasional','Often') or
        type(p.get('budget')) is not int or not 5<=p['budget']<=480 or
        p.get('priority') not in [*SUBJECTS,'Balanced']):
        raise ValueError('Invalid preferences')
    db.executemany('INSERT OR REPLACE INTO preferences VALUES(?,?)',((k,json.dumps(p[k])) for k in DEFAULTS))
    return prefs(db)


def aggregate(rows,today,catalogue):
    """Group per independent encounter. Only spaced successes support retention."""
    by=defaultdict(dict)
    total=defaultdict(int)
    for r in rows:
        total[r['run']]+=r['seconds']
        if not r['counted'] or catalogue.get(r['exercise'],{}).get('version')!=r['version']:
            continue
        for f in r['facets']:
            by[f][r['run']]=r
    result={}
    for (skill,dim),group in by.items():
        series=sorted(group.values(),key=lambda r:r['id'])
        last=series[-1]
        good=[x for x in series if x['ok'] and not x['assisted']]
        age=(today-date.fromisoformat(last['day'])).days
        spaced=[]
        for r in good:
            day=date.fromisoformat(r['day'])
            if not spaced or (day-spaced[-1]).days>=3:
                spaced.append(day)
        current=catalogue.get(last['exercise'],{})
        level=LEVELS.index(current.get('difficulty',LEVELS[0]))
        ratio=(len(good)+1)/(len(series)+2)
        slow=total[last['run']]>current.get('minutes',10)*90
        factor=(.75+ratio*.5)*(1-.12*level)*(.65 if not last['first_try'] else 1)*(.8 if slow else 1)
        gap=max(2,min(120,round((5 if dim in ('recall','tracing') else 7)*2**min(5,len(spaced)-1)*factor)))
        changed=(skill,'transfer') in last['facets']
        # Familiar builds can refresh fluency. Repetition of exactly one
        # implementation is never proof of independent problem solving.
        if dim!='recall' and not changed:
            gap=min(gap,14)
        if last.get('guided') and last['ok']:
            gap=7
        elif not last['ok'] or last['assisted']:
            gap=1
        if not last['ok']:
            status='Rusty' if good else 'Learning'
        elif last.get('guided'):
            status=GUIDED
        elif last['assisted']:
            status=ASSISTED
        elif age>max(90,gap*3):
            status=STALE
        elif age>gap*1.5:
            status='Rusty'
        elif dim=='transfer' and changed:
            status=INDEPENDENT
        elif (dim=='recall' and len(spaced)>=2) or (changed and len(spaced)>=2):
            status='Retained'
        else:
            status=PRACTISED
        result[(skill,dim)]=dict(status=status,n=len(group),independent=len(good),age=age,
            last=last['day'],lastGood=good[-1]['day'] if good else None,interval=gap,
            due=age>=gap,next=str(date.fromisoformat(last['day'])+timedelta(days=gap)),
            ids=[x['id'] for x in series],lastTask=last['exercise'])
    return result


def estimates(rows,catalogue):
    samples=defaultdict(list)
    times=defaultdict(int)
    for r in rows:
        t=catalogue.get(r['exercise'])
        if not t or r['seconds']>7200:
            continue
        times[r['run']]+=r['seconds']
        if r['counted'] and r['ok'] and times[r['run']]>=10:
            samples[t['kind'],t['difficulty'],bool(r['fresh'])].append(times[r['run']]/60/t['minutes'])
    return {k:(1+len(v[-12:])*min(3,max(.25,median(v[-12:]))))/(1+len(v[-12:])) for k,v in samples.items()}


def pending_repairs(db,rows):
    """Keep the permanent report intact. Retire a recommendation on fresh evidence."""
    repairs={}
    # Project a few fields with JSON1 rather than materialising terminal output
    # and every intermediate editor snapshot for every past panel.
    try:
        metadata=db.execute("""SELECT json_extract(body,'$.report'), json_array_length(body,'$.disputes')
            FROM interviews WHERE state='complete' ORDER BY json_extract(body,'$.report.completed'),id""")
    except OperationalError as error:
        if 'no such function' not in str(error):
            raise
        panels=[json.loads(x[0]) for x in db.execute("SELECT body FROM interviews WHERE state='complete' ORDER BY id")]
        metadata=[(json.dumps(i['report']),len(i.get('disputes',[]))) for i in panels]
    passed={r['exercise']:r for r in rows if r['ok'] and r['counted'] and not r['assisted']}
    for body,disputed in metadata:
        if disputed or not body:
            continue
        report=json.loads(body)
        for item in report.get('signals',[]):
            key=item['exercise']
            if item['ok']:
                repairs.pop(key,None)
            else:
                repairs[key]=(item['skill'],report.get('throughAttempt',0))
        if 'signals' not in report:
            for skill in report.get('verifiedGaps',[]):
                if not any(r['at']>report.get('completed','') and any(
                        s==skill and d in ('implementation','diagnosis') for s,d in r['facets']) for r in passed.values()):
                    repairs['legacy:'+skill]=(skill,0)
    return {s for k,(s,at) in repairs.items() if k not in passed or passed[k]['id']<=at}


def profile(course,db,catalogue):
    now=course.clock()
    rows=evidence.events(db)
    state=aggregate(rows,now,catalogue)
    speeds=estimates(rows,catalogue)
    prefs_now=prefs(db)
    recent=defaultdict(list)
    days_since=defaultdict(lambda:60)
    for r in rows:
        recent[r['exercise']].append(r)
        for skill,dim in r['facets']:
            key=skill[0]
            days_since[key]=min(days_since[key],(now-date.fromisoformat(r['day'])).days)
    studied,ready=pathways.study_progress(rows,catalogue)
    eligible=studied.intersection(ready)
    def unlocked(k):
        if k in TOPICS:
            return k in eligible
        return any(r['counted'] and r['ok'] and
                   r['version']==catalogue[k]['version'] for r in recent[k])
    weak=pending_repairs(db,rows)
    from isolation import guest_ready
    from hdl_runner import available as simulator_ready
    vm_ready=guest_ready()
    sv_ready=simulator_ready()
    done=course.done(db)|pathways.covered(db)
    active=course.first(done)
    attempts_today=[r for r in rows if r['day']==str(now)]
    extra=db.execute('SELECT coalesce(sum(seconds),0) FROM activity WHERE day=?',(str(now),)).fetchone()[0]
    from evolution import training_time
    logged=training_time(rows,{x['day']:dict(x) for x in db.execute('SELECT * FROM adjustments')})
    spent=round((extra+logged.get(str(now),0))/60)
    # Offer the least recently used assessed lane with poor current coverage
    # a little extra weight. Prerequisites are still checked separately.
    known=defaultdict(set)
    current=defaultdict(set)
    for (s,dim),e in state.items():
        known[s[0]].add(s)
        if e['status'] in POSITIVE:
            current[s[0]].add(s)
    low={lane:round(8*(1-len(current[lane])/len(samples))) for lane,samples in known.items() if len(samples)>=3}
    due_cards={x[0] for x in db.execute('SELECT card FROM reviews WHERE due<=?',(str(now),))}
    delayed=evidence.transfer_dates(db,catalogue)
    opened={k for k, in db.execute('SELECT DISTINCT exercise FROM drafts')}
    resuming=dict(db.execute("SELECT exercise,id FROM drafts WHERE kind='delayed' AND NOT closed"))
    deck=[]
    for k,t in catalogue.items():
        if t['origin'] in ('diagnostic','return'):
            continue
        past=recent.get(k,[])
        skill=t['skill']
        lane=skill[0]
        facets=[state[s,d] for s,dims in t['evidence'].items() for d in dims if (s,d) in state]
        due=[x for x in facets if x['due']]
        aged=any(x['status'] in ('Rusty',STALE) for x in facets)
        independent=any(r['ok'] and r['counted'] and not r['assisted'] and
                        r['version']==t['version'] for r in past)
        new=not any(r['version']==t['version'] for r in past)
        allowed=all(unlocked(q) for q in t['requires']) and (t['kind']!='guest' or vm_ready)
        if t['kind']=='sv' and not sv_ready:
            allowed=False
        reserved=k in resuming or bool(t.get('transferFrom') and not past and k not in opened)
        cold=reserved and k in delayed and now>=delayed[k]
        requested=t['kind']=='code' and bool(weak.intersection(t['evidence']))
        if t['origin']=='week':
            try:
                course.allowed_cached(k,done)
            except ValueError:
                allowed=False
        factor=speeds.get((t['kind'],t['difficulty'],new),1)
        minutes=t['minutes'] if t.get('clocked') else max(1,round(t['minutes']*factor))
        last=past[-1] if past else {}
        # Rotation is a tiebreaker after prerequisites, suitable difficulty and need.
        score=(10 if lane==prefs_now['priority'] else 0)+min(8,days_since[lane]/3)
        score+=low.get(lane,0)
        score+=min(12,len(due)*4)+8*aged+8*requested
        score+=3*new+4*bool(last and not last['ok'])+int(last.get('assisted',0))*3
        score+=sum((x['age']>x['interval']*2)*2 for x in due)
        if any(x['lastTask']==k for x in due):
            score-=2
        if active and lane=='C':
            score+=16
        if t['origin']=='skill':
            score-=2
        if t['origin']=='syllabus':
            score-=5
        if last.get('day')==str(now):
            score-=20
        if t['kind']=='quiz' and t['origin']=='card':
            score-=4
        deck.append(dict(id=k,title=t['title'],skill=skill,skills=list(t['evidence']),type=t['type'],
            kind=t['kind'],minutes=minutes,difficulty=t['difficulty'],version=t['version'],
            seen=bool(past),failed=any(not r['ok'] and r['verified'] for r in past),
            assisted=any(r['assisted'] for r in past),due=k in due_cards if t['origin']=='card' else bool(due),rusty=aged,independent=independent,
            guided=bool(t.get('guided')),reserved=reserved,cold=cold,resume=resuming.get(k),
            fresh=new,ready=allowed,score=round(score,2),last=last.get('day'),origin=t['origin'],
            scope=t.get('scope'),needed=requested,requires=t['requires']))
    deck.sort(key=lambda x:-x['score'])
    return dict(deck=deck,rows=rows,state=state,settings=prefs_now,spent=spent,done=done,active=active,
                discover=[k for k in ready if k not in studied],ready=ready,studied=studied)


def programme(course,db,catalogue,session):
    import progression
    p=profile(course,db,catalogue)
    path = progression.summary(db, p['studied'])
    budget=p['settings']['budget']
    remaining=max(0,budget-p['spent'])
    early=p['active'] is not None
    cards=len(session['queue'])
    picks=[]
    selected=set()
    def put(title,minutes,route,reason):
        nonlocal remaining
        minutes=min(minutes,remaining)
        if minutes>0:
            picks.append(dict(title=title,minutes=minutes,route=route,reason=reason))
            remaining-=minutes
    def choose(task,reason):
        if task['id'] in selected or task['minutes']>remaining:
            return False
        selected.add(task['id'])
        put(task['title'],task['minutes'],'studio/'+task['id'],reason)
        return True
    day=session['days'][session['active']-1]
    if cards:
        put('Rapid recall',cards,'review','Up to eight questions')
    reserve=min(remaining,15 if remaining>=90 else 5 if remaining>=30 else 0)
    remaining-=reserve
    today=str(course.clock())
    # Guided steps have their own ordered resume point. Randomly selecting
    # one here can put a first-time learner in the middle of a project.
    available=[t for t in p['deck'] if t['ready'] and t['last']!=today and t['origin'] not in ('card','steps','build','lab','contest','round')]
    # Hold back the changed contract, including its title, until its first
    # scheduled blind attempt. The full Practice catalogue remains browsable.
    cold=[t for t in p['deck'] if t['resume']]
    cold.extend(t for t in p['deck'] if t['cold'] and not t['resume'])
    def prepared(k):
        return all(q in p['studied'] for q in progression.EXTRA_BEFORE.get(k, ()) if q in TOPICS)
    # Reading and independent practice remain open. Use the ramp when
    # suggesting new work and keep existing reviews and delayed tests due.
    available=[t for t in available if not t['reserved'] and
               (not t['fresh'] or t['due'] or t['needed'] or t['origin']=='week'
                or prepared(t['skill'][:4]))]
    covered=set()
    review_budget=min(40,remaining//3)
    for d in session['days']:
        slot=d['placement']
        if slot.get('due') and slot['review'] in catalogue:
            mins=catalogue[slot['review']]['minutes']
            if mins<=review_budget:
                put('A new problem from day '+str(d['day']),mins,'return/'+str(d['day']),'One week later')
                covered.update(catalogue[slot['review']]['evidence'])
                review_budget-=mins
                break
    # A substantial changed build may occupy the main work block. A
    # permanent 40-minute review cap would exclude the advanced tasks.
    for t in cold:
        if t['minutes']<=remaining:
            if t['resume']:
                put('Continue the changed problem',t['minutes'],'draft/'+str(t['resume']),'Resume')
            else:
                put('One week later · changed problem',t['minutes'],'blind/'+t['id'],'Try without notes')
            covered.update(t['skills'])
            review_budget=max(0,review_budget-t['minutes'])
            break
    for pattern in session['patterns'][:1]:
        t=next((t for t in available if t['id']==pattern['id']),None)
        if t and t['minutes']<=review_budget and choose(t,'Test a recurring pattern'):
            covered.update(t['skills'])
            review_budget-=t['minutes']
    for t in available:
        if t['minutes']>review_budget or covered.intersection(t['skills']) or not (t['due'] or t['needed']):
            continue
        if choose(t,'Changed problem' if t['fresh'] else 'Cold review'):
            covered.update(t['skills'])
            review_budget-=t['minutes']
    # A daily contract should survive a backlog, even after months away.
    if early:
        slot=day['placement']
        place=slot['replaces'] and not slot.get('finished') and not day['warm']
        route='challenge/'+str(day['day']) if place else ('learn/'+p['active'] if day['warm'] else 'warm/'+str(day['day']))
        mins=sum(t['minutes'] for t in day['tasks'] if not t['done'] and not t['optional'])
        put(day['title'],mins,route,'Challenge first' if place else 'Guided C')
    if remaining>=8 and not db.execute('SELECT 1 FROM recognition WHERE day=?',(today,)).fetchone():
        put('Choose an approach',2,'recognition','90-second recognition')
    if not early or session['done']+session['optional']>=18:
        read={x[0]:x[1] for x in db.execute('SELECT topic,updated FROM reading')}
        options=[k for k in p['discover'] if prepared(k) and lecture_path(k) and read.get(k,'')[:10]!=today]
        # Bias towards C initially, while keeping all available lanes in rotation.
        recent={lane:max((r['day'] for r in p['rows'] if r['exercise'] in catalogue
                  and catalogue[r['exercise']]['skill'][0]==lane),default='') for lane in SUBJECTS}
        def order(k):
            lane=k[0]
            age=(course.clock()-date.fromisoformat(recent[lane])).days if recent[lane] else 30
            bonus=3 if lane==p['settings']['priority'] else 0
            return (k != (path['next'] or {}).get('id'),-min(30,age)-bonus,
                    read.get(k,''),progression.NUMBERS[k])
        options.sort(key=order)
        if options and remaining>=20:
            key=options[0]
            put(TOPICS[key]['title'],35,'discover/'+key,'Try before reading')
    if reserve>=15:
        remaining+=10
        put('Step away',10,'','Optional break')
        reserve-=10
    # Week workshops unlock together. Never advance the course on a studio retry.
    for t in available:
        if remaining<10 or len(picks)>=8:
            break
        if t['origin']=='week' and t['id'].startswith('lab-') and t['id'] not in p['done'] and t['id'] not in selected and t['minutes']<=remaining:
            put(t['title'],t['minutes'],'learn/'+t['id'],'Independent build')
            selected.add(t['id'])
    if early and day['pace']['suggested'] and remaining>10:
        put('Day '+str(day['day'])+' workshops',sum(t['minutes'] for t in day['practice'] if t['id'] in day['pace']['suggested']),
            'reflect/'+str(day['day']),'After guided tasks')
    if not early:
        challenge=next((t for t in available if t['skill'][0]=='A' and t['kind']=='code' and
                        t['fresh'] and t['minutes']<=remaining and t['id'] not in selected),None)
        if challenge:
            selected.add(challenge['id'])
            put('A problem without a label',challenge['minutes'],'blind/'+challenge['id'],'Cold challenge')
    # Projects without graders must still be offered. Variations wait
    # until the original has actually been attempted and saved.
    project_day=course.clock().toordinal()%3==0
    available=[t for t in available if t['type'] not in ('Project','Variation') or
               (not early and ((t['type']=='Project' and
                (t['skill'][:4] in p['studied'] or t['skill'][:4] in p['discover'])) or
                (t['type']=='Variation' and t['skill'][:4] in p['studied'])))]
    if not early and len(picks)<10:
        check=next((t for t in available if t['origin']=='skill' and t['kind'] in ('response','quiz')
                    and t['fresh'] and t['skill'][:4] in p['studied'] and t['minutes']<=remaining),None)
        if check and choose(check,'Skill check'):
            covered.add(check['skill'])
    for t in sorted(available,key=lambda t:(project_day and t['type']!='Project',-t['score'])):
        if len(picks)>=10 or remaining<=0:
            break
        if not t['fresh'] or t['origin']=='week' or t['kind'] in ('quiz','response') or t['skill'] in covered:
            continue
        if choose(t,'Open investigation' if t['kind']=='journal' else 'New variation'):
            covered.add(t['skill'])
    remaining+=reserve
    put('Debrief',reserve,'reflect/'+str(day['day']) if early else 'debrief','One decision to revisit')
    # Review stays available even on a short study day. Keep titles hidden.
    changed = [dict(route='draft/'+str(t['resume']) if t['resume'] else 'blind/'+t['id'],
                    minutes=t['minutes'], started=bool(t['resume'])) for t in cold]
    return dict(picks=picks,budget=budget,spent=p['spent'],free=remaining,settings=p['settings'],
                path=path, changed=changed)

