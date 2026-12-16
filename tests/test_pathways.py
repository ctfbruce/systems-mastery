"""Real sandbox submissions on throwaway profiles, with a controllable study date."""
import datetime as dt
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import missteps
import pathways
import recognition
import studio
from catalogue import SKILLS
from training import CARDS, CATALOGUE, DAYS, TASKS, Conflict, Course, Problem
from week.challenges import CHECKS


class Profile(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(prefix="mastery-pathways-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "learner"
        env = patch.dict(os.environ, MASTERY_HOME=str(self.home))
        env.start()
        self.addCleanup(env.stop)
        self.today = dt.date(2026, 12, 16)
        self.reopen()

    def reopen(self):
        self.course = Course(self.home, clock=lambda: self.today)

    def rows(self, sql, args=()):
        with self.course.db() as db:
            return [tuple(r) for r in db.execute(sql, args)]

    def routes(self):
        return [item["route"] for item in self.course.programme()["picks"]]

    def begin(self, key):
        number = studio.begin(self.course, {"id": key})["id"]
        return studio.view(self.course, number)

    def act(self, view, op, **params):
        request = dict(draft=view["draft"], revision=view["revision"], op=op, **params)
        result = studio.update(self.course, request)
        return studio.view(self.course, view["draft"]) if op == "save" else result

    def solve(self, view):
        task = CATALOGUE[view["id"]]
        saved = self.act(view, "save", source=task["solution"])
        result = self.act(saved, "submit")
        report = result["outcome"]
        self.assertTrue(result["done"] and report["ok"], (view["id"], report))
        self.assertEqual(report["passed"], len(task["cases"]))
        return result

    def guided(self, key):
        task = TASKS[key]
        lesson = self.course.lesson(key)
        self.assertFalse(lesson["done"])
        self.assertNotIn("solution", lesson)
        self.assertNotIn("answer", lesson)
        if task["kind"] == "code":
            result = self.course.attempt(key, "submit", task["solution"], lesson["revision"])
        else:
            result = self.course.attempt(key, "submit", task["answer"])
        self.assertTrue(result["ok"], (key, result))


class PathwayTests(Profile):
    def test_week_with_all_seven_shortcuts_then_changed_problems(self):
        """Taking a shortcut must leave every unrelated lesson and recall date intact."""
        self.assertEqual([c["day"] for c in CHECKS], list(range(1, 8)))
        optional, passed = set(), set()
        self.assertEqual(self.course.state()["total"], len(TASKS))
        self.assertIn("challenge/1", self.routes())
        with self.assertRaises(Problem):
            self.begin("placement-2")
        for day in DAYS:
            d = day["day"]
            key = f"placement-{d}"
            with self.subTest(day=d):
                current = self.begin(key)
                self.assertEqual(self.begin(key)["draft"], current["draft"])
                for hidden in ("cases", "solution", "answer", "prediction", "explain"):
                    self.assertNotIn(hidden, current)
                self.assertFalse(current["attempted"])
                solved = self.solve(current)
                report = solved["outcome"]
                snapshot = self.course.snapshot(report["attempt"])
                self.assertTrue(snapshot["verified"] and snapshot["counted"])
                self.assertEqual(snapshot["mode"], "practice")
                self.assertEqual(snapshot["answer"], CATALOGUE[key]["solution"])
                eligible = set(CATALOGUE[key]["replaces"])
                self.assertLessEqual(eligible, {t["id"] for t in day["tasks"]})
                self.assertEqual(set(report["optional"]), eligible)
                optional.update(eligible)
                self.reopen()
                state = self.course.state()
                lesson = state["days"][d - 1]
                self.assertEqual(lesson["placement"]["draft"], solved["draft"])
                self.assertEqual(lesson["placement"]["scheduled"], str(self.today + dt.timedelta(days=7)))
                self.assertFalse(lesson["placement"]["due"])
                self.assertEqual({t["id"] for t in lesson["tasks"] if t["optional"]}, eligible)
                self.assertEqual(state["done"], len(passed))
                self.assertEqual(state["optional"], len(optional))
                self.assertFalse(any(t["ready"] for t in lesson["practice"]))
                self.assertEqual(len(self.rows("SELECT card FROM reviews")), 4 * (d - 1))
                for task in day["tasks"]:
                    if task["id"] in eligible:
                        continue
                    self.assertEqual(self.course.state()["next"], task["id"])
                    self.guided(task["id"])
                    passed.add(task["id"])
                state = self.course.state()
                self.assertTrue(all(t["ready"] for t in state["days"][d - 1]["practice"]))
                tomorrow = str(self.today + dt.timedelta(days=1))
                reviews = {k: due for k, due in self.rows("SELECT card,due FROM reviews")}
                self.assertEqual({k for k, q in CARDS.items() if q["day"] == d},
                                 {k for k, due in reviews.items() if due == tomorrow})
                self.assertEqual(state["done"], state["independent"])
                self.today += dt.timedelta(days=1)

        state = self.course.state()
        self.assertIsNone(state["next"])
        self.assertEqual(passed | optional, set(TASKS))
        self.assertFalse(passed & optional)
        self.assertEqual(state["due"], 28)
        self.assertEqual(len(state["queue"]), 8)
        self.assertEqual(state["labsDone"], 0)
        self.assertEqual(self.rows("SELECT count(*) FROM placements"), [(7,)])
        self.assertNotIn("C101.1", state["marks"])
        self.assertEqual({k for k, in self.rows("SELECT exercise FROM attempts WHERE mode='submit'")}, passed)
        returns_start = self.today
        for d in range(1, 8):
            self.today = returns_start + dt.timedelta(days=d - 1)
            with self.subTest(return_day=d):
                slot = self.course.state()["days"][d - 1]["placement"]
                self.assertEqual(slot["scheduled"], str(self.today))
                self.assertTrue(slot["due"])
                self.assertIn(f"return/{d}", self.routes())
                if d < 7:
                    with self.assertRaises(Problem):
                        self.begin(f"revisit-{d+1}")
                key = slot["review"]
                view = self.begin(key)
                self.assertEqual(self.begin(key)["draft"], view["draft"])
                self.assertTrue(view["blind"])
                self.assertFalse(view["skill"])
                self.assertNotIn("solution", view)
                self.assertEqual(view["returnDay"], d)
                self.assertNotEqual(view["prompt"], CATALOGUE[f"placement-{d}"]["prompt"])
                finished = self.solve(view)
                self.assertFalse(finished["outcome"]["assisted"])
                self.assertIn(("transfer",), self.rows(
                    "SELECT dimension FROM facets WHERE attempt=?", (finished["outcome"]["attempt"],)))
                self.reopen()
                slot = self.course.state()["days"][d - 1]["placement"]
                self.assertTrue(slot["retained"])
                self.assertFalse(slot["due"])
                with self.assertRaises(Problem):
                    self.begin(key)
        self.assertEqual(self.course.state()["done"], len(passed))
        self.assertEqual(self.course.state()["optional"], len(optional))
        self.assertEqual(self.course.state()["due"], 28)

    def test_check_only_then_optional_revisit_preserves_learner_file_and_counts(self):
        original = self.course.lesson("first-score")
        source = "/* my own start */\n" + original["source"]
        self.course.save("first-score", source, original["revision"])
        current = self.begin("placement-1")
        saved = self.act(current, "save", source=CATALOGUE["placement-1"]["solution"])
        with self.assertRaises(Conflict):
            self.act(current, "save", source="old editor")
        run = self.act(saved, "run", stdin="92 12")
        self.assertEqual(run["output"], "92 104 92 1\n")
        self.assertEqual(self.course.state()["attempts"], 0)
        trial = self.act(saved, "check")
        self.assertTrue(trial["outcome"]["ok"])
        self.assertFalse(trial["done"])
        self.assertFalse(self.course.snapshot(trial["outcome"]["attempt"])["counted"])
        self.assertEqual(self.course.state()["next"], "first-score")
        self.assertEqual(self.rows("SELECT * FROM placements"), [])
        solved = self.act(trial, "submit")
        self.assertEqual(self.course.state()["next"], "first-diagnostic")
        self.assertEqual(self.course.state()["optional"], 3)
        with self.assertRaises(Conflict):
            self.act(solved, "submit")
        with self.assertRaises(Problem):
            self.course.lesson("free-rows")
        with self.assertRaises(Problem):
            self.course.help("first-score", solution=True)
        self.assertEqual(self.course.lesson("first-score")["source"], source)
        self.guided("first-score")
        state = self.course.state()
        self.assertEqual((state["next"], state["optional"], state["done"]), ("first-diagnostic", 2, 1))
        self.assertTrue(state["days"][0]["tasks"][0]["done"])
        self.assertFalse(state["days"][0]["tasks"][0]["optional"])
        self.assertEqual(self.rows("SELECT count(*) FROM placements"), [(1,)])
        self.assertEqual(self.rows("SELECT card FROM reviews"), [])

    def test_already_completed_tasks_survive_late_diagnostic(self):
        self.guided("first-score")
        before = self.course.state()
        result = self.solve(self.begin("placement-1"))
        self.assertEqual(set(result["outcome"]["optional"]), {"two-counts", "admit-one"})
        self.assertEqual(self.course.state()["done"], before["done"])
        self.assertEqual(self.course.snapshot(before["history"][0]["id"])["answer"],
                         TASKS["first-score"]["solution"])

    def test_hints_require_attempt_then_prediction_and_assisted_pass_cannot_skip(self):
        draft = self.begin("placement-1")
        for op in ("hint", "reveal"):
            with self.assertRaises(Problem):
                self.act(draft, op)
        broken = self.act(draft, "save", source="int main(void) { return 0; }")
        failed = self.act(broken, "submit")
        self.assertFalse(failed["done"])
        self.assertTrue(failed["attempted"])
        self.assertNotIn("investigate", failed["outcome"])
        first = self.act(failed, "hint")
        self.assertEqual(len(first["hints"]), 1)
        self.assertIn("question", first["placement"])
        self.assertNotIn("answer", first["placement"])
        for invalid in (None, 42, "  ", "x" * 101):
            with self.assertRaises(Problem):
                self.act(first, "hint", prediction=invalid)
        second = self.act(first, "hint", prediction="   4   7  4 1 ")
        self.assertTrue(second["placement"]["matched"])
        self.assertEqual(second["placement"]["answer"], "4 7 4 1")
        self.assertNotIn("solution", second)
        self.reopen()
        self.assertEqual(self.begin("placement-1")["placement"], second["placement"])
        revealed = self.act(second, "reveal")
        self.assertEqual(revealed["solution"], CATALOGUE["placement-1"]["solution"])
        solved = self.solve(revealed)
        self.assertTrue(solved["outcome"]["assisted"])
        state = self.course.state()
        self.assertEqual((state["next"], state["done"], state["optional"]), ("first-score", 0, 0))
        self.assertEqual(self.rows("SELECT * FROM reviews"), [])
        self.assertNotIn("challenge/1", self.routes())

    def test_expired_diagnostic_cannot_change_the_next_day(self):
        stale = self.begin("placement-1")
        for task in DAYS[0]["tasks"]:
            self.guided(task["id"])
        before = self.course.state()
        self.assertEqual(before["active"], 2)
        self.solve(stale)
        after = self.course.state()
        self.assertEqual((after["next"], after["done"], after["optional"]),
                         (before["next"], before["done"], 0))
        self.assertEqual(self.rows("SELECT * FROM placements"), [])
        self.assertEqual(len(self.rows("SELECT * FROM reviews")), 4)
        with self.assertRaises(Problem):
            self.begin("placement-1")

    def test_frozen_diagnostic_cannot_cover_a_revised_version(self):
        key = "placement-1"
        draft = self.begin(key)
        task = CATALOGUE[key]
        with patch.dict(CATALOGUE, {key: dict(task, version=task["version"] + 1)}):
            finished = self.solve(draft)
        self.assertEqual(finished["version"], task["version"])
        self.assertEqual(self.course.state()["optional"], 0)
        self.assertEqual(self.rows("SELECT * FROM placements"), [])

    def test_bridges_link_only_to_counted_independent_demonstrations(self):
        def link():
            with self.course.db() as db:
                return next(x for x in pathways.connections(db, "A101") if x["from"] == "C101.4")

        self.assertNotIn("attempt", link())
        task = CATALOGUE["placement-1"]
        draft = self.act(self.begin(task["id"]), "save", source=task["solution"])
        checked = self.act(draft, "check")
        self.assertNotIn("attempt", link())
        hint = self.act(checked, "hint")
        wrong = self.act(hint, "hint", prediction="4 7 7 0")
        self.assertFalse(wrong["placement"]["matched"])
        assisted = self.act(wrong, "submit")
        self.assertTrue(assisted["outcome"]["assisted"])
        self.assertNotIn("attempt", link())
        independent = self.solve(self.begin("admit-one"))
        self.assertEqual(link()["attempt"], independent["outcome"]["attempt"])
        self.assertEqual(link()["dimension"], "implementation")

    def test_assisted_return_stays_due_until_a_new_independent_submission(self):
        self.solve(self.begin("placement-1"))
        self.today += dt.timedelta(days=6)
        with self.assertRaises(Problem):
            self.begin("revisit-1")
        self.today += dt.timedelta(days=1)
        hinted = self.act(self.begin("revisit-1"), "hint")
        aided = self.solve(hinted)
        self.assertTrue(aided["outcome"]["assisted"])
        self.assertTrue(self.course.state()["days"][0]["placement"]["due"])
        clean = self.begin("revisit-1")
        self.assertNotEqual(aided["draft"], clean["draft"])
        self.assertFalse(clean["hints"])
        self.solve(clean)
        placement = self.course.state()["days"][0]["placement"]
        self.assertTrue(placement["returned"])
        self.assertFalse(placement["due"])
        self.assertFalse(placement["retained"])
        self.assertEqual(self.rows("SELECT attempt FROM facets WHERE dimension='transfer'"), [])


class RecognitionTests(Profile):
    def change(self, op, **fields):
        return recognition.change(self.course, dict(op=op, **fields))

    def choose(self, question, correct):
        key = next(c for c in pathways.bank("recognition") if c["prompt"] == question["prompt"])
        index = question["choices"].index(key["choices"][key["answer"]])
        if not correct:
            index = (index + 1) % len(question["choices"])
        result = self.change("answer", id=question["id"], choice=index)
        self.assertEqual(result["ok"], correct)
        self.assertEqual(result["example"], key["example"])
        self.assertEqual(result["why"], key["why"])
        self.assertEqual(result["skill"], key["skill"])
        return result

    def test_bank_has_four_unique_options_valid_skills_and_a_single_key(self):
        cards = pathways.bank("recognition")
        self.assertGreaterEqual(len(cards), 36)
        self.assertEqual(len({c["id"] for c in cards}), len(cards))
        self.assertEqual(len({c["prompt"] for c in cards}), len(cards))
        for c in cards:
            with self.subTest(card=c["id"]):
                self.assertIn(c["skill"], SKILLS)
                self.assertEqual(len(c["choices"]), 4)
                self.assertEqual(len(set(c["choices"])), 4)
                self.assertIs(type(c["answer"]), int)
                self.assertIn(c["answer"], range(4))
                for field in ("prompt", "follow", "why", "example"):
                    self.assertTrue(c[field].strip())

    def test_prediction_before_options_explanation_after_answer_only(self):
        self.assertIn("recognition", self.routes())
        with patch("recognition.time.time", return_value=1_000):
            first = self.change("start")
        self.assertEqual(self.change("start", mix=True), first)
        self.assertEqual(recognition.overview(self.course)["current"], first)
        hidden = {"choices", "answer", "choice", "example", "why", "ok", "skill", "name"}
        self.assertFalse(hidden.intersection(first))
        self.assertTrue(first["prompt"] and first["follow"])
        num = first["id"]
        with self.assertRaises(Conflict):
            self.change("answer", id=num, choice=0)
        for stale in (True, str(num), float(num), num + 1):
            with self.assertRaises(Conflict):
                self.change("predict", id=stale, text="Stale tab")
        for text in (False, None, "", " ", "x" * 1201):
            with self.assertRaises(Problem):
                self.change("predict", id=num, text=text)
        question = self.change("predict", id=num, text="  My idea.  ")
        self.assertEqual(question["prediction"], "My idea.")
        self.assertEqual(len(question["choices"]), 4)
        self.assertFalse((hidden - {"choices"}).intersection(question))
        self.reopen()
        self.assertEqual(recognition.overview(self.course)["current"], question)
        with self.assertRaises(Conflict):
            self.change("predict", id=num, text="Second thought")
        for bad in (True, "1", 1.0, -1, 4):
            with self.assertRaises(Problem):
                self.change("answer", id=num, choice=bad)
        with patch("recognition.time.time", return_value=1_137):
            result = self.choose(question, True)
        self.assertTrue(result["skill"].startswith("C101."))
        self.assertEqual(result["choice"], result["answer"])
        self.assertEqual(result["elapsed"], 137)
        self.assertEqual(self.rows("SELECT kind,seconds FROM activity"), [("Recognition", 90)])
        self.assertNotIn("recognition", self.routes())
        self.assertIsNone(recognition.overview(self.course)["current"])
        self.assertEqual(recognition.overview(self.course)["history"], [result])
        self.assertEqual(self.course.state()["attempts"], 0)
        self.assertEqual(self.course.state()["next"], "first-score")
        with self.assertRaises(Conflict):
            self.change("answer", id=num, choice=0)
        self.today += dt.timedelta(days=1)
        self.assertIn("recognition", self.routes())
        follow = self.change("start")
        with self.assertRaises(Conflict):
            self.change("answer", id=num, choice=0)
        self.assertEqual(recognition.overview(self.course)["current"], follow)

    def test_miss_returns_tomorrow_before_unseen_and_correct_rounds_space_out(self):
        first = self.change("start")
        answer = self.change("predict", id=first["id"], text="Guess")
        wrong = self.choose(answer, False)
        self.assertNotEqual(wrong["answer"], wrong["choice"])
        more = self.change("start")
        self.assertNotEqual(first["prompt"], more["prompt"])
        self.choose(self.change("predict", id=more["id"], text="Try again"), True)
        self.today += dt.timedelta(days=1)
        retry = self.change("start")
        self.assertEqual(first["prompt"], retry["prompt"])
        self.assertNotIn("choices", retry)
        self.assertIsNone(retry["prediction"])
        self.choose(self.change("predict", id=retry["id"], text="Changed approach"), True)
        card = {"id": "fixture"}
        history = {"fixture": []}
        day = self.today
        for interval in (1, 3, 7, 21, 60, 60):
            for _ in range(5):
                history["fixture"].insert(0, {"ok": True, "day": str(day)})
                self.assertEqual(recognition.due(card, history, day), -interval)
            cutoff = day + dt.timedelta(days=interval)
            history["fixture"].insert(0, {"ok": True, "day": str(cutoff - dt.timedelta(days=1))})
            self.assertEqual(recognition.due(card, history, cutoff), 0)
            self.assertEqual(recognition.due(card, history, cutoff - dt.timedelta(days=1)), -1)
            day = cutoff
        # A miss, even during early extra practice, must survive same-day repairs.
        for ok in [False, True, True, True]:
            history["fixture"].insert(0, {"ok": ok, "day": str(day)})
            self.assertEqual(recognition.due(card, history, day), -1)

    def test_mixed_topics_require_explicit_request(self):
        cards = pathways.bank("recognition")
        core = next(c for c in cards if c["skill"].startswith("C101."))
        harder = next(c for c in cards if c["skill"].startswith("H126."))
        with patch.object(recognition, "bank", return_value=[core, harder]):
            first = self.change("start", mix="true")
            self.assertEqual(first["prompt"], core["prompt"])
            self.choose(self.change("predict", id=first["id"], text="Answer"), True)
            mixed = self.change("start", mix=True)
            self.assertEqual(mixed["prompt"], harder["prompt"])
            self.assertNotIn("skill", mixed)
            self.assertNotIn("choices", mixed)


class DiagnosisTests(Profile):
    def test_reduced_counterexample_and_recurrence_need_real_observations(self):
        key = "repair-round"
        draft = self.begin(key)
        invalid = self.act(draft, "save", source="int solve(int n) { return n/6 }")
        failed = self.act(invalid, "check")
        self.assertTrue(failed["outcome"]["diagnostics"])
        self.assertNotIn("investigate", failed["outcome"])
        self.assertFalse(self.rows("SELECT * FROM diagnostic_signals"))
        wrong = self.act(failed, "save", source="int solve(int n) { return n/6; }")
        trial = self.act(wrong, "check")
        report = trial["outcome"]
        self.assertFalse(report["ok"])
        self.assertEqual(report["investigate"], missteps.QUESTIONS["round"][1])
        self.assertEqual(report["reduced"], {"input": "1", "expected": "1", "actual": "0\n"})
        self.assertEqual(self.course.snapshot(report["attempt"])["result"]["investigate"],
                         report["investigate"])
        repeated = self.act(trial, "submit")
        self.assertFalse(self.course.state()["patterns"])
        self.today += dt.timedelta(days=1)
        later = self.act(repeated, "check")
        patterns = self.course.state()["patterns"]
        self.assertEqual(len(patterns), 1)
        pattern = patterns[0]
        self.assertEqual((pattern["count"], pattern["id"]), (2, key))
        self.assertEqual(pattern["attempts"], [later["outcome"]["attempt"], repeated["outcome"]["attempt"]])
        hinted = self.act(later, "hint")
        self.solve(hinted)
        self.assertTrue(self.course.state()["patterns"])
        self.solve(self.begin(key))
        self.assertFalse(self.course.state()["patterns"])

    def test_week_and_diagnostic_feed_the_same_observed_boundary_pattern(self):
        original = TASKS["admit-one"]["solution"]
        wrong = original.replace("proposed > 100", "proposed >= 100")
        self.assertNotEqual(wrong, original)
        for task in DAYS[0]["tasks"]:
            if task["id"] == "admit-one":
                break
            self.guided(task["id"])
        result = self.course.attempt("admit-one", "check", wrong,
                                     self.course.lesson("admit-one")["revision"])
        self.assertEqual(result["investigate"], missteps.QUESTIONS["edge"][1])
        current = self.begin("placement-1")
        diagnostic = CATALOGUE["placement-1"]["solution"].replace("proposed > 100", "proposed >= 100")
        wrong = self.act(current, "save", source=diagnostic)
        failed = self.act(wrong, "submit")
        self.assertFalse(failed["outcome"]["ok"])
        self.assertEqual(failed["outcome"]["investigate"], result["investigate"])
        self.assertEqual(self.course.state()["patterns"][0]["count"], 2)
        self.assertEqual(self.course.state()["next"], "admit-one")

    def test_wrong_answer_signatures_and_negative_controls(self):
        cases = [
            ("commit-count", "5 2 6", "0 5", "0 7", "commit"),
            ("stream-total", "1 0 -1", "3 0", "1 1", "zero"),
            ("first-refusal", "2 2 1 1", "1", "2", "first"),
            ("field-boundaries", "a,bc", "0 1\n2 2\n", "0 1\n", "tail"),
            ("safe-lookup", "8", "OUT", "\0\n", "length"),
            ("sparse-mask", "2 2 0 2 2 0", "2 0", "2 2", "sets"),
            ("last-slot", "4 2 1 2 2 9", "3", "1", "ties"),
        ]
        for key, inp, expected, actual, family in cases:
            with self.subTest(task=key):
                case = dict(input=inp, expected=expected, actual=actual)
                self.assertEqual(missteps.family(key, case), family)
                self.assertIsNone(missteps.family(key, dict(case, actual=expected)))
                self.assertIsNone(missteps.family(key, dict(case, actual="unrelated")))
                timeout = {"ok": False, "results": [dict(case, reason="Time limit reached")]}
                self.assertIsNone(missteps.observe(None, CATALOGUE[key], timeout))
                self.assertNotIn("investigate", timeout)
