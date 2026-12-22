"""Linux follow-up problems and the graded labs around four chapter checks."""
from . import linux_depth_bridges, linux_depth_device, linux_depth_memory, linux_depth_process


def _contract(task):
    task.pop('lecture', None)
    # The C table driver declares solve in the supplied prelude. Show the
    # same declaration in the problem when the independent editor is blank.
    if task.get('id', '').startswith('lab-'):
        prototype = task['starter'].split(' {', 1)[0]
        task['prompt'] += f'\n\nDefine this function. The driver supplies `main`.\n\n```c\n{prototype};\n```'
        task['cases'] = [(title, data, want+'\n' if want else '') for title, data, want in task['cases']]
        task['examples'] = task['cases'][:1]


def tasks(catalogue, checks):
    reserved = {t.get('transferFrom') for t in catalogue.values()}
    for module in (linux_depth_process, linux_depth_memory, linux_depth_device):
        for t in module.tasks():
            unit = t['skill'][:4]
            source = checks[unit]
            if source in reserved:
                continue
            if catalogue[source]['skill'] != t['skill']:
                raise ValueError('Review changed Linux exercise for '+unit)
            _contract(t)
            t.update(id='changed-'+unit.lower(), requires=[source], transferFrom=source, type='Variation')
            yield t

    for stage, slug, t in linux_depth_bridges.tasks():
        unit = t['skill'][:4]
        source = checks[unit]
        _contract(t)
        t.pop('transferFrom', None)
        t.update(id='bridge-'+unit.lower()+'-'+slug, unit=unit, type='Lab',
                 theory=linux_depth_bridges.THEORY[slug])
        t[stage] = unit
        if stage == 'after':
            t.update(requires=[source], starter='')
        else:
            t['requires'] = catalogue[source]['requires']
        yield t
