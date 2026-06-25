import io
import json
import os
import unittest
from dataclasses import dataclass
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock
from unittest.mock import patch

import islamic_history_engine.llm as ihde_llm
from islamic_history_engine.cli import main


class RaisingLLMClient:
    def complete(self, package):
        error_type = getattr(ihde_llm, "LLMRuntimeError", RuntimeError)
        raise error_type("LLM request failed: upstream unavailable")


class CliTests(unittest.TestCase):
    def test_summary_command_reports_loaded_counts(self):
        stdout = io.StringIO()
        stderr = io.StringIO()

        with redirect_stdout(stdout), redirect_stderr(stderr):
            exit_code = main(["summary", "--corpus", "data/badr"])

        self.assertEqual(0, exit_code)
        self.assertIn("Source works: 19", stdout.getvalue())
        self.assertIn("Entities: 78", stdout.getvalue())
        self.assertIn("Witnesses: 19", stdout.getvalue())
        self.assertIn("Passages: 66", stdout.getvalue())
        self.assertIn("Claims: 83", stdout.getvalue())
        self.assertIn("Assertions: 83", stdout.getvalue())
        self.assertEqual("", stderr.getvalue())

    def test_ask_command_returns_zero_for_grounded_answer(self):
        stdout = io.StringIO()
        stderr = io.StringIO()

        with patch("islamic_history_engine.cli.configured_llm_client") as configured_client:
            with redirect_stdout(stdout), redirect_stderr(stderr):
                exit_code = main(["ask", "--corpus", "data/badr", "Compare the participant count reports for Badr"])

        configured_client.assert_not_called()
        self.assertEqual(0, exit_code)
        self.assertIn("# Research Response", stdout.getvalue())
        self.assertIn("## Report Variants", stdout.getvalue())
        self.assertIn("## Evidence", stdout.getvalue())
        self.assertIn("claim:badr-muslim-count-313", stdout.getvalue())
        self.assertIn("passage:ibn-ishaq-badr-count", stdout.getvalue())
        self.assertEqual("", stderr.getvalue())

    def test_ask_cli_accepts_reports_analysis_and_both(self):
        expected = {
            "reports": "disagreement_map",
            "analysis": "analysis_comparison",
            "both": "layered_comparison",
        }
        for scope, output_type in expected.items():
            with self.subTest(scope=scope):
                stdout = io.StringIO()
                with redirect_stdout(stdout):
                    exit_code = main(
                        [
                            "ask",
                            "--corpus",
                            "data/badr",
                            "--source-scope",
                            scope,
                            "Where do sources disagree or vary about Badr?",
                        ]
                    )

                self.assertEqual(0, exit_code)
                self.assertIn(f"Output type: `{output_type}`", stdout.getvalue())

    def test_unscoped_broad_cli_question_renders_clarification(self):
        stdout = io.StringIO()
        stderr = io.StringIO()

        with redirect_stdout(stdout), redirect_stderr(stderr):
            exit_code = main(
                [
                    "ask",
                    "--corpus",
                    "data/badr",
                    "Where do sources disagree or vary about Badr?",
                ]
            )

        self.assertEqual(0, exit_code)
        self.assertIn("## Clarification Required", stdout.getvalue())
        self.assertIn("`reports`", stdout.getvalue())
        self.assertIn("`analysis`", stdout.getvalue())
        self.assertIn("`both`", stdout.getvalue())
        self.assertEqual("", stderr.getvalue())

    def test_ask_llm_without_configured_client_falls_back_to_deterministic_rendering(self):
        stdout = io.StringIO()
        stderr = io.StringIO()

        with patch("islamic_history_engine.cli.configured_llm_client", return_value=None) as configured_client:
            with redirect_stdout(stdout), redirect_stderr(stderr):
                exit_code = main(
                    [
                        "ask",
                        "--llm",
                        "--corpus",
                        "data/badr",
                        "Compare the participant count reports for Badr",
                    ]
                )

        configured_client.assert_called_once_with()
        self.assertEqual(0, exit_code)
        self.assertIn("# Research Response", stdout.getvalue())
        self.assertIn("## Report Variants", stdout.getvalue())
        self.assertNotIn("# LLM Response", stdout.getvalue())
        self.assertEqual("", stderr.getvalue())

    def test_ask_llm_with_configured_client_renders_llm_draft(self):
        stdout = io.StringIO()
        stderr = io.StringIO()
        client = ihde_llm.FakeLLMClient(
            [
                "The selected reports disagree on the Badr participant count "
                "[assertion:assertion:ibn-ishaq-count-313; "
                "claim:claim:badr-muslim-count-313; "
                "passage:passage:ibn-ishaq-badr-count]. "
                "They also include opposing-force counts "
                "[assertion:assertion:muslim-1763-enemy-count-1000; "
                "claim:claim:muslim-badr-enemy-count-1000; "
                "passage:passage:muslim-1763-badr-counts-prisoners]."
            ]
        )

        with patch("islamic_history_engine.cli.configured_llm_client", return_value=client) as configured_client:
            with redirect_stdout(stdout), redirect_stderr(stderr):
                exit_code = main(
                    [
                        "ask",
                        "--llm",
                        "--corpus",
                        "data/badr",
                        "Compare the participant count reports for Badr",
                    ]
                )

        configured_client.assert_called_once_with()
        self.assertEqual(1, len(client.calls))
        self.assertEqual(0, exit_code)
        self.assertIn("# LLM Response", stdout.getvalue())
        self.assertIn("## LLM Draft", stdout.getvalue())
        self.assertIn("claim:badr-muslim-count-313", stdout.getvalue())
        self.assertIn("assertion:ibn-ishaq-count-313", stdout.getvalue())
        self.assertIn("passage:ibn-ishaq-badr-count", stdout.getvalue())
        self.assertEqual("", stderr.getvalue())

    def test_cli_truncation_prints_deterministic_answer_and_returns_zero(self):
        client = mock.Mock()
        client.complete.side_effect = ihde_llm.LLMTruncationError("truncated")
        stdout = io.StringIO()
        stderr = io.StringIO()

        with patch("islamic_history_engine.cli.configured_llm_client", return_value=client):
            with redirect_stdout(stdout), redirect_stderr(stderr):
                exit_code = main(
                    [
                        "ask",
                        "--llm",
                        "--source-scope",
                        "reports",
                        "--corpus",
                        "data/badr",
                        "What classical reports say about the Muslim force count at Badr?",
                    ]
                )

        self.assertEqual(0, exit_code)
        self.assertIn("# Research Response", stdout.getvalue())
        self.assertIn("LLM draft truncated", stderr.getvalue())

    def test_cli_invalid_grounding_prints_deterministic_answer_and_returns_zero(self):
        client = ihde_llm.FakeLLMClient(["Uncited answer."])
        stdout = io.StringIO()
        stderr = io.StringIO()

        with patch("islamic_history_engine.cli.configured_llm_client", return_value=client):
            with redirect_stdout(stdout), redirect_stderr(stderr):
                exit_code = main(
                    [
                        "ask",
                        "--llm",
                        "--source-scope",
                        "reports",
                        "--corpus",
                        "data/badr",
                        "What classical reports say about the Muslim force count at Badr?",
                    ]
                )

        self.assertEqual(0, exit_code)
        self.assertIn("# Research Response", stdout.getvalue())
        self.assertIn("LLM draft failed grounding validation", stderr.getvalue())

    def test_ask_llm_reports_configuration_errors_without_traceback(self):
        stdout = io.StringIO()
        stderr = io.StringIO()

        with patch(
            "islamic_history_engine.cli.configured_llm_client",
            side_effect=ihde_llm.LLMConfigurationError("IHDE_LLM_MODEL is required when IHDE_LLM_PROVIDER is set"),
        ):
            with redirect_stdout(stdout), redirect_stderr(stderr):
                exit_code = main(
                    [
                        "ask",
                        "--llm",
                        "--corpus",
                        "data/badr",
                        "Compare the participant count reports for Badr",
                    ]
                )

        self.assertNotEqual(0, exit_code)
        self.assertEqual("", stdout.getvalue())
        self.assertIn("IHDE_LLM_MODEL is required when IHDE_LLM_PROVIDER is set", stderr.getvalue())
        self.assertNotIn("Traceback", stderr.getvalue())

    def test_ask_llm_reports_runtime_errors_without_traceback(self):
        stdout = io.StringIO()
        stderr = io.StringIO()

        with patch("islamic_history_engine.cli.configured_llm_client", return_value=RaisingLLMClient()):
            with redirect_stdout(stdout), redirect_stderr(stderr):
                exit_code = main(
                    [
                        "ask",
                        "--llm",
                        "--corpus",
                        "data/badr",
                        "Compare the participant count reports for Badr",
                    ]
                )

        self.assertNotEqual(0, exit_code)
        self.assertEqual("", stdout.getvalue())
        self.assertIn("LLM request failed: upstream unavailable", stderr.getvalue())
        self.assertNotIn("Traceback", stderr.getvalue())

    def test_ask_command_keeps_existing_deterministic_rendering(self):
        stdout = io.StringIO()
        stderr = io.StringIO()

        with redirect_stdout(stdout), redirect_stderr(stderr):
            exit_code = main(["ask", "--corpus", "data/badr", "Compare the participant count reports for Badr"])

        self.assertEqual(0, exit_code)
        self.assertIn("# Research Response", stdout.getvalue())
        self.assertIn("## Report Variants", stdout.getvalue())
        self.assertIn("## Evidence", stdout.getvalue())
        self.assertIn("claim:badr-muslim-count-313", stdout.getvalue())
        self.assertIn("passage:ibn-ishaq-badr-count", stdout.getvalue())
        self.assertEqual("", stderr.getvalue())

    def test_summary_command_reports_load_errors_without_traceback(self):
        stderr = io.StringIO()

        with patch("islamic_history_engine.cli.load_corpus", side_effect=ValueError("invalid seeded corpus")):
            with redirect_stderr(stderr):
                exit_code = main(["summary", "--corpus", "data/broken"])

        self.assertNotEqual(0, exit_code)
        self.assertIn("failed to load corpus data/broken: invalid seeded corpus", stderr.getvalue())
        self.assertNotIn("Traceback", stderr.getvalue())

    def test_ask_command_reports_render_errors_without_traceback(self):
        stderr = io.StringIO()

        with patch(
            "islamic_history_engine.cli.render_response",
            side_effect=ValueError("missing claim in corpus: claim:missing"),
        ):
            with redirect_stderr(stderr):
                exit_code = main(
                    ["ask", "--corpus", "data/badr", "Compare the participant count reports for Badr"]
                )

        self.assertNotEqual(0, exit_code)
        self.assertIn("missing claim in corpus: claim:missing", stderr.getvalue())
        self.assertNotIn("Traceback", stderr.getvalue())

    def test_eval_retrieval_command_renders_text_report(self):
        stdout = io.StringIO()
        stderr = io.StringIO()

        with redirect_stdout(stdout), redirect_stderr(stderr):
            exit_code = main(["eval-retrieval", "--corpus", "data/badr"])

        self.assertEqual(0, exit_code)
        self.assertIn("# Retrieval Evaluation Report", stdout.getvalue())
        self.assertIn("Overall: PASS", stdout.getvalue())
        self.assertIn("broad-disagreement", stdout.getvalue())
        self.assertEqual("", stderr.getvalue())

    def test_eval_retrieval_command_accepts_vector_mode_none(self):
        stdout = io.StringIO()
        stderr = io.StringIO()

        with redirect_stdout(stdout), redirect_stderr(stderr):
            exit_code = main(["eval-retrieval", "--corpus", "data/badr", "--vector-mode", "none"])

        self.assertEqual(0, exit_code)
        self.assertIn("Vector mode: none", stdout.getvalue())
        self.assertNotIn("vector_tfidf", stdout.getvalue())
        self.assertEqual("", stderr.getvalue())

    def test_eval_retrieval_json_output_shape(self):
        stdout = io.StringIO()
        stderr = io.StringIO()

        with redirect_stdout(stdout), redirect_stderr(stderr):
            exit_code = main(["eval-retrieval", "--corpus", "data/badr", "--json"])

        payload = json.loads(stdout.getvalue())
        self.assertEqual(0, exit_code)
        self.assertTrue(payload["passed"])
        self.assertEqual("tfidf", payload["vector_mode"])
        self.assertEqual(6, payload["case_count"])
        self.assertEqual("broad-disagreement", payload["results"][0]["case_id"])
        self.assertIn("selected_claim_ids", payload["results"][0])
        self.assertIn("candidate_assertion_ids", payload["results"][0])
        self.assertIn("candidate_count", payload["results"][0])
        self.assertIn("candidate_route_summary", payload["results"][0])
        self.assertEqual("", stderr.getvalue())

    def test_eval_retrieval_command_accepts_case_set_all(self):
        stdout = io.StringIO()
        stderr = io.StringIO()

        with redirect_stdout(stdout), redirect_stderr(stderr):
            exit_code = main(["eval-retrieval", "--corpus", "data/badr", "--case-set", "all"])

        self.assertEqual(0, exit_code)
        self.assertIn("Cases: 11/11 passed", stdout.getvalue())
        self.assertIn("semantic-human-divine-agency", stdout.getvalue())
        self.assertEqual("", stderr.getvalue())

    def test_eval_retrieval_embedding_mode_reports_configuration_errors_without_traceback(self):
        stdout = io.StringIO()
        stderr = io.StringIO()

        with patch.dict(os.environ, {"IHDE_EMBEDDING_MODEL": ""}, clear=False):
            with redirect_stdout(stdout), redirect_stderr(stderr):
                exit_code = main(
                    ["eval-retrieval", "--corpus", "data/badr", "--vector-mode", "embedding"]
                )

        self.assertEqual(1, exit_code)
        self.assertEqual("", stdout.getvalue())
        self.assertIn("IHDE_EMBEDDING_MODEL is required", stderr.getvalue())
        self.assertNotIn("Traceback", stderr.getvalue())

    def test_eval_retrieval_returns_one_when_report_fails(self):
        @dataclass(frozen=True)
        class FakeReport:
            passed: bool = False

        stdout = io.StringIO()
        stderr = io.StringIO()

        with patch("islamic_history_engine.cli.evaluate_retrieval", return_value=FakeReport()):
            with patch("islamic_history_engine.cli.render_retrieval_eval_report", return_value="failed report"):
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    exit_code = main(["eval-retrieval", "--corpus", "data/badr"])

        self.assertEqual(1, exit_code)
        self.assertEqual("failed report\n", stdout.getvalue())
        self.assertEqual("", stderr.getvalue())

    def test_compare_retrieval_command_renders_text_report(self):
        stdout = io.StringIO()
        stderr = io.StringIO()

        with redirect_stdout(stdout), redirect_stderr(stderr):
            exit_code = main(
                ["compare-retrieval", "--corpus", "data/badr", "--modes", "none,tfidf", "--case-set", "all"]
            )

        self.assertEqual(0, exit_code)
        self.assertIn("# Retrieval Mode Comparison", stdout.getvalue())
        self.assertIn("Baseline: none", stdout.getvalue())
        self.assertIn("## none: PASS", stdout.getvalue())
        self.assertIn("## tfidf: PASS", stdout.getvalue())
        self.assertIn("semantic-human-divine-agency", stdout.getvalue())
        self.assertEqual("", stderr.getvalue())

    def test_compare_retrieval_json_output_shape(self):
        stdout = io.StringIO()
        stderr = io.StringIO()

        with redirect_stdout(stdout), redirect_stderr(stderr):
            exit_code = main(
                ["compare-retrieval", "--corpus", "data/badr", "--modes", "none,tfidf", "--json"]
            )

        payload = json.loads(stdout.getvalue())
        self.assertEqual(0, exit_code)
        self.assertTrue(payload["passed"])
        self.assertEqual("none", payload["baseline_mode"])
        self.assertEqual(["none", "tfidf"], [mode["mode"] for mode in payload["mode_reports"]])
        self.assertIn("candidate_assertions_added", payload["mode_reports"][1]["cases"][0])
        self.assertEqual("", stderr.getvalue())

    def test_compare_retrieval_embedding_mode_reports_configuration_errors_without_traceback(self):
        stdout = io.StringIO()
        stderr = io.StringIO()

        with patch.dict(os.environ, {"IHDE_EMBEDDING_MODEL": ""}, clear=False):
            with redirect_stdout(stdout), redirect_stderr(stderr):
                exit_code = main(
                    ["compare-retrieval", "--corpus", "data/badr", "--modes", "none,embedding"]
                )

        self.assertEqual(1, exit_code)
        self.assertEqual("", stdout.getvalue())
        self.assertIn("IHDE_EMBEDDING_MODEL is required", stderr.getvalue())
        self.assertNotIn("Traceback", stderr.getvalue())

    def test_compare_retrieval_returns_one_when_report_fails(self):
        @dataclass(frozen=True)
        class FakeReport:
            passed: bool = False

        stdout = io.StringIO()
        stderr = io.StringIO()

        with patch("islamic_history_engine.cli.compare_retrieval_modes", return_value=FakeReport()):
            with patch("islamic_history_engine.cli.render_retrieval_comparison_report", return_value="failed comparison"):
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    exit_code = main(["compare-retrieval", "--corpus", "data/badr", "--modes", "none,tfidf"])

        self.assertEqual(1, exit_code)
        self.assertEqual("failed comparison\n", stdout.getvalue())
        self.assertEqual("", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
