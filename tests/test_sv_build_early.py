"""Exercise S101–S106 builds through the same simulator and drafts as the learner."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from catalogue import entry
import guided
from guided import builds
from guided.sv_build_early import strengthen
import hdl_runner
from runner import assess
import studio
from training import CATALOGUE, Course


def _originals():
    return {t['unit']: entry(t, 'build') for t in builds.tasks(CATALOGUE)
            if 'S101' <= t['unit'] <= 'S106'}


class EarlyContracts(unittest.TestCase):
    def test_revision_preserves_ports_and_eligibility(self):
        originals = _originals()
        self.assertEqual(len(originals), 6)
        for unit, old in originals.items():
            with self.subTest(unit=unit):
                task = strengthen(old)
                self.assertEqual(old['version'], 1)
                self.assertEqual(task['version'], 2)
                self.assertEqual(task, CATALOGUE[task['id']])
                for key in ('id', 'unit', 'requires', 'origin', 'skill', 'evidence', 'guided',
                            'build', 'type', 'difficulty', 'seq', 'inputs', 'outputs', 'starter'):
                    self.assertEqual(task[key], old[key])
                self.assertNotEqual(old['rows'], task['rows'])
                self.assertNotEqual(old['solution'], task['solution'])
                self.assertNotRegex(task['starter'], r'\b(assign|always|always_ff|always_comb|wire)\b')
                self.assertTrue(task['privateChecks'] and task['theory'] and len(task['hints']) >= 2)
                self.assertEqual(task['hold'], task['seq'])
                self.assertEqual(CATALOGUE['changed-'+unit.lower()]['transferFrom'], task['id'])


@unittest.skipUnless(hdl_runner.available(), 'Icarus Verilog required')
class EarlyCircuits(unittest.TestCase):
    def test_blank_and_pasted_answers_fail_by_simulation(self):
        for unit, old in _originals().items():
            with self.subTest(unit=unit):
                task = strengthen(old)
                blank = assess(task, task['starter'])
                self.assertFalse(blank['error'], blank)
                self.assertFalse(blank['ok'])
                project = CATALOGUE[task['requires'][0]]
                for source in {old['solution'], project['solution']}:
                    wrong = assess(task, source)
                    self.assertFalse(wrong['error'], wrong)
                    self.assertFalse(wrong['ok'])
                    self.assertIn('Compare ', wrong['results'][-1]['reason'])
                passed = assess(task, task['solution'])
                self.assertTrue(passed['ok'], passed)
                self.assertEqual(passed['passed'], len(task['rows']))

    def test_known_traces_through_run(self):
        cases = [
            (101, ['0 0 1', '1 0 0', '1 1 0'], [[0, 1], [0, 0], [1, 0]]),
            (102, ['15 1 0', '11 4 0', '10 3 1', '10 3 2', '9 0 3'],
             [[15, 1], [15, 0], [8, 0], [11, 0], [6, 0]]),
            (103, ['1 7'] + ['0 2']*4 + ['0 7', '0 0', '0 1'],
             [[0, 0], [1, 1], [2, 0], [3, 1], [0, 0], [1, 1], [0, 0], [1, 1]]),
            (104, ['1 0 0'] + ['0 1 0']*4 + ['0 1 1', '0 1 1'],
             [[0, 0], [1, 0], [2, 0], [3, 0], [3, 0], [0, 1], [0, 0]]),
            (105, ['1 0 0', '0 1 150'] + ['0 0 0']*9 + ['0 1 1', '0 1 3', '0 0 0', '1 1 0'],
             [[1, 0]] + [[b, 1] for b in [0, 0, 1, 1, 0, 1, 0, 0, 1, 1, 1, 0, 1]] + [[1, 0]]),
            (106, ['1 0 0 0', '0 1 1 8', '0 1 0 9', '0 1 0 7', '0 1 0 9', '0 1 1 9',
                   '0 1 0 8', '0 1 1 8', '1 1 1 8'],
             [[0, 0]]*3 + [[1, 0]]*4 + [[1, 1], [0, 0]]),
        ]
        for number, lines, values in cases:
            with self.subTest(unit=number):
                task = strengthen(CATALOGUE[f'build-s{number}'])
                result = assess(task, task['solution'], '\n'.join(lines))
                self.assertFalse(result['error'], result)
                self.assertEqual([row['actual'] for row in result['trace']['rows']], values)

    def test_plausible_near_misses(self):
        for number, correct, faulty in [
            (101, 'incoming = ~cin', 'incoming = cin'),
            (101, 'carry = ~', 'carry = '),
            (102, "total[4] ? 4'd15 : total[3:0]", 'total[3:0]'),
            (102, 'a & ~b', 'a ^ b'),
            (103, '{phase[0], phase[1]} < duty', 'phase < duty'),
            (103, "rst | (duty == 3'd0)", 'rst'),
            (104, 'ready & age[1]', "ready & (age == 2'd3)"),
            (104, 'valid & ready & age[1]', 'ready & age[1]'),
            (105, '(state == IDLE) | (state == STOP2)', 'state == IDLE'),
            (105, 'STOP1: state <= STOP2;', 'STOP1: state <= IDLE;'),
            (105, '? saved[0]', '? data[0]'),
            (106, '&& !changed', ''),
            (106, '&& !changed', '&& !bad'),
            (106, '!valid || data != saved', '!valid || (!ready && data != saved)'),
        ]:
            with self.subTest(unit=number, change=faulty):
                task = strengthen(CATALOGUE[f'build-s{number}'])
                self.assertIn(correct, task['solution'])
                result = assess(task, task['solution'].replace(correct, faulty, 1))
                self.assertFalse(result['error'], result)
                self.assertFalse(result['ok'])
                self.assertTrue(result['results'][-1]['reason'])

    def test_old_work_is_readable_and_cannot_pass_a_new_contract(self):
        old = _originals()['S103']
        key = old['id']
        guided.index()
        with TemporaryDirectory() as tmp:
            course = Course(Path(tmp))
            with patch.dict(CATALOGUE, {key: old}):
                draft = studio.begin(course, dict(id=key))['id']
                saved = studio.update(course, dict(draft=draft, revision=0, op='save', source=old['solution']))
            prior = studio.update(course, dict(draft=draft, op='submit', **saved))
            self.assertTrue(prior['done'])
            self.assertEqual(prior['source'], old['solution'])
            self.assertEqual(prior['version'], 1)
            self.assertNotIn(key, guided.outline(course)['progress'])
            new_id = studio.begin(course, dict(id=key, resume=True))['id']
            self.assertNotEqual(new_id, draft)
            new = studio.view(course, new_id)
            self.assertEqual(new['version'], 2)
            self.assertFalse(new['done'])
            self.assertEqual(new['source'], old['starter'])
