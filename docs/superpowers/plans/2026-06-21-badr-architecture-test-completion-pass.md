# Badr Architecture-Test Completion Pass Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Convert the current Badr seed corpus into a relationship-rich architecture-test corpus without trying to ingest every Badr report.

**Architecture:** Keep the existing JSON/JSONL corpus as the source of truth. Add a bounded set of verified, rights-safe paraphrase anchors across Quran, hadith, seerah, tarikh, maghazi, tabaqat, musannaf, tafsir, and modern/source-critical layers; then update graph targets and tests so the corpus can benchmark retrieval plus graph discovery.

**Tech Stack:** Python standard library, `unittest`, existing `islamic_history_engine` loader/graph/CLI/web modules, JSON/JSONL data fixtures.

---

## File Structure

- `tests/test_badr_architecture_completion_pass.py`: new red tests for the completion pass.
- `data/badr/entities.json`: add targeted entities, count nodes, verse nodes, policy nodes, and sub-event nodes.
- `data/badr/passages.jsonl`: append verified rights-safe paraphrase passages.
- `data/badr/assertions.jsonl`: append one assertion per new claim, with embedded normalized claim objects.
- `data/badr/ingestion_queue.json`: update selected source statuses, ingested passage IDs, disagreement evidence, source-dependency cautions, and entity modeling targets.
- `tests/test_ihde_cli.py`: update expected corpus summary counts.
- `tests/test_ihde_repository_search.py`: update expected corpus summary counts.
- `tests/test_ihde_web.py`: update expected corpus summary counts.
- Existing batch tests: update queue status expectations only where the completion pass intentionally changes them.

## Final Target Counts

The completion pass should end with exactly:

- Source works: 19
- Witnesses: 19
- Entities: 78
- Passages: 66
- Claims: 83
- Assertions: 83

These counts are precise because this pass adds:

- 37 entities
- 19 passages
- 23 claims
- 23 assertions

## Canonical New Entity IDs

Add these entities to `data/badr/entities.json`:

```python
COMPLETION_ENTITY_IDS = {
    "authority:allah",
    "authority:messenger",
    "concept:battlefield_sleep",
    "concept:divine_agency",
    "concept:divine_terror",
    "concept:human_instrumentality",
    "concept:meccan_commercial_investment",
    "concept:mutual_underestimation",
    "concept:providential_encounter",
    "concept:quranic_prisoner_warning",
    "concept:rain_reassurance",
    "count:1000",
    "count:307",
    "count:314",
    "count:318",
    "count:319",
    "count:900_1000_range",
    "count:950_meccan_force",
    "count:captured_70",
    "count:killed_70",
    "event:nakhla_killing",
    "person:abu_jahl",
    "policy:execution",
    "policy:ransom",
    "share:one_fifth",
    "subevent:badr_prisoner_ransom",
    "subevent:badr_scouting",
    "subevent:badr_single_combat",
    "subevent:badr_spoils_distribution",
    "subevent:badr_wells_counsel",
    "verse:quran_3_124_127",
    "verse:quran_8_11",
    "verse:quran_8_12",
    "verse:quran_8_17",
    "verse:quran_8_19",
    "verse:quran_8_43_44",
    "verse:quran_8_67_69",
}
```

Use these `EntityType` mappings:

- `authority:*`: `concept`
- `concept:*`: `concept`
- `count:*`: `count`
- `event:nakhla_killing`: `event`
- `person:abu_jahl`: `person`
- `policy:*`: `concept`
- `share:one_fifth`: `concept`
- `subevent:*`: `event`
- `verse:*`: `concept`

Each new entity should have metadata:

```json
{
  "batch": "batch:badr-09-architecture-test-completion",
  "entity_role": "architecture_test_entity"
}
```

Use more specific role strings when obvious:

- authorities: `architecture_test_authority`
- counts: `architecture_test_count_variant`
- Quran verse references: `architecture_test_quran_verse`
- policies and shares: `architecture_test_policy_concept`
- sub-events: `architecture_test_subevent`
- people: `architecture_test_person`

## Canonical New Passage And Claim IDs

### Foundational Quran/Hadith Layer

Add these passage IDs:

```python
FOUNDATIONAL_PASSAGE_IDS = {
    "passage:quran-3-124-127-angel-reassurance",
    "passage:quran-8-11-rain-security",
    "passage:quran-8-12-angelic-terror",
    "passage:quran-8-17-dust-throwing",
    "passage:quran-8-19-victory-judgment",
    "passage:quran-8-43-44-mutual-underestimation",
    "passage:quran-8-67-69-prisoners-ransom-warning",
    "passage:bukhari-badr-abu-jahl-death",
    "passage:bukhari-badr-dead-cast-into-well",
    "passage:bukhari-badr-hatib-badri-merit",
}
```

Add these claim IDs:

```python
FOUNDATIONAL_CLAIM_IDS = {
    "claim:quran-badr-angelic-reinforcement-3000-5000",
    "claim:quran-badr-rain-security",
    "claim:quran-badr-angels-strike-terror",
    "claim:quran-badr-dust-throwing-divine-agency",
    "claim:quran-badr-victory-judgment",
    "claim:quran-badr-mutual-underestimation",
    "claim:quran-badr-prisoners-ransom-warning",
    "claim:bukhari-badr-abu-jahl-death",
    "claim:bukhari-badr-dead-cast-into-well",
    "claim:bukhari-badr-hatib-badri-merit",
    "claim:muslim-badr-angelic-assistance",
}
```

