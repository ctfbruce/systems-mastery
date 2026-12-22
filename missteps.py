"""Observed behaviour only. An output is a reason to investigate, never proof of intent."""
from week.challenges import line, ticket, ledger, trip, fields, audio, available

QUESTIONS={
    'edge': ('Endpoints', 'Which of the two neighbours of the limit has to change the decision?', 'gate-policy'),
    'commit': ('Refused changes', 'Which values must survive the refusal? Draw the state before the request and after it.', 'admit-one'),
    'round': ('Leftover work', 'Sketch the groups. What happens to the last item when you add one to an exact multiple?', 'repair-round'),
    'zero': ('Zero in a stream', 'How many successful reads are there? Which observation tells you that input ended?', 'stream-total'),
    'first': ('First event', 'At what point do you know the answer? Could a later event change it?', 'first-refusal'),
    'length': ('Length and capacity', 'Shade only the recorded slots. Which index sits just outside the shaded region?', 'safe-lookup'),
    'tail': ('Final field', 'Draw a mark at the final gap. Which event closes the field to its left?', 'bench-c102'),
    'sets': ('Sparse labels', 'Which labels appear on both sheets? What would reordering either sheet change?', 'sparse-mask'),
    'ties': ('Equal keys', 'Point to the two gaps on either side of the equal keys. Which gap did you promise?', 'last-slot')
}


