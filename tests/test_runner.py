import unittest

from memoryaudit import datasets, runner


class DictAgent:
    """Test fixture: answers by exact question match."""

    name = "dict-fixture"

    def __init__(self, answers):
        self.answers = answers

    def clear(self):
        pass

    def new_session(self):
        pass

    def observe(self, content):
        pass

    def answer(self, question):
        return self.answers.get(question, "")


def perfect_answers():
    answers = {}
    for case in datasets.load("contradiction_overwrite.json"):
        answers[case["query"]] = case["expected_answer"]
    for case in datasets.load("needle_in_multiturn.json"):
        answers[case["query"]] = case["expected_value"]
    for case in datasets.load("cross_session_transfer.json"):
        answers[case["session_2_task"]] = case["expected_command"]
    return answers


class RunnerTests(unittest.TestCase):
    def test_perfect_agent_scores_100(self):
        result = runner.run_all(DictAgent(perfect_answers()))
        self.assertGreater(result.total, 0)
        self.assertEqual(result.score, 100)
        self.assertEqual(result.passed, result.total)

    def test_stale_agent_fails_cof(self):
        answers = {}
        cases = datasets.load("contradiction_overwrite.json")
        for case in cases:
            answers[case["query"]] = case["stale_trap"]
        result = runner.run_metric(DictAgent(answers), "COF")
        self.assertEqual(result.total, len(cases))
        self.assertEqual(result.passed, 0)

    def test_cof_is_strict_about_contradiction(self):
        cases = datasets.load("contradiction_overwrite.json")
        answers = {}
        for case in cases:
            # Mentions both the update and the stale value: ambiguous, must fail.
            answers[case["query"]] = "{} and also {}".format(
                case["expected_answer"],
                case["stale_trap"],
            )
        result = runner.run_metric(DictAgent(answers), "COF")
        self.assertEqual(result.passed, 0)

    def test_normalization_is_case_and_space_insensitive(self):
        self.assertEqual(runner.normalize("  CockroachDB   on PORT 26257 "), "cockroachdb on port 26257")

    def test_metrics_breakdown(self):
        result = runner.run_all(DictAgent(perfect_answers()))
        metrics = result.metrics()
        self.assertEqual(set(metrics), {"COF", "NIMS", "CSST"})
        for bucket in metrics.values():
            self.assertEqual(bucket["passed"], bucket["total"])


if __name__ == "__main__":
    unittest.main()
