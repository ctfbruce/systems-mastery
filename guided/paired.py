"""Public interfaces for writing paired labs without copying a worked starter."""
import re

# The defective implementation and the filesystem fixture are part of these problems.
KEEP_SOURCE = {'lab-5-streak', 'last-ticket'}


def interface(task):
    if task['kind'] != 'code' or task['id'] in KEEP_SOURCE or not task.get('harness'):
        return ''
    # Only project public declarations from learner-visible code. A few exercises
    # have two entry points. The provided type definitions stay in the prelude.
    lines = re.findall(r'^([a-zA-Z][\w ]* [a-zA-Z_]\w*\([^;{}]*?\))\s*\{',
                       task['starter'], re.M)
    return '\n'.join(line + ';' for line in lines)


def presentation(task, draft):
    spec = interface(task)
    show = bool(draft['hints'] or draft['closed'])
    blank = not task.get('starter') if task['origin']=='lab' else task['id'] not in KEEP_SOURCE
    return dict(contract=spec, blankLab=blank,
                starter=task['starter'] if show else '')


def context(topic, progress):
    """One ordered row per graded activity. Predictions carry no course credit."""
    from training import CATALOGUE
    from progression import lesson_ids, paired_id
    from .predictions import PREDICTIONS
    sequence = []
    for key in lesson_ids()[topic]:
        task = CATALOGUE[paired_id(key)]
        sequence.append(dict(id=key, exercise=task['id'], title=task['title'], minutes=task['minutes'],
                             passed=key in progress))
    return dict(prediction=PREDICTIONS[topic], activities=sequence)
