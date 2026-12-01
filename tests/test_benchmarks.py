import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VALIDATOR = ROOT / "benchmarks" / "runner" / "eval_memory.py"
VERIFIER = ROOT / "benchmarks" / "verifiers" / "contains.py"


class BenchmarkDatasetTests(unittest.TestCase):
    def test_validator_accepts_every_dataset(self):
        completed = subprocess.run(
            [sys.executable, str(VALIDATOR), "--validate"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertIn("VSCE    5 cases", completed.stdout)
        self.assertIn("Total scenarios: 30", completed.stdout)

    def test_validator_emits_json(self):
        completed = subprocess.run(
            [sys.executable, str(VALIDATOR), "--validate", "--json"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        payload = json.loads(completed.stdout)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["total_cases"], 30)
        metrics = {row["metric"]: row["cases"] for row in payload["datasets"]}
        self.assertEqual(metrics["VSCE"], 5)
        self.assertEqual(metrics["NIMS"], 7)

    def test_vsce_verifier_is_executable_and_deterministic(self):
        passing = subprocess.run(
            [sys.executable, str(VERIFIER), "token bucket"],
            input="Use a per-tenant token bucket.",
            capture_output=True,
            text=True,
        )
        self.assertEqual(passing.returncode, 0)
        failing = subprocess.run(
            [sys.executable, str(VERIFIER), "token bucket"],
            input="Retry harder.",
            capture_output=True,
            text=True,
        )
        self.assertEqual(failing.returncode, 1)

    def test_adapter_discovery_lists_the_vendor_bridges(self):
        completed = subprocess.run(
            [sys.executable, str(VALIDATOR), "--list-adapters"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        for name in ("mem0", "zep", "letta"):
            self.assertIn(name, completed.stdout)


if __name__ == "__main__":
    unittest.main()
