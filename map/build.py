"""Build the shareable, offline skill map from the Markdown syllabi."""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LANES = {
    'C': ('c', 'C programming', 'Write code you can trust', [
        (101, 'First programs'), (105, 'Memory and representation'),
        (110, 'Craft and debugging'), (113, 'Interfaces and data'),
        (117, 'Concurrency and storage'), (120, 'Production C')]),
    'L': ('linux', 'Linux & kernel', 'Follow a request into the kernel', [
        (101, 'Files and permissions'), (105, 'Processes and I/O'),
        (109, 'Signals, services and threads'), (113, 'Inside the kernel'),
        (116, 'Scheduling and kernel locks'), (120, 'Memory management'), (125, 'VFS and storage'), (128, 'Filesystem internals'),
        (131, 'Devices and networking'), (135, 'Isolation and investigation')]),
    'H': ('hardware', 'Hardware & systems', 'Explain where the time went', [
        (101, 'Digital machinery'), (105, 'Inside a processor'),
        (109, 'Cache and translation'), (112, 'Numerical computing'),
        (116, 'Multicore programming'), (120, 'Queues and reclamation'), (122, 'I/O and networking'),
        (125, 'Low-latency systems')]),
    'A': ('algorithms', 'Algorithms', 'Derive a solution under pressure', [
        (101, 'Arrays and reasoning'), (105, 'Order and lookup'),
        (109, 'Containers and recursion'), (113, 'Graphs and greedy choices'),
        (117, 'Strings and range queries'), (119, 'Dynamic programming'),
        (123, 'Subsequences, intervals and trees'), (126, 'Advanced DP'),
        (129, 'Blind problem solving')]),
    'S': ('systemverilog', 'SystemVerilog', 'Build a processor one wire at a time', [
        (101, 'Gates and arithmetic'), (103, 'Clocks and state'),
        (106, 'Monitors, wiring and queues'), (109, 'Processors and pipelines'),
        (111, 'Verification lab')]),
}


def parse(lane, source):
    chunks = source.split('\n## ')[1:]
    if not chunks:
        raise ValueError('Empty lane ' + lane)
    for i, chunk in enumerate(chunks, 101):
        heading, *lines = chunk.splitlines()
        key, title = heading.split(' · ', 1)
        if key != f'{lane}{i}':
            raise ValueError(f'Unexpected topic number {heading}')
        topic = dict(id=key, title=title, skills=[])
        for line in lines:
            if not line.strip():
                continue
            if line.startswith('- **'):
                m = re.fullmatch(r'- \*\*(.+?)\*\* — (.+?) → (.+)', line)
                if not m:
                    raise ValueError(f'Bad skill in {key}: {line}')
                topic['skills'].append(m.groups())
            else:
                m = re.fullmatch(r'\*\*(Requires|Goal|Challenge|Return)\*\* (.+)', line)
                if not m or m[1].lower() in topic:
                    raise ValueError(f'Unexpected line in {key}: {line}')
                topic[m[1].lower()] = m[2]
        if not all(topic.get(k) for k in ('goal','challenge','return','requires','skills')):
            raise ValueError('Incomplete topic ' + key)
        req = topic['requires']
        topic['requires'] = [] if req.lower() == 'none' else req.split(', ')
        for prev in topic['requires']:
            if prev.startswith(lane) and prev >= key:
                raise ValueError(f'{key} needs a later topic {prev}')
        names = [s[0] for s in topic['skills']]
        if len(set(names)) != len(names) or len(names) < 5:
            raise ValueError('Duplicate or missing skills in ' + key)
        yield topic


def build():
    nodes = {}
    lanes = {}
    for lane, (filename, title, blurb, groups) in LANES.items():
        source = (ROOT / 'syllabi' / (filename + '.md')).read_text(encoding='utf8')
        topics = list(parse(lane, source))
        for topic in topics:
            nodes[topic['id']] = topic
        starts = [i - 101 for i, _ in groups] + [len(topics)]
        if starts[0] or any(a >= b for a, b in zip(starts, starts[1:])):
            raise ValueError('Empty or out of order group in ' + lane)
        lanes[lane] = dict(title=title, blurb=blurb, groups=[
            dict(title=name, ids=[t['id'] for t in topics[a:b]])
            for (_, name), a, b in zip(groups, starts, starts[1:])])
        print(title, len(topics), 'topics,', sum(len(t['skills']) for t in topics), 'skills')

    # Keep an explicit registry so a reorder cannot silently reassign learner history.
    registry = HERE / 'ids.json'
    current = json.loads(registry.read_text()) if registry.exists() else {}
    names = {f"{key}.{i}": skill[0] for key, node in nodes.items()
             for i, skill in enumerate(node['skills'], 1)}
    for skill, title in names.items():
        if skill in current:
            if current[skill]['name'] != title:
                raise ValueError(f'{skill} changed. Migrate map/ids.json deliberately before rebuilding.')
        else:
            slug = re.sub('[^a-z0-9]+', '-', title.lower()).strip('-')
            current[skill] = dict(id=skill.split('.')[0].lower() + '-' + slug, name=title)
    if set(names) != set(current) or len({v['id'] for v in current.values()}) != len(names):
        raise ValueError('A stable skill ID is missing or duplicated')
    registry.write_text(json.dumps(current, indent=2, ensure_ascii=False) + '\n')
    seen = set()
    def check(key, stack=()):
        if key in seen:
            return
        if key not in nodes or key in stack:
            raise ValueError('Missing or cyclic prerequisite ' + str(stack + (key,)))
        for before in nodes[key]['requires']:
            check(before, stack + (key,))
        seen.add(key)
    for key in nodes:
        check(key)
    print('Total', len(nodes), 'topics,', sum(len(t['skills']) for t in nodes.values()), 'skills')
    data = json.dumps([lanes, nodes], ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    rounds = json.loads((HERE/'rounds.json').read_text())
    for card in rounds:
        if card['topic'] not in nodes or not all(card.get(k) for k in ('title', 'prompt', 'example', 'hint', 'check', 'change')):
            raise ValueError(f"Bad challenge {card.get('title')}")
    cards = json.dumps(rounds, ensure_ascii=False).replace('<', r'\u003c')
    html = (HERE/'template.html').read_text(encoding='utf8')
    for label, contents in [('STYLE', (HERE/'style.css').read_text()), ('LOGIC', (HERE/'map.js').read_text()), ('PATHS', data), ('ROUNDS', cards)]:
        tag = '<!--' + label + '-->'
        if html.count(tag) != 1:
            raise ValueError('Bad insertion point ' + tag)
        html = html.replace(tag, contents)
    (ROOT/'skill-map.html').write_text(html, encoding='utf8')


if __name__ == '__main__':
    build()
