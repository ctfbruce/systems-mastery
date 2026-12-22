"""Recommended order and real study progress. This view never creates an attempt."""
from functools import lru_cache

from catalogue import TOPICS
from progression_plan import PHASES, EXTRA_BEFORE
from progression_advice import PRACTICE
from lesson_theory import THEORY
import guided
import pathways


def ids(group):
    if 'cpu' in group:
        start, end = group['cpu']
        return [f'P{n:03}' for n in range(start, end+1)]
    return group['ids']


ORDER = tuple(k for phase in PHASES for g in phase['groups'] for k in ids(g))
CORE = tuple(k for k in ORDER if not k.startswith('P'))
NUMBERS = {key: i for i, key in enumerate(CORE, 1)}
WHY = {k: g['why'] for phase in PHASES for g in phase['groups'] for k in ids(g)}


def before(key):
    """Separate additional teaching recommendations from formal syllabus requirements."""
    if key.startswith('P'):
        number = int(key[1:])
        base = [f'P{number-1:03}'] if number > 1 else []
    else:
        base = TOPICS.get(key, {}).get('requires', [])
    return list(dict.fromkeys([*base, *EXTRA_BEFORE.get(key, [])]))


@lru_cache(maxsize=1)
def units():
    return {u['id']: u for u in guided.index()[0]}


# Each entry lists the earlier lessons used by that exercise. Most lessons
# build on the preceding edit. Keep independent ideas on parallel branches
# where a later exercise genuinely combines them.
BRANCHES = {
    'C101': {3: (1,), 5: (2,), 6: (4, 5)},  # bounds and accumulation
    'K101': {3: (1,), 4: (2,), 5: (3, 4)},
    'C102': {4: (2,), 6: (3, 5)},
    'K102': {4: (1,), 5: (3, 4)},
    'C103': {4: (2,), 6: (3, 5)},
    'K103': {3: (1,), 5: (2, 4)},
    'C104': {3: (1,), 6: (2, 5)},
    'K104': {3: (1,), 5: (2, 4)},
    'K105': {3: (1,), 4: (2,), 5: (3, 4)},
    'C105': {4: (2,), 6: (3, 5)},
    'C106': {4: (1,), 6: (3, 5)},
    'C107': {3: (1,), 5: (2,), 6: (4, 5)},
    'C108': {4: (1,), 6: (3, 5)},
    'C111': {3: (1,), 5: (2, 4)},
    'C114': {4: (2,), 5: (3, 4)},
    'C117': {3: (1,), 5: (2, 4)},
    'C119': {4: (2,), 5: (3, 4)},
    'C121': {3: (1,), 4: (2,), 5: (3, 4)},
    'S101': {3: (1,), 4: (2,), 5: (3, 4)},
    'S102': {3: (1,), 4: (2,), 6: (3, 5)},
    'S103': {3: (1,), 4: (2, 3)},
    'S104': {4: (1,), 6: (3, 5)},
    'S106': {3: (1,), 6: (2, 5)},
    'S108': {3: (1,), 6: (2, 5)},
    'S109': {3: (1,), 5: (2,), 6: (4, 5)},
    'S110': {4: (2,), 6: (3, 5)},
    'S111': {3: (1,), 6: (2, 5)},
}


@lru_cache(maxsize=1)
def lesson_ids():
    return {k: [l['id'] for l in units()[k]['lessons']] if k in units() else [k] for k in ORDER}


@lru_cache(maxsize=1)
def lesson_numbers():
    return {key: n for n, key in enumerate(
        (lesson for k in CORE for lesson in lesson_ids()[k]), 1)}


def lesson_graph(nodes, steps, solved):
    """One entry per theory/exercise pair. No drafts, answers or test vectors."""
    from training import CATALOGUE
    groups = lesson_ids()
    entries = {}
    for k in ORDER:
        node = nodes[k]
        for index, key in enumerate(groups[k], 1):
            if index == 1:
                parents = [groups[p][-1] for p in node['before']]
            else:
                parents = [groups[k][p-1] for p in BRANCHES.get(k, {}).get(index, (index-1,))]
            item = dict(id=key, unit=k, title=node['title'], before=parents,
                        number=lesson_numbers().get(key, node['number']), route=node['route'],
                        done=node['done'], started=False)
            if k in units():
                lesson = units()[k]['lessons'][index-1]
                status = steps.get(key, {})
                item.update(title=lesson['title'], minutes=lesson['minutes'], step=index,
                            intro=CATALOGUE[key]['theory'].split('\n\n')[0],
                            project=lesson['project'], route='steps/'+key,
                            done=bool(status.get('passed')), started=bool(status.get('open')))
            elif k in TOPICS:
                task = CATALOGUE[node['check']]
                item.update(route='lesson/'+k, title=task['title'], minutes=task['minutes'],
                            intro=THEORY[k].split('\n\n')[0],
                            done=task['id'] in solved, started=bool(node.get('draft')))
            entries[key] = item
    return entries


