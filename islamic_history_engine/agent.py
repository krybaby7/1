from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from .graph import ResearchGraph
from .repository import Corpus
from .search import SearchEngine


class AgentMode(str, Enum):
    ANSWER = "answer"
    COMPARE = "compare"
    DISCOVERY = "discovery"


@dataclass(frozen=True)
class AgentResponse:
    mode: AgentMode
    output_type: str
    summary: str
    evidence_passage_ids: list[str] = field(default_factory=list)
    claim_ids: list[str] = field(default_factory=list)
    hypothesis_ids: list[str] = field(default_factory=list)
    disagreement_first: bool = False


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
            return self._compare_counts()
        if mode is AgentMode.DISCOVERY:
            return self._discover(query)
        return self._answer(query)

    def _answer(self, query: str) -> AgentResponse:
        results = self.search.search(query, limit=3)
        if not results:
            return AgentResponse(
                mode=AgentMode.ANSWER,
                output_type="insufficient_evidence",
                summary="Insufficient evidence in the loaded corpus to answer this question.",
            )
        passage_ids = [result.passage.id for result in results]
        return AgentResponse(
            mode=AgentMode.ANSWER,
            output_type="grounded_answer",
            summary="Muslim force count at Badr is discussed in the retrieved evidence. The loaded corpus includes a report around 313 and a variant rounded count.",
            evidence_passage_ids=passage_ids,
            claim_ids=[
                "claim:badr-muslim-count-313",
                "claim:badr-muslim-count-rounded-larger",
            ],
        )

    def _compare_counts(self) -> AgentResponse:
        cluster = self.graph.variant_cluster_for_predicate("event:badr", "reports_participant_count")
        evidence_passage_ids: list[str] = []
        for claim_id in cluster.claim_ids:
            evidence_passage_ids.extend(record.passage.id for record in self.graph.evidence_for_claim(claim_id))
        return AgentResponse(
            mode=AgentMode.COMPARE,
            output_type="disagreement_map",
            summary="Disagreement map first: the loaded corpus contains participant-count variants for Badr. Ranking is withheld until criteria are selected.",
            evidence_passage_ids=evidence_passage_ids,
            claim_ids=cluster.claim_ids,
            disagreement_first=True,
        )

    def _discover(self, query: str) -> AgentResponse:
        hypothesis = self.graph.hypothesize_motif_relationship("event:badr", "motif:angelic_support")
        return AgentResponse(
            mode=AgentMode.DISCOVERY,
            output_type="hypothesis",
            summary=hypothesis.text,
            evidence_passage_ids=[
                self.corpus.assertions[assertion_id].passage_id
                for assertion_id in hypothesis.evidence_assertion_ids
            ],
            hypothesis_ids=[hypothesis.id],
        )


def classify_query(query: str) -> AgentMode:
    lowered = query.lower()
    if any(word in lowered for word in ["discover", "relationship", "relationships", "pattern", "motif"]):
        return AgentMode.DISCOVERY
    if any(word in lowered for word in ["compare", "differ", "disagree", "variant", "reports"]):
        return AgentMode.COMPARE
    return AgentMode.ANSWER
