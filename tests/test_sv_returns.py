"""Delayed circuit briefs, their independent traces and real simulation controls."""
import unittest

import hdl_runner
from guided.sv_returns import tasks


class ReturnTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.variations = {t['id']: t for t in tasks()}

    def test_one_deterministic_interface_only_brief_per_build(self):
        self.assertEqual(list(self.variations), [f'changed-s{n}' for n in range(101, 112)])
        self.assertEqual(list(self.variations.values()), list(tasks()))
        for key, task in self.variations.items():
            with self.subTest(key=key):
                unit = key.removeprefix('changed-')
                self.assertEqual(task['transferFrom'], f'build-{unit}')
                self.assertEqual(task['requires'], [task['transferFrom']])
                self.assertEqual(task['skill'], f'{unit.upper()}.6')
                self.assertEqual(task['evidence'], {task['skill']: ['implementation']})
                self.assertEqual((task['kind'], task['type']), ('sv', 'Variation'))
                self.assertFalse({'project', 'unit', 'guided', 'lecture'}.intersection(task))
                self.assertTrue(task['privateChecks'])
                self.assertRegex(task['starter'], r'^module dut\(\n(?:    (?:input|output) logic'
                                 r'(?: \[\d+:0\])? \w+,?\n)+\);\nendmodule\n$')
                self.assertEqual(task['seq'], task['hold'])
                hdl_runner.validate(task['inputs'], task['outputs'], task['seq'], task['rows'])

    def test_zero_trip_guard_and_loop_results(self):
        # An external loop jumps over a halt, adds its counter to the sum,
        # decrements and branches back until the counter reaches zero.
        ended = []
        for rst, valid, word, pc, counter, total, branches, halted in self.variations['changed-s109']['rows']:
            if valid and word == 0x5000 and not rst:
                self.assertTrue(halted)
                ended.append((counter, total, branches))
        self.assertEqual(ended, [(0, 0, 0), (0, 1, 1), (0, 6, 3), (0, 153, 17)])

    @unittest.skipUnless(hdl_runner.available(), 'Install Icarus Verilog and Bubblewrap')
    def test_references_pass_and_empty_interfaces_fail_in_simulation(self):
        for key, task in self.variations.items():
            with self.subTest(key=key):
                result = hdl_runner.assess(task, task['solution'])
                self.assertTrue(result['ok'], result)
                self.assertEqual(result['passed'], len(task['rows']))
                self.assert_mismatch(task, task['starter'])

    @unittest.skipUnless(hdl_runner.available(), 'Install Icarus Verilog and Bubblewrap')
    def test_custom_run_only_reports_the_submitted_circuit(self):
        for key, task in self.variations.items():
            with self.subTest(key=key):
                count = len(task['inputs'])
                sample = '\n'.join(' '.join(map(str, row[:count])) for row in task['rows'][:5])
                result = hdl_runner.assess(task, task['starter'], stdin=sample)
                self.assertEqual(result['error'], '', result)
                self.assertNotIn('ok', result)
                self.assertEqual(len(result['trace']['rows']), 5)
                for row in result['trace']['rows']:
                    self.assertEqual(row['expected'], [])
                    self.assertIsNone(row['ok'])

    @unittest.skipUnless(hdl_runner.available(), 'Install Icarus Verilog and Bubblewrap')
    def test_enabled_counter_helper_when_dut_computes_sums_separately(self):
        task = self.variations['changed-s107']
        dut = task['starter'].replace('endmodule', """
            assign {ca,ya} = {1'b0,a} + ena;
            assign {cb,yb} = {1'b0,b} + enb;
        endmodule""")
        helper = task['solution'].split('module dut')[0]
        for width in (1, 3, 5, 8):
            with self.subTest(width=width):
                wrong = helper.replace('c[0] = en;', f'c[0] = en || W == {width};')
                result = self.assert_mismatch(task, wrong + dut)
                self.assertIn(f'.W({width})', result['results'][-1]['label'])

    def assert_mismatch(self, task, source):
        result = hdl_runner.assess(task, source)
        self.assertEqual(result['error'], '', result)
        self.assertFalse(result['ok'], result)
        self.assertFalse(result['results'][-1]['ok'], result)
        return result

    @unittest.skipUnless(hdl_runner.available(), 'Install Icarus Verilog and Bubblewrap')
    def test_semantic_errors_compile_and_fail(self):
        for n, correct, faulty in [
            (101, 'a1 ^ b1 ^ middle', 'a1 ^ b1'),
            (102, '{a[3], a[2:0], a[3]}', "{a[3], a[2:0], 1'b0}"),
            (103, 'if (phase == 7)', 'if (phase == 6)'),
            (104, 'stall && age == 2', 'stall && age == 3'),
            (105, '^data, data', "1'b0, data"),
            (106, 'ack != history[1]', 'ack != history[0]'),
            (107, 'assign c[0] = en;', 'assign c[0] = en || W == 3;'),
            (108, '(count < 3 || pop)', '(count < 3)'),
            (108, 'write_slot == 2', 'write_slot == 3'),
            (109, 'valid && !halted', '!halted'),
            (109, '(imm[15:0] << 1)', 'imm[15:0]'),
            (109, 'branches + 1', 'branches + (imm != 0)'),
            (110, '&& !(pending && s == pd)', ''),
            (110, 'if (pending)', 'if (pending && !kill)'),
            (111, 'if (due[1])', 'if (due[0])'),
            (111, 'if (reply != expected)', 'if (!complete && reply != expected)'),
            (111, '<< oldest', '<< newest'),
            (111, "base == 3 ? 2'd3", "base == 3 ? 2'd0"),
        ]:
            with self.subTest(unit=n, fault=faulty):
                task = self.variations[f'changed-s{n}']
                self.assertIn(correct, task['solution'])
                result = self.assert_mismatch(task, task['solution'].replace(correct, faulty, 1))
                if n == 107:
                    self.assertIn('.W(3)', result['results'][-1]['label'])
