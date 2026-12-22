"""Keep blank-file C projects usable without opening a worked implementation."""

import re
import unittest

from guided.c_briefs import BRIEFS
from training import CATALOGUE
import runner


class CBriefTests(unittest.TestCase):
    def test_each_bench_has_a_brief_and_two_stages_of_help(self):
        self.assertEqual(set(BRIEFS), {f'C{n}' for n in range(101, 124)})
        for topic, brief in BRIEFS.items():
            with self.subTest(topic=topic):
                self.assertGreater(brief['minutes'], 0)
                self.assertEqual(len(brief['hints']), 2)
                self.assertNotEqual(*brief['hints'])
                self.assertTrue(brief['explain'])
                self.assertIn('`main`', brief['prompt'])

    def test_published_declarations_work_with_the_real_bench(self):
        for topic, brief in BRIEFS.items():
            with self.subTest(topic=topic):
                task = CATALOGUE['bench-' + topic.lower()]
                block, = re.findall(r'^```c\n(.*?)^```$', brief['prompt'], re.M | re.S)
                self.assertNotRegex(block, r'\)\s*\{', 'A brief must not include function bodies')
                answer = task['solution']
                # Every non-static function must be discoverable from the public brief.
                signatures = re.findall(r'^(?!static\b)(\w[^;{}()]*\([^;{}()]*\))\s*\{', answer, re.M)
                self.assertTrue(signatures)
                for signature in signatures:
                    self.assertIn(''.join(signature.split()) + ';', ''.join(block.split()))

                # Use only the headers and public layouts from the brief. The opaque
                # archive in C120 is the one layout the implementation chooses.
                bodies = re.sub(r'^#include .*$', '', answer, flags=re.M)
                if topic != 'C120':
                    bodies = re.sub(r'^(?:(?:struct|enum) \w+|typedef enum)\s*\{[^}]+\}[^;]*;'
                                    r'|^typedef bool [^;]+;', '', bodies, flags=re.M)
                result = runner.assess(task, block + '\n' + bodies)
                self.assertTrue(result['ok'], result)
