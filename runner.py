"""Verification methods selected only by trusted catalogue entries."""
import itertools
import json
import random
import statistics
import subprocess
import tempfile
from pathlib import Path

import grader
import isolation
import missteps


def generated(name):
    """Bounded exhaustive domains plus seeded differential examples."""
    if name in ('steps','stride'):
        jump=3 if name=='steps' else 2
        # Combinatorial oracle independent of the tabulation in the answer.
        from math import comb
        for n in range(21):
            expected=sum(comb(n-(jump-1)*j,j) for j in range(n//jump+1))
            yield ('Exhaustive · '+str(n),str(n),str(expected))
    elif name=='adder':
        for n in range(8):
            yield ('Truth table · '+str(n),str(n),str(n.bit_count()))
    elif name in ('bounds','upper'):
        def case(a,k):
            expected=sum(x<k if name=='bounds' else x<=k for x in a)
            return ('Against a linear scan',' '.join(map(str,[len(a),k,*a])),str(expected))
        # Binary keys cannot exercise a missing key strictly between two runs.
        for a,k in [([1,3],2), ([1,1,3,3],2), ([-5,-5,-2,0,0],-3),
                    ([-2147483648,2147483647],0)]:
            yield case(a,k)
        for n in range(4):
            for a in itertools.combinations_with_replacement((0,1),n):
                for k in (0,1):
                    yield case(a,k)
        rng=random.Random(7431)
        for n in [1,2,4,8,11,17,32,64,128]:
            a=sorted(rng.randrange(-8,9) for _ in range(n))
            yield case(a,rng.choice(a))
            yield case(a,9)
            yield case(a,-9)


def reduced(name,case):
    """Deletion candidates with a fresh independent answer for every input."""
    if name in ('bounds','upper'):
        n,k,*a=map(int,case[1].split())
        for width in range(n):
            sub=a[:width]
            value=sum(x<k if name=='bounds' else x<=k for x in sub)
            yield ('Reduced prefix',' '.join(map(str,[width,k,*sub])),str(value))
    elif name:
        for c in generated(name):
            if int(c[1])<int(case[1]):
                yield c


def assess(task,source,stdin=None):
    kind=task['kind']
    if kind=='sv':
        import hdl_runner
        return hdl_runner.assess(task,source,stdin)
    if kind=='response':
        from skill_checks import tokens
        literal=task.get('literal',False)
        return dict(ok=tokens(source,literal)==tokens(task['solution'],literal), error='')
    # Keep an empty editor empty so the grader gives the same useful first
    # diagnostic even when the supplied interface is hundreds of lines long.
    files=task.get('files')
    if task.get('prelude') and source.strip():
        if kind=='code':
            # A forced include leaves solution.c as the learner wrote it, so the
            # compiler quotes the learner's own line beside each message.
            files={**(files or {}),'prelude.h':task['prelude']}
        else:
            source=task['prelude']+'\n#line 1 "solution.c"\n'+source
    if kind=='experiment':
        return methodology(task,source)
    if kind in ('shell','guest'):
        return script(task,source,stdin)
    if kind!='code':
        return dict(ok=False,error='This environment is unavailable.',unavailable=True)
    harness=task.get('harness','')
    if task.get('environment')=='dp':
        harness=(Path(__file__).parent / 'lectures/algorithms/checks/call_budget.c').read_text()
    if stdin is not None:
        return grader.experiment(source,stdin,harness,environment=task.get('environment'),files=files)
    cases=list(task['cases'])
    gen=task.get('generator')
    if gen:
        known={x[1] for x in cases}
        cases.extend(x for x in generated(gen) if x[1] not in known)
    result=grader.grade(source,cases,harness,
                        reducer=(lambda case:reduced(gen,case)) if gen else missteps.reducer(task),
                        environment=task.get('environment'),files=files,
                        measure=task.get('skill','').startswith('A'))
    if 'isolated' in result['error'] or 'could not start' in result['error'] or 'Another check' in result['error']:
        result['unavailable']=True
    return result


def script(task,source,stdin):
    cases=task['cases'] if stdin is None else [('Run',stdin,None)]
    run=isolation.guest if task['kind']=='guest' else isolation.shell
    result=dict(ok=False,error='',diagnostics='',passed=0,total=len(cases),results=[])
    if not grader._SLOT.acquire(timeout=.25):
        return dict(result,error='Another check is running.',unavailable=True)
    try:
        for label,inp,want in cases:
            with tempfile.TemporaryDirectory(prefix='mastery-lab-') as tmp:
                status,out,err=run(Path(tmp),source+(task.get('suffix','') if stdin is None else ''),inp)
            error=grader._failure(status,out,err,want,exact=task.get('exactOutput',False))
            if err.startswith((b'bwrap:',b'prlimit:')):
                raise OSError('Isolated runner unavailable.')
            if stdin is not None:
                return dict(output=grader._text(out),diagnostics=grader._text(err),error=error)
            result['results'].append(dict(label=label,input=inp,actual=grader._text(out),
                expected=want,ok=not error,reason=error))
            if error:
                result['diagnostics']=grader._text(err)
                return result
            result['passed']+=1
        result['ok']=True
    except (OSError,subprocess.SubprocessError) as exc:
        result.update(error=str(exc),unavailable=True)
    finally:
        grader._SLOT.release()
    return result


def methodology(task,answer):
    fields={}
    for line in answer.splitlines():
        label,_,val=line.partition(':')
        fields[label.lower().strip()]=val.strip()
    missing=[k for k in task['rubric'] if not fields.get(k.lower())]
    stats=[]
    for name in ('baseline','variant'):
        try:
            values=[float(x) for x in fields[name].replace(',',' ').split()]
            if len(values)<3 or not all(0<x<1e18 for x in values):
                raise ValueError()
            stats.append(f'{name} · median {statistics.median(values):g}, range {min(values):g}–{max(values):g}')
        except (KeyError,ValueError):
            missing.append(name+' (at least three positive numbers)')
    return dict(ok=False,unverified=not missing,
                error=('Add '+', '.join(missing)) if missing else '',
                method='\n\n'.join(stats+['A human must check correctness, controls, provenance and interpretation. No speed threshold is graded.']))


def benchmark():
    # This is a small fixed workload, independent of the user's code. Run in
    # the same isolation as C submissions and return raw samples only.
    source=r'''#include <stdio.h>
#include <time.h>
#include <stdint.h>
static volatile uint32_t a[512][512];
int main(void){
    for(unsigned i=0;i<512;i++) for(unsigned j=0;j<512;j++) a[i][j]=i+j;
    /* A short scan can start and finish within one process clock tick.
       If that happens, repeat the whole paired series at one larger size. */
    for(unsigned scans=4;scans<=32;scans*=2) {
        long ticks[10];
        int ready=1;
        for(unsigned r=0;r<10;r++) {
            int col=(r%4==1||r%4==2);
            uint64_t sum=0;
            clock_t before=clock();
            for(unsigned n=0;n<scans;n++) for(unsigned i=0;i<512;i++) for(unsigned j=0;j<512;j++)
                sum+=col?a[j][i]:a[i][j];
            clock_t after=clock();
            if(sum!=UINT64_C(133955584)*scans||before<0||after<before)return 2;
            if(after==before){ready=0;break;}
            ticks[r]=(long)(after-before);
        }
        if(!ready)continue;
        printf("%u\n",scans);
        for(unsigned r=0;r<10;r++)
            printf("%d %ld\n",(r%4==1||r%4==2),ticks[r]);
        return 0;
    }
    return 3;
}'''
    r=grader.experiment(source,'')
    if r['error']:
        return r
    samples=[[],[]]
    first,*values=r['output'].splitlines()
    scans=int(first)
    for row in values:
        mode,value=map(int,row.split())
        samples[mode].append(value)
    return dict(baseline=samples[0],variant=samples[1],checksum=133955584*scans,scans=scans,
                units=f'process clock ticks per {scans} scans',source=source)

