"""Check the delayed C and Linux variations through the editor's isolated grader."""
import unittest

from catalogue import SKILLS
from guided.c_returns import tasks
from progression import checks
from runner import assess


class CReturns(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.variations = {task['skill'][:4]: task for task in tasks()}

    def test_source_skill_and_runnable_example(self):
        for key, task in self.variations.items():
            with self.subTest(key=key):
                source = 'build-' + key.lower() if key.startswith('C') else checks()[key]
                self.assertEqual(task['transferFrom'], source)
                self.assertEqual(task['requires'], [source])
                self.assertIn(task['skill'], SKILLS)
                self.assertIn(task['starter'].split(' {')[0] + ';', task['prompt'])
                self.assertTrue(task['privateChecks'])
                self.assertEqual(task['evidence'], {task['skill']: ['implementation']})
                result = assess(task, task['solution'])
                self.assertTrue(result['ok'], result)
                for _, data, output in task['examples']:
                    example = assess(task, task['solution'], stdin=data)
                    self.assertEqual(example['error'], '', example)
                    self.assertEqual(example['output'], output)
                self.assert_mismatch(task, task['starter'])

    def assert_mismatch(self, task, source):
        result = assess(task, source)
        self.assertFalse(result['ok'], result)
        self.assertEqual(result['error'], '', result)
        self.assertIn('mismatch', result['results'][-1]['reason'], result)

    def test_specific_mistakes_are_detected_at_runtime(self):
        for key, correct, faulty in [
            ('C102', 'if (k == 0)', 'if (k == 0 && start < i)'),
            ('C102', 'data[i] == 44', 'data[i] == 44 || data[i] == 0'),
            ('C103', 'src == dst', '*src == *dst'),
            ('C103', 'if (amount > 1000 - *dst) return 0;',
                     'if (amount > 1000 - *dst) { *src -= amount; return 0; }'),
            ('C104', 'word & ~(511u << 4)', 'word & ~(255u << 4)'),
            ('C108', 'if (!next) return 0;', 'if (!next) { *owner = NULL; return 0; }'),
            ('C108', 'for (size_t i = 0; i < n; ++i) next[i] = src[i];',
                     'discard(*owner); *owner = NULL; for (size_t i = 0; i < n; ++i) next[i] = src[i];'),
            ('C114', 'slots[pos] == -1', 'slots[pos] < 0'),
            ('C114', '1 + k % 6', '1'),
            ('C116', 'part ? *sent - header : *sent', '*sent'),
            ('C116', 'errno == EINTR', 'errno == EAGAIN'),
            ('C117', 'while (m->count', 'if (m->count'),
            ('C117', 'if (taken) notify_writers(m);', 'notify_writers(m);'),
            ('C123', 's->sealed = 1;', 's->sealed = 1; s->jobs = 0;'),
            ('L103', 'parent.owner ? parent.user', 'parent.owner ? parent.group'),
            ('L106', 'pread(fd, record + done, want - done, at + (off_t)done)',
                     '(lseek(fd, at + (off_t)done, SEEK_SET), read(fd, record + done, want - done))'),
            ('L106', 'if (n == 0) return 0;', 'if (n == 0) { if (done) out[0] = record[0]; return 0; }'),
            ('L117', 'since[w] = tick[i];', 'if (e == 0) since[w] = tick[i];'),
            ('L117', 'total += end - since[w];', 'total += end - end;')
        ]:
            with self.subTest(key=key, faulty=faulty):
                task = self.variations[key]
                self.assertIn(correct, task['solution'])
                self.assert_mismatch(task, task['solution'].replace(correct, faulty, 1))