`claim:muslim-badr-angelic-assistance` should use the existing `passage:muslim-1763-badr-counts-prisoners`, because that loaded passage already says Muslim 1763 includes angelic assistance.

### Classical Narrative And Legal Layer

Add these passage IDs:

```python
CLASSICAL_PASSAGE_IDS = {
    "passage:ibn-hisham-badr-single-combat",
    "passage:ibn-hisham-badr-prisoner-consultation",
    "passage:ibn-hisham-badr-quraysh-casualties",
    "passage:tabari-badr-prisoners-spoils-casualties",
    "passage:tabari-badr-isnad-variant-source-chain",
    "passage:waqidi-badr-scouting-water-carriers",
    "passage:waqidi-badr-single-combat",
    "passage:waqidi-badr-spoils-distribution",
    "passage:ibn-sad-badri-selected-tribal-prosopography",
}
```

Add these claim IDs:

```python
CLASSICAL_CLAIM_IDS = {
    "claim:ibn-hisham-badr-single-combat",
    "claim:ibn-hisham-badr-prisoner-consultation",
    "claim:ibn-hisham-badr-quraysh-casualties",
    "claim:tabari-badr-prisoners-spoils-variant",
    "claim:tabari-badr-isnad-source-variant",
    "claim:tabari-badr-casualty-variant",
    "claim:waqidi-badr-scouting-water-carriers",
    "claim:waqidi-badr-single-combat",
    "claim:waqidi-badr-spoils-distribution",
    "claim:ibn-sad-badri-prosopography-selected-tribes",
    "claim:ibn-abi-shayba-badr-legal-spoils-anchor",
    "claim:ibn-abi-shayba-badr-captive-policy-legal-anchor",
}
```

The two Ibn Abi Shayba claims should use the existing `passage:ibn-abi-shayba-badr-spoils-and-prisoner-policy`.

## Task 1: Write Completion-Pass Red Tests

**Files:**
- Create: `tests/test_badr_architecture_completion_pass.py`

- [ ] **Step 1: Create the test file**

Create `tests/test_badr_architecture_completion_pass.py`:

