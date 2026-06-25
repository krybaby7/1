from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping, Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .agent import AgentEvidenceRecord, AgentResponse
from .models import Assertion, Claim, Passage, SourceWork, Witness
from .repository import Corpus


CITATION_RE = re.compile(
    r"\[assertion:([A-Za-z0-9._:-]+); "
    r"claim:([A-Za-z0-9._:-]+); "
    r"passage:([A-Za-z0-9._:-]+)\]"
)


@dataclass(frozen=True)
class GroundedEvidenceItem:
    assertion_id: str
    claim_id: str
    passage_id: str
    claim_text: str
    citation_anchors: dict[str, str]
    assertion_type: str
    confidence: float
    review_status: str
    evidence_role: str
    source_scope: str
    variant_cluster_id: str
    analysis_relation_kind: str
    source_work_id: str
    source_work_title: str
    source_family: str
    witness_id: str
    witness_label: str
    cautions: dict[str, str] = field(default_factory=dict)
    notes: str = ""


@dataclass(frozen=True)
class GroundedPromptPackage:
    question: str
    prompt: str
    evidence_items: list[GroundedEvidenceItem]
    required_variant_cluster_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class LLMDraft:
    output_type: str
    answer: str
    prompt_package: GroundedPromptPackage | None = None


class LLMConfigurationError(ValueError):
    """Raised when IHDE_LLM_* environment values are incomplete or invalid."""


class LLMRuntimeError(RuntimeError):
    """Raised when a configured LLM client fails during completion."""


class LLMTruncationError(LLMRuntimeError):
    """Raised when a provider stops because the output-token limit was reached."""


class LLMGroundingValidationError(LLMRuntimeError):
    """Raised when an LLM draft is not grounded in its prompt package."""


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
            choice = data["choices"][0]
            if choice.get("finish_reason") == "length":
                raise LLMTruncationError("OpenAI-compatible response was truncated at length")
            return str(choice["message"]["content"])
        except LLMTruncationError:
            raise
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMRuntimeError("LLM response did not include choices[0].message.content") from exc