def probes(k):
    """Small valid fixtures. The sandbox must reproduce a mismatch before one is offered."""
    if k in ('gate-policy','commit-count','placement-2','admit-one','placement-1'):
        for a,d,cap in [(0,0,1),(1,-1,1),(0,1,1),(0,-1,1),(1,1,1),(99,1,100),(100,1,100)]:
            if k in ('admit-one','placement-1'):
                yield line(a,d),line(*(ticket(a,d)[2:] if k=='admit-one' else ticket(a,d)))
            else:
                ok=int(0<=a+d<=cap)
                yield line(a,d,cap),line(ok) if k=='gate-policy' else line(ok,a+d if ok else a)
    if k in ('stream-total','gate-log','placement-3'):
        for text in ('','0','1','-1','0 1','1 0','0 -1','-1 1'):
            lines=ledger(text).splitlines(True)
            yield text,{'stream-total':lines[-1],'gate-log':''.join(lines[:-1]),'placement-3':ledger(text)}[k]
    if k in ('field-boundaries','placement-6'):
        for s in ('a','a|b','|','a|','|a','a||b'):
            if k=='field-boundaries' and '' in s.split('|'):
                continue
            yield s if k=='placement-6' else s.replace('|',','),fields(s)
    if k in ('first-refusal','placement-4'):
        for args in ((1,0),(1,0,0),(1,0,-1),(1,1,1,1),(1,0,0,-1)):
            out=trip(*args)
            yield line(*args),line(*out) if k=='placement-4' else line(out[-1])
    if k=='placement-5':
        for i,a in ((0,[]),(-1,[1]),(0,[1]),(1,[1]),(1,[0,1])):
            yield line(i,len(a),*a),line(*audio(i,*a))
    if k in ('sparse-mask','placement-7'):
        for a,b in (([],[]),([0],[]),([1],[0]),([0],[0]),([0,2],[2,0])):
            answer=available(a,b)
            yield line(len(a),len(b),*a,*b),answer if k=='placement-7' else line(*answer.split()[:2])
    if k=='repair-round':
        for v in (0,1,6,7):
            yield str(v),str((v+5)//6)
    if k=='crew-size':
        for n,m in ((0,1),(1,1),(1,2),(0,0)):
            yield line(n,m),line((n+m-1)//m if m else -1)


def reducer(task):
    def size(s):
        return (len(s.split()),len(s.strip()),len(s))
    def candidates(case):
        options=sorted(probes(task['id']),key=lambda p:size(p[0]))
        for inp,out in options:
            if size(inp)<size(case[1]):
                yield 'Smaller fixture',inp,out
    return candidates


def family(k,c):
    """Match a specific wrong observation on an authored input, not arbitrary source code."""
    text=c['input']
    got=c['actual'].split()
    want=c['expected'].split()
    if got==want:
        return
    if k in ('field-boundaries','placement-6') and len(want)>=2 and got==want[:-2]:
        return 'tail'
    if k=='safe-lookup' and text.strip()=='8' and want==['OUT'] and c['actual'] in ('\0\n','\0'):
        return 'length'
    if k not in ('gate-policy','admit-one','commit-count','placement-1','placement-2',
                 'stream-total','gate-log','placement-3','crew-size','repair-round',
                 'first-refusal','placement-4','placement-5','sparse-mask','placement-7','first-slot','last-slot'):
        return
    xs=list(map(int,text.split()))
    if k in ('gate-policy','admit-one','commit-count','placement-1','placement-2'):
        old,d=xs[:2]
        cap=xs[2] if len(xs)>2 else 100
        proposed=old+d
        if proposed in (0,cap):
            bad={'gate-policy':[0],'admit-one':[old,1],'placement-1':[old,proposed,old,1]}.get(k,[0,old])
            if got==list(map(str,bad)):
                return 'edge'
        if not 0<=proposed<=cap and len(got)==len(want) and k!='gate-policy':
            index=2 if k=='placement-1' else 0 if k=='admit-one' else 1
            if got[index] in (str(proposed),str(max(0,min(proposed,cap)))) and got[index]!=str(old):
                return 'commit'
    if k in ('crew-size','repair-round'):
        n,m=xs if len(xs)==2 else (xs[0],6)
        if m and n%m and got==[str(n//m)]:
            return 'round'
    if k in ('stream-total','gate-log','placement-3') and 0 in xs:
        rows=ledger(line(*xs[:xs.index(0)])).splitlines()
        prefix={'stream-total':rows[-1:],'gate-log':rows[:-1],'placement-3':rows}[k]
        if got==' '.join(prefix).split():
            return 'zero'
    if k in ('first-refusal','placement-4') and len(got)==len(want):
        cap,level,*moves=xs
        bad=[]
        for i,change in enumerate(moves,1):
            if 0<=level+change<=cap:
                level+=change
            else:
                bad.append(i)
        if len(bad)>1 and got[-1]==str(bad[-1]):
            return 'first'
    if k=='placement-5' and xs[0]==xs[1] and got and got[0].isdigit() and got[1:]==want[1:]:
        return 'length'
    if k in ('sparse-mask','placement-7') and len(got)==len(want):
        eligible=[v for v in xs[2+xs[0]:] if v in xs[2:2+xs[0]]]
        if eligible and got[0]==want[0] and got[1]==str(eligible[0])!=want[1]:
            return 'sets'
    if k in ('first-slot','last-slot'):
        _,key,*a=xs
        other=sum(v<=key for v in a) if k=='first-slot' else sum(v<key for v in a)
        if got==[str(other)]:
            return 'ties'


def observe(db,task,result):
    if task['kind']!='code' or result['ok'] or not result.get('results'):
        return
    c=result['results'][-1]
    if c.get('ok') or c.get('hidden') or not c.get('reason','').startswith('Output mismatch'):
        return
    f=family(task['id'],c)
    if f:
        result['investigate']=QUESTIONS[f][1]
    return f


def patterns(db):
    # Collapse repeated button presses. Only surface recurrence across tasks or dates.
    stats={}
    for r in db.execute("""SELECT s.family,a.exercise,substr(a.at,1,10) AS day,max(a.id) AS num
             FROM diagnostic_signals s JOIN attempts a ON a.id=s.attempt
             GROUP BY s.family,a.exercise,day ORDER BY num DESC"""):
        stats.setdefault(r['family'],[]).append(r)
    out=[]
    for key,seen in stats.items():
        if len(seen)<2 or key not in QUESTIONS:
            continue
        title,q,exercise=QUESTIONS[key]
        resolved=db.execute("""SELECT 1 FROM attempts a JOIN observations o ON a.id=o.attempt
                  WHERE a.exercise=? AND a.id>? AND a.ok AND NOT a.assisted AND o.counted""",
                  (exercise,seen[0]['num'])).fetchone()
        if not resolved:
            out.append(dict(title=title,question=q,id=exercise,count=len(seen),
                            attempts=[x['num'] for x in seen[:3]]))
    return out
