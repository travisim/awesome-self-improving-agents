import json
import tempfile
import unittest
from pathlib import Path

from memoryaudit import cli, report, runner
from tests.test_runner import DictAgent, perfect_answers


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.result = runner.run_all(DictAgent(perfect_answers()))

    def test_json_schema(self):
        payload = report.to_dict(self.result)
        self.assertEqual(payload["schema_version"], 1)
        self.assertEqual(payload["tool"]["name"], "memoryaudit")
        self.assertEqual(payload["score"], 100)
        self.assertIn("datasets", payload)
        self.assertTrue(all(len(v) == 64 for v in payload["datasets"].values()))
        self.assertEqual(len(payload["cases"]), self.result.total)

    def test_badge_colour_thresholds(self):
        self.assertIn("#d64545", report.badge_svg(10))
        self.assertIn("#e8a317", report.badge_svg(60))
        self.assertIn("#2f9e44", report.badge_svg(90))

    def test_terminal_output_contains_score(self):
        text = report.render_terminal(self.result)
        self.assertIn("SCORE: 100/100", text)
        self.assertIn("COF", text)

    def test_cli_writes_json_and_badge(self):
        with tempfile.TemporaryDirectory() as tmp:
            json_path = Path(tmp) / "report.json"
            badge_path = Path(tmp) / "badge.svg"
            code = cli.main(
                [
                    "run",
                    "--agent",
                    "baseline",
                    "--limit",
                    "1",
                    "--json",
                    str(json_path),
                    "--badge",
                    str(badge_path),
                    "--quiet",
                ]
            )
            self.assertEqual(code, 0)
            payload = json.loads(json_path.read_text())
            self.assertGreaterEqual(payload["score"], 0)
            self.assertLessEqual(payload["score"], 100)
            self.assertTrue(badge_path.read_text().startswith("<svg"))


if __name__ == "__main__":
    unittest.main()
