import json
import unittest
from pathlib import Path

from islamic_history_engine.models import SourceFamily
from islamic_history_engine.repository import load_corpus


FIXTURE_ROOT = Path("data/badr")
IBN_SAD_DEPENDENCY_CAUTION = "ibn_sad_tabaqat_dependency_on_waqidi_requires_source_dependency_tracking"
IBN_ABI_SHAYBA_CAUTION = "musannaf_reports_may_blend_event_reports_with_legal_opinion_keep_claim_types_separate"
IBN_SAD_PASSAGE_IDS = {
    "passage:ibn-sad-badr-caravan-and-mobilization",
    "passage:ibn-sad-badr-force-and-shares",
    "passage:ibn-sad-badri-prosopography-section",
    "passage:ibn-sad-badri-stipend-rank",
}
IBN_SAD_COMPLETION_PASSAGE_IDS = IBN_SAD_PASSAGE_IDS | {
    "passage:ibn-sad-badri-selected-tribal-prosopography",
}
IBN_ABI_SHAYBA_PASSAGE_IDS = {
    "passage:ibn-abi-shayba-badr-date-variants",
    "passage:ibn-abi-shayba-badr-angels-and-markers",
    "passage:ibn-abi-shayba-badr-spoils-and-prisoner-policy",
}
IBN_SAD_CLAIM_IDS = {
    "claim:ibn-sad-badr-caravan-mobilization",
    "claim:ibn-sad-badr-logistics-and-shares",
    "claim:ibn-sad-badri-prosopography-layer",
    "claim:ibn-sad-badri-source-dependency",
    "claim:ibn-sad-badri-stipend-rank",
}
IBN_ABI_SHAYBA_CLAIM_IDS = {
    "claim:ibn-abi-shayba-badr-date-variants",
    "claim:ibn-abi-shayba-badr-angelic-variants",
    "claim:ibn-abi-shayba-badr-spoils-dispute",
    "claim:ibn-abi-shayba-badr-prisoner-policy-debate",
}


class BadrFourthBatchIngestionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus = load_corpus(FIXTURE_ROOT)

    def test_batch_four_openiti_sources_are_loaded_with_method_metadata(self):
        ibn_sad = self.corpus.source_works["work:ibn-sad-tabaqat-badr"]
        ibn_abi_shayba = self.corpus.source_works["work:ibn-abi-shayba-musannaf"]

        self.assertEqual(SourceFamily.CLASSICAL_MUSLIM, ibn_sad.family)
        self.assertEqual(SourceFamily.CLASSICAL_MUSLIM, ibn_abi_shayba.family)
        self.assertEqual("tabaqat", ibn_sad.genre)
        self.assertEqual("musannaf_hadith", ibn_abi_shayba.genre)
        self.assertEqual("OpenITI", ibn_sad.metadata["provider"])
        self.assertEqual("OpenITI", ibn_abi_shayba.metadata["provider"])
        self.assertEqual(
            "0230IbnSacd.TabaqatKubra.ShamAY0035884-ara1",
            ibn_sad.metadata["openiti_uri"],
        )
        self.assertEqual(
            "0235IbnAbiShayba.Musannaf.JK000786-ara1",
            ibn_abi_shayba.metadata["openiti_uri"],
        )
        self.assertEqual(IBN_SAD_DEPENDENCY_CAUTION, ibn_sad.metadata["source_dependency_caution"])
        self.assertEqual(IBN_ABI_SHAYBA_CAUTION, ibn_abi_shayba.metadata["method_caution"])
        self.assertEqual("batch:badr-02-classical-expansion", ibn_sad.metadata["ingestion_batch"])
        self.assertEqual("batch:badr-02-classical-expansion", ibn_abi_shayba.metadata["ingestion_batch"])
        self.assertEqual("conversation_batch_4", ibn_sad.metadata["prototype_ingestion_wave"])
        self.assertEqual("conversation_batch_4", ibn_abi_shayba.metadata["prototype_ingestion_wave"])
        self.assertIn("no bulk Arabic", ibn_sad.metadata["source_text_policy"])
        self.assertIn("no bulk Arabic", ibn_abi_shayba.metadata["source_text_policy"])

    def test_batch_four_witnesses_record_rights_versions_and_cautions(self):
        ibn_sad = self.corpus.witnesses["wit:ibn-sad-openiti-arabic-paraphrase"]
        ibn_abi_shayba = self.corpus.witnesses["wit:ibn-abi-shayba-openiti-arabic-paraphrase"]

        self.assertEqual("work:ibn-sad-tabaqat-badr", ibn_sad.source_work_id)
        self.assertEqual("work:ibn-abi-shayba-musannaf", ibn_abi_shayba.source_work_id)
        self.assertEqual("ar", ibn_sad.language)
        self.assertEqual("ar", ibn_abi_shayba.language)
        self.assertEqual("openiti-arabic-verified-citation-paraphrase", ibn_sad.version)
        self.assertEqual("openiti-arabic-verified-citation-paraphrase", ibn_abi_shayba.version)
        self.assertEqual("rights_safe_paraphrase", ibn_sad.metadata["rights"])
        self.assertEqual("rights_safe_paraphrase", ibn_abi_shayba.metadata["rights"])
        self.assertFalse(ibn_sad.metadata["direct_quote"])
        self.assertFalse(ibn_abi_shayba.metadata["direct_quote"])
        self.assertEqual("2026-06-20", ibn_sad.metadata["verified_date"])
        self.assertEqual("2026-06-20", ibn_abi_shayba.metadata["verified_date"])
        self.assertEqual(IBN_SAD_DEPENDENCY_CAUTION, ibn_sad.metadata["source_dependency_caution"])
        self.assertEqual(IBN_ABI_SHAYBA_CAUTION, ibn_abi_shayba.metadata["method_caution"])

    def test_batch_four_passages_have_openiti_urls_no_bulk_text_and_source_controls(self):
        self.assertTrue(IBN_SAD_PASSAGE_IDS <= set(self.corpus.passages))
        self.assertTrue(IBN_ABI_SHAYBA_PASSAGE_IDS <= set(self.corpus.passages))

        for passage_id in IBN_SAD_PASSAGE_IDS | IBN_ABI_SHAYBA_PASSAGE_IDS:
            passage = self.corpus.passages[passage_id]
            metadata = passage.metadata

            self.assertTrue(passage.text.startswith("Citation-verified paraphrase:"))
            self.assertEqual("rights_safe_paraphrase", metadata["source_text_status"])
            self.assertFalse(metadata["direct_quote"])
            self.assertEqual("OpenITI", metadata["provider"])
            self.assertIn("verified_url", metadata)
            self.assertEqual("2026-06-20", metadata["verified_date"])
            self.assertIn("openiti_uri", metadata)

        for passage_id in IBN_SAD_PASSAGE_IDS:
            self.assertEqual(
                "work:ibn-sad-tabaqat-badr",
                self.corpus.passages[passage_id].metadata["candidate_source_id"],
            )
            self.assertEqual(
                IBN_SAD_DEPENDENCY_CAUTION,
                self.corpus.passages[passage_id].metadata["source_dependency_caution"],
            )

        for passage_id in IBN_ABI_SHAYBA_PASSAGE_IDS:
            self.assertEqual(
                "work:ibn-abi-shayba-musannaf",
                self.corpus.passages[passage_id].metadata["candidate_source_id"],
            )
            self.assertEqual(
                IBN_ABI_SHAYBA_CAUTION,
                self.corpus.passages[passage_id].metadata["method_caution"],
            )

    def test_ibn_sad_claims_preserve_prosopography_and_dependency_controls(self):
        self.assertTrue(IBN_SAD_CLAIM_IDS <= set(self.corpus.claims))

        for claim_id in IBN_SAD_CLAIM_IDS:
            claim = self.corpus.claims[claim_id]
            self.assertEqual("tabaqat_prosopography", claim.qualifiers["source_layer"])
            self.assertEqual(IBN_SAD_DEPENDENCY_CAUTION, claim.qualifiers["source_dependency_caution"])

        prosopography = self.corpus.claims["claim:ibn-sad-badri-prosopography-layer"]
        self.assertEqual("defines_prosopographical_layer", prosopography.predicate)
        self.assertIn("group:badriyyun", prosopography.object_ids)
        self.assertIn("concept:genealogy", prosopography.object_ids)

        dependency = self.corpus.claims["claim:ibn-sad-badri-source-dependency"]
        self.assertEqual("declares_source_dependency", dependency.predicate)
        self.assertIn("source:al_waqidi", dependency.object_ids)
        self.assertIn("source:ibn_ishaq", dependency.object_ids)

    def test_ibn_abi_shayba_claims_keep_event_reports_and_legal_opinion_separate(self):
        self.assertTrue(IBN_ABI_SHAYBA_CLAIM_IDS <= set(self.corpus.claims))

        for claim_id in IBN_ABI_SHAYBA_CLAIM_IDS:
            claim = self.corpus.claims[claim_id]
            self.assertEqual("musannaf_hadith", claim.qualifiers["source_layer"])
            self.assertEqual(IBN_ABI_SHAYBA_CAUTION, claim.qualifiers["method_caution"])

        spoils = self.corpus.claims["claim:ibn-abi-shayba-badr-spoils-dispute"]
        prisoner_policy = self.corpus.claims["claim:ibn-abi-shayba-badr-prisoner-policy-debate"]

        self.assertEqual("event_report_with_quranic_link", spoils.qualifiers["material_type"])
        self.assertEqual("prisoner_policy_report", prisoner_policy.qualifiers["material_type"])
        self.assertEqual("reports_spoils_dispute", spoils.predicate)
        self.assertEqual("reports_prisoner_policy_debate", prisoner_policy.predicate)

    def test_batch_four_assertions_are_seeded_from_verified_openiti_citations(self):
        claim_ids = IBN_SAD_CLAIM_IDS | IBN_ABI_SHAYBA_CLAIM_IDS
        assertions = [
            assertion
            for assertion in self.corpus.assertions.values()
            if assertion.claim_id in claim_ids
        ]

        self.assertEqual(len(claim_ids), len(assertions))
        for assertion in assertions:
            self.assertIn("OpenITI Arabic", assertion.notes)
            self.assertEqual("source-guided-manual-paraphrase", assertion.extraction_method)
            self.assertEqual("seeded", assertion.review_status.value)

        for assertion in assertions:
            if assertion.claim_id in IBN_SAD_CLAIM_IDS:
                self.assertIn("Ibn Sa'd dependency caution", assertion.notes)
            if assertion.claim_id in IBN_ABI_SHAYBA_CLAIM_IDS:
                self.assertIn("Musannaf method caution", assertion.notes)

    def test_source_candidates_and_queue_track_partial_batch_four_ingestion(self):
        candidates = json.loads((FIXTURE_ROOT / "source_candidates.json").read_text(encoding="utf-8"))
        queue = json.loads((FIXTURE_ROOT / "ingestion_queue.json").read_text(encoding="utf-8"))

        for source_id, passage_ids in [
            ("work:ibn-sad-tabaqat-badr", IBN_SAD_PASSAGE_IDS),
            ("work:ibn-abi-shayba-musannaf", IBN_ABI_SHAYBA_PASSAGE_IDS),
        ]:
            candidate = next(
                item
                for item in candidates["source_candidates"]
                if item["id"] == source_id
            )
            queue_item = next(
                item
                for batch in queue["batches"]
                for item in batch["items"]
                if item["source_id"] == source_id
            )

            self.assertEqual("partially_ingested_verified_paraphrases", candidate["ingestion_status"])
            self.assertEqual("architecture_test_completed_with_selected_anchors", queue_item["status"])
            queue_passage_ids = (
                IBN_SAD_COMPLETION_PASSAGE_IDS
                if source_id == "work:ibn-sad-tabaqat-badr"
                else passage_ids
            )

            self.assertEqual(passage_ids, set(candidate["ingested_passage_ids"]))
            self.assertEqual(queue_passage_ids, set(queue_item["ingested_passage_ids"]))

        ibn_abi_shayba_candidate = next(
            item
            for item in candidates["source_candidates"]
            if item["id"] == "work:ibn-abi-shayba-musannaf"
        )
        ibn_abi_shayba_queue_item = next(
            item
            for batch in queue["batches"]
            for item in batch["items"]
            if item["source_id"] == "work:ibn-abi-shayba-musannaf"
        )
        candidate_sections = " ".join(ibn_abi_shayba_candidate["candidate_sections"])
        target_sections = " ".join(ibn_abi_shayba_queue_item["target_sections"])

        self.assertIn("reports 36653-36656", candidate_sections)
        self.assertIn("reports 36658-36670", candidate_sections)
        self.assertIn("reports 36689-36690", candidate_sections)
        self.assertIn("reports 36653-36656", target_sections)
        self.assertIn("reports 36658-36670", target_sections)
        self.assertIn("reports 36689-36690", target_sections)
        self.assertNotIn("39454", candidate_sections)
        self.assertNotIn("39454", target_sections)

        dependencies = {
            item["id"]: item
            for item in queue["graph_modeling_targets"]["source_dependencies"]
        }

        self.assertEqual(
            "partially_supported_by_batch_four_ibn_sad_anchor",
            dependencies["dependency:waqidi-to-ibn-sad"]["status"],
        )
        self.assertEqual(
            ["passage:ibn-sad-badri-prosopography-section"],
            dependencies["dependency:waqidi-to-ibn-sad"]["evidence_passage_ids"],
        )
        self.assertEqual(
            "source_lead_supported_by_batch_eight_internal_dependency_map",
            dependencies["dependency:musa-zuhri-ibn-ishaq"]["status"],
        )
        self.assertEqual(
            ["passage:ibn-sad-badri-prosopography-section"],
            dependencies["dependency:musa-zuhri-ibn-ishaq"]["evidence_passage_ids"],
        )
        self.assertEqual(
            ["claim:ibn-sad-badri-source-dependency"],
            dependencies["dependency:musa-zuhri-ibn-ishaq"]["evidence_claim_ids"],
        )
        self.assertFalse(dependencies["dependency:musa-zuhri-ibn-ishaq"]["usable_as_answer_evidence"])


if __name__ == "__main__":
    unittest.main()