@lru_cache(maxsize=1)
def checks():
    from training import CATALOGUE
    # Prefer a lecture's own executable contract. Some early lectures borrow
    # a week-one lab. Start Linux with shell arguments, before CPU masks.
    first = {'L101': 'two-words', 'H102': 'pair-kind', 'A101': 'lab-5-streak',
             'A119': 'step-count', 'C111': 'two-objects'}
    result = {}
    for key, tasks in pathways.builds(CATALOGUE).items():
        choices = [t for t in tasks if not t.get('transferFrom')]
        if choices:
            result[key] = min(choices, key=lambda t: (first.get(key) != t['id'],
                              t.get('lecture') != key, t['minutes'], t['id']))['id']
    return result


def _complete(studied, steps):
    return set(studied) | {key for key, unit in units().items()
                            if steps.get(unit['lessons'][-1]['id'], {}).get('passed')}


def _entry(key, steps):
    unit = units().get(key)
    if unit:
        lessons = unit['lessons']
        passed = [l['id'] for l in lessons if steps.get(l['id'], {}).get('passed')]
        step = next((l for l in lessons if l['id'] not in passed), lessons[-1])
        return dict(title=unit['title'], route='steps/'+step['id'], lesson=step['title'],
                    total=len(lessons), passed=len(passed), project=lessons[-1]['id'])
    return dict(title=TOPICS[key]['title'], route='lesson/'+key)


def summary(db, studied):
    """Lightweight handoff for Today and lesson pages, without reading the CPU checkout."""
    steps = guided.progress(db)
    done = _complete(studied, steps)
    key = next((k for k in CORE if k not in done), None)
    focus = dict(id=key, number=NUMBERS[key], why=WHY[key], **_entry(key, steps)) if key else None
    return dict(count=len(done.intersection(CORE)), total=len(CORE), next=focus, numbers=NUMBERS,
                lessonNumbers=lesson_numbers())


def tree(course):
    from training import CATALOGUE
    import cpu_course
    import evidence
    with course.db() as db:
        rows = evidence.events(db)
        studied, _ = pathways.study_progress(rows, CATALOGUE)
        steps = guided.progress(db)
        saved = {k: i for k, i in db.execute(
            'SELECT exercise, id FROM drafts WHERE closed=0 AND blind=0 ORDER BY id')}
    done = _complete(studied, steps)
    solved = {r['exercise'] for r in rows if r['ok'] and r['counted']
              and CATALOGUE.get(r['exercise'], {}).get('version') == r['version']}
    # A disconnected optional course can never hide the rest of the curriculum.
    cpu = cpu_course.index(course)
    levels = {l['id']: l for l in cpu['levels']}
    nodes = {}
    for key in ORDER:
        node = dict(id=key, before=before(key), advice=PRACTICE.get(key))
        if key.startswith('P'):
            level = str(int(key[1:]))
            info = levels.get(level)
            target = info['first']['target'] if info else None
            node.update(title=info['title'] if info else f'CPU level {level}',
                        route='cpu/'+target if target else 'cpu', available=bool(info),
                        done=level in cpu.get('passed', ()), number=int(level))
        else:
            check = checks().get(key)
            unit = units().get(key)
            node.update(_entry(key, steps), number=NUMBERS[key], done=key in done,
                        topic=unit['topic'] if unit else key)
            if check and not key.startswith('S'):
                node.update(check=check, checkTitle=CATALOGUE[check]['title'],
                            checked=check in solved, draft=saved.get(check))
            if key in TOPICS:
                node['goal'] = TOPICS[key]['goal']
                node['requires'] = TOPICS[key]['requires']
        nodes[key] = node
    lessons = lesson_graph(nodes, steps, solved)
    current = next((k for k in CORE if k not in done), None)
    pending = next((q for q in lesson_numbers() if not lessons[q]['done']
                    and lessons[q]['unit'] == current), None)
    return dict(nodes=nodes, cpu=cpu['available'], next=current, lessons=lessons,
                nextLesson=pending or next((q for q in lesson_numbers() if not lessons[q]['done']), None))
