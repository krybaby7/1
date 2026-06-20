# Badr Architecture-Test Completion Pass Design

Date: 2026-06-21
Status: Design approved in brainstorming; ready for user review

## 1. Purpose

Complete the Battle of Badr corpus only far enough to test whether the Islamic History Discovery Engine architecture improves source-grounded research, relationship discovery, and variant analysis beyond ordinary retrieval.

Badr is not the final domain. It is a dense vertical slice for validating the architecture before scaling to a much larger Seerah and Islamic history library. The pass should therefore maximize relationship-discovery pressure rather than attempt exhaustive Badr coverage.

## 2. Guiding Decision

The completion pass should follow the architecture-test approach:

1. Add evidence that makes source relationships, disagreements, and source-family differences visible.
2. Prefer clusters with multiple independent or dependent source layers.
3. Keep all claims traceable to passages and source metadata.
4. Preserve uncertainty and source boundaries, especially for modern analysis and unverified source leads.
5. Stop short of full Badr exhaustiveness when additional reports would not test a new architectural behavior.

This pass should turn the current seed corpus into a serious diagnostic benchmark. It should not turn into a weeks-long attempt to ingest every Badr-related passage from every source.

## 3. Current Corpus Baseline

The current Badr corpus has:

- 19 source works
- 19 witnesses
- 47 passages
- 60 claims
- 60 assertions
- 41 seeded graph entities

Most source items are still marked as partial ingestion. That is acceptable for the MVP, but the next pass should reduce the most important gaps for architecture testing.

## 4. Completion Targets

The pass should add targeted evidence to these clusters.

### 4.1 Cause Of Badr

Purpose:
Test whether the system can compare traditional narrative causation, retaliatory framing, and modern academic skepticism.

Needed coverage:

- Abu Sufyan caravan motive
- Quraysh mobilization
- Nakhla or retaliatory context where directly tied to Badr
- Modern economic or trade skepticism
- Source-family comparison between seerah, tarikh, maghazi, and modern academic analysis

Expected graph value:

- Relationship between caravan object, Meccan commercial stakes, Quraysh mobilization, and modern skepticism
- Variant cluster for "why Badr happened"
- Clear distinction between primary narrative evidence and secondary academic interpretation

### 4.2 Battlefield Decisions

Purpose:
Test event/sub-event modeling and decision attribution.

Needed coverage:

- Wells and battlefield positioning
- al-Hubab ibn al-Mundhir counsel
- scouting and movement if available in already-selected core sources
- source variants about whether the well strategy is attributed to prophetic command, consultation, or later narrative elaboration

Expected graph value:

- Sub-event nodes for scouting, positioning, wells, and counsel
- Relationship between named actor, place, tactic, and source layer
- Ability to retrieve not only text containing "wells" but also claims connected through the place and decision graph

### 4.3 Force Counts And Casualties

Purpose:
Test variant clustering and disagreement-first answers.

Needed coverage:

- Muslim force counts
- Quraysh force counts
- killed and captured counts
- selected casualty/person reports only where they improve the count or aftermath clusters

Expected graph value:

- Count entity expansion beyond the current seeded `count:313`
- Disagreement clusters for Muslim force, Quraysh force, killed, and captured counts
- Source-family distribution for numerical variants

### 4.4 Angelic Support

Purpose:
Test cross-genre interpretation: Quran, hadith, tafsir, maghazi, and later narrative expansion.

Needed coverage:

- Quranic angel reinforcement verses
- hadith reports about angels at Badr
- tafsir reconciliation of 1000, 3000, and 5000 angels
- narrative details such as named angels, white markers, or turbans where already sourced

Expected graph value:

- Motif graph connecting angels, numbers, named angels, visual markers, and tafsir harmonization
- Distinction between verse wording, hadith report, tafsir interpretation, and maghazi elaboration
- Hypothesis candidates about how angelic-support motifs expand across source layers

### 4.5 Prisoners And Ransom

Purpose:
Test legal/narrative interaction and post-battle decision modeling.

Needed coverage:

- Abu Bakr and Umar debate
- ransom versus execution policy variants
- Quranic criticism or legal framing where source-grounded
- Ibn Abi Shayba legal/report material where it adds source-family contrast

Expected graph value:

- Policy variant cluster
- Relationship between people, prisoner group, decision, Quranic framing, and legal-hadith material
- Answer behavior that separates narrative report from later legal interpretation

### 4.6 Spoils And Khums

Purpose:
Test event-to-law interpretation and Quran/tafsir/hadith linking.

Needed coverage:

