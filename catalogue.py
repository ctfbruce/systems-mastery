"""Read-only adapters for the week, map and declarative studio exercises."""
import hashlib
import json
from pathlib import Path
import re

from map.build import LANES, parse

ROOT = Path(__file__).resolve().parent
DIMENSIONS = ('recall', 'understanding', 'tracing', 'implementation', 'diagnosis',
              'optimisation', 'transfer', 'communication')
SUBJECTS = {k: v[1] for k, v in LANES.items()}
TOPICS = {t['id']: t for lane, (filename, *_) in LANES.items()
          for t in parse(lane, (ROOT / 'syllabi' / (filename + '.md')).read_text())}
REGISTRY = json.loads((ROOT / 'map/ids.json').read_text())
DISPLAY = {v['id']: k for k, v in REGISTRY.items()}
SKILLS = {k: v['name'] for k, v in REGISTRY.items()}
CARDS = json.loads((ROOT / 'content/recall-skills.json').read_text())
PILOTS = {'A119': 'steps', 'L106': 'handles', 'H116': 'lines'}
LEVELS = ('Foundation', 'Intermediate', 'Advanced')
MODES = {'code': 'gcc', 'quiz': 'choice', 'response': 'tokens', 'shell': 'shell', 'journal': 'reflection',
         'experiment': 'method', 'guest': 'vm', 'sv': 'iverilog'}
REPAIRS = {'first-diagnostic','broken-tally','retire-the-constant','lab-1-clock',
           'lab-5-streak','lab-6-log'}
TRACES = {'whole-parties','copy-or-change','early-divergence','field-trace','count-the-rows',
          'sibling-test','one-worker','byte-map'}
MULTI = {'ferry': {'C101.8':['implementation']}, 'last-bus': {'C101.4':['implementation']},
         'gate-log': {'C101.4':['implementation']}, 'lab-6-escape': {'C102.4':['implementation']}}


def lecture_path(topic):
    p = ROOT / 'lectures' / LANES[topic[0]][0] / (topic + '.md')
    return p if p.is_file() and not p.is_symlink() else None


def walk(graph):
    seen = set()
    def visit(k, path=()):
        if k in seen:
            return
        if k in path or k not in graph:
            raise ValueError(f'Missing or cyclic prerequisite {path + (k,)}')
        for other in graph[k]:
            visit(other, path + (k,))
        seen.add(k)
    for k in graph:
        visit(k)


def validate(entries):
    graph = {k: t['requires'] for k,t in TOPICS.items()}
    for key,t in entries.items():
        def check(condition, why):
            if not condition:
                raise ValueError(f'{key} · {why}')
        check(key == t['id'] and re.fullmatch('[a-z0-9-]+', key), 'invalid identifier')
        check(t['kind'] in MODES and t['verification']==MODES[t['kind']], 'verification method')
        check(type(t['version']) is int and t['version'] > 0 and t['minutes'] > 0 and
              t['difficulty'] in LEVELS and t['title'] and t['prompt'], 'metadata')
        check(t['skill'] in t['evidence'], 'missing primary skill')
        for skill,dims in t['evidence'].items():
            check(skill in SKILLS and dims and len(dims)==len(set(dims)) and
                  set(dims)<=set(DIMENSIONS), 'unknown skill or dimension')
            if t['kind']!='journal':
                check('transfer' not in dims,'transfer requires a delayed blind submission')
            if t['kind']=='quiz':
                check(set(dims)<={'recall','tracing','understanding','diagnosis'}, 'invalid quiz credit')
        graph[key] = t['requires']
        if t.get('transferFrom'):
            check(t['transferFrom'] in entries and t['skill']==entries[t['transferFrom']]['skill']
                  and t['kind'] in ('code','sv','shell'),'unrelated transfer source')
        for field in ('remedial','transfer','variants'):
            check(all(k in entries and k!=key for k in t.get(field,[])), 'missing '+field)
        if t.get('lecture'):
            check(t['lecture'] in TOPICS and lecture_path(t['lecture']), 'broken lecture link')
        for url in re.findall(r'\]\(([^)]+)\)', '\n'.join([t['prompt'],t.get('theory',''),*t.get('hints',[])])):
            if not url.startswith(('https://','http://')):
                check(url.removeprefix('#map/') in TOPICS or url.removeprefix('#studio/') in entries,
                      'broken local link '+url)
        if 'files' in t:
            check(t['kind']=='code' and len(t['files'])<=12 and all(
                (name=='main' or re.fullmatch(r'[a-zA-Z][a-zA-Z0-9_-]{0,48}\.[ch]',name)) and
                name not in ('solution.c','exercise') and isinstance(data,str) and len(data.encode())<65536
                for name,data in t['files'].items()),'invalid supporting files')
        if t['kind']=='quiz':
            check(type(t['answer']) is int and 0<=t['answer']<len(t['choices']) and
                  len(set(t['choices']))==len(t['choices'])>=2, 'choices')
        if t['kind']=='response':
            from skill_checks import tokens
            check(tokens(t['solution']) and t['evidence']=={t['skill']:['tracing']},
                  'missing response or inappropriate evidence')
        if t['origin']=='skill':
            check(t['scope'] in ('D','P') and t['notebook'] in entries and
                  entries[t['notebook']]['skill']==t['skill'], 'skill scope or notebook')
        if t['kind'] in ('code','shell','guest'):
            check(t.get('solution') and 'starter' in t and t.get('cases'), 'missing source or tests')
            seen = {}
            for case in t['cases'] + list(t.get('examples',[])):
                check(isinstance(case,(tuple,list)) and len(case)==3 and case[0] and
                      all(isinstance(x,str) for x in case),'invalid case')
                label,stdin,expected=case
                check(seen.setdefault(stdin,expected)==expected, 'conflicting oracle')
            check(t.get('generator') in (None,'steps','bounds','adder','upper','stride'), 'unknown generator')
        if t['kind']=='experiment':
            check(t.get('rubric'), 'missing rubric')
        if t['kind']=='sv':
            from hdl_runner import validate as validate_ports
            check(t.get('solution') and t.get('starter'), 'missing design')
            validate_ports(t['inputs'], t['outputs'], t.get('seq',False), t['rows'])
        if t['origin']=='steps':
            check(t['stepTopic'] in TOPICS and t['theory'] and t['explain'] and
                  len(t['hints'])>=2 and t['solution']!=t['starter'], 'incomplete guided step')
    walk(graph)


