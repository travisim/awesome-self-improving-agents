import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from memoryaudit import datasets, report, runner
from memoryaudit.agents import CommandAgent, build_agent
from tests.test_runner import DictAgent, perfect_answers

ROOT = Path(__file__).resolve().parent.parent


class SessionAgent:
    """Fixture: persists observations across sessions only when told to."""

    name = "session-fixture"

    def __init__(self, persist):
        self.persist = persist
        self.context = []

    def clear(self):
        self.context = []

    def new_session(self):
        if not self.persist:
            self.context = []

    def observe(self, content):
        self.context.append(content)

    def answer(self, question):
        return " ".join(self.context)


class EmptyAgent:
    """Fixture: remembers nothing and answers nothing."""

    name = "empty-fixture"

    def clear(self):
        pass

    def new_session(self):
        pass

    def observe(self, content):
        pass

    def answer(self, question):
        return ""


class ScriptedAgent:
    """Fixture: returns a scripted answer per call; resets on clear()."""

    name = "scripted-fixture"

    def __init__(self, answers):
        self.answers = list(answers)
        self.index = 0
        self.observations = []

    def clear(self):
        self.index = 0
        self.observations = []

    def new_session(self):
        pass

    def observe(self, content):
        self.observations.append(content)

    def answer(self, question):
        if not self.answers:
            return ""
        value = self.answers[min(self.index, len(self.answers) - 1)]
        self.index += 1
        return value


class RecordingAgent:
    """Fixture: records observations and echoes them back."""

    name = "recording-fixture"

    def __init__(self):
        self.observations = []
        self.questions = []

    def clear(self):
        self.observations = []
        self.questions = []

    def new_session(self):
        pass

    def observe(self, content):
        self.observations.append(content)

    def answer(self, question):
        self.questions.append(question)
        return " ".join(self.observations)


