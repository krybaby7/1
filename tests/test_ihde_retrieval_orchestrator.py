import os
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock, patch

from islamic_history_engine.agent import AgentMode, ResearchAgent
from islamic_history_engine.graph import ResearchGraph
from islamic_history_engine.llm import build_grounded_prompt_package
from islamic_history_engine.models import SourceFamily, SourceScope
from islamic_history_engine.repository import load_corpus
from islamic_history_engine.retrieval import (
    EmbeddingVectorIndex,
    EmbeddingVectorRetriever,
    EvidencePackageBuilder,
    FieldedLexicalIndex,
    FakeEmbeddingProvider,
    NullVectorRetriever,
    RetrievalOrchestrator,
    SentenceTransformersEmbeddingProvider,
    TfidfVectorIndex,
    TfidfVectorRetriever,
    VectorRetrievalConfigurationError,
    _comparison_cluster_key,
    _contrast_signature,
)
from islamic_history_engine.search import SearchEngine


FIXTURE_ROOT = Path("data/badr")


class RetrievalOrchestratorTests(unittest.TestCase):
    def setUp(self):
        self.corpus = load_corpus(FIXTURE_ROOT)
        self.orchestrator = RetrievalOrchestrator.from_corpus(self.corpus)

    def test_broad_disagreement_question_retrieves_multiple_variant_clusters(self):
        package = self.orchestrator.retrieve(
            "Where do sources disagree or vary about Badr?",
            source_scope=SourceScope.REPORTS,
        )

        self.assertTrue(package.has_evidence)
        self.assertGreaterEqual(len(package.variant_cluster_ids), 2)
        self.assertLessEqual(len(package.direct_records), 24)
        self.assertIn("claim:badr-muslim-count-313", package.claim_ids)
        self.assertIn("claim:ibn-hisham-badr-date-17-ramadan", package.claim_ids)
        self.assertIn("claim:tabari-badr-date-19-ramadan", package.claim_ids)

    def test_planner_resolves_explicit_scope_phrases(self):
        planner = self.orchestrator.planner

        reports_plan = planner.plan("Compare classical reports about Badr")
        self.assertIs(SourceScope.REPORTS, reports_plan.source_scope)
        self.assertEqual(("event:badr",), reports_plan.target_entity_ids)
        self.assertTrue(reports_plan.broad)
        self.assertIs(
            SourceScope.ANALYSIS,
            planner.plan("Compare modern historians on Badr").source_scope,
        )
        self.assertIs(
            SourceScope.BOTH,
            planner.plan("Compare both reports and modern analysis of Badr").source_scope,
        )

    def test_explicit_scope_argument_precedes_query_wording(self):
        plan = self.orchestrator.planner.plan(
            "Compare modern historians on Badr",
            source_scope=SourceScope.REPORTS,
        )

        self.assertIs(SourceScope.REPORTS, plan.source_scope)

    def test_ambiguous_broad_comparison_stops_before_candidate_retrieval(self):
        hybrid = Mock()
        vector = Mock()
        sparse = Mock()
        orchestrator = RetrievalOrchestrator(
            corpus=self.corpus,
            search=self.orchestrator.search,
            graph=self.orchestrator.graph,
            vector_retriever=vector,
            learned_sparse_retriever=sparse,
        )
        orchestrator.hybrid_retriever = hybrid

        package = orchestrator.retrieve("Where do sources disagree or vary about Badr?")

        self.assertTrue(package.plan.clarification_required)
        self.assertFalse(package.has_evidence)
        hybrid.retrieve.assert_not_called()
        vector.retrieve.assert_not_called()
        sparse.retrieve.assert_not_called()

    def test_narrow_or_explicitly_scoped_questions_do_not_clarify(self):
        narrow = self.orchestrator.retrieve("Compare the Muslim force counts at Badr")
        explicit = self.orchestrator.retrieve(
            "Where do classical reports vary about Badr?"
        )

        self.assertFalse(narrow.plan.clarification_required)
        self.assertFalse(explicit.plan.clarification_required)

    def test_retrieval_records_keep_role_scope_cluster_and_anchors_independent(self):
        package = self.orchestrator.retrieve(
            "Compare classical reports about participant counts at Badr",
            source_scope=SourceScope.REPORTS,
        )

        record = next(
            item
            for item in package.direct_records
            if item.assertion_id == "assertion:muslim-1763-muslim-count-319"
        )
        self.assertEqual("direct", record.evidence_role)
        self.assertIs(SourceScope.REPORTS, record.source_scope)
        self.assertTrue(record.variant_cluster_id)
        self.assertIn("hadith", record.citation_anchors)

    def test_scope_filtering_keeps_reports_and_analysis_separate(self):
        reports = self.orchestrator.retrieve(
            "Where do classical reports vary about Badr?",
            source_scope=SourceScope.REPORTS,
        )
        analysis = self.orchestrator.retrieve(
            "Compare modern historians on Badr",
            source_scope=SourceScope.ANALYSIS,
        )

        self.assertTrue(reports.direct_records)
        self.assertTrue(analysis.evidence_records)
        self.assertTrue(
            all(record.source_scope is SourceScope.REPORTS for record in reports.evidence_records)
        )
        self.assertTrue(
            all(record.source_scope is SourceScope.ANALYSIS for record in analysis.evidence_records)
        )

    def test_modern_secondary_analysis_is_not_automatically_a_source_lead(self):
        package = self.orchestrator.retrieve(
            "Compare modern historians on Badr",
            source_scope=SourceScope.ANALYSIS,
        )

        watt = next(
            item
            for item in package.direct_records
            if item.assertion_id == "assertion:watt-badr-caravan-commercial-stakes"
        )
        self.assertEqual("direct", watt.evidence_role)
        self.assertIs(SourceScope.ANALYSIS, watt.source_scope)

    def test_urwa_event_report_stays_direct_but_transmission_proposition_is_source_lead(self):
        direct = self.orchestrator.retrieve(
            "What classical reports describe the trigger of Badr?",
            source_scope=SourceScope.REPORTS,
        )
        leads = self.orchestrator.retrieve(
            "What source leads does the corpus preserve for Urwa?"
        )

        self.assertIn(
            "assertion:tabari-badr-trigger-amr-hadrami",
            [record.assertion_id for record in direct.direct_records],
        )
        self.assertIn(
            "assertion:tabari-badr-isnad-source-variant",
            [record.assertion_id for record in leads.source_lead_records],
        )

    def test_names_and_claim_prose_do_not_create_source_leads(self):
        builder = EvidencePackageBuilder(self.corpus)
        assertion = self.corpus.assertions["assertion:tabari-badr-trigger-amr-hadrami"]
        claim = replace(
            self.corpus.claims[assertion.claim_id],
            text="Urwa and Musa ibn Uqba transmit this direct event report.",
        )

        self.assertFalse(builder._is_source_lead(claim, assertion))

    def test_structured_markers_create_source_leads(self):
        assertion = self.corpus.assertions["assertion:tabari-badr-trigger-amr-hadrami"]
        original_claim = self.corpus.claims[assertion.claim_id]
        passage = self.corpus.passages[assertion.passage_id]
        witness = self.corpus.witnesses[passage.witness_id]
        source_work = self.corpus.source_works[witness.source_work_id]

        cases = [
            replace(original_claim, predicate="declares_source_dependency"),
            replace(original_claim, predicate="frames_source_transmission"),
            replace(original_claim, predicate="preserves_transmission_variant"),
            replace(original_claim, qualifiers={"material_type": "source_lead"}),
            replace(original_claim, qualifiers={"material_type": "source_dependency"}),
            replace(
                original_claim,
                qualifiers={"not_independent_confirmation": True},
            ),
            replace(
                original_claim,
                qualifiers={
                    "source_boundary": "not_independent_direct_event_confirmation"
                },
            ),
        ]
        builder = EvidencePackageBuilder(self.corpus)
        for claim in cases:
            with self.subTest(predicate=claim.predicate, qualifiers=claim.qualifiers):
                self.assertTrue(builder._is_source_lead(claim, assertion))

        self.corpus.source_works[source_work.id] = replace(
            source_work,
            family=SourceFamily.DATASET,
        )
        self.assertTrue(builder._is_source_lead(original_claim, assertion))

    def test_participant_cluster_key_separates_muslim_and_opposing_sides(self):
        muslim = self.corpus.claims["claim:muslim-badr-muslim-count-319"]
        opposing = self.corpus.claims["claim:muslim-badr-enemy-count-1000"]

        self.assertNotEqual(
            _comparison_cluster_key(self.corpus, muslim),
            _comparison_cluster_key(self.corpus, opposing),
        )

    def test_normalized_cluster_key_includes_ibn_sad_muslim_count_and_date_variants(self):
        muslim = self.corpus.claims["claim:muslim-badr-muslim-count-319"]
        ibn_sad = self.corpus.claims["claim:ibn-sad-badr-logistics-and-shares"]
        tabari_date = self.corpus.claims["claim:tabari-badr-date-19-ramadan"]
        ibn_abi_shayba_date = self.corpus.claims[
            "claim:ibn-abi-shayba-badr-date-variants"
        ]

        self.assertEqual(
            _comparison_cluster_key(self.corpus, muslim),
            _comparison_cluster_key(self.corpus, ibn_sad),
        )
        self.assertEqual(
            _comparison_cluster_key(self.corpus, tabari_date),
            _comparison_cluster_key(self.corpus, ibn_abi_shayba_date),
        )

    def test_signature_excludes_provenance_variant_and_cautions(self):
        left = self.corpus.claims["claim:badr-muslim-count-313"]
        right = replace(
            left,
            qualifiers={
                "side": "muslim",
                "source_work": "Different source",
                "source_layer": "hadith",
                "collection": "Collection",
                "transmitter": "Narrator",
                "material_type": "report",
                "variant": "313",
                "variant_cluster": "legacy",
                "rights_caution": "ignored",
                "source_anchor_note": "ignored",
            },
        )

        self.assertEqual(_contrast_signature(left), _contrast_signature(right))

    def test_identical_signatures_are_corroboration_not_variant_clusters(self):
        package = self.orchestrator.retrieve(
            "Where do classical reports disagree or vary about Badr?",
            source_scope=SourceScope.REPORTS,
        )

        self.assertTrue(package.variant_cluster_ids)
        self.assertTrue(
            all(
                len(package.distinct_signatures_by_cluster[cluster_id]) >= 2
                for cluster_id in package.variant_cluster_ids
            )
        )

    def test_each_selected_report_cluster_has_two_distinct_representatives(self):
        package = self.orchestrator.retrieve(
            "Where do classical reports disagree or vary about Badr?",
            source_scope=SourceScope.REPORTS,
        )

        for cluster_id in package.variant_cluster_ids:
            records = [
                record
                for record in package.direct_records
                if record.variant_cluster_id == cluster_id
            ]
            self.assertGreaterEqual(len(records), 2)
            self.assertGreaterEqual(
                len(
                    {
                        _contrast_signature(self.corpus.claims[record.claim_id])
                        for record in records
                    }
                ),
                2,
            )

    def test_broad_report_comparison_excludes_event_singletons(self):
        package = self.orchestrator.retrieve(
            "Where do classical reports disagree or vary about Badr?",
            source_scope=SourceScope.REPORTS,
        )

        self.assertNotIn(
            "assertion:quran-3-123-badr-victory-while-weak",
            package.assertion_ids,
        )

    def test_broad_report_comparison_covers_required_count_date_and_outcome_sources(self):
        package = self.orchestrator.retrieve(
            "Where do classical reports disagree or vary about Badr?",
            source_scope=SourceScope.REPORTS,
        )

        for assertion_id in (
            "assertion:muslim-1763-muslim-count-319",
            "assertion:ibn-sad-badr-logistics-and-shares",
            "assertion:ibn-abi-shayba-badr-date-variants",
            "assertion:tabari-badr-date-19-ramadan",
            "assertion:muslim-1763-seventy-killed-captured",
            "assertion:waqidi-badr-prisoner-count-variants",
        ):
            with self.subTest(assertion_id=assertion_id):
                self.assertIn(assertion_id, package.assertion_ids)

    def test_report_and_both_scope_caps(self):
        reports = self.orchestrator.retrieve(
            "Where do classical reports vary about Badr?",
            source_scope=SourceScope.REPORTS,
        )
        both = self.orchestrator.retrieve(
            "Compare both reports and modern analysis of Badr",
            source_scope=SourceScope.BOTH,
        )

        self.assertLessEqual(
            len(
                [
                    record
                    for record in reports.direct_records
                    if record.source_scope is SourceScope.REPORTS
                ]
            ),
            24,
        )
        self.assertLessEqual(
            len(
                [
                    record
                    for record in both.direct_records
                    if record.source_scope is SourceScope.REPORTS
                ]
            ),
            18,
        )
        self.assertLessEqual(
            len(
                [
                    record
                    for record in both.direct_records
                    if record.source_scope is SourceScope.ANALYSIS
                ]
            ),
            6,
        )

    def test_natural_angel_question_expands_to_source_diverse_evidence(self):
        package = self.orchestrator.retrieve("What evidence mentions angels at Badr?")
        source_work_ids = {
            self.corpus.witnesses[self.corpus.passages[record.passage_id].witness_id].source_work_id
            for record in package.direct_records
        }

        self.assertTrue(package.has_evidence)
        self.assertIn("claim:quran-badr-angelic-reinforcement-1000", package.claim_ids)
        self.assertIn("claim:bukhari-angels-participated-at-badr", package.claim_ids)
        self.assertIn("claim:muslim-badr-angelic-assistance", package.claim_ids)
        self.assertLessEqual(len(package.direct_records), 16)
        self.assertGreaterEqual(len(source_work_ids), 3)

    def test_theme_question_gathers_spoils_prisoners_and_divine_command(self):
        package = self.orchestrator.retrieve(
            "What themes connect spoils, prisoners, and divine command at Badr?"
        )

        self.assertTrue(package.has_evidence)
        self.assertLessEqual(len(package.direct_records), 16)
        self.assertIn("claim:quran-anfal-spoils-assigned-to-allah-and-messenger", package.claim_ids)
        self.assertIn("claim:quran-badr-prisoners-ransom-warning", package.claim_ids)
        self.assertIn("claim:quran-badr-angels-strike-terror", package.claim_ids)

    def test_source_boundary_question_keeps_musa_and_urwa_as_source_leads(self):
        package = self.orchestrator.retrieve(
            "What source leads does the corpus preserve for Musa ibn Uqba and Urwa?"
        )

        self.assertTrue(package.has_evidence)
        self.assertEqual([], [record.assertion_id for record in package.direct_records])
        self.assertLessEqual(len(package.source_lead_records), 12)
        self.assertIn(
            "assertion:ibn-sad-badri-source-dependency",
            [record.assertion_id for record in package.source_lead_records],
        )
        self.assertIn(
            "assertion:tabari-badr-isnad-source-variant",
            [record.assertion_id for record in package.source_lead_records],
        )

    def test_out_of_corpus_question_returns_empty_package(self):
        package = self.orchestrator.retrieve("What does this corpus say about the conquest of Andalusia?")

        self.assertFalse(package.has_evidence)
        self.assertEqual([], package.claim_ids)
        self.assertEqual([], package.evidence_records)


