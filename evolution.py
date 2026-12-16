"""Local, reproducible progress reports. All figures retain their source IDs."""
from collections import defaultdict, Counter
from datetime import date, timedelta
import json
from statistics import median

import coach
import evidence
from catalogue import DIMENSIONS, SKILLS, SUBJECTS, TOPICS
from training import CATALOGUE, TASK_DAY


def training_time(rows,adjustments):
    # Attribute a manual cumulative correction to the last covered activity.
    per=defaultdict(int)
    prior={}
    for r in rows:
        day=TASK_DAY.get(r['exercise']) if r['mode'] in ('submit','check') else None
        if day in adjustments and r['id']<=adjustments[day]['last_id']:
            prior[day]=r['day']
        else:
            per[r['day']]+=r['seconds']
    for d,when in prior.items():
        per[when]+=adjustments[d]['minutes']*60
    return per


def progress(rows,asof):
    facets=coach.aggregate(rows,asof,CATALOGUE)
    skills=defaultdict(dict)
    for (s,d),f in facets.items():
        skills[s][d]=f
    return skills


def changes(rows,asof):
    diffs=[]
    by=defaultdict(dict)
    for r in rows:
        if r['counted']:
            for f in r['facets']:
                by[f][r['run']]=r
    cutoff=str(asof-timedelta(days=30))
    for (skill,dim),attempts in by.items():
        series=sorted(attempts.values(),key=lambda r:(r['day'],r['id']))
        before=[r for r in series if r['day']<cutoff][-10:]
        after=[r for r in series if r['day']>=cutoff][-10:]
        if min(len(before),len(after))<2:
            continue
        counts=[sum(r['ok'] and not r['assisted'] for r in group) for group in (before,after)]
        delta=counts[1]/len(after)-counts[0]/len(before)
        if delta:
            diffs.append(dict(skill=skill,dim=dim,delta=delta,
                text=f'{counts[0]}/{len(before)} → {counts[1]}/{len(after)}',ids=[r['id'] for r in before+after]))
    return sorted(diffs,key=lambda x:-x['delta'])


def summary(month,series,prior):
    before={(s,d) for r in prior if r['counted'] and r['ok'] and not r['assisted'] for s,d in r['facets']}
    items=[]
    seen=set()
    for r in series:
        if r['ok'] and r['counted'] and not r['assisted']:
            for f in r['facets']:
                if f not in before and f not in seen:
                    seen.add(f)
                    items.append(dict(id=r['id'],text=f'{SKILLS[f[0]]} · first independent {f[1]} evidence on {r["day"]}.'))
    counts=Counter(r['exercise'] for r in series if r['counted'] and not r['ok'])
    for k,n in counts.most_common(3):
        if n>=2:
            items.append(dict(id=next(r['id'] for r in reversed(series) if r['exercise']==k and not r['ok']),
                         text=f'{CATALOGUE.get(k,{}).get("title",k)} · {n} unsuccessful checks or submissions.'))
    return dict(period=month,items=items,attempts=len(series),independent=sum(
        r['counted'] and r['ok'] and not r['assisted'] for r in series))