def entry(obj, source):
    """Normalize a trusted task, including earlier starter-only revisions."""
    skill = obj['skill']
    t = dict(version=1, difficulty=LEVELS[0], requires=TOPICS[skill[:4]]['requires'],
             verification=MODES[obj['kind']], environment=MODES[obj['kind']],
             hints=[], theory='', explain='', examples=[], type=obj['kind'])
    t.update(obj, origin=source)
    if 'main' in t.get('files', {}):
        t['starter'] = t['files']['main']
    return t


def build(exercises, days, cards):
    items = {}
    def add(obj,source):
        k=obj['id']
        if k in items:
            raise ValueError('Duplicate ID '+k)
        items[k]=entry(obj,source)

    from pace import GUIDED
    for k,x in exercises.items():
        code=x['kind']=='code'
        repair=k in REPAIRS
        workshop=x.get('workshop')
        dim=('diagnosis' if repair or k=='test-the-driver' else 'implementation' if code
             else 'tracing' if k in TRACES else 'understanding')
        day=days[k]
        minutes=x['minutes'] if workshop else max(1,round(x['minutes']*GUIDED[day-1]/150))
        typ='Debugging' if repair else 'Prediction' if dim=='tracing' else 'Quiz' if not code else 'Function' if x.get('harness') else 'Program'
        add(dict(x, minutes=minutes, day=day, type=typ, difficulty=LEVELS[int(bool(workshop) or day>=5)],
                 evidence={x['skill']:[dim],**MULTI.get(k,{})}), 'week')
    for k,x in cards.items():
        add(dict(x,id=k,skill=CARDS[k],title=x['question'],prompt=x['question'],kind='quiz',
                 evidence={CARDS[k]:['recall']},type='Recall',minutes=1), 'card')
    from algorithm_tasks import measured_checks
    for p in sorted((ROOT/'content').glob('*.exercise.json')):
        for x in json.loads(p.read_text()):
            add(measured_checks(x),'studio')
    from algorithm_tasks import tasks as algorithm_tasks
    from changed_tasks import tasks as changed_tasks
    for task in changed_tasks():
        add(task,'studio')
    for task in algorithm_tasks():
        add(task,'studio')
    from practice_labs import tasks as lecture_labs
    upgraded = set()
    for task in lecture_labs():
        add(task, 'studio')
        upgraded.add(task['lecture'])
    # Only reviewed bench contracts are enabled. Author scripts never run.
    benches={
        'C121':(['1'],'Implement records and columns from C121. Sum units for a selected channel using either layout. Only workload correctness is assessed.'),
        'C122':(['4'],'Repair advance from C122. Preserve independent session state and reject impossible progress without changing either field.'),
        'C123':(['2'],'Implement apply for the C123 ledger. Return a verdict and preserve every unaffected balance. Tests compare 10,000 transitions and exercise your function in a supplied pipeline. The concurrency design itself requires separate review.'),
        'C119':(['2','3','4'],'Implement reserve for the C119 arena. Validate alignment, respect exact fits and preserve the cursor on failure.'),
        'C120':(['3','4','5'],'Implement the bounded archive in C120. Preserve the ownership contract and survive failure at either allocation.'),
        'C113':(['5'],'Implement next_record for a nine-byte input record. Distinguish RECORD, TAIL, END and IO_ERROR. Leave the output alone on failure.'),
        'C114':(['5'],'Implement locate, put and remove_key for the five-slot table in C114. Handle collisions, duplicate updates, deleted slots and a full table.'),
        'C115':(['2','3','4'],'Implement walk and order as in C115. Respect nested traversal, early stop and unsigned comparison at both extremes.'),
        'C116':(['2','4','5'],'Implement send_pending as in C116. Respect the confirmed prefix across short transfers, interruptions and temporary failures.'),
        'C117':(['5','6'],'Implement give, take and finish for the C117 mailbox. Wake both blocked readers and writers at close. Passing the schedules here cannot prove freedom from races.'),
        'C118':(['4'],'Implement the single-producer, single-consumer ring with offer and poll_one. Preserve the unused slot. Executable checks cover functional behaviour only.'),
        'C104':(['6','7','8'],'Implement decode and encode for the nine-byte little-endian event in C104. Reject short records and invalid kinds before modifying the destination.'),
        'C105':(['1','6'],'Implement bool append(char *dst, size_t cap, size_t *length, const char *src, size_t n). Preserve the original string on failure. Allow overlap and reject embedded zeroes.'),
        'C106':(['4','5'],'Implement fits_image for the dimensions, stride and byte capacity in C106. Check all products without overflowing size_t.'),
        'C107':(['2','3','4'],'Implement struct archive with push, clear and destroy. Preserve the original vector on failed growth. The driver injects allocation failures and moves live blocks.'),
        'C108':(['4','5'],'Implement the C108 ragged table with make and drop. Handle empty rows and clean up on failure of each allocation.'),
        'C109':(['5'],'Implement bool erase(unsigned char *p, size_t *length, size_t at, size_t count). Safely slide the suffix and preserve the original bytes for invalid ranges.'),
        'C110':(['4'],'Define Status and implement first_kind following C110. Distinguish TRUNCATED, BAD_KIND, NO_ROOM and OK in that order.'),
        'C111':(['7','8'],'Implement bool read_units(const unsigned char *src, size_t size, uint16_t *out) for the C111 record. Preserve the result on invalid input. Checks cover the decoder only.'),
        'C112':(['3'],'Implement struct step and divergence as specified in C112. Report the first differing decision, balance or length. Use SIZE_MAX when both traces agree.'),
        'C101':(['4'],'Implement int fits(int count, int change, int capacity). Return 1 if the new count is in [0, capacity], else 0. Capacity is 1–100 and change is −100 through 100.'),
        'C102':(['3','4','5'],'Implement size_t split(const unsigned char line[], size_t n, unsigned char sep, size_t starts[], size_t lengths[], size_t cap). Store each field range, including empty fields. Return the number of fields or zero if cap is insufficient.'),
        'C103':(['1','4','5','6','7'],'Implement change_copy, change_object, find_byte, parse_u16 and parse_add as specified in C103. Preserve outputs on malformed input. The driver shows each interface.')}
    for topic,(indexes,prompt) in benches.items():
        check=ROOT/'lectures/c/checks'/(topic+'.c')
        if check.is_file() and lecture_path(topic):
            body=lecture_path(topic).read_text()
            before,_,driver=check.read_text().partition('#include "answer.c"')
            # A student function calling exit(0) must not look like a whole
            # successful test run. All bench drivers end in int main(void).
            body_before_end,brace,tail=driver.rpartition('}')
            if not brace or tail.strip() or 'int main(void)' not in body_before_end:
                raise ValueError('Missing bench entry point '+topic)
            driver=('#ifdef NDEBUG\n#error Keep assertions enabled\n#endif\n'
                    '#include <stdio.h>\n'+body_before_end+'    puts("Checks complete");\n}\n')
            parts=re.findall(r'^```c\n(.*?)^```$',body,re.M|re.S)
            if parts:
                skills=[topic+'.'+d for d in indexes]
                # The C111 executable checks decoding, not debugger proficiency.
                if topic=='C111':
                    skills=['C104.7','C104.8']
                extra={}
                if topic in ('C121','C122','C123'):
                    extra['files']={'main':parts[0]}
                    extra['difficulty']='Advanced'
                if topic=='C123':
                    extra['files']['pipeline.c']=(ROOT/'lectures/c/examples/C123/pipeline.c').read_text()
                if topic=='C120':
                    extra['files']={'main':'#include "archive.h"\n','archive.h':(ROOT/'lectures/c/examples/C120/archive.h').read_text()}
                add(dict(id='bench-'+topic.lower(),skill=skills[0],lecture=topic,
                     guided=True,version=2,
                     requires=TOPICS[topic]['requires'],
                     title=TOPICS[topic]['title']+' · Bench',kind='code',type='Function',minutes=25,
                     environment='scratch' if topic=='C113' else 'threads' if topic in ('C117','C118','C123') else 'gcc',
                     prompt=prompt,starter='',solution='\n'.join(parts),harness=driver,prelude=before,
                     hints=['Check the first invalid input and the final valid input.'],
                     explain='Compare the boundary conditions in the worked code with your own.',
                     cases=[('Lecture assertions','','Checks complete')],evidence={s:['implementation'] for s in skills},**extra),'studio')
    rounds=ROOT/'lectures/algorithms/rounds'
    if (rounds/'key.md').is_file():
        guide=(rounds/'key.md').read_text()
        for path in sorted(rounds.glob('[0-9][0-9].md')):
            source=path.read_text()
            minutes=re.search(r'\*\*(\d+) minutes',source)
            answer=guide.partition('## '+path.stem+'\n')[2].partition('\n## ')[0]
            if not minutes or not answer:
                continue
            add(dict(id='round-'+path.stem,title='Blind round '+path.stem,version=1,
                  skill='A130.3',type='Blind round',kind='journal',starter='',difficulty='Advanced',
                  prompt=source,explain=answer,minutes=int(minutes[1]),clocked=True,
                  evidence={'A130.3':['implementation','transfer']}),'round')
    # Open work is useful across the whole curriculum. A learner's own check
    # can never establish executable correctness or satisfy a prerequisite.
    for topic,node in TOPICS.items():
        for i,(name,task,check) in enumerate(node['skills'],1):
            skill=f'{topic}.{i}'
            if SKILLS[skill]!=name:
                raise ValueError('Skill registry mismatch '+skill)
            add(dict(id='notebook-'+REGISTRY[skill]['id'],title=name,kind='journal',
                     skill=skill, type='Explanation', minutes=12, prompt=task, explain=check,
                     theory=node['goal'],difficulty=LEVELS[min(2,(int(topic[1:])-101)//6)],
                     evidence={skill:['communication','understanding']}),'syllabus')
        for label in ('challenge','return'):
            # Version 1 project submissions on these topics opened the next
            # lecture before an executable exercise was available.
            upgrade = label == 'challenge' and topic in upgraded
            add(dict(id=label+'-'+topic.lower(),title=node['title']+' · '+label,kind='journal',
                     **({'version': 2, 'legacyStudyVersion': 1} if upgrade else {}),
                     skill=topic+'.1',type='Project' if label=='challenge' else 'Variation',
                     minutes=55 if label=='challenge' else 22,prompt=node[label],theory=node['goal'],
                     difficulty=LEVELS[2],evidence={topic+'.1':['transfer']},
                     explain='Compare against the goal and the checks on the skill map. Record one counterexample.'),'syllabus')
    from week.challenges import entries
    from skill_checks import tasks as skill_tasks
    for t in skill_tasks():
        add(t,'skill')
    from guided import tasks as step_tasks
    for t in step_tasks():
        add(t,'steps')
    from guided import builds, c_returns, c_returns_early, c_returns_late, c_returns_systems, sv_returns
    for t in builds.tasks(items):
        add(t, 'build')
    for module in (c_returns, c_returns_early, c_returns_late, c_returns_systems, sv_returns):
        for t in module.tasks():
            add(t, 'studio')
    for t in entries(exercises):
        add(t,'diagnostic')
    from week.returns import RETURNS
    for i,t in enumerate(RETURNS,1):
        credit={t['skill']:['implementation']}
        if i==6:
            credit['C102.4']=['implementation']
        add(dict(t,day=i,kind='code',type='Cold return',requires=[],
                 transferFrom=f'placement-{i}', evidence=credit),'return')
    from guided.curriculum import extend
    extend(items, add)
    validate(items)
    return items


def freeze(t):
    body=json.dumps(t,sort_keys=True,ensure_ascii=False)
    return hashlib.sha256(body.encode()).hexdigest(),body
