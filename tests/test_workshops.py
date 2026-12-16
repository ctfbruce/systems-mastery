"""The guided path, independent work and review schedule must stay separate."""
import datetime as dt
from pathlib import Path
import tempfile
import unittest

from grader import grade
from training import Course, DAYS, LABS, Problem, TASKS, WORKSHOPS


class WorkshopTests(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory(prefix="mastery-workshops-")
        self.addCleanup(home.cleanup)
        self.path = Path(home.name)
        self.today = dt.date(2026, 12, 16)
        self.course = Course(home=self.path,clock=lambda:self.today)

    def seed_guided(self, n, seconds=100):
        """Simulate saved attempts from the original seven-day release."""
        with self.course.db() as db:
            for day in DAYS[:n]:
                for t in day["tasks"]:
                    self.course.log(db, t["id"], "submit", False, t.get("solution", t.get("answer")),
                                    {"ok":True}, seconds)

    def test_calibration_changes_plan_without_changing_progress(self):
        first = LABS[1][0]
        with self.assertRaises(Problem):
            self.course.lesson(first["id"])
        self.seed_guided(1)
        # The original app had no adjustments table. Reopen existing records.
        with self.course.db() as db:
            db.execute("DROP TABLE adjustments")
        self.course = Course(home=self.path,clock=lambda:self.today)
        initial = self.course.state()
        self.assertEqual(initial["done"],6)
        self.assertEqual(initial["active"],2)
        self.assertEqual(initial["total"],len(TASKS))
        d = initial["days"][0]
        self.assertTrue(all(t["ready"] for t in d["practice"]))
        self.assertFalse(any(t["ready"] for t in initial["days"][1]["practice"]))
        self.assertEqual(d["pace"]["spent"],10)
        self.assertEqual(d["pace"]["remaining"],140)
        self.assertGreaterEqual(len(d["pace"]["suggested"]),3)
        projected = sum(t["minutes"] for t in initial["days"][1]["tasks"])
        self.assertLess(projected,30)
        self.course.adjust(1,150)
        self.assertEqual(self.course.state()["days"][0]["pace"]["suggested"],[])
        # Time allocations never gate the extra work.
        lesson = self.course.lesson(first["id"])
        self.assertNotIn("solution",lesson)
        self.assertNotIn("cases",lesson)
        self.assertTrue(lesson["workshop"])
        self.course.adjust(1,60)
        self.assertTrue(self.course.attempt(first["id"],"submit",first["solution"],lesson["revision"],1200)["ok"])
        outcome = self.course.state()
        self.assertEqual(outcome["days"][0]["pace"]["spent"],80)
        self.assertEqual(outcome["labsDone"],1)
        self.assertEqual(outcome["independent"],6)
        self.assertEqual(outcome["done"],6)
        self.assertEqual(outcome["next"],initial["next"])
        self.assertIsNone(outcome["upcoming"])
        self.assertNotIn(first["id"], outcome["days"][0]["pace"]["suggested"])
        self.course.adjust(1,None)
        self.assertEqual(self.course.state()["days"][0]["pace"]["spent"],30)
        for invalid in [False,1.5,"bad",-2,3000]:
            with self.assertRaises(Problem):
                self.course.adjust(1,invalid)

    def test_workshop_does_not_move_review_dates_or_expire(self):
        self.seed_guided(1)
        last = DAYS[0]["tasks"][-1]
        self.course.attempt(last["id"],"submit",last["solution"],self.course.lesson(last["id"])["revision"])
        self.today += dt.timedelta(days=4)
        before = self.course.state()
        self.assertEqual(before["due"],4)
        t=LABS[1][-1]
        self.course.help(t["id"])
        lesson=self.course.lesson(t["id"])
        self.assertTrue(self.course.attempt(t["id"],"submit",t["solution"],lesson["revision"])["ok"])
        after=self.course.state()
        self.assertEqual(before["queue"],after["queue"])
        self.assertEqual(before["marks"],after["marks"])
        self.assertTrue(after["days"][0]["practice"][-1]["assisted"])
        self.assertEqual(after["labsDone"],1)
        self.assertEqual(self.course.lesson(t["id"])["explain"],t["explain"])
        self.assertEqual(self.course.snapshot(after["history"][0]["id"])["answer"],t["solution"])

    def test_every_lab_with_both_sources(self):
        self.seed_guided(7)
        self.assertEqual(len(WORKSHOPS),35)
        for n, labs in LABS.items():
            self.assertEqual(len(labs),5)
            for task in labs:
                with self.subTest(day=n,workshop=task["id"]):
                    self.assertGreaterEqual(len(task["cases"]),6)
                    self.assertFalse(grade(task["starter"],task["cases"],task["harness"])["ok"])
                    view = self.course.lesson(task["id"])
                    submission = self.course.attempt(task["id"],"submit",task["solution"],view["revision"])
                    self.assertTrue(submission["ok"],submission)
        state = self.course.state()
        self.assertIsNone(state["next"])
        self.assertEqual(state["done"],36)
        self.assertEqual(state["labsDone"],35)
        self.assertEqual(state["independent"],36)
        self.assertTrue(all(not d["pace"]["suggested"] for d in state["days"]))
