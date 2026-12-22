"""Exercise L106 and L117 through the same isolated checker as the editor."""
import unittest

from runner import assess
from training import CATALOGUE


class LinuxObservations(unittest.TestCase):
    def test_revised_exercises_start_with_a_runnable_mismatch(self):
        for key in ('fd-bookmarks', 'fd-rebind', 'changed-l106', 'changed-l117'):
            with self.subTest(key=key):
                task = CATALOGUE[key]
                self.assertGreaterEqual(task['version'], 2)
                result = assess(task, task['starter'])
                self.assertFalse(result['error'], result)
                self.assertFalse(result['ok'])
                self.assertIn('mismatch', result['results'][-1]['reason'])

    def reject(self, key, old, change, message=None):
        task = CATALOGUE[key]
        self.assertIn(old, task['solution'])
        result = assess(task, task['solution'].replace(old, change, 1))
        self.assertFalse(result['error'], result)
        self.assertFalse(result['ok'], result)
        failure = result['results'][-1]
        self.assertIn('mismatch', failure['reason'])
        if message:
            self.assertIn(message, failure['actual'])

    def test_seek_read_restore_moves_the_shared_cursor(self):
        for key, fd, pointer, length, offset in [
                ('fd-bookmarks', 'shared', '&byte', '1', 'at'),
                ('fd-rebind', 'slot', '&byte', '1', 'at'),
                ('changed-l106', 'fd', 'record + done', 'want - done', 'at + (off_t)done')]:
            with self.subTest(key=key):
                self.reject(key, f'ssize_t n = pread({fd}, {pointer}, {length}, {offset});',
                            f'''off_t saved = lseek({fd}, 0, SEEK_CUR);
                                lseek({fd}, {offset}, SEEK_SET);
                                ssize_t n = read({fd}, {pointer}, {length});
                                lseek({fd}, saved, SEEK_SET);''', 'Shared cursor moved')

    def test_explicit_close_before_dup2_leaves_a_window(self):
        self.reject('fd-rebind', 'if (dup2(incoming, slot)',
                    'close(slot);\n    if (dup2(incoming, slot)', 'left a gap')

    def test_position_queries_are_allowed(self):
        task = CATALOGUE['fd-bookmarks']
        source = task['solution'].replace('int shared = dup(src);',
                 'if (lseek(src, 0, SEEK_CUR) < 0) return -2;\n    int shared = dup(src);')
        self.assertTrue(assess(task, source)['ok'])

    def test_positional_reads_retry_and_preserve_output(self):
        key = 'changed-l106'
        self.reject(key, 'if (n < 0 && errno == EINTR) continue;', '')
        self.reject(key, 'if (n < 0) return -1;', 'if (n < 0) return 0;')
        self.reject(key, 'if (n < 0) return -1;',
                    'if (n < 0) { if (done) out[0] = record[0]; return -1; }')
        self.reject(key, 'done += (size_t)n;',
                    'if ((size_t)n < want - done) return 0;\n        done += (size_t)n;')
        task = CATALOGUE[key]
        single = task['solution'].replace('record + done, want - done,', 'record + done, 1,')
        result = assess(task, single)
        self.assertTrue(result['ok'], result)
        for mode, expected in [(0, '1 1 10 20 30 40 99 99'), (1, '1 1 10 20 30 40 99 99'),
                               (2, '-1 1 99 99 99 99 99 99')]:
            trial = assess(task, single, f'4 1 0 4 10 20 30 40 {mode}')
            self.assertEqual(trial['output'].strip(), expected)

    def test_each_impossible_scheduler_transition_is_rejected(self):
        for state, events in [('SLEEPING', [1, 2, 3]), ('READY', [0, 2, 3]), ('RUNNING', [0, 1])]:
            for event in events:
                with self.subTest(state=state, event=event):
                    self.reject('changed-l117', 'if (state[w] != required)',
                                f'if (state[w] != required && !(state[w] == {state} && e == {event}))')
