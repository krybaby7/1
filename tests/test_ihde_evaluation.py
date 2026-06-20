import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from islamic_history_engine.evaluation import build_smoke_report
from islamic_history_engine.repository import load_corpus


class EvaluationSmokeTests(unittest.TestCase):
    def test_smoke_report_checks_traceability_and_refusal(self):
        corpus = load_corpus(Path("data/badr"))

        report = build_smoke_report(corpus)

        self.assertEqual("pass", report["overall"])
        self.assertEqual(45, report["checks"]["assertions_have_passages"])
        self.assertEqual(45, report["checks"]["assertions_have_claims"])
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


if __name__ == "__main__":
    unittest.main()
