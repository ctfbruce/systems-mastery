"""Judge the compile pipeline and ring snapshot with real and defective submissions."""
import unittest

from guided.c_returns_systems import tasks
from runner import assess


class SystemsVariations(unittest.TestCase):
    def test_sources_examples_and_private_grades(self):
        for task, skill in zip(tasks(), ('C111.5', 'C118.4'), strict=True):
            with self.subTest(skill=skill):
                source = 'build-' + skill[:4].lower()
                self.assertEqual(task['skill'], skill)
                self.assertEqual(task['transferFrom'], source)
                self.assertEqual(task['requires'], [source])
                self.assertEqual(task['evidence'], {skill: ['implementation']})
                self.assertTrue(task['privateChecks'])
                self.assertFalse(assess(task, task['starter'])['ok'])
                graded = assess(task, task['solution'])
                self.assertTrue(graded['ok'], graded)
                for _, raw, output in task['examples']:
                    run = assess(task, task['solution'], stdin=raw)
                    self.assertEqual(run['error'], '', run)
                    self.assertEqual(run['output'], output)

    def test_correct_output_alone_does_not_pass_the_rebuild(self):
        shell, _ = tasks()
        for wrong in (
            'gcc -std=c17 -DBIAS=12 sensor.c limits.c report.c -o meter\n./meter\n',
            shell['solution'] + 'exit 0\n',
            shell['solution'] + 'mv limits.o swapped.o; mv sensor.o limits.o; mv swapped.o sensor.o\n',
            shell['solution'] + 'mv report.o swapped.o; mv limits.o report.o; mv swapped.o limits.o\n',
        ):
            with self.subTest(script=wrong):
                raw, expected = shell['examples'][0][1:]
                run = assess(shell, wrong, stdin=raw)
                self.assertEqual(run['output'], expected)
                self.assertEqual(run['error'], '', run)
                grade = assess(shell, wrong)
                self.assertFalse(grade['ok'], grade)
                self.assertEqual(grade['error'], '', grade)

    def test_ring_distinguishes_counter_and_storage_wrap(self):
        _, ring = tasks()
        for before, after in [
            ('(uint8_t)(tail - *head)', '(tail - *head)'),
            ('(uint8_t)(tail - *head)', '(uint8_t)(tail - *head) % 8'),
            ('available > 8', 'available >= 8'),
            ('(uint8_t)(*head + count)', '(uint8_t)(*head + count) % 8'),
            ('if (available > 8) return -1;', 'if (available > 8) { *head = tail; return -1; }'),
            ('available < budget ? available : budget', 'budget > 0 ? available : 0'),
        ]:
            with self.subTest(change=after):
                self.assertIn(before, ring['solution'])
                grade = assess(ring, ring['solution'].replace(before, after))
                self.assertFalse(grade['ok'], grade)
                self.assertEqual(grade['error'], '', grade)
                self.assertIn('mismatch', grade['results'][-1]['reason'])
