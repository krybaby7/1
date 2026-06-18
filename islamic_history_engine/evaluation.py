from __future__ import annotations

from typing import Any

from .agent import ResearchAgent
from .repository import Corpus


DEFAULT_OUT_OF_CORPUS_QUESTION = "What does this corpus say about the conquest of Andalusia?"


def build_smoke_report(
    corpus: Corpus,
    *,
    out_of_corpus_question: str = DEFAULT_OUT_OF_CORPUS_QUESTION,
) -> dict[str, Any]:
    assertions_have_passages = sum(
        1 for assertion in corpus.assertions.values() if assertion.passage_id in corpus.passages
    )
    assertions_have_claims = sum(
        1 for assertion in corpus.assertions.values() if assertion.claim_id in corpus.claims
    )
    agent = ResearchAgent.from_corpus(corpus)
    refusal = agent.answer(out_of_corpus_question)
    refuses = refusal.output_type == "insufficient_evidence"
    overall = (
        "pass"
        if assertions_have_passages == len(corpus.assertions)
        and assertions_have_claims == len(corpus.assertions)
        and refuses
        else "fail"
    )
    return {
        "overall": overall,
        "checks": {
            "assertions_have_passages": assertions_have_passages,
            "assertions_have_claims": assertions_have_claims,
            "refuses_out_of_corpus_question": refuses,
        },
    }
