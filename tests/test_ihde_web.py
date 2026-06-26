import http.client
import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest import mock

from islamic_history_engine.llm import (
    FakeLLMClient,
    LLMConfigurationError,
    LLMRuntimeError,
    LLMTruncationError,
)
from islamic_history_engine.repository import load_corpus
from islamic_history_engine.web import (
    INDEX_HTML,
    build_ask_payload,
    build_summary_payload,
    create_handler,
)


class WebPayloadTests(unittest.TestCase):
    def setUp(self):
        self.corpus = load_corpus("data/badr")

    def test_summary_payload_reports_corpus_counts(self):
        payload = build_summary_payload(self.corpus, "data/badr")

        self.assertEqual(payload["corpus"], "data/badr")
        self.assertEqual(19, payload["counts"]["source_works"])
        self.assertEqual(78, payload["counts"]["entities"])
        self.assertEqual(19, payload["counts"]["witnesses"])
        self.assertEqual(66, payload["counts"]["passages"])
        self.assertEqual(83, payload["counts"]["claims"])
        self.assertEqual(83, payload["counts"]["assertions"])

    def test_ask_payload_returns_markdown_and_evidence_records(self):
        payload = build_ask_payload(
            self.corpus,
            "What do sources say about the Muslim force count at Badr?",
        )

        self.assertIn("markdown", payload)
        self.assertIn("response", payload)
        self.assertIn("## Evidence", payload["markdown"])
        self.assertTrue(payload["response"]["evidence_records"])

    def test_ask_payload_defaults_to_deterministic_without_llm(self):
        payload = build_ask_payload(
            self.corpus,
            "What do sources say about the Muslim force count at Badr?",
        )

        self.assertIn("# Research Response", payload["markdown"])
        self.assertEqual({"requested": False, "used": False}, payload["llm"])

    def test_ask_payload_returns_deterministic_when_llm_requested_but_not_configured(self):
        with mock.patch("islamic_history_engine.web.configured_llm_client", return_value=None):
            payload = build_ask_payload(
                self.corpus,
                "What do sources say about the Muslim force count at Badr?",
                use_llm=True,
            )

        self.assertIn("# Research Response", payload["markdown"])
        self.assertEqual(
            {"requested": True, "used": False, "reason": "not_configured"},
            payload["llm"],
        )
        self.assertTrue(payload["response"]["evidence_records"])

    def test_web_scope_is_optional_and_unscoped_broad_question_clarifies(self):
        with mock.patch("islamic_history_engine.web.configured_llm_client") as configured:
            payload = build_ask_payload(
                self.corpus,
                "Where do sources disagree or vary about Badr?",
                use_llm=True,
            )

        self.assertEqual("clarification_required", payload["response"]["output_type"])
        self.assertEqual([], payload["response"]["evidence_records"])
        self.assertEqual(
            {"requested": True, "used": False, "reason": "clarification_required"},
            payload["llm"],
        )
        configured.assert_not_called()

    def test_web_accepts_all_three_scope_values(self):
        expected = {
            "reports": "disagreement_map",
            "analysis": "analysis_comparison",
            "both": "layered_comparison",
        }
        for scope, output_type in expected.items():
            with self.subTest(scope=scope):
                payload = build_ask_payload(
                    self.corpus,
                    "Where do sources disagree or vary about Badr?",
                    source_scope=scope,
                )

                self.assertEqual(output_type, payload["response"]["output_type"])

    def test_web_rejects_invalid_scope(self):
        with self.assertRaisesRegex(ValueError, "source_scope must be one of"):
            build_ask_payload(self.corpus, "question", source_scope="future")

    def test_ask_payload_returns_llm_draft_when_configured(self):
        client = FakeLLMClient(
            [
                "The selected evidence gives about 313 Muslims "
                "[assertion:assertion:ibn-ishaq-count-313; "
                "claim:claim:badr-muslim-count-313; "
                "passage:passage:ibn-ishaq-badr-count]."
            ]
        )

        with mock.patch("islamic_history_engine.web.configured_llm_client", return_value=client):
            payload = build_ask_payload(
                self.corpus,
                "What do sources say about the Muslim force count at Badr?",
                use_llm=True,
            )

        self.assertIn("# LLM Response", payload["markdown"])
        self.assertIn("## LLM Draft", payload["markdown"])
        self.assertIn("assertion:ibn-ishaq-count-313", payload["markdown"])
        self.assertIn("claim:badr-muslim-count-313", payload["markdown"])
        self.assertIn("passage:ibn-ishaq-badr-count", payload["markdown"])
        self.assertEqual({"requested": True, "used": True}, payload["llm"])
        self.assertEqual(1, len(client.calls))
        self.assertTrue(payload["response"]["evidence_records"])

    def test_web_falls_back_on_truncation(self):
        client = mock.Mock()
        client.complete.side_effect = LLMTruncationError("truncated")
        with mock.patch(
            "islamic_history_engine.web.configured_llm_client",
            return_value=client,
        ):
            payload = build_ask_payload(
                self.corpus,
                "What classical reports say about the Muslim force count at Badr?",
                use_llm=True,
                source_scope="reports",
            )

        self.assertIn("# Research Response", payload["markdown"])
        self.assertEqual(
            {"requested": True, "used": False, "reason": "truncated"},
            payload["llm"],
        )

    def test_web_falls_back_on_invalid_grounding(self):
        client = FakeLLMClient(["No citation."])
        with mock.patch(
            "islamic_history_engine.web.configured_llm_client",
            return_value=client,
        ):
            payload = build_ask_payload(
                self.corpus,
                "What classical reports say about the Muslim force count at Badr?",
                use_llm=True,
                source_scope="reports",
            )

        self.assertIn("# Research Response", payload["markdown"])
        self.assertEqual(
            {"requested": True, "used": False, "reason": "invalid_grounding"},
            payload["llm"],
        )

    def test_ask_payload_does_not_mark_llm_used_when_evidence_is_insufficient(self):
        client = FakeLLMClient(["This should not be used."])

        with mock.patch("islamic_history_engine.web.configured_llm_client", return_value=client):
            payload = build_ask_payload(
                self.corpus,
                "What does this corpus say about the conquest of Andalusia?",
                use_llm=True,
            )

        self.assertIn("# Research Response", payload["markdown"])
        self.assertIn("## Insufficient Evidence", payload["markdown"])
        self.assertEqual(
            {"requested": True, "used": False, "reason": "insufficient_evidence"},
            payload["llm"],
        )
        self.assertEqual([], client.calls)

    def test_ask_payload_falls_back_to_deterministic_on_llm_runtime_failure(self):
        class FailingLLMClient:
            def complete(self, package):
                raise LLMRuntimeError("LLM request timed out")

        with mock.patch(
            "islamic_history_engine.web.configured_llm_client",
            return_value=FailingLLMClient(),
        ):
            payload = build_ask_payload(
                self.corpus,
                "What themes connect spoils, prisoners, and divine command at Badr?",
                use_llm=True,
            )

        self.assertIn("# Research Response", payload["markdown"])
        self.assertTrue(payload["response"]["evidence_records"])
        self.assertEqual(
            {
                "requested": True,
                "used": False,
                "reason": "runtime_error",
                "error": "LLM request timed out",
            },
            payload["llm"],
        )

    def test_ask_payload_falls_back_to_deterministic_on_llm_configuration_failure(self):
        with mock.patch(
            "islamic_history_engine.web.configured_llm_client",
            side_effect=LLMConfigurationError("bad LLM config"),
        ):
            payload = build_ask_payload(
                self.corpus,
                "What do sources say about the Muslim force count at Badr?",
                use_llm=True,
            )

        self.assertIn("# Research Response", payload["markdown"])
        self.assertTrue(payload["response"]["evidence_records"])
        self.assertEqual(
            {
                "requested": True,
                "used": False,
                "reason": "configuration_error",
                "error": "bad LLM config",
            },
            payload["llm"],
        )

    def test_index_html_has_llm_toggle_and_sends_use_llm(self):
        self.assertIn('id="use-llm"', INDEX_HTML)
        self.assertIn("use_llm: useLlmInput.checked", INDEX_HTML)

    def test_index_html_renders_three_clarification_actions(self):
        self.assertIn('data-source-scope="reports"', INDEX_HTML)
        self.assertIn('data-source-scope="analysis"', INDEX_HTML)
        self.assertIn('data-source-scope="both"', INDEX_HTML)
        self.assertIn("source_scope: selectedScope", INDEX_HTML)


class WebRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        handler_class = create_handler("data/badr")
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), handler_class)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.port = cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def request(self, method, path, body=None, raw_body=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        headers = {}
        encoded_body = None
        if body is not None:
            encoded_body = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if raw_body is not None:
            encoded_body = raw_body
            headers["Content-Type"] = "application/json"
        connection.request(method, path, body=encoded_body, headers=headers)
        response = connection.getresponse()
        payload = response.read()
        content_type = response.getheader("Content-Type", "")
        connection.close()
        return response.status, content_type, payload

    def test_index_serves_question_form(self):
        status, content_type, payload = self.request("GET", "/")

        self.assertEqual(status, 200)
        self.assertIn("text/html", content_type)
        self.assertIn(b"Ask the agent", payload)
        self.assertIn(b"data/badr", payload)

    def test_summary_endpoint_returns_counts(self):
        status, content_type, payload = self.request("GET", "/api/summary?corpus=data/badr")
        data = json.loads(payload)

        self.assertEqual(status, 200)
        self.assertIn("application/json", content_type)
        self.assertEqual(data["corpus"], "data/badr")
        self.assertEqual(19, data["counts"]["source_works"])
        self.assertEqual(78, data["counts"]["entities"])
        self.assertEqual(19, data["counts"]["witnesses"])
        self.assertEqual(66, data["counts"]["passages"])
        self.assertEqual(83, data["counts"]["claims"])
        self.assertEqual(83, data["counts"]["assertions"])

    def test_ask_endpoint_returns_markdown_and_evidence(self):
        status, content_type, payload = self.request(
            "POST",
            "/api/ask",
            {
                "corpus": "data/badr",
                "question": "What do sources say about the Muslim force count at Badr?",
            },
        )
        data = json.loads(payload)

        self.assertEqual(status, 200)
        self.assertIn("application/json", content_type)
        self.assertIn("# Research Response", data["markdown"])
        self.assertTrue(data["response"]["evidence_records"])

    def test_ask_endpoint_accepts_llm_toggle_with_fake_client(self):
        client = FakeLLMClient(
            [
                "The selected evidence gives about 313 Muslims "
                "[assertion:assertion:ibn-ishaq-count-313; "
                "claim:claim:badr-muslim-count-313; "
                "passage:passage:ibn-ishaq-badr-count]."
            ]
        )

        with mock.patch("islamic_history_engine.web.configured_llm_client", return_value=client):
            status, content_type, payload = self.request(
                "POST",
                "/api/ask",
                {
                    "corpus": "data/badr",
                    "question": "What do sources say about the Muslim force count at Badr?",
                    "use_llm": True,
                },
            )
        data = json.loads(payload)

        self.assertEqual(status, 200)
        self.assertIn("application/json", content_type)
        self.assertIn("# LLM Response", data["markdown"])
        self.assertEqual({"requested": True, "used": True}, data["llm"])
        self.assertTrue(data["response"]["evidence_records"])

    def test_ask_endpoint_accepts_source_scope_values(self):
        expected = {
            "reports": "disagreement_map",
            "analysis": "analysis_comparison",
            "both": "layered_comparison",
        }
        for scope, output_type in expected.items():
            with self.subTest(scope=scope):
                status, content_type, payload = self.request(
                    "POST",
                    "/api/ask",
                    {
                        "corpus": "data/badr",
                        "question": "Where do sources disagree or vary about Badr?",
                        "source_scope": scope,
                    },
                )
                data = json.loads(payload)

                self.assertEqual(status, 200)
                self.assertIn("application/json", content_type)
                self.assertEqual(output_type, data["response"]["output_type"])

    def test_ask_endpoint_rejects_invalid_source_scope(self):
        status, content_type, payload = self.request(
            "POST",
            "/api/ask",
            {
                "corpus": "data/badr",
                "question": "Where do sources disagree or vary about Badr?",
                "source_scope": "future",
            },
        )
        data = json.loads(payload)

        self.assertEqual(status, 400)
        self.assertIn("application/json", content_type)
        self.assertIn("source_scope must be one of", data["error"])

    def test_ask_endpoint_rejects_non_boolean_use_llm(self):
        status, content_type, payload = self.request(
            "POST",
            "/api/ask",
            {
                "corpus": "data/badr",
                "question": "What happened at Badr?",
                "use_llm": "true",
            },
        )
        data = json.loads(payload)

        self.assertEqual(status, 400)
        self.assertIn("application/json", content_type)
        self.assertEqual(data["error"], "use_llm must be a boolean")

    def test_ask_endpoint_falls_back_for_llm_configuration_failure(self):
        with mock.patch(
            "islamic_history_engine.web.configured_llm_client",
            side_effect=LLMConfigurationError("bad LLM config"),
        ):
            status, content_type, payload = self.request(
                "POST",
                "/api/ask",
                {
                    "corpus": "data/badr",
                    "question": "What do sources say about the Muslim force count at Badr?",
                    "use_llm": True,
                },
            )
        data = json.loads(payload)

        self.assertEqual(status, 200)
        self.assertIn("application/json", content_type)
        self.assertIn("# Research Response", data["markdown"])
        self.assertEqual(
            {
                "requested": True,
                "used": False,
                "reason": "configuration_error",
                "error": "bad LLM config",
            },
            data["llm"],
        )

    def test_ask_endpoint_falls_back_for_llm_runtime_failure(self):
        class FailingLLMClient:
            def complete(self, package):
                raise LLMRuntimeError("provider unavailable")

        with mock.patch(
            "islamic_history_engine.web.configured_llm_client",
            return_value=FailingLLMClient(),
        ):
            status, content_type, payload = self.request(
                "POST",
                "/api/ask",
                {
                    "corpus": "data/badr",
                    "question": "What do sources say about the Muslim force count at Badr?",
                    "use_llm": True,
                },
            )
        data = json.loads(payload)

        self.assertEqual(status, 200)
        self.assertIn("application/json", content_type)
        self.assertIn("# Research Response", data["markdown"])
        self.assertEqual(
            {
                "requested": True,
                "used": False,
                "reason": "runtime_error",
                "error": "provider unavailable",
            },
            data["llm"],
        )

    def test_ask_endpoint_rejects_empty_question(self):
        status, content_type, payload = self.request(
            "POST",
            "/api/ask",
            {"corpus": "data/badr", "question": "   "},
        )
        data = json.loads(payload)

        self.assertEqual(status, 400)
        self.assertIn("application/json", content_type)
        self.assertEqual(data["error"], "question is required")

    def test_ask_endpoint_rejects_non_string_question(self):
        status, content_type, payload = self.request(
            "POST",
            "/api/ask",
            {"corpus": "data/badr", "question": {"text": "Badr"}},
        )
        data = json.loads(payload)

        self.assertEqual(status, 400)
        self.assertIn("application/json", content_type)
        self.assertEqual(data["error"], "question must be a string")

    def test_ask_endpoint_rejects_non_string_corpus(self):
        status, content_type, payload = self.request(
            "POST",
            "/api/ask",
            {"corpus": ["data/badr"], "question": "What happened at Badr?"},
        )
        data = json.loads(payload)

        self.assertEqual(status, 400)
        self.assertIn("application/json", content_type)
        self.assertEqual(data["error"], "corpus must be a string")

    def test_ask_endpoint_rejects_malformed_json(self):
        status, content_type, payload = self.request("POST", "/api/ask", raw_body=b"{not json")
        data = json.loads(payload)

        self.assertEqual(status, 400)
        self.assertIn("application/json", content_type)
        self.assertIn("invalid JSON body", data["error"])

    def test_ask_endpoint_rejects_oversized_json_body(self):
        raw_body = (
            b'{"corpus": "data/badr", "question": "'
            + b"x" * 20000
            + b'"}'
        )
        status, content_type, payload = self.request("POST", "/api/ask", raw_body=raw_body)
        data = json.loads(payload)

        self.assertEqual(status, 413)
        self.assertIn("application/json", content_type)
        self.assertEqual(data["error"], "request body too large")


    def test_summary_endpoint_rejects_missing_corpus(self):
        status, content_type, payload = self.request("GET", "/api/summary?corpus=data/missing")
        data = json.loads(payload)

        self.assertEqual(status, 400)
        self.assertIn("application/json", content_type)
        self.assertIn("source_works.json", data["error"])

    def test_ask_endpoint_returns_json_for_agent_failure(self):
        with mock.patch(
            "islamic_history_engine.web.build_ask_payload",
            side_effect=RuntimeError("simulated render failure"),
        ):
            status, content_type, payload = self.request(
                "POST",
                "/api/ask",
                {
                    "corpus": "data/badr",
                    "question": "What do sources say about the Muslim force count at Badr?",
                },
            )
        data = json.loads(payload)

        self.assertEqual(status, 500)
        self.assertIn("application/json", content_type)
        self.assertEqual(data["error"], "agent response failed: simulated render failure")


if __name__ == "__main__":
    unittest.main()
