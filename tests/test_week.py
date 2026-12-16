"""Exercise a complete learner week in throwaway homes, with real C submissions."""

import datetime as dt
import http.client
import json
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest
from unittest.mock import patch

from grader import grade
from server import make_server
from training import CARDS, DAYS, ROOT, TASKS, Conflict, Course, Problem


class WeekTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="mastery-pilot-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        env = patch.dict(os.environ, MASTERY_HOME=tmp.name, PYTHONDONTWRITEBYTECODE="1")
        env.start()
        self.addCleanup(env.stop)
        self.today = dt.date(2026, 12, 16)
        self.course = self.reopen()
        self.first = DAYS[0]["tasks"][0]

    def reopen(self):
        course = Course(clock=lambda: self.today)
        self.assertEqual(course.home, self.home)
        return course

    def submit_reference(self, task):
        k = task["id"]
        lesson = self.course.lesson(k)
        self.assertNotIn("answer", lesson)
        self.assertNotIn("solution", lesson)
        self.assertNotIn("cases", lesson)
        if task["kind"] == "code":
            result = self.course.attempt(k, "submit", task["solution"], lesson["revision"], 120)
            self.assertTrue(result["ok"], (k, result))
            self.assertEqual(result["passed"], len(task["cases"]))
            self.assertEqual(Path(lesson["path"]).read_text(), task["solution"])
        else:
            result = self.course.attempt(k, "submit", task["answer"], seconds=120)
            self.assertTrue(result["ok"], (k, result))
        self.assertEqual(self.course.lesson(k)["explain"], task["explain"])

    def test_entire_week_real_submissions_and_restart(self):
        self.assertEqual(len(DAYS), 7)
        self.assertEqual(len(CARDS), 28)
        self.assertEqual(self.course.state()["done"], 0)
        seen = set()
        for day in DAYS:
            self.course = self.reopen()
            self.assertEqual(self.course.state()["active"], day["day"])
            for block in (1, 2):
                tasks = [t for t in day["tasks"] if t["block"] == block]
                self.assertEqual(sum(t["minutes"] for t in tasks), 75)
                for task in tasks:
                    with self.subTest(day=day["day"], exercise=task["id"]):
                        self.assertEqual(self.course.state()["next"], task["id"])
                        self.assertTrue(task["theory"] and task["prompt"] and task["hints"])
                        self.submit_reference(task)
                        seen.add(task["id"])
            self.assertEqual(self.course.state()["done"], len(seen))
            if day["day"]==4:
                marks=self.course.state()["marks"]
                for index in range(1,9):
                    self.assertTrue(marks[f"C101.{index}"]["course"])
                self.assertNotIn("C102.1",marks)
            self.today += dt.timedelta(days=1)
        end = self.reopen().state()
        self.assertEqual(seen, set(TASKS))
        self.assertIsNone(end["next"])
        self.assertEqual(end["independent"], len(TASKS))
        self.assertEqual(end["attempts"], len(TASKS))
        self.assertEqual(end["due"], len(CARDS))
        self.assertLessEqual(len(end["queue"]), 8)
        for skill in {task["skill"] for task in TASKS.values()}:
            self.assertTrue(end["marks"][skill]["course"])

    def test_starters_fail_and_quiz_choices_are_distinct(self):
        for k, t in TASKS.items():
            with self.subTest(exercise=k):
                if t["kind"] == "code":
                    result = grade(t["starter"], t["cases"], t.get("harness", ""))
                    self.assertFalse(result["ok"], "The supplied starter already solves this exercise")
                else:
                    self.assertGreater(len(set(t["choices"])), 1)
                    self.assertEqual(len(set(t["choices"])), len(t["choices"]))
        for c in CARDS.values():
            self.assertGreater(len(set(c["choices"])), 1)
            self.assertEqual(len(set(c["choices"])), len(c["choices"]))

    def test_due_dates_follow_completed_study_days(self):
        tasks = DAYS[0]["tasks"]
        for task in tasks[:-1]:
            self.submit_reference(task)
        self.today += dt.timedelta(days=10)
        self.assertEqual(self.course.state()["active"], 1)
        self.assertIsNone(self.course.state()["upcoming"])
        self.submit_reference(tasks[-1])
        state = self.course.state()
        self.assertEqual(state["active"], 2)
        self.assertEqual(state["due"], 0)
        self.assertEqual(state["upcoming"], str(self.today + dt.timedelta(days=1)))
        self.today += dt.timedelta(days=4)  # miss three dates
        queue = self.reopen().state()["queue"]
        self.assertEqual(len(queue), 4)
        self.assertEqual(self.course.state()["active"], 2)
        for n, k in enumerate(queue):
            card = self.course.review(k)
            self.assertNotIn("answer", card)
            self.assertEqual(card["day"], 1)
            answer = (CARDS[k]["answer"] + (n == 0)) % len(card["choices"])
            outcome = self.course.review(k, answer)
            self.assertEqual(outcome["ok"], n != 0)
            self.assertEqual(outcome["due"], str(self.today + dt.timedelta(days=3 if n else 1)))
            with self.assertRaises(Problem):
                self.course.review(k, answer)
        self.assertEqual(self.course.state()["due"], 0)
        self.today += dt.timedelta(days=1)
        self.assertEqual(self.course.state()["queue"], [queue[0]])
        self.course.review(queue[0], CARDS[queue[0]]["answer"])
        self.today += dt.timedelta(days=2)
        self.assertEqual(set(self.reopen().state()["queue"]), set(queue[1:]))
        self.assertEqual(self.course.state()["reviews"], 5)
        # Follow the same card through the rest of its independent recall career.
        k = queue[1]
        for days in (7, 21, 60, 60):
            result = self.course.review(k, CARDS[k]["answer"])
            self.today += dt.timedelta(days=days)
            self.assertEqual(result["due"], str(self.today))

    def test_hints_assistance_and_submission_history(self):
        k = self.first["id"]
        next_id = DAYS[0]["tasks"][1]["id"]
        with self.assertRaises(Problem):
            self.course.lesson(next_id)
        with self.assertRaises(Problem):
            self.course.help(k, solution=True)
        initial = self.course.lesson(k)
        self.assertEqual(initial["hints"], [])
        hinted = self.course.help(k)
        self.assertEqual(hinted["hints"], self.first["hints"][:1])
        wrong = "int main(void) { return 0; }"
        fail = self.course.attempt(k, "submit", wrong, initial["revision"], 75)
        self.assertFalse(fail["ok"])
        self.assertEqual(self.course.state()["next"], k)
        self.assertEqual(self.course.help(k, solution=True)["solution"], self.first["solution"])
        lesson = self.reopen().lesson(k)
        self.assertEqual(lesson["previous"], fail)
        self.assertTrue(lesson["same"])
        self.assertTrue(self.course.attempt(k, "check", self.first["solution"], lesson["revision"])["ok"])
        self.assertEqual(self.course.state()["next"], k)
        self.assertTrue(self.course.attempt(k, "submit")["ok"])
        state = self.reopen().state()
        self.assertEqual(state["next"], next_id)
        self.assertEqual(state["attempts"], 3)
        self.assertEqual(state["independent"], 0)
        self.assertTrue(state["days"][0]["tasks"][0]["assisted"])
        self.assertTrue(state["marks"][self.first["skill"]]["assisted"])
        first = self.course.snapshot(state["history"][-1]["id"])
        self.assertEqual(first["seconds"], 75)
        self.assertEqual(first["answer"], wrong)
        self.assertEqual(first["result"], fail)

    def test_quiz_wrong_choice_and_bounds(self):
        for task in DAYS[0]["tasks"]:
            if task["kind"] == "quiz":
                break
            self.submit_reference(task)
        else:
            self.fail("Day one needs a quiz")
        k = task["id"]
        initial = self.course.state()["attempts"]
        for bad in (-1, len(task["choices"]), None, False, "0"):
            with self.assertRaises(Problem):
                self.course.attempt(k, "submit", bad)
        self.assertEqual(self.course.state()["attempts"], initial)
        wrong = (task["answer"] + 1) % len(task["choices"])
        r = self.course.attempt(k, "submit", wrong)
        self.assertFalse(r["ok"])
        self.assertNotIn("answer", r)
        self.assertNotIn("explain", r)
        snapshot = self.course.snapshot(self.course.state()["history"][0]["id"])
        self.assertEqual(snapshot["answer"],wrong)
        self.assertEqual(snapshot["result"]["choices"],task["choices"])
        self.assertEqual(self.course.state()["next"], k)
        self.submit_reference(task)

    def test_source_revision_conflict_preserves_disk(self):
        k = self.first["id"]
        data = self.course.lesson(k)
        path = Path(data["path"])
        self.assertTrue(path.is_relative_to(self.home))
        external = "/* edited in another program */\n" + self.first["solution"]
        path.write_text(external)
        with self.assertRaises(Conflict):
            self.course.attempt(k, "submit", "stale", data["revision"])
        self.assertEqual(self.course.state()["attempts"], 0)
        self.assertEqual(path.read_text(), external)
        self.assertEqual(self.reopen().lesson(k)["source"], external)
        self.assertTrue(self.course.attempt(k, "submit")["ok"])

    def test_experiments_use_the_same_file_without_credit(self):
        k = self.first["id"]
        start = self.course.lesson(k)
        example = '#include <stdio.h>\nint main(void) { puts("Try it"); putchar(getchar()); }'
        trial = self.course.try_input(k, example, start["revision"], "B")
        self.assertEqual(trial, {"output":"Try it\nB","diagnostics":"","error":""})
        self.assertEqual(self.course.lesson(k)["source"], example)
        self.assertEqual(self.course.state()["attempts"], 0)
        self.assertEqual(self.course.state()["done"], 0)
        with self.assertRaises(Conflict):
            self.course.try_input(k, self.first["solution"], start["revision"], "")
        with self.assertRaises(Problem):
            self.course.try_input(k, example, start["revision"], "a" * 8193)

    def test_marks_are_distinct_from_submission_evidence(self):
        skill = self.first["skill"]
        mark = {"level": 2, "when": 21100}
        self.course.map_marks({skill: mark})
        self.course.warmup(1)
        self.course.warmup(1)
        self.course.note(1, "A rejected group changes no seats.")
        state = self.reopen().state()
        self.assertEqual(state["marks"][skill], mark)
        self.assertTrue(state["days"][0]["warm"])
        self.assertFalse(state["days"][1]["warm"])
        self.assertEqual(state["days"][0]["note"], "A rejected group changes no seats.")
        self.assertEqual(state["done"], 0)
        self.assertEqual(state["independent"], 0)
        self.assertEqual(state["next"], self.first["id"])
        with self.assertRaises(Problem):
            self.course.map_marks({skill: None, "nonexistent": mark})
        self.assertEqual(self.course.state()["marks"][skill], mark)
        self.course.map_marks({skill: None})
        self.assertNotIn(skill, self.course.state()["marks"])

    def test_cli_and_dashboard_share_a_real_workspace(self):
        k = self.first["id"]
        server = make_server(port=0)
        self.addCleanup(server.server_close)
        worker = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        worker.start()
        self.addCleanup(worker.join, 2)
        self.addCleanup(server.shutdown)
        host, port = server.server_address
        self.assertEqual(host, "127.0.0.1")
        self.assertEqual(server.course.home, self.home)

        def request(route, payload=None, origin=True, status=200):
            conn = http.client.HTTPConnection(host, port, timeout=15)
            headers = {"Content-Type": "application/json", "X-Mastery": "week"}
            if origin:
                headers["Origin"] = f"http://{host}:{port}"
            try:
                body = json.dumps(payload) if payload is not None else None
                conn.request("POST" if body else "GET", route, body=body, headers=headers)
                response = conn.getresponse()
                data = json.loads(response.read())
                self.assertEqual(response.status, status, data)
                return data
            finally:
                conn.close()

        def cli(*args):
            result = subprocess.run([ROOT / "mastery", *args], capture_output=True, text=True,
                                    cwd=self.home, timeout=20)
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            return result.stdout

        self.assertIn(k, cli("today"))
        self.assertIn(self.first["title"], cli("start"))
        data = request("/api/lesson/" + k)
        self.assertEqual(Path(data["path"]).read_text(), data["starter"])
        payload = dict(id=k, source=self.first["solution"], revision=data["revision"])
        request("/api/save", payload, origin=False, status=403)
        self.assertEqual(Path(data["path"]).read_text(), data["starter"])
        request("/api/save", payload)
        request("/api/save", dict(payload, source="stale draft"), status=409)
        cli("check")
        self.assertEqual(request("/api/state")["next"], k)
        result = request("/api/grade", dict(id=k, mode="submit"))
        self.assertTrue(result["ok"], result)
        state = request("/api/state")
        self.assertEqual(state["attempts"], 2)
        self.assertEqual(state["done"], 1)
        self.assertIn(state["next"], cli("today"))
        snapshot = request("/api/attempt/" + str(state["history"][0]["id"]))
        self.assertEqual(snapshot["answer"], self.first["solution"])


if __name__ == "__main__":
    unittest.main()
