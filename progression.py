"""Recommended course order shared by Today, the skill map and the editors."""
from functools import lru_cache

from catalogue import TOPICS
from progression_plan import PHASES, EXTRA_BEFORE
from progression_advice import PRACTICE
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


@lru_cache(maxsize=1)
def lesson_ids():
    from training import CATALOGUE
    from guided.curriculum import order
    result = {k: [l['id'] for l in units()[k]['lessons']] if k in units() else [k] for k in ORDER}
    for task in CATALOGUE.values():
        if task['origin'] == 'lab':
            result[task['unit']].append(task['id'])
    for k in CORE:
        if k not in units():
            result[k] = order(result[k], CATALOGUE)
    return result


def paired_unit(key):
    """Accept only a public paired lesson or one of its associated graded labs."""
    from training import CATALOGUE
    if key in CORE and key not in units():
        return key
    task = CATALOGUE.get(key)
    return task['unit'] if task and task['origin'] == 'lab' else None


def paired_id(key):
    topic = paired_unit(key)
    return (checks()[topic] if key == topic else key) if topic else None


@lru_cache(maxsize=1)
def lesson_numbers():
    return {key: n for n, key in enumerate(
        (lesson for k in CORE for lesson in lesson_ids()[k]), 1)}


@lru_cache(maxsize=1)
def checks():
    from training import CATALOGUE
    return pathways.primary_checks(CATALOGUE)


def lab_progress(db):
    from training import CATALOGUE
    # Replaying a different exercise in the same topic never closes a lab.
    keys = {paired_id(k): k for topic in CORE if topic not in units() for k in lesson_ids()[topic]}
    passed = {}
    for exercise, version in db.execute("""
            SELECT DISTINCT a.exercise,a.version FROM attempts a
            JOIN observations o ON o.attempt=a.id WHERE o.counted AND a.ok"""):
        if exercise in keys and version == CATALOGUE[exercise]['version']:
            passed[keys[exercise]] = dict(passed=True)
    return passed


def _complete(steps):
    done = set()
    for key in CORE:
        ids = lesson_ids()[key]
        if key in units():
            # Completing the build lets an experienced learner skip earlier drills.
            last = next((l['id'] for l in units()[key]['lessons'] if l['stage']=='Build'), ids[-1])
        else:
            last = key
        if all(steps.get(item, {}).get('passed') for item in ids[ids.index(last):]):
            done.add(key)
    return done


def _entry(key, steps):
    from training import CATALOGUE
    unit = units().get(key)
    ids = lesson_ids()[key]
    # After the checkpoint, lead straight into its integration work.
    checkpoints = ([l['id'] for l in unit['lessons'] if l['project'] or l['stage']=='Build']
                   if unit else [key])
    for check in reversed(checkpoints):
        if steps.get(check, {}).get('passed'):
            ids = ids[ids.index(check):]
            break
    item = next((i for i in ids if not steps.get(i, {}).get('passed')), ids[-1])
    task = CATALOGUE[item if unit else paired_id(item)]
    return dict(title=(unit or TOPICS[key])['title'], route=('steps/' if unit else 'lesson/')+item,
                lesson=task['title'], skill=task['skill'])


@lru_cache(maxsize=1)
def cpu_preparation():
    """Each CPU group shares its opening lesson recommendations. Some levels add more."""
    result = {}
    for phase in PHASES:
        for group in phase['groups']:
            if 'cpu' not in group:
                continue
            levels = ids(group)
            foundation = EXTRA_BEFORE[levels[0]]
            for level in levels:
                result[str(int(level[1:]))] = list(dict.fromkeys(
                    [*foundation, *EXTRA_BEFORE.get(level, [])]))
    return result


def _skills(steps):
    """Skills with a passed lesson. The skill map fills these bubbles in."""
    from training import CATALOGUE
    found = set()
    for item, state in steps.items():
        task = CATALOGUE.get(item) or CATALOGUE.get(paired_id(item) or '')
        if state.get('passed') and task:
            found.add(task['skill'])
    return found


def summary(db, studied):
    """Lightweight handoff for Today and lesson pages, without reading the CPU checkout."""
    steps = guided.progress(db) | lab_progress(db)
    done = _complete(steps)
    key = next((k for k in CORE if k not in done), None)
    focus = dict(id=key, number=NUMBERS[key], why=WHY[key], **_entry(key, steps)) if key else None
    # An optional build can be ready even if an unrelated lesson was skipped.
    prep = cpu_preparation()
    topics = {}
    for unit in sorted({u for group in prep.values() for u in group}):
        entry = _entry(unit, steps)
        topics[unit] = dict(title=entry['title'], route=entry['route'], covered=unit in done,
                            started=unit == key or any(i in steps for i in lesson_ids()[unit]))
    return dict(count=len(done.intersection(CORE)), total=len(CORE), next=focus, numbers=NUMBERS,
                covered=sorted(done), practised=sorted(_skills(steps)),
                cpuPrep=prep, cpuTopics=topics, lessonNumbers=lesson_numbers())
