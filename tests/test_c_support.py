"""The supported C path removes scaffolding without changing what is graded."""
import unittest

import guided
from guided.c_support import SUPPORTED
import runner
from training import CATALOGUE


class FunctionBodies(unittest.TestCase):
    def test_scope_and_interfaces(self):
        original = {f'step-{key.lower()}-{i}': lesson
                    for key, unit in guided.sequence()
                    for i, lesson in enumerate(unit['lessons'], 1)}
        self.assertEqual({k.split('-')[1] for k in SUPPORTED},
                         {f'c{i}' for i in range(104, 124)})
        for key, change in SUPPORTED.items():
            with self.subTest(step=key):
                base = original[key]
                self.assertLessEqual(change.keys(), {'starter', 'prompt', 'hints', 'theory', 'minutes'})
                self.assertNotEqual(change['starter'], base['starter'])
                self.assertNotEqual(change['prompt'], base['prompt'])
                self.assertGreaterEqual(len(change.get('hints', base['hints'])), 2)
                # The stub is the last function. Keep all original declarations
                # and supplied helpers, including their parameter names.
                head, opener, body = change['starter'].rpartition(' {\n')
                self.assertTrue(opener)
                self.assertTrue(' '.join(base['starter'].split()).startswith(' '.join(head.split())))
                self.assertNotIn('{', body)
                self.assertNotIn('if (', body)
                self.assertNotIn('for (', body)
                self.assertNotIn('while (', body)

    def test_stubs_run_and_fail_by_output_only(self):
        for key, change in SUPPORTED.items():
            with self.subTest(step=key):
                task = CATALOGUE[key]
                result = runner.assess(task, change['starter'])
                self.assertFalse(result['error'], result)
                self.assertFalse(result['ok'])
                self.assertIn('Output mismatch', result['results'][-1]['reason'])

    def test_fill_only_the_body_from_early_decoding_to_the_threaded_consumer(self):
        # A learner should never have to edit a helper, header, or driver.
        for key in ('step-c104-6', 'step-c107-6', 'step-c108-6', 'step-c110-5',
                    'step-c111-5', 'step-c113-5', 'step-c115-5', 'step-c116-5',
                    'step-c118-5', 'step-c120-4', 'step-c123-5'):
            with self.subTest(step=key):
                task = CATALOGUE[key]
                head = SUPPORTED[key]['starter'].rpartition(' {\n')[0]
                body = task['solution'].split(head.splitlines()[-1] + ' {\n', 1)[1]
                result = runner.assess(task, head + ' {\n' + body)
                self.assertTrue(result['ok'], result)
                self.assertEqual(result['passed'], len(task['cases']))
