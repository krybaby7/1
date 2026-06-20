import unittest

from islamic_history_engine.models import SourceFamily
from islamic_history_engine.repository import load_corpus


class BadrFirstBatchIngestionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus = load_corpus("data/badr")

    def test_quran_bukhari_and_muslim_are_loaded_as_real_sources(self):
        source_works = self.corpus.source_works

        self.assertEqual(SourceFamily.SCRIPTURE, source_works["work:quran"].family)
        self.assertEqual(SourceFamily.CLASSICAL_MUSLIM, source_works["work:sahih-bukhari"].family)
        self.assertEqual(SourceFamily.CLASSICAL_MUSLIM, source_works["work:sahih-muslim"].family)
        self.assertEqual("quran", source_works["work:quran"].genre)
        self.assertEqual("hadith", source_works["work:sahih-bukhari"].genre)

    def test_verified_paraphrase_witnesses_record_rights_and_provider_metadata(self):
        quran_witness = self.corpus.witnesses["wit:quran-com-verified-paraphrase"]
        bukhari_witness = self.corpus.witnesses["wit:sunnah-bukhari-verified-paraphrase"]
        muslim_witness = self.corpus.witnesses["wit:sunnah-muslim-verified-paraphrase"]

        self.assertEqual("work:quran", quran_witness.source_work_id)
        self.assertEqual("verified-citation-paraphrase", quran_witness.version)
        self.assertEqual("Quran.com", quran_witness.metadata["provider"])
        self.assertEqual("rights_safe_paraphrase", quran_witness.metadata["rights"])
        self.assertEqual("Sunnah.com", bukhari_witness.metadata["provider"])
        self.assertEqual("Sunnah.com", muslim_witness.metadata["provider"])

    def test_passages_have_verified_urls_and_are_not_verbatim_bulk_imports(self):
        expected_passages = {
            "passage:quran-3-123-badr-victory",
            "passage:quran-8-1-spoils",
            "passage:quran-8-9-angelic-reinforcement",
            "passage:quran-8-41-42-spoils-caravan-position",
            "passage:bukhari-3953-badr-supplication",
            "passage:bukhari-3992-badr-warriors-angels",
            "passage:bukhari-3995-gabriel-at-badr",
            "passage:muslim-1763-badr-counts-prisoners",
        }

        self.assertTrue(expected_passages <= set(self.corpus.passages))
        for passage_id in expected_passages:
            metadata = self.corpus.passages[passage_id].metadata
            self.assertEqual("rights_safe_paraphrase", metadata["source_text_status"])
            self.assertFalse(metadata["direct_quote"])
            self.assertIn("provider", metadata)
            self.assertIn("verified_url", metadata)
            self.assertEqual("2026-06-20", metadata["verified_date"])

    def test_first_batch_claims_cover_scripture_hadith_and_disagreement_targets(self):
        claim_ids = set(self.corpus.claims)

        self.assertIn("claim:quran-badr-victory-while-weak", claim_ids)
        self.assertIn("claim:quran-anfal-spoils-assigned-to-allah-and-messenger", claim_ids)
        self.assertIn("claim:quran-badr-angelic-reinforcement-1000", claim_ids)
        self.assertIn("claim:quran-badr-day-armies-met-caravan-below", claim_ids)
        self.assertIn("claim:bukhari-badr-warriors-among-best-muslims", claim_ids)
        self.assertIn("claim:bukhari-angels-participated-at-badr", claim_ids)
        self.assertIn("claim:bukhari-gabriel-equipped-at-badr", claim_ids)
        self.assertIn("claim:muslim-badr-muslim-count-319", claim_ids)
        self.assertIn("claim:muslim-badr-enemy-count-1000", claim_ids)
        self.assertIn("claim:muslim-badr-seventy-killed-seventy-captured", claim_ids)
        self.assertIn("claim:muslim-badr-prisoner-ransom-debate", claim_ids)

    def test_assertions_are_seeded_from_verified_citations(self):
        assertion = self.corpus.assertions["assertion:muslim-1763-muslim-count-319"]

        self.assertEqual("passage:muslim-1763-badr-counts-prisoners", assertion.passage_id)
        self.assertEqual("claim:muslim-badr-muslim-count-319", assertion.claim_id)
        self.assertEqual("source-guided-manual-paraphrase", assertion.extraction_method)
        self.assertEqual("seeded", assertion.review_status.value)
        self.assertIn("Sunnah.com", assertion.notes)


if __name__ == "__main__":
    unittest.main()
