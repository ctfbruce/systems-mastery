"""Exercise each lecture lab through the sandbox and the real study path."""
from collections import Counter
import tempfile
import unittest
from pathlib import Path

import pathways
import reading
import runner
import studio
from catalogue import TOPICS
from training import CATALOGUE, Course


LABS = {t['lecture']: t for t in CATALOGUE.values() if t['id'].startswith('lab-')
        and t.get('lecture') and t['origin'] == 'studio'}


class LectureLabs(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='mastery-labs-')
        self.addCleanup(tmp.cleanup)
        self.course = Course(Path(tmp.name))

    def test_one_graded_route_for_every_lecture(self):
        self.assertEqual(Counter(k[0] for k in LABS), {'A':22, 'L':31, 'H':20})
        self.assertEqual(set(pathways.builds(CATALOGUE)), set(TOPICS))
        for k in TOPICS:
            with self.subTest(topic=k):
                key = reading.article(self.course, k)['intro']['build']
                self.assertIn(CATALOGUE[key]['kind'], ('code', 'shell', 'sv'))
                self.assertFalse(CATALOGUE[key].get('transferFrom'))
                self.assertTrue(any(s.startswith(k+'.') for s in CATALOGUE[key]['evidence']))

    def test_inline_grading_and_private_answers(self):
        for topic, task in LABS.items():
            with self.subTest(topic=topic):
                article = reading.article(self.course, topic)
                self.assertEqual(article['intro']['build'], task['id'])
                item, = [t for t in article['checks'] if t['id'] == task['id']]
                self.assertFalse(set(item) & {'cases', 'solution', 'harness'})
                self.assertEqual(item['examples'], task['cases'][:1])
                self.assertEqual(len(set(t[1] for t in task['cases'])), len(task['cases']))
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
            ('L103', '(mask & want) == want', '(mask & want) != 0'),
            ('L104', 'named[i] >= 0', 'named[i] > 0'),
            ('L107', '-WTERMSIG(status[i])', '-status[i]'),
            ('L108', 'writers ? -1 : 0', 'writers ? 0 : -1'),
            ('L109', 'pending = 0; }', 'pending = 1; }'),
            ('L110', 'event[i] == 2', 'event[i] == 1'),
            ('L111', 'shared ? 0 : worker[i]', 'shared ? worker[i] : 0'),
            ('L112', 'event[i] == 1', 'event[i] <= 1'),
            ('L113', 'out[i] = -3', 'out[i] = -1'),
            ('L114', 'start[t] >= 0', 'start[t] > 0'),
            ('L115', 'resource[owned - i - 1]', 'resource[i]'),
            ('L116', 'now[i] < first', 'now[i] <= first'),
            ('L118', 'j < i;', 'j < i - 1;'),
            ('L119', 'enter[i] < retire', 'enter[i] <= retire'),
            ('L120', 'if (!split[page])', 'if (!split[page] || process[i] == 0)'),
            ('L121', 'start[j] == end', 'start[j] >= end'),
            ('L122', 'index ^ 1', 'index ? index - 1 : 1'),
            ('L123', 'slots - 1LL', 'slots - 0LL'),
            ('L124', 'newer >= capacity', 'newer > capacity'),
            ('L125', 'return depth;', 'return depth + 1;'),
            ('L126', 'right - left', 'right - left + 1'),
            ('L127', 'result[i] <= 0', 'result[i] < 0'),
            ('L128', 'octet[at+6] > len - 8', 'octet[at+6] >= len - 8'),
            ('L129', 'kind[i] == 3 && data && seq[i] == pending', 'kind[i] == 3 && data'),
            ('L130', 'op[i] == 4', 'op[i] >= 3'),
            ('L132', 'action[i] % 3', 'action[i] % 2'),
            ('L133', 'metric[i] < metric[best]', 'metric[i] <= metric[best]'),
            ('L134', 'lost +=', 'lost ='),
            ('L135', 'offset < length[i]', 'offset <= length[i]'),
            ('L136', 'address % 4096', '0'),
            ('L137', 'total += next - at', 'total += active * (next - at)'),
            ('H104', '* scale + displacement', '* scale - displacement'),
            ('H106', '&& reg &&', '&&'),
            ('H107', 'if (dst[i]) ready', 'ready'),
            ('H108', 'counter >= 2', 'counter > 2'),
            ('H110', 'bytes[i] - 1', 'bytes[i]'),
            ('H111', 'retired * 1000 / ticks', 'retired / ticks * 1000'),
            ('H112', 'for (; i < n; ++i)', 'for (; i + 1 < n; ++i)'),
            ('H113', '(high[i] & 127) | low[i]', 'low[i]'),
            ('H114', 'i*sa+k', 'i*inner+k'),
            ('H115', 'if (!home[p])', 'if (!home[p] || home[p] == 1)'),
            ('H117', 'memory[c] | pending[c]', 'memory[c]'),
            ('H118', 'w < extra ? w : extra', 'w < extra ? extra : w'),
            ('H119', 'if (i % width)', 'if (i)'),
            ('H120', 'size == capacity', 'size == capacity - 1'),
            ('H121', 'amount > limit', 'amount >= limit'),
            ('H122', 'sent -= used;', 'sent = 0;'),
            ('H123', 'high * 256 + x', 'x'),
            ('H124', 'queued[i] > high', 'queued[i] >= high'),
            ('H125', 'drops -= posted', 'drops = -posted'),
            ('H126', '(n * percent + 99) / 100 - 1', '(n - 1) * percent / 100'),
        ):
            with self.subTest(topic=topic):
                task = LABS[topic]
                self.assertIn(old, task['solution'])
                report = runner.assess(task, task['solution'].replace(old, new, 1))
                self.assertFalse(report['error'], report)
                self.assertFalse(report['ok'], report)
                self.assertIn('mismatch', report['results'][-1]['reason'])