- Quran 8:1 and 8:41 more fully
- tafsir interpretations of spoils ownership and khums
- early legal/report material from Ibn Abi Shayba where already in scope

Expected graph value:

- Claim cluster for spoils authority and one-fifth distribution
- Relationship between event, verse, legal concept, and tafsir expansion
- Source-layer distinction between event report and legal derivation

### 4.7 Source Dependency

Purpose:
Test whether the graph can avoid treating dependent sources as fully independent.

Needed coverage:

- Waqidi to Ibn Sa'd dependency
- Tabari as a transmission hub
- Ibn Kathir as later tafsir synthesis
- Musa ibn Uqba and Urwa letters as source leads only unless direct text is verified

Expected graph value:

- Source-dependency edges and cautions
- Candidate source-lead tracking without promoting unverified material to evidence
- Source independence warnings in future agent answers

### 4.8 Graph Entity Enrichment

Purpose:
Test graph traversal and relationship discovery over a richer but still bounded entity set.

Needed coverage:

- Core actors and groups tied to the above clusters
- Sub-events: caravan, march, scouting, wells, battle, prisoners, ransom, spoils
- Places and objects required for traversal
- Count entities needed for variant clusters
- Source-authority and work nodes required for dependency modeling

Expected graph value:

- The agent can answer through graph neighborhoods, not only keyword matches
- `unmodeled_entity_reference_ids()` shrinks for the targeted clusters
- Entity expansion remains selective rather than full prosopography

## 5. Non-Goals

This pass will not:

- Ingest every Badr passage from every selected source.
- Build a full participant prosopography.
- Treat Musa ibn Uqba or Urwa letters as direct evidence without verified source text.
- Bulk-import OpenITI or BADR Project data.
- Add final reliability scoring.
- Decide final historical truth between variants.
- Build the LLM agent layer itself.

## 6. Data Model Expectations

The pass should continue using the existing MVP files:

- `data/badr/source_works.json`
- `data/badr/witnesses.json`
- `data/badr/passages.jsonl`
- `data/badr/assertions.jsonl`
- `data/badr/entities.json`
- `data/badr/ingestion_queue.json`

New passages should be rights-safe paraphrase anchors unless the source text is clearly reusable. Each new assertion should include:

- stable assertion ID
- embedded claim object
- passage ID
- assertion type
- confidence
- extraction method
- review status
- notes explaining source boundary or reliability caution where relevant

New claims should use stable entity IDs and source-layer qualifiers so the graph can group and compare them.

## 7. Queue Status Rules

Update `ingestion_queue.json` conservatively:

- Use `architecture_test_completed_with_selected_anchors` when a source is sufficiently represented for this pass but not exhaustive.
- Use `partially_ingested_verified_paraphrases` when important architecture-test evidence remains missing.
- Use `source_lead_only_needs_direct_text` for sources like Musa ibn Uqba if no direct text is ingested.
- Use `verified_for_mapping_no_direct_import` for datasets that are mapped but not imported.

The queue should remain honest about incompleteness.

## 8. Testing Strategy

Add tests before data edits.

The tests should verify:

1. The corpus count increases by the expected number of passages, claims, assertions, and entities.
2. Each target cluster has evidence from more than one source family where possible.
3. Cause, angels, prisoners, spoils, and count clusters contain source-layer distinctions.
4. Source-dependency leads remain separate from direct evidence.
5. Queue evidence IDs resolve to existing claims, assertions, passages, and entities.
6. Graph helpers return expected claims/evidence for newly enriched entities and sub-events.

The implementation should also keep the full `unittest` suite passing.

## 9. Success Criteria

The pass succeeds when the Badr corpus can support architecture tests for:

1. Disagreement-first answers over numerical and narrative variants.
2. Cross-source relationship discovery for causes, angels, prisoners, spoils, and battlefield decisions.
3. Source-family comparison across Quran, hadith, seerah, tarikh, maghazi, tafsir, and modern academic layers.
4. Source-dependency cautions that prevent false independence.
5. Graph traversal over entities, sub-events, motifs, counts, and source authorities.
6. Clear boundaries between direct evidence, secondary analysis, source leads, and generated hypotheses.

## 10. Implementation Approach

The implementation plan should break this into small batches:

1. Add architecture-test red tests and queue integrity checks.
2. Expand entities and sub-events for the target clusters.
3. Add selected missing Quran, hadith, tafsir, and legal anchors.
4. Add selected seerah, tarikh, maghazi, and prosopography anchors.
5. Add selected modern/reference orientation anchors only where they support architecture testing.
6. Update graph modeling targets and queue statuses.
7. Run full verification and commit.

Each batch should be independently testable and should avoid unrelated refactoring.