```python
import json
import unittest
from pathlib import Path

from islamic_history_engine.graph import ResearchGraph
from islamic_history_engine.repository import load_corpus


FIXTURE_ROOT = Path("data/badr")

COMPLETION_ENTITY_IDS = {
    "authority:allah",
    "authority:messenger",
    "concept:battlefield_sleep",
    "concept:divine_agency",
    "concept:divine_terror",
    "concept:human_instrumentality",
    "concept:meccan_commercial_investment",
    "concept:mutual_underestimation",
    "concept:providential_encounter",
    "concept:quranic_prisoner_warning",
    "concept:rain_reassurance",
    "count:1000",
    "count:307",
    "count:314",
    "count:318",
    "count:319",
    "count:900_1000_range",
    "count:950_meccan_force",
    "count:captured_70",
    "count:killed_70",
    "event:nakhla_killing",
    "person:abu_jahl",
    "policy:execution",
    "policy:ransom",
    "share:one_fifth",
    "subevent:badr_prisoner_ransom",
    "subevent:badr_scouting",
    "subevent:badr_single_combat",
    "subevent:badr_spoils_distribution",
    "subevent:badr_wells_counsel",
    "verse:quran_3_124_127",
    "verse:quran_8_11",
    "verse:quran_8_12",
    "verse:quran_8_17",
    "verse:quran_8_19",
    "verse:quran_8_43_44",
    "verse:quran_8_67_69",
}

FOUNDATIONAL_PASSAGE_IDS = {
    "passage:quran-3-124-127-angel-reassurance",
    "passage:quran-8-11-rain-security",
    "passage:quran-8-12-angelic-terror",
    "passage:quran-8-17-dust-throwing",
    "passage:quran-8-19-victory-judgment",
    "passage:quran-8-43-44-mutual-underestimation",
    "passage:quran-8-67-69-prisoners-ransom-warning",
    "passage:bukhari-badr-abu-jahl-death",
    "passage:bukhari-badr-dead-cast-into-well",
    "passage:bukhari-badr-hatib-badri-merit",
}

FOUNDATIONAL_CLAIM_IDS = {
    "claim:quran-badr-angelic-reinforcement-3000-5000",
    "claim:quran-badr-rain-security",
    "claim:quran-badr-angels-strike-terror",
    "claim:quran-badr-dust-throwing-divine-agency",
    "claim:quran-badr-victory-judgment",
    "claim:quran-badr-mutual-underestimation",
    "claim:quran-badr-prisoners-ransom-warning",
    "claim:bukhari-badr-abu-jahl-death",
    "claim:bukhari-badr-dead-cast-into-well",
    "claim:bukhari-badr-hatib-badri-merit",
    "claim:muslim-badr-angelic-assistance",
}

CLASSICAL_PASSAGE_IDS = {
    "passage:ibn-hisham-badr-single-combat",
    "passage:ibn-hisham-badr-prisoner-consultation",
    "passage:ibn-hisham-badr-quraysh-casualties",
    "passage:tabari-badr-prisoners-spoils-casualties",
    "passage:tabari-badr-isnad-variant-source-chain",
    "passage:waqidi-badr-scouting-water-carriers",
    "passage:waqidi-badr-single-combat",
    "passage:waqidi-badr-spoils-distribution",
    "passage:ibn-sad-badri-selected-tribal-prosopography",
}

CLASSICAL_CLAIM_IDS = {
    "claim:ibn-hisham-badr-single-combat",
    "claim:ibn-hisham-badr-prisoner-consultation",
    "claim:ibn-hisham-badr-quraysh-casualties",
    "claim:tabari-badr-prisoners-spoils-variant",
    "claim:tabari-badr-isnad-source-variant",
    "claim:tabari-badr-casualty-variant",
    "claim:waqidi-badr-scouting-water-carriers",
    "claim:waqidi-badr-single-combat",
    "claim:waqidi-badr-spoils-distribution",
    "claim:ibn-sad-badri-prosopography-selected-tribes",
    "claim:ibn-abi-shayba-badr-legal-spoils-anchor",
    "claim:ibn-abi-shayba-badr-captive-policy-legal-anchor",
}


class BadrArchitectureCompletionPassTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus = load_corpus(FIXTURE_ROOT)
        cls.graph = ResearchGraph(cls.corpus)
        cls.queue = json.loads((FIXTURE_ROOT / "ingestion_queue.json").read_text(encoding="utf-8"))

    def test_completion_entities_are_loaded(self):
        self.assertTrue(COMPLETION_ENTITY_IDS <= set(self.corpus.entities))
        for entity_id in COMPLETION_ENTITY_IDS:
            self.assertEqual(
                "batch:badr-09-architecture-test-completion",
                self.corpus.entities[entity_id].metadata["batch"],
            )

    def test_foundational_architecture_test_anchors_are_loaded(self):
        self.assertTrue(FOUNDATIONAL_PASSAGE_IDS <= set(self.corpus.passages))
        self.assertTrue(FOUNDATIONAL_CLAIM_IDS <= set(self.corpus.claims))
        for claim_id in FOUNDATIONAL_CLAIM_IDS:
            evidence = self.graph.evidence_for_claim(claim_id)
            self.assertEqual(1, len(evidence), claim_id)
            self.assertEqual("seeded", evidence[0].assertion.review_status.value)

    def test_classical_architecture_test_anchors_are_loaded(self):
        self.assertTrue(CLASSICAL_PASSAGE_IDS <= set(self.corpus.passages))
        self.assertTrue(CLASSICAL_CLAIM_IDS <= set(self.corpus.claims))
        for claim_id in CLASSICAL_CLAIM_IDS:
            evidence = self.graph.evidence_for_claim(claim_id)
            self.assertEqual(1, len(evidence), claim_id)
            self.assertEqual("seeded", evidence[0].assertion.review_status.value)

    def test_completion_pass_reaches_target_density(self):
        self.assertEqual(19, len(self.corpus.source_works))
        self.assertEqual(19, len(self.corpus.witnesses))
        self.assertEqual(78, len(self.corpus.entities))
        self.assertEqual(66, len(self.corpus.passages))
        self.assertEqual(83, len(self.corpus.claims))
        self.assertEqual(83, len(self.corpus.assertions))

    def test_relationship_clusters_have_cross_source_layer_evidence(self):
        cluster_claims = {
            "cause": {
                "claim:ibn-hisham-badr-caravan-cause",
                "claim:tabari-badr-trigger-amr-hadrami",
                "claim:watt-badr-caravan-commercial-stakes",
                "claim:crone-trade-explanation-critique-of-watt",
            },
            "angels": {
                "claim:quran-badr-angelic-reinforcement-1000",
                "claim:quran-badr-angelic-reinforcement-3000-5000",
                "claim:bukhari-angels-participated-at-badr",
                "claim:muslim-badr-angelic-assistance",
                "claim:waqidi-badr-named-angels",
                "claim:tabari-tafsir-badr-angel-count-limited-to-1000",
                "claim:ibn-kathir-badr-angel-numbers-harmonized",
            },
            "prisoners": {
                "claim:quran-badr-prisoners-ransom-warning",
                "claim:muslim-badr-prisoner-ransom-debate",
                "claim:waqidi-badr-prisoner-ransom-choice",
                "claim:ibn-abi-shayba-badr-captive-policy-legal-anchor",
            },
            "spoils": {
                "claim:quran-anfal-spoils-assigned-to-allah-and-messenger",
                "claim:quran-badr-spoils-one-fifth",
                "claim:ibn-kathir-anfal-badr-spoils",
                "claim:tabari-tafsir-anfal-spoils-variants",
                "claim:ibn-abi-shayba-badr-legal-spoils-anchor",
            },
            "battlefield_decisions": {
                "claim:ibn-hisham-badr-well-control-hubab",
                "claim:waqidi-badr-well-control-hubab",
                "claim:waqidi-badr-scouting-water-carriers",
            },
        }

        for cluster_name, claim_ids in cluster_claims.items():
            layers = {
                self.corpus.claims[claim_id].qualifiers.get("source_layer", "unknown")
                for claim_id in claim_ids
            }
            self.assertGreaterEqual(len(layers), 3, cluster_name)

    def test_queue_marks_architecture_completion_without_claiming_exhaustiveness(self):
        queue_by_source = {
            item["source_id"]: item
            for batch in self.queue["batches"]
            for item in batch["items"]
        }

        completed_sources = {
            "work:quran",
            "work:sahih-bukhari",
            "work:sahih-muslim",
            "work:ibn-hisham-sira-guillaume",
            "work:tabari-history-vol-7",
            "work:waqidi-maghazi-faizer",
            "work:ibn-sad-tabaqat-badr",
            "work:ibn-abi-shayba-musannaf",
            "work:tafsir-ibn-kathir",
            "work:tabari-tafsir-q8",
            "work:watt-muhammad-at-medina",
            "work:anthony-empires-of-faith",
            "work:crone-meccan-trade",
            "work:rubin-eye-of-beholder",
        }

        for source_id in completed_sources:
            self.assertEqual(
                "architecture_test_completed_with_selected_anchors",
                queue_by_source[source_id]["status"],
            )
            self.assertFalse(queue_by_source[source_id]["exhaustive_badr_ingestion"])

        self.assertEqual("verified_for_mapping_no_direct_import", queue_by_source["dataset:badr-project"]["status"])
        self.assertEqual("verified_for_mapping_no_direct_import", queue_by_source["dataset:openiti"]["status"])

    def test_queue_references_resolve(self):
        missing = []

        def walk(value, path="$"):
            if isinstance(value, dict):
                for key, child in value.items():
                    child_path = f"{path}.{key}"
                    if key == "entity_ids":
                        missing.extend((child_path, item) for item in child if item not in self.corpus.entities)
                    if key == "evidence_passage_ids":
                        missing.extend((child_path, item) for item in child if item not in self.corpus.passages)
                    if key == "evidence_claim_ids":
                        missing.extend((child_path, item) for item in child if item not in self.corpus.claims)
                    if key == "evidence_assertion_ids":
                        missing.extend((child_path, item) for item in child if item not in self.corpus.assertions)
                    walk(child, child_path)
            elif isinstance(value, list):
                for index, child in enumerate(value):
                    walk(child, f"{path}[{index}]")

        walk(self.queue)
        self.assertEqual([], missing)

    def test_source_dependency_leads_remain_candidate_not_direct_evidence(self):
        dependencies = {
            item["id"]: item
            for item in self.queue["graph_modeling_targets"]["source_dependencies"]
        }

        musa = dependencies["dependency:musa-zuhri-ibn-ishaq"]
        urwa = dependencies["dependency:urwa-letters-sira-maghazi"]

        self.assertFalse(musa["usable_as_answer_evidence"])
        self.assertFalse(urwa["usable_as_answer_evidence"])
        self.assertEqual("source_lead_only_needs_direct_text", musa["direct_text_status"])
        self.assertEqual("source_lead_only_needs_direct_text", urwa["direct_text_status"])


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
python -m unittest tests.test_badr_architecture_completion_pass
```

