from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Mapping, Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .agent import AgentEvidenceRecord, AgentResponse
from .models import Assertion, Claim, Passage, SourceFamily, SourceWork, Witness
from .repository import Corpus


@dataclass(frozen=True)
class GroundedEvidenceItem:
    assertion_id: str
    claim_id: str
    passage_id: str
    claim_text: str
    passage_text: str
    assertion_type: str
    confidence: float
    review_status: str
    source_work_id: str
    source_work_title: str
    source_family: str
    witness_id: str
    witness_label: str
    source_layer: str = ""
    source_boundary: str = ""
    cautions: dict[str, str] = field(default_factory=dict)
    notes: str = ""


@dataclass(frozen=True)
class GroundedPromptPackage:
    question: str
    prompt: str
    evidence_items: list[GroundedEvidenceItem]


@dataclass(frozen=True)
class LLMDraft:
    output_type: str
    answer: str
    prompt_package: GroundedPromptPackage | None = None


class LLMConfigurationError(ValueError):
    """Raised when IHDE_LLM_* environment values are incomplete or invalid."""


class LLMRuntimeError(RuntimeError):
    """Raised when a configured LLM client fails during completion."""


class LLMClient(Protocol):
    def complete(self, package: GroundedPromptPackage) -> str:
        """Return a drafted answer for a bounded prompt package."""


