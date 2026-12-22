"""Replay every core recommendation, then all seven-day returns with real runners.

Use python3 -B -m tests.course_replay from the repository root. Requires Icarus.
Only the disposable learner profile below is used. No live interview is started.
"""
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import evidence
import progression as path
import reading
import studio
from training import Course, CATALOGUE


class RealJourney(unittest.TestCase):
    def solve(self, key, **settings):
        task = CATALOGUE[key]
        number = studio.begin(self.course, dict(id=key, **settings))['id']
        view = studio.view(self.course, number)
        self.assertFalse(view['done'], key)
        self.assertFalse({'solution','explain','cases','rows'} & view.keys(), key)
        if settings.get('blind'):
            self.assertTrue(view['blind'] and not view['skill'], key)
            self.assertNotIn('harness', view, key)
        if 'lesson' in settings:
            self.assertEqual(view['lessonKey'], settings['lesson'])
        mark = studio.update(self.course, dict(draft=number, op='save',
                            source=task['solution'], revision=view['revision']))
        result = studio.update(self.course, dict(draft=number, op='submit', revision=mark['revision']))
        report = result['outcome']
        self.assertTrue(result['done'] and report['ok'], (key, str(report)[:600]))
        self.assertEqual(report['assisted'], bool(task.get('guided')), key)
        return result

    def test_complete_route_and_blind_return(self):
        with TemporaryDirectory() as home:
            today = date(2026, 12, 22)
            self.course = Course(Path(home), clock=lambda: today)
            enrolled = {path.paired_id(k) or k for k in path.lesson_numbers()}
            returns = {k:t['transferFrom'] for k,t in CATALOGUE.items() if t.get('transferFrom') in enrolled}
            self.assertEqual(len(set(returns.values())), len(reading.library(self.course)['items']))
            number = 0
            for index, topic in enumerate(path.CORE):
                for lesson in path.lesson_ids()[topic]:
                    number += 1
                    plan = self.course.programme()['path']
                    focus = plan['next']
                    self.assertEqual((plan['count'], focus['id']), (index, topic))
                    self.assertEqual(plan['lessonNumbers'][lesson], number)
                    paired = path.paired_id(lesson)
                    key = paired or lesson
                    route = ('lesson/' if paired else 'steps/') + lesson
                    self.assertEqual((focus['route'], focus['skill']), (route, CATALOGUE[key]['skill']))
                    settings = dict(lesson=lesson) if paired else dict(resume=True)
                    result = self.solve(key, **settings)
                    if key in returns.values():
                        self.assertEqual(result['returnDue'], str(today + timedelta(days=7)), key)
                if (index + 1) % 25 == 0:
                    print(f'Passed {number} lessons across {index+1} units', flush=True)
            plan = self.course.programme()['path']
            self.assertIsNone(plan['next'])
            self.assertEqual(plan['count'], len(path.CORE))
            with self.course.db() as db:
                self.assertEqual(set(evidence.transfer_dates(db, CATALOGUE)), set(returns))
            today += timedelta(days=7)
            for key in returns:
                self.assertTrue(self.solve(key, blind=True)['outcome']['transfer'], key)
            with self.course.db() as db:
                rows = evidence.events(db)
                self.assertFalse(evidence.transfer_dates(db, CATALOGUE))
                self.assertEqual(len(rows), number + len(returns))
                self.assertTrue(all(row['counted'] and row['verified'] and row['ok'] for row in rows))
            print(f'Passed {number} lessons and {len(returns)} blind returns in a temporary profile.')


if __name__ == '__main__':
    unittest.main()