Expected: FAIL because the new completion entities, passages, claims, final counts, and queue statuses do not exist yet.

- [ ] **Step 3: Commit the red tests**

```bash
git add tests/test_badr_architecture_completion_pass.py
git commit -m "test: define Badr architecture completion targets"
```

## Task 2: Add Completion Entity Registry

**Files:**
- Modify: `data/badr/entities.json`

- [ ] **Step 1: Append the 37 entities**

Add all `COMPLETION_ENTITY_IDS` listed above to `data/badr/entities.json`. Keep the file as a JSON array and preserve existing entity objects.

Use labels such as:

- `authority:allah`: `Allah`
- `authority:messenger`: `Messenger`
- `concept:rain_reassurance`: `Rain reassurance`
- `concept:battlefield_sleep`: `Battlefield sleep`
- `concept:divine_terror`: `Divine terror`
- `event:nakhla_killing`: `Nakhla killing of Amr ibn al-Hadrami`
- `person:abu_jahl`: `Abu Jahl`
- `subevent:badr_scouting`: `Badr scouting`
- `subevent:badr_single_combat`: `Badr single combat`
- `subevent:badr_prisoner_ransom`: `Badr prisoner ransom`
- `subevent:badr_spoils_distribution`: `Badr spoils distribution`

Every new object must include:

```json
"metadata": {
  "batch": "batch:badr-09-architecture-test-completion",
  "entity_role": "architecture_test_entity"
}
```

Use the specific role strings from the entity-role list above when the entity falls into one of those groups.

- [ ] **Step 2: Run the entity test**

Run:

```bash
python -m unittest tests.test_badr_architecture_completion_pass.BadrArchitectureCompletionPassTests.test_completion_entities_are_loaded
```

Expected: PASS.

- [ ] **Step 3: Confirm other completion tests still fail for missing passages/claims**

Run:

```bash
python -m unittest tests.test_badr_architecture_completion_pass
```

Expected: FAIL on missing foundational/classical passages and queue statuses.

- [ ] **Step 4: Commit entity registry expansion**

```bash
git add data/badr/entities.json
git commit -m "data: add Badr completion entities"
```

