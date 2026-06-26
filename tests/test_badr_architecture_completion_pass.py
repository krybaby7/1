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

FOUNDATIONAL_CLAIM_TO_PASSAGE_ID = {
    "claim:quran-badr-angelic-reinforcement-3000-5000": "passage:quran-3-124-127-angel-reassurance",
    "claim:quran-badr-rain-security": "passage:quran-8-11-rain-security",
    "claim:quran-badr-angels-strike-terror": "passage:quran-8-12-angelic-terror",
    "claim:quran-badr-dust-throwing-divine-agency": "passage:quran-8-17-dust-throwing",
    "claim:quran-badr-victory-judgment": "passage:quran-8-19-victory-judgment",
    "claim:quran-badr-mutual-underestimation": "passage:quran-8-43-44-mutual-underestimation",
    "claim:quran-badr-prisoners-ransom-warning": "passage:quran-8-67-69-prisoners-ransom-warning",
    "claim:bukhari-badr-abu-jahl-death": "passage:bukhari-badr-abu-jahl-death",
    "claim:bukhari-badr-dead-cast-into-well": "passage:bukhari-badr-dead-cast-into-well",
    "claim:bukhari-badr-hatib-badri-merit": "passage:bukhari-badr-hatib-badri-merit",
    "claim:muslim-badr-angelic-assistance": "passage:muslim-1763-badr-counts-prisoners",
}

FOUNDATIONAL_PASSAGE_IDS = set(FOUNDATIONAL_CLAIM_TO_PASSAGE_ID.values())
FOUNDATIONAL_CLAIM_IDS = set(FOUNDATIONAL_CLAIM_TO_PASSAGE_ID)

CLASSICAL_CLAIM_TO_PASSAGE_ID = {
    "claim:ibn-hisham-badr-single-combat": "passage:ibn-hisham-badr-single-combat",
    "claim:ibn-hisham-badr-prisoner-ransom-material": "passage:ibn-hisham-badr-prisoner-ransom-material",
    "claim:ibn-hisham-badr-quraysh-casualties": "passage:ibn-hisham-badr-quraysh-casualties",
    "claim:tabari-badr-prisoners-spoils-variant": "passage:tabari-badr-prisoners-spoils-casualties",
    "claim:tabari-badr-isnad-source-variant": "passage:tabari-badr-isnad-variant-source-chain",
    "claim:tabari-badr-casualty-variant": "passage:tabari-badr-prisoners-spoils-casualties",
    "claim:waqidi-badr-scouting-water-carriers": "passage:waqidi-badr-scouting-water-carriers",
    "claim:waqidi-badr-single-combat": "passage:waqidi-badr-single-combat",
    "claim:waqidi-badr-spoils-distribution": "passage:waqidi-badr-spoils-distribution",
    "claim:ibn-sad-badri-prosopography-selected-tribes": (
        "passage:ibn-sad-badri-selected-tribal-prosopography"
    ),
    "claim:ibn-abi-shayba-badr-legal-spoils-anchor": (
        "passage:ibn-abi-shayba-badr-spoils-and-prisoner-policy"
    ),
    "claim:ibn-abi-shayba-badr-captive-policy-legal-anchor": (
        "passage:ibn-abi-shayba-badr-spoils-and-prisoner-policy"
    ),
}

CLASSICAL_PASSAGE_IDS = set(CLASSICAL_CLAIM_TO_PASSAGE_ID.values())
CLASSICAL_CLAIM_IDS = set(CLASSICAL_CLAIM_TO_PASSAGE_ID)


class BadrArchitectureCompletionPassTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus = load_corpus(FIXTURE_ROOT)
        cls.graph = ResearchGraph(cls.corpus)
        cls.queue = json.loads((FIXTURE_ROOT / "ingestion_queue.json").read_text(encoding="utf-8"))

    def _assert_expected_evidence_anchors(self, claim_to_passage_id):
        for claim_id, passage_id in claim_to_passage_id.items():
            with self.subTest(claim_id=claim_id):
                evidence = self.graph.evidence_for_claim(claim_id)
                self.assertEqual(1, len(evidence), claim_id)
                self.assertEqual(passage_id, evidence[0].assertion.passage_id)
                self.assertEqual(passage_id, evidence[0].passage.id)
                self.assertEqual("supports", evidence[0].assertion.assertion_type.value)
                self.assertEqual("seeded", evidence[0].assertion.review_status.value)

    def _queue_items_by_source(self):
        queue_by_source = {}
        duplicates = []
        for batch in self.queue["batches"]:
            for item in batch["items"]:
                source_id = item["source_id"]
                if source_id in queue_by_source:
                    duplicates.append(source_id)
                queue_by_source[source_id] = item

        self.assertEqual([], duplicates)
        return queue_by_source

    def test_completion_entities_are_loaded(self):
        self.assertEqual(set(), COMPLETION_ENTITY_IDS - set(self.corpus.entities))
        for entity_id in COMPLETION_ENTITY_IDS:
            self.assertEqual(
                "batch:badr-09-architecture-test-completion",
                self.corpus.entities[entity_id].metadata["batch"],
            )

    def test_foundational_architecture_test_anchors_are_loaded(self):
        missing_passage_ids = FOUNDATIONAL_PASSAGE_IDS - set(self.corpus.passages)
        missing_claim_ids = FOUNDATIONAL_CLAIM_IDS - set(self.corpus.claims)
        with self.subTest("passage_ids"):
            self.assertEqual(set(), missing_passage_ids)
        with self.subTest("claim_ids"):
            self.assertEqual(set(), missing_claim_ids)
        if missing_passage_ids or missing_claim_ids:
            return

        self._assert_expected_evidence_anchors(FOUNDATIONAL_CLAIM_TO_PASSAGE_ID)

    def test_classical_architecture_test_anchors_are_loaded(self):
        missing_passage_ids = CLASSICAL_PASSAGE_IDS - set(self.corpus.passages)
        missing_claim_ids = CLASSICAL_CLAIM_IDS - set(self.corpus.claims)
        with self.subTest("passage_ids"):
            self.assertEqual(set(), missing_passage_ids)
        with self.subTest("claim_ids"):
            self.assertEqual(set(), missing_claim_ids)
        if missing_passage_ids or missing_claim_ids:
            return

        self._assert_expected_evidence_anchors(CLASSICAL_CLAIM_TO_PASSAGE_ID)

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
            "count_casualty": {
                "claim:muslim-badr-seventy-killed-seventy-captured",
                "claim:ibn-hisham-badr-quraysh-casualties",
                "claim:tabari-badr-casualty-variant",
                "claim:waqidi-badr-prisoner-count-variants",
            },
            "battlefield_decisions": {
                "claim:ibn-hisham-badr-well-control-hubab",
                "claim:waqidi-badr-well-control-hubab",
                "claim:waqidi-badr-scouting-water-carriers",
            },
        }
        expected_minimum_layers = {
            "cause": 3,
            "angels": 3,
            "prisoners": 3,
            "spoils": 3,
            "count_casualty": 3,
            "battlefield_decisions": 2,
        }
        self.assertEqual(set(cluster_claims), set(expected_minimum_layers))

        for cluster_name, claim_ids in cluster_claims.items():
            with self.subTest(cluster_name=cluster_name):
                missing_claim_ids = claim_ids - set(self.corpus.claims)
                self.assertEqual(set(), missing_claim_ids)

                invalid_source_layers = {}
                for claim_id in claim_ids:
                    source_layer = self.corpus.claims[claim_id].qualifiers.get("source_layer")
                    if (
                        not isinstance(source_layer, str)
                        or not source_layer.strip()
                        or source_layer.strip().lower() == "unknown"
                    ):
                        invalid_source_layers[claim_id] = source_layer
                self.assertEqual({}, invalid_source_layers)

                layers = {
                    self.corpus.claims[claim_id].qualifiers["source_layer"].strip()
                    for claim_id in claim_ids
                }
                self.assertGreaterEqual(len(layers), expected_minimum_layers[cluster_name], cluster_name)

    def test_queue_marks_architecture_completion_without_claiming_exhaustiveness(self):
        queue_by_source = self._queue_items_by_source()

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
                    if key == "ingested_passage_ids":
                        missing.extend((child_path, item) for item in child if item not in self.corpus.passages)
                    if key == "evidence_claim_ids":
                        missing.extend((child_path, item) for item in child if item not in self.corpus.claims)
                    if key == "evidence_assertion_ids":
                        missing.extend((child_path, item) for item in child if item not in self.corpus.assertions)
                    if key == "source_id" and (
                        not isinstance(child, str) or child not in self.corpus.source_works
                    ):
                        missing.append((child_path, child))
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

        for dependency_id in [
            "dependency:musa-zuhri-ibn-ishaq",
            "dependency:urwa-letters-sira-maghazi",
        ]:
            with self.subTest(dependency_id=dependency_id):
                dependency = dependencies[dependency_id]
                missing_fields = {"usable_as_answer_evidence", "direct_text_status"} - set(dependency)
                self.assertEqual(set(), missing_fields)
                self.assertFalse(dependency["usable_as_answer_evidence"])
                self.assertEqual("source_lead_only_needs_direct_text", dependency["direct_text_status"])


if __name__ == "__main__":
    unittest.main()
