from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum

from .graph import SUPPORT_ASSERTION_TYPES, ResearchGraph
from .models import Assertion, AssertionType, Claim, ReviewStatus
from .repository import Corpus
from .search import SearchEngine, SearchResult


TOKEN_RE = re.compile(r"[\w']+", re.UNICODE)

ANSWER_CONTEXT_TOKENS = {
    "a",
    "about",
    "account",
    "an",
    "and",
    "are",
    "around",
    "at",
    "be",
    "been",
    "being",
    "corpus",
    "do",
    "does",
    "did",
    "different",
    "evidence",
    "for",
    "how",
    "in",
    "is",
    "mention",
    "mentioned",
    "mentions",
    "of",
    "on",
    "report",
    "reported",
    "reports",
    "say",
    "source",
    "the",
    "this",
    "to",
    "was",
    "were",
    "what",
}
COMPARE_TOKENS = {
    "compare",
    "comparison",
    "conflict",
    "different",
    "difference",
    "differ",
    "disagree",
    "disagreement",
    "variation",
    "variant",
    "vary",
}
GENERIC_METRIC_TOKENS = {"count", "number", "size", "many"}
PARTICIPANT_COUNT_SIGNAL_TOKENS = {
    "count",
    "number",
    "size",
}
PARTICIPANT_SIDE_TOKENS = {
    "army",
    "enemy",
    "force",
    "meccan",
    "muslim",
    "opposing",
    "participant",
    "pagan",
    "quraysh",
    "qurayshi",
    "troop",
}
OPPOSING_SIDE_TOKENS = {"enemy", "meccan", "opposing", "pagan", "quraysh", "qurayshi"}
DISCOVERY_COMMAND_TOKENS = {"discover"}
DISCOVERY_CONTEXT_TOKENS = {"motif", "pattern", "relationship"}
ANGELIC_SUBJECT_TOKENS = {"angel", "angelic"}
ANGELIC_SUPPORT_CONTEXT_TOKENS = {"motif", "support"}


class AgentMode(str, Enum):
    ANSWER = "answer"
    COMPARE = "compare"
    DISCOVERY = "discovery"


@dataclass(frozen=True)
class AgentEvidenceRecord:
    assertion_id: str
    claim_id: str
    passage_id: str
    assertion_type: AssertionType
    confidence: float
    review_status: ReviewStatus


@dataclass(frozen=True)
class AgentResponse:
    mode: AgentMode
    output_type: str
    summary: str
    evidence_passage_ids: list[str] = field(default_factory=list)
    claim_ids: list[str] = field(default_factory=list)
    hypothesis_ids: list[str] = field(default_factory=list)
    disagreement_first: bool = False
    evidence_records: list[AgentEvidenceRecord] = field(default_factory=list)


