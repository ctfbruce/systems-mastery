"""Regression tests for order, graded checkpoints, optional CPU work and private drafts."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import guided
import progression as path
import studio
from catalogue import TOPICS
from training import CATALOGUE, Course


class CourseTree(unittest.TestCase):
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
        tree = path.tree(self.course)
        self.assertFalse(tree['cpu'])
        self.assertFalse(tree['nodes']['P040']['available'])
        self.assertEqual(tree['nodes']['P040']['route'], 'cpu')
        self.assertEqual(tree['nodes']['L101']['check'], 'two-words')
        for k, node in tree['nodes'].items():
            self.assertFalse({'solution','hints','source','cases','rows'} & node.keys())
            if k in path.CORE:
                task = CATALOGUE[node.get('project') or node['check']]
                self.assertFalse(task.get('transferFrom'))
                self.assertIn(task['kind'], ('code', 'sv', 'shell'))
        self.assertEqual(self.course.state()['attempts'], 0)

    def test_progress_matches_today_and_kernel_models_do_not_pass_linux(self):
        def check(key, count):
            tree = path.tree(self.course)
            plan = self.course.programme()['path']
            self.assertEqual(tree['next'], key)
            self.assertEqual(plan['next']['id'], key)
            self.assertEqual(plan['count'], count)
            self.assertEqual(plan['next']['route'], tree['nodes'][key]['route'])
            return tree['nodes']
        check('C101', 0)
        self.solve('step-c101-1')
        self.assertEqual(check('C101', 0)['C101']['route'], 'steps/step-c101-2')
        self.solve('step-c101-6')
        self.assertFalse(check('K101', 1)['C101']['checked'])
        self.solve('step-k101-5')
        self.assertFalse(check('C102', 2)['L105']['done'])
        self.solve('step-c102-6')
        self.solve('step-k102-5')
        self.assertEqual(check('L101', 4)['L101']['route'], 'discover/L101')
        self.solve('two-words')
        self.assertTrue(check('H102', 5)['L101']['checked'])
        self.solve('step-c123-5')
        self.assertTrue(check('H102', 6)['C123']['done'])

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

    def test_cpu_part_and_level_do_not_advance_core(self):
        self.cpu.return_value = dict(available=True, levels=[dict(
            id='40', title='Requests', first=dict(target='40.slots'))], passed=['40.slots'])
        tree = path.tree(self.course)
        self.assertFalse(tree['nodes']['P040']['done'])
        self.assertEqual(tree['nodes']['P040']['route'], 'cpu/40.slots')
        self.cpu.return_value['passed'].append('40')
        tree = path.tree(self.course)
        self.assertTrue(tree['nodes']['P040']['done'])
        self.assertEqual(tree['next'], 'C101')

    def test_every_primary_project_or_check_can_advance_the_tree(self):
        tree = path.tree(self.course)
        # A kernel model advances only from the model's saved project draft.
        for k in path.CORE:
            if k.startswith('K'):
                self.solve(tree['nodes'][k]['project'])
        with self.course.db() as db:
            for k in path.CORE:
                if k.startswith('K'):
                    continue
                node = tree['nodes'][k]
                key = node.get('project') or node['check']
                self.course.log(db, key, 'practice', False, 'synthetic', dict(ok=True), 0,
                                task=CATALOGUE[key], run='path:'+key)
        end = path.tree(self.course)
        self.assertIsNone(end['next'], [k for k in path.CORE if not end['nodes'][k]['done']])
        self.assertIsNone(self.course.programme()['path']['next'])
