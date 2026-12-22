"""Run the S107/S109 projects against real circuits and former shortcuts."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import guided
import hdl_runner
from runner import assess
import studio
from training import CATALOGUE, Course


PAIR = CATALOGUE['step-s107-6']
CPU = CATALOGUE['step-s109-6']
FIXED = """module dut(input [2:0] a, input [5:0] b,
                    output [2:0] ya, output ca, output [5:0] yb, output cb);
    assign {ca,ya} = {1'b0,a} + 4'd1;
    assign {cb,yb} = {1'b0,b} + 7'd1;
endmodule"""
COUNTDOWN = """module dut(input logic clk, rst, input logic [4:0] limit,
        output logic [15:0] pc, output logic [31:0] counter, total, output logic halted);
    always_ff @(posedge clk) begin
        if (rst) begin
            pc <= 0; counter <= 0; total <= 0; halted <= 0;
        end else case (pc)
            0: begin counter <= limit; pc <= 2; end
            2: begin total <= total + counter; pc <= 4; end
            4: begin counter <= counter - 1; pc <= 6; end
            6: pc <= counter == 0 ? 8 : 2;
            8: halted <= 1;
        endcase
    end
endmodule"""


class ProjectChecks(unittest.TestCase):
    def test_parameter_check_metadata_must_be_valid(self):
        example = PAIR['parameterChecks'][0]
        for change in (dict(module='bad.name'), dict(width='1'), dict(width=0), dict(rows=[])):
            with self.subTest(change=change):
                task = dict(PAIR, parameterChecks=[dict(example, **change)])
                result = assess(task, FIXED)
                self.assertTrue(result['unavailable'])
                self.assertFalse(result['ok'])

    def test_limit_extra_compilations(self):
        task = dict(PAIR, parameterChecks=PAIR['parameterChecks'] + PAIR['parameterChecks'][:1])
        self.assertEqual(len(task['parameterChecks']), 7)
        self.assertTrue(assess(task, FIXED)['unavailable'])

    def test_programs_start_the_same_and_then_diverge(self):
        rows = CPU['rows']
        second = next(i for i, row in enumerate(rows[1:], 1) if row[0])
        self.assertEqual(rows[:2], rows[second:second+2])
        self.assertEqual(tuple(rows[2]), (0, 0x1440, 4, 3, 3, 0))
        self.assertEqual(tuple(rows[second+2]), (0, 0x0460, 4, 3, 2**32-29, 0))
        self.assertEqual(tuple(rows[second-3]), (0, 0x5000, 8, 0, 6, 1))


@unittest.skipUnless(hdl_runner.available(), 'Install Icarus and Bubblewrap to run circuits')
class ProjectSimulations(unittest.TestCase):
    def test_both_solutions_and_starters(self):
        for task, version in ((PAIR, 3), (CPU, 2)):
            with self.subTest(task=task['id']):
                self.assertEqual(task['version'], version)
                wrong = assess(task, task['starter'])
                self.assertFalse(wrong['ok'])
                self.assertFalse(wrong['error'])
                right = assess(task, task['solution'])
                self.assertTrue(right['ok'], right)

    def test_original_pair_still_runs_in_its_own_draft(self):
        old = dict(PAIR, version=1)
        del old['parameterChecks']
        with TemporaryDirectory() as home:
            course = Course(Path(home))
            with patch.dict(CATALOGUE, {old['id']: old}):
                first = studio.begin(course, dict(id=old['id']))['id']
            saved = studio.update(course, dict(op='save', draft=first, revision=0, source=FIXED))
            result = studio.update(course, dict(op='submit', draft=first, **saved))
            self.assertEqual(result['version'], 1)
            self.assertTrue(result['done'])
            self.assertNotIn(old['id'], guided.outline(course)['progress'])
            second = studio.begin(course, dict(id=old['id'], resume=True))['id']
            self.assertEqual(studio.view(course, second)['version'], 3)
            self.assertEqual(studio.view(course, first)['source'], FIXED)

    def test_two_fixed_sums_still_work_in_try_signals_but_need_a_helper(self):
        self.assertEqual(assess(PAIR, FIXED, '7 7')['output'], 'ya=0  ca=1  yb=8  cb=0')
        result = assess(PAIR, FIXED)
        self.assertFalse(result['ok'])
        self.assertIn('increment', result['error'])

    def test_helper_at_each_width_and_a_different_valid_design(self):
        helper = """module increment #(parameter W=4)(input [W-1:0] x,
                         output [W-1:0] y, output carry);
            assign {carry,y} = {1'b0,x} + 1'b1;
        endmodule
        """
        source = helper + PAIR['solution'][PAIR['solution'].index('module dut'):]
        self.assertTrue(assess(PAIR, source)['ok'])
        # Isolate the helper from dut. Even a width used in the visible
        # pair must fail independently when fixed sums mask its bad carry.
        for width in (1, 3, 5, 6, 9, 17):
            with self.subTest(width=width):
                broken = helper.replace("1'b0,x", f"W == {width},x") + FIXED
                result = assess(PAIR, broken)
                self.assertFalse(result['ok'])
                self.assertFalse(result['error'], result)
                self.assertIn(f'.W({width})', result['results'][-1]['reason'])
                self.assertEqual(result['trace']['inputs'], [['x', width]])

    def test_clock_by_address_passes_countdown_then_fails_on_another_program(self):
        adapted = COUNTDOWN.replace('[4:0] limit', '[15:0] inst').replace('<= limit', '<= inst[4:0]')
        result = assess(CPU, adapted)
        self.assertFalse(result['ok'])
        self.assertFalse(result['error'])
        mismatch = result['results'][-1]
        self.assertEqual(mismatch['input'], 'rst=0  inst=1120')  # 0x0460
        self.assertIn('total=4294967267', mismatch['expected'])
        self.assertIn('total=3', mismatch['actual'])

    def test_cpu_observes_the_other_registers_and_holds_after_halt(self):
        for before, after in [('regs[d] != 0', 'regs[1] != 0'),
                              ('d != 0 && op', 'd != 0 && d <= 2 && op'),
                              ('d != 0 && op', 'op'),
                              ('regs[d] != 0', '$signed(regs[d]) > 0'),
                              ('d != 0 && op == 1', 'op == 1'),
                              ('else if (!halted)', 'else')]:
            with self.subTest(change=after):
                result = assess(CPU, CPU['solution'].replace(before, after))
                self.assertFalse(result['error'])
                self.assertFalse(result['ok'])

    def test_custom_instruction_stream(self):
        result = assess(CPU, CPU['solution'], '1 0\n0 0x0203\n0 0x1440\n0 0x027f\n0 0x423d')
        self.assertEqual(result['output'].splitlines()[-1], 'pc=2  counter=2  total=3  halted=0')
        self.assertNotIn('ok', result)