@dataclass(frozen=True)
class AnthropicLLMClient:
    model: str
    api_key: str
    base_url: str = "https://api.anthropic.com/v1"
    timeout_seconds: float = 30.0
    max_tokens: int = 1200

    def complete(self, package: GroundedPromptPackage) -> str:
        endpoint = f"{self.base_url.rstrip('/')}/messages"
        payload = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "system": "You draft grounded research answers only from supplied evidence.",
            "messages": [
                {"role": "user", "content": package.prompt},
            ],
        }
        request = Request(
            endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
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

        if data.get("stop_reason") == "max_tokens":
            raise LLMTruncationError("Anthropic response was truncated at max_tokens")

        try:
            content = data["content"]
        except KeyError as exc:
            raise LLMRuntimeError("LLM response did not include content") from exc
        if not isinstance(content, list):
            raise LLMRuntimeError("LLM response content was not a list")
        text_parts = [
            str(item["text"])
            for item in content
            if isinstance(item, dict) and item.get("type") == "text" and "text" in item
        ]
        if not text_parts:
            raise LLMRuntimeError("LLM response did not include text content")
        return "\n".join(text_parts)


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
    if env is None:
        load_env_file()
    values = os.environ if env is None else env
    provider = values.get("IHDE_LLM_PROVIDER", "").strip().lower()
    if not provider:
        return None
    if provider not in {"openai", "openai-compatible", "anthropic"}:
        raise LLMConfigurationError(f"unsupported IHDE_LLM_PROVIDER: {provider}")

    model = values.get("IHDE_LLM_MODEL", "").strip()
    if not model:
        raise LLMConfigurationError("IHDE_LLM_MODEL is required when IHDE_LLM_PROVIDER is set")
    api_key = _configured_api_key(values, provider)
    if not api_key:
        raise LLMConfigurationError("IHDE_LLM_API_KEY is required when IHDE_LLM_PROVIDER is set")

    timeout_seconds = _configured_timeout(values)
    if provider == "anthropic":
        base_url = values.get("IHDE_LLM_BASE_URL", "").strip() or "https://api.anthropic.com/v1"
        max_tokens = _configured_max_tokens(values)
        return AnthropicLLMClient(
            model=model,
            api_key=api_key,
            base_url=base_url,
            timeout_seconds=timeout_seconds,
            max_tokens=max_tokens,
        )

    base_url = values.get("IHDE_LLM_BASE_URL", "").strip() or "https://api.openai.com/v1"
    return OpenAICompatibleLLMClient(
        model=model,
        api_key=api_key,
        base_url=base_url,
        timeout_seconds=timeout_seconds,
    )


def load_env_file(path: str | os.PathLike[str] | None = None) -> None:
    env_path = Path(path) if path is not None else Path(os.getcwd()) / ".env"
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        parsed = _parse_env_line(raw_line)
        if parsed is None:
            continue
        key, value = parsed
        os.environ.setdefault(key, value)


def _parse_env_line(line: str) -> tuple[str, str] | None:
    stripped = line.strip()
    if not stripped or stripped.startswith("#"):
        return None
    if stripped.startswith("export "):
        stripped = stripped[len("export ") :].strip()
    if "=" not in stripped:
        return None
    key, value = stripped.split("=", 1)
    key = key.strip()
    value = value.strip()
    if not key:
        return None
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        value = value[1:-1]
    return key, value


def _configured_api_key(values: Mapping[str, str], provider: str) -> str:
    api_key = values.get("IHDE_LLM_API_KEY", "").strip()
    if api_key:
        return api_key
    if provider == "anthropic":
        return values.get("ANTHROPIC_API_KEY", "").strip()
    return ""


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


def _configured_max_tokens(values: Mapping[str, str]) -> int:
    raw = values.get("IHDE_LLM_MAX_TOKENS", "").strip()
    if not raw:
        return 3500
    try:
        max_tokens = int(raw)
    except ValueError as exc:
        raise LLMConfigurationError("IHDE_LLM_MAX_TOKENS must be a positive integer") from exc
    if max_tokens <= 0:
        raise LLMConfigurationError("IHDE_LLM_MAX_TOKENS must be a positive integer")
    return max_tokens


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
        required_variant_cluster_ids=_required_variant_cluster_ids(response, evidence_items),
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
    answer = client.complete(package)
    validate_grounded_draft(answer, package)
    return LLMDraft(
        output_type="llm_draft",
        answer=answer,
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


def validate_grounded_draft(
    answer: str,
    package: GroundedPromptPackage,
) -> None:
    citations = CITATION_RE.findall(answer)
    if not citations:
        raise LLMGroundingValidationError("draft contains no evidence citations")
    uncited_remainder = CITATION_RE.sub("", answer)
    if any(label in uncited_remainder for label in ("assertion:", "claim:", "passage:")):
        raise LLMGroundingValidationError("draft contains malformed evidence citation")

    by_assertion = {item.assertion_id: item for item in package.evidence_items}
    cited_clusters: set[str] = set()
    for assertion_id, claim_id, passage_id in citations:
        item = by_assertion.get(assertion_id)
        if item is None:
            raise LLMGroundingValidationError(
                f"draft cites unknown assertion ID: {assertion_id}"
            )
        if item.claim_id != claim_id or item.passage_id != passage_id:
            raise LLMGroundingValidationError(
                "draft cites mismatched assertion/claim/passage triple"
            )
        if item.variant_cluster_id:
            cited_clusters.add(item.variant_cluster_id)

    missing = set(package.required_variant_cluster_ids) - cited_clusters
    if missing:
        raise LLMGroundingValidationError(
            "missing variant cluster citations: " + ", ".join(sorted(missing))
        )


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
        citation_anchors=dict(record.citation_anchors),
        assertion_type=record.assertion_type.value,
        confidence=record.confidence,
        review_status=record.review_status.value,
        evidence_role=record.evidence_role,
        source_scope=record.source_scope.value,
        variant_cluster_id=record.variant_cluster_id,
        analysis_relation_kind=record.analysis_relation_kind,
        source_work_id=source_work.id,
        source_work_title=source_work.title,
        source_family=source_work.family.value,
        witness_id=witness.id,
        witness_label=witness.label,
        cautions=cautions,
        notes=assertion.notes,
    )


def _required_variant_cluster_ids(
    response: AgentResponse,
    evidence_items: list[GroundedEvidenceItem],
) -> tuple[str, ...]:
    if response.output_type not in {"disagreement_map", "layered_comparison"}:
        return ()
    return tuple(
        sorted(
            {
                item.variant_cluster_id
                for item in evidence_items
                if item.source_scope == "reports" and item.variant_cluster_id
            }
        )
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
        "- Use only atomic claim_text as substantive evidence.",
        "- Cite every substantive statement with [assertion:<id>; claim:<id>; passage:<id>].",
        "- Cover every supplied report variant cluster.",
        "- Keep report variants separate from analytical perspectives.",
        "- Treat evidence_role=source_lead as a lead, never as independent direct confirmation.",
        "- Refuse or say insufficient evidence when supplied evidence is missing.",
        "",
        f"User question: {question}",
        f"Deterministic response mode: {response.mode.value}",
        f"Deterministic output type: {response.output_type}",
        "",
        "Supplied evidence items follow. Do not use any other corpus material.",
    ]
    report_items = [
        item
        for item in evidence_items
        if item.source_scope == "reports"
    ]
    analysis_items = [
        item
        for item in evidence_items
        if item.source_scope == "analysis"
    ]
    lines.extend(["", "## Reports"])
    if not report_items:
        lines.append("(none selected)")
    else:
        by_cluster: dict[str, list[GroundedEvidenceItem]] = {}
        for item in report_items:
            cluster_id = item.variant_cluster_id or "unclustered"
            by_cluster.setdefault(cluster_id, []).append(item)
        for cluster_id, cluster_items in sorted(by_cluster.items()):
            lines.extend(["", f"### Variant cluster: {cluster_id}"])
            _append_prompt_role_groups(lines, cluster_items)

    lines.extend(["", "## Analysis", "", "### Analytical perspectives"])
    if not analysis_items:
        lines.append("(none selected)")
    else:
        _append_prompt_role_groups(lines, analysis_items)
    return "\n".join(lines)


def _append_prompt_role_groups(
    lines: list[str],
    evidence_items: list[GroundedEvidenceItem],
) -> None:
    for heading, role in (
        ("#### Direct evidence", "direct"),
        ("#### Source leads", "source_lead"),
    ):
        lines.extend(["", heading])
        role_items = [
            item
            for item in evidence_items
            if item.evidence_role == role
        ]
        if not role_items:
            lines.append("(none selected)")
            continue
        for item in role_items:
            lines.append(_evidence_item_json(item))


def _evidence_item_json(item: GroundedEvidenceItem) -> str:
    payload = {
        "passage_id": item.passage_id,
        "assertion_id": item.assertion_id,
        "claim_id": item.claim_id,
        "claim_text": item.claim_text,
        "citation": (
            f"[assertion:{item.assertion_id}; "
            f"claim:{item.claim_id}; passage:{item.passage_id}]"
        ),
        "citation_anchors": item.citation_anchors,
        "assertion_type": item.assertion_type,
        "confidence": item.confidence,
        "review_status": item.review_status,
        "evidence_role": item.evidence_role,
        "source_scope": item.source_scope,
        "variant_cluster_id": item.variant_cluster_id,
        "analysis_relation_kind": item.analysis_relation_kind,
        "source_work_id": item.source_work_id,
        "source_work_title": item.source_work_title,
        "source_family": item.source_family,
        "witness_id": item.witness_id,
        "cautions": item.cautions,
    }
    return json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def _cautions(
    assertion: Assertion,
    claim: Claim,
    passage: Passage,
    witness: Witness,
    source_work: SourceWork,
) -> dict[str, str]:
    cautions = {}
    seen_cautions: set[tuple[str, str]] = set()
    for label, metadata in [
        ("claim_qualifiers", claim.qualifiers),
        ("passage_metadata", passage.metadata),
        ("witness_metadata", witness.metadata),
        ("source_work_metadata", source_work.metadata),
    ]:
        caution_text = _caution_text(metadata, seen_cautions)
        if caution_text:
            cautions[label] = caution_text
    return cautions


def _caution_text(
    metadata: dict[str, object],
    seen_cautions: set[tuple[str, str]],
) -> str:
    caution_pairs = []
    for key, value in sorted(metadata.items()):
        if "caution" not in key.lower() or not value:
            continue
        pair = (key, str(value))
        if pair in seen_cautions:
            continue
        seen_cautions.add(pair)
        caution_pairs.append(f"{key}={value}")
    return "; ".join(caution_pairs)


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
