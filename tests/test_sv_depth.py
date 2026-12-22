"""Independent circuits, physical-depth models and a live testbench."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import guided
from guided import sv_depth
import hdl_runner
from runner import assess
import studio
from sv_xor_lab import path_depth
from training import CATALOGUE, Course


def bridge(suffix):
    return CATALOGUE['bridge-s' + suffix]


class Contracts(unittest.TestCase):
    def test_ports_only_retain_certified_port_and_trace_contracts(self):
        original = {t['id']: t for t in guided.tasks()}
        for key in sv_depth.CHANGES:
            with self.subTest(key=key):
                task = CATALOGUE[key]
                expected = original[key]['starter'].split('\n);', 1)[0] + '\n);\n\nendmodule\n'
                self.assertEqual(task['starter'], expected)
                self.assertFalse(task['guided'])
                for field in ('inputs', 'outputs', 'seq', 'hold', 'rows', 'solution', 'version'):
                    self.assertEqual(task.get(field, 1), original[key].get(field, 1))

    def test_order_and_frozen_schedules(self):
        units = {u['id']: [l['id'] for l in u['lessons']] for u in guided.index()[0]}
        for t in sv_depth.tasks(CATALOGUE):
            with self.subTest(key=t['id']):
                keys = units[t['unit']]
                pos = keys.index(t['id'])
                self.assertLess(keys.index(t['requires'][0]), pos)
                if 'before' in t:
                    self.assertLess(pos, keys.index(t['before']))
                else:
                    self.assertGreater(pos, keys.index(t['after']))
                self.assertEqual(t['rows'], CATALOGUE[t['id']]['rows'])
                hdl_runner.validate(t['inputs'], t['outputs'], t['seq'], t['rows'])

    def test_reject_unpriced_or_invalid_netlists(self):
        for data in ('.names x[0] y\n1 1', '.names y y\n1 1',
                     '.names x[0] x[1] y\n11 1', '.latch x[0] y'):
            with self.subTest(data=data), self.assertRaises(ValueError):
                path_depth(data)


@unittest.skipUnless(hdl_runner.available(), 'Icarus Verilog and Bubblewrap required')
class CircuitChecks(unittest.TestCase):
    def mismatch(self, t, source):
        report = assess(t, source)
        self.assertFalse(report['ok'])
        self.assertFalse(report['error'], report)
        self.assertFalse(report['results'][-1]['ok'])
        return report

    def test_all_new_starters_and_solutions(self):
        for t in sv_depth.tasks(CATALOGUE):
            with self.subTest(key=t['id']):
                self.mismatch(t, t['starter'])
                report = assess(t, t['solution'])
                self.assertTrue(report['ok'], report)
                self.assertEqual(report['passed'], len(t['rows']))

    def test_arithmetic_and_control_faults(self):
        for suffix, correct, wrong in [
            ('107-budget', 'left > right', 'left < right'),
            ('107-budget', '(slower + 1)', 'slower'),
            ('109-execute', 'inst[11:9] != 0', "1'b1"),
            ('109-execute', '26{inst[5]}', "26{1'b0}"),
            ('109-execute', 'old_d != 0', 'old_s != 0'),
            ('109-control', 'delta << 1', 'delta'),
            ('109-control', 'else if (!halted)', 'else'),
            ('109-control', 'op == 4 && nonzero', 'op == 4'),
        ]:
            with self.subTest(suffix=suffix, wrong=wrong):
                t = bridge(suffix)
                self.assertIn(correct, t['solution'])
                self.mismatch(t, t['solution'].replace(correct, wrong))

    def test_measure_submitted_netlist_not_reference_or_source_pattern(self):
        t = bridge('107-parity')
        chain = self.mismatch(t, t['starter'])
        self.assertEqual(chain['passed'], 256)
        self.assertIn('930 ps', chain['measurement'])
        head = t['starter'].partition('\n);')[0] + '\n);\n'
        tree = head + """
            wire [3:0] pairs = x[3:0] ^ x[7:4];
            wire [1:0] halves = pairs[3:2] ^ pairs[1:0];
            assign y = halves[1] ^ halves[0];
        endmodule"""
        report = assess(t, tree)
        self.assertTrue(report['ok'], report)
        self.assertIn('7 XOR gates', report['measurement'])
        self.assertIn('+10 ps', report['measurement'])
        four = tree.replace('halves[1] ^ halves[0]', 'pairs[0] ^ pairs[1] ^ pairs[2] ^ pairs[3]')
        self.assertIn('600 ps', self.mismatch(t, four)['measurement'])
        self.mismatch(t, head + 'assign y = ^x; endmodule')
        self.assertNotIn('measurement', self.mismatch(t, head + 'assign y=x[0]; endmodule'))

    def test_reversed_sweep_and_comparison_table(self):
        t = bridge('111-testbench')
        # Different order, different gap and idle data held instead of cleared.
        source = t['starter'].replace('endmodule', """
            integer count;
            logic [2:0] next_request;
            logic [1:0] correct;
            always_comb begin
                case ({prior,taken})
                  0,2: correct=0;
                  1,4: correct=1;
                  3,6: correct=2;
                  default: correct=3;
                endcase
            end
            always_ff @(posedge clk) begin
                if (rst) begin
                    count<=0; next_request<=7;
                    valid<=0; prior<=0; taken<=0; alarm<=0;
                end else begin
                    count<=count+1;
                    alarm<=valid && reply != correct;
                    valid<=0;
                    if (count>=2 && count<=10 && count!=8) begin
                        valid<=1;
                        {prior,taken}<=next_request;
                        next_request<=next_request-1;
                    end
                end
            end
        endmodule""")
        report = assess(t, source)
        self.assertTrue(report['ok'], report)
        self.assertIn('10 faults', report['measurement'])
        self.assertEqual(report['trace']['rows'][3]['actual'][:3], [1, 3, 1])

    def test_good_device_and_faulty_device_verdicts(self):
        t = bridge('111-testbench')
        for expression, reason in [
            ('0', 'Faulty device'), ('1', 'Correct device'),
            ('reply != expected', 'Correct device'),
            ('valid && reply[0] != expected[0]', 'Faulty device'),
            ('alarm || (valid && reply != expected)', 'Faulty device'),
        ]:
            with self.subTest(expression=expression):
                r = self.mismatch(t, t['solution'].replace('valid && reply != expected', expression))
                self.assertIn(reason, r['results'][-1]['label'])

    def test_event_coverage_with_correct_checker(self):
        t = bridge('111-testbench')
        for schedule, detail in [('tick < 8', 'idle edge'), ('!tick[0]', 'consecutive'),
                                 ('tick < 8 && tick != 4', 'missing request'), ('1', 'last edge')]:
            with self.subTest(schedule=schedule):
                r = self.mismatch(t, t['solution'].replace('tick < 9 && tick != 4', schedule))
                self.assertIn(detail, r['results'][-1]['reason'])

    def test_special_stages_run_only_when_grading_and_remain_isolated(self):
        for suffix, hook in [('111-testbench', 'sv_counter_lab.assess'), ('107-parity', 'sv_xor_lab.measure')]:
            t = bridge(suffix)
            sample = '1 0\n0 1' if t['seq'] else '0\n7'
            with self.subTest(key=t['id']), patch(hook) as stage:
                self.assertIn('trace', assess(t, t['solution'], sample))
                self.assertIn('$finish', assess(t, t['solution'] + '\ninitial $finish;')['error'])
                stage.assert_not_called()
        with patch('sv_xor_lab.measure', side_effect=OSError('isolation failed')):
            t = bridge('107-parity')
            self.assertTrue(assess(t, t['solution'])['unavailable'])

    def test_frozen_draft_runs_live_devices_and_records_independent_work(self):
        t = bridge('111-testbench')
        with TemporaryDirectory() as home:
            course = Course(Path(home))
            draft = studio.begin(course, dict(id=t['id']))['id']
            view = studio.view(course, draft)
            self.assertFalse({'fixture', 'solution', 'rows'} & view.keys())
            saved = studio.update(course, dict(op='save', draft=draft, revision=0, source=t['solution']))
            done = studio.update(course, dict(op='submit', draft=draft, **saved))
            self.assertTrue(done['done'])
            self.assertFalse(done['outcome']['assisted'])
            self.assertIn('10 faults', done['outcome']['measurement'])
