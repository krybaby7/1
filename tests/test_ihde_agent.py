import unittest
from dataclasses import replace
from pathlib import Path

from islamic_history_engine.agent import (
    AgentEvidenceRecord,
    AgentMode,
    AgentResponse,
    ResearchAgent,
    classify_query,
)
from islamic_history_engine.models import (
    Assertion,
    AssertionType,
    Claim,
    ReviewStatus,
    SourceScope,
)
from islamic_history_engine.render import render_response
from islamic_history_engine.repository import load_corpus


FIXTURE_ROOT = Path("data/badr")


class ResearchAgentTests(unittest.TestCase):
    def setUp(self):
        self.corpus = load_corpus(FIXTURE_ROOT)
        self.agent = ResearchAgent.from_corpus(self.corpus)

    def test_unscoped_broad_comparison_returns_clarification_without_evidence(self):
        response = self.agent.answer("Where do sources disagree or vary about Badr?")

        self.assertEqual("clarification_required", response.output_type)
        self.assertEqual([], response.evidence_records)
        self.assertEqual(
            [SourceScope.REPORTS, SourceScope.ANALYSIS, SourceScope.BOTH],
            response.clarification_options,
        )

    def test_answer_mode_retrieves_evidence_before_answering(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("What do sources say about the Muslim force count at Badr?")

        self.assertEqual(AgentMode.ANSWER, response.mode)
        self.assertIn("passage:ibn-ishaq-badr-count", response.evidence_passage_ids)
        self.assertIn("Muslim force", response.summary)

    def test_answer_mode_includes_assertion_evidence_records(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("What is the Muslim force count at Badr?")

        self.assertEqual("grounded_answer", response.output_type)
        self.assertEqual(
            response.evidence_passage_ids,
            sorted({record.passage_id for record in response.evidence_records}),
        )
        self.assertEqual(
            response.claim_ids,
            sorted({record.claim_id for record in response.evidence_records}),
        )
        record = next(
            record
            for record in response.evidence_records
            if record.assertion_id == "assertion:ibn-ishaq-count-313"
        )
        self.assertEqual("claim:badr-muslim-count-313", record.claim_id)
        self.assertEqual("passage:ibn-ishaq-badr-count", record.passage_id)
        self.assertEqual(AssertionType.SUPPORTS, record.assertion_type)
        self.assertEqual(0.95, record.confidence)
        self.assertEqual(ReviewStatus.REVIEWED, record.review_status)

    def test_answer_mode_refuses_mecca_force_count(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("What do sources say about the Muslim force count at Mecca?")

        self.assertEqual(AgentMode.ANSWER, response.mode)
        self.assertEqual("insufficient_evidence", response.output_type)
        self.assertEqual([], response.claim_ids)
        self.assertEqual([], response.evidence_passage_ids)

    def test_answer_mode_refuses_mecca_angelic_support(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("What do sources say about angelic support at Mecca?")

        self.assertEqual(AgentMode.ANSWER, response.mode)
        self.assertEqual("insufficient_evidence", response.output_type)
        self.assertEqual([], response.claim_ids)
        self.assertEqual([], response.evidence_passage_ids)

    def test_answer_mode_accepts_supported_is_phrasing(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("What is the Muslim force count at Badr?")

        self.assertEqual(AgentMode.ANSWER, response.mode)
        self.assertEqual("grounded_answer", response.output_type)
        self.assertIn("claim:badr-muslim-count-313", response.claim_ids)
        self.assertIn("Muslim force", response.summary)

    def test_answer_mode_accepts_how_many_muslim_troops_at_badr(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("How many Muslim troops were at Badr?")

        self.assertEqual(AgentMode.ANSWER, response.mode)
        self.assertEqual("grounded_answer", response.output_type)
        self.assertIn("claim:badr-muslim-count-313", response.claim_ids)
        self.assertIn("claim:badr-muslim-count-rounded-larger", response.claim_ids)
        self.assertIn("passage:ibn-ishaq-badr-count", response.evidence_passage_ids)
        self.assertIn("passage:waqidi-badr-count", response.evidence_passage_ids)

    def test_answer_mode_treats_muslims_as_muslim_side_count_query(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("How many Muslims were at Badr?")

        self.assertEqual(AgentMode.ANSWER, response.mode)
        self.assertEqual("grounded_answer", response.output_type)
        self.assertIn("claim:badr-muslim-count-313", response.claim_ids)
        self.assertIn("claim:muslim-badr-muslim-count-319", response.claim_ids)
        self.assertNotIn("claim:muslim-badr-enemy-count-1000", response.claim_ids)

    def test_answer_mode_treats_non_muslim_count_as_opposing_side_query(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("How many non-Muslim troops were at Badr?")

        self.assertEqual(AgentMode.ANSWER, response.mode)
        self.assertEqual("grounded_answer", response.output_type)
        self.assertEqual(
            [
                "claim:muslim-badr-enemy-count-1000",
                "claim:waqidi-badr-quraysh-count-900-1000",
            ],
            response.claim_ids,
        )

    def test_answer_mode_accepts_muslim_army_size_at_badr(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("What was the size of the Muslim army at Badr?")

        self.assertEqual(AgentMode.ANSWER, response.mode)
        self.assertEqual("grounded_answer", response.output_type)
        self.assertIn("claim:badr-muslim-count-313", response.claim_ids)
        self.assertIn("claim:badr-muslim-count-rounded-larger", response.claim_ids)
        self.assertIn("passage:ibn-ishaq-badr-count", response.evidence_passage_ids)
        self.assertIn("passage:waqidi-badr-count", response.evidence_passage_ids)

    def test_answer_mode_refuses_ambiguous_count_at_badr(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("What count do sources report at Badr?")

        self.assertEqual(AgentMode.ANSWER, response.mode)
        self.assertEqual("insufficient_evidence", response.output_type)
        self.assertEqual([], response.claim_ids)
        self.assertNotIn("claim:badr-angelic-support-motif", response.claim_ids)
        self.assertEqual([], response.evidence_passage_ids)

    def test_answer_mode_refuses_ambiguous_number_at_badr(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("What is the number at Badr?")

        self.assertEqual(AgentMode.ANSWER, response.mode)
        self.assertEqual("insufficient_evidence", response.output_type)
        self.assertEqual([], response.claim_ids)
        self.assertEqual([], response.evidence_passage_ids)

    def test_compare_mode_maps_disagreement_before_ranking(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("Compare the Muslim participant count reports for Badr")

        self.assertEqual(AgentMode.COMPARE, response.mode)
        self.assertTrue(response.disagreement_first)
        self.assertIn("claim:badr-muslim-count-313", response.claim_ids)
        self.assertIn("claim:badr-muslim-count-rounded-larger", response.claim_ids)
        self.assertEqual(
            response.evidence_passage_ids,
            sorted({record.passage_id for record in response.evidence_records}),
        )
        self.assertTrue(response.evidence_records)
        self.assertEqual(
            {AssertionType.SUPPORTS},
            {record.assertion_type for record in response.evidence_records},
        )

    def test_compare_mode_uses_only_support_like_assertions_for_evidence(self):
        corpus = load_corpus(FIXTURE_ROOT)
        assertion = Assertion(
            id="assertion:test-count-mention-on-modern-passage",
            passage_id="passage:modern-badr-variant",
            claim_id="claim:badr-muslim-count-313",
            assertion_type=AssertionType.MENTIONS,
            confidence=0.7,
            extraction_method="test",
            review_status=ReviewStatus.REVIEWED,
        )
        agent = ResearchAgent.from_corpus(
            replace(
                corpus,
                assertions={**corpus.assertions, assertion.id: assertion},
            )
        )

        response = agent.answer("Compare the Muslim participant count reports for Badr")

        self.assertEqual(AgentMode.COMPARE, response.mode)
        self.assertEqual("disagreement_map", response.output_type)
        self.assertIn("passage:ibn-ishaq-badr-count", response.evidence_passage_ids)
        self.assertIn("passage:waqidi-badr-count", response.evidence_passage_ids)
        self.assertNotIn("passage:modern-badr-variant", response.evidence_passage_ids)
        self.assertNotIn(assertion.id, [record.assertion_id for record in response.evidence_records])

    def test_compare_mode_excludes_count_claims_without_support_like_evidence(self):
        corpus = load_corpus(FIXTURE_ROOT)
        claim = Claim(
            id="claim:badr-muslim-count-mentioned-only",
            text="A source mentions a participant count for the Muslim force at Badr.",
            subject_ids=["event:badr"],
            predicate="reports_participant_count",
            object_ids=["count:999"],
            qualifiers={"side": "muslim"},
        )
        assertion = Assertion(
            id="assertion:test-count-mentions-only",
            passage_id="passage:modern-badr-variant",
            claim_id=claim.id,
            assertion_type=AssertionType.MENTIONS,
            confidence=0.77,
            extraction_method="test",
            review_status=ReviewStatus.REVIEWED,
        )
        agent = ResearchAgent.from_corpus(
            replace(
                corpus,
                claims={**corpus.claims, claim.id: claim},
                assertions={**corpus.assertions, assertion.id: assertion},
            )
        )

        response = agent.answer("Compare the participant count reports for Badr")

        self.assertEqual("disagreement_map", response.output_type)
        self.assertNotIn(claim.id, response.claim_ids)
        self.assertNotIn(assertion.id, [record.assertion_id for record in response.evidence_records])
        self.assertNotIn("passage:modern-badr-variant", response.evidence_passage_ids)

    def test_compare_mode_requires_two_support_backed_count_claims(self):
        corpus = load_corpus(FIXTURE_ROOT)
        supported_assertion_id = "assertion:ibn-ishaq-count-313"
        unsupported_assertion_ids = {
            assertion.id
            for assertion in corpus.assertions.values()
            if corpus.claims[assertion.claim_id].predicate == "reports_participant_count"
            and corpus.claims[assertion.claim_id].qualifiers.get("side") == "muslim"
            and assertion.id != supported_assertion_id
        }
        agent = ResearchAgent.from_corpus(
            replace(
                corpus,
                assertions={
                    assertion_id: (
                        replace(assertion, assertion_type=AssertionType.DENIES)
                        if assertion_id in unsupported_assertion_ids
                        else assertion
                    )
                    for assertion_id, assertion in corpus.assertions.items()
                },
            )
        )

        response = agent.answer("Compare the Muslim participant count reports for Badr")

        self.assertEqual(AgentMode.COMPARE, response.mode)
        self.assertEqual("insufficient_evidence", response.output_type)
        self.assertEqual([], response.claim_ids)
        self.assertEqual([], response.evidence_passage_ids)

    def test_discovery_mode_returns_hypothesis_not_conclusion(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("Discover relationships around angelic support at Badr")

        self.assertEqual(AgentMode.DISCOVERY, response.mode)
        self.assertEqual("hypothesis", response.output_type)
        self.assertIn("Candidate relationship", response.summary)
        self.assertIn("claim:badr-angelic-support-motif", response.claim_ids)

    def test_discovery_mode_includes_counter_evidence_passages(self):
        corpus = load_corpus(FIXTURE_ROOT)
        denial_claim = Claim(
            id="claim:badr-angelic-support-denial",
            text="A source denies angelic support at Badr.",
            subject_ids=["event:badr"],
            predicate="has_motif",
            object_ids=["motif:angelic_support"],
        )
        denial_assertion = Assertion(
            id="assertion:denies-angelic-motif",
            passage_id="passage:waqidi-badr-count",
            claim_id=denial_claim.id,
            assertion_type=AssertionType.DENIES,
            confidence=0.71,
            extraction_method="test",
            review_status=ReviewStatus.REVIEWED,
        )
        agent = ResearchAgent.from_corpus(
            replace(
                corpus,
                claims={**corpus.claims, denial_claim.id: denial_claim},
                assertions={**corpus.assertions, denial_assertion.id: denial_assertion},
            )
        )

        response = agent.answer("Discover relationships around angelic support at Badr")

        self.assertEqual(AgentMode.DISCOVERY, response.mode)
        self.assertEqual("hypothesis", response.output_type)
        self.assertIn("claim:badr-angelic-support-motif", response.claim_ids)
        self.assertIn("claim:badr-angelic-support-denial", response.claim_ids)
        self.assertIn("passage:modern-badr-variant", response.evidence_passage_ids)
        self.assertIn("passage:waqidi-badr-count", response.evidence_passage_ids)
        support_records = [
            record
            for record in response.evidence_records
            if record.assertion_type in {AssertionType.SUPPORTS, AssertionType.QUOTES, AssertionType.TRANSMITS, AssertionType.REPEATS}
        ]
        counter_records = [
            record
            for record in response.evidence_records
            if record.assertion_type is AssertionType.DENIES
        ]
        self.assertIn(
            "assertion:modern-angelic-motif",
            [record.assertion_id for record in support_records],
        )
        self.assertIn(
            "assertion:denies-angelic-motif",
            [record.assertion_id for record in counter_records],
        )
        counter_record = counter_records[0]
        self.assertEqual("claim:badr-angelic-support-denial", counter_record.claim_id)
        self.assertEqual("passage:waqidi-badr-count", counter_record.passage_id)
        self.assertEqual(0.71, counter_record.confidence)
        self.assertEqual(ReviewStatus.REVIEWED, counter_record.review_status)

    def test_agent_refuses_when_no_evidence_is_found(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("What does this corpus say about the conquest of Andalusia?")

        self.assertEqual(AgentMode.ANSWER, response.mode)
        self.assertIn("insufficient evidence", response.summary.lower())
        self.assertEqual([], response.evidence_passage_ids)

    def test_answer_mode_uses_claims_from_retrieved_passages(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("What do sources say about angelic support at Badr?")

        self.assertEqual(AgentMode.ANSWER, response.mode)
        self.assertEqual("grounded_answer", response.output_type)
        self.assertIn("passage:ibn-abi-shayba-badr-angels-and-markers", response.evidence_passage_ids)
        self.assertIn("claim:ibn-abi-shayba-badr-angelic-variants", response.claim_ids)
        self.assertIn("claim:bukhari-angels-participated-at-badr", response.claim_ids)
        self.assertIn("claim:muslim-badr-angelic-assistance", response.claim_ids)
        self.assertNotIn("claim:badr-muslim-count-313", response.claim_ids)
        self.assertNotIn("claim:badr-muslim-count-rounded-larger", response.claim_ids)
        self.assertIn("angelic support", response.summary)

    def test_answer_mode_handles_different_reports_for_angelic_support(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("What different reports mention angelic support at Badr?")

        self.assertEqual(AgentMode.ANSWER, response.mode)
        self.assertEqual("grounded_answer", response.output_type)
        self.assertIn("claim:ibn-abi-shayba-badr-angelic-variants", response.claim_ids)
        self.assertIn("claim:bukhari-angels-participated-at-badr", response.claim_ids)
        self.assertIn("claim:muslim-badr-angelic-assistance", response.claim_ids)
        self.assertIn("passage:ibn-abi-shayba-badr-angels-and-markers", response.evidence_passage_ids)

    def test_answer_mode_includes_concrete_participant_count_claims(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("What participant counts are reported at Badr?")

        self.assertEqual(AgentMode.ANSWER, response.mode)
        self.assertEqual("grounded_answer", response.output_type)
        self.assertIn("claim:badr-muslim-count-313", response.claim_ids)
        self.assertIn("claim:badr-muslim-count-rounded-larger", response.claim_ids)

    def test_compare_mode_refuses_unsupported_comparison(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("Compare trade reports for Andalusia")

        self.assertEqual(AgentMode.COMPARE, response.mode)
        self.assertEqual("insufficient_evidence", response.output_type)
        self.assertEqual([], response.claim_ids)
        self.assertEqual([], response.evidence_passage_ids)

    def test_compare_mode_maps_broad_badr_disagreement_question(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer(
            "Where do sources disagree or vary about Badr?",
            source_scope=SourceScope.REPORTS,
        )

        self.assertEqual(AgentMode.COMPARE, response.mode)
        self.assertEqual("disagreement_map", response.output_type)
        self.assertTrue(response.disagreement_first)
        self.assertIn("claim:badr-muslim-count-313", response.claim_ids)
        self.assertIn("claim:ibn-hisham-badr-date-17-ramadan", response.claim_ids)
        self.assertIn("claim:tabari-badr-date-19-ramadan", response.claim_ids)

    def test_analysis_scope_returns_heterogeneous_perspectives(self):
        response = self.agent.answer(
            "Compare modern historians on Badr",
            source_scope=SourceScope.ANALYSIS,
        )

        self.assertEqual("analysis_comparison", response.output_type)
        self.assertLessEqual(len(response.evidence_records), 8)
        self.assertTrue(
            all(
                record.source_scope is SourceScope.ANALYSIS
                for record in response.evidence_records
            )
        )
        predicates = {
            self.corpus.claims[record.claim_id].predicate
            for record in response.evidence_records
        }
        self.assertGreaterEqual(len(predicates), 3)
        self.assertTrue(
            {
                "assertion:anthony-badr-in-urwa-letter-corpus",
                "assertion:crone-trade-explanation-critique-of-watt",
                "assertion:rubin-badr-furqan-chronological-pattern",
                "assertion:watt-badr-caravan-commercial-stakes",
            }.issubset({record.assertion_id for record in response.evidence_records})
        )

    def test_analysis_scope_propagates_roles_anchors_and_structured_relations(self):
        response = self.agent.answer(
            "Compare modern historians on Badr",
            source_scope=SourceScope.ANALYSIS,
        )

        anthony = next(
            record
            for record in response.evidence_records
            if record.assertion_id == "assertion:anthony-badr-in-urwa-letter-corpus"
        )
        crone = next(
            record
            for record in response.evidence_records
            if record.assertion_id == "assertion:crone-trade-explanation-critique-of-watt"
        )
        self.assertEqual("source_lead", anthony.evidence_role)
        self.assertEqual(
            self.corpus.passages[anthony.passage_id].anchors,
            anthony.citation_anchors,
        )
        self.assertEqual("", anthony.variant_cluster_id)
        self.assertEqual("challenge", crone.analysis_relation_kind)
        self.assertEqual(
            "",
            next(
                record.analysis_relation_kind
                for record in response.evidence_records
                if record.assertion_id == "assertion:watt-badr-caravan-commercial-stakes"
            ),
        )

    def test_analysis_compare_allows_structured_denials_and_qualifications(self):
        for assertion_id, assertion_type, expected_relation in (
            (
                "assertion:watt-badr-aftermath-total-war",
                AssertionType.DENIES,
                "deny",
            ),
            (
                "assertion:rubin-badr-furqan-chronological-pattern",
                AssertionType.QUALIFIES,
                "qualify",
            ),
        ):
            with self.subTest(assertion_type=assertion_type):
                corpus = load_corpus(FIXTURE_ROOT)
                assertion = corpus.assertions[assertion_id]
                agent = ResearchAgent.from_corpus(
                    replace(
                        corpus,
                        assertions={
                            **corpus.assertions,
                            assertion_id: replace(
                                assertion,
                                assertion_type=assertion_type,
                            ),
                        },
                    )
                )

                response = agent.answer(
                    "Compare modern historians on Badr",
                    source_scope=SourceScope.ANALYSIS,
                )

                record = next(
                    record
                    for record in response.evidence_records
                    if record.assertion_id == assertion_id
                )
                self.assertEqual(expected_relation, record.analysis_relation_kind)

    def test_both_scope_returns_separate_layers(self):
        response = self.agent.answer(
            "Compare both reports and modern analysis of Badr",
            source_scope=SourceScope.BOTH,
        )

        self.assertEqual("layered_comparison", response.output_type)
        self.assertTrue(
            any(
                record.source_scope is SourceScope.REPORTS
                for record in response.evidence_records
            )
        )
        self.assertTrue(
            any(
                record.source_scope is SourceScope.ANALYSIS
                for record in response.evidence_records
            )
        )
        markdown = render_response(response, self.corpus)
        self.assertIn("### Report Variants", markdown)
        self.assertIn("### Analytical Perspectives", markdown)

    def test_compare_mode_maps_angel_number_comparison(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("Compare the number of angels at Badr")

        self.assertEqual(AgentMode.COMPARE, response.mode)
        self.assertEqual("disagreement_map", response.output_type)
        self.assertIn("claim:quran-badr-angelic-reinforcement-3000-5000", response.claim_ids)
        self.assertIn("claim:tabari-tafsir-badr-angel-count-limited-to-1000", response.claim_ids)
        self.assertIn("claim:ibn-kathir-badr-angel-numbers-harmonized", response.claim_ids)

    def test_compare_mode_maps_enemy_force_count_once_waqidi_variant_exists(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("Compare the enemy force count reports for Badr")

        self.assertEqual(AgentMode.COMPARE, response.mode)
        self.assertEqual("disagreement_map", response.output_type)
        self.assertTrue(response.disagreement_first)
        self.assertEqual(
            [
                "claim:muslim-badr-enemy-count-1000",
                "claim:waqidi-badr-quraysh-count-900-1000",
            ],
            response.claim_ids,
        )

    def test_compare_mode_treats_non_muslim_force_count_as_opposing_side_query(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("Compare the non-Muslim force count reports for Badr")

        self.assertEqual(AgentMode.COMPARE, response.mode)
        self.assertEqual("disagreement_map", response.output_type)
        self.assertEqual(
            [
                "claim:muslim-badr-enemy-count-1000",
                "claim:waqidi-badr-quraysh-count-900-1000",
            ],
            response.claim_ids,
        )

    def test_answer_mode_uses_well_strategy_claim_for_broad_well_question(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("What do sources say about the wells at Badr?")

        self.assertEqual(AgentMode.ANSWER, response.mode)
        self.assertEqual("grounded_answer", response.output_type)
        self.assertIn("claim:ibn-hisham-badr-well-control-hubab", response.claim_ids)

    def test_answer_mode_refuses_count_of_wells(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("What is the count of wells at Badr?")

        self.assertEqual(AgentMode.ANSWER, response.mode)
        self.assertEqual("insufficient_evidence", response.output_type)
        self.assertEqual([], response.claim_ids)

    def test_answer_mode_uses_only_support_like_assertions_for_grounding(self):
        corpus = load_corpus(FIXTURE_ROOT)
        claim = Claim(
            id="claim:badr-wells-mentioned",
            text="A source mentions wells at Badr.",
            subject_ids=["event:badr"],
            predicate="mentions_location_feature",
            object_ids=["place:badr_wells"],
        )
        assertion = Assertion(
            id="assertion:waqidi-wells-mention",
            passage_id="passage:waqidi-badr-count",
            claim_id=claim.id,
            assertion_type=AssertionType.MENTIONS,
            confidence=0.8,
            extraction_method="test",
            review_status=ReviewStatus.REVIEWED,
        )
        agent = ResearchAgent.from_corpus(
            replace(
                corpus,
                claims={**corpus.claims, claim.id: claim},
                assertions={**corpus.assertions, assertion.id: assertion},
            )
        )

        claim_ids = agent._claim_ids_for_passages(["passage:waqidi-badr-count"])

        self.assertNotIn("claim:badr-wells-mentioned", claim_ids)

    def test_discovery_mode_refuses_unsupported_discovery(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("Discover relationships around trade at Mecca")

        self.assertEqual(AgentMode.DISCOVERY, response.mode)
        self.assertEqual("insufficient_evidence", response.output_type)
        self.assertEqual([], response.hypothesis_ids)
        self.assertEqual([], response.evidence_passage_ids)

    def test_discovery_mode_refuses_angel_number_query(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("Discover the number of angels at Badr")

        self.assertEqual(AgentMode.DISCOVERY, response.mode)
        self.assertEqual("insufficient_evidence", response.output_type)
        self.assertEqual([], response.hypothesis_ids)
        self.assertEqual([], response.evidence_passage_ids)

    def test_discovery_mode_refuses_angel_number_pattern_query(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("Discover patterns in the number of angels at Badr")

        self.assertEqual(AgentMode.DISCOVERY, response.mode)
        self.assertEqual("insufficient_evidence", response.output_type)
        self.assertEqual([], response.hypothesis_ids)
        self.assertEqual([], response.evidence_passage_ids)

    def test_discovery_mode_refuses_angel_number_relationship_query(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("Discover relationships around the number of angels at Badr")

        self.assertEqual(AgentMode.DISCOVERY, response.mode)
        self.assertEqual("insufficient_evidence", response.output_type)
        self.assertEqual([], response.hypothesis_ids)
        self.assertEqual([], response.evidence_passage_ids)

    def test_classify_reports_question_as_answer(self):
        self.assertEqual(
            AgentMode.ANSWER,
            classify_query("What reports mention angelic support at Badr?"),
        )

    def test_classify_explicit_badr_count_comparison_as_compare(self):
        self.assertEqual(
            AgentMode.COMPARE,
            classify_query("How do Badr participant counts differ?"),
        )


class RenderResponseTests(unittest.TestCase):
    def test_rendered_compare_response_has_evidence_and_disagreement_sections(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))
        response = agent.answer("Compare the participant count reports for Badr")

        markdown = render_response(response, agent.corpus)

        self.assertIn("## Report Variants", markdown)
        self.assertIn("## Evidence", markdown)
        self.assertIn("passage:ibn-ishaq-badr-count", markdown)
        self.assertIn("claim:badr-muslim-count-rounded-larger", markdown)

    def test_rendered_analysis_comparison_labels_perspectives_and_explicit_challenge(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))
        response = agent.answer(
            "Compare modern historians on Badr",
            source_scope=SourceScope.ANALYSIS,
        )

        markdown = render_response(response, agent.corpus)

        self.assertIn("## Analytical Perspectives", markdown)
        self.assertNotIn("## Disagreement First", markdown)
        self.assertIn("relation: `challenge`", markdown)

    def test_rendered_clarification_lists_all_scope_options_without_evidence(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))
        response = agent.answer("Where do sources disagree or vary about Badr?")

        markdown = render_response(response, agent.corpus)

        self.assertIn("## Clarification Required", markdown)
        self.assertIn("- `reports`", markdown)
        self.assertIn("- `analysis`", markdown)
        self.assertIn("- `both`", markdown)
        self.assertNotIn("## Evidence", markdown)

    def test_rendered_discovery_response_labels_hypothesis(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))
        response = agent.answer("Discover relationships around angelic support at Badr")

        markdown = render_response(response, agent.corpus)

        self.assertIn("## Candidate Hypothesis", markdown)
        self.assertIn("not a conclusion", markdown.lower())

    def test_rendered_evidence_records_separate_support_and_counter_evidence(self):
        corpus = load_corpus(FIXTURE_ROOT)
        response = AgentResponse(
            mode=AgentMode.DISCOVERY,
            output_type="hypothesis",
            summary="Synthetic response.",
            evidence_records=[
                AgentEvidenceRecord(
                    assertion_id="assertion:modern-angelic-motif",
                    claim_id="claim:badr-angelic-support-motif",
                    passage_id="passage:modern-badr-variant",
                    assertion_type=AssertionType.SUPPORTS,
                    confidence=0.82,
                    review_status=ReviewStatus.REVIEWED,
                ),
                AgentEvidenceRecord(
                    assertion_id="assertion:denies-angelic-motif",
                    claim_id="claim:badr-angelic-support-denial",
                    passage_id="passage:waqidi-badr-count",
                    assertion_type=AssertionType.DENIES,
                    confidence=0.71,
                    review_status=ReviewStatus.REVIEWED,
                ),
            ],
        )

        markdown = render_response(response, corpus)

        self.assertIn("### Supporting Evidence", markdown)
        self.assertIn("### Counter-Evidence", markdown)
        self.assertIn("assertion:modern-angelic-motif", markdown)
        self.assertIn("assertion:denies-angelic-motif", markdown)
        self.assertIn("type: `supports`", markdown)
        self.assertIn("type: `denies`", markdown)
        self.assertIn("confidence: 0.82", markdown)
        self.assertIn("review: `reviewed`", markdown)

    def test_rendered_qualification_is_counter_evidence(self):
        corpus = load_corpus(FIXTURE_ROOT)
        response = AgentResponse(
            mode=AgentMode.COMPARE,
            output_type="analysis_comparison",
            summary="Synthetic analytical comparison.",
            evidence_records=[
                AgentEvidenceRecord(
                    assertion_id="assertion:rubin-badr-furqan-chronological-pattern",
                    claim_id="claim:rubin-badr-furqan-chronological-pattern",
                    passage_id="passage:rubin-badr-furqan-chronological-pattern",
                    assertion_type=AssertionType.QUALIFIES,
                    confidence=0.84,
                    review_status=ReviewStatus.SEEDED,
                    source_scope=SourceScope.ANALYSIS,
                    analysis_relation_kind="qualify",
                ),
            ],
        )

        markdown = render_response(response, corpus)

        self.assertIn("### Counter-Evidence", markdown)
        self.assertNotIn("### Other Evidence", markdown)
        self.assertIn("relation: `qualify`", markdown)

    def test_rendered_unsupported_compare_response_uses_insufficient_evidence_heading(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))
        response = agent.answer("Compare trade reports for Andalusia")

        markdown = render_response(response, agent.corpus)

        self.assertIn("## Insufficient Evidence", markdown)
        self.assertNotIn("## Disagreement First", markdown)

    def test_rendered_unsupported_discovery_response_uses_insufficient_evidence_heading(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))
        response = agent.answer("Discover relationships around trade at Mecca")

        markdown = render_response(response, agent.corpus)

        self.assertIn("## Insufficient Evidence", markdown)
        self.assertNotIn("## Candidate Hypothesis", markdown)
        self.assertNotIn("not a conclusion", markdown.lower())

    def test_render_missing_claim_id_raises_helpful_error(self):
        corpus = load_corpus(FIXTURE_ROOT)
        response = AgentResponse(
            mode=AgentMode.COMPARE,
            output_type="disagreement_map",
            summary="Synthetic stale response.",
            claim_ids=["claim:missing"],
        )

        with self.assertRaisesRegex(ValueError, "missing claim in corpus: claim:missing"):
            render_response(response, corpus)

    def test_render_missing_passage_id_raises_helpful_error(self):
        corpus = load_corpus(FIXTURE_ROOT)
        response = AgentResponse(
            mode=AgentMode.ANSWER,
            output_type="grounded_answer",
            summary="Synthetic stale response.",
            evidence_passage_ids=["passage:missing"],
        )

        with self.assertRaisesRegex(ValueError, "missing passage in corpus: passage:missing"):
            render_response(response, corpus)

    def test_rendered_multiline_passage_text_stays_under_passage_item(self):
        corpus = load_corpus(FIXTURE_ROOT)
        passage = corpus.passages["passage:ibn-ishaq-badr-count"]
        corpus = replace(
            corpus,
            passages={
                **corpus.passages,
                passage.id: replace(
                    passage,
                    text="line one\n## accidental heading\n- list item",
                ),
            },
        )
        response = AgentResponse(
            mode=AgentMode.ANSWER,
            output_type="grounded_answer",
            summary="Synthetic response.",
            evidence_passage_ids=[passage.id],
        )

        markdown = render_response(response, corpus)

        self.assertIn("    line one", markdown)
        self.assertIn("    ## accidental heading", markdown)
        self.assertIn("    - list item", markdown)
        self.assertNotIn("\n## accidental heading", markdown)
        self.assertNotIn("\n- list item", markdown)

    def test_rendered_passage_without_anchors_says_none(self):
        corpus = load_corpus(FIXTURE_ROOT)
        passage = corpus.passages["passage:ibn-ishaq-badr-count"]
        corpus = replace(
            corpus,
            passages={
                **corpus.passages,
                passage.id: replace(passage, anchors={}),
            },
        )
        response = AgentResponse(
            mode=AgentMode.ANSWER,
            output_type="grounded_answer",
            summary="Synthetic response.",
            evidence_passage_ids=[passage.id],
        )

        markdown = render_response(response, corpus)

        self.assertIn("anchors: none", markdown)

    def test_rendered_claims_and_hypotheses_preserve_response_order(self):
        corpus = load_corpus(FIXTURE_ROOT)
        response = AgentResponse(
            mode=AgentMode.DISCOVERY,
            output_type="hypothesis",
            summary="Synthetic response.",
            claim_ids=[
                "claim:badr-muslim-count-rounded-larger",
                "claim:badr-muslim-count-313",
            ],
            hypothesis_ids=["hypothesis:z", "hypothesis:a"],
        )

        markdown = render_response(response, corpus)

        self.assertLess(
            markdown.index("hypothesis:z"),
            markdown.index("hypothesis:a"),
        )
        self.assertLess(
            markdown.index("claim:badr-muslim-count-rounded-larger"),
            markdown.index("claim:badr-muslim-count-313"),
        )


if __name__ == "__main__":
    unittest.main()
