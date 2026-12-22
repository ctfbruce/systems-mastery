"""Exercise the simulator contract, with optional real Icarus checks on Linux."""
import json
import unittest
from unittest.mock import patch

import grader
import hdl_runner as hdl


AND = dict(inputs=[('a', 1), ('b', 1)], outputs=[('y', 1)],
           rows=[(a, b, a & b) for a in range(2) for b in range(2)])
GATE = 'module dut(input logic a,b, output logic y); assign y = a & b; endmodule'


class GuardTests(unittest.TestCase):
    def test_incomplete_or_invalid_task_cannot_pass(self):
        for change in [
            dict(outputs=[]), dict(inputs=[('a', 1), ('a', 1)]),
            dict(inputs=[('a', 1), ('y', 1)]), dict(inputs=[('a', 1), ('clk', 1)], seq=True),
            dict(outputs=[('y', 0)]), dict(outputs=[('bad.name', 1)]),
            dict(rows=[]), dict(rows=[(0, 1)]), dict(rows=[(0, -1, 0)]),
            dict(rows=[(0, 1, 2)]), dict(rows=[(0, 1, '0')]),
        ]:
            with self.subTest(change=change):
                r = hdl.assess(dict(AND, **change), GATE)
                self.assertFalse(r['ok'])
                self.assertTrue(r['unavailable'])
                self.assertTrue(r['error'])
                self.assertEqual(r['results'], [])

    def test_disallow_printing_finishing_file_io_and_macros(self):
        for command in ('`include "other.sv"', '`define Y 1', '$finish', '$display(1)',
                        '$system("cmd")', '$fopen("log")', '$stop', '$readmemh("mem",m)'):
            with self.subTest(command=command):
                source = GATE.replace('endmodule', 'initial ' + command + '; endmodule')
                self.assertIn('testbench', hdl.assess(AND, source)['error'])
        for source in ('', '\ud800', '\x00', ' ' * 135000 + GATE):
            self.assertTrue(hdl.assess(AND, source)['error'])

    def test_missing_tools_report_setup_without_fallback(self):
        with patch.object(hdl, '_toolchain', return_value=None), patch.object(grader, '_run') as run:
            self.assertFalse(hdl.available())
            r = hdl.assess(AND, GATE)
            self.assertTrue(r['unavailable'])
            self.assertFalse(r['ok'])
            self.assertIn('tools/install-iverilog', r['error'])
            run.assert_not_called()


