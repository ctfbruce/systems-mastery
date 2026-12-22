"""The optional CPU course is data. These tests need no checkout, board or simulator."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import cpu_materials as cm
from training import Problem


MANIFEST = """
title = "Counter"
deps = []
engine = "verilator"
full_cases = ["soak"]
cases = { count = "Start at zero", soak = "Run longer" }

[[parts]]
slug = "enable"
title = "Check enable"
code = "parts/enable_code.sv"
test = "parts/enable_test.sv"
cases = ["low", "high"]

[[parts]]
slug = "reset"
title = "Try reset"
engine = "iverilog"
code = "reset/code.sv"
theory = "reset/theory.md"
driver = "reset/grade.py"
depends = ["enable"]
cases = { cold = "Try power-up" }
"""


@unittest.skipIf(cm.tomllib is None, 'CPU course needs Python 3.11+')
class MaterialsTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.folder = self.base / 'course/01_logic/level_001'
        (self.folder / 'parts').mkdir(parents=True)
        (self.folder / 'reset').mkdir()
        (self.base / 'course/levels.toml').write_text('[topics]\n01_logic = [1,1]\n')
        (self.base / 'course/theory.pdf').write_bytes(b'book')
        self.manifest = self.folder / 'level.toml'
        self.manifest.write_text(MANIFEST)
        self.lesson = '# Count\npython3 grader.py 1.enable --case high\n<!-- page -->\ngrader.py 1 --case count'
        (self.folder / '001_theory.md').write_text(self.lesson)
        (self.folder / 'reset/theory.md').write_text('# Reset')
        for name in ('001_code.sv', '001_test.sv', '001_theory.pdf', 'parts/enable_code.sv',
                     'parts/enable_test.sv', 'reset/grade.py', 'reset/code.sv', 'reset/theory.pdf'):
            (self.folder / name).touch()

    def test_parts_order_first_case_driver_and_sheet_mapping(self):
        with patch.dict(os.environ, MASTERY_CPU_COURSE=str(self.base)):
            self.assertEqual(cm.root(), self.base)
        level, = cm.catalog(self.base)
        self.assertEqual(level['group'], 'Digital logic')
        self.assertEqual(level['first'], dict(target='1.enable', case='high'))
        primary, enable, reset = level['files']
        self.assertEqual(primary['path'], 'course/01_logic/level_001/001_code.sv')
        self.assertEqual(primary['test'], 'course/01_logic/level_001/001_test.sv')
        self.assertEqual(primary['cases'][1], dict(id='soak', full=True, hint='Run longer'))
        self.assertEqual(enable['engine'], 'verilator')
        self.assertEqual(reset['engine'], 'iverilog')
        self.assertEqual(reset['test'], 'course/01_logic/level_001/reset/grade.py')
        self.assertEqual(reset['depends'], ['1.enable'])
        self.assertEqual(enable['pdf'], '1')
        self.assertEqual(reset['pdf'], '1.reset')
        self.assertEqual(cm.pdf(self.base, '1.enable'), self.folder / '001_theory.pdf')
        self.assertEqual(cm.pdf(self.base, '1.reset'), self.folder / 'reset/theory.pdf')
        self.assertEqual(cm.pdf(self.base, 'book'), self.base / 'course/theory.pdf')

    def test_missing_course_and_old_python_do_not_break_site(self):
        with self.assertRaisesRegex(Problem, 'MASTERY_CPU_COURSE'):
            cm.catalog(self.base / 'absent')
        with patch.object(cm, 'tomllib', None), self.assertRaisesRegex(Problem, '3.11'):
            cm.catalog(self.base)
        (self.folder / '001_test.sv').unlink()
        self.assertIsNone(cm.catalog(self.base)[0]['files'][0]['test'])

    def test_reject_unknown_targets_and_redirected_materials(self):
        for target in ('', '01', '1.unknown', '2', '../book', '1/reset', '1.reset.pdf', None, 1):
            with self.subTest(target=target), self.assertRaises(Problem):
                cm.pdf(self.base, target)
        for name in ('001_theory.md', 'parts/enable_code.sv', '001_theory.pdf', 'reset/grade.py'):
            path = self.folder / name
            data = path.read_bytes()
            path.unlink()
            path.symlink_to(self.base / 'course/theory.pdf')
            with self.subTest(name=name), self.assertRaises(Problem):
                cm.pdf(self.base, '1')
            path.unlink()
            path.write_bytes(data)

    def test_manifests_cannot_expose_other_files_or_pick_bad_openers(self):
        for bad in ('[[', MANIFEST.replace('reset/code.sv', '../code.sv'),
                    MANIFEST.replace('reset/grade.py', 'reset/solution.py'),
                    MANIFEST.replace('parts/enable_code.sv', '/tmp/code.sv'),
                    MANIFEST.replace('low", "high', 'low", "other'),
                    MANIFEST.replace('depends = ["enable"]', 'depends = ["reset"]'),
                    MANIFEST.replace('deps = []', 'deps = [1]')):
            self.manifest.write_text(bad)
            with self.subTest(manifest=bad[:32]), self.assertRaises(Problem):
                cm.catalog(self.base)
        self.manifest.write_text(MANIFEST)
        (self.folder / '001_theory.md').write_text('grader.py 1 --case soak')
        with self.assertRaises(Problem):
            cm.catalog(self.base)

    def test_original_text_survives_missing_renderer_and_missing_pdf(self):
        with patch.object(cm.os, 'access', return_value=False):
            data = cm.theory(self.base, '1.enable')
            self.assertEqual((data['pages'], data['text']), (0, self.lesson))
            self.assertIn('poppler-utils', data['error'])
            self.assertEqual(cm.theory(self.base, '1.reset')['text'], '# Reset')
            self.assertEqual(cm.theory(self.base, 'book')['text'], self.lesson + '\n\n# Reset')
        (self.folder / '001_theory.pdf').unlink()
        self.assertEqual(cm.theory(self.base, '1')['text'], self.lesson)
        with self.assertRaises(Problem):
            cm.pdf(self.base, '1')

    def _example_level(self, group, number):
        folder = self.base/'course'/group/f'level_{number:03}'
        folder.mkdir(parents=True)
        (self.base/'course/levels.toml').write_text(f'[topics]\n{group} = [{number},{number}]\n')
        (folder/'level.toml').write_text('title="Example"\ndeps=[]\ncases={start="Begin"}\n'
                                         'sources=["rtl/private.sv", "rtl/test.py"]\n')
        (folder/f'{number:03}_theory.md').write_text(f'grader.py {number} --case start')
        (folder/f'{number:03}_code.sv').touch()
        return folder

    def test_pipeline_packages_and_only_the_helper_ports_are_visible(self):
        folder = self._example_level('02_core', 14)
        teaching = self.base/'reference/rtl/teaching'
        teaching.mkdir(parents=True)
        (teaching/'rv64i_pipeline_pkg.sv').write_text('package records; endpackage')
        ports = 'module rv64i_hazard #(parameter W=1)(input logic [W-1:0] a, output logic b);'
        (teaching/'rv64i_hazard.sv').write_text('// comment\n'+ports+'\nassign b = a;\nendmodule')
        (teaching/'rv64i_forward.sv').write_text('module unrelated(input a); endmodule')
        (teaching.parent/'private.sv').write_text('private')
        (folder/'014_solution.sv').write_text('private')
        items = cm.theory(self.base, '14')['companions']
        self.assertEqual([f['text'] for f in items], ['package records; endpackage', ports])
        self.assertEqual(items[1]['label'], 'Ports only')
        self.assertNotIn('companions', cm.catalog(self.base)[0])

    def test_part_shares_only_approved_level_materials(self):
        folder = self._example_level('04_backend', 40)
        with (folder/'level.toml').open('a') as fp:
            fp.write('[[parts]]\nslug="issue"\ntitle="Issue"\ncode="issue/code.sv"\n'
                     'theory="issue/theory.md"\ncases=["one"]\n')
        (folder/'issue').mkdir()
        for name in ('issue/code.sv', 'issue/theory.md', 'issue/theory.pdf'):
            (folder/name).touch()
        (folder/'README.md').write_text('Build in stages')
        (folder/'course_lsq_link.sv').write_text('interface link; endinterface')
        (folder/'checkpoints.sv').write_text('private test')
        (folder/'issue/solution.sv').write_text('private')
        (folder/'hybrid_adapter.sv').symlink_to(folder/'issue/solution.sv')
        (folder/'issue/README.md').write_text('private')
        with patch.object(cm.os, 'access', return_value=False):
            items = cm.theory(self.base, '40.issue')['companions']
            self.assertEqual(items, cm.theory(self.base, '40')['companions'])
            self.assertEqual([f['text'] for f in items], ['Build in stages', 'interface link; endinterface'])
            (folder/'course_lsq_link.sv').write_text('A' * 65537)
            self.assertEqual(len(cm.theory(self.base, '40')['companions']), 1)
            with self.assertRaises(Problem):
                cm.theory(self.base, '40.issue/solution.sv')

    def test_bounded_single_page_render_cache_and_bounds(self):
        png = b'\x89PNG\r\n\x1a\nsample'
        with patch.object(cm, '_tool', side_effect=[b'Pages: 2\n', png]) as run:
            for n in (0, -1, True, 1.5, '2', 3):
                with self.subTest(n=n), self.assertRaises(Problem):
                    cm.page(self.base, '1', n)
            self.assertEqual(cm.page(self.base, '1', 2), png)
            self.assertEqual(cm.page(self.base, '1.enable', 2), png)
            self.assertEqual(run.call_count, 2)
            args = run.call_args.args[0]
            self.assertEqual(args[0], '/usr/bin/pdftoppm')
            self.assertIn('-singlefile', args)
            self.assertEqual([args[args.index(flag) + 1] for flag in ('-f', '-l')], ['2', '2'])
        # Replacing a sheet in place must invalidate both old metadata and old pixels.
        (self.folder / '001_theory.pdf').write_bytes(b'new version')
        with patch.object(cm.subprocess, 'run', side_effect=subprocess.TimeoutExpired('pdfinfo', 10)):
            with self.assertRaises(Problem):
                cm.page(self.base, '1', 2)
