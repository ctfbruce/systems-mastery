"""H112 must consume every packed result while preserving the scalar tail."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import runner
import studio
from training import CATALOGUE, Course

TASK = CATALOGUE['lab-h112']
SCALAR = """\
long long solve(int n, int width, const int x[], const int y[]) {
    (void)width;
    long long total = 0;
    for (int i = 0; i < n; ++i) total += (long long)x[i] * y[i];
    return total;
}
"""
REVERSE = """\
long long solve(int n, int width, const int x[], const int y[]) {
    int stop = n - n % width;
    long long tail = 0;
    for (int i = n; i > stop; --i) tail += (long long)x[i-1] * y[i-1];
    Pair sums[4] = {{0,0}};
    for (int i = stop; i > 0; i -= width) {
        Group block = products(i-width, width);
        for (int j = 0; j < width/2; ++j) sums[j] += block.pair[j];
    }
    Pair combined = (sums[0] + sums[1]) + (sums[2] + sums[3]);
    return tail + combined[1] + combined[0];
}
"""


class VectorDot(unittest.TestCase):
    def rejected(self, source, message, task=TASK):
        report = runner.assess(task, source)
        self.assertFalse(report['error'], report)
        self.assertFalse(report['ok'])
        last = report['results'][-1]
        self.assertIn('mismatch', last['reason'])
        self.assertIn(message, last['actual'])
        return last

    def test_scalar_and_unused_vector_results(self):
        self.assertEqual(TASK['version'], 3)
        last = self.rejected(SCALAR, 'Missing vector group')
        self.assertEqual(last['actual'].splitlines()[0], last['expected'])
        dummy = SCALAR.replace('(void)width;',
            'for (int i=0; i+width<=n; i+=width) (void)products(i,width);')
        self.rejected(dummy, 'group 0, lane 0')
        # A scalar replacement of just one pair still computes the right dot product.
        partly_scalar = REVERSE.replace('sums[j] += block.pair[j];', '''
            if (j == 1) {
                for (int k = i-width+2; k < i-width+4; ++k) tail += (long long)x[k] * y[k];
            } else sums[j] += block.pair[j];''')
        last = self.rejected(partly_scalar, 'group 0, lane 2')
        self.assertEqual(last['actual'].splitlines()[0], last['expected'])

    def test_bad_width_repetition_and_partial_groups(self):
        for bad, message in [
                ('(void)products(0, 2);', 'requested width'),
                ('(void)products(0, width);', 'only once'),
                ('(void)products(1, width);', 'group boundary'),
                ('(void)products(n - 1, width);', 'short tail'),
                ('(void)products(INT_MAX, width);', 'group boundary')]:
            with self.subTest(bad=bad):
                self.rejected(REVERSE.replace('int stop =', bad + ' int stop ='), message)

    def test_scalar_tail_ignores_storage_beyond_n(self):
        # Version 2 happened to leave zero products through the next boundary.
        rounded = REVERSE.replace('int i = n; i > stop',
                                  'int i = ((n + width - 1) / width) * width; i > stop')
        self.rejected(rounded, 'Stop before index 5')
        extra = TASK['solution'].replace('for (; i < n;', 'for (; i <= n;')
        for n in (0, 1, 128):
            with self.subTest(n=n):
                text = f'{n} 8\n' + '1 1\n' * n
                task = dict(TASK, cases=[('Off by one', text, str(n))])
                self.rejected(extra, f'Stop before index {n}', task)

    def test_independent_traversals_and_wide_tails(self):
        # Include every remainder with at least two full groups and large products.
        cases = []
        for w in (2, 4, 8):
            for n in [0, w-1, w, *range(w*2, w*3), 128]:
                rows = [(100000-i, (-1)**i * 100000) for i in range(n)]
                text = f'{n} {w}\n' + '\n'.join(f'{a} {b}' for a, b in rows)
                cases.append((f'{n} values, width {w}', text, str(sum(a*b for a, b in rows))))
        for source in (TASK['solution'], REVERSE):
            report = runner.assess(dict(TASK, cases=TASK['cases'] + cases), source)
            self.assertTrue(report['ok'], report)
            self.assertEqual(report['passed'], len(TASK['cases']) + len(cases))
        self.rejected(TASK['starter'], 'lane 2')

    def test_previous_draft_still_uses_its_saved_driver(self):
        # A small numeric-only version models a draft created before this upgrade.
        old = dict(TASK, version=1, prelude='', starter=SCALAR, cases=TASK['examples'],
                   harness='''#include <stdio.h>
int main(void) {
    int x[] = {1,2,-3,1,4}, y[] = {3,4,1,1,2};
    printf("%lld\\n", solve(5,4,x,y));
    return 0;
}''')
        with TemporaryDirectory(prefix='mastery-vector-') as temp:
            course = Course(Path(temp))
            with patch.dict(CATALOGUE, {TASK['id']: old}):
                draft = studio.begin(course, {'id': TASK['id']})['id']
            passed = studio.update(course, dict(draft=draft, revision=0, op='submit'))
            self.assertTrue(passed['done'])
            self.assertEqual(passed['version'], 1)
            new = studio.begin(course, {'id': TASK['id']})['id']
            view = studio.view(course, new)
            self.assertEqual(view['version'], 3)
            self.assertIn('Group products', view['prelude'])
            self.assertNotIn('harness', view)
