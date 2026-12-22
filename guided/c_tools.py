"""C starter templates shared by the early lessons and kernel models."""
from textwrap import dedent, indent


def _main(body):
    return '#include <stdio.h>\nint main(void) {\n' + indent(dedent(body).strip(), '    ') + '\n}\n'


def _step(skill, title, explain, prompt, program, before, after, cases, hint, nudge, takeaway, harness='', **extras):
    """Keep starter and solution in sync around the one piece being practised."""
    template = dedent(program).strip() + '\n'
    assert template.count('@@') == 1
    line = template.partition('@@')[0].split('\n')[-1]
    margin = line[:len(line) - len(line.lstrip())]

    def fill(code):
        return template.replace('@@', dedent(code).strip().replace('\n', '\n' + margin))

    return dict(skill=skill, title=title, explain=explain, prompt=prompt,
                starter=fill(before), solution=fill(after), cases=cases,
                hints=[hint, nudge], takeaway=takeaway, harness=harness, **extras)
