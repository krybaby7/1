import io
import json
import os
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

import islamic_history_engine.llm as ihde_llm
from islamic_history_engine.agent import AgentEvidenceRecord, AgentMode, AgentResponse, ResearchAgent
from islamic_history_engine.llm import (
    FakeLLMClient,
    build_grounded_prompt_package,
    draft_grounded_answer,
    render_llm_draft,
)
from islamic_history_engine.models import SourceScope
from islamic_history_engine.render import render_response
from islamic_history_engine.repository import load_corpus


FIXTURE_ROOT = Path("data/badr")


class FakeHTTPResponse:
    def __init__(self, body: bytes):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def read(self) -> bytes:
        return self.body


def _response_for_assertions(corpus, assertion_ids):
    records = []
    for assertion_id in assertion_ids:
        assertion = corpus.assertions[assertion_id]
        records.append(
            AgentEvidenceRecord(
                assertion_id=assertion.id,
                claim_id=assertion.claim_id,
                passage_id=assertion.passage_id,
                assertion_type=assertion.assertion_type,
                confidence=assertion.confidence,
                review_status=assertion.review_status,
            )
        )
    return AgentResponse(
        mode=AgentMode.ANSWER,
        output_type="grounded_answer",
        summary="Synthetic grounded response.",
        evidence_passage_ids=sorted({record.passage_id for record in records}),
        claim_ids=sorted({record.claim_id for record in records}),
        evidence_records=records,
    )


