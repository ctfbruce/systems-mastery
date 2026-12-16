"""Regression checks against the C benches available in the course editor."""

import unittest

from training import CATALOGUE
import runner


class CContractTests(unittest.TestCase):
    def test_lecture_examples_pass_in_the_editor(self):
        for number in range(101, 124):
            with self.subTest(lecture=number):
                task = CATALOGUE[f'bench-c{number}']
                result = runner.assess(task, task['solution'])
                self.assertTrue(result['ok'], result)

    def test_plausible_errors_reach_the_intended_assertion(self):
        # Keep each mutation small. A compiler error, timeout, or unavailable
        # sandbox must never count as detecting the student's logic error.
        mutations = [
            (104, '(p[6] != ADD && p[6] != REMOVE)', 'p[6] > REMOVE',
             'decode accepted kind 0, length 9'),
            (104, 'p[6] = e.kind;', 'p[6] = REMOVE;', 'encode kind 1, offset 6'),
            (107, 'SIZE_MAX / sizeof *a->data', 'SIZE_MAX', 'impossible_growth'),
            (111, 'size != 9', 'size < 9', 'read_units kind 1, length 10'),
            (123, 'if (e.channel >= 64', 'if (!e.units || e.channel >= 64',
             'channel 0, kind 1, units 0'),
            (123, '(e.kind != 1 && e.kind != 2)', '(e.kind == 0 || e.kind == 3)',
             'channel 0, kind 4'),
            (103, '*channel = c;', '*channel = 7;', 'channel == 0'),
            (112, 'j = 0; j < 4;', 'j = 3; j < 4;', '== index'),
            (115, 'visit(&items[i], context)', 'visit(&items[0], context)',
             'total == 7'),
            (117, 'while (!m->full && !m->closed)', 'if (!m->full && !m->closed)',
             'early wakeup'),
            (119, 'alignment > _Alignof(max_align_t)', 'alignment > 256',
             '2 * _Alignof(max_align_t)'),
        ]
        for number, old, wrong, symptom in mutations:
            with self.subTest(lecture=number, change=wrong):
                task = CATALOGUE[f'bench-c{number}']
                solution = task['solution']
                self.assertEqual(solution.count(old), 1)
                result = runner.assess(task, solution.replace(old, wrong))
                self.assertFalse(result['ok'], result)
                self.assertFalse(result['error'], result)
                self.assertIn('SIGABRT', result['results'][0]['reason'], result)
                self.assertIn(symptom, result['diagnostics'], result)
