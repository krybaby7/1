from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum

from .graph import SUPPORT_ASSERTION_TYPES, ResearchGraph
from .models import Assertion, AssertionType, EntityType, ReviewStatus, SourceScope
from .repository import Corpus
from .retrieval import EvidencePackage, RetrievalEvidenceRecord, RetrievalOrchestrator
from .search import SearchEngine


TOKEN_RE = re.compile(r"[\w']+", re.UNICODE)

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
DISCOVERY_COMMAND_TOKENS = {"discover"}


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
    evidence_role: str = "direct"
    source_scope: SourceScope = SourceScope.REPORTS
    variant_cluster_id: str = ""
    citation_anchors: dict[str, str] = field(default_factory=dict)
    analysis_relation_kind: str = ""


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
    source_scope: SourceScope | None = None
    clarification_options: list[SourceScope] = field(default_factory=list)


class ResearchAgent:
    def __init__(
        self,
        corpus: Corpus,
        search: SearchEngine,
        graph: ResearchGraph,
        orchestrator: RetrievalOrchestrator | None = None,
    ):
        self.corpus = corpus
        self.search = search
        self.graph = graph
        self.orchestrator = orchestrator or RetrievalOrchestrator(
            corpus=corpus,
            search=search,
            graph=graph,
        )

    @classmethod
    def from_corpus(cls, corpus: Corpus) -> "ResearchAgent":
        search = SearchEngine(corpus)
        graph = ResearchGraph(corpus)
        return cls(
            corpus=corpus,
            search=search,
            graph=graph,
            orchestrator=RetrievalOrchestrator.from_corpus(corpus),
        )

    def answer(
        self,
        query: str,
        source_scope: SourceScope | None = None,
    ) -> AgentResponse:
        mode = classify_query(query)
        if mode is AgentMode.COMPARE:
            package = self.orchestrator.retrieve(query, source_scope=source_scope)
            if package.plan.clarification_required:
                return AgentResponse(
                    mode=AgentMode.COMPARE,
                    output_type="clarification_required",
                    summary="Choose which source layer to compare.",
                    clarification_options=[
                        SourceScope.REPORTS,
                        SourceScope.ANALYSIS,
                        SourceScope.BOTH,
                    ],
                )
            return self._compare_package(package)
        if mode is AgentMode.DISCOVERY:
            return self._discover(query)
        return self._answer(query, source_scope=source_scope)

    def _answer(
        self,
        query: str,
        source_scope: SourceScope | None = None,
    ) -> AgentResponse:
        package = self.orchestrator.retrieve(query, source_scope=source_scope)
        if not package.has_evidence:
            return _insufficient_response(AgentMode.ANSWER)
        evidence_records = _agent_evidence_records_from_package(package)
        claim_ids = _claim_ids_from_evidence_records(evidence_records)
        return AgentResponse(
            mode=AgentMode.ANSWER,
            output_type="grounded_answer",
            summary=_summary_for_package(package, self.corpus),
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

    def _compare_package(self, package: EvidencePackage) -> AgentResponse:
        evidence_records = _agent_evidence_records_from_package(package)
        claim_ids = _claim_ids_from_evidence_records(evidence_records)
        report_records = [
            record
            for record in evidence_records
            if record.source_scope is SourceScope.REPORTS
        ]
        analysis_records = [
            record
            for record in evidence_records
            if record.source_scope is SourceScope.ANALYSIS
        ]
        scope = package.plan.source_scope or SourceScope.REPORTS
        if scope is SourceScope.REPORTS and not package.variant_cluster_ids:
            return _insufficient_response(
                AgentMode.COMPARE,
                "Insufficient evidence in the loaded corpus to map a disagreement for this question.",
            )
        if scope is SourceScope.ANALYSIS and not analysis_records:
            return _insufficient_response(
                AgentMode.COMPARE,
                "Insufficient evidence in the loaded corpus to compare analytical perspectives for this question.",
            )
        if scope is SourceScope.BOTH and (
            not package.variant_cluster_ids
            or not report_records
            or not analysis_records
        ):
            return _insufficient_response(
                AgentMode.COMPARE,
                "Insufficient evidence in the loaded corpus to support both report and analysis layers.",
            )
        if scope is SourceScope.ANALYSIS:
            output_type = "analysis_comparison"
            summary = (
                f"Selected {len(analysis_records)} analytical perspective(s) from the "
                "loaded corpus. Explicit challenges or qualifications are labeled only "
                "when structured relation metadata is present."
            )
        elif scope is SourceScope.BOTH:
            output_type = "layered_comparison"
            summary = (
                "Layered comparison: factual report variants and modern analytical "
                "perspectives are presented separately."
            )
        else:
            output_type = "disagreement_map"
            summary = (
                "Report variants first: the loaded corpus contains selected factual "
                f"variants across {len(package.variant_cluster_ids)} cluster(s). "
                "Ranking is withheld until criteria are selected."
            )
        return AgentResponse(
            mode=AgentMode.COMPARE,
            output_type=output_type,
            summary=summary,
            evidence_passage_ids=_passage_ids_from_evidence_records(evidence_records),
            claim_ids=claim_ids,
            disagreement_first=output_type == "disagreement_map",
            evidence_records=evidence_records,
            source_scope=scope,
        )

    def _discover(self, query: str) -> AgentResponse:
        plan = self.orchestrator.planner.plan(query)
        if plan.count_query or not _has_relationship_discovery_terms(plan.terms):
            return _insufficient_response(AgentMode.DISCOVERY)
        event_entity_ids = [
            entity_id
            for entity_id in plan.target_entity_ids
            if self.corpus.entities[entity_id].entity_type is EntityType.EVENT
        ]
        motif_entity_ids = [
            entity_id
            for entity_id in plan.target_entity_ids
            if self.corpus.entities[entity_id].entity_type is EntityType.MOTIF
        ]
        hypotheses = [
            self.graph.hypothesize_motif_relationship(event_entity_id, motif_entity_id)
            for event_entity_id in event_entity_ids
            for motif_entity_id in motif_entity_ids
        ]
        hypothesis = next(
            (
                item
                for item in hypotheses
                if item.evidence_assertion_ids or item.counter_evidence_assertion_ids
            ),
            None,
        )
        if hypothesis is None:
            return _insufficient_response(AgentMode.DISCOVERY)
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
    if _has_direct_evidence_intent(query):
        return AgentMode.ANSWER
    if _has_compare_intent(query) or _has_participant_count_comparison_phrase(query):
        return AgentMode.COMPARE
    return AgentMode.ANSWER


def _insufficient_response(
    mode: AgentMode,
    summary: str = "Insufficient evidence in the loaded corpus to answer this question.",
) -> AgentResponse:
    return AgentResponse(
        mode=mode,
        output_type="insufficient_evidence",
        summary=summary,
    )


def _agent_evidence_records_from_package(package: EvidencePackage) -> list[AgentEvidenceRecord]:
    return [
        _agent_evidence_record_from_retrieval(record)
        for record in package.evidence_records
    ]


def _agent_evidence_record_from_retrieval(record: RetrievalEvidenceRecord) -> AgentEvidenceRecord:
    return AgentEvidenceRecord(
        assertion_id=record.assertion_id,
        claim_id=record.claim_id,
        passage_id=record.passage_id,
        assertion_type=record.assertion_type,
        confidence=record.confidence,
        review_status=record.review_status,
        evidence_role=record.evidence_role,
        source_scope=record.source_scope,
        variant_cluster_id=record.variant_cluster_id,
        citation_anchors=dict(record.citation_anchors),
        analysis_relation_kind=record.analysis_relation_kind,
    )


def _summary_for_package(package: EvidencePackage, corpus: Corpus) -> str:
    claim_ids = package.claim_ids
    if not claim_ids:
        return "Insufficient evidence in the loaded corpus to answer this question."
    if package.plan.source_boundary and package.source_lead_records and not package.direct_records:
        return (
            "Retrieved source-boundary evidence and source leads; these records should not be "
            "treated as independent direct event evidence unless direct source text is ingested."
        )
    return _summary_for_claims(claim_ids, corpus)


def _has_relationship_discovery_terms(terms: tuple[str, ...]) -> bool:
    return bool(set(terms) & {"connect", "connection", "motif", "pattern", "relationship", "theme"})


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


def _has_compare_intent(query: str) -> bool:
    return bool(set(_tokens(query)) & COMPARE_TOKENS)


def _has_direct_evidence_intent(query: str) -> bool:
    tokens = set(_tokens(query))
    if "compare" in tokens:
        return False
    has_question = bool(tokens & {"what", "which"})
    has_evidence_term = bool(tokens & {"account", "evidence", "report", "source"})
    has_evidence_action = bool(tokens & {"mention", "mentioned", "mentions", "report", "say"})
    return has_question and (has_evidence_term or has_evidence_action)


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
    return any(phrase in lowered for phrase in comparison_phrases)


def _has_discovery_intent(query: str) -> bool:
    tokens = set(_tokens(query))
    if tokens & DISCOVERY_COMMAND_TOKENS:
        return True
    return False


def _tokens(text: str) -> list[str]:
    return [_normalize_token(token.lower()) for token in TOKEN_RE.findall(text)]


def _normalize_token(token: str) -> str:
    if len(token) > 4 and token.endswith("ies"):
        return f"{token[:-3]}y"
    if len(token) > 3 and token.endswith("s"):
        return token[:-1]
    return token
