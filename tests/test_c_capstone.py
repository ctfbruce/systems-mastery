"""Grade the C123 program through the isolated binary-pipe runner only."""
import unittest

from guided.c_capstone import task
from lectures.c import check_pipeline
import runner


class BinaryCapstone(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.exercise = task()
        cls.answer = cls.exercise['solution']
        cls.empty = next(case for case in cls.exercise['cases'] if not case[1])

    def test_starts_blank_with_explicit_wire_examples(self):
        t = self.exercise
        self.assertEqual((t['id'], t['after'], t['requires']),
                         ('bridge-c123-stream', 'build-c123', ['build-c123']))
        self.assertFalse(t['guided'] or t['starter'] or t.get('prelude') or t.get('harness'))
        self.assertEqual(t['environment'], 'event-stream')
        first, second = t['examples']
        self.assertEqual(bytes.fromhex(first[1]), bytes.fromhex('04030201 0700 01 0001'))
        self.assertEqual(first[2], '0 16909060 APPLIED 256\n')
        self.assertEqual(second[2], '0 16909060 APPLIED 256\n1 16909060 REFUSED 256\n'
                                   '2 3 INVALID 256\n3 4 INVALID -\nTAIL 2\n')
        self.assertEqual(self.empty[2], '')

    def test_resource_bounds_and_chapter_oracle(self):
        tails, largest = set(), b''
        for label, encoded, expected in self.exercise['cases']:
            with self.subTest(label=label):
                data = bytes.fromhex(encoded)
                complete, tail = divmod(len(data), 9)
                if complete:
                    tails.add(tail)
                if len(data) > len(largest):
                    largest = data
                self.assertLess(complete, 1400)
                self.assertLessEqual(len(expected.encode()), 60 * 1024)
                self.assertEqual(expected.encode(), b''.join(check_pipeline.transcript(data)))
        self.assertEqual(tails, set(range(9)))
        self.assertGreater(len(largest), 4096)
        self.assertTrue(dict(check_pipeline.feeds(731))['replay seed 731'].startswith(largest))

    def test_reference_and_single_slot_with_one_byte_reads(self):
        # Exercise an alternative correct configuration without depending on
        # particular pipe write boundaries or scheduling accidental short reads.
        tiny = self.answer.replace('CAPACITY = 8', 'CAPACITY = 1').replace(
            'raw + used, WIDTH - used', 'raw + used, 1')
        for version, source in [('reference', self.answer), ('single slot', tiny)]:
            with self.subTest(version=version):
                report = runner.assess(self.exercise, source)
                self.assertTrue(report['ok'], report)
                self.assertEqual(report['passed'], len(self.exercise['cases']))

    def test_custom_input_can_include_null_newline_and_high_bytes(self):
        run = runner.assess(self.exercise, self.answer, 'ffff ffff 3f00 01 0a00\n00 AA')
        self.assertFalse(run['error'] or run['diagnostics'], run)
        self.assertEqual(run['output'], '0 4294967295 APPLIED 10\nTAIL 2\n')
        bad = runner.assess(self.exercise, self.answer, 'f0 9')
        self.assertIn('hexadecimal', bad['error'])

    def rejected(self, old, replacement, reason):
        self.assertEqual(self.answer.count(old), 1, old)
        report = runner.assess(self.exercise, self.answer.replace(old, replacement))
        self.assertFalse(report['ok'] or report['error'] or report['diagnostics'], report)
        last = report['results'][-1]
        self.assertIn(reason, last['reason'], last)
        return last

    def test_partial_end_is_both_an_exact_line_and_a_process_status(self):
        last = self.rejected('return s.trailing ? 2 : 0;', 'return 0;', 'Expected exit 2')
        self.assertEqual(last['expected'], last['actual'])
        self.rejected('return s.trailing ? 2 : 0;', 'return 2;', 'Expected exit 0')
        self.rejected(r'"TAIL %zu\n"', r'"TAIL %zu"', 'Output mismatch at position 4')
        self.rejected(r'" %s %u\n"', r'" %s %u \n"', 'Output mismatch at position 0')

    def test_wrong_wire_fields_invalid_channel_and_duplicate_positions(self):
        self.rejected('little(raw + 7, 2)', 'little(raw + 7, 1)', 'Output mismatch at position 0')
        self.rejected('little(raw + 4, 2)', 'little(raw + 4, 1)', '00 00 00 00 00 01 01 0c 00')
        self.rejected('if (e.channel < 64)', 'if (e.channel < 64 && e.kind < 3)',
                      'Output mismatch at position 2')
        self.rejected('proposed < 0', 'proposed <= 0', 'Output mismatch at position 3')
        self.rejected('uint64_t pos = 0;', 'uint64_t pos = 1;', 'Output mismatch at position 0')
        self.rejected('struct event e;\n    while (dequeue(s, &e)) {',
                      'struct event e;\n    uint32_t prev = 0;\n    while (dequeue(s, &e)) {\n'
                      '        if (pos && prev == e.seq) continue;\n        prev = e.seq;',
                      'Output mismatch at position 1')

    def test_late_mismatch_identifies_the_record_beyond_the_output_preview(self):
        case = self.rejected('int printed;', 'if (pos == 1250) ++e.seq;\n        int printed;',
                             'Output mismatch at position 1250')
        _, data, _ = next(c for c in self.exercise['cases'] if c[0] == case['label'])
        self.assertIn(bytes.fromhex(data)[9*1250:9*1251].hex(' '), case['reason'])

    def test_matching_empty_transcript_cannot_replace_required_starts_and_joins(self):
        empty = dict(self.exercise, cases=[self.empty])
        no_workers = 'int main(void) { return 0; }\n'
        # A sequential draft can run before the worker implementation is ready.
        self.assertFalse(runner.assess(empty, no_workers, '')['error'])
        one_join = """#include <pthread.h>
static void *work(void *arg) { return arg; }
int main(void) {
    pthread_t a, b;
    if (pthread_create(&a, NULL, work, NULL)) return 1;
    if (pthread_create(&b, NULL, work, NULL)) return 1;
    if (pthread_join(a, NULL)) return 1;
    return pthread_detach(b);
}
"""
        for body, starts, joins in [(no_workers, 0, 0), (one_join, 2, 1)]:
            with self.subTest(starts=starts, joins=joins):
                report = runner.assess(empty, body)
                self.assertFalse(report['ok'] or report['error'], report)
                result = report['results'][-1]
                self.assertEqual(result['actual'], result['expected'])
                self.assertIn(f'{starts} successful pthread_create', result['reason'])
                self.assertIn(f'{joins} pthread_join', result['reason'])
