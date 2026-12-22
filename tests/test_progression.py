"""Regression tests for order, graded checkpoints, optional CPU work and private drafts."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import guided
import progression as path
import reading
import studio
from catalogue import SKILLS, TOPICS
from lesson_theory import THEORY
from training import CATALOGUE, Course, Problem


class CourseRecommendations(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.course = Course(Path(tmp.name) / 'home')
        offline = patch('cpu_course.index', return_value=dict(available=False, levels=[]))
        self.cpu = offline.start()
        self.addCleanup(offline.stop)

    def solve(self, key):
        copy = studio.begin(self.course, dict(id=key))['id']
        saved = studio.update(self.course, dict(draft=copy, op='save', revision=0, source=CATALOGUE[key]['solution']))
        result = studio.update(self.course, dict(draft=copy, op='submit', revision=saved['revision']))
        self.assertTrue(result['done'])

    def test_every_level_appears_once_with_the_correct_preparation(self):
        self.assertEqual(len(set(path.ORDER)), len(path.ORDER))
        self.assertEqual(set(path.CORE), set(TOPICS) | set(path.units()))
        self.assertEqual([k for k in path.ORDER if k.startswith('P')], [f'P{n:03}' for n in range(1, 55)])
        self.assertLessEqual(path.EXTRA_BEFORE.keys() | path.PRACTICE.keys(), set(path.ORDER))
        seen = set()
        for key in path.ORDER:
            self.assertTrue(set(path.before(key)) <= seen, (key, set(path.before(key))-seen))
            if key in path.CORE:
                self.assertTrue(set(path.before(key)) <= set(path.CORE))
            if key in TOPICS:
                self.assertTrue(set(TOPICS[key]['requires']) <= set(path.before(key)))
            seen.add(key)
        self.assertEqual(len(set(g['id'] for g in path.PHASES)), len(path.PHASES))
        for phase in path.PHASES:
            self.assertTrue(phase['title'] and phase['purpose'])
            for group in phase['groups']:
                self.assertTrue(group['why'] and path.ids(group))
        for a, b in [('C104', 'H101'), ('C104', 'L103'), ('C106', 'A103'),
                     ('L107', 'L113'), ('C114', 'S108'), ('H106', 'S110'),
                     ('A113', 'L118'), ('C123', 'L137'), ('S109', 'P009')]:
            self.assertLess(path.ORDER.index(a), path.ORDER.index(b))

    def test_grade_contracts_are_available_without_companion_course(self):
        self.assertEqual(path.checks()['L101'], 'two-words')
        self.assertEqual(self.course.programme()['path']['next']['skill'], 'C101.1')
        self.cpu.assert_not_called()
        for k in path.CORE:
            task = CATALOGUE[path.lesson_ids()[k][-1] if k in path.units() else path.checks()[k]]
            self.assertFalse(task.get('transferFrom'))
            self.assertIn(task['kind'], ('code', 'sv', 'shell'))
        self.assertEqual(self.course.state()['attempts'], 0)

    def test_every_recommendation_matches_the_exact_skill_and_editor(self):
        self.assertEqual(list(path.lesson_numbers().values()), list(range(1, 353)))
        self.assertEqual(set(THEORY), set(path.CORE) - set(path.units()))
        checks = set()
        for k in path.CORE:
            progress = {}
            for key in path.lesson_ids()[k]:
                task = CATALOGUE[key if k in path.units() else path.checks()[k]]
                entry = path._entry(k, progress)
                self.assertIn(entry['skill'], SKILLS)
                self.assertEqual(entry['skill'], task['skill'])
                self.assertEqual(entry['lesson'], task['title'])
                self.assertFalse({'source', 'hints', 'cases', 'solution', 'rows'} & entry.keys())
                if k in path.units():
                    self.assertTrue(task['theory'] and task['prompt'])
                    self.assertEqual(entry['route'], 'steps/'+key)
                else:
                    self.assertTrue(THEORY[k] and task['prompt'])
                    self.assertEqual(entry['route'], 'lesson/'+k)
                    checks.add(task['id'])
                progress[key] = dict(passed=True)
        self.assertEqual(len(checks), 94)

    def test_lesson_resumes_only_its_matching_visible_draft(self):
        topic = 'L101'
        book = reading.article(self.course, topic)
        self.assertEqual(book['lessonTheory'], THEORY[topic])
        check = book['pairedCheck']
        self.assertEqual(check, 'two-words')
        pair = dict(id=check, lesson=topic)
        for extra in [dict(lesson='L102'), dict(blind=True), dict(group='Speed round')]:
            with self.assertRaises(Problem):
                studio.begin(self.course, dict(pair, **extra))
        hidden = studio.begin(self.course, dict(id=check, blind=True))
        draft = studio.begin(self.course, pair)
        self.assertNotEqual(hidden, draft)
        self.assertEqual(studio.begin(self.course, pair), draft)
        self.assertFalse(studio.view(self.course, draft['id'])['done'])
        self.assertEqual(self.course.state()['attempts'], 0)
        op = dict(draft=draft['id'], op='save', source=CATALOGUE[check]['solution'], revision=0)
        saved = studio.update(self.course, op)
        studio.update(self.course, dict(draft=draft['id'], op='submit', revision=saved['revision']))
        self.assertEqual(studio.begin(self.course, pair), draft)
        self.assertTrue(studio.view(self.course, draft['id'])['done'])

    def test_progress_matches_today_and_kernel_models_do_not_pass_linux(self):
        def check(key, count, skill, route):
            plan = self.course.programme()['path']
            self.assertEqual(plan['count'], count)
            self.assertEqual(plan['next']['id'], key)
            self.assertEqual(plan['next']['skill'], skill)
            self.assertEqual(plan['next']['route'], route)
        check('C101', 0, 'C101.1', 'steps/step-c101-1')
        self.solve('step-c101-1')
        check('C101', 0, 'C101.3', 'steps/step-c101-2')
        self.solve('step-c101-6')
        check('C101', 0, 'C101.4', 'steps/build-c101')
        self.solve('build-c101')
        self.assertFalse(guided.outline(self.course)['progress'].get('step-c101-2', {}).get('passed'))
        check('K101', 1, 'L105.7', 'steps/step-k101-1')
        self.solve('step-k101-5')
        check('C102', 2, CATALOGUE['step-c102-1']['skill'], 'steps/step-c102-1')
        self.solve('step-c102-6')
        check('C102', 2, 'C102.3', 'steps/build-c102')
        self.solve('build-c102')
        self.solve('step-k102-5')
        check('L101', 4, 'L101.3', 'lesson/L101')
        self.solve('two-words')
        check('H102', 5, CATALOGUE['pair-kind']['skill'], 'lesson/H102')
        self.solve('step-c123-5')
        check('H102', 5, CATALOGUE['pair-kind']['skill'], 'lesson/H102')
        self.solve('build-c123')
        check('H102', 6, CATALOGUE['pair-kind']['skill'], 'lesson/H102')

    def test_model_hooks_and_earlier_definition_resume(self):
        for key, unit in path.units().items():
            if not key.startswith('K'):
                continue
            self.assertIn(unit['after'], path.before(key))
            self.assertIn(key, path.before(unit['topic']))
            for lesson in unit['lessons']:
                self.assertEqual(CATALOGUE[lesson['id']]['requires'], [unit['after']])
        key = 'step-k101-1'
        current = CATALOGUE[key]
        old = dict(current, requires=TOPICS[current['skill'][:4]]['requires'])
        with patch.dict(CATALOGUE, {key: old}):
            copy = studio.begin(self.course, dict(id=key))['id']
        self.assertEqual(studio.begin(self.course, dict(id=key, resume=True))['id'], copy)
        self.assertEqual(guided.outline(self.course)['progress'][key]['copy'], copy)

    def test_reviews_and_optional_cpu_work_do_not_replace_the_recommendation(self):
        self.cpu.return_value = dict(available=True, levels=[], passed=['40.slots', '40'])
        expected = self.course.programme()['path']['next']
        with self.course.db() as db:
            self.assertEqual(path.summary(db, {'P040'})['next'], expected)
        self.cpu.assert_not_called()

    def test_every_primary_project_or_check_can_advance_the_recommendation(self):
        # Exercise draft closure even on machines without a simulator.
        with patch('runner.assess', return_value=dict(ok=True, results=[])):
            for k in path.units():
                self.solve(path.lesson_ids()[k][-1])
        with self.course.db() as db:
            for k in path.CORE:
                if k in path.units():
                    continue
                key = path.checks()[k]
                self.course.log(db, key, 'practice', False, 'synthetic', dict(ok=True), 0,
                                task=CATALOGUE[key], run='path:'+key)
        plan = self.course.programme()['path']
        self.assertEqual(plan['count'], len(path.CORE))
        self.assertIsNone(plan['next'])
