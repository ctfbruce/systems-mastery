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
MODES = {'code': 'gcc', 'quiz': 'choice', 'shell': 'shell', 'journal': 'reflection',
         'experiment': 'method', 'guest': 'vm'}
REPAIRS = {'first-diagnostic','broken-tally','retire-the-constant','lab-1-clock',
           'lab-5-streak','lab-6-log'}
TRACES = {'whole-parties','copy-or-change','early-divergence','field-trace','count-the-rows',
          'sibling-test','one-worker','byte-map'}
MULTI = {'ferry': {'C101.8':['implementation']}, 'last-bus': {'C101.4':['implementation']},
         'gate-log': {'C101.4':['implementation']}, 'field-boundaries': {'C102.4':['implementation']}}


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
            if t['kind']=='quiz':
                check(set(dims)<={'recall','tracing','understanding','diagnosis'}, 'invalid quiz credit')
        graph[key] = t['requires']
        for field in ('remedial','transfer','variants'):
            check(all(k in entries and k!=key for k in t.get(field,[])), 'missing '+field)
        if t.get('lecture'):
            check(t['lecture'] in TOPICS and lecture_path(t['lecture']), 'broken lecture link')
        for url in re.findall(r'\]\(([^)]+)\)', '\n'.join([t['prompt'],t.get('theory',''),*t.get('hints',[])])):
            if not url.startswith(('https://','http://')):
                check(url.removeprefix('#map/') in TOPICS or url.removeprefix('#studio/') in entries,
                      'broken local link '+url)
        if t['kind']=='quiz':
            check(type(t['answer']) is int and 0<=t['answer']<len(t['choices']) and
                  len(set(t['choices']))==len(t['choices'])>=2, 'choices')
        if t['kind'] in ('code','shell','guest'):
            check(t.get('solution') and 'starter' in t and t.get('cases'), 'missing source or tests')
            seen = {}
            for case in t['cases'] + list(t.get('examples',[])):
                check(isinstance(case,(tuple,list)) and len(case)==3 and case[0] and
                      all(isinstance(x,str) for x in case),'invalid case')
                label,stdin,expected=case
                check(seen.setdefault(stdin,expected)==expected, 'conflicting oracle')
            check(t.get('generator') in (None,'steps','bounds','runs','adder','upper','stride'), 'unknown generator')
        if t['kind']=='experiment':
            check(t.get('rubric'), 'missing rubric')
    walk(graph)


def build(exercises, days, cards):
    items = {}
    def add(obj,source):
        k=obj['id']
        if k in items:
            raise ValueError('Duplicate ID '+k)
        skill=obj['skill']
        t=dict(version=1, difficulty=LEVELS[0], requires=TOPICS[skill[:4]]['requires'],
               verification=MODES[obj['kind']], environment=MODES[obj['kind']],
               hints=[], theory='', explain='', examples=[], type=obj['kind'], **{})
        t.update(obj, origin=source)
        if 'files' in t:
            t['starter']=t['files']['main']
        items[k]=t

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
    for p in sorted((ROOT/'content').glob('*.exercise.json')):
        for x in json.loads(p.read_text()):
            add(x,'studio')
    # Only reviewed bench contracts are enabled. Author scripts never run.
    benches={
        'C101':(['4'],'Implement int fits(int count, int change, int capacity). Return 1 if the new count is in [0, capacity], else 0. Capacity is 1–100 and change is −100 through 100.'),
        'C102':(['3','4','5'],'Implement size_t split(const unsigned char line[], size_t n, unsigned char sep, size_t starts[], size_t lengths[], size_t cap). Store each field range, including empty fields. Return the number of fields or zero if cap is insufficient.'),
        'C103':(['1','4','5','6','7'],'Implement change_copy, change_object, find_byte, parse_u16 and parse_add as specified in C103. Preserve outputs on malformed input. The driver shows each interface.')}
    for topic,(indexes,prompt) in benches.items():
        check=ROOT/'lectures/c/checks'/(topic+'.c')
        if check.is_file() and lecture_path(topic):
            body=lecture_path(topic).read_text()
            driver=check.read_text().replace('#include "answer.c"','')
            parts=re.findall(r'^```c\n(.*?)^```$',body,re.M|re.S)
            if parts:
                add(dict(id='bench-'+topic.lower(),skill=topic+'.'+indexes[0],lecture=topic,
                     title=TOPICS[topic]['title']+' · Bench',kind='code',type='Function',minutes=25,
                     prompt=prompt,starter='',solution='\n'.join(parts),harness=driver,
                     hints=['Check the first invalid input and the final valid input.'],
                     explain='Compare the boundary conditions in the worked code with your own.',
                     cases=[('Lecture assertions','','')],evidence={topic+'.'+d:['implementation'] for d in indexes}),'studio')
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
            add(dict(id=label+'-'+topic.lower(),title=node['title']+' · '+label,kind='journal',
                     skill=topic+'.1',type='Project' if label=='challenge' else 'Variation',
                     minutes=55 if label=='challenge' else 22,prompt=node[label],theory=node['goal'],
                     difficulty=LEVELS[2],evidence={topic+'.1':['transfer']},
                     explain='Compare against the goal and the checks on the skill map. Record one counterexample.'),'syllabus')
    validate(items)
    return items


def freeze(t):
    body=json.dumps(t,sort_keys=True,ensure_ascii=False)
    return hashlib.sha256(body.encode()).hexdigest(),body