def report(course,span=0):
    if span not in (0,30,180,365,1825):
        raise ValueError()
    today=course.clock()
    start=str(today-timedelta(days=span-1)) if span else ''
    with course.db() as db:
        all_rows=evidence.events(db)
        all_time=training_time(all_rows,{r['day']:dict(r) for r in db.execute('SELECT * FROM adjustments')})
        activity=[dict(x) for x in db.execute('SELECT * FROM activity WHERE day>=?',(start,))]
        for a in activity:
            all_time[a['day']]+=a['seconds']
        all_rows.sort(key=lambda r:(r['day'],r['id']))
        stored={k:json.loads(v) for k,v in db.execute('SELECT * FROM summaries')}
        months=defaultdict(list)
        for r in all_rows:
            months[r['day'][:7]].append(r)
        history=[]
        for m,series in months.items():
            if m not in stored:
                stored[m]=summary(m,series,history)
                if m<str(today)[:7]:
                    db.execute('INSERT OR IGNORE INTO summaries VALUES(?,?)',(m,json.dumps(stored[m])))
            history+=series
        sessions=[]
        for num,state,body in db.execute('SELECT id,state,body FROM interviews ORDER BY id DESC'):
            i=json.loads(body)
            if i['started'][:10]>=start:
                sessions.append(dict(id=num,state=state,started=i['started'],level=i['level'],provider=i['provider']))
    rows=[r for r in all_rows if r['day']>=start]
    skills=progress(all_rows,today)
    open_work=defaultdict(lambda:defaultdict(list))
    prior_runs=set()
    for r in all_rows:
        if r['day']<start:
            prior_runs.add(r['run'])
        if not r['verified'] and not r['legacy']:
            for skill,dimension in r['facets']:
                open_work[skill][dimension].append(r['id'])
    metrics=defaultdict(list)
    buckets=defaultdict(lambda:dict(seconds=0,passed=0,ids=[]))
    times=defaultdict(int)
    speed=defaultdict(list)
    for day,seconds in all_time.items():
        if day>=start:
            buckets[day[:7]]['seconds']+=seconds
    for r in rows:
        t=CATALOGUE.get(r['exercise'],{})
        r['title']=t.get('title',r['exercise'])
        num=r['id']
        times[r['run']]+=r['seconds']
        b=buckets[r['day'][:7]]
        b['ids'].append(num)
        if not r['counted']:
            continue
        if r['mode']=='review':
            metrics['recall'].append(num)
            if r['ok']:
                metrics['remembered'].append(num)
        elif r['ok']:
            b['passed']+=1
            metrics['passed'].append(num)
            metrics['assisted' if r['assisted'] else 'solo'].append(num)
            if (not r['assisted'] and r['run'] not in prior_runs and times[r['run']]>0 and
                    any(d=='implementation' for s,d in r['facets'])):
                speed[r['exercise'],r['version']].append((times[r['run']],num))
        if not r['ok']:
            metrics['misses'].append(num)
    domains={}
    for lane,name in SUBJECTS.items():
        scope=[k for k in SKILLS if k.startswith(lane)]
        known={k:dims for k,dims in skills.items() if k.startswith(lane)}
        current=[(s,d) for s,dims in known.items() for d,x in dims.items() if x['status'] in coach.POSITIVE]
        observations={n for v in known.values() for f in v.values() for n in f['ids']}
        historical=defaultdict(set)
        for r in all_rows:
            if r['id'] in observations and r['ok'] and not r['assisted']:
                historical[r['day'][:7]].update(s for s,d in r['facets'] if s[0]==lane)
        peak=max(historical,key=lambda k:len(historical[k]),default=None)
        domains[lane]=dict(name=name,total=len(scope),tested=len(known),current=len({s for s,d in current}),
                 depth=len(current),retained=sum(f['status']=='Retained' for dims in known.values() for f in dims.values()),
                 observations=len(observations),peak=peak,best=len(historical.get(peak,[])),
                 now=len(historical.get(str(today)[:7],[])),ids=sorted(observations))
    assessed=[k for k,v in domains.items() if v['tested']>=3 and v['observations']>=5]
    low=min(assessed,key=lambda k:domains[k]['current']/domains[k]['tested'],default=None)
    speed_rows=[dict(key=k,version=v,name=CATALOGUE.get(k,{}).get('title',k),
                  median=round(median(x for x,_ in pairs)),samples=pairs) for (k,v),pairs in speed.items()]
    return dict(start=start,asof=str(today),rows=rows,activity=activity,metrics=metrics,domains=domains,
        weakest=low,seconds=sum(x['seconds'] for x in buckets.values()),buckets=dict(sorted(buckets.items())),
        skills=skills,openWork=open_work,dimensions=DIMENSIONS,registry=SKILLS,topics={k:v['title'] for k,v in TOPICS.items()},
        changes=changes(all_rows,today),speed=speed_rows,summaries=list(reversed(sorted(stored.values(),key=lambda v:v['period']))),
        sessions=sessions,completed=len({r['exercise'] for r in rows if r['ok'] and r['counted'] and r['mode']!='review'}))