## Task 3: Add Foundational Quran And Hadith Anchors

**Files:**
- Modify: `data/badr/passages.jsonl`
- Modify: `data/badr/assertions.jsonl`
- Modify: `data/badr/source_works.json`

- [ ] **Step 1: Verify citation anchors**

Before editing data, verify these public anchors:

```text
https://quran.com/en/ali-imran/123-127
https://quran.com/en/al-anfal/11
https://quran.com/en/al-anfal/12
https://quran.com/en/al-anfal/17
https://quran.com/en/al-anfal/19
https://quran.com/en/al-anfal/43-44
https://quran.com/en/al-anfal/67-69
https://sunnah.com/bukhari:3961
https://sunnah.com/bukhari:3976
https://sunnah.com/bukhari:3983
```

If a Sunnah.com Bukhari number points to a different report, use Sunnah.com search to identify the correct Badr report, update the passage metadata with the verified number, and keep the planned passage/claim IDs unchanged.

- [ ] **Step 2: Append 10 foundational passages**

Append one JSONL passage for each `FOUNDATIONAL_PASSAGE_IDS` item. Use existing witnesses:

- Quran passages use `wit:quran-com-verified-paraphrase`.
- Bukhari passages use `wit:sunnah-bukhari-verified-paraphrase`.

Each passage text must start with `Citation-verified paraphrase:` and include metadata:

```json
{
  "topic": "badr",
  "source_text_status": "rights_safe_paraphrase",
  "direct_quote": false,
  "provider": "Quran.com or Sunnah.com",
  "verified_date": "2026-06-21",
  "candidate_source_id": "work:quran or work:sahih-bukhari"
}
```

- [ ] **Step 3: Append 11 foundational assertions**

Append one assertion for each `FOUNDATIONAL_CLAIM_IDS` item. Use these claim shapes:

```python
CLAIM_SHAPES = {
    "claim:quran-badr-angelic-reinforcement-3000-5000": {
        "subject_ids": ["event:badr", "verse:quran_3_124_127"],
        "predicate": "reports_angelic_reinforcement_numbers",
        "object_ids": ["count:3000", "count:5000", "motif:angelic_support", "concept:divine_reassurance"],
        "source_layer": "quran",
    },
    "claim:quran-badr-rain-security": {
        "subject_ids": ["event:badr", "verse:quran_8_11"],
        "predicate": "describes_battlefield_reassurance",
        "object_ids": ["concept:rain_reassurance", "concept:battlefield_sleep"],
        "source_layer": "quran",
    },
    "claim:quran-badr-angels-strike-terror": {
        "subject_ids": ["event:badr", "verse:quran_8_12"],
        "predicate": "describes_angelic_battle_command",
        "object_ids": ["entity:angels", "concept:divine_terror"],
        "source_layer": "quran",
    },
    "claim:quran-badr-dust-throwing-divine-agency": {
        "subject_ids": ["event:badr", "verse:quran_8_17"],
        "predicate": "attributes_battle_agency_to_divine_action",
        "object_ids": ["person:prophet_muhammad", "motif:dust_throwing", "concept:divine_agency", "concept:human_instrumentality"],
        "source_layer": "quran",
    },
    "claim:quran-badr-victory-judgment": {
        "subject_ids": ["event:badr", "verse:quran_8_19"],
        "predicate": "frames_victory_as_divine_judgment",
        "object_ids": ["concept:divine_victory"],
        "source_layer": "quran",
    },
    "claim:quran-badr-mutual-underestimation": {
        "subject_ids": ["event:badr", "verse:quran_8_43_44"],
        "predicate": "describes_mutual_underestimation",
        "object_ids": ["concept:mutual_underestimation", "concept:providential_encounter"],
        "source_layer": "quran",
    },
    "claim:quran-badr-prisoners-ransom-warning": {
        "subject_ids": ["event:badr", "verse:quran_8_67_69"],
        "predicate": "frames_prisoner_ransom_with_warning",
        "object_ids": ["group:badr_prisoners", "policy:ransom", "concept:quranic_prisoner_warning"],
        "source_layer": "quran",
    },
    "claim:bukhari-badr-abu-jahl-death": {
        "subject_ids": ["event:badr"],
        "predicate": "reports_enemy_leader_death",
        "object_ids": ["person:abu_jahl", "subevent:badr_single_combat"],
        "source_layer": "hadith",
    },
    "claim:bukhari-badr-dead-cast-into-well": {
        "subject_ids": ["event:badr"],
        "predicate": "reports_enemy_dead_at_well",
        "object_ids": ["place:badr_wells"],
        "source_layer": "hadith",
    },
    "claim:bukhari-badr-hatib-badri-merit": {
        "subject_ids": ["event:badr"],
        "predicate": "reports_badri_participant_merit",
        "object_ids": ["group:badr_warriors"],
        "source_layer": "hadith",
    },
    "claim:muslim-badr-angelic-assistance": {
        "subject_ids": ["event:badr"],
        "predicate": "reports_angelic_assistance",
        "object_ids": ["entity:angels", "motif:angelic_support"],
        "source_layer": "hadith",
    },
}
```

- [ ] **Step 4: Update Quran/Bukhari/Muslim source work verified URLs**

