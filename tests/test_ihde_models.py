import unittest

from islamic_history_engine.models import (
    Assertion,
    AssertionType,
    Claim,
    Entity,
    EntityType,
    Passage,
    ReviewStatus,
    SourceFamily,
    SourceWork,
    Witness,
)


class DomainModelTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
