"""Rebuild the local skill index, preserving the shared skill map."""
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SYLLABUS = (HERE / "../../syllabi/algorithms.md").read_text()
PREAMBLE = """# Algorithms · The lecture shelf

A lecture is a set of encounters with one idea. There is no prize for reading a chapter in one sitting. Stop at the first prediction, draw a tiny instance and try to break your own explanation. Close the page before the blank-file build. Use C17 by default. Pseudocode describes a contract, leaving storage, cleanup, overflow checks and tests in your hands.

**New here?** Start with the [C path](../../syllabi/c.md) through C102 and [A101](A101.md). If you already know recursion, [A119](A119.md) is a good way to sample the style. The [syllabus](../../syllabi/algorithms.md) is the authoritative prerequisite graph. [Practice notes](../../labs/algorithms.md) use an older numbering scheme.

**Bring your own evidence.** Keep four marks for each skill. A good prediction earns recall credit. A working program checked against a simple independent oracle earns implementation credit. A minimal failing input and an explanation of its first wrong step earn diagnosis credit. Solving a changed problem without directions earns transfer credit. A hint makes the attempt assisted. Time starts when you see the prompt and ends at a checked answer. Write down interruptions separately. Rerun a fresh variation on another day. A quick guess with no argument stays unverified.

**Cold rounds.** Ask a partner to lift a cold prompt out of context, or shuffle several old prompts with the headings hidden. Use the times as suggested practice limits. Give yourself a separate attempt to fix an error afterwards. For the full interview format see A130.

## Contents

Status here describes authored Markdown. The live course and its automated grading are separate. Skills are numbered in [map](../../skill-map.html) order.

| Topic | Requires | Skills | Lecture |
|---|---|---|---|
"""
chapters = re.split(r'^## ', SYLLABUS, flags=re.M)[1:]
rows = []
mapping = []
for raw in chapters:
    topic, text = raw.split('\n',1)
    code, name = topic.split(' · ')
    prereq = re.search(r'^\*\*Requires\*\* (.*)',text,re.M)[1]
    skills = re.findall(r'^- \*\*(.*?)\*\*',text,re.M)
    path = HERE / (code+'.md')
    status='Planned'
    if path.exists():
        body=path.read_text()
        assert body.count('<details>')==body.count('</details>'), code
        assert body.count('```')%2==0, code
        status=f'[{body.split(" · ",1)[1].splitlines()[0]}]({code}.md)'
    rows.append(f'| {code} · {name} | {prereq} | {len(skills)} | {status} |')
    mapping.append(f'### {code} · {name}\n\n'+'\n'.join(f'- {code}.{i} · {skill}' for i,skill in enumerate(skills,1)))
assert len(rows)==30
(HERE/'README.md').write_text(PREAMBLE+'\n'.join(rows)+'\n\n## Skill crosswalk\n\n'+'\n\n'.join(mapping)+'\n')