class ResearchAgent:
    def __init__(self, corpus: Corpus, search: SearchEngine, graph: ResearchGraph):
        self.corpus = corpus
        self.search = search
        self.graph = graph

    @classmethod
    def from_corpus(cls, corpus: Corpus) -> "ResearchAgent":
        return cls(corpus=corpus, search=SearchEngine(corpus), graph=ResearchGraph(corpus))

    def answer(self, query: str) -> AgentResponse:
        mode = classify_query(query)
        if mode is AgentMode.COMPARE:
            return self._compare_counts(query)
        if mode is AgentMode.DISCOVERY:
            return self._discover(query)
        return self._answer(query)

    def _answer(self, query: str) -> AgentResponse:
        structured_count_claim_ids = self._structured_badr_count_claim_ids(query)
        if structured_count_claim_ids is not None:
            evidence_records = self._support_evidence_records_for_claims(structured_count_claim_ids)
            claim_ids = _claim_ids_from_evidence_records(evidence_records)
            if not claim_ids:
                return AgentResponse(
                    mode=AgentMode.ANSWER,
                    output_type="insufficient_evidence",
                    summary="Insufficient evidence in the loaded corpus to answer this question.",
                )
            return AgentResponse(
                mode=AgentMode.ANSWER,
                output_type="grounded_answer",
                summary=_summary_for_claims(claim_ids, self.corpus),
                evidence_passage_ids=_passage_ids_from_evidence_records(evidence_records),
                claim_ids=claim_ids,
                evidence_records=evidence_records,
            )
        results = self.search.search(query, limit=3)
        results = _focus_results_on_query_terms(query, results)
        if not results:
            return AgentResponse(
                mode=AgentMode.ANSWER,
                output_type="insufficient_evidence",
                summary="Insufficient evidence in the loaded corpus to answer this question.",
            )
        passage_ids = [result.passage.id for result in results]
        claim_ids = _focus_claims_on_query_terms(query, self._claim_ids_for_passages(passage_ids), self.corpus)
        if not claim_ids:
            return AgentResponse(
                mode=AgentMode.ANSWER,
                output_type="insufficient_evidence",
                summary="Insufficient evidence in the loaded corpus to answer this question.",
            )
        evidence_records = self._support_evidence_records_for_claims(claim_ids)
        claim_ids = _claim_ids_from_evidence_records(evidence_records)
        return AgentResponse(
            mode=AgentMode.ANSWER,
            output_type="grounded_answer",
            summary=_summary_for_claims(claim_ids, self.corpus),
            evidence_passage_ids=_passage_ids_from_evidence_records(evidence_records),
            claim_ids=claim_ids,
            evidence_records=evidence_records,
        )

    def _claim_ids_for_passages(self, passage_ids: list[str]) -> list[str]:
        passage_id_set = set(passage_ids)
        return sorted(
            {
                assertion.claim_id
                for assertion in self.corpus.assertions.values()
                if assertion.passage_id in passage_id_set
                and assertion.assertion_type in SUPPORT_ASSERTION_TYPES
            }
        )

    def _support_evidence_records_for_claims(self, claim_ids: list[str]) -> list[AgentEvidenceRecord]:
        records = [
            _agent_evidence_record(record.assertion)
            for claim_id in claim_ids
            for record in self.graph.evidence_for_claim(claim_id)
            if record.assertion.assertion_type in SUPPORT_ASSERTION_TYPES
        ]
        return sorted(records, key=lambda record: record.assertion_id)

    def _evidence_records_for_assertion_ids(self, assertion_ids: list[str]) -> list[AgentEvidenceRecord]:
        return sorted(
            (
                _agent_evidence_record(self.corpus.assertions[assertion_id])
                for assertion_id in assertion_ids
            ),
            key=lambda record: record.assertion_id,
        )

    def _support_backed_claim_ids(self, claim_ids: list[str]) -> list[str]:
        return sorted(
            {
                record.claim_id
                for record in self._support_evidence_records_for_claims(claim_ids)
            }
        )

    def _structured_badr_count_claim_ids(self, query: str) -> list[str] | None:
        side = _badr_participant_count_side(query)
        if side is not None:
            claims = self.graph.claims_for_subject_predicate(
                "event:badr",
                "reports_participant_count",
                qualifiers={"side": side},
            )
            return [claim.id for claim in claims]
        if _is_badr_count_query(query):
            claims = self.graph.claims_for_subject_predicate(
                "event:badr",
                "reports_participant_count",
            )
            return [claim.id for claim in claims]
        return None

    def _compare_counts(self, query: str) -> AgentResponse:
        if not _is_badr_count_query(query):
            return AgentResponse(
                mode=AgentMode.COMPARE,
                output_type="insufficient_evidence",
                summary=(
                    "Insufficient evidence in the loaded corpus to compare this "
                    "query; only Badr participant-count comparison evidence is available."
                ),
            )
        side = _badr_participant_count_side(query) or "muslim"
        cluster = self.graph.variant_cluster_for_predicate(
            "event:badr",
            "reports_participant_count",
            qualifiers={"side": side},
        )
        claim_ids = self._support_backed_claim_ids(cluster.claim_ids)
        if len(claim_ids) < 2:
            return AgentResponse(
                mode=AgentMode.COMPARE,
                output_type="insufficient_evidence",
                summary="Insufficient evidence to map participant-count disagreement for Badr.",
            )
        evidence_records = self._support_evidence_records_for_claims(claim_ids)
        return AgentResponse(
            mode=AgentMode.COMPARE,
            output_type="disagreement_map",
            summary="Disagreement map first: the loaded corpus contains participant-count variants for Badr. Ranking is withheld until criteria are selected.",
            evidence_passage_ids=_passage_ids_from_evidence_records(evidence_records),
            claim_ids=_claim_ids_from_evidence_records(evidence_records),
            disagreement_first=True,
            evidence_records=evidence_records,
        )

    def _discover(self, query: str) -> AgentResponse:
        if not _is_badr_angelic_support_query(query):
            return AgentResponse(
                mode=AgentMode.DISCOVERY,
                output_type="insufficient_evidence",
                summary=(
                    "Insufficient evidence in the loaded corpus for this discovery "
                    "query; only Badr angelic-support motif evidence is available."
                ),
            )
        hypothesis = self.graph.hypothesize_motif_relationship("event:badr", "motif:angelic_support")
        if not hypothesis.evidence_assertion_ids and not hypothesis.counter_evidence_assertion_ids:
            return AgentResponse(
                mode=AgentMode.DISCOVERY,
                output_type="insufficient_evidence",
                summary="Insufficient evidence for a Badr angelic-support motif hypothesis.",
            )
        evidence_records = self._evidence_records_for_assertion_ids(
            hypothesis.evidence_assertion_ids + hypothesis.counter_evidence_assertion_ids
        )
        return AgentResponse(
            mode=AgentMode.DISCOVERY,
            output_type="hypothesis",
            summary=hypothesis.text,
            evidence_passage_ids=_passage_ids_from_evidence_records(evidence_records),
            claim_ids=_claim_ids_from_evidence_records(evidence_records),
            hypothesis_ids=[hypothesis.id],
            evidence_records=evidence_records,
        )


