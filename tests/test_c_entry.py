"""Public contracts and executable checks for the first six C units."""
import unittest

import guided
from guided import builds, c_entry
import runner
from training import CATALOGUE


class EntryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.changes = c_entry.CHANGES
        cls.existing = {t['id']: t for t in guided.tasks() if t['id'] in cls.changes}
        cls.bridges = {t['id']: t for t in c_entry.tasks(CATALOGUE)}
        cls.gate = CATALOGUE['build-c101']

    def test_first_edit_then_blank_solutions_with_exact_public_interfaces(self):
        self.assertTrue(CATALOGUE['step-c101-1']['starter'])
        self.assertEqual(len(self.existing), 27)
        self.assertEqual(len(self.bridges), 7)
        for key in [*self.changes, *self.bridges]:
            with self.subTest(key=key):
                task = CATALOGUE[key]
                self.assertEqual(task['starter'], '')
                self.assertFalse(task['guided'])
                self.assertGreaterEqual(len(task['hints']), 2)
                self.assertTrue(task['theory'])
                if key in self.existing:
                    for field in ('solution', 'harness', 'cases', 'skill'):
                        self.assertEqual(task[field], self.existing[key][field])
                else:
                    anchor = CATALOGUE[task['before']]
                    self.assertEqual(task['unit'], anchor['unit'])
                    self.assertTrue(task['privateChecks'])
                    self.assertEqual(task['evidence'], {task['skill']: ['implementation']})
                if task['harness']:
                    header = task['prompt'].split('```c\n')[1].split(';\n```')[0]
                    self.assertNotIn(') {', header)
                    self.assertTrue(''.join(task['solution'].split()).startswith(
                        ''.join(header.split()) + '{'))
                else:
                    self.assertIn('int main(void)', task['prompt'])
                    self.assertIn('#include <stdio.h>', task['prompt'])
                self.assertNotIn(task['solution'].strip(), task['prompt'])

    def test_worked_answers_and_visible_examples(self):
        for key in [*self.changes, *self.bridges, 'build-c101']:
            with self.subTest(key=key):
                task = CATALOGUE[key]
                result = runner.assess(task, task['solution'])
                self.assertTrue(result['ok'], result)
                for _, data, expected in task['examples']:
                    run = runner.assess(task, task['solution'], stdin=data)
                    self.assertEqual(run['error'], '', run)
                    self.assertEqual(run['output'].strip(), expected.strip())

    def mismatch(self, task, old, new):
        self.assertIn(old, task['solution'])
        source = task['solution'].replace(old, new, 1)
        result = runner.assess(task, source)
        self.assertEqual(result['error'], '', result)
        self.assertFalse(result['ok'], result)
        self.assertIn('Output mismatch', result['results'][-1]['reason'])

    def test_mistakes_compile_then_fail_on_their_behaviour(self):
        for key, correct, faulty in [
            ('bridge-c101-slices', 'ticks % 4', 'ticks % 3'),
            ('step-c101-6', 'allowed(ready, change, 4)', 'allowed(ready, change, 5)'),
            ('bridge-c102-marks', 'found < cap', 'found <= cap'),
            ('bridge-c102-marks', '++found;', 'if (found < cap) ++found;'),
            ('bridge-c103-fields', 'i < n', 'i <= n'),
            ('bridge-c103-fields', 'return p + first;', 'return first == n ? NULL : p + first;'),
            ('bridge-c103-pair', 'if (!read_limit(p + split', '*channel = a; if (!read_limit(p + split'),
            ('bridge-c103-pair', 'return 2;', 'return 1;'),
            ('step-c103-6', 'digit > 5', 'digit >= 5'),
            ('bridge-c104-wire', '(incoming >> (8 * i))', '(incoming >> (8 * (3 - i)))'),
            ('bridge-c105-label', 'memmove(dst, src, n);',
             'for (size_t i = 0; i < n; ++i) dst[i] = src[i];'),
            ('bridge-c105-label', 'n >= cap', 'n > cap'),
            ('bridge-c106-rows', '1 + (available - row) / stride', 'available / stride'),
            ('bridge-c106-rows', '1 + (available - row) / stride', '(available + stride - row) / stride'),
        ]:
            with self.subTest(key=key, mistake=faulty):
                self.mismatch(CATALOGUE[key], correct, faulty)

    def test_build_adds_reporting_while_keeping_exhaustive_fit_diagnostics(self):
        base = next(t for t in builds.tasks(CATALOGUE) if t['id'] == 'build-c101')
        self.assertEqual(self.gate['version'], base['version'] + 1)
        self.assertEqual(self.gate['skill'], base['skill'])
        self.assertEqual(self.gate['starter'], '')
        self.assertNotIn('run_gate', base['solution'])
        self.assertEqual(CATALOGUE['changed-c101']['transferFrom'], self.gate['id'])
        self.assertIn('grant(', CATALOGUE['changed-c101']['solution'])
        bad_rule = self.gate['solution'].replace('proposed >= 0', 'proposed > 0')
        result = runner.assess(self.gate, bad_rule)
        self.assertFalse(result['ok'])
        self.assertIn('fits(0, 0, 1)', result['diagnostics'])
        self.assertNotIn('d < 0 ?', result['diagnostics'])
        self.mismatch(self.gate, 'int peak = count;', 'int peak = 0;')
        self.mismatch(self.gate, 'else if (first == 0)', 'else')
        self.mismatch(self.gate, 'first = position;', 'first = position; break;')

    def test_alternate_gate_with_helper_calls_and_a_different_branch_order(self):
        answer = r"""
        #include <stdio.h>
        int fits(int old, int delta, int cap) {
            if (delta > cap - old) return 0;
            return delta >= -old;
        }
        int run_gate(int inside, int limit) {
            int high = inside, rejected = 0, event = 0, delta;
            while (scanf("%d", &delta) == 1) {
                ++event;
                if (!fits(inside, delta, limit)) {
                    if (!rejected) rejected = event;
                    continue;
                }
                inside += delta;
                if (high < inside) high = inside;
            }
            printf("%d %d %d\n", inside, high, rejected);
            return 0;
        }
        """
        result = runner.assess(self.gate, answer)
        self.assertTrue(result['ok'], result)
