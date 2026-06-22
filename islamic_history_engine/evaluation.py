from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .agent import ResearchAgent
from .repository import Corpus


DEFAULT_OUT_OF_CORPUS_QUESTION = "What does this corpus say about the conquest of Andalusia?"


@dataclass(frozen=True)
class BadrBenchmarkQuestion:
    id: str
    question: str
    expected_claim_ids: tuple[str, ...]
    expected_assertion_ids: tuple[str, ...]


def badr_benchmark_questions() -> list[BadrBenchmarkQuestion]:
    return [
        BadrBenchmarkQuestion(
            id="badr-count-variants",
            question="Compare the Muslim and Quraysh count variants at Badr.",
            expected_claim_ids=(
                "claim:badr-muslim-count-313",
                "claim:muslim-badr-enemy-count-1000",
                "claim:waqidi-badr-quraysh-count-900-1000",
            ),
            expected_assertion_ids=(
                "assertion:ibn-ishaq-count-313",
                "assertion:muslim-1763-enemy-count-1000",
                "assertion:waqidi-badr-quraysh-count-900-1000",
            ),
        ),
        BadrBenchmarkQuestion(
            id="badr-angels",
            question="What evidence mentions angels at Badr?",
            expected_claim_ids=(
                "claim:bukhari-angels-participated-at-badr",
                "claim:ibn-abi-shayba-badr-angelic-variants",
            ),
            expected_assertion_ids=(
                "assertion:bukhari-3992-angels-participated",
                "assertion:ibn-abi-shayba-badr-angelic-variants",
            ),
        ),
        BadrBenchmarkQuestion(
            id="badr-prisoners-ransom",
            question="How do sources frame prisoners and ransom after Badr?",
            expected_claim_ids=(
                "claim:quran-badr-prisoners-ransom-warning",
                "claim:muslim-badr-prisoner-ransom-debate",
                "claim:waqidi-badr-prisoner-ransom-choice",
                "claim:ibn-hisham-badr-prisoner-ransom-material",
                "claim:ibn-abi-shayba-badr-captive-policy-legal-anchor",
            ),
            expected_assertion_ids=(
                "assertion:quran-badr-prisoners-ransom-warning",
                "assertion:muslim-1763-prisoner-ransom-debate",
                "assertion:waqidi-badr-prisoner-ransom-choice",
                "assertion:ibn-hisham-badr-prisoner-ransom-material",
                "assertion:ibn-abi-shayba-badr-captive-policy-legal-anchor",
            ),
        ),
        BadrBenchmarkQuestion(
            id="badr-spoils-khums",
            question="How do sources frame Badr spoils, anfal, and the one-fifth share?",
            expected_claim_ids=(
                "claim:quran-anfal-spoils-assigned-to-allah-and-messenger",
                "claim:quran-badr-spoils-one-fifth",
                "claim:ibn-kathir-anfal-badr-spoils",
                "claim:tabari-tafsir-anfal-spoils-variants",
                "claim:waqidi-badr-spoils-distribution",
                "claim:ibn-abi-shayba-badr-legal-spoils-anchor",
            ),
            expected_assertion_ids=(
                "assertion:quran-8-1-spoils",
                "assertion:quran-8-41-khums",
                "assertion:ibn-kathir-anfal-badr-spoils",
                "assertion:tabari-tafsir-anfal-spoils-variants",
                "assertion:waqidi-badr-spoils-distribution",
                "assertion:ibn-abi-shayba-badr-legal-spoils-anchor",
            ),
        ),
        BadrBenchmarkQuestion(
            id="badr-caravan-cause",
            question="How should the Abu Sufyan caravan be weighed as a cause of Badr?",
            expected_claim_ids=(
                "claim:ibn-hisham-badr-caravan-cause",
                "claim:tabari-badr-trigger-amr-hadrami",
                "claim:watt-badr-caravan-commercial-stakes",
                "claim:crone-trade-explanation-critique-of-watt",
            ),
            expected_assertion_ids=(
                "assertion:ibn-hisham-badr-caravan-cause",
                "assertion:tabari-badr-trigger-amr-hadrami",
                "assertion:watt-badr-caravan-commercial-stakes",
                "assertion:crone-trade-explanation-critique-of-watt",
            ),
        ),
        BadrBenchmarkQuestion(
            id="badr-wells-scouting",
            question="What do sources say about battlefield wells and scouting at Badr?",
            expected_claim_ids=(
                "claim:ibn-hisham-badr-well-control-hubab",
                "claim:waqidi-badr-well-control-hubab",
                "claim:waqidi-badr-scouting-water-carriers",
            ),
            expected_assertion_ids=(
                "assertion:ibn-hisham-badr-well-control-hubab",
                "assertion:waqidi-badr-well-control-hubab",
                "assertion:waqidi-badr-scouting-water-carriers",
            ),
        ),
    ]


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