Append the newly verified URLs to the `verified_urls` arrays for:

- `work:quran`
- `work:sahih-bukhari`
- `work:sahih-muslim`, only if using an additional Muslim URL

- [ ] **Step 5: Run foundational tests**

Run:

```bash
python -m unittest tests.test_badr_architecture_completion_pass.BadrArchitectureCompletionPassTests.test_foundational_architecture_test_anchors_are_loaded
```

Expected: PASS.

- [ ] **Step 6: Commit foundational anchors**

```bash
git add data/badr/passages.jsonl data/badr/assertions.jsonl data/badr/source_works.json data/badr/entities.json tests/test_badr_architecture_completion_pass.py
git commit -m "data: add Badr foundational completion anchors"
```

## Task 4: Add Classical Narrative And Legal Anchors

**Files:**
- Modify: `data/badr/passages.jsonl`
- Modify: `data/badr/assertions.jsonl`
- Modify: `data/badr/source_works.json`

- [ ] **Step 1: Verify source anchors**

Use existing verified OpenITI source URLs already present in `data/badr/source_works.json` for:

- Ibn Hisham: `0213IbnHisham.SiraNabawiyya.Masaha003361Vols-ara1`
- al-Tabari Tarikh: `0310Tabari.Tarikh.Shamela0009783BK1-ara1`
- al-Waqidi: `0207Waqidi.Maghazi.Shamela0023680-ara1`
- Ibn Sa'd: `0230IbnSacd.TabaqatKubra.ShamAY0035884-ara1`
- Ibn Abi Shayba: `0235IbnAbiShayba.Musannaf.JK000786-ara1`

Confirm each target topic appears in the relevant source before writing data. If a target topic cannot be verified in the chosen source, stop and report the failed target rather than creating an unsupported paraphrase.

- [ ] **Step 2: Append 9 classical passages**

Append one passage for each `CLASSICAL_PASSAGE_IDS` item. Use existing witnesses:

- Ibn Hisham passages use `wit:ibn-hisham-openiti-arabic-paraphrase`.
- al-Tabari Tarikh passages use `wit:tabari-openiti-arabic-paraphrase`.
- al-Waqidi passages use `wit:waqidi-openiti-arabic-paraphrase`.
- Ibn Sa'd passage uses `wit:ibn-sad-openiti-arabic-paraphrase`.

Each passage text must start with `Citation-verified paraphrase:` and metadata must include:

```json
{
  "topic": "badr",
  "source_text_status": "rights_safe_paraphrase",
  "direct_quote": false,
  "provider": "OpenITI",
  "verified_date": "2026-06-21",
  "candidate_source_id": "the source work ID named by the witness",
  "openiti_uri": "the verified OpenITI URI already stored on that source work"
}
```

- [ ] **Step 3: Append 12 classical assertions**

Append one assertion for each `CLASSICAL_CLAIM_IDS` item. Use these claim shapes:

```python
CLAIM_SHAPES = {
    "claim:ibn-hisham-badr-single-combat": {
        "subject_ids": ["event:badr", "subevent:badr_single_combat"],
        "predicate": "reports_single_combat_sequence",
        "object_ids": ["group:quraysh"],
        "source_layer": "seerah_maghazi",
    },
    "claim:ibn-hisham-badr-prisoner-consultation": {
        "subject_ids": ["event:badr", "subevent:badr_prisoner_ransom"],
        "predicate": "reports_prisoner_consultation",
        "object_ids": ["person:abu_bakr", "person:umar", "group:badr_prisoners", "policy:ransom", "policy:execution"],
        "source_layer": "seerah_maghazi",
    },
    "claim:ibn-hisham-badr-quraysh-casualties": {
        "subject_ids": ["event:badr"],
        "predicate": "reports_battle_outcome_count",
        "object_ids": ["count:killed_70", "count:captured_70"],
        "source_layer": "seerah_maghazi",
    },
    "claim:tabari-badr-prisoners-spoils-variant": {
        "subject_ids": ["event:badr", "subevent:badr_prisoner_ransom", "subevent:badr_spoils_distribution"],
        "predicate": "preserves_prisoner_and_spoils_variants",
        "object_ids": ["group:badr_prisoners", "concept:booty_distribution", "policy:ransom"],
        "source_layer": "tarikh",
    },
    "claim:tabari-badr-isnad-source-variant": {
        "subject_ids": ["event:badr", "source:urwa_ibn_al_zubayr_letters"],
        "predicate": "preserves_transmission_variant",
        "object_ids": ["source:medinan_akhbar", "source:ibn_ishaq"],
        "source_layer": "tarikh",
    },
    "claim:tabari-badr-casualty-variant": {
        "subject_ids": ["event:badr"],
        "predicate": "reports_battle_outcome_count",
        "object_ids": ["count:killed_70", "count:captured_70"],
        "source_layer": "tarikh",
    },
    "claim:waqidi-badr-scouting-water-carriers": {
        "subject_ids": ["event:badr", "subevent:badr_scouting"],
        "predicate": "reports_scouting_intelligence",
        "object_ids": ["group:quraysh", "count:900_1000_range"],
        "source_layer": "maghazi",
    },
    "claim:waqidi-badr-single-combat": {
        "subject_ids": ["event:badr", "subevent:badr_single_combat"],
        "predicate": "reports_single_combat_sequence",
        "object_ids": ["group:quraysh"],
        "source_layer": "maghazi",
    },
    "claim:waqidi-badr-spoils-distribution": {
        "subject_ids": ["event:badr", "subevent:badr_spoils_distribution"],
        "predicate": "reports_spoils_distribution",
        "object_ids": ["concept:booty_distribution", "share:one_fifth"],
        "source_layer": "maghazi",
    },
    "claim:ibn-sad-badri-prosopography-selected-tribes": {
        "subject_ids": ["event:badr", "group:badriyyun"],
        "predicate": "preserves_participant_prosopography_layer",
        "object_ids": ["concept:tribal_affiliation", "concept:genealogy"],
        "source_layer": "tabaqat",
    },
    "claim:ibn-abi-shayba-badr-legal-spoils-anchor": {
        "subject_ids": ["event:badr", "subevent:badr_spoils_distribution"],
        "predicate": "preserves_legal_spoils_material",
        "object_ids": ["concept:anfal", "concept:booty_distribution", "share:one_fifth"],
        "source_layer": "musannaf_hadith",
    },
    "claim:ibn-abi-shayba-badr-captive-policy-legal-anchor": {
        "subject_ids": ["event:badr", "subevent:badr_prisoner_ransom"],
        "predicate": "preserves_captive_policy_material",
        "object_ids": ["group:badr_prisoners", "policy:ransom", "policy:execution"],
        "source_layer": "musannaf_hadith",
    },
}
```

