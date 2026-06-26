import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from islamic_history_engine.agent import ResearchAgent
from islamic_history_engine.evaluation import badr_benchmark_questions, build_smoke_report
from islamic_history_engine.render import render_response
from islamic_history_engine.repository import load_corpus


class EvaluationSmokeTests(unittest.TestCase):
    def test_smoke_report_checks_traceability_and_refusal(self):
        corpus = load_corpus(Path("data/badr"))

        report = build_smoke_report(corpus)

        self.assertEqual("pass", report["overall"])
        self.assertEqual(83, report["checks"]["assertions_have_passages"])
        self.assertEqual(83, report["checks"]["assertions_have_claims"])
        self.assertTrue(report["checks"]["refuses_out_of_corpus_question"])

    def test_smoke_report_uses_custom_out_of_corpus_question(self):
        corpus = load_corpus(Path("data/badr"))
        question = "What does this corpus say about the moon landing?"
        asked_questions = []

        class RecordingAgent:
            def answer(self, asked_question):
                asked_questions.append(asked_question)
                output_type = (
                    "insufficient_evidence"
                    if asked_question == question
                    else "answer"
                )
                return SimpleNamespace(output_type=output_type)

        with patch(
            "islamic_history_engine.evaluation.ResearchAgent.from_corpus",
            return_value=RecordingAgent(),
        ):
            report = build_smoke_report(corpus, out_of_corpus_question=question)

        self.assertEqual([question], asked_questions)
        self.assertEqual("pass", report["overall"])

    def test_smoke_report_fails_when_assertion_loses_traceability(self):
        corpus = load_corpus(Path("data/badr"))
        assertion_id, assertion = next(iter(corpus.assertions.items()))
        broken_assertions = dict(corpus.assertions)
        broken_assertions[assertion_id] = replace(
            assertion,
            passage_id="missing-passage",
        )
        broken_corpus = replace(corpus, assertions=broken_assertions)

        report = build_smoke_report(broken_corpus)

        self.assertEqual("fail", report["overall"])
        self.assertLess(
            report["checks"]["assertions_have_passages"],
            len(corpus.assertions),
        )


class BadrBenchmarkQuestionTests(unittest.TestCase):
    def setUp(self):
        self.corpus = load_corpus(Path("data/badr"))

    def test_badr_benchmark_questions_cover_required_topics(self):
        questions = badr_benchmark_questions()

        self.assertEqual(
            [
                "badr-count-variants",
                "badr-angels",
                "badr-prisoners-ransom",
                "badr-spoils-khums",
                "badr-caravan-cause",
                "badr-wells-scouting",
            ],
            [question.id for question in questions],
        )

    def test_badr_benchmark_questions_render_evidence_bound_citations(self):
        agent = ResearchAgent.from_corpus(self.corpus)

        for question in badr_benchmark_questions():
            with self.subTest(question=question.id):
                response = agent.answer(question.question)
                markdown = render_response(response, self.corpus)

                self.assertNotEqual("insufficient_evidence", response.output_type)
                self.assertTrue(response.evidence_records)
                self.assertTrue(set(question.expected_claim_ids) <= set(response.claim_ids))
                assertion_ids = {record.assertion_id for record in response.evidence_records}
                self.assertTrue(set(question.expected_assertion_ids) <= assertion_ids)
                for claim_id in question.expected_claim_ids:
                    self.assertIn(claim_id, markdown)
                for assertion_id in question.expected_assertion_ids:
                    self.assertIn(assertion_id, markdown)


if __name__ == "__main__":
    unittest.main()