class GroundedLLMTests(unittest.TestCase):
    def setUp(self):
        self.corpus = load_corpus(FIXTURE_ROOT)

    def test_default_agent_rendering_stays_on_deterministic_path(self):
        agent = ResearchAgent.from_corpus(self.corpus)
        response = agent.answer("What is the Muslim force count at Badr?")

        markdown = render_response(response, self.corpus)

        self.assertIn("# Research Response", markdown)
        self.assertIn("## Answer", markdown)
        self.assertIn("## Evidence", markdown)
        self.assertIn("assertion:ibn-ishaq-count-313", markdown)
        self.assertNotIn("LLM Draft", markdown)

    def test_prompt_includes_only_agent_selected_evidence(self):
        response = _response_for_assertions(self.corpus, ["assertion:ibn-ishaq-count-313"])

        package = build_grounded_prompt_package(
            "What is the Muslim force count at Badr?",
            response,
            self.corpus,
        )

        self.assertIn("assertion:ibn-ishaq-count-313", package.prompt)
        self.assertIn("claim:badr-muslim-count-313", package.prompt)
        self.assertIn("passage:ibn-ishaq-badr-count", package.prompt)
        self.assertNotIn("assertion:waqidi-count-rounded", package.prompt)
        self.assertNotIn("claim:badr-muslim-count-rounded-larger", package.prompt)
        self.assertNotIn("passage:waqidi-badr-count", package.prompt)
        self.assertEqual(["assertion:ibn-ishaq-count-313"], [item.assertion_id for item in package.evidence_items])
        self.assertEqual("A source reports that the Muslim force at Badr numbered about 313.", package.evidence_items[0].claim_text)

    def test_prompt_excludes_unselected_summary_claims_and_legacy_id_lists(self):
        response = _response_for_assertions(self.corpus, ["assertion:ibn-ishaq-count-313"])
        response = AgentResponse(
            mode=response.mode,
            output_type=response.output_type,
            summary=(
                "Leaky deterministic summary says assertion:waqidi-count-rounded "
                "and claim:badr-muslim-count-rounded-larger from passage:waqidi-badr-count "
                "give a larger rounded count for the Muslim force at Badr."
            ),
            evidence_passage_ids=["passage:ibn-ishaq-badr-count", "passage:waqidi-badr-count"],
            claim_ids=["claim:badr-muslim-count-313", "claim:badr-muslim-count-rounded-larger"],
            evidence_records=response.evidence_records,
        )

        package = build_grounded_prompt_package(
            "What is the Muslim force count at Badr?",
            response,
            self.corpus,
        )

        self.assertIn("assertion:ibn-ishaq-count-313", package.prompt)
        self.assertIn("claim:badr-muslim-count-313", package.prompt)
        self.assertIn("passage:ibn-ishaq-badr-count", package.prompt)
        self.assertNotIn("Leaky deterministic summary", package.prompt)
        self.assertNotIn("assertion:waqidi-count-rounded", package.prompt)
        self.assertNotIn("claim:badr-muslim-count-rounded-larger", package.prompt)
        self.assertNotIn("passage:waqidi-badr-count", package.prompt)
        self.assertNotIn("larger rounded count", package.prompt)

    def test_prompt_never_includes_unselected_sibling_fact_from_same_passage(self):
        assertion = self.corpus.assertions["assertion:muslim-1763-muslim-count-319"]
        passage = self.corpus.passages[assertion.passage_id]
        self.corpus.passages[passage.id] = replace(
            passage,
            text=(
                passage.text
                + " SECRET_SIBLING_FACT: seventy prisoners were captured."
            ),
        )
        response = _response_for_assertions(self.corpus, [assertion.id])

        package = build_grounded_prompt_package(
            "What was the Muslim force count at Badr?",
            response,
            self.corpus,
        )

        self.assertIn(self.corpus.claims[assertion.claim_id].text, package.prompt)
        self.assertNotIn("SECRET_SIBLING_FACT", package.prompt)
        self.assertFalse(hasattr(package.evidence_items[0], "passage_text"))

    def test_prompt_rejects_stale_evidence_record_with_mismatched_valid_ids(self):
        assertion = self.corpus.assertions["assertion:ibn-ishaq-count-313"]
        response = AgentResponse(
            mode=AgentMode.ANSWER,
            output_type="grounded_answer",
            summary="Synthetic grounded response.",
            evidence_records=[
                AgentEvidenceRecord(
                    assertion_id=assertion.id,
                    claim_id="claim:badr-muslim-count-rounded-larger",
                    passage_id="passage:waqidi-badr-count",
                    assertion_type=assertion.assertion_type,
                    confidence=assertion.confidence,
                    review_status=assertion.review_status,
                )
            ],
        )

        with self.assertRaisesRegex(
            ValueError,
            (
                "inconsistent evidence record for assertion assertion:ibn-ishaq-count-313: "
                "expected claim_id claim:badr-muslim-count-313, got claim:badr-muslim-count-rounded-larger; "
                "expected passage_id passage:ibn-ishaq-badr-count, got passage:waqidi-badr-count"
            ),
        ):
            build_grounded_prompt_package(
                "What is the Muslim force count at Badr?",
                response,
                self.corpus,
            )

    def test_fake_llm_response_is_rendered_with_citations(self):
        response = _response_for_assertions(self.corpus, ["assertion:ibn-ishaq-count-313"])
        client = FakeLLMClient(
            [
                "The selected report gives the Muslim force as about 313 "
                "[assertion:assertion:ibn-ishaq-count-313; "
                "claim:claim:badr-muslim-count-313; "
                "passage:passage:ibn-ishaq-badr-count]."
            ]
        )

        draft = draft_grounded_answer(
            "What is the Muslim force count at Badr?",
            response,
            self.corpus,
            client,
        )
        markdown = render_llm_draft(draft)

        self.assertEqual(1, len(client.calls))
        self.assertIn("## LLM Draft", markdown)
        self.assertIn("about 313", markdown)
        self.assertIn("claim:badr-muslim-count-313", markdown)
        self.assertIn("assertion:ibn-ishaq-count-313", markdown)
        self.assertIn("passage:ibn-ishaq-badr-count", markdown)

    def test_valid_fixed_grammar_citation_is_accepted(self):
        response = _response_for_assertions(
            self.corpus,
            ["assertion:ibn-ishaq-count-313"],
        )
        client = FakeLLMClient(
            [
                "The report gives about 313 Muslims "
                "[assertion:assertion:ibn-ishaq-count-313; "
                "claim:claim:badr-muslim-count-313; "
                "passage:passage:ibn-ishaq-badr-count]."
            ]
        )

        draft = draft_grounded_answer(
            "What was the Muslim force count at Badr?",
            response,
            self.corpus,
            client,
        )

        self.assertEqual("llm_draft", draft.output_type)

    def test_draft_without_citations_is_rejected(self):
        response = _response_for_assertions(
            self.corpus,
            ["assertion:ibn-ishaq-count-313"],
        )
        client = FakeLLMClient(["Uncited answer."])

        with self.assertRaises(ihde_llm.LLMGroundingValidationError):
            draft_grounded_answer(
                "What was the Muslim force count at Badr?",
                response,
                self.corpus,
                client,
            )

    def test_alternate_order_or_combined_citation_is_rejected(self):
        response = _response_for_assertions(
            self.corpus,
            ["assertion:ibn-ishaq-count-313"],
        )
        invalid = (
            "[claim:claim:badr-muslim-count-313; "
            "assertion:assertion:ibn-ishaq-count-313; "
            "passage:passage:ibn-ishaq-badr-count]"
        )

        with self.assertRaises(ihde_llm.LLMGroundingValidationError):
            draft_grounded_answer(
                "What was the Muslim force count at Badr?",
                response,
                self.corpus,
                FakeLLMClient([invalid]),
            )

    def test_unknown_ids_are_rejected(self):
        response = _response_for_assertions(
            self.corpus,
            ["assertion:ibn-ishaq-count-313"],
        )
        invalid = "[assertion:assertion:missing; claim:claim:missing; passage:passage:missing]"

        with self.assertRaises(ihde_llm.LLMGroundingValidationError):
            draft_grounded_answer(
                "What was the Muslim force count at Badr?",
                response,
                self.corpus,
                FakeLLMClient([invalid]),
            )

    def test_mismatched_triple_is_rejected(self):
        response = _response_for_assertions(
            self.corpus,
            ["assertion:ibn-ishaq-count-313"],
        )
        invalid = (
            "[assertion:assertion:ibn-ishaq-count-313; "
            "claim:claim:badr-muslim-count-rounded-larger; "
            "passage:passage:waqidi-badr-count]"
        )

        with self.assertRaises(ihde_llm.LLMGroundingValidationError):
            draft_grounded_answer(
                "What was the Muslim force count at Badr?",
                response,
                self.corpus,
                FakeLLMClient([invalid]),
            )

    def test_comparison_draft_must_cite_every_supplied_cluster(self):
        agent = ResearchAgent.from_corpus(self.corpus)
        response = agent.answer(
            "Where do classical reports disagree or vary about Badr?",
            source_scope=SourceScope.REPORTS,
        )
        first = response.evidence_records[0]
        answer = (
            f"[assertion:{first.assertion_id}; claim:{first.claim_id}; "
            f"passage:{first.passage_id}]"
        )

        with self.assertRaisesRegex(
            ihde_llm.LLMGroundingValidationError,
            "missing variant cluster citations",
        ):
            draft_grounded_answer(
                "Where do classical reports disagree or vary about Badr?",
                response,
                self.corpus,
                FakeLLMClient([answer]),
            )

    def test_insufficient_evidence_does_not_call_fake_client_and_renders_refusal(self):
        response = AgentResponse(
            mode=AgentMode.ANSWER,
            output_type="insufficient_evidence",
            summary="Insufficient evidence in the loaded corpus to answer this question.",
        )
        client = FakeLLMClient(["This should not be used."])

        draft = draft_grounded_answer(
            "What happened in Andalusia?",
            response,
            self.corpus,
            client,
        )
        markdown = render_llm_draft(draft)

        self.assertEqual([], client.calls)
        self.assertEqual("insufficient_evidence", draft.output_type)
        self.assertIn("## Insufficient Evidence", markdown)
        self.assertIn("Insufficient evidence", markdown)

    def test_prompt_uses_propagated_evidence_role_without_name_heuristics(self):
        agent = ResearchAgent.from_corpus(self.corpus)
        direct = agent.answer(
            "What classical reports describe Badr's trigger?",
            source_scope=SourceScope.REPORTS,
        )
        package = build_grounded_prompt_package("question", direct, self.corpus)
        urwa = next(
            item
            for item in package.evidence_items
            if item.assertion_id == "assertion:tabari-badr-trigger-amr-hadrami"
        )
        self.assertEqual("direct", urwa.evidence_role)

        leads = agent.answer(
            "What source leads does the corpus preserve for Urwa?"
        )
        lead_package = build_grounded_prompt_package(
            "question",
            leads,
            self.corpus,
        )
        transmission = next(
            item
            for item in lead_package.evidence_items
            if item.assertion_id == "assertion:tabari-badr-isnad-source-variant"
        )
        self.assertEqual("source_lead", transmission.evidence_role)

    def test_prompt_groups_by_scope_cluster_and_role_with_ready_citations(self):
        agent = ResearchAgent.from_corpus(self.corpus)
        response = agent.answer(
            "Compare both reports and modern analysis of Badr",
            source_scope=SourceScope.BOTH,
        )

        package = build_grounded_prompt_package("question", response, self.corpus)

        self.assertIn("## Reports", package.prompt)
        self.assertIn("### Variant cluster:", package.prompt)
        self.assertIn("## Analysis", package.prompt)
        self.assertIn("### Analytical perspectives", package.prompt)
        self.assertIn("#### Direct evidence", package.prompt)
        self.assertIn("#### Source leads", package.prompt)
        first = package.evidence_items[0]
        self.assertIn(
            (
                f"[assertion:{first.assertion_id}; claim:{first.claim_id}; "
                f"passage:{first.passage_id}]"
            ),
            package.prompt,
        )

    def test_prompt_preserves_waqidi_caution_when_waqidi_evidence_is_selected(self):
        response = _response_for_assertions(self.corpus, ["assertion:waqidi-count-rounded"])

        package = build_grounded_prompt_package(
            "What is the Muslim force count at Badr?",
            response,
            self.corpus,
        )

        self.assertIn("assertion:waqidi-count-rounded", package.prompt)
        self.assertIn("waqidi_heavily_criticized_use_for_variant_mapping_not_standalone_proof", package.prompt)
        self.assertIn(
            "waqidi_heavily_criticized_use_for_variant_mapping_not_standalone_proof",
            package.evidence_items[0].cautions["claim_qualifiers"],
        )

    def test_configured_llm_client_returns_none_when_provider_missing(self):
        configured_client = getattr(ihde_llm, "configured_llm_client", None)
        self.assertIsNotNone(configured_client, "configured_llm_client should exist")

        client = configured_client({})

        self.assertIsNone(client)

    def test_configured_llm_client_constructs_openai_compatible_client_from_env(self):
        configured_client = getattr(ihde_llm, "configured_llm_client", None)
        self.assertIsNotNone(configured_client, "configured_llm_client should exist")

        client = configured_client(
            {
                "IHDE_LLM_PROVIDER": "openai-compatible",
                "IHDE_LLM_MODEL": "test-model",
                "IHDE_LLM_API_KEY": "test-key",
                "IHDE_LLM_BASE_URL": "https://llm.example.test/v1",
                "IHDE_LLM_TIMEOUT_SECONDS": "12.5",
            }
        )

        self.assertIsInstance(client, ihde_llm.OpenAICompatibleLLMClient)
        self.assertEqual("test-model", client.model)
        self.assertEqual("test-key", client.api_key)
        self.assertEqual("https://llm.example.test/v1", client.base_url)
        self.assertEqual(12.5, client.timeout_seconds)

    def test_configured_llm_client_loads_dotenv_when_env_not_injected(self):
        configured_client = getattr(ihde_llm, "configured_llm_client", None)
        self.assertIsNotNone(configured_client, "configured_llm_client should exist")

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / ".env"
            env_path.write_text(
                "\n".join(
                    [
                        "IHDE_LLM_PROVIDER=openai-compatible",
                        "IHDE_LLM_MODEL=dotenv-model",
                        "IHDE_LLM_API_KEY=dotenv-key",
                        "IHDE_LLM_BASE_URL=https://dotenv.example.test/v1",
                    ]
                ),
                encoding="utf-8",
            )
            with patch.dict(os.environ, {}, clear=True), patch("os.getcwd", return_value=tmpdir):
                client = configured_client()

        self.assertIsInstance(client, ihde_llm.OpenAICompatibleLLMClient)
        self.assertEqual("dotenv-model", client.model)
        self.assertEqual("dotenv-key", client.api_key)
        self.assertEqual("https://dotenv.example.test/v1", client.base_url)

    def test_configured_llm_client_constructs_anthropic_client_from_env(self):
        configured_client = getattr(ihde_llm, "configured_llm_client", None)
        self.assertIsNotNone(configured_client, "configured_llm_client should exist")

        client = configured_client(
            {
                "IHDE_LLM_PROVIDER": "anthropic",
                "IHDE_LLM_MODEL": "claude-test-model",
                "ANTHROPIC_API_KEY": "anthropic-key",
                "IHDE_LLM_TIMEOUT_SECONDS": "45",
            }
        )

        self.assertIsInstance(client, ihde_llm.AnthropicLLMClient)
        self.assertEqual("claude-test-model", client.model)
        self.assertEqual("anthropic-key", client.api_key)
        self.assertEqual("https://api.anthropic.com/v1", client.base_url)
        self.assertEqual(45.0, client.timeout_seconds)

    def test_anthropic_max_tokens_defaults_to_3500(self):
        client = ihde_llm.configured_llm_client(
            {
                "IHDE_LLM_PROVIDER": "anthropic",
                "IHDE_LLM_MODEL": "claude-test",
                "ANTHROPIC_API_KEY": "key",
            }
        )

        self.assertEqual(3500, client.max_tokens)

    def test_anthropic_max_tokens_accepts_positive_integer(self):
        client = ihde_llm.configured_llm_client(
            {
                "IHDE_LLM_PROVIDER": "anthropic",
                "IHDE_LLM_MODEL": "claude-test",
                "ANTHROPIC_API_KEY": "key",
                "IHDE_LLM_MAX_TOKENS": "4096",
            }
        )

        self.assertEqual(4096, client.max_tokens)

    def test_anthropic_max_tokens_rejects_invalid_values(self):
        for raw in ("0", "-1", "1.5", "many"):
            with self.subTest(raw=raw):
                with self.assertRaisesRegex(
                    ihde_llm.LLMConfigurationError,
                    "IHDE_LLM_MAX_TOKENS must be a positive integer",
                ):
                    ihde_llm.configured_llm_client(
                        {
                            "IHDE_LLM_PROVIDER": "anthropic",
                            "IHDE_LLM_MODEL": "claude-test",
                            "ANTHROPIC_API_KEY": "key",
                            "IHDE_LLM_MAX_TOKENS": raw,
                        }
                    )

    def test_configured_llm_client_rejects_invalid_timeout(self):
        configured_client = getattr(ihde_llm, "configured_llm_client", None)
        self.assertIsNotNone(configured_client, "configured_llm_client should exist")

        with self.assertRaisesRegex(ihde_llm.LLMConfigurationError, "IHDE_LLM_TIMEOUT_SECONDS"):
            configured_client(
                {
                    "IHDE_LLM_PROVIDER": "openai-compatible",
                    "IHDE_LLM_MODEL": "test-model",
                    "IHDE_LLM_API_KEY": "test-key",
                    "IHDE_LLM_TIMEOUT_SECONDS": "not-a-number",
                }
            )

    def test_configured_llm_client_rejects_missing_required_env(self):
        configured_client = getattr(ihde_llm, "configured_llm_client", None)
        self.assertIsNotNone(configured_client, "configured_llm_client should exist")

        with self.assertRaisesRegex(ihde_llm.LLMConfigurationError, "IHDE_LLM_MODEL"):
            configured_client(
                {
                    "IHDE_LLM_PROVIDER": "openai-compatible",
                    "IHDE_LLM_API_KEY": "test-key",
                }
            )

    def test_configured_llm_client_rejects_unsupported_provider(self):
        configured_client = getattr(ihde_llm, "configured_llm_client", None)
        self.assertIsNotNone(configured_client, "configured_llm_client should exist")

        with self.assertRaisesRegex(ihde_llm.LLMConfigurationError, "unsupported IHDE_LLM_PROVIDER"):
            configured_client(
                {
                    "IHDE_LLM_PROVIDER": "imaginary",
                    "IHDE_LLM_MODEL": "test-model",
                    "IHDE_LLM_API_KEY": "test-key",
                }
            )

    def test_openai_compatible_client_wraps_malformed_json_response(self):
        response = _response_for_assertions(self.corpus, ["assertion:ibn-ishaq-count-313"])
        package = build_grounded_prompt_package(
            "What is the Muslim force count at Badr?",
            response,
            self.corpus,
        )
        client = ihde_llm.OpenAICompatibleLLMClient(
            model="test-model",
            api_key="test-key",
            base_url="https://llm.example.test/v1",
        )

        with patch("islamic_history_engine.llm.urlopen", return_value=FakeHTTPResponse(b"{not-json")):
            with self.assertRaisesRegex(ihde_llm.LLMRuntimeError, "valid JSON"):
                client.complete(package)

    def test_openai_compatible_client_truncates_http_error_body(self):
        response = _response_for_assertions(self.corpus, ["assertion:ibn-ishaq-count-313"])
        package = build_grounded_prompt_package(
            "What is the Muslim force count at Badr?",
            response,
            self.corpus,
        )
        client = ihde_llm.OpenAICompatibleLLMClient(
            model="test-model",
            api_key="test-key",
            base_url="https://llm.example.test/v1",
        )
        long_body = ("provider detail " + ("x" * 1000) + "SECRET_TAIL").encode("utf-8")
        http_error = HTTPError(
            url="https://llm.example.test/v1/chat/completions",
            code=500,
            msg="Internal Server Error",
            hdrs={},
            fp=io.BytesIO(long_body),
        )

        with patch("islamic_history_engine.llm.urlopen", side_effect=http_error):
            with self.assertRaises(ihde_llm.LLMRuntimeError) as caught:
                client.complete(package)

        message = str(caught.exception)
        self.assertIn("HTTP 500", message)
        self.assertIn("provider detail", message)
        self.assertLess(len(message), 400)
        self.assertNotIn("SECRET_TAIL", message)

    def test_openai_length_finish_reason_raises_without_returning_partial_text(self):
        response = _response_for_assertions(
            self.corpus,
            ["assertion:ibn-ishaq-count-313"],
        )
        package = build_grounded_prompt_package("question", response, self.corpus)
        client = ihde_llm.OpenAICompatibleLLMClient(
            model="test-model",
            api_key="key",
        )
        body = json.dumps(
            {
                "choices": [
                    {
                        "finish_reason": "length",
                        "message": {"content": "PARTIAL_TEXT"},
                    }
                ],
            }
        ).encode()

        with patch("islamic_history_engine.llm.urlopen", return_value=FakeHTTPResponse(body)):
            with self.assertRaises(ihde_llm.LLMTruncationError):
                client.complete(package)

    def test_anthropic_client_posts_messages_request_and_reads_text_response(self):
        response = _response_for_assertions(self.corpus, ["assertion:ibn-ishaq-count-313"])
        package = build_grounded_prompt_package(
            "What is the Muslim force count at Badr?",
            response,
            self.corpus,
        )
        client = ihde_llm.AnthropicLLMClient(
            model="claude-test-model",
            api_key="anthropic-key",
            base_url="https://anthropic.example.test/v1",
        )
        body = b'{"content":[{"type":"text","text":"Grounded answer."}]}'
        captured = {}

        def fake_urlopen(request, timeout):
            captured["url"] = request.full_url
            captured["timeout"] = timeout
            captured["headers"] = dict(request.header_items())
            captured["payload"] = request.data.decode("utf-8")
            return FakeHTTPResponse(body)

        with patch("islamic_history_engine.llm.urlopen", side_effect=fake_urlopen):
            answer = client.complete(package)

        self.assertEqual("Grounded answer.", answer)
        self.assertEqual("https://anthropic.example.test/v1/messages", captured["url"])
        self.assertEqual("anthropic-key", captured["headers"].get("X-api-key"))
        self.assertEqual("2023-06-01", captured["headers"].get("Anthropic-version"))
        self.assertIn('"model": "claude-test-model"', captured["payload"])
        self.assertIn('"max_tokens"', captured["payload"])

    def test_anthropic_max_tokens_stop_reason_raises_without_returning_partial_text(self):
        response = _response_for_assertions(
            self.corpus,
            ["assertion:ibn-ishaq-count-313"],
        )
        package = build_grounded_prompt_package("question", response, self.corpus)
        client = ihde_llm.AnthropicLLMClient(
            model="claude-test",
            api_key="key",
        )
        body = json.dumps(
            {
                "stop_reason": "max_tokens",
                "content": [{"type": "text", "text": "PARTIAL_TEXT"}],
            }
        ).encode()

        with patch("islamic_history_engine.llm.urlopen", return_value=FakeHTTPResponse(body)):
            with self.assertRaises(ihde_llm.LLMTruncationError):
                client.complete(package)


if __name__ == "__main__":
    unittest.main()
