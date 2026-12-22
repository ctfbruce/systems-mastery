"""Boundary tests for learner-visible interfaces, assessment and repeat runs."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import evidence
from guided.paired import KEEP_SOURCE
import progression
import runner
import studio
from training import CATALOGUE, Course, Problem


class CourseDepth(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.course = Course(Path(tmp.name))

    def open(self, key, **settings):
        num = studio.begin(self.course, dict(id=key, **settings))['id']
        return studio.view(self.course, num)

    def act(self, draft, op, **values):
        return studio.update(self.course, dict(draft=draft['draft'], revision=draft['revision'],
                                                op=op, **values))

    def submit(self, draft, source):
        return self.act(draft | self.act(draft, 'save', source=source), 'submit')

    def test_each_primary_lab_has_a_visible_contract_and_a_cold_return(self):
        sources = {task['transferFrom'] for task in CATALOGUE.values() if task.get('transferFrom')}
        for topic in progression.CORE:
            if topic.startswith('K'):
                continue  # Kernel models prepare for the Linux track.
            with self.subTest(topic=topic):
                if topic in progression.units():
                    self.assertIn('build-'+topic.lower(), sources)
                    continue
                key = progression.paired_id(topic)
                self.assertIn(key, sources)
                draft = self.open(key, lesson=topic)
                self.assertNotIn('harness', draft)
                self.assertFalse(draft.get('solution') or draft['starter'])
                self.assertEqual(draft['lessonKey'], topic)
                if key in KEEP_SOURCE:
                    self.assertEqual(draft['source'], CATALOGUE[key]['starter'])
                else:
                    self.assertEqual(draft['source'], '')
                    if CATALOGUE[key].get('harness'):
                        self.assertRegex(draft['contract'], r'\);$')
                self.assertEqual(self.open(key, lesson=topic)['draft'], draft['draft'])
        self.assertEqual(self.course.state()['attempts'], 0)

    def test_optional_starter_never_overwrites_saved_work_or_awards_clean_credit(self):
        key = 'first-slot'
        draft = self.open(key, lesson='A106')
        saved = self.act(draft, 'save', source='// mine')
        hinted = self.act(draft | saved, 'hint')
        self.assertEqual(hinted['source'], '// mine')
        self.assertEqual(hinted['starter'], CATALOGUE[key]['starter'])
        result = self.submit(hinted, CATALOGUE[key]['solution'])
        self.assertTrue(result['outcome']['assisted'])
        retry = self.open(key, lesson='A106', retry=True)
        self.assertFalse(retry['source'] or retry['starter'])
        self.assertNotEqual(retry['draft'], draft['draft'])
        self.assertEqual(self.open(key, lesson='A106')['draft'], retry['draft'])

    def test_elapsed_time_and_peak_memory_do_not_determine_correctness(self):
        key = 'first-slot'
        answer = CATALOGUE[key]['solution']
        assisted = self.act(self.open(key), 'hint')
        self.submit(assisted, answer)
        first = self.submit(self.open(key), answer)['outcome']
        sample = first['metrics']
        self.assertNotIn('priorNs', sample)
        self.assertEqual(sample['cases'], first['total'])
        self.assertGreater(sample['elapsedNs'], 0)
        self.assertGreaterEqual(sample['peakKiB'], 0)
        self.assertLessEqual(sample['work'], sample['limit'])
        again = self.submit(self.open(key), answer)['outcome']['metrics']
        self.assertEqual((again['priorNs'], again['priorRuns']), (sample['elapsedNs'], 1))
        other = self.submit(self.open('last-slot'), CATALOGUE['last-slot']['solution'])['outcome']
        self.assertNotIn('priorNs', other['metrics'])
        ordinary = self.submit(self.open('step-c101-2'), CATALOGUE['step-c101-2']['solution'])
        self.assertNotIn('metrics', ordinary['outcome'])

    def test_output_correct_linear_search_and_route_enumeration_are_rejected(self):
        for key, op in [('first-slot','<'), ('last-slot','<=')]:
            with self.subTest(key=key):
                source = """
                    int locate(const int *a, int n, int k) {
                        int i=0;
                        while(i<n && a[i] %s k) i++;
                        return i;
                    }
                """ % op
                self.assertOverBudget(key, source)
        for key, jump in [('step-count',3), ('stride-count',2)]:
            with self.subTest(key=key):
                source = """
                    int solve(int n) {
                        int todo[32]={n}, len=1, answer=0;
                        while (len) {
                            int x=todo[--len];
                            if(!x) answer++;
                            if(x>=1) todo[len++]=x-1;
                            if(x>=%d) todo[len++]=x-%d;
                        }
                        return answer;
                    }
                """ % (jump, jump)
                self.assertOverBudget(key, source)

    def assertOverBudget(self, key, source):
        report = runner.assess(CATALOGUE[key], source)
        self.assertFalse(report['ok'])
        case = report['results'][-1]
        self.assertEqual(case['expected'].strip(), case['actual'].strip())
        self.assertIn('Work budget exceeded', case['reason'])

    def test_counterexample_in_a_private_round_is_gradable_but_remains_hidden(self):
        key = 'contest-a01'
        answer = CATALOGUE[key]['solution']
        wrong = answer.replace('int *first = reserve', 'if (!n) return 0;\n    int *first = reserve')
        first = self.submit(self.open(key), wrong)
        self.assertFalse(first['done'])
        last = first['outcome']['results'][-1]
        self.assertTrue(last['hidden'])
        self.assertIn('Output mismatch', last['reason'])
        self.assertFalse(last.keys() & {'input','expected','actual'})
        self.assertTrue(self.submit(first, answer)['done'])

    def test_changed_round_keeps_the_first_approach_and_grades_both_rules(self):
        for key in ['contest-a03', 'contest-a05']:
            with self.subTest(key=key):
                t = CATALOGUE[key]
                draft = self.open(key)
                self.assertNotIn('change', draft)
                before = '// initial approach\n' + t['solution']
                checked = self.submit(draft, before)
                self.assertTrue(checked['outcome']['baseline'])
                self.assertFalse(checked['done'])
                with self.assertRaises(Problem):
                    self.act(checked, 'reveal')
                change = self.act(checked, 'change')
                self.assertTrue(change['early'])
                with self.assertRaises(Problem):
                    self.act(change, 'change')
                finish = self.submit(change, t['solution'])
                self.assertTrue(finish['done'])
                loaded = studio.view(self.course, draft['draft'])
                self.assertEqual(loaded['baseline'], before)
                self.assertEqual(loaded['source'], t['solution'])
                self.assertEqual(loaded['outcome']['total'], len(t['cases']))
                self.assertTrue(loaded['outcome']['earlyChange'])
                with self.course.db() as db:
                    self.assertEqual([e['counted'] for e in evidence.events(db) if e['exercise']==key],
                                     [0, 1])
