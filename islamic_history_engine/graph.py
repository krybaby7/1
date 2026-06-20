from __future__ import annotations

from dataclasses import dataclass

from .models import (
    Assertion,
    AssertionType,
    Claim,
    Hypothesis,
    Passage,
    ReviewStatus,
    SourceWork,
    VariantCluster,
    Witness,
)
from .repository import Corpus


SUPPORT_ASSERTION_TYPES = {
    AssertionType.SUPPORTS,
    AssertionType.QUOTES,
    AssertionType.TRANSMITS,
    AssertionType.REPEATS,
}
COUNTER_ASSERTION_TYPES = {
    AssertionType.DENIES,
    AssertionType.OMITS,
}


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
        for assertion in sorted(
            self._assertions_by_claim.get(claim_id, []),
            key=lambda item: item.id,
        ):
            claim = self.corpus.claims[assertion.claim_id]
            passage = self.corpus.passages[assertion.passage_id]
            witness = self.corpus.witnesses[passage.witness_id]
            source_work = self.corpus.source_works[witness.source_work_id]
            records.append(EvidenceRecord(assertion, claim, passage, witness, source_work))
        return records

    def claims_for_subject_predicate(
        self,
        subject_id: str,
        predicate: str,
        qualifiers: dict[str, str] | None = None,
    ) -> list[Claim]:
        qualifier_filter = qualifiers or {}
        return sorted(
            [
                claim
                for claim in self.corpus.claims.values()
                if subject_id in claim.subject_ids and claim.predicate == predicate
                and all(claim.qualifiers.get(key) == value for key, value in qualifier_filter.items())
            ],
            key=lambda claim: claim.id,
        )

    def variant_cluster_for_predicate(
        self,
        subject_id: str,
        predicate: str,
        qualifiers: dict[str, str] | None = None,
    ) -> VariantCluster:
        qualifier_filter = qualifiers or {}
        claims = self.claims_for_subject_predicate(subject_id, predicate, qualifier_filter)
        qualifier_suffix = "".join(f":{key}={value}" for key, value in sorted(qualifier_filter.items()))
        return VariantCluster(
            id=f"variant:{subject_id}:{predicate}{qualifier_suffix}",
            question=f"Which claims use predicate '{predicate}' for {subject_id}?",
            claim_ids=[claim.id for claim in claims],
            notes="Generated from claims sharing subject and predicate.",
        )

    def claims_touching_entity(self, entity_id: str) -> list[Claim]:
        return sorted(
            [
                claim
                for claim in self.corpus.claims.values()
                if entity_id in claim.subject_ids or entity_id in claim.object_ids
            ],
            key=lambda claim: claim.id,
        )

    def claim_entity_reference_ids(self) -> list[str]:
        entity_ids: set[str] = set()
        for claim in self.corpus.claims.values():
            entity_ids.update(claim.subject_ids)
            entity_ids.update(claim.object_ids)
        return sorted(entity_ids)

    def unmodeled_entity_reference_ids(self) -> list[str]:
        return sorted(set(self.claim_entity_reference_ids()) - set(self.corpus.entities))

    def evidence_touching_entity(self, entity_id: str) -> list[EvidenceRecord]:
        records: list[EvidenceRecord] = []
        for claim in self.claims_touching_entity(entity_id):
            records.extend(self.evidence_for_claim(claim.id))
        return sorted(records, key=lambda record: record.assertion.id)

    def source_layers_touching_entity(self, entity_id: str) -> list[str]:
        layers = {
            claim.qualifiers.get("source_layer", "unknown")
            for claim in self.claims_touching_entity(entity_id)
        }
        return sorted(layers)

    def hypothesize_motif_relationship(self, subject_id: str, motif_id: str) -> Hypothesis:
        evidence_assertion_ids: list[str] = []
        counter_evidence_assertion_ids: list[str] = []
        for claim in self.corpus.claims.values():
            if subject_id in claim.subject_ids and motif_id in claim.object_ids:
                for assertion in self._assertions_by_claim.get(claim.id, []):
                    if assertion.assertion_type in SUPPORT_ASSERTION_TYPES:
                        evidence_assertion_ids.append(assertion.id)
                    elif assertion.assertion_type in COUNTER_ASSERTION_TYPES:
                        counter_evidence_assertion_ids.append(assertion.id)
        evidence_assertion_ids = sorted(evidence_assertion_ids)
        counter_evidence_assertion_ids = sorted(counter_evidence_assertion_ids)
        confidence = min(0.75, 0.25 + 0.15 * len(evidence_assertion_ids))
        text = f"Candidate relationship: {subject_id} may be associated with {motif_id} in the loaded source set."
        if not evidence_assertion_ids:
            confidence = 0.0
            text = (
                f"No supporting evidence: no candidate relationship between {subject_id} "
                f"and {motif_id} in the loaded source set."
            )
        return Hypothesis(
            id=f"hypothesis:{subject_id}:{motif_id}",
            text=text,
            evidence_assertion_ids=evidence_assertion_ids,
            counter_evidence_assertion_ids=counter_evidence_assertion_ids,
            confidence=confidence,
            open_questions=[
                "Does the motif appear in earlier source families or only in later summaries?",
                "Are there counterexamples in sources not loaded in this prototype?",
            ],
            review_status=ReviewStatus.GENERATED,
        )
