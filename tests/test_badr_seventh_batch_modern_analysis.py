import json
import unittest
from pathlib import Path

from islamic_history_engine.models import SourceFamily
from islamic_history_engine.repository import load_corpus


FIXTURE_ROOT = Path("data/badr")
MODERN_RIGHTS_CAUTION = "copyrighted_modern_academic_claims_only_no_bulk_text_import"
MODERN_SOURCE_IDS = {
    "work:watt-muhammad-at-medina",
    "work:anthony-empires-of-faith",
    "work:crone-meccan-trade",
    "work:rubin-eye-of-beholder",
}
MODERN_WITNESS_IDS = {
    "wit:watt-muhammad-at-medina-ia-ocr-paraphrase",
    "wit:anthony-empires-ucpress-metadata-paraphrase",
    "wit:crone-meccan-trade-public-excerpt-paraphrase",
    "wit:rubin-eye-of-beholder-author-pdf-paraphrase",
}
MODERN_PASSAGE_IDS = {
    "passage:watt-badr-caravan-commercial-stakes",
    "passage:watt-badr-aftermath-total-war",
    "passage:crone-meccan-trade-route-skepticism",
    "passage:crone-meccan-trade-rise-of-islam-watt-critique",
    "passage:anthony-urwa-badr-letter-source-critical",
    "passage:rubin-method-biographical-texts-as-literary-devotion",
    "passage:rubin-badr-furqan-chronological-pattern",
}
MODERN_CLAIM_IDS = {
    "claim:watt-badr-caravan-commercial-stakes",
    "claim:watt-badr-aftermath-total-war",
    "claim:crone-meccan-trade-route-skepticism",
    "claim:crone-trade-explanation-critique-of-watt",
    "claim:anthony-badr-in-urwa-letter-corpus",
    "claim:rubin-biography-literary-devotion-method",
    "claim:rubin-badr-furqan-chronological-pattern",
}
MODERN_SOURCE_BOUNDARY = (
    "modern_academic_secondary_analysis_only; rights_safe_claim_level_paraphrase; "
    "not_primary_event_evidence; use_for_historiography_method_source_criticism_or_interpretive_framing_only; "
    "do_not_merge_with_classical_report_assertions"
)
FORBIDDEN_PRIMARY_EVENT_PREDICATES = {
    "reports_event_date",
    "reports_campaign_trigger",
    "reports_participant_count",
    "reports_battle_outcome_count",
}


class BadrSeventhBatchModernAnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus = load_corpus(FIXTURE_ROOT)

    def test_modern_source_works_are_loaded_with_rights_controls(self):
        self.assertTrue(MODERN_SOURCE_IDS <= set(self.corpus.source_works))

        for source_id in MODERN_SOURCE_IDS:
            source = self.corpus.source_works[source_id]
            metadata = source.metadata

            self.assertEqual(SourceFamily.MODERN_ACADEMIC, source.family)
            self.assertEqual("academic_monograph", source.genre)
            self.assertEqual("batch:badr-04-modern-analysis", metadata["ingestion_batch"])
            self.assertEqual("conversation_batch_7", metadata["prototype_ingestion_wave"])
            self.assertEqual(MODERN_RIGHTS_CAUTION, metadata["rights_caution"])
            self.assertIn("claim-level", metadata["source_text_policy"])
            self.assertIn("no bulk text import", metadata["source_text_policy"])
            self.assertEqual("2026-06-20", metadata["verified_date"])
            self.assertTrue(metadata["verified_urls"])

    def test_modern_witnesses_record_claim_only_rights(self):
        self.assertTrue(MODERN_WITNESS_IDS <= set(self.corpus.witnesses))

        for witness_id in MODERN_WITNESS_IDS:
            witness = self.corpus.witnesses[witness_id]
            metadata = witness.metadata

            self.assertIn(witness.source_work_id, MODERN_SOURCE_IDS)
            self.assertEqual("en", witness.language)
            self.assertEqual("verified-claim-level-paraphrase", witness.version)
            self.assertEqual("copyrighted_claims_only", metadata["rights"])
            self.assertEqual("rights_safe_analytical_paraphrase", metadata["source_text_status"])
            self.assertFalse(metadata["direct_quote"])
            self.assertFalse(metadata["usable_as_primary_event_evidence"])
            self.assertEqual("2026-06-20", metadata["verified_date"])
            self.assertEqual(MODERN_RIGHTS_CAUTION, metadata["rights_caution"])

    def test_modern_passages_are_paraphrase_only_secondary_analysis(self):
        self.assertTrue(MODERN_PASSAGE_IDS <= set(self.corpus.passages))

        for passage_id in MODERN_PASSAGE_IDS:
            passage = self.corpus.passages[passage_id]
            metadata = passage.metadata

            self.assertTrue(passage.text.startswith("Citation-verified analytical paraphrase:"))
            self.assertEqual("rights_safe_analytical_paraphrase", metadata["source_text_status"])
            self.assertFalse(metadata["direct_quote"])
            self.assertTrue(metadata["secondary_analysis"])
            self.assertFalse(metadata["usable_as_primary_event_evidence"])
            self.assertEqual("secondary_analysis", metadata["source_family_role"])
            self.assertEqual(MODERN_RIGHTS_CAUTION, metadata["rights_caution"])
            self.assertIn(metadata["candidate_source_id"], MODERN_SOURCE_IDS)
            self.assertIn("verified_url", metadata)
            self.assertEqual("2026-06-20", metadata["verified_date"])

    def test_modern_claims_preserve_distinct_analytical_layers(self):
        self.assertTrue(MODERN_CLAIM_IDS <= set(self.corpus.claims))

        watt_caravan = self.corpus.claims["claim:watt-badr-caravan-commercial-stakes"]
        watt_aftermath = self.corpus.claims["claim:watt-badr-aftermath-total-war"]
        crone_route = self.corpus.claims["claim:crone-meccan-trade-route-skepticism"]
        crone_watt = self.corpus.claims["claim:crone-trade-explanation-critique-of-watt"]
        anthony = self.corpus.claims["claim:anthony-badr-in-urwa-letter-corpus"]
        rubin_method = self.corpus.claims["claim:rubin-biography-literary-devotion-method"]
        rubin_badr = self.corpus.claims["claim:rubin-badr-furqan-chronological-pattern"]

        self.assertEqual("frames_campaign_trigger_as_caravan_economics", watt_caravan.predicate)
        self.assertIn("concept:meccan_commercial_investment", watt_caravan.object_ids)
        self.assertEqual("modern_academic_analysis", watt_caravan.qualifiers["source_layer"])
        self.assertEqual("modern_academic_analysis", watt_aftermath.qualifiers["source_layer"])
        self.assertIn("concept:total_war", watt_aftermath.object_ids)

        self.assertEqual("revisionist_modern_academic_analysis", crone_route.qualifiers["source_layer"])
        self.assertIn("concept:caravan_cause_skepticism", crone_watt.object_ids)
        self.assertEqual("challenges_trade_based_rise_of_islam_explanation", crone_watt.predicate)

        self.assertEqual("modern_source_critical_method", anthony.qualifiers["source_layer"])
        self.assertIn("source:urwa_ibn_al_zubayr_letters", anthony.object_ids)
        self.assertEqual("narrative_construction_analysis", rubin_method.qualifiers["source_layer"])
        self.assertEqual("narrative_construction_analysis", rubin_badr.qualifiers["source_layer"])
        self.assertIn("concept:furqan", rubin_badr.object_ids)

    def test_modern_claims_and_passages_keep_source_boundaries_explicit(self):
        expected_anchor_scopes = {
            "passage:watt-badr-caravan-commercial-stakes": "badr_specific_secondary_analysis",
            "passage:watt-badr-aftermath-total-war": "badr_specific_secondary_analysis",
            "passage:crone-meccan-trade-route-skepticism": "contextual_trade_revisionism_not_direct_badr_anchor",
            "passage:crone-meccan-trade-rise-of-islam-watt-critique": "contextual_trade_revisionism_not_direct_badr_anchor",
            "passage:anthony-urwa-badr-letter-source-critical": "publisher_metadata_toc_only",
            "passage:rubin-method-biographical-texts-as-literary-devotion": "methodological_not_badr_event_claim",
            "passage:rubin-badr-furqan-chronological-pattern": "chronology_pattern_not_event_date_proof",
        }

        for claim_id in MODERN_CLAIM_IDS:
            claim = self.corpus.claims[claim_id]

            self.assertNotIn(claim.predicate, FORBIDDEN_PRIMARY_EVENT_PREDICATES)
            self.assertEqual(MODERN_SOURCE_BOUNDARY, claim.qualifiers["source_boundary"])

        for passage_id, anchor_scope in expected_anchor_scopes.items():
            passage = self.corpus.passages[passage_id]

            self.assertEqual(anchor_scope, passage.metadata["source_anchor_scope"])

        for claim_id in {
            "claim:crone-meccan-trade-route-skepticism",
            "claim:crone-trade-explanation-critique-of-watt",
        }:
            self.assertEqual(
                "contextual_trade_revisionism_not_direct_badr_anchor_unless_badr_specific_passage_verified",
                self.corpus.claims[claim_id].qualifiers["contextual_caution"],
            )

    def test_modern_assertions_are_seeded_from_verified_public_anchors(self):
        assertions = [
            assertion
            for assertion in self.corpus.assertions.values()
            if assertion.claim_id in MODERN_CLAIM_IDS
        ]

        self.assertEqual(len(MODERN_CLAIM_IDS), len(assertions))
        for assertion in assertions:
            self.assertEqual("source-guided-manual-paraphrase", assertion.extraction_method)
            self.assertEqual("seeded", assertion.review_status.value)
            self.assertIn("copyrighted modern work caution", assertion.notes)
            self.assertIn("rights-safe analytical paraphrase", assertion.notes)

    def test_source_candidates_queue_and_graph_targets_track_batch_seven(self):
        candidates = json.loads((FIXTURE_ROOT / "source_candidates.json").read_text(encoding="utf-8"))
        queue = json.loads((FIXTURE_ROOT / "ingestion_queue.json").read_text(encoding="utf-8"))
        candidates_by_id = {item["id"]: item for item in candidates["source_candidates"]}
        batch_seven = next(batch for batch in queue["batches"] if batch["id"] == "batch:badr-04-modern-analysis")
        queue_by_source = {item["source_id"]: item for item in batch_seven["items"]}

        expected_passages = {
            "work:watt-muhammad-at-medina": {
                "passage:watt-badr-caravan-commercial-stakes",
                "passage:watt-badr-aftermath-total-war",
            },
            "work:anthony-empires-of-faith": {
                "passage:anthony-urwa-badr-letter-source-critical",
            },
            "work:crone-meccan-trade": {
                "passage:crone-meccan-trade-route-skepticism",
                "passage:crone-meccan-trade-rise-of-islam-watt-critique",
            },
            "work:rubin-eye-of-beholder": {
                "passage:rubin-method-biographical-texts-as-literary-devotion",
                "passage:rubin-badr-furqan-chronological-pattern",
            },
        }

        for source_id, passage_ids in expected_passages.items():
            candidate = candidates_by_id[source_id]
            queue_item = queue_by_source[source_id]

            self.assertEqual("partially_ingested_verified_paraphrases", candidate["ingestion_status"])
            self.assertEqual("architecture_test_completed_with_selected_anchors", queue_item["status"])
            self.assertEqual(passage_ids, set(candidate["ingested_passage_ids"]))
            self.assertEqual(passage_ids, set(queue_item["ingested_passage_ids"]))
            self.assertEqual("2026-06-20", candidate["verified_date"])
            self.assertEqual("2026-06-20", queue_item["verified_date"])

        disagreements = {
            item["id"]: item
            for item in queue["graph_modeling_targets"]["disagreements"]
        }
        dependencies = {
            item["id"]: item
            for item in queue["graph_modeling_targets"]["source_dependencies"]
        }
        framings = {
            item["id"]: item
            for item in queue["graph_modeling_targets"]["genre_framings"]
        }

        self.assertEqual(
            "architecture_test_completed_with_selected_anchors",
            disagreements["disagreement:caravan-cause"]["status"],
        )
        self.assertEqual(
            [
                "claim:ibn-hisham-badr-caravan-cause",
                "claim:tabari-badr-trigger-amr-hadrami",
                "claim:watt-badr-caravan-commercial-stakes",
                "claim:crone-trade-explanation-critique-of-watt",
            ],
            disagreements["disagreement:caravan-cause"]["evidence_claim_ids"],
        )
        self.assertIn("dependency:urwa-letters-sira-maghazi", dependencies)
        self.assertEqual(
            "partially_supported_by_batch_seven_anthony_anchor",
            dependencies["dependency:urwa-letters-sira-maghazi"]["status"],
        )
        self.assertIn(
            "claim:anthony-badr-in-urwa-letter-corpus",
            framings["framing:modern-academic-source-critical"]["evidence_claim_ids"],
        )


if __name__ == "__main__":
    unittest.main()
