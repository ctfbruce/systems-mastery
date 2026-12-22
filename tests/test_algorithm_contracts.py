"""Synthetic submissions in the real local C sandbox. No learner profile is opened."""
from math import comb
import unittest

import runner
from training import CATALOGUE


class AlgorithmContracts(unittest.TestCase):
    def check_source(self, key, source, expected=True):
        report = runner.assess(CATALOGUE[key], source)
        self.assertFalse(report['error'], report)
        self.assertEqual(report['ok'], expected, report)
        return report

    def test_new_reference_solutions(self):
        for key in ('merge-readings', 'toll-crossing', 'clean-calendar'):
            with self.subTest(key=key):
                task = CATALOGUE[key]
                self.check_source(key, task['solution'])
                self.check_source(key, task['starter'], False)

    def test_search_and_route_starters_give_an_output_mismatch(self):
        for key in ('first-slot', 'last-slot', 'boundary-probes', 'step-count', 'stride-count'):
            with self.subTest(key=key):
                task = CATALOGUE[key]
                report = self.check_source(key, task['starter'], False)
                self.assertIn('Output mismatch', report['results'][-1]['reason'])
                _, data, expected = task['examples'][0]
                sample = runner.assess(task, task['starter'], data)
                self.assertFalse(sample['error'], sample)
                self.assertNotEqual(sample['output'].strip(), expected)
                self.check_source(key, task['solution'])

    def test_missing_interior_key(self):
        for key in ('first-slot', 'last-slot'):
            with self.subTest(key=key):
                src = CATALOGUE[key]['solution']
                broken = src.replace('return l;', '''
                    if (l > 0 && l < n && a[l-1] < k && k < a[l]) return n;
                    return l;''')
                report = self.check_source(key, broken, False)
                self.assertEqual(report['results'][-1]['input'], '2 2 1 3')

    def test_function_budget_in_checks_and_run(self):
        for key, jump in [('step-count', 3), ('stride-count', 2)]:
            with self.subTest(key=key):
                bad = f"""
                    static int routes(int n) {{
                        if (n < 1) return n == 0;
                        return routes(n-1) + routes(n-{jump});
                    }}
                    int solve(int n) {{ return routes(n); }}
                """
                report = self.check_source(key, bad, False)
                self.assertIn('8(n+1)', report['diagnostics'])
                sample = runner.assess(CATALOGUE[key], bad, '20')
                self.assertIn('8(n+1)', sample['diagnostics'])
                memo = f"""
                    static int cache[21];
                    int solve(int n) {{
                        if (n < 1) return n == 0;
                        if (!cache[n]) cache[n] = solve(n-1) + solve(n-{jump});
                        return cache[n];
                    }}
                """
                self.check_source(key, memo)

    def test_duplicate_ids_and_strict_inversions(self):
        src = CATALOGUE['merge-readings']['solution']
        self.check_source('merge-readings', src.replace('.tick <=', '.tick <'), False)
        self.check_source('merge-readings', src.replace('split - left;', '1;'), False)

    def test_toll_witness_and_count(self):
        self.assertEqual(sum(comb(100 - 2*j, j) for j in range(34)), 24382819596721629)
        src = CATALOGUE['toll-crossing']['solution']
        self.check_source('toll-crossing', src.replace('ways[i] +=', 'ways[i] ='), False)
        self.check_source('toll-crossing', src.replace('if (!i) return r;',
                          'if (!i) { if (n > 1) r.landings[1] = 2; return r; }'), False)
        self.check_source('toll-crossing', src.replace('unsigned long long', 'unsigned int'), False)

    def test_schedule_equal_release_ties_and_invalid_witness(self):
        src = CATALOGUE['clean-calendar']['solution']
        # The alternate tie convention is just as valid.
        self.check_source('clean-calendar', src.replace('yes > no', 'yes >= no'))
        for before, after in [('ready <=', 'ready <'), ('no >= yes', 'no > yes'),
                              ('jobs[i].end + jobs[i].clean', 'jobs[i].end'),
                              ('return p;', 'p.length = 0; return p;'),
                              ('unsigned long long ways', 'unsigned int ways')]:
            with self.subTest(before=before):
                self.check_source('clean-calendar', src.replace(before, after), False)

    def test_delayed_quota_requires_exact_length_and_unreachable_state(self):
        key = 'radio-quota'
        task = CATALOGUE[key]
        self.assertEqual(task['transferFrom'], 'clean-calendar')
        self.assertEqual(task['requires'], ['clean-calendar'])
        self.assertEqual(task['skill'], CATALOGUE['clean-calendar']['skill'])
        self.assertNotIn('lecture', task)
        self.assertTrue(task['privateChecks'])
        src = task['solution']
        self.check_source(key, src)
        self.check_source(key, src.replace('!ways[i][b] || ', ''), False)
        self.check_source(key, src.replace('.length = k', '.length = 0'), False)
        self.check_source(key, src.replace('ways[0][0] = 1;', 'ways[0][0] = ways[0][1] = 1;'), False)
        self.check_source(key, src.replace('unsigned long long ways', 'unsigned int ways'), False)
