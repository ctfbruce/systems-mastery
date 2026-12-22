"""Independent hardware problems and follow-up labs for the recommended checks."""
from practice_labs import differential, lab


def exercise(skill, title, minutes, params, columns, prompt, hints, explain,
             body, cases, *, vector=False, limit=128, minimum=1):
    """Use the same public Run format as a lecture lab without exposing a lecture link."""
    t = lab(skill, title, minutes, params, columns, prompt, *hints, explain,
            body, cases, vector=vector, minimum=minimum, limit=limit)
    del t['lecture']
    return t


def compared(number, oracle, examples, draw):
    return differential(10900 + number, oracle, examples, draw, count=6)


def _blank(task):
    # The prelude shows the public declaration in both the lesson and a fresh draft.
    task['starter'] = ''
    task['prompt'] += ('\n\nDefine the C17 function declared in the provided interface. '
                       'The driver supplies `main`.')
    return task


def tasks(catalogue, checks):
    from . import hardware_arch, hardware_bridges, hardware_data, hardware_io
    reserved = {t.get('transferFrom') for t in catalogue.values()}
    for module in (hardware_arch, hardware_data, hardware_io):
        for task in module.tasks():
            unit = task['skill'][:4]
            source = checks[unit]
            if source in reserved:
                continue
            if catalogue[source]['skill'] != task['skill']:
                raise ValueError('Review changed hardware problem for ' + unit)
            task.update(id='changed-' + unit.lower(), transferFrom=source,
                        requires=[source], type='Variation')
            yield _blank(task)
    for slug, task in hardware_bridges.tasks():
        unit = task['skill'][:4]
        task.update(id='bridge-' + unit.lower() + '-' + slug, unit=unit, after=unit,
                    theory=hardware_bridges.THEORY[unit], requires=[checks[unit]], type='Lab')
        yield _blank(task)