class IndexedLexicalRetrievalTests(unittest.TestCase):
    def setUp(self):
        self.corpus = load_corpus(FIXTURE_ROOT)
        self.orchestrator = RetrievalOrchestrator.from_corpus(self.corpus)

    def test_fielded_index_scores_claim_specific_terms_above_shared_passage_terms(self):
        index = FieldedLexicalIndex.from_corpus(self.corpus)
        plan = self.orchestrator.planner.plan("What evidence mentions khums one fifth spoils at Badr?")

        matches = index.search(plan, limit=10)
        score_by_assertion_id = {match.assertion_id: match.score for match in matches}

        self.assertIn("assertion:quran-8-41-khums", score_by_assertion_id)
        self.assertGreater(
            score_by_assertion_id["assertion:quran-8-41-khums"],
            score_by_assertion_id.get("assertion:quran-8-41-42-armies-caravan", 0.0),
        )

    def test_orchestrator_uses_indexed_route_and_keeps_legacy_lexical_fallback(self):
        package = self.orchestrator.retrieve("What evidence mentions angels at Badr?")
        selected_assertion_ids = set(package.assertion_ids)
        selected_routes = [
            candidate.route
            for candidate in package.candidates
            if candidate.assertion_id in selected_assertion_ids
        ]

        self.assertIn("claim:quran-badr-angelic-reinforcement-1000", package.claim_ids)
        self.assertTrue(
            any("indexed_lexical" in route.split("+") for route in selected_routes)
        )
        self.assertTrue(
            any(
                set(route.split("+"))
                & {"claim_lexical", "passage_lexical", "assertion_lexical"}
                for route in selected_routes
            )
        )

    def test_indexed_route_preserves_source_boundaries_and_out_of_corpus_refusal(self):
        boundary_package = self.orchestrator.retrieve(
            "What source leads does the corpus preserve for Musa ibn Uqba and Urwa?"
        )
        outside_package = self.orchestrator.retrieve(
            "What does this corpus say about the conquest of Andalusia?"
        )

        self.assertEqual([], [record.assertion_id for record in boundary_package.direct_records])
        self.assertIn(
            "assertion:ibn-sad-badri-source-dependency",
            [record.assertion_id for record in boundary_package.source_lead_records],
        )
        self.assertFalse(outside_package.has_evidence)
        self.assertEqual([], outside_package.evidence_records)


