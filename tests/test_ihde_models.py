import unittest

from islamic_history_engine.models import (
    Assertion,
    AssertionType,
    Claim,
    Entity,
    EntityType,
    Hypothesis,
    Passage,
    ReviewStatus,
    SourceFamily,
    SourceScope,
    SourceWork,
    Witness,
)
from islamic_history_engine.ids import stable_id


class DomainModelTests(unittest.TestCase):
    def test_source_scope_values_are_stable(self):
        self.assertEqual("reports", SourceScope.REPORTS.value)
        self.assertEqual("analysis", SourceScope.ANALYSIS.value)
        self.assertEqual("both", SourceScope.BOTH.value)

    def test_assertion_keeps_claim_and_passage_traceable(self):
        source = SourceWork(
            id="work:ibn-ishaq",
            title="Sirat Rasul Allah",
            author="Ibn Ishaq",
            author_date="150 AH / 767 CE",
            language="ar",
            genre="sira",
            family=SourceFamily.CLASSICAL_MUSLIM,
        )
        witness = Witness(
            id="wit:ibn-ishaq-guillaume",
            source_work_id=source.id,
            label="Guillaume English rendering",
            language="en",
        )
        passage = Passage(
            id="passage:1",
            witness_id=witness.id,
            text="The people of Badr are described in this sample passage.",
            anchors={"page": "289"},
        )
        claim = Claim(
            id="claim:badr-participants-muslim-count-313",
            text="A source reports that the Muslim force at Badr numbered about 313.",
            subject_ids=["event:badr"],
            predicate="reports_participant_count",
            object_ids=["count:313"],
        )
        assertion = Assertion(
            id="assertion:1",
            passage_id=passage.id,
            claim_id=claim.id,
            assertion_type=AssertionType.SUPPORTS,
            confidence=0.92,
            extraction_method="seeded-human",
            review_status=ReviewStatus.REVIEWED,
        )

        self.assertEqual("passage:1", assertion.passage_id)
        self.assertEqual("claim:badr-participants-muslim-count-313", assertion.claim_id)
        self.assertEqual(AssertionType.SUPPORTS, assertion.assertion_type)
        self.assertEqual(ReviewStatus.REVIEWED, assertion.review_status)

    def test_entity_aliases_support_arabic_and_transliteration_variants(self):
        entity = Entity(
            id="person:muhammad",
            label="Muhammad",
            entity_type=EntityType.PERSON,
            aliases=["محمد", "Muhammad ibn Abd Allah", "Prophet Muhammad"],
        )

        self.assertIn("محمد", entity.aliases)
        self.assertEqual(EntityType.PERSON, entity.entity_type)

    def test_assertion_confidence_accepts_boundary_values(self):
        for confidence in (0.0, 1.0):
            with self.subTest(confidence=confidence):
                assertion = Assertion(
                    id=f"assertion:boundary:{confidence}",
                    passage_id="passage:1",
                    claim_id="claim:1",
                    assertion_type=AssertionType.SUPPORTS,
                    confidence=confidence,
                    extraction_method="seeded-human",
                    review_status=ReviewStatus.REVIEWED,
                )

                self.assertEqual(confidence, assertion.confidence)

    def test_assertion_confidence_rejects_values_outside_unit_interval(self):
        for confidence in (-0.01, 1.01):
            with self.subTest(confidence=confidence):
                with self.assertRaises(ValueError):
                    Assertion(
                        id=f"assertion:invalid:{confidence}",
                        passage_id="passage:1",
                        claim_id="claim:1",
                        assertion_type=AssertionType.SUPPORTS,
                        confidence=confidence,
                        extraction_method="seeded-human",
                        review_status=ReviewStatus.REVIEWED,
                    )

    def test_hypothesis_confidence_accepts_boundary_values(self):
        for confidence in (0.0, 1.0):
            with self.subTest(confidence=confidence):
                hypothesis = Hypothesis(
                    id=f"hypothesis:boundary:{confidence}",
                    text="A bounded confidence hypothesis.",
                    evidence_assertion_ids=["assertion:1"],
                    confidence=confidence,
                    review_status=ReviewStatus.REVIEWED,
                )

                self.assertEqual(confidence, hypothesis.confidence)

    def test_hypothesis_confidence_rejects_values_outside_unit_interval(self):
        for confidence in (-0.01, 1.01):
            with self.subTest(confidence=confidence):
                with self.assertRaises(ValueError):
                    Hypothesis(
                        id=f"hypothesis:invalid:{confidence}",
                        text="An invalid confidence hypothesis.",
                        evidence_assertion_ids=["assertion:1"],
                        confidence=confidence,
                        review_status=ReviewStatus.REVIEWED,
                    )


class StableIdTests(unittest.TestCase):
    def test_stable_id_is_deterministic_and_namespaced(self):
        first = stable_id("claim", "Badr participant count", "313")
        second = stable_id("claim", "Badr participant count", "313")

        self.assertEqual(first, second)
        self.assertTrue(first.startswith("claim:"))
        self.assertLessEqual(len(first), 24)
        self.assertRegex(first, r"^claim:[0-9a-f]{16}$")

    def test_stable_id_supports_custom_digest_length(self):
        self.assertRegex(stable_id("claim", "x", length=8), r"^claim:[0-9a-f]{8}$")

    def test_stable_id_changes_when_parts_change(self):
        first = stable_id("claim", "Badr participant count", "313")
        second = stable_id("claim", "Badr participant count", "314")

        self.assertNotEqual(first, second)

    def test_stable_id_rejects_invalid_namespaces(self):
        for namespace in ("", "Claim", "1claim", "claim.space", "claim space"):
            with self.subTest(namespace=namespace):
                with self.assertRaises(ValueError):
                    stable_id(namespace, "x")

    def test_stable_id_rejects_invalid_lengths(self):
        for length in (0, -1, 41, True, "8"):
            with self.subTest(length=length):
                try:
                    stable_id("claim", "x", length=length)
                except Exception as exc:
                    self.assertIsInstance(exc, ValueError)
                else:
                    self.fail("ValueError not raised")


if __name__ == "__main__":
    unittest.main()
