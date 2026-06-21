from dataclasses import replace
import unittest
from pathlib import Path

from islamic_history_engine.graph import ResearchGraph
from islamic_history_engine.models import Assertion, AssertionType, Claim, ReviewStatus
from islamic_history_engine.repository import load_corpus


FIXTURE_ROOT = Path("data/badr")
ANGELIC_SUPPORT_EVIDENCE_IDS = [
    "assertion:ibn-kathir-badr-angel-numbers-harmonized",
    "assertion:modern-angelic-motif",
    "assertion:muslim-badr-angelic-assistance",
    "assertion:quran-badr-angelic-reinforcement-3000-5000",
    "assertion:tabari-tafsir-badr-angel-count-limited-to-1000",
    "assertion:waqidi-badr-named-angels",
]


class ResearchGraphTests(unittest.TestCase):
    def corpus_with_claim_assertion(self, claim, assertion):
        corpus = load_corpus(FIXTURE_ROOT)
        return replace(
            corpus,
            claims={**corpus.claims, claim.id: claim},
            assertions={**corpus.assertions, assertion.id: assertion},
        )

    def corpus_with_count_claims_reordered(self):
        corpus = load_corpus(FIXTURE_ROOT)
        reordered_ids = [
            "claim:badr-muslim-count-rounded-larger",
            "claim:badr-muslim-count-313",
            *[
                claim_id
                for claim_id in corpus.claims
                if claim_id
                not in {"claim:badr-muslim-count-rounded-larger", "claim:badr-muslim-count-313"}
            ],
        ]
        return replace(
            corpus,
            claims={claim_id: corpus.claims[claim_id] for claim_id in reordered_ids},
        )

    def test_claim_assertions_are_traceable_to_passages_and_sources(self):
        graph = ResearchGraph(load_corpus(FIXTURE_ROOT))

        evidence = graph.evidence_for_claim("claim:badr-muslim-count-313")

        self.assertEqual(1, len(evidence))
        self.assertEqual("assertion:ibn-ishaq-count-313", evidence[0].assertion.id)
        self.assertEqual("claim:badr-muslim-count-313", evidence[0].claim.id)
        self.assertEqual("passage:ibn-ishaq-badr-count", evidence[0].passage.id)
        self.assertEqual("wit:ibn-ishaq-sira-en-sample", evidence[0].witness.id)
        self.assertEqual("work:ibn-ishaq-sira", evidence[0].source_work.id)

    def test_evidence_for_claim_is_sorted_by_assertion_id(self):
        corpus = load_corpus(FIXTURE_ROOT)
        extra_assertion = Assertion(
            id="assertion:aaa-second-count-313",
            passage_id="passage:ibn-ishaq-badr-count",
            claim_id="claim:badr-muslim-count-313",
            assertion_type=AssertionType.SUPPORTS,
            confidence=0.9,
            extraction_method="test",
            review_status=ReviewStatus.REVIEWED,
        )
        graph = ResearchGraph(
            replace(corpus, assertions={**corpus.assertions, extra_assertion.id: extra_assertion})
        )

        evidence = graph.evidence_for_claim("claim:badr-muslim-count-313")

        self.assertEqual(
            ["assertion:aaa-second-count-313", "assertion:ibn-ishaq-count-313"],
            [record.assertion.id for record in evidence],
        )

    def test_claims_for_subject_predicate_is_sorted_by_claim_id(self):
        graph = ResearchGraph(self.corpus_with_count_claims_reordered())

        claims = graph.claims_for_subject_predicate("event:badr", "reports_participant_count")

        self.assertEqual(
            [
                "claim:badr-muslim-count-313",
                "claim:badr-muslim-count-rounded-larger",
                "claim:ibn-hisham-badr-muslim-count-314",
                "claim:muslim-badr-enemy-count-1000",
                "claim:muslim-badr-muslim-count-319",
                "claim:tabari-badr-muslim-count-307",
                "claim:tabari-badr-muslim-count-313",
                "claim:tabari-badr-muslim-count-314",
                "claim:tabari-badr-muslim-count-318",
                "claim:waqidi-badr-quraysh-count-900-1000",
            ],
            [claim.id for claim in claims],
        )

    def test_claims_for_subject_predicate_can_filter_by_qualifiers(self):
        graph = ResearchGraph(self.corpus_with_count_claims_reordered())

        claims = graph.claims_for_subject_predicate(
            "event:badr",
            "reports_participant_count",
            qualifiers={"side": "muslim"},
        )

        self.assertEqual(
            [
                "claim:badr-muslim-count-313",
                "claim:badr-muslim-count-rounded-larger",
                "claim:ibn-hisham-badr-muslim-count-314",
                "claim:muslim-badr-muslim-count-319",
                "claim:tabari-badr-muslim-count-307",
                "claim:tabari-badr-muslim-count-313",
                "claim:tabari-badr-muslim-count-314",
                "claim:tabari-badr-muslim-count-318",
            ],
            [claim.id for claim in claims],
        )

    def test_variant_cluster_groups_muslim_participant_count_claims(self):
        graph = ResearchGraph(load_corpus(FIXTURE_ROOT))

        cluster = graph.variant_cluster_for_predicate(
            "event:badr",
            "reports_participant_count",
            qualifiers={"side": "muslim"},
        )

        self.assertEqual("variant:event:badr:reports_participant_count:side=muslim", cluster.id)
        self.assertEqual(
            {
                "claim:badr-muslim-count-313",
                "claim:badr-muslim-count-rounded-larger",
                "claim:ibn-hisham-badr-muslim-count-314",
                "claim:muslim-badr-muslim-count-319",
                "claim:tabari-badr-muslim-count-307",
                "claim:tabari-badr-muslim-count-313",
                "claim:tabari-badr-muslim-count-314",
                "claim:tabari-badr-muslim-count-318",
            },
            set(cluster.claim_ids),
        )

    def test_variant_cluster_uses_sorted_claim_ids(self):
        graph = ResearchGraph(self.corpus_with_count_claims_reordered())

        cluster = graph.variant_cluster_for_predicate(
            "event:badr",
            "reports_participant_count",
            qualifiers={"side": "muslim"},
        )

        self.assertEqual(
            [
                "claim:badr-muslim-count-313",
                "claim:badr-muslim-count-rounded-larger",
                "claim:ibn-hisham-badr-muslim-count-314",
                "claim:muslim-badr-muslim-count-319",
                "claim:tabari-badr-muslim-count-307",
                "claim:tabari-badr-muslim-count-313",
                "claim:tabari-badr-muslim-count-314",
                "claim:tabari-badr-muslim-count-318",
            ],
            cluster.claim_ids,
        )

    def test_relationship_hypothesis_is_labeled_as_generated(self):
        graph = ResearchGraph(load_corpus(FIXTURE_ROOT))

        hypothesis = graph.hypothesize_motif_relationship("event:badr", "motif:angelic_support")

        self.assertIn("candidate", hypothesis.text.lower())
        self.assertEqual(
            ANGELIC_SUPPORT_EVIDENCE_IDS,
            hypothesis.evidence_assertion_ids,
        )
        self.assertGreater(hypothesis.confidence, 0)

    def test_missing_motif_returns_zero_confidence_no_evidence_hypothesis(self):
        graph = ResearchGraph(load_corpus(FIXTURE_ROOT))

        hypothesis = graph.hypothesize_motif_relationship("event:badr", "motif:missing")

        self.assertIn("no supporting evidence", hypothesis.text.lower())
        self.assertEqual([], hypothesis.evidence_assertion_ids)
        self.assertEqual([], hypothesis.counter_evidence_assertion_ids)
        self.assertEqual(0.0, hypothesis.confidence)
        self.assertEqual(ReviewStatus.GENERATED, hypothesis.review_status)

    def test_relationship_hypothesis_splits_counter_evidence_from_support(self):
        claim = Claim(
            id="claim:badr-angelic-support-denial",
            text="A source denies angelic support at Badr.",
            subject_ids=["event:badr"],
            predicate="has_motif",
            object_ids=["motif:angelic_support"],
        )
        assertion = Assertion(
            id="assertion:denies-angelic-motif",
            passage_id="passage:modern-badr-variant",
            claim_id=claim.id,
            assertion_type=AssertionType.DENIES,
            confidence=0.71,
            extraction_method="test",
            review_status=ReviewStatus.REVIEWED,
        )
        graph = ResearchGraph(self.corpus_with_claim_assertion(claim, assertion))

        hypothesis = graph.hypothesize_motif_relationship("event:badr", "motif:angelic_support")

        self.assertEqual(
            ANGELIC_SUPPORT_EVIDENCE_IDS,
            hypothesis.evidence_assertion_ids,
        )
        self.assertEqual(["assertion:denies-angelic-motif"], hypothesis.counter_evidence_assertion_ids)

    def test_mentions_do_not_count_as_supporting_evidence(self):
        claim = Claim(
            id="claim:test-ambiguous-motif",
            text="A source mentions an ambiguous motif.",
            subject_ids=["event:test"],
            predicate="has_motif",
            object_ids=["motif:ambiguous"],
        )
        assertion = Assertion(
            id="assertion:mentions-ambiguous-motif",
            passage_id="passage:modern-badr-variant",
            claim_id=claim.id,
            assertion_type=AssertionType.MENTIONS,
            confidence=0.67,
            extraction_method="test",
            review_status=ReviewStatus.REVIEWED,
        )
        graph = ResearchGraph(self.corpus_with_claim_assertion(claim, assertion))

        hypothesis = graph.hypothesize_motif_relationship("event:test", "motif:ambiguous")

        self.assertEqual([], hypothesis.evidence_assertion_ids)
        self.assertEqual([], hypothesis.counter_evidence_assertion_ids)
        self.assertEqual(0.0, hypothesis.confidence)
