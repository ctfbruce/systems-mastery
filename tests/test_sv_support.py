"""The first run of a partially built circuit should show a useful failing trace."""
import unittest

import guided
from guided.sv_support import SUPPORTED
import hdl_runner
from runner import assess
from training import CATALOGUE


class SupportedCircuits(unittest.TestCase):
    def test_unchanged_interfaces_and_grading(self):
        lessons = {f'step-{topic.lower()}-{n}': lesson
                   for topic, unit in guided.sequence() if topic.startswith('S')
                   for n, lesson in enumerate(unit['lessons'], 1)}
        self.assertEqual({key.split('-')[1] for key in SUPPORTED},
                         {f's{i}' for i in range(102, 112)})
        self.assertNotIn('step-s107-6', SUPPORTED)
        self.assertIn('step-s109-6', SUPPORTED)
        for key, changes in SUPPORTED.items():
            with self.subTest(step=key):
                base = lessons[key]
                self.assertLessEqual(changes.keys(), {'starter', 'prompt', 'hints', 'theory', 'minutes'})
                self.assertNotEqual(changes['starter'], base['starter'])
                self.assertEqual(changes['starter'].split('\n);')[0], base['starter'].split('\n);')[0])
                self.assertGreaterEqual(len(changes.get('hints', base['hints'])), 2)
                for field in ('inputs', 'outputs', 'rows', 'solution'):
                    self.assertEqual(CATALOGUE[key][field], base[field])

    @unittest.skipUnless(hdl_runner.available(), 'Icarus Verilog required')
    def test_first_mismatch_uses_known_values_after_reset(self):
        for key, changes in SUPPORTED.items():
            with self.subTest(step=key):
                task = CATALOGUE[key]
                report = assess(task, changes['starter'])
                self.assertFalse(report['error'], report)
                self.assertFalse(report['ok'])
                trace = report['trace']['rows']
                wrong = next(row for row in trace if not row['ok'])
                # Show a behavioral difference, free of unknown and undriven bits.
                self.assertTrue(all(isinstance(x, int) for x in wrong['actual']))
                self.assertNotEqual(wrong['actual'], wrong['expected'])
                if task.get('seq'):
                    self.assertTrue(trace[0]['ok'])
                    self.assertEqual(wrong['phase'], 'after')
