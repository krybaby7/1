import unittest

from islamic_history_engine.models import SourceFamily
from islamic_history_engine.repository import load_corpus


class BadrSecondBatchIngestionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus = load_corpus("data/badr")

    def test_ibn_hisham_and_tabari_are_loaded_as_classical_sources(self):
        source_works = self.corpus.source_works

        self.assertEqual(
            SourceFamily.CLASSICAL_MUSLIM,
            source_works["work:ibn-hisham-sira-guillaume"].family,
        )
        self.assertEqual(SourceFamily.CLASSICAL_MUSLIM, source_works["work:tabari-history-vol-7"].family)
        self.assertEqual("seerah_maghazi", source_works["work:ibn-hisham-sira-guillaume"].genre)
        self.assertEqual("tarikh", source_works["work:tabari-history-vol-7"].genre)
        self.assertEqual(
            "OpenITI",
            source_works["work:tabari-history-vol-7"].metadata["provider"],
        )

    def test_openiti_witnesses_record_rights_and_version_metadata(self):
        ibn_hisham = self.corpus.witnesses["wit:ibn-hisham-openiti-arabic-paraphrase"]
        tabari = self.corpus.witnesses["wit:tabari-openiti-arabic-paraphrase"]

        self.assertEqual("work:ibn-hisham-sira-guillaume", ibn_hisham.source_work_id)
        self.assertEqual("work:tabari-history-vol-7", tabari.source_work_id)
        self.assertEqual("ar", ibn_hisham.language)
        self.assertEqual("openiti-arabic-verified-citation-paraphrase", tabari.version)
        self.assertEqual("rights_safe_paraphrase", ibn_hisham.metadata["rights"])
        self.assertFalse(tabari.metadata["direct_quote"])
        self.assertIn("0310Tabari.Tarikh.Shamela0009783BK1-ara1", tabari.metadata["openiti_uri"])

    def test_second_batch_passages_have_openiti_urls_and_no_bulk_text(self):
        expected_passages = {
            "passage:ibn-hisham-badr-caravan-cause",
            "passage:ibn-hisham-badr-hubab-wells",
            "passage:ibn-hisham-badr-date-17-ramadan",
            "passage:ibn-hisham-badr-muslim-count-314",
            "passage:tabari-badr-trigger-amr-hadrami",
            "passage:tabari-badr-date-variants",
            "passage:tabari-badr-count-variants",
            "passage:tabari-badr-angels-white-turbans",
        }

        self.assertTrue(expected_passages <= set(self.corpus.passages))
        for passage_id in expected_passages:
            metadata = self.corpus.passages[passage_id].metadata
            self.assertEqual("rights_safe_paraphrase", metadata["source_text_status"])
            self.assertFalse(metadata["direct_quote"])
            self.assertEqual("OpenITI", metadata["provider"])
            self.assertIn("verified_url", metadata)
            self.assertEqual("2026-06-20", metadata["verified_date"])

    def test_second_batch_claims_create_count_date_and_strategy_variants(self):
        claim_ids = set(self.corpus.claims)

        self.assertIn("claim:ibn-hisham-badr-caravan-cause", claim_ids)
        self.assertIn("claim:ibn-hisham-badr-well-control-hubab", claim_ids)
        self.assertIn("claim:ibn-hisham-badr-date-17-ramadan", claim_ids)
        self.assertIn("claim:ibn-hisham-badr-muslim-count-314", claim_ids)
        self.assertIn("claim:tabari-badr-trigger-amr-hadrami", claim_ids)
        self.assertIn("claim:tabari-badr-date-19-ramadan", claim_ids)
        self.assertIn("claim:tabari-badr-date-17-ramadan", claim_ids)
        self.assertIn("claim:tabari-badr-muslim-count-313", claim_ids)
        self.assertIn("claim:tabari-badr-muslim-count-314", claim_ids)
        self.assertIn("claim:tabari-badr-muslim-count-318", claim_ids)
        self.assertIn("claim:tabari-badr-muslim-count-307", claim_ids)
        self.assertIn("claim:tabari-badr-angels-white-turbans", claim_ids)

    def test_second_batch_assertions_are_seeded_from_verified_openiti_citations(self):
        assertion = self.corpus.assertions["assertion:tabari-badr-count-variants-318"]

        self.assertEqual("passage:tabari-badr-count-variants", assertion.passage_id)
        self.assertEqual("claim:tabari-badr-muslim-count-318", assertion.claim_id)
        self.assertEqual("source-guided-manual-paraphrase", assertion.extraction_method)
        self.assertEqual("seeded", assertion.review_status.value)
        self.assertIn("OpenITI", assertion.notes)


if __name__ == "__main__":
    unittest.main()