def classify_query(query: str) -> AgentMode:
    if _has_discovery_intent(query):
        return AgentMode.DISCOVERY
    if _is_badr_angelic_support_query(query) and _has_direct_evidence_intent(query):
        return AgentMode.ANSWER
    if _has_compare_intent(query) or _has_participant_count_comparison_phrase(query):
        return AgentMode.COMPARE
    return AgentMode.ANSWER


def _focus_results_on_query_terms(query: str, results: list[SearchResult]) -> list[SearchResult]:
    specific_terms = _specific_query_terms(query)
    if not specific_terms:
        return results
    focused = [result for result in results if specific_terms & set(result.matched_terms)]
    return focused or results


def _focus_claims_on_query_terms(query: str, claim_ids: list[str], corpus: Corpus) -> list[str]:
    structured_claim_ids = _badr_muslim_participant_count_claim_ids(query, claim_ids, corpus)
    if structured_claim_ids is not None:
        return structured_claim_ids
    if _is_badr_well_count_query(query):
        return [
            claim_id
            for claim_id in claim_ids
            if corpus.claims[claim_id].predicate == "reports_well_count"
        ]
    specific_terms = _specific_query_terms(query)
    if not specific_terms:
        return claim_ids
    if _is_ambiguous_metric_query(specific_terms):
        return []
    required_topic_terms = specific_terms - GENERIC_METRIC_TOKENS
    if required_topic_terms:
        return [
            claim_id
            for claim_id in claim_ids
            if required_topic_terms <= _claim_terms(corpus.claims[claim_id])
        ]
    return [
        claim_id
        for claim_id in claim_ids
        if specific_terms & _claim_terms(corpus.claims[claim_id])
    ]


def _is_ambiguous_metric_query(specific_terms: set[str]) -> bool:
    if not specific_terms & GENERIC_METRIC_TOKENS:
        return False
    topic_terms = specific_terms - GENERIC_METRIC_TOKENS - {"badr"}
    return not topic_terms


def _summary_for_claims(claim_ids: list[str], corpus: Corpus) -> str:
    claim_texts = [corpus.claims[claim_id].text.strip().rstrip(".") for claim_id in claim_ids]
    return f"Retrieved evidence supports: {'; '.join(claim_texts)}."


def _agent_evidence_record(assertion: Assertion) -> AgentEvidenceRecord:
    return AgentEvidenceRecord(
        assertion_id=assertion.id,
        claim_id=assertion.claim_id,
        passage_id=assertion.passage_id,
        assertion_type=assertion.assertion_type,
        confidence=assertion.confidence,
        review_status=assertion.review_status,
    )


def _passage_ids_from_evidence_records(records: list[AgentEvidenceRecord]) -> list[str]:
    return sorted({record.passage_id for record in records})


def _claim_ids_from_evidence_records(records: list[AgentEvidenceRecord]) -> list[str]:
    return sorted({record.claim_id for record in records})


def _badr_muslim_participant_count_claim_ids(
    query: str,
    claim_ids: list[str],
    corpus: Corpus,
) -> list[str] | None:
    if not _is_badr_muslim_participant_count_query(query):
        return None
    return sorted(
        claim_id
        for claim_id in claim_ids
        if _is_badr_muslim_participant_count_claim(corpus.claims[claim_id])
    )


def _is_badr_muslim_participant_count_query(query: str) -> bool:
    tokens = set(_tokens(query))
    has_count_signal = bool(tokens & PARTICIPANT_COUNT_SIGNAL_TOKENS) or _has_token_phrase(
        query, ["how", "many"]
    )
    return (
        "badr" in tokens
        and "muslim" in tokens
        and has_count_signal
    )