@unittest.skipUnless(hdl.available(), 'Install Icarus Verilog and Bubblewrap to simulate circuits')
class SimulationTests(unittest.TestCase):
    def test_gate_and_first_divergence(self):
        r = hdl.assess(AND, GATE + ' // The bench owns $display.')
        self.assertTrue(r['ok'], r)
        self.assertEqual(r['passed'], 4)
        self.assertEqual(json.loads(json.dumps(r)), r)
        r = hdl.assess(AND, GATE.replace('&', '|'))
        self.assertFalse(r['ok'])
        self.assertEqual((r['passed'], r['total']), (2, 4))
        self.assertEqual(r['results'][-1]['label'], 'Vector 2')
        self.assertEqual(r['results'][-1]['expected'], 'y=0')
        self.assertEqual(r['results'][-1]['actual'], 'y=1')
        self.assertEqual(r['trace']['rows'][1]['inputs'], [0, 1])

    def test_partial_unknowns_and_high_impedance_keep_bit_positions(self):
        task = dict(inputs=[('a', 1)], outputs=[('xval', 3), ('zval', 1)], rows=[(1, 4, 0)])
        source = """module dut(input a, output [2:0] xval, output zval);
            assign xval = {a,1'bx,1'b0};
        endmodule"""
        r = hdl.assess(task, source)
        self.assertFalse(r['ok'])
        self.assertEqual(r['trace']['rows'][0]['actual'], ['1x0', 'z'])
        self.assertIn('unknown', r['results'][0]['reason'])

    def test_hierarchy_and_custom_input_do_not_reveal_answers(self):
        task = dict(inputs=[('a', 4)], outputs=[('y', 4), ('c', 1)], rows=[(15, 0, 1), (0, 1, 0)])
        source = """module inc #(parameter W=4)(input [W-1:0] a, output [W:0] r);
              assign r = a + 1;
            endmodule
            module dut(input [3:0] a, output [3:0] y, output c);
              inc #(.W(4)) u(a,{c,y});
            endmodule"""
        self.assertTrue(hdl.assess(task, source)['ok'])
        r = hdl.assess(task, source, '0xF\n0b0110\n08')
        self.assertNotIn('ok', r)
        self.assertEqual(r['output'], 'y=0  c=1\ny=7  c=0\ny=9  c=0')
        self.assertTrue(all(t['expected'] == [] for t in r['trace']['rows']))
        for data in ('-1', '16', 'X', '1 2'):
            self.assertTrue(hdl.assess(task, source, data)['error'])

    def test_capture_after_nonblocking_update_and_hold_before_edge(self):
        task = dict(inputs=[('rst', 1), ('d', 1)], outputs=[('q', 1)], seq=True, hold=True,
                    rows=[(1, 1, 0), (0, 1, 1), (0, 0, 0), (0, 1, 1)])
        source = """module dut(input logic clk,rst,d, output logic q);
            always_ff @(posedge clk) q <= rst ? 0 : d;
        endmodule"""
        r = hdl.assess(task, source)
        self.assertTrue(r['ok'], r)
        self.assertEqual(r['trace']['rows'][0]['phase'], 'after')
        wire = source.replace('always_ff @(posedge clk) q <=', 'assign q =')
        # A bypass can agree after every clock yet change too early.
        self.assertTrue(hdl.assess(dict(task, hold=False), wire)['ok'])
        r = hdl.assess(task, wire)
        self.assertFalse(r['ok'])
        t = r['trace']['rows'][1]
        self.assertEqual((t['phase'], t['actual'], t['expected']), ('before', [1], [0]))
        self.assertIn('too early', r['results'][-1]['reason'])

    def test_large_trace_counts_every_row_and_centers_late_mismatch(self):
        task = dict(inputs=[('a', 32)], outputs=[('y', 32)],
                    rows=[(a, a) for a in range(4096)])
        source = 'module dut(input [31:0] a, output [31:0] y); assign y = a == 3900 ? 0 : a; endmodule'
        r = hdl.assess(task, source)
        self.assertEqual((r['passed'], r['total']), (4095, 4096), r)
        self.assertEqual(r['results'][-1]['label'], 'Vector 3901')
        self.assertLessEqual(len(r['trace']['rows']), 32)
        self.assertEqual([x['index'] for x in r['trace']['rows'] if not x['ok']], [3901])

    def test_broken_source_wrong_width_and_assertion(self):
        for code, fragment in [
            (GATE.replace('& b', '&'), 'Compilation failed'),
            (GATE.replace('output logic y', 'output logic [1:0] y'), 'width'),
            (GATE.replace('endmodule', 'initial assert (0); endmodule'), 'assertion'),
        ]:
            with self.subTest(code=code):
                r = hdl.assess(AND, code)
                self.assertFalse(r['ok'])
                self.assertIn(fragment, r['error'])
                self.assertTrue(r['diagnostics'])

    def test_missing_bubblewrap_never_runs_a_submission_on_the_host(self):
        with patch.object(hdl.isolation, '_TOOLCHAIN', ('/absent', '/usr/bin/prlimit', '/usr/bin/gcc')):
            self.assertFalse(hdl.available())
            r = hdl.assess(AND, GATE)
            self.assertTrue(r['unavailable'])
            self.assertIn('Bubblewrap', r['error'])

    def test_nonterminating_simulation_is_bounded(self):
        source = GATE.replace('endmodule', 'initial forever #0; endmodule')
        r = hdl.assess(AND, source)
        self.assertFalse(r['ok'])
        self.assertIn('timed out', r['error'], r)


if __name__ == '__main__':
    unittest.main()