Include reliability/method cautions in qualifiers for al-Waqidi and Ibn Abi Shayba, matching existing conventions.

- [ ] **Step 4: Run classical tests**

Run:

```bash
python -m unittest tests.test_badr_architecture_completion_pass.BadrArchitectureCompletionPassTests.test_classical_architecture_test_anchors_are_loaded
```

Expected: PASS.

- [ ] **Step 5: Run cluster test**

Run:

```bash
python -m unittest tests.test_badr_architecture_completion_pass.BadrArchitectureCompletionPassTests.test_relationship_clusters_have_cross_source_layer_evidence
```

Expected: PASS.

- [ ] **Step 6: Commit classical anchors**

```bash
git add data/badr/passages.jsonl data/badr/assertions.jsonl data/badr/source_works.json
git commit -m "data: add Badr classical completion anchors"
```

## Task 5: Update Queue, Counts, And Existing Tests

**Files:**
- Modify: `data/badr/ingestion_queue.json`
- Modify: `tests/test_ihde_cli.py`
- Modify: `tests/test_ihde_repository_search.py`
- Modify: `tests/test_ihde_web.py`
- Modify: existing Badr batch tests that assert old queue statuses

- [ ] **Step 1: Update queue source statuses**

For these sources, set:

```json
"status": "architecture_test_completed_with_selected_anchors",
"exhaustive_badr_ingestion": false,
"architecture_test_completion_batch": "batch:badr-09-architecture-test-completion"
```

Sources:

```python
COMPLETED_FOR_ARCHITECTURE_TEST = {
    "work:quran",
    "work:sahih-bukhari",
    "work:sahih-muslim",
    "work:ibn-hisham-sira-guillaume",
    "work:tabari-history-vol-7",
    "work:waqidi-maghazi-faizer",
    "work:ibn-sad-tabaqat-badr",
    "work:ibn-abi-shayba-musannaf",
    "work:tafsir-ibn-kathir",
    "work:tabari-tafsir-q8",
    "work:watt-muhammad-at-medina",
    "work:anthony-empires-of-faith",
    "work:crone-meccan-trade",
    "work:rubin-eye-of-beholder",
}
```

Keep these dataset statuses unchanged:

```python
DATASET_STATUSES = {
    "dataset:badr-project": "verified_for_mapping_no_direct_import",
    "dataset:openiti": "verified_for_mapping_no_direct_import",
}
```

- [ ] **Step 2: Update queue ingested passage IDs**

Append the new passage IDs to the matching queue source item:

- Quran: all `passage:quran-*` new IDs.
- Bukhari: all `passage:bukhari-*` new IDs.
- Ibn Hisham: all `passage:ibn-hisham-*` new IDs.
- Tabari Tarikh: all `passage:tabari-badr-*` new IDs.
- Waqidi: all `passage:waqidi-*` new IDs.
- Ibn Sa'd: `passage:ibn-sad-badri-selected-tribal-prosopography`.

- [ ] **Step 3: Update disagreement graph targets**

Add completion evidence to these target records:

- `disagreement:caravan-cause`: include `claim:ibn-hisham-badr-caravan-cause`, `claim:tabari-badr-trigger-amr-hadrami`, `claim:watt-badr-caravan-commercial-stakes`, `claim:crone-trade-explanation-critique-of-watt`.
- `disagreement:angels-at-badr`: include Quran 8/3 angel claims, Bukhari angel claims, `claim:muslim-badr-angelic-assistance`, Waqidi named angels, Ibn Kathir, and Tabari tafsir.
- `disagreement:prisoner-ransom-policy`: include Quran prisoner warning, Muslim debate, Waqidi ransom choice, Ibn Hisham consultation, and Ibn Abi Shayba captive policy.
- `disagreement:well-control-strategy`: add `claim:waqidi-badr-scouting-water-carriers` as contextual battlefield-decision evidence, but keep Hubab-specific claims as direct well-control evidence.
- Add `disagreement:battle-casualties` with killed/captured count evidence from Muslim, Ibn Hisham, Tabari, and Waqidi.
- Add `disagreement:spoils-and-khums` with Quran, tafsir, Waqidi, and Ibn Abi Shayba evidence.

