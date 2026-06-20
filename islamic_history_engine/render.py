from __future__ import annotations

from .agent import AgentMode, AgentResponse
from .models import Claim, Passage
from .repository import Corpus


def render_response(response: AgentResponse, corpus: Corpus) -> str:
    lines: list[str] = ["# Research Response", ""]
    lines.append(f"Mode: `{response.mode.value}`")
    lines.append(f"Output type: `{response.output_type}`")
    lines.append("")

    if response.output_type == "insufficient_evidence":
        lines.extend(["## Insufficient Evidence", "", response.summary, ""])
    elif response.mode is AgentMode.COMPARE:
        lines.extend(["## Disagreement First", "", response.summary, ""])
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
    if not response.evidence_passage_ids:
        lines.append("No supporting passages were retrieved from the loaded corpus.")
    for passage_id in response.evidence_passage_ids:
        passage = _get_passage(corpus, passage_id)
        witness = corpus.witnesses[passage.witness_id]
        source_work = corpus.source_works[witness.source_work_id]
        anchor_text = ", ".join(
            f"{key}: {value}" for key, value in sorted(passage.anchors.items())
        ) or "none"
        lines.append(
            f"- `{passage.id}` from `{source_work.id}` ({source_work.title}); anchors: {anchor_text}"
        )
        _append_passage_text(lines, passage.text)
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
