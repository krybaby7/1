from __future__ import annotations

from .agent import AgentEvidenceRecord, AgentMode, AgentResponse
from .models import AssertionType, Claim, Passage, SourceScope
from .repository import Corpus

SUPPORT_ASSERTION_TYPES = {
    AssertionType.SUPPORTS,
    AssertionType.QUOTES,
    AssertionType.TRANSMITS,
    AssertionType.REPEATS,
}
COUNTER_ASSERTION_TYPES = {
    AssertionType.DENIES,
    AssertionType.QUALIFIES,
    AssertionType.OMITS,
}


def render_response(response: AgentResponse, corpus: Corpus) -> str:
    lines: list[str] = ["# Research Response", ""]
    lines.append(f"Mode: `{response.mode.value}`")
    lines.append(f"Output type: `{response.output_type}`")
    lines.append("")

    if response.output_type == "clarification_required":
        lines.extend(["## Clarification Required", "", response.summary, ""])
        for option in response.clarification_options:
            lines.append(f"- `{option.value}`")
        lines.append("")
        return "\n".join(lines)
    if response.output_type == "insufficient_evidence":
        lines.extend(["## Insufficient Evidence", "", response.summary, ""])
    elif response.output_type == "analysis_comparison":
        lines.extend(["## Analytical Perspectives", "", response.summary, ""])
        _append_claims(lines, response.claim_ids, corpus)
    elif response.output_type == "layered_comparison":
        lines.extend(["## Layered Comparison", "", response.summary, ""])
        _append_claims(lines, response.claim_ids, corpus)
    elif response.output_type == "disagreement_map":
        lines.extend(["## Report Variants", "", response.summary, ""])
        _append_claims(lines, response.claim_ids, corpus)
    elif response.mode is AgentMode.DISCOVERY:
        lines.extend(
            [
                "## Candidate Hypothesis",
                "",
                f"{response.summary} This is not a conclusion.",
                "",
            ]
        )
        _append_hypotheses(lines, response.hypothesis_ids)
        _append_claims(lines, response.claim_ids, corpus)
    else:
        lines.extend(["## Answer", "", response.summary, ""])

    lines.extend(["## Evidence", ""])
    if response.evidence_records:
        if response.output_type == "layered_comparison":
            lines.extend(["### Report Variants", ""])
            _append_evidence_records(
                lines,
                [
                    record
                    for record in response.evidence_records
                    if record.source_scope is SourceScope.REPORTS
                ],
                corpus,
            )
            lines.extend(["", "### Analytical Perspectives", ""])
            _append_evidence_records(
                lines,
                [
                    record
                    for record in response.evidence_records
                    if record.source_scope is SourceScope.ANALYSIS
                ],
                corpus,
            )
        else:
            _append_evidence_records(lines, response.evidence_records, corpus)
    elif not response.evidence_passage_ids:
        lines.append("No supporting passages were retrieved from the loaded corpus.")
    else:
        for passage_id in response.evidence_passage_ids:
            passage = _get_passage(corpus, passage_id)
            _append_passage(lines, passage, corpus)
    lines.append("")
    return "\n".join(lines)


def _append_claims(lines: list[str], claim_ids: list[str], corpus: Corpus) -> None:
    if not claim_ids:
        return
    lines.extend(["## Claims", ""])
    for claim_id in claim_ids:
        claim = _get_claim(corpus, claim_id)
        lines.append(f"- `{claim.id}`: {claim.text}")
    lines.append("")


def _append_hypotheses(lines: list[str], hypothesis_ids: list[str]) -> None:
    if not hypothesis_ids:
        return
    lines.extend(["## Hypotheses", ""])
    for hypothesis_id in hypothesis_ids:
        lines.append(f"- `{hypothesis_id}`")
    lines.append("")


def _append_evidence_records(
    lines: list[str],
    records: list[AgentEvidenceRecord],
    corpus: Corpus,
) -> None:
    support_records = [
        record for record in records if record.assertion_type in SUPPORT_ASSERTION_TYPES
    ]
    counter_records = [
        record for record in records if record.assertion_type in COUNTER_ASSERTION_TYPES
    ]
    other_records = [
        record
        for record in records
        if record.assertion_type not in SUPPORT_ASSERTION_TYPES
        and record.assertion_type not in COUNTER_ASSERTION_TYPES
    ]
    grouped_records = [
        ("### Supporting Evidence", support_records),
        ("### Counter-Evidence", counter_records),
        ("### Other Evidence", other_records),
    ]
    if counter_records or other_records:
        for heading, group in grouped_records:
            if group:
                lines.extend([heading, ""])
                for record in group:
                    _append_evidence_record(lines, record, corpus)
                lines.append("")
        return
    for record in records:
        _append_evidence_record(lines, record, corpus)


def _append_evidence_record(
    lines: list[str],
    record: AgentEvidenceRecord,
    corpus: Corpus,
) -> None:
    passage = _get_passage(corpus, record.passage_id)
    assertion_type = record.assertion_type.value
    review_status = record.review_status.value
    lines.append(
        f"- `{record.passage_id}`; assertion: `{record.assertion_id}`; "
        f"claim: `{record.claim_id}`; type: `{assertion_type}`; "
        f"confidence: {record.confidence:.2f}; review: `{review_status}`"
    )
    if record.analysis_relation_kind:
        lines[-1] += f"; relation: `{record.analysis_relation_kind}`"
    _append_passage(lines, passage, corpus)


def _append_passage(lines: list[str], passage: Passage, corpus: Corpus) -> None:
    witness = corpus.witnesses[passage.witness_id]
    source_work = corpus.source_works[witness.source_work_id]
    anchor_text = ", ".join(
        f"{key}: {value}" for key, value in sorted(passage.anchors.items())
    ) or "none"
    lines.append(
        f"  - Passage `{passage.id}` from `{source_work.id}` ({source_work.title}); anchors: {anchor_text}"
    )
    _append_passage_text(lines, passage.text)


def _append_passage_text(lines: list[str], text: str) -> None:
    lines.append("  - Text:")
    for text_line in text.splitlines() or [""]:
        lines.append(f"    {text_line}")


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
