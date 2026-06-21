import json
import unittest
from pathlib import Path


FIXTURE_ROOT = Path("data/badr")


class BadrSourceCandidateTests(unittest.TestCase):
    def setUp(self):
        self.path = FIXTURE_ROOT / "source_candidates.json"
        self.data = json.loads(self.path.read_text(encoding="utf-8"))
        self.sources = self.data["source_candidates"]

    def test_registry_identifies_candidate_status_and_research_origin(self):
        self.assertEqual("badr-source-expansion", self.data["id"])
        self.assertEqual("perplexity_deep_research_user_supplied", self.data["research_origin"])
        self.assertTrue(self.data["candidate_only"])
        self.assertGreaterEqual(len(self.sources), 12)

    def test_foundational_sources_are_present_with_priorities(self):
        by_id = {source["id"]: source for source in self.sources}

        self.assertEqual(0, by_id["work:quran"]["priority"])
        self.assertEqual(1, by_id["work:ibn-hisham-sira-guillaume"]["priority"])
        self.assertEqual(4, by_id["work:sahih-bukhari"]["priority"])
        self.assertEqual(9, by_id["work:watt-muhammad-at-medina"]["priority"])
        self.assertEqual("modern_academic", by_id["work:anthony-empires-of-faith"]["source_family"])

    def test_every_candidate_has_verification_and_rights_fields(self):
        required = {
            "id",
            "title",
            "author",
            "date",
            "source_family",
            "genre",
            "original_language",
            "candidate_sections",
            "badr_topics",
            "reliability_notes",
            "rights_status",
            "ingestion_status",
            "priority",
        }
        for source in self.sources:
            self.assertTrue(required <= set(source), source["id"])
            self.assertIn(
                source["ingestion_status"],
                {
                    "candidate_needs_verification",
                    "partially_ingested_verified_paraphrases",
                    "verified_for_mapping_no_direct_import",
                },
            )
            self.assertNotIn("verified_passage", source["ingestion_status"])
            self.assertTrue(source["candidate_sections"], source["id"])
            self.assertTrue(source["reliability_notes"], source["id"])


class BadrIngestionQueueTests(unittest.TestCase):
    def setUp(self):
        self.candidates = json.loads(
            (FIXTURE_ROOT / "source_candidates.json").read_text(encoding="utf-8")
        )
        self.queue = json.loads((FIXTURE_ROOT / "ingestion_queue.json").read_text(encoding="utf-8"))

    def test_queue_references_only_known_source_candidates(self):
        source_ids = {source["id"] for source in self.candidates["source_candidates"]}
        queued_source_ids = {
            item["source_id"]
            for batch in self.queue["batches"]
            for item in batch["items"]
        }

        self.assertTrue(queued_source_ids <= source_ids)

    def test_first_batch_prioritizes_quran_hadith_and_core_sira(self):
        first_batch = self.queue["batches"][0]
        first_source_ids = [item["source_id"] for item in first_batch["items"]]

        self.assertEqual("batch:badr-01-foundational-texts", first_batch["id"])
        self.assertIn("work:quran", first_source_ids)
        self.assertIn("work:sahih-bukhari", first_source_ids)
        self.assertIn("work:sahih-muslim", first_source_ids)
        self.assertIn("work:ibn-hisham-sira-guillaume", first_source_ids)
        self.assertIn("work:tabari-history-vol-7", first_source_ids)

    def test_graph_targets_include_disagreements_and_dependencies(self):
        disagreement_ids = {
            target["id"] for target in self.queue["graph_modeling_targets"]["disagreements"]
        }
        dependency_ids = {
            target["id"] for target in self.queue["graph_modeling_targets"]["source_dependencies"]
        }

        self.assertIn("disagreement:muslim-force-size", disagreement_ids)
        self.assertIn("disagreement:well-control-strategy", disagreement_ids)
        self.assertIn("disagreement:angels-at-badr", disagreement_ids)
        self.assertIn("dependency:waqidi-to-ibn-sad", dependency_ids)
        self.assertIn("dependency:tabari-transmission-hub", dependency_ids)

    def test_queue_items_have_explicit_verification_or_partial_ingestion_status(self):
        for batch in self.queue["batches"]:
            for item in batch["items"]:
                self.assertIn(
                    item["status"],
                    {
                        "queued_needs_source_text",
                        "partially_ingested_verified_paraphrases",
                        "architecture_test_completed_with_selected_anchors",
                        "verified_for_mapping_no_direct_import",
                    },
                )
                self.assertTrue(item["verification_steps"], item["source_id"])
                self.assertTrue(item["expected_claim_clusters"], item["source_id"])

    def test_first_batch_tracks_partial_ingestion(self):
        candidates_by_id = {source["id"]: source for source in self.candidates["source_candidates"]}
        first_batch_items = {
            item["source_id"]: item for item in self.queue["batches"][0]["items"]
        }
        partially_ingested_source_ids = {
            "work:ibn-hisham-sira-guillaume",
            "work:quran",
            "work:sahih-bukhari",
            "work:sahih-muslim",
            "work:tabari-history-vol-7",
        }

        for source_id in partially_ingested_source_ids:
            with self.subTest(source_id=source_id):
                self.assertEqual(
                    "partially_ingested_verified_paraphrases",
                    candidates_by_id[source_id]["ingestion_status"],
                )
                self.assertEqual(
                    "architecture_test_completed_with_selected_anchors",
                    first_batch_items[source_id]["status"],
                )
                self.assertTrue(first_batch_items[source_id]["ingested_passage_ids"])


if __name__ == "__main__":
    unittest.main()