- [ ] **Step 4: Update source dependency targets**

For `dependency:musa-zuhri-ibn-ishaq` and `dependency:urwa-letters-sira-maghazi`, add:

```json
"usable_as_answer_evidence": false,
"direct_text_status": "source_lead_only_needs_direct_text"
```

Keep Musa and Urwa as source leads, not direct evidence.

- [ ] **Step 5: Update entity modeling targets**

Add or update entity clusters:

- `entity-cluster:badr-quranic-verse-layer`
- `entity-cluster:badr-sub-events`
- `entity-cluster:badr-count-and-casualty-variants`
- `entity-cluster:badr-policy-and-spoils`

Each cluster must include `entity_ids`, `evidence_claim_ids`, and status `architecture_test_completed_with_selected_anchors`.

- [ ] **Step 6: Update exact count tests**

Update the expected counts:

- `tests/test_ihde_cli.py`: expect `Entities: 78`, `Passages: 66`, `Claims: 83`, `Assertions: 83`.
- `tests/test_ihde_repository_search.py`: expect 78 entities, 66 passages, 83 assertions, 83 claims if asserted.
- `tests/test_ihde_web.py`: expect `counts["entities"] == 78`; add checks for passages, claims, and assertions if absent.

- [ ] **Step 7: Run queue/count tests**

Run:

```bash
python -m unittest tests.test_badr_architecture_completion_pass tests.test_ihde_cli tests.test_ihde_repository_search tests.test_ihde_web
```

Expected: PASS.

- [ ] **Step 8: Commit queue and count updates**

```bash
git add data/badr/ingestion_queue.json tests/test_badr_architecture_completion_pass.py tests/test_ihde_cli.py tests/test_ihde_repository_search.py tests/test_ihde_web.py tests/test_badr_*.py
git commit -m "data: mark Badr architecture test completion"
```

## Task 6: Full Verification And Review

**Files:**
- No planned file edits unless verification reveals a defect.

- [ ] **Step 1: Run corpus summary**

Run:

```bash
python -m islamic_history_engine.cli summary --corpus data/badr
```

Expected:

```text
Source works: 19
Entities: 78
Witnesses: 19
Passages: 66
Claims: 83
Assertions: 83
```

- [ ] **Step 2: Run queue integrity audit**

Run:

```bash
python - <<'PY'
import json
from pathlib import Path
from islamic_history_engine.repository import load_corpus

root = Path("data/badr")
corpus = load_corpus(root)
queue = json.loads((root / "ingestion_queue.json").read_text(encoding="utf-8"))
missing = []

def walk(value, path="$"):
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = f"{path}.{key}"
            if key == "entity_ids":
                missing.extend((child_path, item) for item in child if item not in corpus.entities)
            if key == "evidence_passage_ids":
                missing.extend((child_path, item) for item in child if item not in corpus.passages)
            if key == "evidence_claim_ids":
                missing.extend((child_path, item) for item in child if item not in corpus.claims)
            if key == "evidence_assertion_ids":
                missing.extend((child_path, item) for item in child if item not in corpus.assertions)
            walk(child, child_path)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            walk(child, f"{path}[{index}]")

walk(queue)
print(f"missing queue refs={len(missing)}")
for path, item_id in missing:
    print(f"- {path}: {item_id}")
PY
```

Expected:

```text
missing queue refs=0
```

- [ ] **Step 3: Run full test suite**

Run:

```bash
python -m unittest discover -s tests
```

Expected: all tests pass.

- [ ] **Step 4: Run whitespace check**

Run:

```bash
git diff --check
```

Expected: no whitespace errors. CRLF warnings are acceptable in this repository.

- [ ] **Step 5: Request code/data review**

Use the review workflow to inspect:

- Unsupported source claims
- Queue references
- Count mismatches
- Entity ID typos
- Overstated completion statuses
- Musa/Urwa accidentally promoted to direct evidence

Address Critical and Important findings before finalizing.

- [ ] **Step 6: Final commit if review changed files**

If review fixes required changes, commit them:

```bash
git add data/badr tests islamic_history_engine docs
git commit -m "fix: tighten Badr completion pass verification"
```

If review required no changes, do not create an empty commit.

## Task 7: Completion Handoff

**Files:**
- No file edits.

- [ ] **Step 1: Confirm clean worktree**

Run:

```bash
git status --short --branch
```

Expected: branch `feature/ihde-mvp` with no modified or untracked files.

- [ ] **Step 2: Report final state**

Final response should include:

- Final commit hash or hashes.
- Final corpus counts.
- Test command results.
- Note that Badr is complete as an architecture-test corpus, not as an exhaustive Badr library.
- Note that Musa ibn Uqba and Urwa letters remain source leads until direct text is verified.