class TfidfVectorRetrievalTests(unittest.TestCase):
    def setUp(self):
        self.corpus = load_corpus(FIXTURE_ROOT)
        self.orchestrator = RetrievalOrchestrator.from_corpus(self.corpus)

    def test_tfidf_vector_index_builds_assertion_level_documents(self):
        index = TfidfVectorIndex.from_corpus(self.corpus)
        documents_by_assertion_id = {
            document.assertion_id: document
            for document in index.documents
        }

        self.assertEqual(len(self.corpus.assertions), len(documents_by_assertion_id))
        self.assertIn("assertion:quran-8-9-angels-1000", documents_by_assertion_id)
        document = documents_by_assertion_id["assertion:quran-8-9-angels-1000"]
        self.assertEqual("claim:quran-badr-angelic-reinforcement-1000", document.claim_id)
        self.assertEqual("passage:quran-8-9-angelic-reinforcement", document.passage_id)
        self.assertIn("angel", document.term_counts)
        self.assertIn("reinforcement", document.term_counts)
        self.assertTrue(index.vectors[document.assertion_id])

    def test_tfidf_vector_retriever_returns_vector_route_candidates(self):
        index = TfidfVectorIndex.from_corpus(self.corpus)
        retriever = TfidfVectorRetriever(index)
        plan = self.orchestrator.planner.plan("What evidence reports angelic help at Badr?")

        candidates = list(retriever.retrieve(plan))
        candidate_ids = {candidate.assertion_id for candidate in candidates}

        self.assertTrue(candidates)
        self.assertTrue(all(candidate.route == "vector_tfidf" for candidate in candidates))
        self.assertIn("assertion:quran-8-9-angels-1000", candidate_ids)

    def test_orchestrator_selected_evidence_includes_vector_route_and_lexical_fallback(self):
        package = self.orchestrator.retrieve("What evidence mentions angels at Badr?")
        selected_assertion_ids = set(package.assertion_ids)
        selected_routes = [
            candidate.route
            for candidate in package.candidates
            if candidate.assertion_id in selected_assertion_ids
        ]

        self.assertIn("claim:quran-badr-angelic-reinforcement-1000", package.claim_ids)
        self.assertTrue(
            any("vector_tfidf" in route.split("+") for route in selected_routes)
        )
        self.assertTrue(
            any("indexed_lexical" in route.split("+") for route in selected_routes)
        )
        self.assertTrue(
            any(
                set(route.split("+"))
                & {"claim_lexical", "passage_lexical", "assertion_lexical"}
                for route in selected_routes
            )
        )

    def test_null_vector_retriever_preserves_existing_lexical_behavior(self):
        orchestrator = RetrievalOrchestrator(
            corpus=self.corpus,
            search=SearchEngine(self.corpus),
            graph=ResearchGraph(self.corpus),
            vector_retriever=NullVectorRetriever(),
        )

        package = orchestrator.retrieve("What evidence mentions angels at Badr?")

        self.assertIn("claim:quran-badr-angelic-reinforcement-1000", package.claim_ids)
        self.assertIn("claim:bukhari-angels-participated-at-badr", package.claim_ids)
        self.assertTrue(
            any("indexed_lexical" in candidate.route.split("+") for candidate in package.candidates)
        )
        self.assertFalse(
            any("vector_tfidf" in candidate.route.split("+") for candidate in package.candidates)
        )


