"""Regression tests for order, graded checkpoints, optional CPU work and private drafts."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import guided
import progression as path
import reading
import studio
from catalogue import SKILLS, TOPICS, entry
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

    def solve(self, key, **options):
        copy = studio.begin(self.course, dict(id=key, **options))['id']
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

    def test_cpu_preparation_uses_subjects_and_out_of_order_work(self):
        steps = {k: dict(passed=True) for k in path.lesson_ids()['S102']}
        steps['step-s108-1'] = dict(passed=False)
        labs = {k: dict(passed=True) for k in path.lesson_ids()['L120']}
        with patch.object(guided, 'progress', return_value=steps), patch.object(path, 'lab_progress', return_value=labs):
            plan = path.summary(None, set())
        self.assertEqual(plan['next']['id'], 'C101')
        self.assertEqual(plan['cpuPrep']['27'], ['L120'])
        self.assertEqual(plan['cpuPrep']['33'], ['H107'])
        self.assertEqual(plan['cpuPrep']['42'], ['H108', 'H117', 'H104'])
        topics = plan['cpuTopics']
        self.assertTrue(topics['L120']['covered'])
        self.assertTrue(topics['S102']['covered'])
        self.assertTrue(topics['S108']['started'])
        self.assertFalse(topics['S108']['covered'])
        self.assertFalse(topics['S109']['started'])
        self.cpu.assert_not_called()

    def test_grade_contracts_are_available_without_companion_course(self):
        self.assertEqual(path.checks()['L101'], 'two-words')
        self.assertEqual(self.course.programme()['path']['next']['skill'], 'C101.1')
        self.cpu.assert_not_called()
        for key in path.lesson_numbers():
            task = CATALOGUE[path.paired_id(key) or key]
            self.assertFalse(task.get('transferFrom'), key)
            self.assertIn(task['kind'], ('code', 'sv', 'shell'), key)
        self.assertEqual(self.course.state()['attempts'], 0)

    def test_every_step_and_lab_is_numbered_once_after_its_prerequisites(self):
        paired = set(path.CORE) - set(path.units())
        self.assertEqual(set(THEORY), paired)
        self.assertEqual(len(paired), 94)
        expected = paired | {key for key, t in CATALOGUE.items() if t['origin'] in ('steps', 'build', 'lab')}
        lessons = [key for topic in path.CORE for key in path.lesson_ids()[topic]]
        self.assertCountEqual(lessons, expected)
        self.assertEqual(list(path.lesson_numbers().items()), list(zip(lessons, range(1, len(lessons)+1))))
        seen = set()
        for topic in path.CORE:
            ids = path.lesson_ids()[topic]
            if topic in paired:
                book = reading.article(self.course, topic)
                self.assertEqual(book['lessonTheory'], THEORY[topic])
                self.assertEqual(book['pairedCheck'], path.paired_id(topic))
                self.assertEqual([(r['id'], r['exercise']) for r in book['activities']],
                                 [(key, path.paired_id(key)) for key in ids])
                self.assertFalse(any(row['passed'] for row in book['activities']))
            for key in ids:
                task = CATALOGUE[path.paired_id(key) or key]
                self.assertTrue(set(task['requires']) <= seen, (key, task['requires']))
                if task.get('bridge'):
                    self.assertEqual(task['unit'], topic)
                    self.assertTrue(task['theory'], key)
                    self.assertNotEqual('before' in task, 'after' in task)
                    if 'before' in task:
                        self.assertLess(ids.index(key), ids.index(task['before']))
                    else:
                        self.assertGreater(ids.index(key), ids.index(task['after']))
                seen.update((key, task['id']))
            seen.add(topic)

    @patch('runner.assess', side_effect=lambda *args: dict(ok=True, results=[]))
    def test_every_recommendation_matches_the_exact_skill_and_editor(self, assess):
        # Drive real drafts and counted observations, stubbing only compilation and grading.
        with self.course.db() as db:
            for count, topic in enumerate(path.CORE):
                for key in path.lesson_ids()[topic]:
                    with self.subTest(topic=topic, lesson=key):
                        plan = path.summary(db, set())
                        self.assertEqual(plan['count'], count)
                        # The skill map fills its bubbles from these two lists.
                        self.assertEqual(plan['covered'], sorted(path.CORE[:count]))
                        self.assertLessEqual(set(plan['practised']), set(SKILLS))
                        focus = plan['next']
                        self.assertEqual(focus['id'], topic)
                        self.assertEqual(focus['number'], count+1)
                        paired = topic not in path.units()
                        task = CATALOGUE[path.paired_id(key) if paired else key]
                        self.assertIn(focus['skill'], SKILLS)
                        self.assertEqual(focus['skill'], task['skill'])
                        self.assertEqual(focus['lesson'], task['title'])
                        self.assertFalse({'source', 'hints', 'cases', 'solution', 'rows'} & focus.keys())
                        self.assertTrue(task['prompt'])
                        if paired:
                            self.assertEqual(path.paired_unit(key), topic)
                            self.assertEqual(focus['route'], 'lesson/'+key)
                            self.solve(task['id'], lesson=key)
                        else:
                            self.assertTrue(task['theory'])
                            self.assertEqual(focus['route'], 'steps/'+key)
                            self.solve(key, resume=True)
        self.assertEqual(assess.call_count, len(path.lesson_numbers()))
        final = self.course.programme()['path']
        self.assertEqual(final['count'], len(path.CORE))
        self.assertIsNone(final['next'])
        self.assertEqual(final['covered'], sorted(path.CORE))
        self.assertIn('C101.1', final['practised'])
        self.assertIn('L101.3', final['practised'])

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
        check('C102', 2, 'C102.5', 'steps/bridge-c102-marks')
        self.solve('bridge-c102-marks')
        check('C102', 2, 'C102.3', 'steps/build-c102')
        self.solve('build-c102')
        self.solve('step-k102-5')
        check('L101', 4, 'L101.3', 'lesson/L101')
        self.solve('two-words')
        check('H102', 5, CATALOGUE['pair-kind']['skill'], 'lesson/H102')
        self.solve('step-c123-5')
        check('H102', 5, CATALOGUE['pair-kind']['skill'], 'lesson/H102')
        self.solve('build-c123')
        check('H102', 5, CATALOGUE['pair-kind']['skill'], 'lesson/H102')
        self.solve('bridge-c123-stream')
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

    def test_saved_steps_survive_starter_changes_but_an_old_build_needs_reassessment(self):
        # Recreate the previous visible templates without relying on Git history.
        keys = {'step-c101-2', 'step-s108-3'}
        earlier = {t['id']: entry(t, 'steps') for t in guided.tasks() if t['id'] in keys}
        self.assertEqual(set(earlier), keys)
        for key, task in earlier.items():
            self.assertNotEqual(task['starter'], CATALOGUE[key]['starter'])
            with patch.dict(CATALOGUE, {key: task}):
                copy = studio.begin(self.course, dict(id=key))
            self.assertEqual(studio.begin(self.course, dict(id=key, resume=True)), copy)
            self.assertEqual(studio.view(self.course, copy['id'])['source'], task['starter'])

        key = 'build-c101'
        old = dict(CATALOGUE[key], version=CATALOGUE[key]['version']-1)
        with patch.dict(CATALOGUE, {key: old}), patch('runner.assess', return_value=dict(ok=True)):
            self.solve(key)
        self.assertNotIn(key, guided.outline(self.course)['progress'])
        self.assertEqual(self.course.programme()['path']['count'], 0)
        self.assertEqual(self.course.state()['attempts'], 1)

    def test_paired_progress_uses_only_verified_submissions_of_current_checks(self):
        topic = 'A115'
        key = path.paired_id(topic)
        current = CATALOGUE[key]
        with self.course.db() as db:
            def record(run, *, task=current, mode='practice', verified=True, ok=True):
                self.course.log(db, key, mode, False, 'synthetic', dict(ok=ok), 0,
                                task=task, run=run, verified=verified)
            record('stale', task=dict(current, version=current['version']-1))
            record('check', mode='trial')
            record('unverified', verified=False)
            record('failed', ok=False)
            self.assertNotIn(topic, path.lab_progress(db))
            record('current')
            passed = path.lab_progress(db)
            self.assertEqual(set(passed), {topic})
            self.assertNotIn(topic, path._complete(passed))
            self.assertEqual(path._entry(topic, passed)['route'], 'lesson/bridge-a115-capacity')
        rows = reading.article(self.course, topic)['activities']
        self.assertEqual([r['id'] for r in rows if r['passed']], [topic])

    def test_existing_build_resumes_at_new_integration_lab(self):
        with patch('runner.assess', side_effect=lambda *args: dict(ok=True, results=[])):
            self.solve('build-s111')
            with self.course.db() as db:
                passed = guided.progress(db)
                self.assertNotIn('S111', path._complete(passed))
                self.assertEqual(path._entry('S111', passed)['route'], 'steps/bridge-s111-testbench')
            self.solve('bridge-s111-testbench')
        self.assertEqual(self.course.programme()['path']['count'], 1)

    def test_only_required_checkpoints_and_followups_are_needed_for_coverage(self):
        # Experienced learners can go straight to a build or paired exercise.
        with patch('runner.assess', side_effect=lambda *args: dict(ok=True, results=[])):
            for topic in path.CORE:
                if topic in path.units():
                    lessons = path.units()[topic]['lessons']
                    anchor = next(l['id'] for l in lessons if l['stage']=='Build' or
                                  (topic.startswith('K') and l['project']))
                else:
                    anchor = topic
                ids = path.lesson_ids()[topic]
                for key in ids[ids.index(anchor):]:
                    self.solve(path.paired_id(key) or key)
        plan = self.course.programme()['path']
        self.assertEqual(plan['count'], len(path.CORE))
        self.assertIsNone(plan['next'])
