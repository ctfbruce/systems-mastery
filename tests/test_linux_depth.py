"""Exercise the Linux delayed contracts, system calls and graded lab sequence."""
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import evidence
from guided import linux_depth
from progression import checks, lesson_ids
from runner import assess
import studio
from training import CATALOGUE, Course


EXISTING = {'L103', 'L106', 'L117'}
UNITS = {f'L{n}' for n in range(101, 138)}
NEW = {'changed-'+unit.lower() for unit in UNITS - EXISTING}
ADVANCED = {'L105', 'L113', 'L131', 'L137'}


class LinuxDepth(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        original = {k: t for k, t in CATALOGUE.items() if k not in NEW}
        cls.new = {t['id']: t for t in linux_depth.tasks(original, checks())}

    def test_each_new_problem_is_distinct_and_tied_to_the_right_check(self):
        changed = {key for key, t in self.new.items() if t.get('transferFrom')}
        self.assertEqual(changed, NEW)
        for key in changed:
            task = self.new[key]
            source = checks()[task['skill'][:4]]
            self.assertEqual(task['requires'], [source])
            self.assertEqual(task['transferFrom'], source)
            self.assertEqual(task['skill'], CATALOGUE[source]['skill'])
            self.assertNotEqual(task['prompt'], CATALOGUE[source]['prompt'])
            self.assertNotEqual(task['solution'], CATALOGUE[source]['solution'])
            self.assertTrue(task['privateChecks'])
            self.assertEqual(task['examples'], task['cases'][:1])
            self.assertGreaterEqual(len(task['cases']), 6)
        reserved = dict(CATALOGUE)
        reserved['alternate'] = dict(transferFrom=checks()['L137'])
        reserved.pop('changed-l137', None)
        self.assertNotIn('changed-l137', [t['id'] for t in linux_depth.tasks(reserved, checks())])

    def test_reference_programs_starters_and_learner_examples(self):
        for key, t in self.new.items():
            with self.subTest(key=key):
                r = assess(t, t['solution'])
                self.assertTrue(r['ok'], r)
                self.assertEqual(r['passed'], len(t['cases']))
                for _, data, expected in t['examples']:
                    example = assess(t, t['solution'], data)
                    self.assertFalse(example['error'], example)
                    self.assertEqual(example['output'], expected)
                if t['starter'].strip():
                    attempt = assess(t, t['starter'])
                    self.assertFalse(attempt['ok'], attempt)
                    self.assertFalse(attempt['error'], attempt)
                else:
                    self.assertIn('after', t)

    def test_reject_mistakes_at_runtime(self):
        for name, before, after in [
            ('101', '"$file"', '$file'),
            ('102', 'rm current', ':'),
            ('104', 'kind[i] == 1 || kind[i] == 2', 'kind[i] != 3'),
            ('105', 'return total ? total : result[i];', 'return result[i];'),
            ('107', 'done[c] = 1', 'done[c] = 0'),
            ('108', 'if (n >= 0)', 'if (n == 0) return -1;\n    if (n > 0)'),
            ('108', 'if (n >= 0)', 'unsigned char extra;\n    if (n > 0) (void)read(fd, &extra, 1);\n    if (n >= 0)'),
            ('109', 'pending |= bits[i]', 'pending = bits[i]'),
            ('110', 'if (event[i] == 3) return total;', ''),
            ('111', 'slot[t] = i + 1;', 'slot[t] = 0;'),
            ('112', 'if (stock) --stock;', 'if (stock > 1) --stock;'),
            ('113', 'if (seen[entry]) return -3;', 'if (seen[entry]) return -1;'),
            ('114', 'op[i] != 1 || ', ''),
            ('115', 'if (failed || held[r])', 'if ((failed && op[i] == 2) || held[r])'),
            ('116', 'due += out[i] * step;', 'due = tick[i] + step;'),
            ('118', 'return -1;', 'return maximum;'),
            ('119', '++depth[r];', 'depth[r] = 1;'),
            ('120', '&& !split[k]', '|| !split[k]'),
            ('121', 'at += align', 'at += align > 1 ? align/2 : 1'),
            ('122', 'released / size * size', '0'),
            ('123', '4096LL * reserve[c]', '4096LL * (reserve[c] ? pages[i] : 0)'),
            ('124', 'distance[j] >= cap', 'distance[j] > cap'),
            ('125', 'if (b == up[b]) return -1;', 'if (b == up[b]) return b;'),
            ('126', 'depth >= threshold', 'depth > threshold'),
            ('127', 'if (*left) return -1;', ''),
            ('128', 'found = pos;', 'return pos;'),
            ('129', 'op[i] == 2 && have[t]', 'op[i] >= 2 && have[t]'),
            ('130', 'if (kind[i] == 2) break;', 'if (kind[i] == 2) continue;'),
            ('131', 'if (!first_left[i]) done', 'done'),
            ('132', 'generation[i] <= last[s]', 'generation[i] < last[s]'),
            ('133', 'metric[i] < metric[best]', 'metric[i] <= metric[best]'),
            ('134', 'MSG_TRUNC', '0'),
            ('135', 'delta < length[i]', 'delta <= length[i]'),
            ('136', 'write && !writable[i]', 'write && !writable[i] && !s'),
            ('137', 'covered < least', 'covered <= least'),
            ('bridge-l105-open', 'close(fd);', ''),
            ('bridge-l113-boot-log', 'status=missing-loader', 'status=missing-init'),
            ('bridge-l131-removal', 'removed && waiting ? n : -1', '-1'),
            ('bridge-l131-removal', 'result[i] != waiting', '(op[i] == 1 && result[i] != waiting)'),
            ('bridge-l137-replay', '!durable[i] || ', 'durable[i] < 0 || '),
            ('bridge-l137-replay', 'seen[j] != 7', 'seen[j] == 0'),
            ('bridge-l137-replay', '&& 10 * total[1] <= 9 * total[2]', ''),
        ]:
            with self.subTest(name=name, change=after):
                t = self.new['changed-l'+name if name.isdigit() else name]
                self.assertIn(before, t['solution'])
                r = assess(t, t['solution'].replace(before, after, 1))
                self.assertFalse(r['error'], r)
                self.assertFalse(r['ok'], r)

    def test_course_coverage_and_lab_placement(self):
        for unit in UNITS:
            self.assertTrue(any(task.get('transferFrom') == checks()[unit]
                                for task in CATALOGUE.values()), unit)
        for unit in ADVANCED:
            before, primary, after = lesson_ids()[unit]
            self.assertEqual(primary, unit)
            self.assertEqual(CATALOGUE[before]['before'], unit)
            self.assertEqual(CATALOGUE[after]['after'], unit)
            self.assertEqual(CATALOGUE[after]['requires'], [checks()[unit]])
            self.assertFalse(CATALOGUE[after]['starter'])
            self.assertTrue(CATALOGUE[before]['theory'] and CATALOGUE[after]['theory'])

    def test_week_later_shell_and_c_return_in_fresh_drafts(self):
        when = date(2026, 12, 22)
        with TemporaryDirectory() as root:
            course = Course(Path(root), clock=lambda: when)

            def solve(key, blind):
                num = studio.begin(course, dict(id=key, blind=blind))['id']
                draft = studio.view(course, num)
                if blind:
                    self.assertFalse(draft['hints'])
                    self.assertFalse(draft['skill'])
                    self.assertFalse({'harness', 'cases', 'solution'} & draft.keys())
                saved = studio.update(course, dict(draft=num, revision=draft['revision'],
                                      op='save', source=CATALOGUE[key]['solution']))
                return studio.update(course, dict(draft=num, op='submit', **saved))['outcome']

            for unit in ('L101', 'L131'):
                self.assertTrue(solve(checks()[unit], False)['ok'])
            when += timedelta(days=7)
            with course.db() as db:
                due = evidence.transfer_dates(db, CATALOGUE)
            for key in ('changed-l101', 'changed-l131'):
                self.assertEqual(due[key], when)
                self.assertTrue(solve(key, True)['transfer'])
