"""Exercise each lecture lab through the sandbox and the real study path."""
import tempfile
import unittest
from pathlib import Path

import reading
import runner
import studio
from training import CATALOGUE, Course


LABS = {t['lecture']: t for t in CATALOGUE.values() if t['id'].startswith('lab-')
        and t.get('lecture') and t['origin'] == 'studio'}


class LectureLabs(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='mastery-labs-')
        self.addCleanup(tmp.cleanup)
        self.course = Course(Path(tmp.name))

    def test_inline_grading_and_private_answers(self):
        for topic, task in LABS.items():
            with self.subTest(topic=topic):
                article = reading.article(self.course, topic)
                self.assertEqual(article['intro']['build'], task['id'])
                item, = [t for t in article['checks'] if t['id'] == task['id']]
                self.assertFalse(set(item) & {'cases', 'solution', 'harness'})
                self.assertGreaterEqual(len(set(t[1] for t in task['cases'])), 5)
                self.assertGreaterEqual(len(set(t[2] for t in task['cases'])), 2)
                draft = studio.begin(self.course, dict(id=task['id'], inline=item['key']))['id']
                initial = studio.view(self.course, draft)
                self.assertFalse(set(initial) & {'cases', 'solution', 'harness'})
                self.assertEqual(initial['examples'], [list(task['cases'][0])])
                wrong = studio.update(self.course, dict(draft=draft, revision=0, op='submit'))
                self.assertFalse(wrong['done'])
                self.assertFalse(wrong['outcome']['error'], wrong['outcome'])
                self.assertIn('mismatch', wrong['outcome']['results'][-1]['reason'])
                revision = studio.update(self.course, dict(draft=draft, revision=wrong['revision'],
                                         op='save', source=task['solution']))['revision']
                passed = studio.update(self.course, dict(draft=draft, revision=revision, op='submit'))
                self.assertTrue(passed['done'], passed['outcome'])
                self.assertEqual(passed['outcome']['passed'], len(task['cases']))
                self.assertFalse(passed['outcome']['assisted'])

    def test_familiar_errors_fail_executable_checks(self):
        for topic, old, new in (
            ('A104', 'distinct > k - pass', 'distinct > k'),
            ('A107', 'freq[1280] = 1', 'freq[1280] = 0'),
            ('A108', 'if (pos == size)', 'if (pos < size) continue;\n        if (pos == size)'),
            ('A109', '< value[i]', '<= value[i]'),
            ('A110', '--change[end[i]]', 'if (end[i] < 1000) --change[end[i]+1]'),
            ('A112', 'return a;', 'return parent[a];'),
            ('A113', 'dist[0] = 0', 'dist[0] = 1'),
            ('A114', '--count;', 'count -= size[b];'),
            ('A115', ' || seat(owner[p], n, worker, post, owner, seen)', ''),
            ('A116', 'start[i] <= reach', 'start[i] < reach'),
            ('A117', 'j = (int)out[j - 1]', 'j = 0'),
            ('A118', 'j <= 64', 'j < 64'),
            ('A121', 'c = capacity; c >= weight[i]; --c', 'c = weight[i]; c <= capacity; ++c'),
            ('A122', 'd[i][0] = i', 'd[i][0] = 0'),
            ('A123', 'value[j] >=', 'value[j] >'),
            ('A124', 'best + p[r] - p[l]', 'best + p[r]'),
            ('A125', '2 * size[i]', 'size[i]'),
            ('A126', 'best[mask] = INT_MAX', 'best[mask] = 0'),
            ('A127', 'x == prev', 'x && x == prev'),
            ('A128', 'return best[n-1]', 'return best[q[first]]'),
            ('A129', 'int cost = prev[src[i]]', 'int cost = price_to[src[i]]'),
            ('A130', 'if (size <= budget', 'if (size < budget'),
        ):
            with self.subTest(topic=topic):
                task = LABS[topic]
                self.assertIn(old, task['solution'])
                report = runner.assess(task, task['solution'].replace(old, new, 1))
                self.assertFalse(report['error'], report)
                self.assertFalse(report['ok'], report)
                self.assertIn('mismatch', report['results'][-1]['reason'])
