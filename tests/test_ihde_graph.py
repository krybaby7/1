import unittest
from pathlib import Path

from islamic_history_engine.graph import ResearchGraph
from islamic_history_engine.repository import load_corpus


FIXTURE_ROOT = Path("data/badr")


class ResearchGraphTests(unittest.TestCase):
    def test_claim_assertions_are_traceable_to_passages_and_sources(self):
        graph = ResearchGraph(load_corpus(FIXTURE_ROOT))

        evidence = graph.evidence_for_claim("claim:badr-muslim-count-313")

        self.assertEqual(1, len(evidence))
        self.assertEqual("passage:ibn-ishaq-badr-count", evidence[0].passage.id)
        self.assertEqual("work:ibn-ishaq-sira", evidence[0].source_work.id)

    def test_variant_cluster_groups_participant_count_claims(self):
        graph = ResearchGraph(load_corpus(FIXTURE_ROOT))

        cluster = graph.variant_cluster_for_predicate("event:badr", "reports_participant_count")

        self.assertEqual("variant:event:badr:reports_participant_count", cluster.id)
        self.assertEqual(
            {"claim:badr-muslim-count-313", "claim:badr-muslim-count-rounded-larger"},
            set(cluster.claim_ids),
        )

    def test_relationship_hypothesis_is_labeled_as_generated(self):
        graph = ResearchGraph(load_corpus(FIXTURE_ROOT))

        hypothesis = graph.hypothesize_motif_relationship("event:badr", "motif:angelic_support")

        self.assertIn("candidate", hypothesis.text.lower())
        self.assertEqual(["assertion:modern-angelic-motif"], hypothesis.evidence_assertion_ids)
        self.assertGreater(hypothesis.confidence, 0)
