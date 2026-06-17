from __future__ import annotations

from dataclasses import dataclass

from .models import Assertion, Claim, Hypothesis, Passage, ReviewStatus, SourceWork, VariantCluster, Witness
from .repository import Corpus


@dataclass(frozen=True)
class EvidenceRecord:
    assertion: Assertion
    claim: Claim
    passage: Passage
    witness: Witness
    source_work: SourceWork


class ResearchGraph:
    def __init__(self, corpus: Corpus):
        self.corpus = corpus
        self._assertions_by_claim: dict[str, list[Assertion]] = {}
        for assertion in corpus.assertions.values():
            self._assertions_by_claim.setdefault(assertion.claim_id, []).append(assertion)

    def evidence_for_claim(self, claim_id: str) -> list[EvidenceRecord]:
        records: list[EvidenceRecord] = []
        for assertion in self._assertions_by_claim.get(claim_id, []):
            claim = self.corpus.claims[assertion.claim_id]
            passage = self.corpus.passages[assertion.passage_id]
            witness = self.corpus.witnesses[passage.witness_id]
            source_work = self.corpus.source_works[witness.source_work_id]
            records.append(EvidenceRecord(assertion, claim, passage, witness, source_work))
        return records

    def claims_for_subject_predicate(self, subject_id: str, predicate: str) -> list[Claim]:
        return [
            claim
            for claim in self.corpus.claims.values()
            if subject_id in claim.subject_ids and claim.predicate == predicate
        ]

    def variant_cluster_for_predicate(self, subject_id: str, predicate: str) -> VariantCluster:
        claims = self.claims_for_subject_predicate(subject_id, predicate)
        return VariantCluster(
            id=f"variant:{subject_id}:{predicate}",
            question=f"Which claims use predicate '{predicate}' for {subject_id}?",
            claim_ids=[claim.id for claim in claims],
            notes="Generated from claims sharing subject and predicate.",
        )

    def hypothesize_motif_relationship(self, subject_id: str, motif_id: str) -> Hypothesis:
        matching_assertions: list[Assertion] = []
        for claim in self.corpus.claims.values():
            if subject_id in claim.subject_ids and motif_id in claim.object_ids:
                matching_assertions.extend(self._assertions_by_claim.get(claim.id, []))
        confidence = min(0.75, 0.25 + 0.15 * len(matching_assertions))
        return Hypothesis(
            id=f"hypothesis:{subject_id}:{motif_id}",
            text=f"Candidate relationship: {subject_id} may be associated with {motif_id} in the loaded source set.",
            evidence_assertion_ids=[assertion.id for assertion in matching_assertions],
            counter_evidence_assertion_ids=[],
            confidence=confidence,
            open_questions=[
                "Does the motif appear in earlier source families or only in later summaries?",
                "Are there counterexamples in sources not loaded in this prototype?",
            ],
            review_status=ReviewStatus.GENERATED,
        )
