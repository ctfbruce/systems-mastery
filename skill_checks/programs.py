"""Small executable contracts for individual skills."""
from catalogue import SKILLS
from practice_labs import lab


def function(skill, prompt, body, oracle, samples, why, *, params='', columns='a',
             limit=128, minimum=0, vector=False, minutes=15, scope='D', helpers=''):
    def cases():
        for i, sample in enumerate(samples):
            rows, *args = sample if params else (sample,)
            expected = oracle(rows, *args)
            yield ('Example' if i == 0 else f'Case {i+1}'), rows, expected, *args
    task = lab(skill, SKILLS[skill], minutes, params, columns, prompt,
               'Trace the public example by hand. Which boundary could change the result?',
               why, why, body, cases(), vector=vector, minimum=minimum, limit=limit, helpers=helpers)
    return dict(task, scope=scope, type='Skill implementation')


def programs():
    from . import c, algorithms, hardware, linux
    for source in (c, algorithms, hardware, linux):
        yield from source.tasks()
