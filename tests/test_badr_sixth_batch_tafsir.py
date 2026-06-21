import json
import unittest
from pathlib import Path

from islamic_history_engine.models import SourceFamily
from islamic_history_engine.repository import load_corpus


FIXTURE_ROOT = Path("data/badr")
IBN_KATHIR_CAUTION = "late_classical_tafsir_synthesis_links_verses_hadith_and_sira_reports"
TABARI_TAFSIR_CAUTION = "classical_tafsir_variant_compilation_preserve_competing_reports"
IBN_KATHIR_PASSAGE_IDS = {
    "passage:ibn-kathir-anfal-spoils-badr",
    "passage:ibn-kathir-badr-angel-reinforcement-harmonization",
    "passage:ibn-kathir-badr-dust-throwing-divine-agency",
    "passage:ibn-kathir-badr-day-of-furqan-geography",
}
TABARI_TAFSIR_PASSAGE_IDS = {
    "passage:tabari-tafsir-anfal-spoils-variants",
    "passage:tabari-tafsir-badr-angel-reinforcement-limit",
    "passage:tabari-tafsir-badr-dust-throwing-divine-agency",
    "passage:tabari-tafsir-badr-day-of-furqan-geography",
}
IBN_KATHIR_CLAIM_IDS = {
    "claim:ibn-kathir-anfal-badr-spoils",
    "claim:ibn-kathir-badr-angel-numbers-harmonized",
    "claim:ibn-kathir-badr-dust-divine-agency",
    "claim:ibn-kathir-badr-furqan-geography",
}
TABARI_TAFSIR_CLAIM_IDS = {
    "claim:tabari-tafsir-anfal-spoils-variants",
    "claim:tabari-tafsir-badr-angel-count-limited-to-1000",
    "claim:tabari-tafsir-badr-dust-divine-agency",
    "claim:tabari-tafsir-badr-furqan-geography",
}


class BadrSixthBatchTafsirTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus = load_corpus(FIXTURE_ROOT)

    def test_tafsir_source_works_are_loaded_with_openiti_version_metadata(self):
        ibn_kathir = self.corpus.source_works["work:tafsir-ibn-kathir"]
        tabari = self.corpus.source_works["work:tabari-tafsir-q8"]

        self.assertEqual(SourceFamily.LATER_MUSLIM, ibn_kathir.family)
        self.assertEqual(SourceFamily.CLASSICAL_MUSLIM, tabari.family)
        self.assertEqual("tafsir", ibn_kathir.genre)
        self.assertEqual("tafsir", tabari.genre)
        self.assertEqual("OpenITI", ibn_kathir.metadata["provider"])
        self.assertEqual("OpenITI", tabari.metadata["provider"])
        self.assertEqual(
            "0774IbnKathir.TafsirQuran.Tafsir01007-ara7",
            ibn_kathir.metadata["openiti_uri"],
        )
        self.assertEqual(
            "0310Tabari.JamicBayan.Tafsir01001-ara1",
            tabari.metadata["openiti_uri"],
        )
        self.assertEqual("batch:badr-03-tafsir-framing", ibn_kathir.metadata["ingestion_batch"])
        self.assertEqual("batch:badr-03-tafsir-framing", tabari.metadata["ingestion_batch"])
        self.assertEqual("conversation_batch_6", ibn_kathir.metadata["prototype_ingestion_wave"])
        self.assertEqual("conversation_batch_6", tabari.metadata["prototype_ingestion_wave"])
        self.assertEqual(IBN_KATHIR_CAUTION, ibn_kathir.metadata["tafsir_method_caution"])
        self.assertEqual(TABARI_TAFSIR_CAUTION, tabari.metadata["tafsir_method_caution"])
        self.assertIn("no bulk Arabic", ibn_kathir.metadata["source_text_policy"])
        self.assertIn("no bulk Arabic", tabari.metadata["source_text_policy"])

    def test_tafsir_witnesses_record_rights_versions_and_method_cautions(self):
        ibn_kathir = self.corpus.witnesses["wit:ibn-kathir-openiti-arabic-paraphrase"]
        tabari = self.corpus.witnesses["wit:tabari-tafsir-openiti-arabic-paraphrase"]

        self.assertEqual("work:tafsir-ibn-kathir", ibn_kathir.source_work_id)
        self.assertEqual("work:tabari-tafsir-q8", tabari.source_work_id)
        self.assertEqual("ar", ibn_kathir.language)
        self.assertEqual("ar", tabari.language)
        self.assertEqual("openiti-arabic-verified-citation-paraphrase", ibn_kathir.version)
        self.assertEqual("openiti-arabic-verified-citation-paraphrase", tabari.version)
        self.assertEqual("rights_safe_paraphrase", ibn_kathir.metadata["rights"])
        self.assertEqual("rights_safe_paraphrase", tabari.metadata["rights"])
        self.assertFalse(ibn_kathir.metadata["direct_quote"])
        self.assertFalse(tabari.metadata["direct_quote"])
        self.assertEqual("2026-06-20", ibn_kathir.metadata["verified_date"])
        self.assertEqual("2026-06-20", tabari.metadata["verified_date"])
        self.assertEqual(IBN_KATHIR_CAUTION, ibn_kathir.metadata["tafsir_method_caution"])
        self.assertEqual(TABARI_TAFSIR_CAUTION, tabari.metadata["tafsir_method_caution"])

    def test_tafsir_passages_have_openiti_urls_no_bulk_text_and_verse_anchors(self):
        self.assertTrue(IBN_KATHIR_PASSAGE_IDS <= set(self.corpus.passages))
        self.assertTrue(TABARI_TAFSIR_PASSAGE_IDS <= set(self.corpus.passages))

        for passage_id in IBN_KATHIR_PASSAGE_IDS | TABARI_TAFSIR_PASSAGE_IDS:
            passage = self.corpus.passages[passage_id]
            metadata = passage.metadata

            self.assertTrue(passage.text.startswith("Citation-verified paraphrase:"))
            self.assertEqual("rights_safe_paraphrase", metadata["source_text_status"])
            self.assertFalse(metadata["direct_quote"])
            self.assertEqual("OpenITI", metadata["provider"])
            self.assertIn("verified_url", metadata)
            self.assertEqual("2026-06-20", metadata["verified_date"])
            self.assertIn("openiti_uri", metadata)
            self.assertIn("quran_refs", metadata)

        for passage_id in IBN_KATHIR_PASSAGE_IDS:
            passage = self.corpus.passages[passage_id]
            self.assertEqual("work:tafsir-ibn-kathir", passage.metadata["candidate_source_id"])
            self.assertEqual(IBN_KATHIR_CAUTION, passage.metadata["tafsir_method_caution"])

        for passage_id in TABARI_TAFSIR_PASSAGE_IDS:
            passage = self.corpus.passages[passage_id]
            self.assertEqual("work:tabari-tafsir-q8", passage.metadata["candidate_source_id"])
            self.assertEqual(TABARI_TAFSIR_CAUTION, passage.metadata["tafsir_method_caution"])

        ibn_kathir_geography = self.corpus.passages["passage:ibn-kathir-badr-day-of-furqan-geography"]
        self.assertEqual(["8:41", "8:42"], ibn_kathir_geography.metadata["quran_refs"])

    def test_tafsir_claims_preserve_synthesis_vs_variant_compilation_methods(self):
        self.assertTrue(IBN_KATHIR_CLAIM_IDS <= set(self.corpus.claims))
        self.assertTrue(TABARI_TAFSIR_CLAIM_IDS <= set(self.corpus.claims))

        for claim_id in IBN_KATHIR_CLAIM_IDS:
            claim = self.corpus.claims[claim_id]
            self.assertEqual("tafsir_synthesis", claim.qualifiers["source_layer"])
            self.assertEqual(IBN_KATHIR_CAUTION, claim.qualifiers["tafsir_method_caution"])

        for claim_id in TABARI_TAFSIR_CLAIM_IDS:
            claim = self.corpus.claims[claim_id]
            self.assertEqual("tafsir_variant_compilation", claim.qualifiers["source_layer"])
            self.assertEqual(TABARI_TAFSIR_CAUTION, claim.qualifiers["tafsir_method_caution"])

        ibn_kathir_angels = self.corpus.claims["claim:ibn-kathir-badr-angel-numbers-harmonized"]
        tabari_angels = self.corpus.claims["claim:tabari-tafsir-badr-angel-count-limited-to-1000"]
        ibn_kathir_geography = self.corpus.claims["claim:ibn-kathir-badr-furqan-geography"]

        self.assertEqual("harmonizes_angelic_reinforcement_numbers", ibn_kathir_angels.predicate)
        self.assertIn("count:1000", tabari_angels.object_ids)
        self.assertNotIn("count:5000", tabari_angels.object_ids)
        self.assertEqual(["8:41", "8:42"], ibn_kathir_geography.qualifiers["quran_refs"])

    def test_tafsir_assertions_are_seeded_from_verified_openiti_citations(self):
        claim_ids = IBN_KATHIR_CLAIM_IDS | TABARI_TAFSIR_CLAIM_IDS
        assertions = [
            assertion
            for assertion in self.corpus.assertions.values()
            if assertion.claim_id in claim_ids
        ]

        self.assertEqual(len(claim_ids), len(assertions))
        for assertion in assertions:
            self.assertIn("OpenITI Arabic", assertion.notes)
            self.assertIn("tafsir method caution", assertion.notes)
            self.assertEqual("source-guided-manual-paraphrase", assertion.extraction_method)
            self.assertEqual("seeded", assertion.review_status.value)

    def test_source_candidates_queue_and_dependency_targets_track_batch_six(self):
        candidates = json.loads((FIXTURE_ROOT / "source_candidates.json").read_text(encoding="utf-8"))
        queue = json.loads((FIXTURE_ROOT / "ingestion_queue.json").read_text(encoding="utf-8"))

        expected = [
            ("work:tafsir-ibn-kathir", IBN_KATHIR_PASSAGE_IDS),
            ("work:tabari-tafsir-q8", TABARI_TAFSIR_PASSAGE_IDS),
        ]

        for source_id, passage_ids in expected:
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
            self.assertEqual(passage_ids, set(candidate["ingested_passage_ids"]))
            self.assertEqual(passage_ids, set(queue_item["ingested_passage_ids"]))
            self.assertEqual("2026-06-20", candidate["verified_date"])
            self.assertEqual("2026-06-20", queue_item["verified_date"])

        dependencies = {
            item["id"]: item
            for item in queue["graph_modeling_targets"]["source_dependencies"]
        }
        disagreements = {
            item["id"]: item
            for item in queue["graph_modeling_targets"]["disagreements"]
        }

        self.assertEqual(
            "partially_supported_by_batch_six_tafsir_anchors",
            dependencies["dependency:tabari-transmission-hub"]["status"],
        )
        self.assertEqual(
            "partially_supported_by_batch_six_tafsir_anchors",
            dependencies["dependency:later-synthesis-tabari-ibn-kathir"]["status"],
        )
        self.assertIn(
            "passage:tabari-tafsir-anfal-spoils-variants",
            dependencies["dependency:tabari-transmission-hub"]["evidence_passage_ids"],
        )
        self.assertIn(
            "passage:ibn-kathir-badr-angel-reinforcement-harmonization",
            dependencies["dependency:later-synthesis-tabari-ibn-kathir"]["evidence_passage_ids"],
        )
        self.assertEqual(
            "architecture_test_completed_with_selected_anchors",
            disagreements["disagreement:angels-at-badr"]["status"],
        )
        self.assertEqual(
            [
                "claim:quran-badr-angelic-reinforcement-1000",
                "claim:quran-badr-angelic-reinforcement-3000-5000",
                "claim:quran-badr-angels-strike-terror",
                "claim:bukhari-angels-participated-at-badr",
                "claim:bukhari-gabriel-equipped-at-badr",
                "claim:muslim-badr-angelic-assistance",
                "claim:waqidi-badr-named-angels",
                "claim:tabari-tafsir-badr-angel-count-limited-to-1000",
                "claim:ibn-kathir-badr-angel-numbers-harmonized",
            ],
            disagreements["disagreement:angels-at-badr"]["evidence_claim_ids"],
        )
        self.assertEqual(
            [
                "assertion:quran-8-9-angels-1000",
                "assertion:quran-badr-angelic-reinforcement-3000-5000",
                "assertion:quran-badr-angels-strike-terror",
                "assertion:bukhari-3992-angels-participated",
                "assertion:bukhari-3995-gabriel-equipped",
                "assertion:muslim-badr-angelic-assistance",
                "assertion:waqidi-badr-named-angels",
                "assertion:tabari-tafsir-badr-angel-count-limited-to-1000",
                "assertion:ibn-kathir-badr-angel-numbers-harmonized",
            ],
            disagreements["disagreement:angels-at-badr"]["evidence_assertion_ids"],
        )


if __name__ == "__main__":
    unittest.main()
