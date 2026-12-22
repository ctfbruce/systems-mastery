"""Probe the independent returns with the real C runner and common near misses."""
import unittest

from guided.c_returns_late import tasks
from runner import assess
from training import CATALOGUE


class LaterCTransfers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = {t['skill'][:4]: t for t in tasks()}

    def assert_mismatch(self, task, source):
        result = assess(task, source)
        self.assertFalse(result['error'], result)
        self.assertFalse(result['ok'], result)
        self.assertIn('mismatch', result['results'][-1]['reason'])

    def test_contracts_and_inputs(self):
        self.assertEqual(set(self.tasks), {'C113', 'C115', 'C119', 'C120', 'C121', 'C122'})
        for topic, task in self.tasks.items():
            with self.subTest(topic=topic):
                source = 'build-' + topic.lower()
                self.assertEqual(task['id'], 'changed-' + topic.lower())
                self.assertEqual(task['transferFrom'], source)
                self.assertEqual(task['requires'], [source])
                self.assertEqual(task['skill'], CATALOGUE[source]['skill'])
                self.assertEqual(task['skill'], CATALOGUE['bench-' + topic.lower()]['skill'])
                self.assertEqual(task['evidence'], {task['skill']: ['implementation']})
                self.assertIn(task['starter'].split(' {')[0] + ';', task['prompt'])
                self.assertTrue(task['privateChecks'])
                self.assertEqual(task['examples'], task['cases'][:1])
                self.assertGreaterEqual(len(set(c[1] for c in task['cases'])), 7)
                result = assess(task, task['solution'])
                self.assertTrue(result['ok'], result)
                self.assertEqual(result['passed'], len(task['cases']))
                _, data, want = task['examples'][0]
                run = assess(task, task['solution'], stdin=data)
                self.assertEqual(run['error'], '', run)
                self.assertEqual(run['output'], want)
                self.assert_mismatch(task, task['starter'])

    def test_subtle_regressions_fail_on_behavior(self):
        for topic, original, mistake in [
            ('C113', 'ferror(in) ? FAULT : SHORT', 'SHORT'),
            ('C113', 'length > 8', 'length >= 8'),
            ('C113', 'unsigned char tmp[8];', 'out->len = (unsigned char)length; unsigned char tmp[8];'),
            ('C115', 'if (keep(p, context))', 'if (keep(p, context) == 1)'),
            ('C115', 'keep(p, context)', 'keep(p, &context)'),
            ('C115', 'while (c->pos', 'c->pos = 0; while (c->pos'),
            ('C119', 'at -= at % align;', ''),
            ('C119', 'at - g->lo < 4', 'at - g->lo <= 4'),
            ('C119', 'if (at < g->lo', '*offset = at; if (at < g->lo'),
            ('C120', 'dst->pool != src->pool', 'dst->pool->get != src->pool->get'),
            ('C120', 'src->pool->put(src->pool->ctx', 'src->pool->put(dst->pool->ctx'),
            ('C120', 'if (!next) return 0;', 'if (!next) { src->n = 0; return 0; }'),
            ('C121', 'tick < qs[j].hi', 'tick <= qs[j].hi'),
            ('C121', 'uint64_t total', 'uint32_t total'),
            ('C121', 'return m;', '*actual = 0; return m;'),
            ('C122', 'receipt <= w->first', 'receipt < w->first'),
            ('C122', 'uint64_t count', 'uint32_t count'),
            ('C122', 'w->slot + (unsigned)count', 'w->slot + (unsigned)receipt'),
        ]:
            with self.subTest(topic=topic, mistake=mistake):
                task = self.tasks[topic]
                self.assertIn(original, task['solution'])
                self.assert_mismatch(task, task['solution'].replace(original, mistake, 1))
