"""The late builds share public pins with the projects and have different behavior."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from catalogue import entry
import evidence
import guided
from guided import builds, sv_build_late
import hdl_runner
from runner import assess
import studio
from training import CATALOGUE, Course


OLD = {t['unit']: entry(t, 'build') for t in builds.tasks(CATALOGUE)
       if 'S107' <= t['unit'] <= 'S111'}


def task(n):
    return CATALOGUE[f'build-s{n}']


class BuildContracts(unittest.TestCase):
    def test_versioned_replacements_keep_ports_and_identity(self):
        self.assertEqual(len(OLD), 5)
        for unit, prior in OLD.items():
            with self.subTest(unit=unit):
                build = CATALOGUE[prior['id']]
                self.assertEqual(sv_build_late.strengthen(prior), build)
                self.assertEqual((prior['version'], build['version']), (1, 2))
                for key in ('id', 'unit', 'skill', 'type', 'kind', 'requires', 'origin',
                            'privateChecks', 'starter', 'inputs', 'outputs', 'hold', 'seq'):
                    self.assertEqual(prior[key], build[key])
                self.assertFalse(build['guided'])
                for key in ('rows', 'solution', 'prompt', 'hints'):
                    self.assertNotEqual(prior[key], build[key])
                delayed = CATALOGUE['changed-'+unit.lower()]
                self.assertEqual(delayed['transferFrom'], build['id'])
                self.assertNotEqual(delayed['solution'], build['solution'])
                hdl_runner.validate(build['inputs'], build['outputs'], build['seq'], build['rows'])
        self.assertEqual(task(107)['parameterChecks'], OLD['S107']['parameterChecks'])
        self.assertEqual([c['width'] for c in task(107)['parameterChecks']], [1, 3, 5, 6, 9, 17])

    def test_original_programs_and_all_xor_register_pairs(self):
        rows = task(109)['rows']
        old = OLD['S109']['rows']
        start = rows.index(old[0])
        self.assertEqual(rows[start:start+len(old)], old)
        pairs = {(word >> 9 & 7, word >> 6 & 7) for rst, word, pc, *_ in rows
                 if word >> 12 == 6 and not rst and pc == 6}
        self.assertEqual(len(pairs), 64)

    def test_bypass_order_and_verdict_recovery(self):
        fifo = task(108)['rows']
        self.assertEqual(fifo[1], (0, 1, 1, 42, 0, 0, 1, 1, 42))
        self.assertEqual(fifo[5], (0, 1, 1, 30, 2, 20, 1, 1, 10))
        self.assertEqual(fifo[6][-1], 20)
        for trial in range(8):
            first = trial*13 + 9
            rows = task(111)['rows'][first:first+3]
            self.assertEqual([r[-3:] for r in rows], [(0, 255, 1), (1, 255 ^ (1 << trial), 0),
                                                     (1, 255, 1)])


@unittest.skipUnless(hdl_runner.available(), 'Icarus Verilog and Bubblewrap required')
class BuildSimulations(unittest.TestCase):
    def mismatch(self, build, source):
        report = assess(build, source)
        self.assertFalse(report['error'], report)
        self.assertFalse(report['ok'])
        self.assertFalse(report['results'][-1]['ok'])
        return report

    def test_projects_still_compile_but_fail_behavior(self):
        for unit, old in OLD.items():
            with self.subTest(unit=unit):
                build = CATALOGUE[old['id']]
                self.mismatch(build, build['starter'])
                original = CATALOGUE[build['requires'][0]]['solution']
                self.assertEqual(original, old['solution'])
                self.mismatch(build, original)
                good = assess(build, build['solution'])
                self.assertTrue(good['ok'], good)
                self.assertEqual(good['passed'], len(build['rows']))

    def test_cascade_checks_component_even_when_top_level_is_right(self):
        build = task(107)
        helper, dut = build['solution'].split('module dut')
        raw = 'module dut' + dut.split(');', 1)[0] + """);
            assign {cb, yb, ya} = {1'b0, b, a} + 1'b1;
            assign ca = &a;
        endmodule"""
        self.assertIn('increment', assess(build, raw)['error'])
        self.assertTrue(assess(build, helper + raw)['ok'])
        wrong = helper.replace("{1'b0, x}", "{W == 17, x}")
        failed = self.mismatch(build, wrong + raw)
        self.assertIn('.W(17)', failed['results'][-1]['label'])

    def test_plausible_incomplete_adaptations(self):
        for n, old, wrong in [
            (107, 'ca && high_carry', 'high_carry'),
            (108, 'count == 0 && take && offer', 'take && offer'),
            (108, '(count < 2 || pop)', '(count < 2)'),
            (109, 'regs[d] ^ regs[s]', 'regs[d] + regs[s]'),
            (109, 'regs[d] ^ regs[s]', 'regs[d] ^ imm'),
            (109, 'if (d != 0)', 'if (d != 0 || op == 6)'),
            (109, 'regs[d] <= regs[d] ^ regs[s]', 'regs[s] <= regs[d] ^ regs[s]'),
            (110, 'cancel && (stall || !valid)', 'cancel && stall'),
            (110, 'cancel && (stall || !valid)', 'cancel && (stall || !valid || d == 0)'),
            (110, 'pending && pd == s', "1'b0"),
            (110, 'if (pending) regs', 'if (pending && !kill) regs'),
            (111, 'seen[index] <= reply == expected', 'seen[index] <= seen[index] || reply == expected'),
            (111, 'seen[index]', 'seen[{prior, taken}]'),
            (111, 'if (reply != expected) failed <= 1', 'failed <= reply != expected'),
        ]:
            with self.subTest(build=n, wrong=wrong):
                build = task(n)
                self.assertIn(old, build['solution'])
                self.mismatch(build, build['solution'].replace(old, wrong))

    def test_saved_v1_copy_can_finish_without_unlocking_v2_transfer(self):
        old = OLD['S111']
        key = old['id']
        with TemporaryDirectory() as home:
            profile = Course(Path(home))
            guided.index()
            with patch.dict(CATALOGUE, {key: old}):
                num = studio.begin(profile, dict(id=key))['id']
            saved = studio.update(profile, dict(op='save', draft=num, revision=0, source=old['solution']))
            done = studio.update(profile, dict(op='submit', draft=num, **saved))
            self.assertTrue(done['done'])
            self.assertEqual(done['version'], 1)
            with profile.db() as db:
                self.assertNotIn(key, guided.progress(db))
                self.assertNotIn('changed-s111', evidence.transfer_dates(db, CATALOGUE))
            fresh = studio.begin(profile, dict(id=key, resume=True))['id']
            self.assertNotEqual(num, fresh)
            self.assertEqual(studio.view(profile, fresh)['version'], 2)
            self.assertEqual(studio.view(profile, num)['source'], old['solution'])
