import unittest
from pathlib import Path

from islamic_history_engine.evaluation import build_smoke_report
from islamic_history_engine.repository import load_corpus


class EvaluationSmokeTests(unittest.TestCase):
    def test_smoke_report_checks_traceability_and_refusal(self):
        corpus = load_corpus(Path("data/badr"))

        report = build_smoke_report(corpus)

        self.assertEqual("pass", report["overall"])
        self.assertEqual(4, report["checks"]["assertions_have_passages"])
        self.assertEqual(4, report["checks"]["assertions_have_claims"])
        self.assertTrue(report["checks"]["refuses_out_of_corpus_question"])


if __name__ == "__main__":
    unittest.main()
