"""Run each early C return and common incorrect implementations in the C grader."""
import unittest

from guided.c_returns_early import tasks
from runner import assess
from training import CATALOGUE


class EarlyCReturns(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = {t['skill'][:4]: t for t in tasks()}

    def assert_mismatch(self, task, source):
        outcome = assess(task, source)
        self.assertFalse(outcome['ok'], outcome)
        self.assertEqual(outcome['error'], '', outcome)
        self.assertIn('mismatch', outcome['results'][-1]['reason'], outcome)

    def test_transfer_contracts(self):
        self.assertEqual(set(self.tasks), {'C101', 'C105', 'C106', 'C107', 'C109', 'C110', 'C112'})
        for key, task in self.tasks.items():
            with self.subTest(key=key):
                source = 'build-' + key.lower()
                self.assertEqual(task['id'], 'changed-' + key.lower())
                self.assertEqual(CATALOGUE[task['id']]['transferFrom'], source)
                self.assertEqual(task['transferFrom'], source)
                self.assertEqual(task['requires'], [source])
                self.assertEqual(task['skill'], CATALOGUE[source]['skill'])
                self.assertEqual(task['skill'], CATALOGUE['bench-' + key.lower()]['skill'])
                self.assertEqual(task['evidence'], {task['skill']: ['implementation']})
                self.assertIn(task['starter'].split(' {')[0] + ';', task['prompt'])
                self.assertTrue(task['privateChecks'])
                self.assertLessEqual(task['minutes'], 25)

    def test_graders_and_public_examples(self):
        for key, task in self.tasks.items():
            with self.subTest(key=key):
                outcome = assess(task, task['solution'])
                self.assertTrue(outcome['ok'], outcome)
                self.assert_mismatch(task, task['starter'])
                self.assertEqual(task['examples'], task['cases'][:1])
                _, data, expected = task['examples'][0]
                actual = assess(task, task['solution'], stdin=data)
                self.assertEqual(actual['error'], '', actual)
                self.assertEqual(actual['output'], expected, actual)

    def test_copy_via_temporary_buffer_is_valid(self):
        task = self.tasks['C109']
        source = task['solution'].replace('memmove(entries + 2, entries, 2 * at);',
            'unsigned char tmp[8]; memcpy(tmp, entries, 2 * at); memcpy(entries + 2, tmp, 2 * at);')
        self.assertNotEqual(source, task['solution'])
        result = assess(task, source)
        self.assertTrue(result['ok'], result)

    def test_valid_c_with_incorrect_behavior(self):
        for key, correct, mistake in [
            ('C101', 'remaining <= setup', 'remaining < setup'),
            ('C101', 'if (wanted == 0) return 0;', ''),
            ('C105', 'len != n', 'len > n'),
            ('C105', 'if (len == cap) return -1;', 'if (len == cap) return 0;'),
            ('C106', ' + (bytes % limit != 0)', ''),
            ('C106', 'packets > (SIZE_MAX - bytes) / 8', 'packets * 8 > SIZE_MAX - bytes'),
            ('C106', 'packets >', 'packets >='),
            ('C107', 'release_bytes(f->data);', 'if (f->length) release_bytes(f->data);'),
            ('C107', 'if (f->refs != 0) return 0;', 'if (f->refs > 1) return 0;'),
            ('C107', '*f = (struct frame){0};', 'f->length = f->capacity = 0;'),
            ('C109', 'memmove(entries + 2, entries, 2 * at);',
                     'for (int i = 0; i < 2 * at; ++i) entries[i + 2] = entries[i];'),
            ('C109', 'memmove', 'memcpy'),
            ('C109', 'at >= n', 'at > n'),
            ('C110', 's->owner != caller', 's->owner != caller && s->depth < 3'),
            ('C110', 'return LIMIT;', '{ ++s->depth; return LIMIT; }'),
            ('C112', 'return i;', 'return i + 1;'),
            ('C112', 'for (int j = 1; j < used; ++j) queue[j - 1] = queue[j];', ''),
            ('C112', 'if (seen[i] != front)', 'if (i == n - 1 && seen[i] != front)'),
        ]:
            with self.subTest(key=key, mistake=mistake):
                task = self.tasks[key]
                self.assertIn(correct, task['solution'])
                self.assert_mismatch(task, task['solution'].replace(correct, mistake, 1))