class EmbeddingVectorRetrievalTests(unittest.TestCase):
    def setUp(self):
        self.corpus = load_corpus(FIXTURE_ROOT)
        self.orchestrator = RetrievalOrchestrator.from_corpus(self.corpus)

    def test_embedding_vector_index_builds_assertion_level_documents(self):
        provider = FakeEmbeddingProvider(dimensions=48)
        index = EmbeddingVectorIndex.from_corpus(self.corpus, provider)
        documents_by_assertion_id = {
            document.assertion_id: document
            for document in index.documents
        }

        self.assertEqual(len(self.corpus.assertions), len(documents_by_assertion_id))
        self.assertIn("assertion:quran-8-9-angels-1000", documents_by_assertion_id)
        document = documents_by_assertion_id["assertion:quran-8-9-angels-1000"]
        self.assertEqual("claim:quran-badr-angelic-reinforcement-1000", document.claim_id)
        self.assertEqual("passage:quran-8-9-angelic-reinforcement", document.passage_id)
        self.assertTrue(document.text)
        self.assertEqual(48, len(index.vectors[document.assertion_id]))

    def test_fake_embedding_provider_produces_embedding_route_candidates(self):
        provider = FakeEmbeddingProvider(dimensions=48)
        index = EmbeddingVectorIndex.from_corpus(self.corpus, provider)
        retriever = EmbeddingVectorRetriever(index)
        plan = self.orchestrator.planner.plan("What evidence reports angelic help at Badr?")

        candidates = list(retriever.retrieve(plan))
        candidate_ids = {candidate.assertion_id for candidate in candidates}

        self.assertTrue(candidates)
        self.assertTrue(all(candidate.route == "vector_embedding" for candidate in candidates))
        self.assertIn("assertion:quran-8-9-angels-1000", candidate_ids)

    def test_embedding_mode_preserves_source_boundary_and_refusal_behavior(self):
        orchestrator = RetrievalOrchestrator.from_corpus(
            self.corpus,
            vector_mode="embedding",
            embedding_provider=FakeEmbeddingProvider(dimensions=48),
        )

        boundary_package = orchestrator.retrieve(
            "What source leads does the corpus preserve for Musa ibn Uqba and Urwa?"
        )
        outside_package = orchestrator.retrieve(
            "What does this corpus say about the conquest of Andalusia?"
        )
        boundary_candidate_routes = {
            route
            for candidate in boundary_package.candidates
            for route in candidate.route.split("+")
        }

        self.assertEqual([], [record.assertion_id for record in boundary_package.direct_records])
        self.assertIn(
            "assertion:ibn-sad-badri-source-dependency",
            [record.assertion_id for record in boundary_package.source_lead_records],
        )
        self.assertIn("vector_embedding", boundary_candidate_routes)
        self.assertFalse(outside_package.has_evidence)
        self.assertEqual([], outside_package.evidence_records)

    def test_embedding_mode_requires_model_name_without_injected_provider(self):
        with patch.dict(os.environ, {"IHDE_EMBEDDING_MODEL": ""}, clear=False):
            with self.assertRaisesRegex(
                VectorRetrievalConfigurationError,
                "IHDE_EMBEDDING_MODEL is required",
            ):
                RetrievalOrchestrator.from_corpus(self.corpus, vector_mode="embedding")

    def test_sentence_transformers_provider_reports_missing_dependency_cleanly(self):
        original_import = __import__

        def fake_import(name, globals=None, locals=None, fromlist=(), level=0):
            if name == "sentence_transformers":
                raise ModuleNotFoundError("No module named 'sentence_transformers'")
            return original_import(name, globals, locals, fromlist, level)

        with patch("builtins.__import__", side_effect=fake_import):
            with self.assertRaisesRegex(
                VectorRetrievalConfigurationError,
                "sentence-transformers is not installed",
            ):
                SentenceTransformersEmbeddingProvider("local-only-test-model")


class RetrievalOrchestratorAgentIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.corpus = load_corpus(FIXTURE_ROOT)
        self.agent = ResearchAgent.from_corpus(self.corpus)

    def test_agent_uses_orchestrator_for_broad_disagreement_questions(self):
        response = self.agent.answer(
            "Where do sources disagree or vary about Badr?",
            source_scope=SourceScope.REPORTS,
        )

        self.assertEqual(AgentMode.COMPARE, response.mode)
        self.assertEqual("disagreement_map", response.output_type)
        self.assertTrue(response.disagreement_first)
        self.assertIn("claim:badr-muslim-count-313", response.claim_ids)
        self.assertIn("claim:ibn-hisham-badr-date-17-ramadan", response.claim_ids)

    def test_llm_prompt_contains_only_orchestrator_selected_evidence(self):
        response = self.agent.answer("What evidence mentions angels at Badr?")
        package = build_grounded_prompt_package(
            "What evidence mentions angels at Badr?",
            response,
            self.corpus,
        )

        self.assertEqual(
            [record.assertion_id for record in response.evidence_records],
            [item.assertion_id for item in package.evidence_items],
        )
        self.assertNotIn("assertion:quran-8-1-spoils", package.prompt)
        self.assertNotIn("claim:quran-anfal-spoils-assigned-to-allah-and-messenger", package.prompt)


if __name__ == "__main__":
    unittest.main()
