"""Exercise the system interfaces through the same isolated runner as the editor."""
import unittest

from training import CATALOGUE
from runner import assess


class SystemsContracts(unittest.TestCase):
    def test_worked_answers_and_custom_inputs(self):
        for name in ('tiny-step', 'tiny-step-call', 'fd-bookmarks', 'fd-rebind',
                     'subscription-drain', 'feed-stream'):
            task = CATALOGUE[name]
            with self.subTest(name=name):
                report = assess(task, task['solution'])
                self.assertTrue(report['ok'], report)
                for _, stdin, expected in task['examples']:
                    run = assess(task, task['solution'], stdin=stdin)
                    self.assertEqual(run['error'], '', run)
                    self.assertEqual(run['output'], expected)

    def test_changed_problems_follow_the_correct_source(self):
        for source, change in [('tiny-step', 'tiny-step-call'), ('fd-bookmarks', 'fd-rebind')]:
            before, after = CATALOGUE[source], CATALOGUE[change]
            self.assertIn(change, before['transfer'])
            self.assertIn(source, after['requires'])
            self.assertEqual(after['transferFrom'], source)
            self.assertIn('implementation', before['evidence'][before['skill']])
            self.assertNotIn('transfer', after['evidence'][before['skill']])

    def test_reject_plausible_errors_at_runtime(self):
        for name, old, wrong in [
            ('tiny-step', 'imm >= 32', 'imm > 32'),
            ('tiny-step', 'next += 2 * imm', 'next += imm'),
            ('tiny-step', 'int64_t address = (int64_t)y + imm', 'int64_t address = y + imm'),
            ('tiny-step', 'op == 2 || op == 3', '(op == 2 && d) || op == 3'),
            ('tiny-step', '*bad = address;', 'if (address == 17) m->mem[17] = x;\n        *bad = address;'),
            ('tiny-step-call', 'm->pc = target;', 'm->pc = call ? m->r[s] : target;'),
            ('fd-bookmarks', 'int shared = dup(src)', '(void)src; int shared = open(path, O_RDONLY)'),
            ('fd-bookmarks', 'pread(shared, &byte, 1, at)', '(lseek(shared, at, SEEK_SET), read(shared, &byte, 1))'),
            ('fd-bookmarks', 'return n == 1 ? byte : -1', 'return n == 1 ? byte : 0'),
            ('fd-rebind', 'fcntl(slot, F_SETFD', 'fcntl(incoming, F_SETFD'),
            ('fd-rebind', 'dup2(incoming, slot)', '(close(slot), dup(incoming))'),
            ('subscription-drain', 'if (!q->size)', 'if (q->closed || !q->size)'),
            ('subscription-drain', 'return -EFAULT;', 'return 0;'),
            ('subscription-drain', '(q->size != 0) |', '(q->size != 0 && !q->closed) |'),
            ('feed-stream', 'if (f->failed)\n        return -1;', 'if (f->failed)\n        return 0;'),
            ('feed-stream', 'kind == 1 || kind == 2', 'kind == 1 || kind >= 2'),
            ('feed-stream', 'unsigned channel = p[4] + 256u * p[5];', 'unsigned channel = p[4];'),
            ('feed-stream', 'next >= 0', 'next > 0'),
            ('feed-stream', 'next <= 65535', 'next < 65535'),
            ('feed-stream', 'f->used ? -2 : 0', 'f->used ? 0 : 0')
        ]:
            with self.subTest(name=name, error=wrong):
                task = CATALOGUE[name]
                self.assertIn(old, task['solution'])
                report = assess(task, task['solution'].replace(old, wrong, 1))
                self.assertEqual(report['error'], '', report)
                self.assertFalse(report['ok'], report)
                self.assertIn('mismatch', report['results'][-1]['reason'], report)


if __name__ == '__main__':
    unittest.main()
