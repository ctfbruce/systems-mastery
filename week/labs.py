"""Common format for independent week-one workshops."""
from textwrap import dedent


def lab(slug, title, skill, minutes, *, theory, prompt, starter, solution,
        hints, explain, cases, repair, harness=""):
    def clean(text):
        return dedent(text).strip()

    def code(text):
        return clean(text) + "\n" if text.strip() else ""

    return dict(id=slug, title=title, skill=skill, minutes=minutes, kind="code",
                block=3, workshop=True, theory=clean(theory), prompt=clean(prompt),
                starter=code(starter), solution=code(solution), harness=code(harness),
                hints=[clean(h) for h in hints], explain=clean(explain),
                cases=list(cases), repair=repair)
