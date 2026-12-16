"""Rebuild the local skill index, preserving the shared skill map."""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SYLLABUS = (HERE / "../../syllabi/algorithms.md").read_text()
PREAMBLE = """# Algorithms · The lecture shelf

A lecture is a set of encounters with one idea. There is no prize for reading a chapter in one sitting. Stop at the first prediction, draw a tiny instance and try to break your own explanation. Close the page before the blank-file build. Use C17 by default. Pseudocode describes a contract, leaving storage, cleanup, overflow checks and tests in your hands.

**New here?** Start with the [C path](../../syllabi/c.md) through C102 and [A101](A101.md). If you already know recursion, [A119](A119.md) is a good way to sample the style. The [syllabus](../../syllabi/algorithms.md) is the authoritative prerequisite graph. [Practice notes](../../labs/algorithms.md) use an older numbering scheme.

**Bring your own evidence.** Keep four marks for each skill. A good prediction earns recall credit. A working program checked against a simple independent oracle earns implementation credit. A minimal failing input and an explanation of its first wrong step earn diagnosis credit. Solving a changed problem without directions earns transfer credit. A hint makes the attempt assisted. Time starts when you see the prompt and ends at a checked answer. Write down interruptions separately. Rerun a fresh variation on another day. A quick guess with no argument stays unverified.

**Cold rounds.** Ask a partner to lift a cold prompt out of context, or shuffle several old prompts with the headings hidden. Use the times as suggested practice limits. Give yourself a separate attempt to fix an error afterwards. For the full interview format see [A130](A130.md). It includes six separate first-attempt prompts. Keep the examiner’s booklet closed until the clock stops.

**Example checks.** From this directory, run `python3 -B check.py` with Python 3.10+ and GCC. For a quick check use `python3 -B check.py A119`. The script checks links, numbered skill coverage and selected worked examples in each chapter. It compiles the three C17 examples directly from their Markdown and compares several algorithms against small independent oracles. The exercises use these as illustrations. They still need your own implementations, tests and explanation. To regenerate this index after edits, run `python3 -B index.py`.

## Contents

Status here describes authored Markdown. The live course and its automated grading are separate. Skills are numbered in [map](../../skill-map.html) order.

| Topic | Requires | Skills | Lecture |
|---|---|---|---|
"""


def validate_page(path, body):
    details = body.count('<details>')
    assert details == body.count('</details>') == body.count('<summary>'), path
    # The web reader recognises these tags only on lines of their own.
    assert details == len(re.findall(r'^</details>$', body, re.M)), path
    assert body.count('```') % 2 == 0, path
    for link in re.findall(r'\[[^\]]+\]\(([^)]+)\)', body):
        if '://' not in link:
            assert (path.parent / link.split('#')[0]).exists(), (path, link)


def build():
    ids = json.loads((HERE / '../../map/ids.json').read_text())
    chapters = re.split(r'^## ', SYLLABUS, flags=re.M)[1:]
    rows = []
    mapping = []
    covered = {}
    for raw in chapters:
        topic, text = raw.split('\n', 1)
        code, name = topic.split(' · ')
        prereq = re.search(r'^\*\*Requires\*\* (.*)', text, re.M)[1]
        skills = re.findall(r'^- \*\*(.*?)\*\*', text, re.M)
        path = HERE / f'{code}.md'
        body = path.read_text()
        validate_page(path, body)
        heading = body.splitlines()[0]
        assert heading.startswith(f'# {code} · '), path
        sections = re.findall(rf'^## {code}\.(\d+)(?:–(\d+))? · ', body, re.M)
        spans = [i for a, b in sections for i in range(int(a), int(b or a) + 1)]
        assert spans == list(range(1, len(skills) + 1)), (code, spans)
        status = f'[{heading.split(" · ", 1)[1]}]({code}.md)'
        rows.append(f'| {code} · {name} | {prereq} | {len(skills)} | {status} |')
        entries = [f'### [{code} · {name}]({code}.md)\n']
        for i, skill in enumerate(skills, 1):
            covered[f'{code}.{i}'] = skill
            entries.append(f'- {code}.{i} · {skill}')
        mapping.append('\n'.join(entries))
    assert len(rows) == 30
    assert covered == {k: v['name'] for k, v in ids.items() if k.startswith('A')}
    for path in (HERE / 'rounds').glob('*.md'):
        validate_page(path, path.read_text())
    readme = PREAMBLE + '\n'.join(rows) + '\n\n## Skill crosswalk\n\n' + '\n\n'.join(mapping) + '\n'
    validate_page(HERE / 'README.md', readme)
    return readme


if __name__ == '__main__':
    (HERE / 'README.md').write_text(build())
