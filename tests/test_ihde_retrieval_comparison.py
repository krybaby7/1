import unittest
from pathlib import Path

from islamic_history_engine.repository import load_corpus
from islamic_history_engine.retrieval_compare import (
    compare_retrieval_modes,
    render_retrieval_comparison_report,
)
from islamic_history_engine.retrieval_eval import (
    RetrievalBenchmarkCase,
    badr_retrieval_cases,
)


FIXTURE_ROOT = Path("data/badr")


class RetrievalComparisonTests(unittest.TestCase):
    def setUp(self):
        self.corpus = load_corpus(FIXTURE_ROOT)

    def test_compare_retrieval_modes_reports_deltas_against_none_baseline(self):
        cases = [
            next(case for case in badr_retrieval_cases("default") if case.id == "natural-angels"),
            next(case for case in badr_retrieval_cases("semantic") if case.id == "semantic-water-positioning"),
        ]

        report = compare_retrieval_modes(self.corpus, ["none", "tfidf"], cases)
        rendered = render_retrieval_comparison_report(report)
        payload = report.to_dict()

        self.assertTrue(report.passed)
        self.assertEqual("none", report.baseline_mode)
        self.assertEqual(["none", "tfidf"], [mode_report.mode for mode_report in report.mode_reports])
        tfidf_report = next(mode_report for mode_report in report.mode_reports if mode_report.mode == "tfidf")
        self.assertTrue(tfidf_report.passed)
        self.assertEqual(2, tfidf_report.case_count)
        natural_angels = next(case for case in tfidf_report.cases if case.case_id == "natural-angels")
        self.assertEqual("natural-angels", natural_angels.case_id)
        self.assertIsInstance(natural_angels.selected_assertions_added, list)
        self.assertIsInstance(natural_angels.selected_assertions_removed, list)
        self.assertIsInstance(natural_angels.candidate_assertions_added, list)
        self.assertIsInstance(natural_angels.candidate_assertions_removed, list)
        self.assertIsInstance(natural_angels.source_work_count_delta, int)
        self.assertIsInstance(natural_angels.source_family_count_delta, int)
        self.assertIsInstance(natural_angels.prompt_char_count_delta, int)
        self.assertIn("vector_tfidf", natural_angels.candidate_vector_route_summary)
        self.assertIn("mode_reports", payload)
        self.assertIn("candidate_assertions_added", payload["mode_reports"][1]["cases"][0])
        self.assertIn("# Retrieval Mode Comparison", rendered)
        self.assertIn("Baseline: none", rendered)
        self.assertIn("## tfidf: PASS", rendered)
        self.assertIn("Candidate assertion delta:", rendered)
        self.assertIn("Vector candidate routes:", rendered)

    def test_compare_retrieval_modes_fails_when_any_requested_mode_case_fails(self):
        failing_case = RetrievalBenchmarkCase(
            id="missing-from-all-modes",
            question="What evidence mentions angels at Badr?",
            expected_assertion_ids=("assertion:not-in-package",),
        )

        report = compare_retrieval_modes(self.corpus, ["none", "tfidf"], [failing_case])

        self.assertFalse(report.passed)
        self.assertEqual(2, report.failed_mode_count)
        self.assertEqual(2, len(report.failed_modes))
        for mode_report in report.mode_reports:
            self.assertFalse(mode_report.passed)
            self.assertEqual(1, mode_report.failed_count)
            self.assertIn("missing expected assertion IDs", mode_report.cases[0].failures[0])

    def test_compare_retrieval_modes_deduplicates_modes_but_keeps_baseline_first(self):
        case = next(case for case in badr_retrieval_cases("default") if case.id == "out-of-corpus")

        report = compare_retrieval_modes(self.corpus, ["tfidf", "none", "tfidf"], [case])

        self.assertEqual(["none", "tfidf"], [mode_report.mode for mode_report in report.mode_reports])
        self.assertTrue(report.passed)


if __name__ == "__main__":
    unittest.main()
