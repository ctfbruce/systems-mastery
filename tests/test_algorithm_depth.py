"""Blind Algorithms practice, bridge contracts and real C regression submissions."""
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from progression import checks, lesson_ids
from runner import assess
import studio
from training import CATALOGUE, Course


NEW = {k: t for k, t in CATALOGUE.items() if k.startswith(('changed-a', 'bridge-a'))}


class AlgorithmDepth(unittest.TestCase):
    def test_each_chapter_has_a_distinct_return(self):
        sources = {checks()[f'A{n}'] for n in range(101, 131)}
        changed = [t for t in CATALOGUE.values() if t.get('transferFrom') in sources]
        self.assertCountEqual((t['transferFrom'] for t in changed), sources)
        self.assertEqual(sum(t['id'] in NEW for t in changed), 27)
        for task in changed:
            with self.subTest(key=task['id']):
                base = CATALOGUE[task['transferFrom']]
                self.assertEqual(task['skill'], base['skill'])
                if task['id'] in NEW:
                    self.assertEqual(task['requires'], [base['id']])
                self.assertNotEqual(task['prompt'], base['prompt'])
                self.assertNotEqual(task['cases'], base['cases'])

    def test_bridges_follow_prerequisites(self):
        plan = lesson_ids()
        self.assertEqual(plan['A115'], ['bridge-a115-fares', 'bridge-a115-rebates', 'A115',
                                         'bridge-a115-capacity'])
        for key, task in NEW.items():
            if not key.startswith('bridge-'):
                continue
            with self.subTest(key=key):
                unit = task['unit']
                self.assertTrue(task['theory'])
                self.assertEqual(task['origin'], 'lab')
                self.assertEqual(plan[unit].index(key) < plan[unit].index(unit), 'before' in task)

    def test_public_contract_and_examples_and_private_checks(self):
        for key, task in NEW.items():
            with self.subTest(key=key):
                self.assertTrue(task['privateChecks'])
                self.assertFalse(task['starter'])
                self.assertIn('```c', task['prompt'])
                self.assertIn(task['prompt'].split('```c\n')[1].split(';\n')[0], task['solution'])
                self.assertGreaterEqual(len(task['hints']), 2)
                self.assertEqual(task['examples'], task['cases'][:1])
                self.assertGreaterEqual(len({c[1] for c in task['cases']}), 10)
                self.assertGreaterEqual(len({c[2] for c in task['cases']}), 2)
                result = assess(task, task['solution'])
                self.assertTrue(result['ok'], result)
                self.assertEqual(result['passed'], len(task['cases']))
                _, sample, expected = task['examples'][0]
                run = assess(task, task['solution'], sample)
                self.assertFalse(run['error'], run)
                self.assertEqual(run['output'].strip(), expected.strip())

    def test_wrong_answers_compile_and_fail(self):
        for topic, source, error in [
            (101, '>= longest', '> longest'),
            (102, 'on ^=', 'on |='),
            (103, 'i+days[i]', 'days[i]'),
            (104, 'end-left+1 > limit', 'end-left > limit'),
            (105, 'time[a] <= time[b]', 'time[a] < time[b]'),
            (107, 'j > limit', 'j > limit+1'),
            (108, 'op[i] == 1', 'op[i] == 2'),
            (109, 'used-1]] < reading', 'used-1]] <= reading'),
            (110, 'now > peak', 'now >= peak'),
            (111, 'right = 1;', 'right = 0;'),
            (112, 'steps > i+j', 'steps >= i+j'),
            (113, 'here < size', 'here < 2*size'),
            (114, 'pairs -= count[x]*count[y]', 'pairs -= 1'),
            (115, 'delay[i] > limit', 'delay[i] >= limit'),
            (116, 'start <= end', 'start < end'),
            (117, '+= out[len-1]', '+= 1'),
            (118, 'x[i] > total', 'x[i] >= total'),
            (121, 'score == best[w]', 'score > best[w]'),
            (122, 'best = d[i-2][j-2]+1', 'best = d[i-2][j-2]+2'),
            (123, 'height[j] < height[i]', 'height[j] <= height[i]'),
            (124, '*choose[width-2][m-l-1]', '*choose[0][0]'),
            (125, 'below[i] = demand[i]', 'below[i] = demand[i] != 0'),
            (126, 'cost[s] == best', 'cost[s] < best'),
            (127, 'started && d == 0', 'd == 0'),
            (128, 'i < n-1 && waive', 'i < n && waive'),
            (129, 'best[src[i]] <= leave[i]', 'best[src[i]] < leave[i]'),
            (130, 'id == -1 ? count : -1', 'count'),
            ('101-compact', 'a[i] != a[used-1]', 'a[i] != a[0]'),
            ('104-allowed-starts', 'kinds > limit', 'kinds > limit + 1'),
            ('110-dispatch', 'heap[c+1] < heap[c]', 'heap[c+1] > heap[c]'),
            ('115-fares', 'via < out[v]', 'via < 0'),
            ('115-rebates', '&& useful[dst[i]]', '&& useful[size-1]'),
            ('115-capacity', 'room[v][parent[v]] += send;', 'room[v][parent[v]] += 0;'),
            ('117-chunks', '++count; j = border[j-1];', '++count; j = 0;'),
            ('120-predecessors', 'clean[m] <= start[i]', 'clean[m] < start[i]'),
        ]:
            key = ('changed-a' if isinstance(topic, int) else 'bridge-a') + str(topic)
            with self.subTest(key=key):
                task = NEW[key]
                self.assertIn(source, task['solution'])
                report = assess(task, task['solution'].replace(source, error, 1))
                self.assertFalse(report['error'], report)
                self.assertFalse(report['ok'], report)
                self.assertTrue(report['results'][-1]['reason'])

    def test_stream_checks_callback_protocol(self):
        task = NEW['changed-a130']
        for invalid in ('', 'publish(distinct); publish(distinct);', '(void)read_event(); publish(distinct);'):
            with self.subTest(publish=invalid):
                replacement = invalid or '(void)publish; (void)distinct;'
                report = assess(task, task['solution'].replace('publish(distinct);', replacement))
                self.assertFalse(report['error'], report)
                self.assertFalse(report['ok'], report)
                self.assertIn('publish', report['results'][-1]['actual'].lower())

    def test_blind_graph_editor_hides_answer_and_grants_delayed_credit(self):
        with TemporaryDirectory() as home:
            course = Course(Path(home))
            today = date(2026, 1, 1)
            course.clock = lambda: today
            changed = NEW['changed-a115']
            for key in (changed['transferFrom'], changed['id']):
                blind = key == changed['id']
                draft = studio.begin(course, dict(id=key, blind=blind))['id']
                copy = studio.view(course, draft)
                if blind:
                    self.assertFalse(copy['skill'] or copy['source'] or copy['hints'])
                    self.assertFalse({'solution', 'harness', 'cases'} & copy.keys())
                    self.assertIn('long long solve', copy['prompt'])
                saved = studio.update(course, dict(op='save', draft=draft, revision=0,
                                                   source=CATALOGUE[key]['solution']))
                done = studio.update(course, dict(op='submit', draft=draft, **saved))
                self.assertTrue(done['done'], done.get('outcome'))
                if blind:
                    self.assertTrue(done['outcome']['transfer'])
                today += timedelta(days=7)