@dataclass(frozen=True)
class OpenAICompatibleLLMClient:
    model: str
    api_key: str
    base_url: str = "https://api.openai.com/v1"
    timeout_seconds: float = 30.0

    def complete(self, package: GroundedPromptPackage) -> str:
        endpoint = f"{self.base_url.rstrip('/')}/chat/completions"
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "You draft grounded research answers only from supplied evidence.",
                },
                {"role": "user", "content": package.prompt},
            ],
        }
        request = Request(
            endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                data = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            detail = _http_error_detail(exc)
            raise LLMRuntimeError(f"LLM request failed with HTTP {exc.code}{detail}") from exc
        except URLError as exc:
            raise LLMRuntimeError(f"LLM request failed: {exc.reason}") from exc
        except TimeoutError as exc:
            raise LLMRuntimeError("LLM request timed out") from exc
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise LLMRuntimeError("LLM response was not valid JSON") from exc

        try:
            return str(data["choices"][0]["message"]["content"])
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMRuntimeError("LLM response did not include choices[0].message.content") from exc


class FakeLLMClient:
    def __init__(self, responses: list[str] | None = None):
        self.responses = list(responses or [])
        self.calls: list[GroundedPromptPackage] = []

    def complete(self, package: GroundedPromptPackage) -> str:
        self.calls.append(package)
        if self.responses:
            return self.responses.pop(0)
        return ""


def configured_llm_client(env: Mapping[str, str] | None = None) -> LLMClient | None:
    values = os.environ if env is None else env
    provider = values.get("IHDE_LLM_PROVIDER", "").strip().lower()
    if not provider:
        return None
    if provider not in {"openai", "openai-compatible"}:
        raise LLMConfigurationError(f"unsupported IHDE_LLM_PROVIDER: {provider}")

    model = values.get("IHDE_LLM_MODEL", "").strip()
    if not model:
        raise LLMConfigurationError("IHDE_LLM_MODEL is required when IHDE_LLM_PROVIDER is set")
    api_key = values.get("IHDE_LLM_API_KEY", "").strip()
    if not api_key:
        raise LLMConfigurationError("IHDE_LLM_API_KEY is required when IHDE_LLM_PROVIDER is set")

    base_url = values.get("IHDE_LLM_BASE_URL", "").strip() or "https://api.openai.com/v1"
    timeout_seconds = _configured_timeout(values)
    return OpenAICompatibleLLMClient(
        model=model,
        api_key=api_key,
        base_url=base_url,
        timeout_seconds=timeout_seconds,
    )


def _configured_timeout(values: Mapping[str, str]) -> float:
    raw_timeout = values.get("IHDE_LLM_TIMEOUT_SECONDS", "").strip()
    if not raw_timeout:
        return 30.0
    try:
        timeout_seconds = float(raw_timeout)
    except ValueError as exc:
        raise LLMConfigurationError("IHDE_LLM_TIMEOUT_SECONDS must be a positive number") from exc
    if timeout_seconds <= 0:
        raise LLMConfigurationError("IHDE_LLM_TIMEOUT_SECONDS must be a positive number")
    return timeout_seconds


def _http_error_detail(exc: HTTPError, limit: int = 240) -> str:
    try:
        raw = exc.read(limit + 1)
    finally:
        exc.close()
    detail = raw.decode("utf-8", errors="replace")
    detail = " ".join(detail.split())
    if not detail:
        return ""
    if len(detail) > limit:
        detail = f"{detail[:limit]}..."
    return f": {detail}"


def build_grounded_prompt_package(
    question: str,
    response: AgentResponse,
    corpus: Corpus,
) -> GroundedPromptPackage:
    evidence_items = [
        _evidence_item(record, corpus)
        for record in response.evidence_records
    ]
    prompt = _render_prompt(question, response, evidence_items)
    return GroundedPromptPackage(
        question=question,
        prompt=prompt,
        evidence_items=evidence_items,
    )


def draft_grounded_answer(
    question: str,
    response: AgentResponse,
    corpus: Corpus,
    client: LLMClient,
) -> LLMDraft:
    if response.output_type == "insufficient_evidence" or not response.evidence_records:
        summary = response.summary or "Insufficient evidence in the selected corpus evidence."
        return LLMDraft(
            output_type="insufficient_evidence",
            answer=summary,
        )
    package = build_grounded_prompt_package(question, response, corpus)
    return LLMDraft(
        output_type="llm_draft",
        answer=client.complete(package),
        prompt_package=package,
    )


def render_llm_draft(draft: LLMDraft) -> str:
    lines = ["# LLM Response", ""]
    if draft.output_type == "insufficient_evidence":
        lines.extend(["## Insufficient Evidence", "", draft.answer, ""])
        return "\n".join(lines)
    lines.extend(["## LLM Draft", "", draft.answer, ""])
    if draft.prompt_package is not None and draft.prompt_package.evidence_items:
        lines.extend(["## Evidence Used", ""])
        for item in draft.prompt_package.evidence_items:
            lines.append(
                f"- `{item.passage_id}`; assertion: `{item.assertion_id}`; "
                f"claim: `{item.claim_id}`"
            )
        lines.append("")
    return "\n".join(lines)


def _evidence_item(record: AgentEvidenceRecord, corpus: Corpus) -> GroundedEvidenceItem:
    assertion = _get_assertion(corpus, record.assertion_id)
    _validate_record_matches_assertion(record, assertion)
    claim = _get_claim(corpus, record.claim_id)
    passage = _get_passage(corpus, record.passage_id)
    witness = _get_witness(corpus, passage.witness_id)
    source_work = _get_source_work(corpus, witness.source_work_id)
    cautions = _cautions(assertion, claim, passage, witness, source_work)
    return GroundedEvidenceItem(
        assertion_id=record.assertion_id,
        claim_id=record.claim_id,
        passage_id=record.passage_id,
        claim_text=claim.text,
        passage_text=passage.text,
        assertion_type=record.assertion_type.value,
        confidence=record.confidence,
        review_status=record.review_status.value,
        source_work_id=source_work.id,
        source_work_title=source_work.title,
        source_family=source_work.family.value,
        witness_id=witness.id,
        witness_label=witness.label,
        source_layer=str(claim.qualifiers.get("source_layer", "")),
        source_boundary=_source_boundary(claim, passage),
        cautions=cautions,
        notes=assertion.notes,
    )


def _validate_record_matches_assertion(record: AgentEvidenceRecord, assertion: Assertion) -> None:
    mismatches = []
    if assertion.claim_id != record.claim_id:
        mismatches.append(f"expected claim_id {assertion.claim_id}, got {record.claim_id}")
    if assertion.passage_id != record.passage_id:
        mismatches.append(f"expected passage_id {assertion.passage_id}, got {record.passage_id}")
    if mismatches:
        details = "; ".join(mismatches)
        raise ValueError(f"inconsistent evidence record for assertion {record.assertion_id}: {details}")


def _render_prompt(
    question: str,
    response: AgentResponse,
    evidence_items: list[GroundedEvidenceItem],
) -> str:
    lines = [
        "You are drafting a grounded Islamic history research answer.",
        "",
        "Rules:",
        "- Answer only from the supplied evidence items.",
        "- Cite passage/assertion/claim IDs for every substantive claim.",
        "- Separate primary reports, tafsir, modern analysis, and dataset/source leads.",
        "- Mark disagreements and variants explicitly.",
        "- Refuse or say insufficient evidence when supplied evidence is missing.",
        "- Never treat Musa ibn Uqba or Urwa source leads as direct answer evidence.",
        "",
        f"User question: {question}",
        f"Deterministic response mode: {response.mode.value}",
        f"Deterministic output type: {response.output_type}",
        "",
        "Supplied evidence items follow. Do not use any other corpus material.",
    ]
    categories = [
        ("Primary reports", "primary_reports"),
        ("Tafsir", "tafsir"),
        ("Modern analysis", "modern_analysis"),
        ("Dataset/source leads", "dataset_source_leads"),
    ]
    for heading, category in categories:
        lines.extend(["", f"## {heading}"])
        category_items = [
            item for item in evidence_items if _evidence_category(item) == category
        ]
        if not category_items:
            lines.append("(none selected)")
            continue
        for item in category_items:
            lines.append(_evidence_item_json(item))
    return "\n".join(lines)


def _evidence_item_json(item: GroundedEvidenceItem) -> str:
    payload = {
        "passage_id": item.passage_id,
        "assertion_id": item.assertion_id,
        "claim_id": item.claim_id,
        "claim_text": item.claim_text,
        "passage_text": item.passage_text,
        "assertion_type": item.assertion_type,
        "confidence": item.confidence,
        "review_status": item.review_status,
        "source_work": {
            "id": item.source_work_id,
            "title": item.source_work_title,
            "family": item.source_family,
        },
        "witness": {
            "id": item.witness_id,
            "label": item.witness_label,
        },
        "source_layer": item.source_layer,
        "source_boundary": item.source_boundary,
        "cautions": item.cautions,
        "notes": item.notes,
    }
    return json.dumps(payload, ensure_ascii=False, sort_keys=True)


def _evidence_category(item: GroundedEvidenceItem) -> str:
    if _is_dataset_or_source_lead(item):
        return "dataset_source_leads"
    if item.source_family in {SourceFamily.MODERN_ACADEMIC.value, SourceFamily.MODERN_MUSLIM.value}:
        return "modern_analysis"
    if "tafsir" in item.source_layer.lower() or "tafsir" in item.source_work_title.lower():
        return "tafsir"
    return "primary_reports"


def _is_dataset_or_source_lead(item: GroundedEvidenceItem) -> bool:
    source_text = " ".join(
        [
            item.claim_text,
            item.source_layer,
            item.source_boundary,
            json.dumps(item.cautions, sort_keys=True),
            item.notes,
        ]
    ).lower()
    return (
        item.source_family == SourceFamily.DATASET.value
        or "source_lead" in source_text
        or "source_dependency" in source_text
        or "musa ibn uqba" in source_text
        or "urwa" in source_text
        or "not_independent_direct_event_confirmation" in source_text
    )


def _source_boundary(claim: Claim, passage: Passage) -> str:
    values = []
    for metadata in [claim.qualifiers, passage.metadata]:
        for key in ["source_boundary", "source_anchor_scope", "source_anchor_note"]:
            value = metadata.get(key)
            if value:
                values.append(f"{key}={value}")
    return "; ".join(values)


def _cautions(
    assertion: Assertion,
    claim: Claim,
    passage: Passage,
    witness: Witness,
    source_work: SourceWork,
) -> dict[str, str]:
    cautions = {}
    for label, metadata in [
        ("claim_qualifiers", claim.qualifiers),
        ("passage_metadata", passage.metadata),
        ("witness_metadata", witness.metadata),
        ("source_work_metadata", source_work.metadata),
    ]:
        caution_text = _caution_text(metadata)
        if caution_text:
            cautions[label] = caution_text
    if assertion.notes:
        cautions["assertion_notes"] = assertion.notes
    return cautions


def _caution_text(metadata: dict[str, object]) -> str:
    return "; ".join(
        f"{key}={value}"
        for key, value in sorted(metadata.items())
        if "caution" in key.lower() and value
    )


def _get_assertion(corpus: Corpus, assertion_id: str) -> Assertion:
    assertion = corpus.assertions.get(assertion_id)
    if assertion is None:
        raise ValueError(f"missing assertion in corpus: {assertion_id}")
    return assertion


def _get_claim(corpus: Corpus, claim_id: str) -> Claim:
    claim = corpus.claims.get(claim_id)
    if claim is None:
        raise ValueError(f"missing claim in corpus: {claim_id}")
    return claim


def _get_passage(corpus: Corpus, passage_id: str) -> Passage:
    passage = corpus.passages.get(passage_id)
    if passage is None:
        raise ValueError(f"missing passage in corpus: {passage_id}")
    return passage


def _get_witness(corpus: Corpus, witness_id: str) -> Witness:
    witness = corpus.witnesses.get(witness_id)
    if witness is None:
        raise ValueError(f"missing witness in corpus: {witness_id}")
    return witness


def _get_source_work(corpus: Corpus, source_work_id: str) -> SourceWork:
    source_work = corpus.source_works.get(source_work_id)
    if source_work is None:
        raise ValueError(f"missing source work in corpus: {source_work_id}")
    return source_work
