"""C117 shutdown with two parked readers or writers, without timing guesses."""

import unittest

from guided.c_briefs import BRIEFS
from guided.mailbox_build import strengthen
import runner
from training import CATALOGUE


class MailboxTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bench = CATALOGUE['bench-c117']
        cls.task = strengthen(dict(cls.bench, id='build-c117', **BRIEFS['C117']))
        cls.answer = cls.task['solution']

    def closure(self, call):
        old = 'm->closed = true;\n    checked(pthread_cond_broadcast(&m->changed));'
        self.assertIn(old, self.answer)
        return self.answer.replace(old, 'm->closed = true;\n    ' + call)

    def test_reference_and_legacy(self):
        self.assertNotIn('pair_wait', self.bench['prelude'])
        self.assertNotIn('close_pair', self.bench['harness'])
        self.assertIn('128', self.task['harness'])
        self.assertEqual(self.task['environment'], 'threads')
        result = runner.assess(self.task, self.answer)
        self.assertTrue(result['ok'], result)

    def test_waking_too_few_workers_explains_the_stranded_group(self):
        signal = 'checked(pthread_cond_signal(&m->changed));'
        for call, group in [
                ('', 'readers'),
                (signal, 'readers'),
                ('if (m->full) ' + signal + ' else checked(pthread_cond_broadcast(&m->changed));', 'writers')]:
            with self.subTest(call=call):
                result = runner.assess(self.task, self.closure(call))
                self.assertFalse(result['ok'], result)
                self.assertFalse(result['error'], result)
                self.assertFalse(result['diagnostics'], result)
                row = result['results'][-1]
                self.assertIn('Output mismatch', row['reason'])
                self.assertIn('Two ' + group, row['actual'])

    def test_a_worker_can_relay_the_notification(self):
        # The probe checks progress rather than searching for a broadcast in finish.
        src = self.closure('checked(pthread_cond_signal(&m->changed));')
        for flag in ('accepted', 'available'):
            before = 'checked(pthread_mutex_unlock(&m->lock));\n    return ' + flag
            src = src.replace(before, 'if (m->closed) checked(pthread_cond_signal(&m->changed));\n    ' + before)
        result = runner.assess(self.task, src)
        self.assertTrue(result['ok'], result)

    def test_early_wakeup_is_still_checked(self):
        broken = self.answer.replace('while (!m->full', 'if (!m->full')
        result = runner.assess(self.task, broken)
        self.assertFalse(result['ok'], result)
        self.assertFalse(result['error'], result)
        self.assertIn('early wakeup', result['diagnostics'])
