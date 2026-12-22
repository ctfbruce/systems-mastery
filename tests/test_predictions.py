"""Ungraded predictions must stand on their own before a paired exercise."""
import json
import unittest
from itertools import combinations

import progression
from guided.predictions import PREDICTIONS
from lesson_theory import THEORY
from training import CATALOGUE


def answer(key):
    prediction = PREDICTIONS[key]
    return prediction['choices'][prediction['answer']][0]


class LessonPredictions(unittest.TestCase):
    def test_every_paired_chapter_has_one_prediction(self):
        paired = {key for key in progression.CORE if key[0] in 'ALH'}
        self.assertEqual(len(paired), 94)
        self.assertEqual(set(PREDICTIONS), paired)
        self.assertLessEqual(paired, THEORY.keys())
        for key in paired:
            self.assertIn(progression.checks()[key], CATALOGUE)

    def test_three_distinct_choices_with_feedback_for_every_pick(self):
        self.assertEqual(json.loads(json.dumps(PREDICTIONS)), PREDICTIONS)
        questions = set()
        for key, item in PREDICTIONS.items():
            with self.subTest(topic=key):
                self.assertEqual(item.keys(), {'question', 'answer', 'choices'})
                question = item['question']
                self.assertIn('?', question)
                self.assertNotIn(question, questions)
                questions.add(question)
                self.assertIs(type(item['answer']), int)
                self.assertIn(item['answer'], range(3))
                self.assertEqual(len(item['choices']), 3)
                labels, feedback = zip(*item['choices'], strict=True)
                self.assertEqual(len(set(labels)), 3)
                self.assertEqual(len(set(feedback)), 3)
                for text in [question, *labels, *feedback]:
                    self.assertTrue(text.strip())
                    self.assertEqual(text, text.strip())
                    self.assertNotIn('\n', text)
                for reason in feedback:
                    self.assertGreater(len(reason.split()), 4)
        for track in 'ALH':
            positions = {p['answer'] for k, p in PREDICTIONS.items() if k.startswith(track)}
            self.assertEqual(positions, {0, 1, 2})

    def test_counting_examples_include_distinct_start_positions_and_zero_items(self):
        messages = 'AABA'
        self.assertEqual(int(answer('A104')), sum(len(set(messages[i:])) == 2 for i in range(4)))
        changes = [2, -2, 2, -2]
        self.assertEqual(int(answer('A107')), sum(sum(changes[i:]) == 0 for i in range(4)))
        selections = [s for n in range(4) for s in combinations([4, 4, 0], n)]
        self.assertEqual(int(answer('A111')), sum(sum(s) == 4 for s in selections))

    def test_cache_mapping_and_interval_examples(self):
        address = int(answer('H109'))
        self.assertNotEqual(address // 64, 11 // 64)
        self.assertEqual((address // 16 % 4, address % 16), (0, 11))
        self.assertEqual(float(answer('H111').split()[0]), (30 + 90) / (10 + 90))
        # Queue depth counts both requests during overlap. Delay counts each tick once.
        window = range(3, 8)
        depth = sum(t in request for t in window for request in [range(1, 6), range(4, 10)])
        self.assertEqual((depth, answer('L126')), (7, 'Seven'))
        covered = set(range(1, 7)) | set(range(3, 4)) | set(range(6, 9))
        self.assertEqual((len(covered), answer('L137')), (8, 'Eight'))
