import json
import unittest
from pathlib import Path

from islamic_history_engine.models import SourceFamily
from islamic_history_engine.repository import load_corpus


FIXTURE_ROOT = Path("data/badr")
DATASET_SOURCE_IDS = {"dataset:badr-project", "dataset:openiti"}
LOCAL_MAPPING_KEYS = {"source_work", "witness", "passage", "claim", "assertion", "entity"}


class BadrFifthBatchDatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus = load_corpus(FIXTURE_ROOT)

    def test_dataset_source_works_are_loaded_as_verified_mapping_resources(self):
        badr_project = self.corpus.source_works["dataset:badr-project"]
        openiti = self.corpus.source_works["dataset:openiti"]

        self.assertEqual(SourceFamily.DATASET, badr_project.family)
        self.assertEqual(SourceFamily.DATASET, openiti.family)
        self.assertEqual("digital_humanities_dataset", badr_project.genre)
        self.assertEqual("machine_readable_text_corpus", openiti.genre)
        self.assertEqual("batch:badr-05-datasets-and-dependencies", badr_project.metadata["ingestion_batch"])
        self.assertEqual("batch:badr-05-datasets-and-dependencies", openiti.metadata["ingestion_batch"])
        self.assertEqual("2026-06-20", badr_project.metadata["verified_date"])
        self.assertEqual("2026-06-20", openiti.metadata["verified_date"])
        self.assertFalse(badr_project.metadata["direct_import_allowed"])
        self.assertFalse(openiti.metadata["direct_import_allowed"])
        self.assertIn("no table export/import", badr_project.metadata["source_text_policy"])
        self.assertIn("no bulk corpus import", openiti.metadata["source_text_policy"])

    def test_dataset_witnesses_record_access_snapshots_not_event_passages(self):
        badr_witness = self.corpus.witnesses["wit:badr-project-public-schema-snapshot"]
        openiti_witness = self.corpus.witnesses["wit:openiti-release-2025-1-9-metadata"]

        self.assertEqual("dataset:badr-project", badr_witness.source_work_id)
        self.assertEqual("dataset:openiti", openiti_witness.source_work_id)
        self.assertEqual("schema-snapshot-2026-06-20", badr_witness.version)
        self.assertEqual("release-2025.1.9-metadata-2026-06-20", openiti_witness.version)
        self.assertEqual("metadata_only_no_event_passages", badr_witness.metadata["ingestion_scope"])
        self.assertEqual("metadata_only_no_event_passages", openiti_witness.metadata["ingestion_scope"])
        self.assertFalse(badr_witness.metadata["direct_import_allowed"])
        self.assertFalse(openiti_witness.metadata["direct_import_allowed"])

    def test_badr_project_schema_maps_to_local_graph_models_without_license_import(self):
        badr_project = self.corpus.source_works["dataset:badr-project"]
        mapping = badr_project.metadata["local_model_mapping"]

        self.assertEqual(LOCAL_MAPPING_KEYS, set(mapping))
        self.assertIn("edition", mapping["source_work"])
        self.assertIn("edition_metadata", mapping["witness"])
        self.assertIn("analyzed_text", mapping["passage"])
        self.assertIn("tag_persname", mapping["entity"])
        self.assertIn("tag_placename", mapping["entity"])
        self.assertIn("tag_ref", mapping["claim"])
        self.assertIn("text_reused", mapping["assertion"])
        self.assertIn("tag_text", badr_project.metadata["public_schema_tables"])
        self.assertEqual("license_not_found_reuse_requires_contact", badr_project.metadata["license_status"])

    def test_openiti_mapping_preserves_release_license_and_edition_cautions(self):
        openiti = self.corpus.source_works["dataset:openiti"]
        mapping = openiti.metadata["local_model_mapping"]

        self.assertEqual(LOCAL_MAPPING_KEYS, set(mapping))
        self.assertEqual("cc-by-nc-sa-4.0", openiti.metadata["license_status"])
        self.assertEqual("2025.1.9", openiti.metadata["latest_verified_full_release"])
        self.assertEqual("2025.1.9", openiti.metadata["latest_verified_primary_release"])
        self.assertTrue(openiti.metadata["requires_edition_level_verification"])
        self.assertIn("YAML version metadata", mapping["source_work"])
        self.assertIn("OpenITI URI", mapping["witness"])
        self.assertIn("mARkdown sections and milestones", mapping["passage"])
        self.assertIn("passim/text-reuse workflow candidate", mapping["assertion"])

    def test_source_candidates_and_queue_mark_batch_five_as_mapping_ready_no_import(self):
        candidates = json.loads((FIXTURE_ROOT / "source_candidates.json").read_text(encoding="utf-8"))
        queue = json.loads((FIXTURE_ROOT / "ingestion_queue.json").read_text(encoding="utf-8"))

        candidates_by_id = {item["id"]: item for item in candidates["source_candidates"]}
        batch_five = next(batch for batch in queue["batches"] if batch["id"] == "batch:badr-05-datasets-and-dependencies")
        queue_by_source = {item["source_id"]: item for item in batch_five["items"]}

        for source_id in DATASET_SOURCE_IDS:
            self.assertEqual("verified_for_mapping_no_direct_import", candidates_by_id[source_id]["ingestion_status"])
            self.assertEqual("verified_for_mapping_no_direct_import", queue_by_source[source_id]["status"])
            self.assertIn("metadata_witness_id", candidates_by_id[source_id])
            self.assertIn("metadata_witness_id", queue_by_source[source_id])
            self.assertNotIn("ingested_passage_ids", candidates_by_id[source_id])
            self.assertNotIn("ingested_passage_ids", queue_by_source[source_id])

    def test_dataset_dependency_leads_are_recorded_as_non_assertion_research_leads(self):
        queue = json.loads((FIXTURE_ROOT / "ingestion_queue.json").read_text(encoding="utf-8"))
        leads = {
            lead["id"]: lead
            for lead in queue["graph_modeling_targets"]["dataset_dependency_leads"]
        }

        self.assertIn("dataset-lead:badr-project-early-authorities", leads)
        self.assertIn("dataset-lead:openiti-text-reuse", leads)
        self.assertEqual("external_summary_only_needs_direct_database_review", leads["dataset-lead:badr-project-early-authorities"]["status"])
        self.assertEqual("tooling_candidate_no_claim_ingestion", leads["dataset-lead:openiti-text-reuse"]["status"])
        for lead in leads.values():
            self.assertFalse(lead["usable_as_answer_evidence"])


if __name__ == "__main__":
    unittest.main()
