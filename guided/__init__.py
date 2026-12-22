"""The two hands-on paths reuse studio drafts, versioned checks and evidence."""
from functools import lru_cache

from . import c_foundations, c_middle, c_advanced, kernel, sv_begin, sv_advanced, sv_verification
from . import c_support, sv_support

SUPPORTED = {**c_support.SUPPORTED, **sv_support.SUPPORTED}


def sequence():
    """Insert each kernel model as soon as its C building blocks are available."""
    for unit in c_foundations.UNITS + c_middle.UNITS + c_advanced.UNITS:
        yield unit['topic'], unit
        for n, lab in enumerate(kernel.UNITS, 101):
            if lab['after'] == unit['topic']:
                yield f'K{n}', lab
    for unit in sv_begin.UNITS + sv_advanced.UNITS + sv_verification.UNITS:
        yield unit['topic'], unit


def tasks(*, original=False):
    for code, unit in sequence():
        sv = code.startswith('S')
        level = (int(code[1:]) - 101) // (4 if sv else 8)
        for n, lesson in enumerate(unit['lessons'], 1):
            project = n == len(unit['lessons'])
            tag = 'Mini-project' if project else 'Circuit' if sv else 'Kernel model' if code[0]=='K' else 'Guided C'
            task = dict(lesson)
            # Theory comes before an attempt. The takeaway and worked code unlock together.
            task['theory'] = task.pop('explain')
            task['explain'] = task.pop('takeaway')
            task.update(id=f'step-{code.lower()}-{n}', unit=code, stepTopic=unit['topic'],
                        project=project, kind='sv' if sv else 'code', guided=True, type=tag,
                        evidence={lesson['skill']: ['implementation']},
                        minutes=(7 + 4*level if project else 2 + level + (n > 2)),
                        difficulty=('Foundation','Intermediate','Advanced')[level])
            if not sv:
                task['examples'] = lesson['cases'][:1]
            if code.startswith('K'):
                # The Linux skill describes what this models. Only the C
                # hook is needed to run the model in the introductory path.
                task['requires'] = [unit['after']]
            if not original and task['id'] in SUPPORTED:
                # Grading is unchanged. The digest still identifies the exact starter.
                task.update(SUPPORTED[task['id']], supported=True)
                if task['id']=='step-s108-5':
                    task['explain'] = 'With two bytes queued, a simultaneous pop and push makes the old tail the new front. The new offer waits its turn.'
            yield task


@lru_cache(maxsize=1)
def index():
    """Public navigation only. Never include solutions, private vectors or hints."""
    from training import CATALOGUE
    from catalogue import entry, freeze, TOPICS
    from .curriculum import order
    by_unit, links, definitions = {}, {}, {}
    for code, unit in sequence():
        by_unit[code]=dict(id=code, topic=unit['topic'], title=unit['title'],
                           intro=unit['intro'], after=unit.get('after'), lessons=[])
    # A larger starter edit does not invalidate work on an identical contract.
    # Exercises whose tests changed are separate versions in History.
    for original in (True, False):
        for prior in tasks(original=original):
            previous = entry(prior, 'steps')
            key = prior['id']
            if CATALOGUE[key]['version'] == previous['version']:
                definitions[freeze(previous)[0]] = key
    for t in CATALOGUE.values():
        if t['origin'] not in ('steps', 'build'):
            continue
        key = t['id']
        definitions[freeze(t)[0]] = key
        if t['unit'].startswith('K'):
            # Earlier models inherited the Linux skill prerequisites. A
            # metadata-only correction must not orphan a saved model.
            prior = dict(t, requires=TOPICS[t['skill'][:4]]['requires'])
            definitions[freeze(prior)[0]] = key
        info = {k:t[k] for k in ('id','title','skill','project','minutes')}
        info['stage'] = ('Build' if t.get('build') else 'Independent' if not t['guided']
                         else 'Supported' if t.get('supported') or t['project'] else 'Guided')
        by_unit[t['unit']]['lessons'].append(info)
        if t.get('build') or t.get('bridge'):
            continue
        topic = links.setdefault(t['stepTopic'],dict(guided=key,guidedSkills={}))
        if t['skill'].startswith(t['stepTopic']+'.'):
            topic['guidedSkills'].setdefault(t['skill'], key)
    for unit in by_unit.values():
        lessons = {l['id']: l for l in unit['lessons']}
        unit['lessons'] = [lessons[key] for key in order(lessons, CATALOGUE)]
    return list(by_unit.values()), links, definitions


def links(topic):
    return index()[1].get(topic, {})


def progress(db):
    """Previous passes survive a new draft. Archived definitions stay in History."""
    definitions = index()[2]
    result = {}
    for copy, key, closed in db.execute(
            """SELECT id,definition,closed FROM drafts WHERE exercise LIKE 'step-%'
               OR exercise LIKE 'build-%' OR exercise LIKE 'bridge-%' ORDER BY id"""):
        if key in definitions:
            row = result.setdefault(definitions[key], {})
            row.update(copy=copy, passed=bool(closed or row.get('passed')), open=not closed)
    return result


def outline(course):
    import hdl_runner
    from progression import checks, PRACTICE
    # Keep the handoff separate from the versioned exercise definition.
    units = [dict(u, advice=PRACTICE.get(u['id']), check=checks().get(u['id'])) for u in index()[0]]
    with course.db() as db:
        return dict(units=units, progress=progress(db), simulator=hdl_runner.available())