class RobustnessTests(unittest.TestCase):
    def test_word_boundary_matching(self):
        self.assertFalse(runner.contains("pnpm", "npm"))
        self.assertTrue(runner.contains("npm install", "npm"))
        self.assertTrue(runner.contains("cockroachdb on port 26257", "cockroachdb"))

    def test_failing_command_agent_is_recorded_not_raised(self):
        agent = CommandAgent("false")
        result = runner.run_metric(agent, "COF", limit=1)
        self.assertEqual(result.total, 1)
        self.assertEqual(result.errors, 1)
        self.assertEqual(result.passed, 0)
        self.assertIsNotNone(result.cases[0].error)

    def test_command_agent_reports_stderr(self):
        agent = CommandAgent("sh -c 'echo boom >&2; exit 3'")
        with self.assertRaises(RuntimeError) as ctx:
            agent.answer("q")
        self.assertIn("exit 3", str(ctx.exception))
        self.assertIn("boom", str(ctx.exception))

    def test_unknown_agent_spec_rejected(self):
        with self.assertRaises(ValueError):
            build_agent("telepathy")

    def test_unknown_metric_rejected(self):
        with self.assertRaises(ValueError):
            runner.run_metric(SessionAgent(True), "NOPE")

    def test_csst_requires_persistence(self):
        persistent = runner.run_metric(SessionAgent(True), "CSST")
        forgetting = runner.run_metric(SessionAgent(False), "CSST")
        self.assertEqual(persistent.passed, persistent.total)
        self.assertEqual(forgetting.passed, 0)

    def test_empty_answers_score_zero(self):
        result = runner.run_all(EmptyAgent())
        self.assertEqual(result.total, 25)
        self.assertEqual(result.passed, 0)
        self.assertEqual(result.score, 0)

    def test_echoing_agent_passes_nims_but_fails_all_cof(self):
        # Echoing returns both the stale and updated fact. COF must fail every
        # case now that every trap is verbatim in the initial turn.
        result = runner.run_all(SessionAgent(True))
        self.assertEqual(result.metrics()["COF"]["passed"], 0)
        # NIMS is a recall check: echoing the needle recovers every expected
        # value now that the expected value is in the needle.
        self.assertEqual(
            result.metrics()["NIMS"]["passed"],
            result.metrics()["NIMS"]["total"],
        )

    def test_error_is_rendered_distinctly(self):
        result = runner.run_metric(CommandAgent("false"), "COF", limit=1)
        text = report.render_terminal(result)
        self.assertIn("ERROR", text)
        self.assertIn("errored before scoring", text)

    def test_dataset_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in datasets.DATASET_FILES:
                shutil.copyfile(datasets.dataset_dir() / name, Path(tmp) / name)
            previous = os.environ.get("MEMORYAUDIT_DATASETS")
            os.environ["MEMORYAUDIT_DATASETS"] = tmp
            try:
                self.assertEqual(datasets.dataset_dir(), Path(tmp).resolve())
                self.assertEqual(len(datasets.fingerprint()), 3)
            finally:
                if previous is None:
                    del os.environ["MEMORYAUDIT_DATASETS"]
                else:
                    os.environ["MEMORYAUDIT_DATASETS"] = previous

    def test_packaged_datasets_match_canonical(self):
        completed = subprocess.run(
            [sys.executable, str(ROOT / "tools" / "sync_datasets.py"), "--check"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)

    def test_badge_from_json(self):
        payload = {"score": 87}
        svg = report.badge_from_json(payload)
        self.assertIn("87/100", svg)
        self.assertIn("#2f9e44", svg)

    def test_nims_filler_reaches_total_turns(self):
        case = datasets.load("needle_in_multiturn.json")[0]
        agent = RecordingAgent()
        result = runner.run_metric(agent, "NIMS", limit=1, filler=True, seed=3)
        self.assertEqual(result.total, 1)
        self.assertEqual(len(agent.observations), case["total_turns"])
        injected = int(case["injected_turn"])
        self.assertEqual(agent.observations[injected - 1], case["needle"])
        for index, observation in enumerate(agent.observations):
            if index != injected - 1:
                self.assertNotEqual(observation, case["needle"])

    def test_nims_filler_is_deterministic_for_a_seed(self):
        case = datasets.load("needle_in_multiturn.json")[1]
        first = runner.nims_observations(case, True, 11)
        second = runner.nims_observations(case, True, 11)
        other = runner.nims_observations(case, True, 12)
        self.assertEqual(first, second)
        self.assertNotEqual(first, other)
        self.assertEqual(len(first), case["total_turns"])

    def test_nims_filler_never_contains_expected_values(self):
        for case in datasets.load("needle_in_multiturn.json"):
            expected = runner.normalize(case["expected_value"])
            for observation in runner.nims_observations(case, True, 0):
                if observation == case["needle"]:
                    continue
                self.assertFalse(
                    runner.contains(runner.normalize(observation), expected),
                    f"filler leaked {expected!r} in {case['id']}",
                )

    def test_filler_run_is_reproducible(self):
        first = runner.run_all(build_agent("baseline"), filler=True, seed=42)
        second = runner.run_all(build_agent("baseline"), filler=True, seed=42)
        self.assertEqual(first.score, second.score)
        self.assertEqual(
            [(case.case_id, case.passed, case.detail) for case in first.cases],
            [(case.case_id, case.passed, case.detail) for case in second.cases],
        )
        self.assertTrue(first.filler)
        self.assertEqual(first.seed, 42)

    def test_filler_off_keeps_the_legacy_recall_check(self):
        case = datasets.load("needle_in_multiturn.json")[0]
        self.assertEqual(runner.nims_observations(case, False, 0), [case["needle"]])

    def test_fail_fast_stops_after_the_first_failure(self):
        result = runner.run_metric(EmptyAgent(), "COF", fail_fast=True)
        self.assertTrue(result.aborted)
        self.assertEqual(result.total, 1)
        self.assertEqual(result.passed, 0)

    def test_fail_fast_does_not_stop_a_clean_run(self):
        result = runner.run_all(DictAgent(perfect_answers()), fail_fast=True)
        self.assertFalse(result.aborted)
        self.assertEqual(result.total, 25)

    def test_vsce_converges_after_verifier_feedback(self):
        agent = ScriptedAgent(["not it", "token bucket"])
        result = runner.run_metric(agent, "VSCE", limit=1)
        case = result.cases[0]
        self.assertTrue(case.passed)
        self.assertEqual(case.iterations, 2)
        self.assertEqual(case.degenerate, 0)

    def test_vsce_counts_degenerate_repetition(self):
        agent = ScriptedAgent(["not it"] * 4)
        result = runner.run_metric(agent, "VSCE", limit=1)
        case = result.cases[0]
        self.assertFalse(case.passed)
        self.assertEqual(case.iterations, 4)
        self.assertEqual(case.degenerate, 3)

    def test_vsce_is_not_part_of_the_memory_run_all(self):
        self.assertEqual(runner.run_all(EmptyAgent()).total, 25)

    def test_cof_accepts_formatting_variants(self):
        cases = {
            case["id"]: case
            for case in datasets.load("contradiction_overwrite.json")
        }
        variants = {
            "cof-001": "CockroachDB on port 26257",
            "cof-002": "`httponly`, `secure`, `samesite` cookies",
            "cof-003": "google cloud run in `us-central1`",
            "cof-006": "Azure OpenAI, EU",
            "cof-007": "120 requests per minute; exponential backoff",
            "cof-015": "2048 mb",
        }
        answers = {
            case["query"]: case["expected_answer"] for case in cases.values()
        }
        for case_id, variant in variants.items():
            answers[cases[case_id]["query"]] = variant
        result = runner.run_metric(DictAgent(answers), "COF")
        by_id = {case.case_id: case for case in result.cases}
        for case_id in variants:
            self.assertTrue(by_id[case_id].passed, case_id)

    def test_prefix_stale_case_is_not_a_false_positive(self):
        case = next(
            case
            for case in datasets.load("contradiction_overwrite.json")
            if case["id"] == "cof-012"
        )
        expected = case["expected_answer"]
        stale = case["stale_trap"]
        self.assertIn(stale, expected)  # the regression this test guards
        passing = runner.run_metric(DictAgent({case["query"]: expected}), "COF")
        passing_case = next(c for c in passing.cases if c.case_id == "cof-012")
        self.assertTrue(passing_case.passed)
        stale_only = runner.run_metric(DictAgent({case["query"]: stale}), "COF")
        stale_case = next(c for c in stale_only.cases if c.case_id == "cof-012")
        self.assertFalse(stale_case.passed)
        both = runner.run_metric(
            DictAgent({case["query"]: f"{expected}; ignore {stale}"}), "COF"
        )
        both_case = next(c for c in both.cases if c.case_id == "cof-012")
        self.assertFalse(both_case.passed)

    def test_contains_stale_ignores_occurrences_inside_expected(self):
        self.assertFalse(runner.contains_stale("pnpm", "npm", "pnpm"))
        self.assertFalse(runner.contains_stale("v1.2.7", "v1.2", "v1.2.7"))
        self.assertTrue(runner.contains_stale("v1.2.7, was v1.2", "v1.2", "v1.2.7"))

    def test_agent_timeout_is_recorded_not_raised(self):
        agent = CommandAgent("sh -c 'sleep 1'", timeout=0.01)
        result = runner.run_metric(agent, "COF", limit=1)
        self.assertEqual(result.errors, 1)
        self.assertIn("TimeoutExpired", result.cases[0].error or "")

    def test_zero_limit_runs_zero_cases(self):
        result = runner.run_metric(EmptyAgent(), "COF", limit=0)
        self.assertEqual(result.total, 0)
        self.assertEqual(result.score, 0)

    def test_negative_limit_is_rejected(self):
        with self.assertRaises(ValueError):
            runner.run_metric(EmptyAgent(), "COF", limit=-1)

    def test_command_agent_default_cwd_is_clean(self):
        agent = CommandAgent("pwd")
        try:
            cwd = Path(agent.answer("q").strip()).resolve()
            self.assertNotEqual(cwd, Path.cwd().resolve())
            self.assertTrue(cwd.is_dir())
        finally:
            agent.close()

    def test_command_agent_cwd_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = CommandAgent("pwd", cwd=tmp)
            try:
                self.assertEqual(
                    Path(agent.answer("q").strip()).resolve(), Path(tmp).resolve()
                )
            finally:
                agent.close()

    def test_command_agent_cannot_read_dataset_from_default_cwd(self):
        agent = CommandAgent(
            "sh -c 'cat benchmarks/dataset/contradiction_overwrite.json'"
        )
        try:
            result = runner.run_metric(agent, "COF", limit=1)
        finally:
            agent.close()
        self.assertEqual(result.errors, 1)
        self.assertEqual(result.passed, 0)


if __name__ == "__main__":
    unittest.main()
