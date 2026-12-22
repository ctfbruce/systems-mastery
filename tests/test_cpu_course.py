"""Profile isolation, real manifest routing and validity of CPU grade records."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import cpu_course as cpu
from training import Course, Conflict, Problem


@unittest.skipIf(cpu.materials.tomllib is None, 'The CPU course requires Python 3.11')
class CPUWorkspace(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(prefix='mastery-test-cpu-')
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.course = Course(self.base/'home')
        self.root = self.base/'repo'
        self.first = self.root/'course/01_logic/level_001'
        second = self.first.parent/'level_002'
        for i, folder in enumerate([self.first, second], 1):
            folder.mkdir(parents=True)
            (folder/'level.toml').write_text(f'''
title = "Gates {i}"
deps = {[1] if i > 1 else []}
full_cases = ["long"]
cases = {{check = "Check a gate", long = "Integration"}}
''')
            (folder/f'{i:03}_code.sv').write_text(f'original {i}')
            (folder/f'{i:03}_test.sv').write_text('test bench')
            (folder/f'{i:03}_theory.md').write_text(f'python3 grader.py {i} --case check')
        with (second/'level.toml').open('a') as fp:
            fp.write('''
[[parts]]
slug = "carry"
title = "Carry bit"
code = "carry_code.sv"
test = "carry_test.sv"
cases = ["zero"]
''')
        (second/'carry_code.sv').write_text('part')
        (second/'carry_test.sv').write_text('test the part')
        (self.root/'course/levels.toml').write_text('[topics]\n01_logic=[1,2]\n')
        for mock in (patch.dict(os.environ, MASTERY_CPU_COURSE=str(self.root)),
                     patch.object(cpu.materials, 'theory', return_value={'text': 'theory'})):
            mock.start()
            self.addCleanup(mock.stop)
        run = patch.object(cpu.cpu_runner, 'run', return_value={'status': 'passed', 'log': 'PASS  check'})
        self.run_grade = run.start()
        self.addCleanup(run.stop)

    def file(self, key):
        return cpu.open_file(self.course, key)

    def update(self, key, text):
        return cpu.change(self.course, dict(id=key, revision=self.file(key)['revision'], op='save', source=text))

    def grade(self, key, **args):
        return cpu.change(self.course, dict(id=key, revision=self.file(key)['revision'], op='grade', **args))

    def passed(self):
        return set(cpu.index(self.course)['passed'])

    def test_read_course_without_editing_it(self):
        document = self.file('1')
        self.assertEqual(document['source'], 'original 1')
        self.assertEqual(cpu.inspect_file('1')['test'], 'test bench')
        self.update('1', 'working draft')
        self.assertEqual(self.file('1')['source'], 'working draft')
        self.assertEqual(cpu.inspect_file('1')['source'], 'original 1')
        self.assertEqual((self.first/'001_code.sv').read_text(), 'original 1')
        self.assertEqual(cpu.open_file(Course(self.base/'other'), '1')['source'], 'original 1')
        for op in ('save', 'grade'):
            with self.assertRaises(Conflict):
                cpu.change(self.course, dict(id='1', revision=document['revision'], op=op, source='stale'))
        self.run_grade.assert_not_called()

    def test_check_case_part_level_and_prerequisites(self):
        self.assertEqual(cpu.index(self.course)['resume'], '1')
        self.update('1', 'my gate')
        self.update('2.carry', 'my carry')
        self.grade('2.carry', case='zero')
        root, target, case, reference, sources = self.run_grade.call_args.args
        self.assertEqual((root, target, case, reference), (self.root, '2.carry', 'zero', False))
        self.assertEqual(sources['course/01_logic/level_001/001_code.sv'], 'my gate')
        self.assertEqual(sources['course/01_logic/level_002/carry_code.sv'], 'my carry')
        self.grade('2', reference=True)
        self.assertFalse(self.passed())
        self.grade('1')
        self.grade('2.carry')
        self.assertEqual(self.passed(), {'1', '2.carry'})
        self.grade('2.carry', whole=True)
        self.assertEqual(self.run_grade.call_args.args[1], '2')
        self.assertEqual(self.passed(), {'1', '2.carry', '2'})
        self.update('2.carry', 'new')
        self.assertEqual(self.passed(), {'1'})
        self.assertFalse(self.file('2')['history'][0]['current'])
        self.update('2.carry', 'my carry')
        self.assertIn('2', self.passed())
        self.update('1', 'changed after check')
        self.assertNotIn('2', self.passed())
        self.assertEqual(self.file('2')['history'][0]['log'], 'PASS  check')

    def test_edited_during_check_and_blocked_are_not_passes(self):
        def competing_tab(*args):
            self.update('1', 'changed')
            return dict(status='passed', log='pass from earlier revision')

        self.run_grade.side_effect = competing_tab
        self.assertFalse(self.grade('1')['current'])
        self.assertFalse(self.passed())
        self.run_grade.side_effect = None
        self.run_grade.return_value = dict(status='blocked', log='tool missing')
        self.assertEqual(self.grade('1')['status'], 'blocked')
        self.assertFalse(self.passed())

    def test_reject_long_jobs_and_arbitrary_files(self):
        for key in ('01', '../1', '1.a', '--all', '2.carry/../../grader.py', '1;ls', 1):
            with self.assertRaises(Problem):
                self.file(key)
        for args in ({'case': 'long'}, {'case': '--full'}, {'case': 'zero'},
                     {'reference': 1}, {'whole': True, 'case': 'check'}):
            with self.assertRaises(Problem):
                self.grade('1', **args)
        for src in ('\x00', 'x'*(cpu.MAX_FILE+1), {}):
            with self.assertRaises(Problem):
                self.update('1', src)
        self.run_grade.assert_not_called()

    def test_missing_optional_checkout(self):
        with patch.dict(os.environ, MASTERY_CPU_COURSE=str(self.base/'missing')):
            self.assertFalse(cpu.index(self.course)['available'])
        self.assertTrue(cpu.index(self.course)['available'])

    def test_resume_latest_draft_even_after_a_level_pass(self):
        self.grade('1')
        self.update('2', 'later draft')
        self.assertEqual(cpu.index(self.course)['resume'], '2')
        self.grade('2.carry', case='zero')
        self.assertEqual(cpu.index(self.course)['resume'], '2.carry')
