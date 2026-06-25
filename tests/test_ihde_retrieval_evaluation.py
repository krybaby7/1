import unittest
from dataclasses import replace
from pathlib import Path

from islamic_history_engine.models import SourceScope
from islamic_history_engine.repository import load_corpus
from islamic_history_engine.retrieval import FakeEmbeddingProvider
from islamic_history_engine.retrieval_eval import (
    RetrievalBenchmarkCase,
    badr_retrieval_cases,
    default_badr_retrieval_cases,
    default_badr_semantic_stress_cases,
    evaluate_retrieval,
    render_retrieval_eval_report,
)


FIXTURE_ROOT = Path("data/badr")


class RetrievalEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.corpus = load_corpus(FIXTURE_ROOT)

    def test_default_case_list_ids_and_expectations(self):
        cases = default_badr_retrieval_cases()

        self.assertEqual(
            [
                "broad-disagreement",
                "badr-report-variants",
                "badr-analysis-comparison",
                "badr-both-layers",
                "natural-angels",
                "theme-synthesis",
                "source-boundaries",
                "out-of-corpus",
                "llm-prompt-gating",
            ],
            [case.id for case in cases],
        )
        broad = next(case for case in cases if case.id == "broad-disagreement")
        self.assertTrue(broad.expect_clarification)
        self.assertIsNone(broad.source_scope)
        report_variants = next(case for case in cases if case.id == "badr-report-variants")
        self.assertIs(SourceScope.REPORTS, report_variants.source_scope)
        self.assertIn("assertion:muslim-1763-muslim-count-319", report_variants.expected_assertion_ids)
        self.assertIn("assertion:ibn-abi-shayba-badr-date-variants", report_variants.expected_assertion_ids)
        self.assertGreaterEqual(report_variants.min_variant_cluster_count, 3)
        self.assertEqual(2, report_variants.min_distinct_signatures_per_cluster)
        self.assertEqual(24, report_variants.max_direct_assertion_count)
        self.assertEqual(30000, report_variants.max_prompt_char_count)
        angels = next(case for case in cases if case.id == "natural-angels")
        self.assertEqual(16, angels.max_direct_assertion_count)
        self.assertGreaterEqual(angels.min_source_family_count, 2)
        boundary = next(case for case in cases if case.id == "source-boundaries")
        self.assertIn(
            "assertion:ibn-sad-badri-source-dependency",
            boundary.expected_source_lead_assertion_ids,
        )
        self.assertFalse(boundary.expect_refusal)
        self.assertEqual(12, boundary.max_selected_assertion_count)
        self.assertEqual(0, boundary.max_direct_assertion_count)
        out_of_corpus = next(case for case in cases if case.id == "out-of-corpus")
        self.assertTrue(out_of_corpus.expect_refusal)

    def test_broad_unscoped_case_is_a_clarification_case(self):
        case = next(c for c in default_badr_retrieval_cases() if c.id == "broad-disagreement")

        self.assertTrue(case.expect_clarification)
        self.assertIsNone(case.source_scope)

    def test_scoped_badr_cases_define_scope_and_signature_coverage(self):
        cases = {case.id: case for case in default_badr_retrieval_cases()}

        self.assertIs(SourceScope.REPORTS, cases["badr-report-variants"].source_scope)
        self.assertIs(SourceScope.ANALYSIS, cases["badr-analysis-comparison"].source_scope)
        self.assertIs(SourceScope.BOTH, cases["badr-both-layers"].source_scope)
        self.assertEqual(
            2,
            cases["badr-report-variants"].min_distinct_signatures_per_cluster,
        )

    def test_scoped_badr_cases_define_expected_fixture_coverage(self):
        cases = {case.id: case for case in default_badr_retrieval_cases()}
        report_case = cases["badr-report-variants"]

        self.assertEqual(
            (
                "assertion:muslim-1763-muslim-count-319",
                "assertion:ibn-sad-badr-logistics-and-shares",
                "assertion:ibn-abi-shayba-badr-date-variants",
                "assertion:muslim-1763-seventy-killed-captured",
                "assertion:waqidi-badr-prisoner-count-variants",
            ),
            report_case.expected_assertion_ids,
        )
        self.assertEqual(3, report_case.min_variant_cluster_count)
        self.assertEqual(2, report_case.min_distinct_signatures_per_cluster)
        self.assertEqual(24, report_case.max_direct_assertion_count)

        for case_id in ("badr-analysis-comparison", "badr-both-layers"):
            with self.subTest(case_id=case_id):
                expected = cases[case_id].expected_assertion_ids
                self.assertIn("assertion:watt-badr-caravan-commercial-stakes", expected)
                self.assertIn("assertion:crone-trade-explanation-critique-of-watt", expected)
                self.assertIn("assertion:rubin-badr-furqan-chronological-pattern", expected)
                self.assertIn("assertion:anthony-badr-in-urwa-letter-corpus", expected)

    def test_semantic_case_list_ids_and_expectations(self):
        cases = default_badr_semantic_stress_cases()

        self.assertEqual(
            [
                "semantic-material-command-restraint",
                "semantic-source-boundaries",
                "semantic-opposing-losses-captives",
                "semantic-water-positioning",
                "semantic-human-divine-agency",
            ],
            [case.id for case in cases],
        )
        material = cases[0]
        self.assertIn("assertion:quran-8-1-spoils", material.expected_assertion_ids)
        self.assertIn("assertion:quran-badr-prisoners-ransom-warning", material.expected_assertion_ids)
        self.assertIn("assertion:quran-badr-dust-throwing-divine-agency", material.expected_assertion_ids)
        boundary = next(case for case in cases if case.id == "semantic-source-boundaries")
        self.assertEqual((), boundary.expected_assertion_ids)
        self.assertIn(
            "assertion:ibn-sad-badri-source-dependency",
            boundary.expected_source_lead_assertion_ids,
        )
        self.assertEqual(0, boundary.max_direct_assertion_count)
        self.assertTrue(boundary.expect_no_direct_evidence)

    def test_badr_retrieval_case_sets_select_expected_cases(self):
        default_cases = badr_retrieval_cases("default")
        semantic_cases = badr_retrieval_cases("semantic")
        all_cases = badr_retrieval_cases("all")

        self.assertEqual(default_badr_retrieval_cases(), default_cases)
        self.assertEqual(default_badr_semantic_stress_cases(), semantic_cases)
        self.assertEqual(
            [case.id for case in default_cases] + [case.id for case in semantic_cases],
            [case.id for case in all_cases],
        )
        with self.assertRaises(ValueError):
            badr_retrieval_cases("unknown")

    def test_report_passes_on_current_badr_fixture(self):
        report = evaluate_retrieval(self.corpus)

        self.assertTrue(report.passed)
        self.assertEqual("tfidf", report.vector_mode)
        self.assertEqual(9, report.case_count)
        self.assertEqual(9, report.passed_count)
        self.assertEqual(0, report.failed_count)
        rendered = render_retrieval_eval_report(report)
        self.assertIn("# Retrieval Evaluation Report", rendered)
        self.assertIn("Vector mode: tfidf", rendered)
        self.assertIn("Overall: PASS", rendered)
        self.assertIn("broad-disagreement", rendered)
        broad_result = next(result for result in report.results if result.case_id == "broad-disagreement")
        self.assertTrue(broad_result.clarification_required)
        self.assertIsNone(broad_result.resolved_source_scope)
        report_result = next(result for result in report.results if result.case_id == "badr-report-variants")
        self.assertEqual("reports", report_result.resolved_source_scope)
        self.assertFalse(report_result.clarification_required)
        self.assertLessEqual(len(report_result.direct_assertion_ids), 24)
        self.assertLessEqual(broad_result.prompt_char_count, 30000)
        self.assertIn("distinct_signature_counts", report_result.to_dict())
        self.assertTrue(report_result.distinct_signature_counts)
        self.assertIn("source_family_summary", broad_result.to_dict())
        self.assertIn("route_summary", broad_result.to_dict())
        self.assertIn("candidate_assertion_ids", broad_result.to_dict())
        self.assertIn("candidate_count", broad_result.to_dict())
        self.assertIn("candidate_route_summary", broad_result.to_dict())

    def test_report_tracks_candidate_routes_separately_from_selected_routes(self):
        report = evaluate_retrieval(self.corpus, vector_mode="tfidf")
        natural_angels = next(result for result in report.results if result.case_id == "natural-angels")
        rendered = render_retrieval_eval_report(report)

        self.assertTrue(report.passed)
        self.assertGreater(natural_angels.candidate_count, len(natural_angels.selected_assertion_ids))
        self.assertIn("vector_tfidf", natural_angels.candidate_route_summary)
        self.assertIn("candidate_route_summary", natural_angels.to_dict())
        self.assertIn("Candidate assertions:", rendered)
        self.assertIn("Candidate routes:", rendered)

    def test_semantic_stress_cases_pass_for_none_and_tfidf_modes(self):
        cases = badr_retrieval_cases("semantic")

        none_report = evaluate_retrieval(self.corpus, cases=cases, vector_mode="none")
        tfidf_report = evaluate_retrieval(self.corpus, cases=cases, vector_mode="tfidf")

        self.assertTrue(none_report.passed)
        self.assertTrue(tfidf_report.passed)
        self.assertEqual(len(cases), none_report.case_count)
        self.assertEqual(len(cases), tfidf_report.case_count)

    def test_report_tracks_route_contributions_without_breaking_package_caps(self):
        report = evaluate_retrieval(self.corpus)
        natural_angels = next(result for result in report.results if result.case_id == "natural-angels")
        source_boundaries = next(result for result in report.results if result.case_id == "source-boundaries")
        out_of_corpus = next(result for result in report.results if result.case_id == "out-of-corpus")
        rendered = render_retrieval_eval_report(report)

        self.assertTrue(report.passed)
        self.assertIn("indexed_lexical", natural_angels.route_summary)
        self.assertIn("graph_expansion", natural_angels.route_summary)
        self.assertIn("vector_tfidf", natural_angels.route_summary)
        self.assertIn("Routes:", rendered)
        self.assertIn("vector_tfidf", rendered)
        self.assertLessEqual(len(natural_angels.direct_assertion_ids), 16)
        self.assertLessEqual(natural_angels.prompt_char_count, 22000)
        self.assertEqual([], source_boundaries.direct_assertion_ids)
        self.assertTrue(source_boundaries.source_lead_assertion_ids)
        self.assertEqual([], out_of_corpus.selected_assertion_ids)

    def test_none_tfidf_and_fake_embedding_modes_keep_default_badr_eval_passing(self):
        none_report = evaluate_retrieval(self.corpus, vector_mode="none")
        tfidf_report = evaluate_retrieval(self.corpus, vector_mode="tfidf")
        embedding_report = evaluate_retrieval(
            self.corpus,
            vector_mode="embedding",
            embedding_provider=FakeEmbeddingProvider(dimensions=48),
        )

        self.assertTrue(none_report.passed)
        self.assertTrue(tfidf_report.passed)
        self.assertTrue(embedding_report.passed)
        self.assertEqual("none", none_report.vector_mode)
        self.assertEqual("tfidf", tfidf_report.vector_mode)
        self.assertEqual("embedding", embedding_report.vector_mode)

    def test_route_summaries_distinguish_tfidf_from_embedding_mode(self):
        tfidf_report = evaluate_retrieval(self.corpus, vector_mode="tfidf")
        embedding_report = evaluate_retrieval(
            self.corpus,
            vector_mode="embedding",
            embedding_provider=FakeEmbeddingProvider(dimensions=48),
        )

        tfidf_routes = {
            route
            for result in tfidf_report.results
            for route in result.route_summary
        }
        embedding_routes = {
            route
            for result in embedding_report.results
            for route in result.route_summary
        }

        self.assertIn("vector_tfidf", tfidf_routes)
        self.assertNotIn("vector_embedding", tfidf_routes)
        self.assertIn("vector_embedding", embedding_routes)
        self.assertNotIn("vector_tfidf", embedding_routes)

    def test_missing_expected_claims_and_assertions_are_reported(self):
        case = RetrievalBenchmarkCase(
            id="missing-evidence",
            question="What evidence mentions angels at Badr?",
            expected_claim_ids=("claim:not-in-package",),
            expected_assertion_ids=("assertion:not-in-package",),
        )

        report = evaluate_retrieval(self.corpus, cases=[case])
        result = report.results[0]

        self.assertFalse(report.passed)
        self.assertFalse(result.passed)
        self.assertEqual(["claim:not-in-package"], result.missing_claim_ids)
        self.assertEqual(["assertion:not-in-package"], result.missing_assertion_ids)
        self.assertIn("missing expected claim IDs", result.failures[0])

    def test_source_lead_assertions_stay_separated_from_direct_records(self):
        case = next(case for case in default_badr_retrieval_cases() if case.id == "source-boundaries")

        result = evaluate_retrieval(self.corpus, cases=[case]).results[0]

        self.assertTrue(result.passed)
        self.assertEqual([], result.direct_assertion_ids)
        self.assertLessEqual(len(result.source_lead_assertion_ids), 12)
        self.assertIn(
            "assertion:ibn-sad-badri-source-dependency",
            result.source_lead_assertion_ids,
        )
        self.assertIn(
            "assertion:tabari-badr-isnad-source-variant",
            result.source_lead_assertion_ids,
        )

    def test_cautioned_evidence_preserves_caution_metadata(self):
        case = RetrievalBenchmarkCase(
            id="waqidi-caution",
            question="What evidence mentions angels at Badr?",
            expected_cautioned_assertion_ids=("assertion:waqidi-badr-named-angels",),
        )

        result = evaluate_retrieval(self.corpus, cases=[case]).results[0]

        self.assertTrue(result.passed)
        self.assertIn("assertion:waqidi-badr-named-angels", result.cautioned_assertion_ids)

    def test_precision_caps_are_reported_when_exceeded(self):
        case = RetrievalBenchmarkCase(
            id="too-small-package",
            question="What evidence mentions angels at Badr?",
            max_selected_assertion_count=2,
            max_direct_assertion_count=2,
            max_prompt_char_count=200,
        )

        result = evaluate_retrieval(self.corpus, cases=[case]).results[0]

        self.assertFalse(result.passed)
        self.assertGreater(result.prompt_char_count, 200)
        self.assertTrue(
            any("expected at most 2 selected assertions" in failure for failure in result.failures)
        )
        self.assertTrue(
            any("expected prompt package at most 200 characters" in failure for failure in result.failures)
        )

    def test_distinct_signature_requirement_is_reported_when_cluster_underfilled(self):
        case = RetrievalBenchmarkCase(
            id="signature-floor-too-high",
            question="Where do classical reports disagree or vary about Badr?",
            source_scope=SourceScope.REPORTS,
            min_distinct_signatures_per_cluster=99,
        )

        result = evaluate_retrieval(self.corpus, cases=[case]).results[0]

        self.assertFalse(result.passed)
        self.assertTrue(
            any("distinct signatures" in failure for failure in result.failures)
        )

    def test_forbidden_prompt_ids_do_not_appear_in_llm_prompt_package(self):
        case = next(case for case in default_badr_retrieval_cases() if case.id == "llm-prompt-gating")

        result = evaluate_retrieval(self.corpus, cases=[case]).results[0]

        self.assertTrue(result.passed)
        self.assertNotIn("assertion:quran-8-1-spoils", result.prompt_ids)
        self.assertNotIn("claim:quran-anfal-spoils-assigned-to-allah-and-messenger", result.prompt_ids)

    def test_forbidden_prompt_ids_are_reported_when_present(self):
        case = RetrievalBenchmarkCase(
            id="prompt-leak",
            question="What evidence mentions angels at Badr?",
            forbidden_prompt_ids=("assertion:bukhari-3992-angels-participated",),
        )

        result = evaluate_retrieval(self.corpus, cases=[case]).results[0]

        self.assertFalse(result.passed)
        self.assertEqual(
            ["assertion:bukhari-3992-angels-participated"],
            result.forbidden_prompt_ids_present,
        )

    def test_out_of_corpus_case_passes_only_when_no_evidence_is_selected(self):
        passing_case = next(case for case in default_badr_retrieval_cases() if case.id == "out-of-corpus")
        failing_case = replace(
            passing_case,
            question="What evidence mentions angels at Badr?",
        )

        passing_result = evaluate_retrieval(self.corpus, cases=[passing_case]).results[0]
        failing_result = evaluate_retrieval(self.corpus, cases=[failing_case]).results[0]

        self.assertTrue(passing_result.passed)
        self.assertFalse(failing_result.passed)
        self.assertIn("expected refusal/no evidence", failing_result.failures[0])


if __name__ == "__main__":
    unittest.main()
