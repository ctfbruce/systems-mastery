"""Use the real C sandbox. Counts may vary by GCC version, so test decisions, not totals."""
import unittest

import runner
from training import CATALOGUE


RESCAN = r"""
#include <stdio.h>
void ranges(const int a[], unsigned n, const unsigned l[], const unsigned r[], unsigned q) {
    (void)n;
    for (unsigned i = 0; i < q; ++i) {
        long long sum = 0;
        for (unsigned j = l[i]; j < r[i]; ++j) sum += a[j];
        printf("%lld\n", sum);
    }
}
"""

ENUMERATE = r"""
long long solve(int n, int budget, int required, const int source[], const int bytes[]) {
    int best = n + 1;
    for (int l = 0; l < n; ++l) {
        int counts[64] = {0}, distinct = 0, total = 0;
        for (int r = l; r < n; ++r) {
            if (++counts[source[r]] == 1) ++distinct;
            total += bytes[r];
            if (total <= budget && distinct >= required && r - l + 1 < best)
                best = r - l + 1;
        }
    }
    return best <= n ? best : -1;
}
"""

# A prefix table for right endpoints cannot compensate for a left sum that
# assumes all requests arrive in increasing order.
FORWARD_ONLY = r"""
#include <stdio.h>
void ranges(const int a[], unsigned n, const unsigned l[], const unsigned r[], unsigned q) {
    long long sums[65] = {0}, omit = 0;
    unsigned skipped = 0;
    for (unsigned i = 0; i < n; ++i) sums[i+1] = sums[i] + a[i];
    for (unsigned i = 0; i < q; ++i) {
        while (skipped < l[i]) omit += a[skipped++];
        printf("%lld\n", sums[r[i]] - omit);
    }
}
"""

# This window is minimal for the first feasible ending. Another ending may win.
FIRST_FEASIBLE = r"""
long long solve(int n, int budget, int required, const int source[], const int bytes[]) {
    int seen[64] = {0}, have = 0, total = 0, left = 0;
    for (int right = 0; right < n; ++right) {
        if (!seen[source[right]]++) ++have;
        total += bytes[right];
        while (total > budget) {
            if (!--seen[source[left]]) --have;
            total -= bytes[left++];
        }
        if (have >= required) {
            while (seen[source[left]] > 1) --seen[source[left++]];
            return right + 1 - left;
        }
    }
    return -1;
}
"""

SUFFIX = r"""
#include <stdio.h>
static long long sum_after(const long long totals[], unsigned l, unsigned r) {
    return totals[l] - totals[r];
}

void ranges(const int a[], unsigned n, const unsigned l[], const unsigned r[], unsigned q) {
    long long totals[65];
    totals[n] = 0;
    for (unsigned i = n; i > 0; --i) totals[i-1] = totals[i] + a[i-1];
    for (unsigned i = 0; i < q; ++i) printf("%lld\n", sum_after(totals, l[i], r[i]));
}
"""

# Grow the right endpoint only until the first window with enough distinct sources.
# A longer window from this start cannot cost less, even if the first one is too large.
GROW_RIGHT = r"""
static int add(int counts[], int id) { return counts[id]++ == 0; }
static int drop(int counts[], int id) { return --counts[id] == 0; }

long long solve(int n, int budget, int required, const int source[], const int bytes[]) {
    int counts[64], r = 0, size = 0, distinct = 0, best = n + 1;
    for (int i = 0; i < 64; ++i) counts[i] = 0;
    for (int l = 0; l < n; ++l) {
        while (r < n && distinct < required) {
            size += bytes[r];
            distinct += add(counts, source[r++]);
        }
        if (distinct >= required && size <= budget && r - l < best) best = r - l;
        size -= bytes[l];
        distinct -= drop(counts, source[l]);
    }
    return best <= n ? best : -1;
}
"""


class AlgorithmBudget(unittest.TestCase):
    def test_linear_scans_can_miss_a_better_window_or_an_earlier_endpoint(self):
        for key, program, actual, expected in (
            ('query-ledger', FORWARD_ONLY, '4\n6\n6', '4\n11\n6'),
            ('lab-a130', FIRST_FEASIBLE, '4', '3'),
        ):
            with self.subTest(key=key):
                result = runner.assess(CATALOGUE[key], program)
                self.assertFalse(result['error'], result)
                self.assertFalse(result['ok'])
                failure = result['results'][-1]
                self.assertIn('Output mismatch', failure['reason'])
                self.assertEqual(failure['actual'].strip(), actual)
                self.assertEqual(failure['expected'].strip(), expected)

    def test_correct_outputs_alone_do_not_pass(self):
        for key, program, suggestion in (
            ('query-ledger', RESCAN, 'endpoints'),
            ('lab-a130', ENUMERATE, 'window'),
        ):
            with self.subTest(key=key):
                task = CATALOGUE[key]
                self.assertEqual(task['version'], 3)
                result = runner.assess(task, program)
                self.assertFalse(result['error'], result)
                self.assertFalse(result['ok'])
                self.assertGreater(result['passed'], 0)
                failed = result['results'][-1]
                self.assertEqual(failed['expected'].strip(), failed['actual'].strip())
                self.assertIn('Work budget exceeded', failed['reason'])
                self.assertIn('Work budget exceeded', result['diagnostics'])
                self.assertIn(suggestion, result['diagnostics'])
                custom = runner.assess(task, program, failed['input'])
                self.assertEqual(custom['error'], failed['reason'])
                self.assertEqual(custom['diagnostics'], result['diagnostics'])

    def test_alternative_linear_scans_and_functional_failures(self):
        for key, alternate in (('query-ledger', SUFFIX), ('lab-a130', GROW_RIGHT)):
            with self.subTest(key=key):
                task = CATALOGUE[key]
                self.assertTrue(task['privateChecks'])
                for program in [task['solution'], alternate]:
                    result = runner.assess(task, program)
                    self.assertTrue(result['ok'], result)
                    self.assertEqual(result['passed'], len(task['cases']))
                custom = runner.assess(task, alternate, task['cases'][-1][1])
                self.assertFalse(custom['error'], custom)
                self.assertIn('Work used', custom['diagnostics'])
                starter = runner.assess(task, task['starter'])
                self.assertIn('Output mismatch', starter['results'][-1]['reason'])

    def test_missing_instrumentation_does_not_grant_credit(self):
        task = dict(CATALOGUE['query-ledger'], environment='gcc')
        result = runner.assess(task, task['solution'])
        self.assertFalse(result['ok'])
        self.assertIn('compiler did not record any work', result['diagnostics'])