def _is_badr_muslim_participant_count_claim(claim: Claim) -> bool:
    return (
        "event:badr" in claim.subject_ids
        and claim.predicate == "reports_participant_count"
        and str(claim.qualifiers.get("side", "")).lower() == "muslim"
    )


def _is_badr_well_count_query(query: str) -> bool:
    tokens = set(_tokens(query))
    has_count_signal = bool(tokens & PARTICIPANT_COUNT_SIGNAL_TOKENS) or _has_token_phrase(
        query, ["how", "many"]
    )
    return "badr" in tokens and "well" in tokens and has_count_signal


def _specific_query_terms(query: str) -> set[str]:
    return set(_tokens(query)) - ANSWER_CONTEXT_TOKENS


def _claim_terms(claim: Claim) -> set[str]:
    return set(
        token
        for value in [
            getattr(claim, "id"),
            getattr(claim, "text"),
            getattr(claim, "predicate"),
            *getattr(claim, "subject_ids"),
            *getattr(claim, "object_ids"),
            *(str(value) for value in getattr(claim, "qualifiers").values()),
        ]
        for token in _claim_field_tokens(value)
    )


def _claim_field_tokens(value: str) -> list[str]:
    return _tokens(value.replace(":", " ").replace("_", " "))


def _has_compare_intent(query: str) -> bool:
    return bool(set(_tokens(query)) & COMPARE_TOKENS)


def _has_direct_evidence_intent(query: str) -> bool:
    tokens = set(_tokens(query))
    if "compare" in tokens:
        return False
    has_question = bool(tokens & {"what", "which"})
    has_source_term = bool(tokens & {"account", "report", "source"})
    has_evidence_action = bool(tokens & {"mention", "say"})
    return has_question and has_source_term and has_evidence_action


def _has_participant_count_comparison_phrase(query: str) -> bool:
    lowered = query.lower()
    comparison_phrases = [
        "count comparison",
        "count disagreement",
        "count variation",
        "count variant",
        "different counts",
        "differing counts",
        "participant count comparison",
        "participant count disagreement",
        "participant count variation",
        "participant count variant",
        "variant counts",
    ]
    return _is_badr_count_query(query) and any(phrase in lowered for phrase in comparison_phrases)


def _has_discovery_intent(query: str) -> bool:
    tokens = set(_tokens(query))
    if tokens & DISCOVERY_COMMAND_TOKENS:
        return True
    if tokens & DISCOVERY_CONTEXT_TOKENS and _is_badr_angelic_support_query(query):
        return True
    return False


def _is_badr_count_query(query: str) -> bool:
    tokens = set(_tokens(query))
    has_count_signal = bool(tokens & PARTICIPANT_COUNT_SIGNAL_TOKENS) or _has_token_phrase(
        query, ["how", "many"]
    )
    has_participant_side = bool(tokens & PARTICIPANT_SIDE_TOKENS)
    return "badr" in tokens and has_count_signal and has_participant_side


def _badr_participant_count_side(query: str) -> str | None:
    tokens = set(_tokens(query))
    has_count_signal = bool(tokens & PARTICIPANT_COUNT_SIGNAL_TOKENS) or _has_token_phrase(
        query, ["how", "many"]
    )
    if "badr" not in tokens or not has_count_signal:
        return None
    if _has_token_phrase(query, ["non", "muslim"]):
        return "opposing_force"
    if "muslim" in tokens:
        return "muslim"
    if tokens & OPPOSING_SIDE_TOKENS:
        return "opposing_force"
    return None


def _is_badr_angelic_support_query(query: str) -> bool:
    tokens = set(_tokens(query))
    has_badr = "badr" in tokens
    has_angelic = bool(tokens & ANGELIC_SUBJECT_TOKENS)
    has_support_context = bool(tokens & ANGELIC_SUPPORT_CONTEXT_TOKENS)
    return has_badr and has_angelic and has_support_context


def _tokens(text: str) -> list[str]:
    return [_normalize_token(token.lower()) for token in TOKEN_RE.findall(text)]


def _has_token_phrase(text: str, phrase: list[str]) -> bool:
    tokens = _tokens(text)
    phrase_length = len(phrase)
    return any(
        tokens[index : index + phrase_length] == phrase
        for index in range(len(tokens) - phrase_length + 1)
    )


def _normalize_token(token: str) -> str:
    if len(token) > 4 and token.endswith("ies"):
        return f"{token[:-3]}y"
    if len(token) > 3 and token.endswith("s"):
        return token[:-1]
    return token
