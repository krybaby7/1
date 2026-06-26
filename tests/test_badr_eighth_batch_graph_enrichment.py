import json
import unittest
from pathlib import Path

from islamic_history_engine.graph import ResearchGraph
from islamic_history_engine.models import EntityType
from islamic_history_engine.repository import load_corpus


FIXTURE_ROOT = Path("data/badr")
CORE_ENTITY_IDS = {
    "event:badr",
    "object:abu_sufyan_caravan",
    "place:badr_wells",
    "person:al_hubab_ibn_al_mundhir",
    "source:al_waqidi",
    "source:ibn_ishaq",
    "source:musa_ibn_uqba",
    "source:urwa_ibn_al_zubayr_letters",
    "motif:angelic_support",
    "concept:caravan_cause_skepticism",
}
CARAVAN_ENTITY_CLAIM_IDS = [
    "claim:ibn-hisham-badr-caravan-cause",
    "claim:ibn-kathir-badr-furqan-geography",
    "claim:ibn-sad-badr-caravan-mobilization",
    "claim:tabari-tafsir-badr-furqan-geography",
    "claim:waqidi-badr-caravan-economic-stakes",
    "claim:watt-badr-caravan-commercial-stakes",
]
HUBAB_WELL_ASSERTION_IDS = [
    "assertion:ibn-hisham-badr-well-control-hubab",
    "assertion:waqidi-badr-well-control-hubab",
]


class BadrEighthBatchGraphEnrichmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus = load_corpus(FIXTURE_ROOT)
        cls.graph = ResearchGraph(cls.corpus)

    def test_entity_registry_loads_core_actor_source_and_motif_nodes(self):
        self.assertGreaterEqual(len(self.corpus.entities), 41)
        self.assertTrue(CORE_ENTITY_IDS <= set(self.corpus.entities))

        badr = self.corpus.entities["event:badr"]
        caravan = self.corpus.entities["object:abu_sufyan_caravan"]
        hubab = self.corpus.entities["person:al_hubab_ibn_al_mundhir"]
        musa = self.corpus.entities["source:musa_ibn_uqba"]
        urwa_letters = self.corpus.entities["source:urwa_ibn_al_zubayr_letters"]

        self.assertEqual(EntityType.EVENT, badr.entity_type)
        self.assertEqual(EntityType.OBJECT, caravan.entity_type)
        self.assertEqual(EntityType.PERSON, hubab.entity_type)
        self.assertEqual(EntityType.SOURCE_AUTHORITY, musa.entity_type)
        self.assertEqual(EntityType.SOURCE_AUTHORITY, urwa_letters.entity_type)
        self.assertIn("Abu Sufyan caravan", caravan.aliases)
        self.assertEqual("source_candidate_needs_text", musa.metadata["verification_status"])
        self.assertFalse(musa.metadata["usable_as_answer_evidence"])
        self.assertEqual("publisher_metadata_toc_only", urwa_letters.metadata["current_anchor_scope"])

    def test_graph_returns_claims_touching_an_entity(self):
        claims = self.graph.claims_touching_entity("object:abu_sufyan_caravan")

        self.assertEqual(CARAVAN_ENTITY_CLAIM_IDS, [claim.id for claim in claims])

    def test_graph_reports_entity_registry_as_seeded_subset_of_claim_references(self):
        all_claim_refs = self.graph.claim_entity_reference_ids()
        unmodeled_refs = self.graph.unmodeled_entity_reference_ids()

        self.assertGreater(len(all_claim_refs), len(self.corpus.entities))
        self.assertIn("object:abu_sufyan_caravan", all_claim_refs)
        self.assertNotIn("object:abu_sufyan_caravan", unmodeled_refs)
        self.assertNotIn("count:319", unmodeled_refs)
        self.assertNotIn("concept:meccan_commercial_investment", unmodeled_refs)

    def test_graph_returns_evidence_touching_an_entity_with_source_layers(self):
        evidence = self.graph.evidence_touching_entity("person:al_hubab_ibn_al_mundhir")

        self.assertEqual(HUBAB_WELL_ASSERTION_IDS, [record.assertion.id for record in evidence])
        self.assertEqual(
            ["maghazi", "seerah_maghazi"],
            self.graph.source_layers_touching_entity("person:al_hubab_ibn_al_mundhir"),
        )

    def test_graph_tracks_source_authority_dependency_entities(self):
        waqidi_claims = self.graph.claims_touching_entity("source:al_waqidi")
        musa_claims = self.graph.claims_touching_entity("source:musa_ibn_uqba")
        waqidi_evidence = self.graph.evidence_touching_entity("source:al_waqidi")

        self.assertEqual(["claim:ibn-sad-badri-source-dependency"], [claim.id for claim in waqidi_claims])
        self.assertEqual(["claim:ibn-sad-badri-source-dependency"], [claim.id for claim in musa_claims])
        self.assertEqual(["assertion:ibn-sad-badri-source-dependency"], [record.assertion.id for record in waqidi_evidence])

    def test_queue_disagreement_targets_are_enriched_with_existing_claim_evidence(self):
        queue = json.loads((FIXTURE_ROOT / "ingestion_queue.json").read_text(encoding="utf-8"))
        disagreements = {
            item["id"]: item
            for item in queue["graph_modeling_targets"]["disagreements"]
        }

        self.assertEqual(
            "supported_by_batch_eight_entity_graph",
            disagreements["disagreement:muslim-force-size"]["status"],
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
            disagreements["disagreement:muslim-force-size"]["evidence_claim_ids"],
        )
        self.assertEqual(
            "partially_supported_by_batch_eight_entity_graph",
            disagreements["disagreement:quraysh-force-size"]["status"],
        )
        self.assertEqual(
            [
                "claim:muslim-badr-enemy-count-1000",
                "claim:waqidi-badr-quraysh-count-900-1000",
                "claim:watt-badr-caravan-commercial-stakes",
            ],
            disagreements["disagreement:quraysh-force-size"]["evidence_claim_ids"],
        )
        self.assertEqual(
            "architecture_test_completed_with_selected_anchors",
            disagreements["disagreement:well-control-strategy"]["status"],
        )
        self.assertEqual(
            [
                "claim:ibn-hisham-badr-well-control-hubab",
                "claim:waqidi-badr-well-control-hubab",
                "claim:waqidi-badr-scouting-water-carriers",
            ],
            disagreements["disagreement:well-control-strategy"]["evidence_claim_ids"],
        )
        self.assertEqual(
            HUBAB_WELL_ASSERTION_IDS + ["assertion:waqidi-badr-scouting-water-carriers"],
            disagreements["disagreement:well-control-strategy"]["evidence_assertion_ids"],
        )
        self.assertTrue(
            set(disagreements["disagreement:well-control-strategy"]["evidence_assertion_ids"])
            <= set(self.corpus.assertions)
        )
        self.assertEqual(
            "architecture_test_completed_with_selected_anchors",
            disagreements["disagreement:prisoner-ransom-policy"]["status"],
        )
        self.assertEqual(
            [
                "claim:quran-badr-prisoners-ransom-warning",
                "claim:muslim-badr-prisoner-ransom-debate",
                "claim:waqidi-badr-prisoner-ransom-choice",
                "claim:ibn-hisham-badr-prisoner-ransom-material",
                "claim:ibn-abi-shayba-badr-captive-policy-legal-anchor",
            ],
            disagreements["disagreement:prisoner-ransom-policy"]["evidence_claim_ids"],
        )

    def test_queue_source_dependency_and_entity_targets_preserve_source_boundaries(self):
        queue = json.loads((FIXTURE_ROOT / "ingestion_queue.json").read_text(encoding="utf-8"))
        dependencies = {
            item["id"]: item
            for item in queue["graph_modeling_targets"]["source_dependencies"]
        }
        entity_targets = {
            item["id"]: item
            for item in queue["graph_modeling_targets"]["entity_modeling_targets"]
        }

        musa_dependency = dependencies["dependency:musa-zuhri-ibn-ishaq"]
        self.assertEqual(
            "source_lead_supported_by_batch_eight_internal_dependency_map",
            musa_dependency["status"],
        )
        self.assertEqual(["claim:ibn-sad-badri-source-dependency"], musa_dependency["evidence_claim_ids"])
        self.assertEqual(["source:musa_ibn_uqba"], musa_dependency["entity_ids"])
        self.assertFalse(musa_dependency["usable_as_answer_evidence"])

        self.assertIn("entity-cluster:badr-core-actors-and-objects", entity_targets)
        self.assertIn("entity-cluster:badr-source-authorities", entity_targets)
        self.assertIn("object:abu_sufyan_caravan", entity_targets["entity-cluster:badr-core-actors-and-objects"]["entity_ids"])
        self.assertIn("source:musa_ibn_uqba", entity_targets["entity-cluster:badr-source-authorities"]["entity_ids"])
        self.assertEqual("seeded_from_verified_claim_ids", entity_targets["entity-cluster:badr-source-authorities"]["status"])


if __name__ == "__main__":
    unittest.main()
