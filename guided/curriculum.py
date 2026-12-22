"""Keep the lesson order, assigned exercise and transfer source in sync.

Exercises are versioned individually. Adding a checkpoint between two stable IDs
must never renumber a saved draft or change the meaning of its original pass.
"""
from collections import defaultdict


def order(lessons, catalogue):
    """Anchor extra steps to a named lesson, preserving author order at each anchor."""
    primary, before, after = [], defaultdict(list), defaultdict(list)
    for key in lessons:
        t = catalogue.get(key, {})
        if not t.get('bridge'):
            primary.append(key)
        elif 'before' in t:
            before[t['before']].append(key)
        else:
            after[t['after']].append(key)
    if (before.keys() | after.keys()) - set(primary):
        raise ValueError('Missing exercise for a practice step')
    return [entry for key in primary for entry in (*before[key], key, *after[key])]


def extend(items, add):
    from pathways import primary_checks
    checks = primary_checks(items)
    from . import c_entry, c_depth, c_capstone, sv_depth, sv_build_early, sv_build_late, blind_rounds
    items['build-c101'] = c_entry.strengthen(items['build-c101'])
    for key, build in items.items():
        if build['origin']=='build' and build['kind']=='sv':
            module = sv_build_early if build['unit'] <= 'S106' else sv_build_late
            items[key] = module.strengthen(build)
    for module in (c_entry, c_depth, sv_depth):
        for key, change in module.CHANGES.items():
            task = items[key]
            if task['origin'] != 'steps' or change.keys() - {
                'starter', 'theory', 'prompt', 'minutes', 'hints', 'explain', 'guided', 'supported'
            }:
                raise ValueError('Changes to the grader require a new version for ' + key)
            task.update(change)
            if not task['starter'].strip() or (task['kind']=='sv' and 'starter' in change):
                task['guided'] = False
        for t in module.tasks(items):
            add(dict(t, stepTopic=t['unit'], project=False, bridge=True), 'steps')
    add(c_capstone.task(), 'steps')
    for t in blind_rounds.tasks(items):
        add(t, 'contest')
    from . import hardware_depth, algorithm_depth, linux_depth
    for module in (hardware_depth, algorithm_depth, linux_depth):
        for t in module.tasks(items, checks):
            if t.get('transferFrom'):
                add(t, 'studio')
            else:
                add(dict(t, bridge=True), 'lab')
