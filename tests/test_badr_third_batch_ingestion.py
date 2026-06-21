import json
import unittest
from pathlib import Path

from islamic_history_engine.models import SourceFamily
from islamic_history_engine.repository import load_corpus


FIXTURE_ROOT = Path("data/badr")
WAQIDI_CAUTION = "waqidi_heavily_criticized_use_for_variant_mapping_not_standalone_proof"
WAQIDI_PASSAGE_IDS = {
    "passage:waqidi-badr-date-17-ramadan",
    "passage:waqidi-badr-caravan-economic-stakes",
    "passage:waqidi-badr-quraysh-count-estimate",
    "passage:waqidi-badr-hubab-wells",
    "passage:waqidi-badr-named-angels",
    "passage:waqidi-badr-prisoners-and-ransom",
}
WAQIDI_COMPLETION_PASSAGE_IDS = WAQIDI_PASSAGE_IDS | {
    "passage:waqidi-badr-scouting-water-carriers",
    "passage:waqidi-badr-single-combat",
    "passage:waqidi-badr-spoils-distribution",
}
WAQIDI_CLAIM_IDS = {
    "claim:waqidi-badr-date-17-ramadan",
    "claim:waqidi-badr-caravan-economic-stakes",
    "claim:waqidi-badr-quraysh-count-900-1000",
    "claim:waqidi-badr-well-control-hubab",
    "claim:waqidi-badr-named-angels",
    "claim:waqidi-badr-prisoner-count-variants",
    "claim:waqidi-badr-prisoner-ransom-choice",
}


class BadrThirdBatchIngestionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus = load_corpus(FIXTURE_ROOT)

    def test_waqidi_openiti_source_is_loaded_with_reliability_metadata(self):
        source_work = self.corpus.source_works["work:waqidi-maghazi-faizer"]

        self.assertEqual(SourceFamily.CLASSICAL_MUSLIM, source_work.family)
        self.assertEqual("maghazi", source_work.genre)
        self.assertEqual("OpenITI", source_work.metadata["provider"])
        self.assertEqual(
            "0207Waqidi.Maghazi.Shamela0023680-ara1",
            source_work.metadata["openiti_uri"],
        )
        self.assertEqual(WAQIDI_CAUTION, source_work.metadata["reliability_caution"])
        self.assertIn("no bulk Arabic or Faizer translation import", source_work.metadata["source_text_policy"])

    def test_waqidi_witness_records_rights_version_and_reliability_caution(self):
        witness = self.corpus.witnesses["wit:waqidi-openiti-arabic-paraphrase"]

        self.assertEqual("work:waqidi-maghazi-faizer", witness.source_work_id)
        self.assertEqual("ar", witness.language)
        self.assertEqual("openiti-arabic-verified-citation-paraphrase", witness.version)
        self.assertEqual("rights_safe_paraphrase", witness.metadata["rights"])
        self.assertFalse(witness.metadata["direct_quote"])
        self.assertEqual("2026-06-20", witness.metadata["verified_date"])
        self.assertEqual(WAQIDI_CAUTION, witness.metadata["reliability_caution"])

    def test_synthetic_waqidi_fixture_is_explicitly_scoped_and_cautioned(self):
        source_work = self.corpus.source_works["work:al-waqidi-maghazi"]
        witness = self.corpus.witnesses["wit:al-waqidi-maghazi-en-sample"]
        passage = self.corpus.passages["passage:waqidi-badr-count"]
        assertion = self.corpus.assertions["assertion:waqidi-count-rounded"]
        claim = self.corpus.claims[assertion.claim_id]

        self.assertEqual("synthetic_fixture_not_verified_source_ingestion", source_work.metadata["fixture_scope"])
        self.assertEqual("synthetic_fixture_not_verified_source_ingestion", witness.metadata["fixture_scope"])
        self.assertEqual("synthetic_fixture_not_verified_source_ingestion", passage.metadata["fixture_scope"])
        self.assertEqual(WAQIDI_CAUTION, source_work.metadata["reliability_caution"])
        self.assertEqual(WAQIDI_CAUTION, witness.metadata["reliability_caution"])
        self.assertEqual(WAQIDI_CAUTION, passage.metadata["reliability_caution"])
        self.assertEqual(WAQIDI_CAUTION, claim.qualifiers["reliability_caution"])
        self.assertIn("Waqidi reliability caution", assertion.notes)

    def test_third_batch_passages_have_openiti_urls_no_bulk_text_and_cautions(self):
        self.assertTrue(WAQIDI_PASSAGE_IDS <= set(self.corpus.passages))
        for passage_id in WAQIDI_PASSAGE_IDS:
            passage = self.corpus.passages[passage_id]
            metadata = passage.metadata

            self.assertTrue(passage.text.startswith("Citation-verified paraphrase:"))
            self.assertEqual("rights_safe_paraphrase", metadata["source_text_status"])
            self.assertFalse(metadata["direct_quote"])
            self.assertEqual("OpenITI", metadata["provider"])
            self.assertIn("verified_url", metadata)
            self.assertEqual("2026-06-20", metadata["verified_date"])
            self.assertEqual("work:waqidi-maghazi-faizer", metadata["candidate_source_id"])
            self.assertEqual("0207Waqidi.Maghazi.Shamela0023680-ara1", metadata["openiti_uri"])
            self.assertEqual(WAQIDI_CAUTION, metadata["reliability_caution"])

    def test_third_batch_claims_add_waqidi_variants_with_cautions(self):
        self.assertTrue(WAQIDI_CLAIM_IDS <= set(self.corpus.claims))
        for claim_id in WAQIDI_CLAIM_IDS:
            claim = self.corpus.claims[claim_id]

            self.assertEqual(WAQIDI_CAUTION, claim.qualifiers["reliability_caution"])
            self.assertEqual("maghazi", claim.qualifiers["source_layer"])

        enemy_claim = self.corpus.claims["claim:waqidi-badr-quraysh-count-900-1000"]
        self.assertEqual("opposing_force", enemy_claim.qualifiers["side"])
        self.assertEqual(["count:900_1000_range"], enemy_claim.object_ids)

    def test_third_batch_assertions_carry_waqidi_caution_notes(self):
        waqidi_assertions = [
            assertion
            for assertion in self.corpus.assertions.values()
            if assertion.claim_id in WAQIDI_CLAIM_IDS
        ]

        self.assertEqual(len(WAQIDI_CLAIM_IDS), len(waqidi_assertions))
        for assertion in waqidi_assertions:
            self.assertIn("Waqidi reliability caution", assertion.notes)
            self.assertIn("OpenITI Arabic", assertion.notes)
            self.assertEqual("source-guided-manual-paraphrase", assertion.extraction_method)
            self.assertEqual("seeded", assertion.review_status.value)

    def test_source_candidate_and_queue_track_partial_waqidi_ingestion(self):
        candidates = json.loads((FIXTURE_ROOT / "source_candidates.json").read_text(encoding="utf-8"))
        queue = json.loads((FIXTURE_ROOT / "ingestion_queue.json").read_text(encoding="utf-8"))

        waqidi_candidate = next(
            item
            for item in candidates["source_candidates"]
            if item["id"] == "work:waqidi-maghazi-faizer"
        )
        waqidi_queue_item = next(
            item
            for batch in queue["batches"]
            for item in batch["items"]
            if item["source_id"] == "work:waqidi-maghazi-faizer"
        )

        self.assertEqual("partially_ingested_verified_paraphrases", waqidi_candidate["ingestion_status"])
        self.assertEqual("architecture_test_completed_with_selected_anchors", waqidi_queue_item["status"])
        self.assertEqual(WAQIDI_PASSAGE_IDS, set(waqidi_candidate["ingested_passage_ids"]))
        self.assertEqual(WAQIDI_COMPLETION_PASSAGE_IDS, set(waqidi_queue_item["ingested_passage_ids"]))


if __name__ == "__main__":
    unittest.main()
