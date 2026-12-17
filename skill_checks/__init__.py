"""Skill-specific exercises. Keep evidence narrower than the syllabus project."""
from hashlib import sha256
from pathlib import Path

from catalogue import REGISTRY, SKILLS

ROOT = Path(__file__).parent


def tokens(source, literal=False):
    """Ordered tokens. Preserve case for paths, flags and other literal values."""
    text = source if literal else source.casefold()
    return text.replace('−', '-').replace(',', ' ').replace(';', ' ').split()


def records(path):
    for number, line in enumerate(path.read_text(encoding='utf8').splitlines(), 1):
        if not line or line.startswith('#'):
            continue
        tag, prompt, *choices, why = [s.strip() for s in line.split('|')]
        skill, scope, *flags = tag.split()
        if (skill not in SKILLS or scope not in ('D', 'P') or not prompt or not why
                or flags and (flags != ['literal'] or len(choices) != 1)
                or len(choices) not in (1, 3) or not all(choices)):
            raise ValueError(f'{path.name}:{number} invalid skill exercise')
        common = dict(skill=skill, scope=scope, prompt=prompt, explain=why,
                      title=SKILLS[skill], minutes=3, difficulty='Intermediate')
        if len(choices) == 1:
            yield dict(common, kind='response', type='Trace answer', starter='',
                       literal=bool(flags), solution=choices[0], evidence={skill:['tracing']})
        else:
            correct = choices[0]
            choices.sort(key=lambda label: sha256((skill+'|'+label).encode()).digest())
            yield dict(common, kind='quiz', type='Case question', choices=choices,
                       answer=choices.index(correct), evidence={skill:['understanding']})


def tasks():
    from .programs import programs
    for source in [programs(), *(records(p) for p in sorted(ROOT.glob('*.txt')))]:
        for task in source:
            skill = task['skill']
            # Keep the lecture's main build and its inline editor unchanged.
            task.pop('lecture', None)
            slug = REGISTRY[skill]['id']
            task.update(id='skill-'+slug, notebook='notebook-'+slug,
                        scope=task.get('scope', 'D'))
            yield task
