"""C118 exercises observe executed atomic operations, in a scripted single thread."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import guided
import runner
import studio
from training import CATALOGUE, Course


def step(n):
    return CATALOGUE[f'step-c118-{n}']


class HandoffTests(unittest.TestCase):
    def grade(self, n, edits=(), error=None):
        task = step(n)
        source = task['solution']
        for old, new in edits:
            self.assertEqual(source.count(old), 1, old)
            source = source.replace(old, new)
        result = runner.assess(task, source)
        self.assertFalse(result['error'], result)
        self.assertFalse(result['diagnostics'], result)
        if error is None:
            self.assertTrue(result['ok'], result)
            self.assertEqual(result['passed'], len(task['cases']))
        else:
            self.assertFalse(result['ok'], result)
            row = result['results'][-1]
            self.assertIn('Output mismatch', row['reason'])
            self.assertIn(error, row['actual'].lower())

    def test_reference_and_sequentially_consistent_orders(self):
        for n in (1, 2, 3, 5):
            with self.subTest(step=n):
                self.grade(n)
                orders = ['relaxed'] if n == 1 else ['release']
                if n in (3, 5):
                    orders.append('acquire')
                self.grade(n, [('memory_order_' + o, 'memory_order_seq_cst') for o in orders])

    def test_default_operations_and_valid_local_snapshot(self):
        self.grade(1, [('atomic_fetch_add_explicit(next, 1, memory_order_relaxed)', 'atomic_fetch_add(next, 1)')])
        self.grade(3, [
            ('atomic_load_explicit(&s->ready, memory_order_acquire)', 'atomic_load(&s->ready)'),
            ('*out = s->length;', 'int copy = s->length;'),
            ('atomic_store_explicit(&s->ready, 0, memory_order_release);', 'atomic_store(&s->ready, 0); *out = copy;'),
        ])
        self.grade(5, [
            ('atomic_load_explicit(&q->head, memory_order_acquire)', 'atomic_load(&q->head)'),
            ('atomic_load_explicit(&q->tail, memory_order_relaxed)', 'atomic_load(&q->tail)'),
            ('atomic_store_explicit(&q->tail, next, memory_order_release)', 'atomic_store(&q->tail, next)'),
        ])

    def test_load_and_store_cannot_replace_fetch_add(self):
        self.grade(1, [('return atomic_fetch_add_explicit(next, 1, memory_order_relaxed);',
                        'unsigned old = atomic_load(next); atomic_store(next, old + 1); return old;')], 'fetch-add')
        self.grade(2, [('memory_order_release', 'memory_order_relaxed')], 'other')

    def test_runtime_order_even_with_aliases_and_an_unrelated_release(self):
        call = 'atomic_store_explicit(&s->ready, 0, memory_order_release);'
        alias = ('_Atomic int *flag = &s->ready;\n'
                 '    memory_order chosen = s->length ? memory_order_release : memory_order_seq_cst;\n'
                 '    atomic_store_explicit(flag, 0, chosen);')
        self.grade(3, [(call, alias)])
        self.grade(3, [(call, '_Atomic int other = 0; atomic_store(&other, 1);\n    ' +
                       alias.replace('memory_order_seq_cst', 'memory_order_relaxed'))], 'release')

    def test_weak_or_illegal_order_on_either_side(self):
        for n in (3, 5):
            with self.subTest(step=n):
                self.grade(n, [('memory_order_release', 'memory_order_relaxed /* memory_order_release */')], 'release')
                self.grade(n, [('memory_order_acquire', 'memory_order_relaxed')], 'acquire')
                self.grade(n, [('memory_order_acquire', 'memory_order_consume')], 'acquire')
                self.grade(n, [('memory_order_acquire', 'memory_order_acq_rel')], 'invalid order')
                self.grade(n, [('memory_order_release', 'memory_order_acq_rel')], 'invalid order')

    def test_premature_read_and_acknowledgement(self):
        self.grade(3, [('if (!atomic_load_explicit', 'int copy = s->length; if (!atomic_load_explicit'),
                       ('*out = s->length;', '*out = copy;')], 'copy the payload')
        self.grade(3, [('*out = s->length;', ''), ('return 1;', '*out = s->length; return 1;')], 'copy the payload')

    def test_early_payload_or_publication(self):
        self.grade(5, [('q->data[t] = value;', ''),
                       ('if (next ==', 'q->data[t] = value; if (next ==')], 'acquire head')
        self.grade(5, [('q->data[t] = value;', ''),
                       ('return 1;', 'q->data[t] = value; return 1;')], 'before publishing')

    def test_acquiring_the_producers_own_cursor_is_insufficient(self):
        self.grade(5, [('&q->tail, memory_order_relaxed', '&q->tail, memory_order_acquire'),
                       ('&q->head, memory_order_acquire', '&q->head, memory_order_relaxed')], 'acquire')

    def test_saved_old_copy_and_current_checks_stay_distinct(self):
        self.assertEqual([step(i)['version'] for i in range(1, 6)], [2, 2, 2, 1, 2])
        with TemporaryDirectory() as temp:
            course = Course(Path(temp))
            key = step(5)['id']
            original = dict(step(5), version=1, starter='/* previous edit */')
            with patch.dict(CATALOGUE, {key: original}):
                old = studio.begin(course, {'id': key})['id']
            current = studio.begin(course, {'id': key, 'resume': True})['id']
            self.assertNotEqual(old, current)
            self.assertEqual(studio.view(course, old)['source'], original['starter'])
            self.assertEqual(studio.view(course, current)['source'], step(5)['starter'])
            self.assertEqual(guided.outline(course)['progress'][key]['copy'], current)


if __name__ == '__main__':
    unittest.main()
