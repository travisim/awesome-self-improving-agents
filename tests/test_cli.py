import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path

from memoryaudit import cli, report, runner
from tests.test_runner import DictAgent, perfect_answers


def _run_cli(args):
    stdout, stderr = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        code = cli.main(args)
    return code, stdout.getvalue(), stderr.getvalue()


class CliTests(unittest.TestCase):
    def test_progress_goes_to_stderr(self):
        code, stdout, stderr = _run_cli(
            ["run", "--agent", "baseline", "--metric", "COF", "--limit", "1"]
        )
        self.assertEqual(code, 0)
        self.assertIn("[1/1] COF cof-001 running...", stderr)
        self.assertRegex(stderr, r"\[1/1\] COF cof-001 (PASS|FAIL|ERROR)")
        self.assertNotIn("[1/1]", stdout)

    def test_quiet_suppresses_progress_and_terminal(self):
        code, stdout, stderr = _run_cli(
            ["run", "--agent", "baseline", "--metric", "COF", "--limit", "1", "--quiet"]
        )
        self.assertEqual(code, 0)
        self.assertEqual(stdout, "")
        self.assertEqual(stderr, "")

    def test_fail_fast_returns_partial_json_and_exit_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "partial.json"
            code, _stdout, stderr = _run_cli(
                [
                    "run",
                    "--agent",
                    "command:false",
                    "--metric",
                    "COF",
                    "--limit",
                    "2",
                    "--fail-fast",
                    "--quiet",
                    "--json",
                    str(path),
                ]
            )
            self.assertEqual(code, 1)
            self.assertEqual(stderr, "")
            payload = json.loads(path.read_text())
            self.assertTrue(payload["aborted"])
            self.assertEqual(payload["total"], 1)
            self.assertEqual(payload["score"], 0)

    def test_agent_timeout_must_be_positive(self):
        code, _stdout, stderr = _run_cli(
            ["run", "--agent", "baseline", "--agent-timeout", "0"]
        )
        self.assertEqual(code, 2)
        self.assertIn("timeout", stderr)

    def test_filler_seed_is_recorded_in_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "filler.json"
            code, _stdout, _stderr = _run_cli(
                [
                    "run",
                    "--agent",
                    "baseline",
                    "--metric",
                    "NIMS",
                    "--limit",
                    "1",
                    "--filler",
                    "--seed",
                    "9",
                    "--json",
                    str(path),
                    "--quiet",
                ]
            )
            self.assertEqual(code, 0)
            payload = json.loads(path.read_text())
            self.assertTrue(payload["filler"])
            self.assertEqual(payload["seed"], 9)

    def test_report_rerenders_an_existing_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.json"
            code, _stdout, _stderr = _run_cli(
                [
                    "run",
                    "--agent",
                    "baseline",
                    "--limit",
                    "1",
                    "--json",
                    str(path),
                    "--quiet",
                ]
            )
            self.assertEqual(code, 0)
            code, stdout, stderr = _run_cli(["report", "--input", str(path)])
            self.assertEqual(code, 0)
            self.assertEqual(stderr, "")
            self.assertIn("SCORE:", stdout)
            self.assertIn("cof-001", stdout)

    def test_report_can_write_a_badge(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "report.json"
            badge = Path(tmp) / "badge.svg"
            _run_cli(
                [
                    "run",
                    "--agent",
                    "baseline",
                    "--limit",
                    "1",
                    "--json",
                    str(source),
                    "--quiet",
                ]
            )
            code, _stdout, _stderr = _run_cli(
                ["report", "--input", str(source), "--badge", str(badge)]
            )
            self.assertEqual(code, 0)
            self.assertTrue(badge.read_text().startswith("<svg"))

    def test_report_rejects_a_non_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "nope.json"
            path.write_text("{}")
            code, _stdout, stderr = _run_cli(["report", "--input", str(path)])
            self.assertEqual(code, 2)
            self.assertIn("not a MemoryAudit report", stderr)

    @unittest.skipIf(
        importlib.util.find_spec("mem0") is not None,
        "mem0 is installed; backend construction is covered by test_adapters",
    )
    def test_missing_mem0_sdk_is_an_operational_error(self):
        code, _stdout, stderr = _run_cli(
            ["run", "--agent", "memory:mem0", "--quiet"]
        )
        self.assertEqual(code, 2)
        self.assertIn("mem0", stderr.lower())


class ReportRoundTripTests(unittest.TestCase):
    def test_json_round_trip_preserves_cases_and_score(self):
        result = runner.run_all(DictAgent(perfect_answers()), filler=True, seed=4)
        payload = report.to_dict(result)
        rebuilt = report.from_dict(payload)
        self.assertEqual(rebuilt.score, result.score)
        self.assertEqual(rebuilt.total, result.total)
        self.assertEqual(
            [case.case_id for case in rebuilt.cases],
            [case.case_id for case in result.cases],
        )
        self.assertTrue(rebuilt.filler)
        self.assertEqual(rebuilt.seed, 4)

    def test_terminal_notes_filler_and_abort(self):
        result = runner.run_metric(
            DictAgent({}), "COF", limit=1, filler=True, seed=2, fail_fast=True
        )
        text = report.render_terminal(result)
        self.assertIn("deterministic filler (seed 2)", text)
        self.assertIn("ABORTED", text)


if __name__ == "__main__":
    unittest.main()
