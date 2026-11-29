import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from memoryaudit import datasets, report, runner
from memoryaudit.agents import CommandAgent, build_agent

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
        self.assertEqual(result.total, 15)
        self.assertEqual(result.passed, 0)
        self.assertEqual(result.score, 0)

    def test_echoing_agent_passes_nims_but_fails_cof(self):
        # Echoing the context returns both the stale and updated fact, so COF
        # must fail; the needle is still present, so NIMS passes.
        result = runner.run_all(SessionAgent(True))
        # An echoing agent can legitimately pass a COF case when the stale trap
        # does not appear verbatim (e.g. cof-003 says "AWS Lambda using
        # us-east-1", not "AWS Lambda in us-east-1"). It must not pass all.
        self.assertLess(
            result.metrics()["COF"]["passed"],
            result.metrics()["COF"]["total"],
        )
        # Echoing still recovers some NIMS values verbatim (e.g. "8443"),
        # even though formatted expectations ("25 MB") are missed.
        self.assertGreater(result.metrics()["NIMS"]["passed"], 0)
        self.assertLess(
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


if __name__ == "__main__":
    unittest.main()
