"""Exercise every timed contract with the real compiler, examples and private probes."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from guided.blind_rounds import tasks
from runner import assess


class BlindRounds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rounds = {task['id']: task for task in tasks({})}

    def test_all_six_rounds_start_blank_and_have_executable_contracts(self):
        self.assertEqual(len(self.rounds), 6)
        for number, minutes in enumerate((45, 60, 70, 45, 70, 60), 1):
            task = self.rounds[f'contest-a{number:02}']
            with self.subTest(number=number):
                self.assertEqual(task['minutes'], minutes)
                self.assertTrue(task['privateChecks'] and task['clocked'])
                self.assertFalse(task['starter'] or task['hints'])
                self.assertEqual(task['environment'], 'work-budget')
                self.assertEqual(task['skill'], {45:'A130.3', 60:'A130.5', 70:'A130.4'}[minutes])
                self.assertEqual(task['evidence'], {task['skill']: ['implementation']})
                result = assess(task, task['solution'])
                self.assertTrue(result['ok'], result)
                for _, data, expected in task['examples']:
                    run = assess(task, task['solution'], stdin=data)
                    self.assertEqual(run['error'], '', run)
                    self.assertEqual(run['output'], expected)
                    self.assertIn('Work used', run['diagnostics'])

    def test_studio_hides_the_second_contract_and_saves_the_baseline(self):
        from training import CATALOGUE, Course
        import studio
        with TemporaryDirectory() as tmp:
            course = Course(Path(tmp) / 'practice')
            task = CATALOGUE['contest-a05']
            draft = studio.begin(course, dict(id=task['id']))['id']
            opened = studio.view(course, draft)
            self.assertTrue(opened['blind'])
            self.assertEqual(opened['timer'], 70*60)
            self.assertFalse(set(opened) & {'change','harness','cases','solution','explain'})
            saved = studio.update(course, dict(draft=draft, revision=opened['revision'],
                                               op='save', source=task['solution']))
            first = studio.update(course, dict(draft=draft, revision=saved['revision'], op='submit'))
            self.assertTrue(first['outcome']['ok'])
            self.assertFalse(first['done'])
            self.assertEqual(first['outcome']['total'], task['baselineCases'])
            self.assertNotIn('input', first['outcome']['results'][1])
            request = studio.update(course, dict(draft=draft, revision=first['revision'], op='change'))
            self.assertEqual(request['baseline'], task['solution'])
            self.assertEqual(request['change'], task['change'])
            complete = studio.update(course, dict(draft=draft, revision=request['revision'], op='submit'))
            self.assertTrue(complete['done'])
            self.assertEqual(complete['outcome']['total'], len(task['cases']))

    def test_original_rules_alone_cannot_pass_the_new_request(self):
        for number, original, unchanged in [
            (3, '(mode && (code & 1))', '(mode && 0)'),
            (5, 'if (mode && d==c)', 'if (mode && 0 && d==c)'),
        ]:
            with self.subTest(number=number):
                task = self.rounds[f'contest-a{number:02}']
                split = task['baselineCases']
                self.assertTrue(task['change'])
                self.assertTrue(0 < split < len(task['cases']))
                answer = task['solution'].replace(original, unchanged)
                result = assess(task, answer)
                self.assertEqual(result['error'], '', result)
                self.assertFalse(result['ok'], result)
                self.assertGreaterEqual(result['passed'], split)

    def test_bad_answers_fail_for_semantic_reasons(self):
        for number, original, wrong in [
            (1, '> hi - lo', '>= hi - lo'),
            (1, 'if (!first) return 0;', 'if (!first) return 1;'),
            (2, 's->matched = s->border[s->length-1];', 's->matched = 0;'),
            (2, 's->open = false;', 's->open = true;'),
            (3, '{id, free_ride}', '{id, 0}'),
            (3, 'heap_destroy(&h);', 'if (status != -1) heap_destroy(&h);'),
            (4, 'a[i].start > days[count-1]', 'a[i].start >= days[count-1]'),
            (4, 'if (a[i].start > a[i].end) return -1;',
                'if (a[i].start > a[i].end) { days[0] = 0; return -1; }'),
            (5, 'out->cut[g-2] = v.cut;', 'out->cut[g-2] = v.cut + 1;'),
            (5, '(here->ways + prev.ways) % mod', '(here->ways + prev.ways) % (mod-1)'),
            (6, 'a.source < b.source', 'a.payload < b.payload'),
            (6, 'r.time<old.time', 'r.time<=old.time'),
            (6, 'return SINK_ERROR;', '{ next(old.source,&r); return SINK_ERROR; }'),
        ]:
            with self.subTest(number=number, error=wrong):
                task = self.rounds[f'contest-a{number:02}']
                self.assertIn(original, task['solution'])
                result = assess(task, task['solution'].replace(original, wrong, 1))
                self.assertEqual(result['error'], '', result)
                self.assertFalse(result['ok'], result)
                self.assertIn('mismatch', result['results'][-1]['reason'], result)

    def test_scanning_every_source_per_item_exceeds_the_work_limit(self):
        # Keep the same callback order, but linearly scan all heads for each minimum.
        task = self.rounds['contest-a06']
        original = task['solution']
        slow = original[:original.index('static void repair')] + """
static void repair(struct entry *a, int n, int i) {
    if (i != 0) return;
    for (int j=1; j<n; ++j) {
        if (earlier(a[j], a[0])) {
            struct entry tmp=a[j]; a[j]=a[0]; a[0]=tmp;
        }
    }
}
""" + original[original.index('enum status merge'):]
        result = assess(task, slow)
        self.assertEqual(result['error'], '', result)
        self.assertFalse(result['ok'], result)
        self.assertEqual(result['passed'], len(task['cases'])-1, result)
        self.assertIn('Work budget exceeded', result['diagnostics'], result)
