"""The independent C118 ring must pass the handoff checks before starting threads."""

import unittest

from guided.c_briefs import BRIEFS
from guided.ring_build import strengthen
import runner
from training import CATALOGUE


class RingBuildTests(unittest.TestCase):
    def setUp(self):
        self.bench = CATALOGUE['bench-c118']
        self.task = strengthen(dict(self.bench, id='build-c118', **BRIEFS['C118']))

    def grade(self, edits=(), message=None):
        source = self.task['solution']
        for old, new in edits:
            self.assertEqual(source.count(old), 1, old)
            source = source.replace(old, new)
        result = runner.assess(self.task, source)
        self.assertFalse(result['error'], result)
        self.assertFalse(result['diagnostics'], result)
        if message is None:
            self.assertTrue(result['ok'], result)
        else:
            self.assertFalse(result['ok'], result)
            row = result['results'][-1]
            self.assertIn('Output mismatch', row['reason'])
            self.assertIn(message, row['actual'].lower())

    def test_preserves_old_bench_and_threaded_test(self):
        self.assertNotIn('check_ring_handoffs', self.bench['harness'])
        self.assertFalse(self.bench.get('prelude'))
        self.assertEqual(self.task['environment'], 'threads')
        self.assertIn('pthread_create', self.task['harness'])
        self.grade()

    def test_default_operations_and_delayed_delivery_of_a_local_copy(self):
        self.grade([
            ('atomic_load_explicit(&q->tail, memory_order_relaxed)', 'atomic_load(&q->tail)'),
            ('atomic_load_explicit(&q->head, memory_order_acquire)', 'atomic_load(&q->head)'),
            ('atomic_store_explicit(&q->tail, next, memory_order_release)', 'atomic_store(&q->tail, next)'),
            ('atomic_load_explicit(&q->head, memory_order_relaxed)', 'atomic_load(&q->head)'),
            ('atomic_load_explicit(&q->tail, memory_order_acquire)', 'atomic_load(&q->tail)'),
            ('*out = q->slot[head];', 'int saved = q->slot[head];'),
            ('atomic_store_explicit(&q->head, (head + 1) % 3, memory_order_release);',
             'atomic_store(&q->head, (head + 1) % 3); *out = saved;'),
        ])

    def test_both_peer_loads_and_both_publications_need_ordering(self):
        for operation, order in [
                ('&q->head, ', 'acquire'), ('&q->tail, ', 'acquire'),
                ('&q->tail, next, ', 'release'), ('&q->head, (head + 1) % 3, ', 'release')]:
            with self.subTest(operation=operation, order=order):
                self.grade([(operation + 'memory_order_' + order,
                             operation + 'memory_order_relaxed')], order)
        self.grade([('&q->head, memory_order_acquire', '&q->head, memory_order_consume')], 'acquire')
        self.grade([('&q->tail, next, memory_order_release', '&q->tail, next, memory_order_acq_rel')],
                   'invalid order')

    def test_runtime_order_with_alias_and_unrelated_load(self):
        self.grade([
            ('unsigned next =', '_Atomic unsigned *peer = &q->head;\n'
             '    memory_order chosen = value ? memory_order_acquire : memory_order_relaxed;\n'
             '    (void)atomic_load(&q->tail);\n    unsigned next ='),
            ('atomic_load_explicit(&q->head, memory_order_acquire)', 'atomic_load_explicit(peer, chosen)'),
        ], 'acquire head')

    def test_producer_must_write_inside_the_handoff(self):
        write = 'q->slot[tail] = value;'
        publish = 'atomic_store_explicit(&q->tail, next, memory_order_release);'
        self.grade([(write, ''), ('if (next ==', write + ' if (next ==')], 'acquire head')
        self.grade([(write, ''), (publish, publish + ' ' + write)], 'before publishing')
        self.grade([(publish, publish + ' ' + write)], 'stop writing')

    def test_consumer_must_read_inside_the_handoff(self):
        read = '*out = q->slot[head];'
        release = 'atomic_store_explicit(&q->head, (head + 1) % 3, memory_order_release);'
        self.grade([(read, '*out = saved;'), ('if (head ==', 'int saved = q->slot[head]; if (head ==')],
                   'copy the payload')
        self.grade([(read, ''), (release, release + ' ' + read)], 'copy the payload')
