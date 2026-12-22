"""Independent Algorithms returns and extra labs for difficult transitions."""

from . import algorithm_bridges, algorithm_changes, algorithm_late


def _blank(task):
    """Make the contract readable in a blind copy, even when all scaffolding is hidden."""
    task.pop('lecture', None)
    signature, start, _ = task['starter'].partition(' {')
    if not start or not signature.endswith(')'):
        raise ValueError('Missing public function declaration for ' + task['skill'])
    task['prompt'] += ('\n\nImplement this C17 function. The driver supplies `main`.\n\n'
                       f'```c\n{signature};\n```')
    task['starter'] = ''
    return task


def tasks(catalogue, checks):
    reserved = {t.get('transferFrom') for t in catalogue.values()}
    for module in (algorithm_changes, algorithm_late):
        for task in module.tasks():
            unit = task['skill'][:4]
            source = checks[unit]
            if source in reserved:
                continue
            if catalogue[source]['skill'] != task['skill']:
                raise ValueError('Review the changed problem for ' + unit)
            task.update(id='changed-' + unit.lower(), transferFrom=source,
                        requires=[source], type='Variation')
            yield _blank(task)

    for when, slug, theory, task in algorithm_bridges.tasks():
        unit = task['skill'][:4]
        task.update(id=f'bridge-{unit.lower()}-{slug}', unit=unit, theory=theory, type='Lab')
        task[when] = unit
        if when == 'after':
            task['requires'] = [checks[unit]]
        yield _blank(task)
