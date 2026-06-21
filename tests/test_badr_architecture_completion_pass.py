import json
import unittest
from pathlib import Path

from islamic_history_engine.graph import ResearchGraph
from islamic_history_engine.repository import load_corpus


FIXTURE_ROOT = Path("data/badr")

COMPLETION_ENTITY_IDS = {
    "authority:allah",
    "authority:messenger",
    "concept:battlefield_sleep",
    "concept:divine_agency",
    "concept:divine_terror",
    "concept:human_instrumentality",
    "concept:meccan_commercial_investment",
    "concept:mutual_underestimation",
    "concept:providential_encounter",
    "concept:quranic_prisoner_warning",
    "concept:rain_reassurance",
    "count:1000",
    "count:307",
    "count:314",
    "count:318",
    "count:319",
    "count:900_1000_range",
    "count:950_meccan_force",
    "count:captured_70",
    "count:killed_70",
    "event:nakhla_killing",
    "person:abu_jahl",
    "policy:execution",
    "policy:ransom",
    "share:one_fifth",
    "subevent:badr_prisoner_ransom",
    "subevent:badr_scouting",
    "subevent:badr_single_combat",
    "subevent:badr_spoils_distribution",
    "subevent:badr_wells_counsel",
    "verse:quran_3_124_127",
    "verse:quran_8_11",
    "verse:quran_8_12",
    "verse:quran_8_17",
    "verse:quran_8_19",
    "verse:quran_8_43_44",
    "verse:quran_8_67_69",
}

FOUNDATIONAL_PASSAGE_IDS = {
    "passage:quran-3-124-127-angel-reassurance",
    "passage:quran-8-11-rain-security",
    "passage:quran-8-12-angelic-terror",
    "passage:quran-8-17-dust-throwing",
    "passage:quran-8-19-victory-judgment",
    "passage:quran-8-43-44-mutual-underestimation",
    "passage:quran-8-67-69-prisoners-ransom-warning",
    "passage:bukhari-badr-abu-jahl-death",
    "passage:bukhari-badr-dead-cast-into-well",
    "passage:bukhari-badr-hatib-badri-merit",
}

FOUNDATIONAL_CLAIM_IDS = {
    "claim:quran-badr-angelic-reinforcement-3000-5000",
    "claim:quran-badr-rain-security",
    "claim:quran-badr-angels-strike-terror",
    "claim:quran-badr-dust-throwing-divine-agency",
    "claim:quran-badr-victory-judgment",
    "claim:quran-badr-mutual-underestimation",
    "claim:quran-badr-prisoners-ransom-warning",
    "claim:bukhari-badr-abu-jahl-death",
    "claim:bukhari-badr-dead-cast-into-well",
    "claim:bukhari-badr-hatib-badri-merit",
    "claim:muslim-badr-angelic-assistance",
}

CLASSICAL_PASSAGE_IDS = {
    "passage:ibn-hisham-badr-single-combat",
    "passage:ibn-hisham-badr-prisoner-consultation",
    "passage:ibn-hisham-badr-quraysh-casualties",
    "passage:tabari-badr-prisoners-spoils-casualties",
    "passage:tabari-badr-isnad-variant-source-chain",
    "passage:waqidi-badr-scouting-water-carriers",
    "passage:waqidi-badr-single-combat",
    "passage:waqidi-badr-spoils-distribution",
    "passage:ibn-sad-badri-selected-tribal-prosopography",
}

CLASSICAL_CLAIM_IDS = {
    "claim:ibn-hisham-badr-single-combat",
    "claim:ibn-hisham-badr-prisoner-consultation",
    "claim:ibn-hisham-badr-quraysh-casualties",
    "claim:tabari-badr-prisoners-spoils-variant",
    "claim:tabari-badr-isnad-source-variant",
    "claim:tabari-badr-casualty-variant",
    "claim:waqidi-badr-scouting-water-carriers",
    "claim:waqidi-badr-single-combat",
    "claim:waqidi-badr-spoils-distribution",
    "claim:ibn-sad-badri-prosopography-selected-tribes",
    "claim:ibn-abi-shayba-badr-legal-spoils-anchor",
    "claim:ibn-abi-shayba-badr-captive-policy-legal-anchor",
}


class BadrArchitectureCompletionPassTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus = load_corpus(FIXTURE_ROOT)
        cls.graph = ResearchGraph(cls.corpus)
        cls.queue = json.loads((FIXTURE_ROOT / "ingestion_queue.json").read_text(encoding="utf-8"))

    def test_completion_entities_are_loaded(self):
        self.assertTrue(COMPLETION_ENTITY_IDS <= set(self.corpus.entities))
        for entity_id in COMPLETION_ENTITY_IDS:
            self.assertEqual(
                "batch:badr-09-architecture-test-completion",
                self.corpus.entities[entity_id].metadata["batch"],
            )

    def test_foundational_architecture_test_anchors_are_loaded(self):
        self.assertTrue(FOUNDATIONAL_PASSAGE_IDS <= set(self.corpus.passages))
        self.assertTrue(FOUNDATIONAL_CLAIM_IDS <= set(self.corpus.claims))
        for claim_id in FOUNDATIONAL_CLAIM_IDS:
            evidence = self.graph.evidence_for_claim(claim_id)
            self.assertEqual(1, len(evidence), claim_id)
            self.assertEqual("seeded", evidence[0].assertion.review_status.value)

    def test_classical_architecture_test_anchors_are_loaded(self):
        self.assertTrue(CLASSICAL_PASSAGE_IDS <= set(self.corpus.passages))
        self.assertTrue(CLASSICAL_CLAIM_IDS <= set(self.corpus.claims))
        for claim_id in CLASSICAL_CLAIM_IDS:
            evidence = self.graph.evidence_for_claim(claim_id)
            self.assertEqual(1, len(evidence), claim_id)
            self.assertEqual("seeded", evidence[0].assertion.review_status.value)

    def test_completion_pass_reaches_target_density(self):
        self.assertEqual(19, len(self.corpus.source_works))
        self.assertEqual(19, len(self.corpus.witnesses))
        self.assertEqual(78, len(self.corpus.entities))
        self.assertEqual(66, len(self.corpus.passages))
        self.assertEqual(83, len(self.corpus.claims))
        self.assertEqual(83, len(self.corpus.assertions))

    def test_relationship_clusters_have_cross_source_layer_evidence(self):
        cluster_claims = {
            "cause": {
                "claim:ibn-hisham-badr-caravan-cause",
                "claim:tabari-badr-trigger-amr-hadrami",
                "claim:watt-badr-caravan-commercial-stakes",
                "claim:crone-trade-explanation-critique-of-watt",
            },
            "angels": {
                "claim:quran-badr-angelic-reinforcement-1000",
                "claim:quran-badr-angelic-reinforcement-3000-5000",
                "claim:bukhari-angels-participated-at-badr",
                "claim:muslim-badr-angelic-assistance",
                "claim:waqidi-badr-named-angels",
                "claim:tabari-tafsir-badr-angel-count-limited-to-1000",
                "claim:ibn-kathir-badr-angel-numbers-harmonized",
            },
            "prisoners": {
                "claim:quran-badr-prisoners-ransom-warning",
                "claim:muslim-badr-prisoner-ransom-debate",
                "claim:waqidi-badr-prisoner-ransom-choice",
                "claim:ibn-abi-shayba-badr-captive-policy-legal-anchor",
            },
            "spoils": {
                "claim:quran-anfal-spoils-assigned-to-allah-and-messenger",
                "claim:quran-badr-spoils-one-fifth",
                "claim:ibn-kathir-anfal-badr-spoils",
                "claim:tabari-tafsir-anfal-spoils-variants",
                "claim:ibn-abi-shayba-badr-legal-spoils-anchor",
            },
            "battlefield_decisions": {
                "claim:ibn-hisham-badr-well-control-hubab",
                "claim:waqidi-badr-well-control-hubab",
                "claim:waqidi-badr-scouting-water-carriers",
            },
        }

        for cluster_name, claim_ids in cluster_claims.items():
            layers = {
                self.corpus.claims[claim_id].qualifiers.get("source_layer", "unknown")
                for claim_id in claim_ids
            }
            self.assertGreaterEqual(len(layers), 3, cluster_name)

    def test_queue_marks_architecture_completion_without_claiming_exhaustiveness(self):
        queue_by_source = {
            item["source_id"]: item
            for batch in self.queue["batches"]
            for item in batch["items"]
        }

        completed_sources = {
            "work:quran",
            "work:sahih-bukhari",
            "work:sahih-muslim",
            "work:ibn-hisham-sira-guillaume",
            "work:tabari-history-vol-7",
            "work:waqidi-maghazi-faizer",
            "work:ibn-sad-tabaqat-badr",
            "work:ibn-abi-shayba-musannaf",
            "work:tafsir-ibn-kathir",
            "work:tabari-tafsir-q8",
            "work:watt-muhammad-at-medina",
            "work:anthony-empires-of-faith",
            "work:crone-meccan-trade",
            "work:rubin-eye-of-beholder",
        }

        for source_id in completed_sources:
            self.assertEqual(
                "architecture_test_completed_with_selected_anchors",
                queue_by_source[source_id]["status"],
            )
            self.assertFalse(queue_by_source[source_id]["exhaustive_badr_ingestion"])

        self.assertEqual("verified_for_mapping_no_direct_import", queue_by_source["dataset:badr-project"]["status"])
        self.assertEqual("verified_for_mapping_no_direct_import", queue_by_source["dataset:openiti"]["status"])

    def test_queue_references_resolve(self):
        missing = []

        def walk(value, path="$"):
            if isinstance(value, dict):
                for key, child in value.items():
                    child_path = f"{path}.{key}"
                    if key == "entity_ids":
                        missing.extend((child_path, item) for item in child if item not in self.corpus.entities)
                    if key == "evidence_passage_ids":
                        missing.extend((child_path, item) for item in child if item not in self.corpus.passages)
                    if key == "evidence_claim_ids":
                        missing.extend((child_path, item) for item in child if item not in self.corpus.claims)
                    if key == "evidence_assertion_ids":
                        missing.extend((child_path, item) for item in child if item not in self.corpus.assertions)
                    walk(child, child_path)
            elif isinstance(value, list):
                for index, child in enumerate(value):
                    walk(child, f"{path}[{index}]")

        walk(self.queue)
        self.assertEqual([], missing)

    def test_source_dependency_leads_remain_candidate_not_direct_evidence(self):
        dependencies = {
            item["id"]: item
            for item in self.queue["graph_modeling_targets"]["source_dependencies"]
        }

        musa = dependencies["dependency:musa-zuhri-ibn-ishaq"]
        urwa = dependencies["dependency:urwa-letters-sira-maghazi"]

        self.assertFalse(musa["usable_as_answer_evidence"])
        self.assertFalse(urwa["usable_as_answer_evidence"])
        self.assertEqual("source_lead_only_needs_direct_text", musa["direct_text_status"])
        self.assertEqual("source_lead_only_needs_direct_text", urwa["direct_text_status"])


if __name__ == "__main__":
    unittest.main()
