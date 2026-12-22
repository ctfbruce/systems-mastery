"""Quick-check isolation using a tiny stand-in checkout, never learner files."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import cpu_runner as cpu


GATE = 'course/01_logic/level_001/001_code.sv'
PART = 'course/03_platform/level_025/registers/code.sv'
FIXTURE = r'''
from pathlib import Path
import os
import subprocess
import sys
import time

assert sys.dont_write_bytecode and 'LEARNER_SECRET' not in os.environ
assert Path('reference/course').resolve() == Path('course').resolve()
for hidden in ('/home', '/proc', '.git', 'course/.env', 'course/link.py',
               'reference/build/previous', 'reference/scripts/credentials.json',
               'reference/scripts/__pycache__', 'reference/rtl/.private'):
    assert not Path(hidden).exists(), hidden
for readonly in ('grader.py', 'reference/rtl/helper.sv', 'course/01_logic/level_001/001_code.sv'):
    try:
        os.close(os.open(readonly, os.O_WRONLY))
    except OSError:
        continue
    raise AssertionError('writable ' + readonly)
scratch = Path('reference/build')
(scratch / 'scratch').write_text('disposable')
gate = Path('reference/course/01_logic/level_001/001_code.sv').read_text()
part = Path('course/03_platform/level_025/registers/code.sv').read_text()
print('args', *sys.argv[1:])
print('files', gate, part)
if 'wait' in sys.argv:
    time.sleep(5)
if 'busy' in sys.argv:
    print('Resource guard deferred the job.')
    raise SystemExit(75)
if 'native' in sys.argv:
    subprocess.run(['cc', '-x', 'c', '-', '-o', scratch/'tiny'],
                   input=b'int main(void) {return 0;}', check=True)
    subprocess.run([scratch/'tiny'], check=True)
if gate == 'starter':
    print('FAIL inversion\nHint: Tie both inputs together.')
    raise SystemExit(1)
print('  1/1 cases passed.')
'''


class CpuRunnerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='isolated course ')
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        local = patch.object(cpu, '_LOCAL', self.root/'no-user-tools')
        local.start()
        self.addCleanup(local.stop)
        for name, text in {
            'grader.py': FIXTURE, GATE: 'starter', PART: 'original',
            'reference/rtl/helper.sv': 'helper', 'reference/course': 'zip placeholder',
            'reference/build/previous': 'old log', 'reference/scripts/credentials.json': 'private',
            'reference/scripts/__pycache__/old.py': 'private', '.git/config': 'private',
            'course/.env': 'private', 'reference/rtl/.private': 'private'
        }.items():
            path = self.root/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        (self.root/'course/link.py').symlink_to(self.root/'course/.env')

    def test_original_grader_failure_and_no_host_changes(self):
        with patch.dict(os.environ, LEARNER_SECRET='hidden'):
            r = cpu.run(self.root, '1', 'inversion', False, {})
        self.assertEqual(r['status'], 'failed', r)
        self.assertIn('args 1 --case inversion', r['log'])
        self.assertIn('Hint: Tie both inputs together.', r['log'])
        self.assertFalse((self.root/'reference/build/scratch').exists())
        self.assertEqual((self.root/'reference/build/previous').read_text(), 'old log')

    def test_part_and_prerequisites_share_the_snapshot(self):
        r = cpu.run(self.root, '25.registers', 'csr-layout', True, {GATE: 'gate', PART: 'registers'})
        self.assertEqual(r['status'], 'passed', r)
        self.assertIn('args 25.registers --case csr-layout --reference-deps', r['log'])
        self.assertIn('files gate registers', r['log'])
        self.assertEqual((self.root/GATE).read_text(), 'starter')
        self.assertEqual((self.root/PART).read_text(), 'original')

    def test_separate_whole_level_invocations_have_private_overlays(self):
        def check(value):
            return cpu.run(self.root, '001', None, False, {GATE: value})
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(check, ['first', 'second']))
        for r, which in zip(results, ['first', 'second']):
            self.assertEqual(r['status'], 'passed', r)
            self.assertIn('args 001\nfiles '+which+' original', r['log'])

    def test_reject_unapproved_options_and_file_overlays_before_execution(self):
        with patch.object(cpu.grader, '_run') as run:
            for target, case in (('--all', None), ('1 --full', None), ('1', '--solution'),
                                 ('1.foo/bar', None), ('1', 'x --wave'), ('--setup', None)):
                self.assertEqual(cpu.run(self.root, target, case, False, {})['status'], 'blocked')
            for name in ('grader.py', 'course/../grader.py', '/tmp/1_code.sv',
                         GATE.replace('_code', '_test'), GATE.replace('_code', '_solution'),
                         GATE.replace('001_code.sv', '../001_code.sv'), GATE+'x'):
                self.assertEqual(cpu.run(self.root, '1', None, False, {name: ''})['status'], 'blocked')
            for data in ('\0', 'x'*131073, None):
                self.assertEqual(cpu.run(self.root, '1', None, False, {GATE: data})['status'], 'blocked')
            (self.root/GATE).unlink()
            (self.root/GATE).symlink_to(self.root/PART)
            self.assertEqual(cpu.run(self.root, '1', None, False, {GATE: 'abc'})['status'], 'blocked')
            run.assert_not_called()

    def test_timeout_guard_and_missing_isolation_do_not_count_as_attempts(self):
        result = cpu.run(self.root, '1', 'busy', False, {})
        self.assertEqual(result['status'], 'blocked')
        self.assertIn('Resource guard', result['log'])
        with patch.object(cpu, '_WALL', .15):
            r = cpu.run(self.root, '1', 'wait', False, {})
            self.assertEqual(r['status'], 'blocked')
            self.assertIn('exceeded', r['log'])
        with patch.object(cpu.isolation, 'base', return_value=['/absent/bwrap']):
            r = cpu.run(self.root, '1', None, False, {GATE: 'working'})
            self.assertEqual(r['status'], 'blocked')
            self.assertIn('Bubblewrap', r['log'])

    def test_host_c_fixture_executes_inside_the_private_build(self):
        if not cpu.tools(self.root)['GCC']:
            self.skipTest('No GCC')
        r = cpu.run(self.root, '1', 'native', False, {GATE: 'working'})
        self.assertEqual(r['status'], 'passed', r)
        self.assertFalse((self.root/'reference/build/tiny').exists())

    def test_offline_requirements_are_distinct_from_wrong_answers(self):
        for message in [
            "FAIL assemble: [Errno 2] No such file or directory: 'riscv64-unknown-elf-as'",
            "FAIL linux_pid1: Command '['git', '-C', '/cpu/reference', 'rev-parse']' returned non-zero",
            "FAIL measurement: Command '['git', 'fetch', 'https://example.invalid']' returned non-zero",
            "FAIL dual-retirement: Command '['python3', '/cpu/reference/scripts/run_heavy.py']' returned 1",
            'Spike not found', 'build the Linux assets', 'Keystone missing', 'std::bad_alloc'
        ]:
            with self.subTest(message=message), patch.object(
                    cpu.grader, '_run', return_value=(1, message.encode(), b'')):
                r = cpu.run(self.root, '1', 'busy', False, {})
                self.assertEqual(r['status'], 'blocked', r)
                self.assertIn(message, r['log'])
        for message in ['missing verifier labels', 'FAIL assemble: add an instruction after _start',
                        "Command '['riscv64-unknown-elf-as', 'code.S']' returned non-zero exit status 1."]:
            self.assertFalse(cpu._resource_issue(message))


if __name__ == '__main__':
    unittest.main()
