import http.client
import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest import mock

from islamic_history_engine.repository import load_corpus
from islamic_history_engine.web import (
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
