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
    return {k: [l['id'] for l in units()[k]['lessons']] if k in units() else [k] for k in ORDER}


@lru_cache(maxsize=1)
def lesson_numbers():
    return {key: n for n, key in enumerate(
        (lesson for k in CORE for lesson in lesson_ids()[k]), 1)}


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
    # A supported project opens other topics for exploration. Coverage on the
    # recommended route requires the final build, or the project in a kernel lab.
    return (set(studied) - units().keys()) | {
        key for key, unit in units().items()
        if steps.get(unit['lessons'][-1]['id'], {}).get('passed')}


def _entry(key, steps):
    """Use the actual exercise skill, including C work in early kernel models."""
    from training import CATALOGUE
    unit = units().get(key)
    if unit:
        lessons = unit['lessons']
        if lessons[-1]['stage']=='Build' and steps.get(lessons[-2]['id'], {}).get('passed'):
            step = lessons[-1]
        else:
            step = next((l for l in lessons if not steps.get(l['id'], {}).get('passed')), lessons[-1])
        return dict(title=unit['title'], route='steps/'+step['id'], lesson=step['title'],
                    skill=step['skill'])
    task = CATALOGUE[checks()[key]]
    return dict(title=TOPICS[key]['title'], route='lesson/'+key, lesson=task['title'],
                skill=task['skill'])


def summary(db, studied):
    """Lightweight handoff for Today and lesson pages, without reading the CPU checkout."""
    steps = guided.progress(db)
    done = _complete(studied, steps)
    key = next((k for k in CORE if k not in done), None)
    focus = dict(id=key, number=NUMBERS[key], why=WHY[key], **_entry(key, steps)) if key else None
    return dict(count=len(done.intersection(CORE)), total=len(CORE), next=focus, numbers=NUMBERS,
                lessonNumbers=lesson_numbers())
