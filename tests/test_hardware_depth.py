"""Exercise real hardware return contracts, trace oracles and blank editor views."""
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import progression
import runner
import studio
from training import CATALOGUE, Course


CHANGED = {k:t for k,t in CATALOGUE.items() if k.startswith('changed-h') and k.removeprefix('changed-h').isdigit()}
BRIDGES = {k:t for k,t in CATALOGUE.items() if k.startswith('bridge-h')}
NEW = {**CHANGED, **BRIDGES}


class HardwareDepth(unittest.TestCase):
    def test_one_changed_problem_per_chapter(self):
        checks = {k:v for k,v in progression.checks().items() if k.startswith('H')}
        changes = [t for t in CATALOGUE.values() if t.get('transferFrom') in checks.values()]
        self.assertEqual(len(checks), 27)
        self.assertEqual(Counter(t['transferFrom'] for t in changes), Counter(checks.values()))
        self.assertEqual(len(CHANGED), 25)
        self.assertEqual(CATALOGUE['tiny-step-call']['transferFrom'], checks['H103'])
        self.assertEqual(CATALOGUE['changed-span']['transferFrom'], checks['H116'])
        for key, task in CHANGED.items():
            with self.subTest(key=key):
                unit = task['skill'][:4]
                parent = checks[unit]
                self.assertEqual(task['transferFrom'], parent)
                self.assertEqual(task['requires'], [parent])
                self.assertEqual(task['skill'], CATALOGUE[parent]['skill'])
                self.assertNotEqual(task['prompt'], CATALOGUE[parent]['prompt'])
                self.assertEqual(task['evidence'], {task['skill']: ['implementation']})

    def test_blank_views_and_bridge_order(self):
        self.assertEqual({t['unit'] for t in BRIDGES.values()}, {'H107','H112','H120','H127'})
        with TemporaryDirectory(prefix='hardware-depth-') as tmp:
            course = Course(Path(tmp))
            for key, task in NEW.items():
                with self.subTest(key=key):
                    if key in BRIDGES:
                        unit = task['unit']
                        order = progression.lesson_ids()[unit]
                        self.assertGreater(order.index(key), order.index(unit))
                        self.assertEqual(task['requires'], [progression.checks()[unit]])
                        data = dict(id=key, lesson=key)
                    else:
                        data = dict(id=key, blind=True)
                    draft = studio.begin(course, data)['id']
                    view = studio.view(course, draft)
                    self.assertFalse(view['source'])
                    self.assertFalse(view['hints'])
                    self.assertTrue(task['privateChecks'])
                    self.assertFalse(set(view) & {'cases', 'harness', 'solution', 'explain'})
                    signature = task['solution'].split(' {\n', 1)[0]
                    self.assertIn(signature + ';', view['prelude'])
                    if key in CHANGED:
                        self.assertFalse(view['skill'])
                        self.assertFalse(view['requires'])
                    else:
                        self.assertTrue(view['theory'])

    def test_solutions_and_reproducible_examples(self):
        for key, task in NEW.items():
            with self.subTest(key=key):
                self.assertEqual(task['examples'], task['cases'][:1])
                self.assertGreaterEqual(len(task['cases']), 10)
                self.assertGreaterEqual(len(set(row[2] for row in task['cases'])), 2)
                self.assertEqual(len(set(row[1] for row in task['cases'])), len(task['cases']))
                result = runner.assess(task, task['solution'])
                self.assertTrue(result['ok'], result)
                self.assertEqual(result['passed'], len(task['cases']))
                _, data, expected = task['examples'][0]
                trial = runner.assess(task, task['solution'], stdin=data)
                self.assertFalse(trial['error'], trial)
                self.assertEqual(trial['output'].rstrip(), expected.rstrip())

    def test_extra_lab_keeps_the_original_blind_return(self):
        with TemporaryDirectory(prefix='hardware-transfer-') as tmp:
            today = date(2026, 12, 1)
            course = Course(Path(tmp), clock=lambda: today)

            def submit(key, **options):
                draft = studio.begin(course, dict(id=key, **options))['id']
                saved = studio.update(course, dict(op='save', draft=draft, revision=0,
                                                   source=CATALOGUE[key]['solution']))
                result = studio.update(course, dict(op='submit', draft=draft, revision=saved['revision']))
                self.assertTrue(result['done'], result['outcome'])
                return result

            base = submit(progression.checks()['H120'], lesson='H120')
            self.assertEqual(base['returnDue'], str(today + timedelta(days=7)))
            lab = submit('bridge-h120-handoff', lesson='bridge-h120-handoff')
            self.assertFalse(lab['outcome'].get('transfer'))
            today += timedelta(days=7)
            returned = submit('changed-h120', blind=True)
            self.assertTrue(returned['outcome']['transfer'])

    def reject_change(self, task, old, new):
        self.assertIn(old, task['solution'])
        result = runner.assess(task, task['solution'].replace(old, new, 1))
        self.assertFalse(result['error'], result)
        self.assertFalse(result['ok'], result)
        self.assertIn('mismatch', result['results'][-1]['reason'], result)

    def test_changed_rules_matter(self):
        for chapter, old, new in [
            (101, 'out[n-1] += 2 * carry;', ''),
            (102, 'physical[i] < 0 || ', ''),
            (104, 'at + 4 <= size', 'at < size'),
            (105, 'if (active[i])', 'if (active[i-1])'),
            (106, 'load[i] ? 3 : 1', 'load[i] ? 2 : 1'),
            (107, 'd >= 0', 'd > 0'),
            (108, 'if (!committed[i])', 'if (committed[i] < 0)'),
            (109, '(tag[k] * sets + k) * line', 'tag[k] * sets + k'),
            (110, 'length[i] - 1', 'length[i]'),
            (111, 'product + running[i] / 2', 'product'),
            (112, '(width - offset[i]) % width', 'offset[i]'),
            (113, '(e - 1)', 'e'),
            (114, 'r * stride + c', 'r * width + c'),
            (115, ' && home[p] < 0', ''),
            (117, 'data[c][j]; break;', 'data[c][j];'),
            (118, 'total * prefix / sum', '(total * prefix + sum - 1) / sum'),
            (119, ' + old[left]', ' + (i % width ? old[left] : 0)'),
            (120, 'items > capacity', 'items >= capacity'),
            (121, '&& !weak[i]', '&& weak[i] < 2'),
            (122, 'if (out[i])', 'if (vectors)'),
            (123, 'if (event[i] < 0) continue;', 'if (event[i] < 0) { quoted = 0; continue; }'),
            (124, 'queued[i] >= high', 'queued[i] > high'),
            (125, 'need > free_count[q]', 'need >= free_count[q]'),
            (126, 'at_or_below += count[j]', 'at_or_below += count[j] > 0'),
            (127, '(next[s]+1) % 256', 'next[s]+1'),
        ]:
            with self.subTest(chapter=chapter):
                self.reject_change(CHANGED[f'changed-h{chapter}'], old, new)

    def test_labs_reject_shortcuts(self):
        for name, old, new in [
            ('107-retire', 'k < 2', 'k < 3'),
            ('107-retire', 'next - head < slots', 'slots > 0'),
            ('107-retire', 'out[head] = -cycle', 'out[head] = -finished[head]'),
            ('107-retire', 'd >= 0 &&', 'd > 0 &&'),
            ('112-listing', 'gap[i] >= 32', 'gap[i] > 32'),
            ('112-listing', 'count[i] / 8', '(count[i] + 7) / 8'),
            ('112-listing', 'valid[i] &&', 'valid[i] >= 0 &&'),
            ('120-handoff', 'used == 4', '(used == 4 && !r->reading)'),
            ('120-handoff', 'r->reading || !used', 'r->reading || (!used && !r->pending)'),
            ('120-handoff', 'r->reading = 0;', 'r->reading = 0; r->slot[0] = r->slot[1];'),
            ('127-overload', 'int left = (s->bytes + 6) / 7;', 'int left = s->bytes / 7;'),
            ('127-overload', 's->unread += arrivals;', 's->unread = arrivals;'),
            ('127-overload', 's->done += held - left;', 's->done += held && left == 0;')
        ]:
            with self.subTest(name=name, mistake=new):
                self.reject_change(BRIDGES['bridge-h'+name], old, new)
