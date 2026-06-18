from __future__ import annotations

from .agent import AgentMode, AgentResponse
from .repository import Corpus


def render_response(response: AgentResponse, corpus: Corpus) -> str:
    lines: list[str] = ["# Research Response", ""]
    lines.append(f"Mode: `{response.mode.value}`")
    lines.append(f"Output type: `{response.output_type}`")
    lines.append("")

    if response.mode is AgentMode.COMPARE:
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
        passage = corpus.passages[passage_id]
        witness = corpus.witnesses[passage.witness_id]
        source_work = corpus.source_works[witness.source_work_id]
        anchor_text = ", ".join(
            f"{key}: {value}" for key, value in sorted(passage.anchors.items())
        )
        lines.append(
            f"- `{passage.id}` from `{source_work.id}` ({source_work.title}); anchors: {anchor_text}"
        )
        lines.append(f"  - {passage.text}")
    lines.append("")
    return "\n".join(lines)


def _append_claims(lines: list[str], claim_ids: list[str], corpus: Corpus) -> None:
    if not claim_ids:
        return
    lines.extend(["## Claims", ""])
    for claim_id in sorted(claim_ids):
        claim = corpus.claims[claim_id]
        lines.append(f"- `{claim.id}`: {claim.text}")
    lines.append("")


def _append_hypotheses(lines: list[str], hypothesis_ids: list[str]) -> None:
    if not hypothesis_ids:
        return
    lines.extend(["## Hypotheses", ""])
    for hypothesis_id in sorted(hypothesis_ids):
        lines.append(f"- `{hypothesis_id}`")
    lines.append("")
