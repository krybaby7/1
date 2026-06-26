# Grounded Answer Quality Repair Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make broad comparisons source-scope aware, retrieve genuine report variants without confusing corroboration, package atomic claim evidence, and reject truncated or invalidly cited LLM drafts.

**Architecture:** Extend the existing planner → retrieval → agent → prompt → web/CLI pipeline. Query planning resolves optional source scope and can stop before candidate retrieval for clarification; retrieval separately models evidence role, source scope, and variant clusters; LLM output is accepted only after provider truncation checks and deterministic citation validation.

**Tech Stack:** Python 3.11+ standard library, frozen dataclasses and enums, `unittest`, local JSON/JSONL Badr fixtures, `argparse`, `http.server`, browser JavaScript.

---

## Working-State Constraints

Implementation occurs in the existing dedicated worktree:

```text
C:\Users\adami\projects\Hobby\Quran Research\.worktrees\ihde-mvp
```

Preserve and incorporate the current uncommitted edits in:

- `.gitignore`
- `islamic_history_engine/llm.py`
- `tests/test_ihde_llm.py`
- local ignored `.env`

Do not modify files in `data/badr`. The fixture must prove the generic behavior without corpus edits.

Run tests from the worktree root. Use `python -m unittest`, not pytest.

## File Responsibility Map

- `islamic_history_engine/models.py`: shared `SourceScope` enum.
- `islamic_history_engine/retrieval.py`: scope planning, clarification gate, evidence metadata, report cluster/signature rules, analytical perspective selection, budgets.
- `islamic_history_engine/agent.py`: optional source-scope API and scope-specific response types.
- `islamic_history_engine/render.py`: clarification, report, analysis, and layered deterministic rendering.
- `islamic_history_engine/llm.py`: Anthropic max-token configuration, truncation detection, claim-scoped prompts, fixed citation grammar, draft validation.
- `islamic_history_engine/web.py`: optional API scope, clarification buttons, deterministic LLM fallback reasons.
- `islamic_history_engine/cli.py`: optional `--source-scope` and deterministic fallback behavior.
- `islamic_history_engine/retrieval_eval.py`: scoped benchmark cases and distinct-signature metrics.
- `tests/test_ihde_*.py`: offline acceptance and regression coverage.
- `.env`: local ignored configuration only; add `IHDE_LLM_MAX_TOKENS=3500`.

---

### Task 1: Source Scope Planning and Pre-Retrieval Clarification

**Files:**
- Modify: `islamic_history_engine/models.py`
- Modify: `islamic_history_engine/retrieval.py`
- Modify: `islamic_history_engine/agent.py`
- Modify: `islamic_history_engine/retrieval_eval.py`
- Modify: `tests/test_ihde_models.py`
- Modify: `tests/test_ihde_retrieval_orchestrator.py`
- Modify: `tests/test_ihde_agent.py`
- Modify: `tests/test_ihde_retrieval_evaluation.py`

- [ ] **Step 1: Add failing enum and planning tests**

Add imports and tests equivalent to:

```python
from unittest.mock import Mock

from islamic_history_engine.models import SourceScope
from islamic_history_engine.retrieval import RetrievalOrchestrator


def test_source_scope_values_are_stable(self):
    self.assertEqual("reports", SourceScope.REPORTS.value)
    self.assertEqual("analysis", SourceScope.ANALYSIS.value)
    self.assertEqual("both", SourceScope.BOTH.value)


def test_planner_resolves_explicit_scope_phrases(self):
    planner = self.orchestrator.planner
    self.assertIs(
        SourceScope.REPORTS,
        planner.plan("Compare classical reports about Badr").source_scope,
    )
    self.assertIs(
        SourceScope.ANALYSIS,
        planner.plan("Compare modern historians on Badr").source_scope,
    )
    self.assertIs(
        SourceScope.BOTH,
        planner.plan("Compare both reports and modern analysis of Badr").source_scope,
    )


def test_explicit_argument_precedes_query_wording(self):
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


def test_agent_exposes_clarification_without_evidence(self):
    response = self.agent.answer("Where do sources disagree or vary about Badr?")
    self.assertEqual("clarification_required", response.output_type)
    self.assertEqual([], response.evidence_records)
    self.assertEqual(
        [SourceScope.REPORTS, SourceScope.ANALYSIS, SourceScope.BOTH],
        response.clarification_options,
    )
```

Place the enum test in `test_ihde_models.py`. Use the existing retrieval-orchestrator setup for planner tests. Add this setup to `ResearchAgentTests` for the agent clarification test and later scoped-agent tests:

```python
def setUp(self):
    self.corpus = load_corpus(FIXTURE_ROOT)
    self.agent = ResearchAgent.from_corpus(self.corpus)
```

Update existing broad-comparison retrieval and agent tests to pass `SourceScope.REPORTS` when they intend to test retrieval rather than clarification.

- [ ] **Step 2: Run the targeted tests and verify RED**

Run:

```powershell
python -m unittest tests.test_ihde_models tests.test_ihde_retrieval_orchestrator tests.test_ihde_agent tests.test_ihde_retrieval_evaluation -v
```

Expected: FAIL because `SourceScope`, `RetrievalPlan.source_scope`, `RetrievalPlan.clarification_required`, and planner/orchestrator scope parameters do not exist.

- [ ] **Step 3: Add the enum and planner contract**

Add to `models.py` after `SourceFamily`:

```python
class SourceScope(str, Enum):
    REPORTS = "reports"
    ANALYSIS = "analysis"
    BOTH = "both"
```

Extend `RetrievalPlan`:

```python
source_scope: SourceScope | None = None
clarification_required: bool = False
```

Add phrase sets and scope resolution in `retrieval.py`:

```python
REPORT_SCOPE_PHRASES = (
    "classical reports",
    "transmitted reports",
    "premodern accounts",
)
ANALYSIS_SCOPE_PHRASES = (
    "modern historians",
    "modern analysis",
    "modern scholarship",
    "historiography",
)
BOTH_SCOPE_PHRASES = (
    "both",
    "reports and modern analysis",
    "reports and modern historians",
)


def _explicit_scope_from_query(query: str) -> SourceScope | None:
    lowered = " ".join(query.lower().split())
    if any(phrase in lowered for phrase in BOTH_SCOPE_PHRASES):
        return SourceScope.BOTH
    if any(phrase in lowered for phrase in REPORT_SCOPE_PHRASES):
        return SourceScope.REPORTS
    if any(phrase in lowered for phrase in ANALYSIS_SCOPE_PHRASES):
        return SourceScope.ANALYSIS
    return None
```

Change signatures and planning:

```python
def plan(
    self,
    query: str,
    source_scope: SourceScope | None = None,
) -> RetrievalPlan:
    terms = sorted(_tokens(query))
    expanded_terms = sorted(_expand_terms(terms, query))
    intent = _intent_for_terms(terms)
    target_entity_ids = tuple(self._target_entity_ids(query, set(expanded_terms)))
    broad = self._is_broad_query(set(terms), target_entity_ids, intent)
    resolved_scope = source_scope or _explicit_scope_from_query(query)
    clarification_required = (
        intent == "compare"
        and broad
        and resolved_scope is None
    )
```

Change `RetrievalOrchestrator.retrieve`:

```python
def retrieve(
    self,
    query: str,
    source_scope: SourceScope | None = None,
) -> EvidencePackage:
    plan = self.planner.plan(query, source_scope=source_scope)
    if plan.clarification_required or _should_refuse_before_retrieval(plan, self.corpus):
        return EvidencePackage(plan=plan)
    candidates: list[RetrievalCandidate] = []
    candidates.extend(self.hybrid_retriever.retrieve(plan))
    candidates.extend(self.vector_retriever.retrieve(plan))
    candidates.extend(self.learned_sparse_retriever.retrieve(plan))
    expanded = self.graph_expander.expand(plan, candidates)
    return self.package_builder.build(plan, expanded)
```

Add the minimal agent clarification contract:

```python
@dataclass(frozen=True)
class AgentResponse:
    mode: AgentMode
    output_type: str
    summary: str
    evidence_passage_ids: list[str] = field(default_factory=list)
    claim_ids: list[str] = field(default_factory=list)
    hypothesis_ids: list[str] = field(default_factory=list)
    disagreement_first: bool = False
    evidence_records: list[AgentEvidenceRecord] = field(default_factory=list)
    source_scope: SourceScope | None = None
    clarification_options: list[SourceScope] = field(default_factory=list)


def answer(
    self,
    query: str,
    source_scope: SourceScope | None = None,
) -> AgentResponse:
    mode = classify_query(query)
    if mode is AgentMode.COMPARE:
        package = self.orchestrator.retrieve(query, source_scope=source_scope)
        if package.plan.clarification_required:
            return AgentResponse(
                mode=mode,
                output_type="clarification_required",
                summary="Choose which source layer to compare.",
                clarification_options=[
                    SourceScope.REPORTS,
                    SourceScope.ANALYSIS,
                    SourceScope.BOTH,
                ],
            )
        return self._compare_package(package)
    if mode is AgentMode.DISCOVERY:
        return self._discover(query)
    return self._answer(query)
```

Refactor the existing comparison body into `_compare_package(package)` so retrieval is not called twice.

Add `source_scope` to the benchmark case now so the pre-existing broad retrieval benchmark remains intentional:

```python
@dataclass(frozen=True)
class RetrievalBenchmarkCase:
    id: str
    question: str
    expected_claim_ids: tuple[str, ...] = field(default_factory=tuple)
    expected_assertion_ids: tuple[str, ...] = field(default_factory=tuple)
    expected_source_lead_assertion_ids: tuple[str, ...] = field(default_factory=tuple)
    forbidden_prompt_ids: tuple[str, ...] = field(default_factory=tuple)
    min_source_work_count: int = 0
    min_source_family_count: int = 0
    min_variant_cluster_count: int = 0
    max_selected_assertion_count: int | None = None
    max_direct_assertion_count: int | None = None
    max_prompt_char_count: int | None = None
    expect_refusal: bool = False
    expected_cautioned_assertion_ids: tuple[str, ...] = field(default_factory=tuple)
    expect_no_direct_evidence: bool = False
    source_scope: SourceScope | None = None


package = orchestrator.retrieve(case.question, source_scope=case.source_scope)
```

Set the existing `broad-disagreement` case to `source_scope=SourceScope.REPORTS` as a transitional green state. Task 10 converts that case to the unscoped clarification benchmark and adds separate scoped report, analysis, and both cases.

- [ ] **Step 4: Run the targeted tests and verify GREEN**

Run:

```powershell
python -m unittest tests.test_ihde_models tests.test_ihde_retrieval_orchestrator tests.test_ihde_agent tests.test_ihde_retrieval_evaluation -v
```

Expected: PASS. The unscoped broad query returns a clarification plan without invoking candidate retrievers.

- [ ] **Step 5: Commit**

```powershell
git add islamic_history_engine/models.py islamic_history_engine/retrieval.py islamic_history_engine/agent.py islamic_history_engine/retrieval_eval.py tests/test_ihde_models.py tests/test_ihde_retrieval_orchestrator.py tests/test_ihde_agent.py tests/test_ihde_retrieval_evaluation.py
git commit -m "feat: plan source-scoped comparisons"
```

---

### Task 2: Independent Evidence Role, Source Scope, Cluster ID, and Anchors

**Files:**
- Modify: `islamic_history_engine/retrieval.py`
- Modify: `tests/test_ihde_retrieval_orchestrator.py`

- [ ] **Step 1: Add failing evidence-metadata and role tests**

Add tests that select known records and assert all independent dimensions:

```python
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
    self.assertIn(
        "assertion:tabari-badr-trigger-amr-hadrami",
        [record.assertion_id for record in direct.direct_records],
    )

    leads = self.orchestrator.retrieve(
        "What source leads does the corpus preserve for Urwa?"
    )
    self.assertIn(
        "assertion:tabari-badr-isnad-source-variant",
        [record.assertion_id for record in leads.source_lead_records],
    )


def test_name_and_prose_mentions_do_not_create_source_leads(self):
    claim = replace(
        self.corpus.claims["claim:tabari-badr-trigger-amr-hadrami"],
        text="Urwa transmits this direct event report.",
    )
    self.corpus.claims[claim.id] = claim
    builder = EvidencePackageBuilder(self.corpus)
    assertion = self.corpus.assertions["assertion:tabari-badr-trigger-amr-hadrami"]
    self.assertFalse(builder._is_source_lead(claim, assertion))
```

Also add cases for:

- `SourceFamily.DATASET` → source lead.
- Predicate fragment `source_dependency`, `source_transmission`, or `transmission_variant` → source lead.
- Exact `material_type` value `source_lead` or `source_dependency` → source lead.
- Boolean `not_independent_confirmation=true` or complete marker `not_independent_direct_event_confirmation` → source lead.

- [ ] **Step 2: Run the tests and verify RED**

Run:

```powershell
python -m unittest tests.test_ihde_retrieval_orchestrator -v
```

Expected: FAIL because retrieval records lack `source_scope`, `variant_cluster_id`, and `citation_anchors`, and current prose/name scanning over-classifies source leads.

- [ ] **Step 3: Extend retrieval records and exact classifiers**

Use this record shape:

```python
@dataclass(frozen=True)
class RetrievalEvidenceRecord:
    assertion_id: str
    claim_id: str
    passage_id: str
    assertion_type: AssertionType
    confidence: float
    review_status: ReviewStatus
    evidence_role: str = "direct"
    source_scope: SourceScope = SourceScope.REPORTS
    variant_cluster_id: str = ""
    citation_anchors: dict[str, str] = field(default_factory=dict)
    analysis_relation_kind: str = ""
```

Define exact markers:

```python
SOURCE_LEAD_PREDICATE_FRAGMENTS = {
    "source_dependency",
    "source_transmission",
    "transmission_variant",
}
SOURCE_LEAD_MATERIAL_TYPES = {"source_lead", "source_dependency"}
NOT_INDEPENDENT_MARKER = "not_independent_direct_event_confirmation"
ANALYSIS_FAMILIES = {SourceFamily.MODERN_ACADEMIC, SourceFamily.MODERN_MUSLIM}
```

Implement helpers that inspect structured fields only:

```python
def _metadata_marks_not_independent(*metadata_values: dict[str, object]) -> bool:
    for metadata in metadata_values:
        if metadata.get("not_independent_confirmation") is True:
            return True
        for value in metadata.values():
            if NOT_INDEPENDENT_MARKER in str(value).lower():
                return True
    return False


def _source_scope_for(
    claim: Claim,
    passage,
    witness,
    source_work,
) -> SourceScope:
    if source_work.family in ANALYSIS_FAMILIES:
        return SourceScope.ANALYSIS
    if source_work.metadata.get("source_family_role") == "secondary_analysis":
        return SourceScope.ANALYSIS
    if passage.metadata.get("secondary_analysis") is True:
        return SourceScope.ANALYSIS
    if any(
        marker in str(claim.qualifiers).lower()
        for marker in ("modern_analysis", "methodological", "historiographical")
    ):
        return SourceScope.ANALYSIS
    return SourceScope.REPORTS
```

Replace `_is_source_lead` with structured checks only:

```python
def _is_source_lead(self, claim: Claim, assertion: Assertion) -> bool:
    passage = self.corpus.passages[assertion.passage_id]
    witness = self.corpus.witnesses[passage.witness_id]
    source_work = self.corpus.source_works[witness.source_work_id]
    predicate = claim.predicate.lower()
    material_type = str(claim.qualifiers.get("material_type", "")).lower()
    return (
        source_work.family is SourceFamily.DATASET
        or any(fragment in predicate for fragment in SOURCE_LEAD_PREDICATE_FRAGMENTS)
        or material_type in SOURCE_LEAD_MATERIAL_TYPES
        or _metadata_marks_not_independent(
            claim.qualifiers,
            passage.metadata,
            witness.metadata,
            source_work.metadata,
        )
    )
```

Build each evidence record from the candidate, passage, and source work so `variant_cluster_id` and anchors are retained.

Retain source leads under these rules:

```python
if record.evidence_role == "source_lead":
    if plan.source_boundary:
        source_lead_records.append(record)
    elif (
        record.source_scope is SourceScope.ANALYSIS
        and plan.source_scope in {SourceScope.ANALYSIS, SourceScope.BOTH}
    ):
        source_lead_records.append(record)
    continue
```

This keeps analytical source leads such as publisher metadata or dependency propositions available in the analysis layer while preventing them from becoming direct report evidence.

- [ ] **Step 4: Filter candidate lists by resolved source scope**

Before graph expansion, filter every route’s candidates:

```python
def _candidate_matches_scope(
    corpus: Corpus,
    candidate: RetrievalCandidate,
    source_scope: SourceScope | None,
) -> bool:
    if source_scope in {None, SourceScope.BOTH}:
        return True
    assertion = corpus.assertions[candidate.assertion_id]
    claim = corpus.claims[assertion.claim_id]
    passage = corpus.passages[assertion.passage_id]
    witness = corpus.witnesses[passage.witness_id]
    source_work = corpus.source_works[witness.source_work_id]
    return _source_scope_for(claim, passage, witness, source_work) is source_scope
```

Apply it immediately after each hybrid/vector/sparse route returns candidates and again to graph-expanded candidates.

- [ ] **Step 5: Run the tests and verify GREEN**

Run:

```powershell
python -m unittest tests.test_ihde_retrieval_orchestrator -v
```

Expected: PASS. Urwa direct evidence remains direct, source relations are leads, and modern analysis remains analysis without automatically becoming a lead.

- [ ] **Step 6: Commit**

```powershell
git add islamic_history_engine/retrieval.py tests/test_ihde_retrieval_orchestrator.py
git commit -m "feat: propagate explicit evidence metadata"
```

---

### Task 3: Genuine Report Variant Clusters and Scope Budgets

**Files:**
- Modify: `islamic_history_engine/retrieval.py`
- Modify: `tests/test_ihde_retrieval_orchestrator.py`

- [ ] **Step 1: Add failing cluster-key and signature tests**

Add tests for the exact algorithm:

```python
def test_participant_cluster_key_separates_muslim_and_opposing_sides(self):
    muslim = self.corpus.claims["claim:muslim-badr-muslim-count-319"]
    opposing = self.corpus.claims["claim:muslim-badr-enemy-count-1000"]
    self.assertNotEqual(
        _comparison_cluster_key(self.corpus, muslim),
        _comparison_cluster_key(self.corpus, opposing),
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
        },
    )
    self.assertEqual(_contrast_signature(left), _contrast_signature(right))


def test_identical_signatures_are_corroboration_not_a_variant_cluster(self):
    package = self.orchestrator.retrieve(
        "Compare classical reports of casualty counts at Badr",
        source_scope=SourceScope.REPORTS,
    )
    for cluster_id in package.variant_cluster_ids:
        self.assertGreaterEqual(
            len(package.distinct_signatures_by_cluster[cluster_id]),
            2,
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
            len({_contrast_signature(self.corpus.claims[r.claim_id]) for r in records}),
            2,
        )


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
        len([r for r in reports.direct_records if r.source_scope is SourceScope.REPORTS]),
        24,
    )
    self.assertLessEqual(
        len([r for r in both.direct_records if r.source_scope is SourceScope.REPORTS]),
        18,
    )
    self.assertLessEqual(
        len([r for r in both.direct_records if r.source_scope is SourceScope.ANALYSIS]),
        6,
    )
```

Add a synthetic singleton claim and assert it is not selected merely because it shares the event/predicate.

- [ ] **Step 2: Run and verify RED**

Run:

```powershell
python -m unittest tests.test_ihde_retrieval_orchestrator -v
```

Expected: FAIL because the current graph expansion groups by predicate/discriminator without deterministic contrast-signature qualification.

- [ ] **Step 3: Implement exact cluster keys and signatures**

Add:

```python
COMPARISON_DIMENSIONS_BY_PREDICATE = {
    "reports_participant_count": ("side",),
}
EXCLUDED_SIGNATURE_QUALIFIER_KEYS = {
    "source_work",
    "source_layer",
    "source_family",
    "collection",
    "transmitter",
    "material_type",
    "variant",
    "variant_cluster",
    "source_boundary",
    "provider",
    "candidate_source_id",
    "fixture_scope",
    "extraction_method",
    "review_status",
}
EXCLUDED_SIGNATURE_KEY_FRAGMENTS = {
    "anchor",
    "assertion",
    "edition",
    "hadith",
    "passage",
    "report_number",
    "uri",
    "url",
    "verse",
    "witness",
}
```

Implement deterministic normalization:

```python
def _normalized_signature_value(value: object) -> object:
    if isinstance(value, dict):
        return tuple(
            sorted((str(key), _normalized_signature_value(item)) for key, item in value.items())
        )
    if isinstance(value, (list, tuple, set)):
        return tuple(sorted(_normalized_signature_value(item) for item in value))
    return str(value)


def _comparison_subject_ids(corpus: Corpus, claim: Claim) -> tuple[str, ...]:
    event_ids = tuple(
        sorted(
            entity_id
            for entity_id in claim.subject_ids
            if corpus.entities.get(entity_id)
            and corpus.entities[entity_id].entity_type is EntityType.EVENT
        )
    )
    if event_ids:
        return event_ids
    return tuple(
        sorted(
            entity_id
            for entity_id in claim.subject_ids
            if not entity_id.startswith(("work:", "source:", "witness:", "passage:", "verse:"))
        )
    )


def _comparison_cluster_key(corpus: Corpus, claim: Claim) -> tuple[object, ...]:
    dimensions = COMPARISON_DIMENSIONS_BY_PREDICATE.get(claim.predicate, ())
    return (
        _comparison_subject_ids(corpus, claim),
        claim.predicate,
        tuple(
            sorted(
                (key, _normalized_signature_value(claim.qualifiers.get(key)))
                for key in dimensions
            )
        ),
    )


def _cluster_id_from_key(key: tuple[object, ...]) -> str:
    subject_ids, predicate, dimensions = key
    subject_part = "+".join(subject_ids)
    dimension_part = ":".join(
        f"{name}={value}"
        for name, value in dimensions
    )
    suffix = f":{dimension_part}" if dimension_part else ""
    return f"variant:{subject_part}:{predicate}{suffix}"


def _contrast_signature(claim: Claim) -> tuple[object, ...]:
    qualifiers = []
    for key, value in claim.qualifiers.items():
        normalized_key = key.lower()
        if normalized_key in EXCLUDED_SIGNATURE_QUALIFIER_KEYS:
            continue
        if "caution" in normalized_key or normalized_key.startswith("rights"):
            continue
        if normalized_key.endswith("_rights"):
            continue
        if any(fragment in normalized_key for fragment in EXCLUDED_SIGNATURE_KEY_FRAGMENTS):
            continue
        qualifiers.append((normalized_key, _normalized_signature_value(value)))
    return (tuple(sorted(claim.object_ids)), tuple(sorted(qualifiers)))
```

- [ ] **Step 4: Qualify graph clusters before expansion**

Replace predicate-only broad grouping with:

```python
grouped: dict[tuple[object, ...], list[Claim]] = {}
for claim in report_claims:
    grouped.setdefault(_comparison_cluster_key(self.corpus, claim), []).append(claim)

for key, claims in grouped.items():
    support_backed = [
        claim for claim in claims if _support_records_for_claim(self.graph, claim.id)
    ]
    signatures = {_contrast_signature(claim) for claim in support_backed}
    if len(signatures) < 2:
        continue
    cluster_id = _cluster_id_from_key(key)
    expanded.extend(self._cluster_candidates(cluster_id, support_backed, score=2.8))
```

Ensure candidate and evidence records retain the generated `variant_cluster_id`.

- [ ] **Step 5: Select two distinct signatures per included report cluster**

In `EvidencePackageBuilder`, group report records by `variant_cluster_id`, select the highest fused-score representative for each signature, and include the first two distinct signatures before filling other slots.

Use exact caps:

```python
REPORTS_ONLY_CAP = 24
ANALYSIS_ONLY_CAP = 8
BOTH_REPORT_CAP = 18
BOTH_ANALYSIS_CAP = 6
```

Populate an `EvidencePackage.distinct_signatures_by_cluster` mapping for evaluation:

```python
distinct_signatures_by_cluster: dict[str, tuple[tuple[object, ...], ...]] = field(
    default_factory=dict
)
```

- [ ] **Step 6: Run and verify GREEN**

Run:

```powershell
python -m unittest tests.test_ihde_retrieval_orchestrator -v
```

Expected: PASS. Corroboration does not qualify clusters, participant sides remain separate, and selected clusters contain two distinct representatives.

- [ ] **Step 7: Commit**

```powershell
git add islamic_history_engine/retrieval.py tests/test_ihde_retrieval_orchestrator.py
git commit -m "feat: retrieve genuine report variants"
```

---

### Task 4: Analytical Perspectives, Clarification Responses, and Deterministic Rendering

**Files:**
- Modify: `islamic_history_engine/retrieval.py`
- Modify: `islamic_history_engine/agent.py`
- Modify: `islamic_history_engine/render.py`
- Modify: `tests/test_ihde_agent.py`

- [ ] **Step 1: Add failing agent and rendering tests**

Add tests:

```python
def test_analysis_scope_returns_heterogeneous_perspectives(self):
    response = self.agent.answer(
        "Compare modern historians on Badr",
        source_scope=SourceScope.ANALYSIS,
    )
    self.assertEqual("analysis_comparison", response.output_type)
    predicates = {
        self.corpus.claims[record.claim_id].predicate
        for record in response.evidence_records
    }
    self.assertGreaterEqual(len(predicates), 3)
    self.assertTrue(
        all(record.source_scope is SourceScope.ANALYSIS for record in response.evidence_records)
    )


def test_analysis_disagreement_requires_structured_relation(self):
    response = self.agent.answer(
        "Compare modern historians on Badr",
        source_scope=SourceScope.ANALYSIS,
    )
    markdown = render_response(response, self.corpus)
    self.assertIn("## Analytical Perspectives", markdown)
    self.assertNotIn("## Disagreement First", markdown)
    self.assertIn("challenge", markdown.lower())


def test_both_scope_returns_separate_layers(self):
    response = self.agent.answer(
        "Compare both reports and modern analysis of Badr",
        source_scope=SourceScope.BOTH,
    )
    self.assertEqual("layered_comparison", response.output_type)
    markdown = render_response(response, self.corpus)
    self.assertIn("### Report Variants", markdown)
    self.assertIn("### Analytical Perspectives", markdown)
```

Update existing broad comparison agent tests to pass `SourceScope.REPORTS`.

- [ ] **Step 2: Run and verify RED**

Run:

```powershell
python -m unittest tests.test_ihde_agent -v
```

Expected: FAIL because the agent has no optional scope, clarification fields, or analysis/layered output types.

- [ ] **Step 3: Implement analytical perspective selection**

Add:

```python
ANALYTICAL_RELATION_KINDS = {
    "challenges_trade_based_rise_of_islam_explanation": "challenge",
}
```

For analysis records, combine analysis-scoped direct and source-lead records, retain the existing fused score, and perform source-work round-robin:

Allow structured analytical counters during compare packaging:

```python
allowed_assertion_types = SUPPORT_ASSERTION_TYPES
if (
    plan.intent == "compare"
    and plan.source_scope in {SourceScope.ANALYSIS, SourceScope.BOTH}
):
    allowed_assertion_types = (
        SUPPORT_ASSERTION_TYPES
        | {AssertionType.DENIES, AssertionType.QUALIFIES}
    )
```

```python
def _source_work_id_for_assertion(corpus: Corpus, assertion_id: str) -> str:
    assertion = corpus.assertions[assertion_id]
    passage = corpus.passages[assertion.passage_id]
    witness = corpus.witnesses[passage.witness_id]
    return witness.source_work_id


def _shape_analysis_records(
    self,
    records: list[RetrievalEvidenceRecord],
    fused: list[RetrievalCandidate],
    cap: int,
) -> list[RetrievalEvidenceRecord]:
    score_by_assertion = {item.assertion_id: item.score for item in fused}
    by_work: dict[str, list[RetrievalEvidenceRecord]] = {}
    for record in records:
        work_id = _source_work_id_for_assertion(self.corpus, record.assertion_id)
        by_work.setdefault(work_id, []).append(record)
    for work_records in by_work.values():
        work_records.sort(key=lambda r: (-score_by_assertion.get(r.assertion_id, 0.0), r.assertion_id))
    selected = [
        work_records.pop(0)
        for _, work_records in sorted(by_work.items())
        if work_records
    ][:cap]
    remaining = sorted(
        (record for work_records in by_work.values() for record in work_records),
        key=lambda r: (-score_by_assertion.get(r.assertion_id, 0.0), r.assertion_id),
    )
    return [*selected, *remaining[: max(0, cap - len(selected))]]
```

The selected analysis records count together against the 8-record or 6-record analysis budget, then return to `direct_records` or `source_lead_records` according to their unchanged `evidence_role`.

Set `analysis_relation_kind` from `DENIES`, `QUALIFIES`, or the exact registered predicate. Do not inspect claim prose.

- [ ] **Step 4: Extend agent response types**

Extend records and response:

```python
@dataclass(frozen=True)
class AgentEvidenceRecord:
    assertion_id: str
    claim_id: str
    passage_id: str
    assertion_type: AssertionType
    confidence: float
    review_status: ReviewStatus
    evidence_role: str = "direct"
    source_scope: SourceScope = SourceScope.REPORTS
    variant_cluster_id: str = ""
    citation_anchors: dict[str, str] = field(default_factory=dict)
    analysis_relation_kind: str = ""
```

Use the `AgentResponse` source-scope and clarification fields introduced in Task 1. In `_compare_package`, return the scope-specific response:

```python
if package.plan.source_scope is SourceScope.ANALYSIS:
    output_type = "analysis_comparison"
elif package.plan.source_scope is SourceScope.BOTH:
    output_type = "layered_comparison"
else:
    output_type = "disagreement_map"
```

Apply exact evidence gates:

```python
report_records = [
    record for record in evidence_records
    if record.source_scope is SourceScope.REPORTS
]
analysis_records = [
    record for record in evidence_records
    if record.source_scope is SourceScope.ANALYSIS
]
scope = package.plan.source_scope
if scope is SourceScope.REPORTS and not package.variant_cluster_ids:
    return _insufficient_response(AgentMode.COMPARE)
if scope is SourceScope.ANALYSIS and not analysis_records:
    return _insufficient_response(AgentMode.COMPARE)
if scope is SourceScope.BOTH and (
    not package.variant_cluster_ids or not analysis_records
):
    return _insufficient_response(AgentMode.COMPARE)
```

Then return `disagreement_map`, `analysis_comparison`, or `layered_comparison`.

- [ ] **Step 5: Render scope-specific deterministic responses**

In `render_response`, branch by `output_type` before generic mode:

```python
if response.output_type == "clarification_required":
    lines.extend(["## Clarification Required", "", response.summary, ""])
    for option in response.clarification_options:
        lines.append(f"- `{option.value}`")
elif response.output_type == "analysis_comparison":
    lines.extend(["## Analytical Perspectives", "", response.summary, ""])
elif response.output_type == "layered_comparison":
    lines.extend(["## Layered Comparison", "", response.summary, ""])
elif response.output_type == "disagreement_map":
    lines.extend(["## Report Variants", "", response.summary, ""])
```

After adding the common `## Evidence` heading, group layered evidence:

```python
if response.output_type == "layered_comparison":
    lines.extend(["### Report Variants", ""])
    _append_evidence_records(
        lines,
        [r for r in response.evidence_records if r.source_scope is SourceScope.REPORTS],
        corpus,
    )
    lines.extend(["### Analytical Perspectives", ""])
    _append_evidence_records(
        lines,
        [r for r in response.evidence_records if r.source_scope is SourceScope.ANALYSIS],
        corpus,
    )
else:
    _append_evidence_records(lines, response.evidence_records, corpus)
```

Show `analysis_relation_kind` only when populated.

Include `AssertionType.QUALIFIES` in deterministic counter/qualification grouping so it is not rendered as generic “other evidence.”

- [ ] **Step 6: Run and verify GREEN**

Run:

```powershell
python -m unittest tests.test_ihde_agent -v
```

Expected: PASS with clarification, analysis, and layered render tests.

- [ ] **Step 7: Commit**

```powershell
git add islamic_history_engine/retrieval.py islamic_history_engine/agent.py islamic_history_engine/render.py tests/test_ihde_agent.py
git commit -m "feat: render scoped comparison responses"
```

---

### Task 5: Claim-Scoped Prompt Packages and Explicit Evidence Roles

**Files:**
- Modify: `islamic_history_engine/llm.py`
- Modify: `tests/test_ihde_llm.py`
- Modify: `tests/test_ihde_retrieval_orchestrator.py`

- [ ] **Step 1: Add failing sibling-isolation and role-propagation tests**

Add a synthetic passage containing two facts while selecting one assertion:

```python
def test_prompt_never_includes_unselected_sibling_fact_from_same_passage(self):
    assertion = self.corpus.assertions["assertion:muslim-1763-muslim-count-319"]
    passage = self.corpus.passages[assertion.passage_id]
    self.corpus.passages[passage.id] = replace(
        passage,
        text=passage.text + " SECRET_SIBLING_FACT: seventy prisoners were captured.",
    )
    response = _response_for_assertions(self.corpus, [assertion.id])

    package = build_grounded_prompt_package(
        "What was the Muslim force count at Badr?",
        response,
        self.corpus,
    )

    self.assertIn(self.corpus.claims[assertion.claim_id].text, package.prompt)
    self.assertNotIn("SECRET_SIBLING_FACT", package.prompt)
    self.assertFalse(hasattr(package.evidence_items[0], "passage_text"))
```

Replace the old Musa/Urwa name-heuristic test with:

```python
def test_prompt_uses_propagated_evidence_role_without_name_heuristics(self):
    agent = ResearchAgent.from_corpus(self.corpus)
    direct = agent.answer(
        "What classical reports describe Badr's trigger?",
        source_scope=SourceScope.REPORTS,
    )
    package = build_grounded_prompt_package("question", direct, self.corpus)
    urwa = next(
        item for item in package.evidence_items
        if item.assertion_id == "assertion:tabari-badr-trigger-amr-hadrami"
    )
    self.assertEqual("direct", urwa.evidence_role)

    leads = agent.answer("What source leads does the corpus preserve for Urwa?")
    lead_package = build_grounded_prompt_package("question", leads, self.corpus)
    transmission = next(
        item for item in lead_package.evidence_items
        if item.assertion_id == "assertion:tabari-badr-isnad-source-variant"
    )
    self.assertEqual("source_lead", transmission.evidence_role)
```

- [ ] **Step 2: Run and verify RED**

Run:

```powershell
python -m unittest tests.test_ihde_llm tests.test_ihde_retrieval_orchestrator -v
```

Expected: FAIL because prompt items still include full passage text and infer source leads from names/prose.

- [ ] **Step 3: Replace prompt evidence shape**

Change `GroundedEvidenceItem` to:

```python
@dataclass(frozen=True)
class GroundedEvidenceItem:
    assertion_id: str
    claim_id: str
    passage_id: str
    claim_text: str
    citation_anchors: dict[str, str]
    assertion_type: str
    confidence: float
    review_status: str
    evidence_role: str
    source_scope: str
    variant_cluster_id: str
    analysis_relation_kind: str
    source_work_id: str
    source_work_title: str
    source_family: str
    witness_id: str
    witness_label: str
    cautions: dict[str, str] = field(default_factory=dict)
    notes: str = ""
```

Remove `passage_text` from prompt JSON. Populate role, scope, cluster, anchors, and relation only from `AgentEvidenceRecord`.

- [ ] **Step 4: Group prompts by scope, cluster, and role**

Render sections in this order:

```text
## Reports
### Variant cluster: <id>
#### Direct evidence
#### Source leads

## Analysis
### Analytical perspectives
#### Direct evidence
#### Source leads
```

Require:

```text
- Use only atomic claim_text as substantive evidence.
- Cite every substantive statement with [assertion:<id>; claim:<id>; passage:<id>].
- Cover every supplied report variant cluster.
- Keep report variants separate from analytical perspectives.
- Treat evidence_role=source_lead as a lead, never as independent direct confirmation.
```

Include the exact ready-to-copy citation token in each evidence JSON object:

```python
"citation": (
    f"[assertion:{item.assertion_id}; "
    f"claim:{item.claim_id}; passage:{item.passage_id}]"
)
```

Delete `_is_dataset_or_source_lead` and every name/prose heuristic.

- [ ] **Step 5: Run and verify GREEN**

Run:

```powershell
python -m unittest tests.test_ihde_llm tests.test_ihde_retrieval_orchestrator -v
```

Expected: PASS. No full passage text enters prompts, and role classification comes only from retrieval.

- [ ] **Step 6: Commit**

This commit also captures the already-approved uncommitted Anthropic client and dotenv loader baseline in `llm.py`; max-token and truncation behavior remain test-driven in Task 6.

```powershell
git add islamic_history_engine/llm.py tests/test_ihde_llm.py tests/test_ihde_retrieval_orchestrator.py
git commit -m "feat: build claim-scoped prompt packages"
```

---

### Task 6: Anthropic Max Tokens and Provider Truncation Detection

**Files:**
- Modify: `islamic_history_engine/llm.py`
- Modify: `tests/test_ihde_llm.py`
- Modify locally without staging: `.env`

- [ ] **Step 1: Add failing max-token configuration tests**

Add:

```python
def test_anthropic_max_tokens_defaults_to_3500(self):
    client = ihde_llm.configured_llm_client({
        "IHDE_LLM_PROVIDER": "anthropic",
        "IHDE_LLM_MODEL": "claude-test",
        "ANTHROPIC_API_KEY": "key",
    })
    self.assertEqual(3500, client.max_tokens)


def test_anthropic_max_tokens_accepts_positive_integer(self):
    client = ihde_llm.configured_llm_client({
        "IHDE_LLM_PROVIDER": "anthropic",
        "IHDE_LLM_MODEL": "claude-test",
        "ANTHROPIC_API_KEY": "key",
        "IHDE_LLM_MAX_TOKENS": "4096",
    })
    self.assertEqual(4096, client.max_tokens)


def test_anthropic_max_tokens_rejects_invalid_values(self):
    for raw in ("0", "-1", "1.5", "many"):
        with self.subTest(raw=raw):
            with self.assertRaisesRegex(
                ihde_llm.LLMConfigurationError,
                "IHDE_LLM_MAX_TOKENS must be a positive integer",
            ):
                ihde_llm.configured_llm_client({
                    "IHDE_LLM_PROVIDER": "anthropic",
                    "IHDE_LLM_MODEL": "claude-test",
                    "ANTHROPIC_API_KEY": "key",
                    "IHDE_LLM_MAX_TOKENS": raw,
                })
```

- [ ] **Step 2: Add failing truncation tests**

```python
def test_anthropic_max_tokens_stop_reason_raises_without_returning_partial_text(self):
    response = _response_for_assertions(
        self.corpus,
        ["assertion:ibn-ishaq-count-313"],
    )
    package = build_grounded_prompt_package("question", response, self.corpus)
    client = ihde_llm.AnthropicLLMClient(
        model="claude-test",
        api_key="key",
    )
    body = json.dumps({
        "stop_reason": "max_tokens",
        "content": [{"type": "text", "text": "PARTIAL_TEXT"}],
    }).encode()
    with patch("islamic_history_engine.llm.urlopen", return_value=FakeHTTPResponse(body)):
        with self.assertRaises(ihde_llm.LLMTruncationError):
            client.complete(package)


def test_openai_length_finish_reason_raises_without_returning_partial_text(self):
    response = _response_for_assertions(
        self.corpus,
        ["assertion:ibn-ishaq-count-313"],
    )
    package = build_grounded_prompt_package("question", response, self.corpus)
    client = ihde_llm.OpenAICompatibleLLMClient(
        model="test-model",
        api_key="key",
    )
    body = json.dumps({
        "choices": [{
            "finish_reason": "length",
            "message": {"content": "PARTIAL_TEXT"},
        }],
    }).encode()
    with patch("islamic_history_engine.llm.urlopen", return_value=FakeHTTPResponse(body)):
        with self.assertRaises(ihde_llm.LLMTruncationError):
            client.complete(package)
```

- [ ] **Step 3: Run and verify RED**

Run:

```powershell
python -m unittest tests.test_ihde_llm -v
```

Expected: FAIL because the default is 1200, environment parsing is absent, and clients return partial content.

- [ ] **Step 4: Implement configuration and truncation errors**

Add:

```python
class LLMTruncationError(LLMRuntimeError):
    """Raised when a provider stops because the output-token limit was reached."""


def _configured_max_tokens(values: Mapping[str, str]) -> int:
    raw = values.get("IHDE_LLM_MAX_TOKENS", "").strip()
    if not raw:
        return 3500
    try:
        value = int(raw)
    except ValueError as exc:
        raise LLMConfigurationError(
            "IHDE_LLM_MAX_TOKENS must be a positive integer"
        ) from exc
    if value <= 0:
        raise LLMConfigurationError(
            "IHDE_LLM_MAX_TOKENS must be a positive integer"
        )
    return value
```

Pass it only to `AnthropicLLMClient`.

Before extracting provider text:

```python
if data.get("stop_reason") == "max_tokens":
    raise LLMTruncationError("Anthropic response was truncated at max_tokens")
```

and:

```python
choice = data["choices"][0]
if choice.get("finish_reason") == "length":
    raise LLMTruncationError("OpenAI-compatible response was truncated at length")
return str(choice["message"]["content"])
```

Keep `timeout_seconds` unchanged and independent.

- [ ] **Step 5: Update local ignored `.env`**

Add exactly:

```env
IHDE_LLM_MAX_TOKENS=3500
```

Do not stage `.env`; verify `.gitignore` still contains `.env`.

- [ ] **Step 6: Run and verify GREEN**

Run:

```powershell
python -m unittest tests.test_ihde_llm -v
```

Expected: PASS with no network calls.

- [ ] **Step 7: Commit provider code and tests**

```powershell
git add .gitignore islamic_history_engine/llm.py tests/test_ihde_llm.py
git commit -m "feat: reject truncated llm generations"
```

---

### Task 7: Fixed Citation Grammar and Deterministic Draft Validation

**Files:**
- Modify: `islamic_history_engine/llm.py`
- Modify: `tests/test_ihde_llm.py`

- [ ] **Step 1: Add failing citation validation tests**

Use one valid form everywhere:

```text
[assertion:assertion:ibn-ishaq-count-313; claim:claim:badr-muslim-count-313; passage:passage:ibn-ishaq-badr-count]
```

Add tests for:

```python
def test_valid_fixed_grammar_citation_is_accepted(self):
    response = _response_for_assertions(
        self.corpus,
        ["assertion:ibn-ishaq-count-313"],
    )
    client = FakeLLMClient([
        "The report gives about 313 Muslims "
        "[assertion:assertion:ibn-ishaq-count-313; "
        "claim:claim:badr-muslim-count-313; "
        "passage:passage:ibn-ishaq-badr-count]."
    ])
    draft = draft_grounded_answer(
        "What was the Muslim force count at Badr?",
        response,
        self.corpus,
        client,
    )
    self.assertEqual("llm_draft", draft.output_type)


def test_draft_without_citations_is_rejected(self):
    response = _response_for_assertions(
        self.corpus,
        ["assertion:ibn-ishaq-count-313"],
    )
    client = FakeLLMClient(["Uncited answer."])
    with self.assertRaises(ihde_llm.LLMGroundingValidationError):
        draft_grounded_answer(
            "What was the Muslim force count at Badr?",
            response,
            self.corpus,
            client,
        )


def test_alternate_order_or_combined_citation_is_rejected(self):
    response = _response_for_assertions(
        self.corpus,
        ["assertion:ibn-ishaq-count-313"],
    )
    invalid = (
        "[claim:claim:badr-muslim-count-313; "
        "assertion:assertion:ibn-ishaq-count-313; "
        "passage:passage:ibn-ishaq-badr-count]"
    )
    with self.assertRaises(ihde_llm.LLMGroundingValidationError):
        draft_grounded_answer(
            "What was the Muslim force count at Badr?",
            response,
            self.corpus,
            FakeLLMClient([invalid]),
        )


def test_unknown_ids_are_rejected(self):
    response = _response_for_assertions(
        self.corpus,
        ["assertion:ibn-ishaq-count-313"],
    )
    invalid = (
        "[assertion:assertion:missing; claim:claim:missing; passage:passage:missing]"
    )
    with self.assertRaises(ihde_llm.LLMGroundingValidationError):
        draft_grounded_answer(
            "What was the Muslim force count at Badr?",
            response,
            self.corpus,
            FakeLLMClient([invalid]),
        )


def test_mismatched_triple_is_rejected(self):
    response = _response_for_assertions(
        self.corpus,
        ["assertion:ibn-ishaq-count-313"],
    )
    invalid = (
        "[assertion:assertion:ibn-ishaq-count-313; "
        "claim:claim:badr-muslim-count-rounded-larger; "
        "passage:passage:waqidi-badr-count]"
    )
    with self.assertRaises(ihde_llm.LLMGroundingValidationError):
        draft_grounded_answer(
            "What was the Muslim force count at Badr?",
            response,
            self.corpus,
            FakeLLMClient([invalid]),
        )


def test_comparison_draft_must_cite_every_supplied_cluster(self):
    agent = ResearchAgent.from_corpus(self.corpus)
    response = agent.answer(
        "Where do classical reports disagree or vary about Badr?",
        source_scope=SourceScope.REPORTS,
    )
    first = response.evidence_records[0]
    answer = (
        f"[assertion:{first.assertion_id}; claim:{first.claim_id}; "
        f"passage:{first.passage_id}]"
    )
    with self.assertRaisesRegex(
        ihde_llm.LLMGroundingValidationError,
        "missing variant cluster citations",
    ):
        draft_grounded_answer(
            "Where do classical reports disagree or vary about Badr?",
            response,
            self.corpus,
            FakeLLMClient([answer]),
        )
```

- [ ] **Step 2: Run and verify RED**

Run:

```powershell
python -m unittest tests.test_ihde_llm -v
```

Expected: FAIL because drafts are rendered without validation.

- [ ] **Step 3: Add grammar and package cluster metadata**

Add:

```python
CITATION_RE = re.compile(
    r"\[assertion:([A-Za-z0-9._:-]+); "
    r"claim:([A-Za-z0-9._:-]+); "
    r"passage:([A-Za-z0-9._:-]+)\]"
)


class LLMGroundingValidationError(LLMRuntimeError):
    """Raised when an LLM draft is not grounded in its prompt package."""
```

Extend:

```python
@dataclass(frozen=True)
class GroundedPromptPackage:
    question: str
    prompt: str
    evidence_items: list[GroundedEvidenceItem]
    required_variant_cluster_ids: tuple[str, ...] = ()
```

Populate required clusters from non-empty evidence-item `variant_cluster_id` values when the response output type is `disagreement_map` or `layered_comparison`.

- [ ] **Step 4: Implement deterministic validation**

```python
def validate_grounded_draft(
    answer: str,
    package: GroundedPromptPackage,
) -> None:
    citations = CITATION_RE.findall(answer)
    if not citations:
        raise LLMGroundingValidationError("draft contains no evidence citations")
    uncited_remainder = CITATION_RE.sub("", answer)
    if any(
        label in uncited_remainder
        for label in ("assertion:", "claim:", "passage:")
    ):
        raise LLMGroundingValidationError("draft contains malformed evidence citation")

    by_assertion = {item.assertion_id: item for item in package.evidence_items}
    cited_clusters = set()
    for assertion_id, claim_id, passage_id in citations:
        item = by_assertion.get(assertion_id)
        if item is None:
            raise LLMGroundingValidationError(
                f"draft cites unknown assertion ID: {assertion_id}"
            )
        if item.claim_id != claim_id or item.passage_id != passage_id:
            raise LLMGroundingValidationError(
                "draft cites mismatched assertion/claim/passage triple"
            )
        if item.variant_cluster_id:
            cited_clusters.add(item.variant_cluster_id)

    missing = set(package.required_variant_cluster_ids) - cited_clusters
    if missing:
        raise LLMGroundingValidationError(
            "missing variant cluster citations: " + ", ".join(sorted(missing))
        )
```

In `draft_grounded_answer`:

```python
answer = client.complete(package)
validate_grounded_draft(answer, package)
return LLMDraft(output_type="llm_draft", answer=answer, prompt_package=package)
```

- [ ] **Step 5: Update all fake LLM drafts to the exact grammar**

Change reversed-order test citations to:

```text
[assertion:assertion:ibn-ishaq-count-313; claim:claim:badr-muslim-count-313; passage:passage:ibn-ishaq-badr-count]
```

For multi-cluster comparison tests, generate one exact triple per required cluster.

- [ ] **Step 6: Run and verify GREEN**

Run:

```powershell
python -m unittest tests.test_ihde_llm -v
```

Expected: PASS. Unknown IDs, malformed syntax, mismatched triples, and missing cluster coverage are rejected without semantic interpretation.

- [ ] **Step 7: Commit**

```powershell
git add islamic_history_engine/llm.py tests/test_ihde_llm.py
git commit -m "feat: validate grounded draft citations"
```

---

### Task 8: Optional Web Scope, Clarification Buttons, and Deterministic Fallback

**Files:**
- Modify: `islamic_history_engine/web.py`
- Modify: `tests/test_ihde_web.py`

- [ ] **Step 1: Add failing web payload tests**

Add:

```python
def test_web_scope_is_optional_and_unscoped_broad_question_clarifies(self):
    payload = build_ask_payload(
        self.corpus,
        "Where do sources disagree or vary about Badr?",
        use_llm=True,
    )
    self.assertEqual("clarification_required", payload["response"]["output_type"])
    self.assertEqual([], payload["response"]["evidence_records"])
    self.assertEqual(
        {"requested": True, "used": False, "reason": "clarification_required"},
        payload["llm"],
    )


def test_web_accepts_all_three_scope_values(self):
    expected = {
        "reports": "disagreement_map",
        "analysis": "analysis_comparison",
        "both": "layered_comparison",
    }
    for scope, output_type in expected.items():
        with self.subTest(scope=scope):
            payload = build_ask_payload(
                self.corpus,
                "Where do sources disagree or vary about Badr?",
                source_scope=scope,
            )
            self.assertEqual(output_type, payload["response"]["output_type"])


def test_web_rejects_invalid_scope(self):
    with self.assertRaisesRegex(ValueError, "source_scope must be one of"):
        build_ask_payload(self.corpus, "question", source_scope="future")
```

- [ ] **Step 2: Add failing fallback tests**

```python
def test_web_falls_back_on_truncation(self):
    client = mock.Mock()
    client.complete.side_effect = LLMTruncationError("truncated")
    with mock.patch(
        "islamic_history_engine.web.configured_llm_client",
        return_value=client,
    ):
        payload = build_ask_payload(
            self.corpus,
            "What classical reports say about the Muslim force count at Badr?",
            use_llm=True,
            source_scope="reports",
        )
    self.assertIn("# Research Response", payload["markdown"])
    self.assertEqual(
        {"requested": True, "used": False, "reason": "truncated"},
        payload["llm"],
    )


def test_web_falls_back_on_invalid_grounding(self):
    client = FakeLLMClient(["No citation."])
    with mock.patch(
        "islamic_history_engine.web.configured_llm_client",
        return_value=client,
    ):
        payload = build_ask_payload(
            self.corpus,
            "What classical reports say about the Muslim force count at Badr?",
            use_llm=True,
            source_scope="reports",
        )
    self.assertEqual(
        {"requested": True, "used": False, "reason": "invalid_grounding"},
        payload["llm"],
    )
```

Assert configured client is never called for clarification.

- [ ] **Step 3: Add failing HTML behavior assertions**

```python
def test_index_html_renders_three_clarification_actions(self):
    self.assertIn('data-source-scope="reports"', INDEX_HTML)
    self.assertIn('data-source-scope="analysis"', INDEX_HTML)
    self.assertIn('data-source-scope="both"', INDEX_HTML)
    self.assertIn("source_scope: selectedScope", INDEX_HTML)
```

- [ ] **Step 4: Run and verify RED**

Run:

```powershell
python -m unittest tests.test_ihde_web -v
```

Expected: FAIL because API and UI do not accept or resubmit source scope and do not distinguish fallback reasons.

- [ ] **Step 5: Implement API scope parsing**

Add:

```python
def _source_scope_value(value: str | SourceScope | None) -> SourceScope | None:
    if value is None or value == "":
        return None
    if isinstance(value, SourceScope):
        return value
    try:
        return SourceScope(value)
    except ValueError as exc:
        raise ValueError("source_scope must be one of: reports, analysis, both") from exc
```

Change:

```python
def build_ask_payload(
    corpus: Corpus,
    question: str,
    use_llm: bool = False,
    source_scope: str | SourceScope | None = None,
) -> dict[str, Any]:
    resolved_scope = _source_scope_value(source_scope)
    response = agent.answer(question, source_scope=resolved_scope)
```

If clarification is returned, stop before LLM configuration.

- [ ] **Step 6: Pass optional scope through the HTTP handler**

Parse the field alongside `question` and `use_llm`:

```python
source_scope = _optional_string_field(request, "source_scope", "") or None
```

Change handler signatures:

```python
def _handle_ask(
    self,
    corpus_path: str,
    question: str,
    use_llm: bool,
    source_scope: str | None,
) -> None:
    corpus = load_corpus(Path(corpus_path))
    payload = build_ask_payload(
        corpus,
        question,
        use_llm=use_llm,
        source_scope=source_scope,
    )
    self._send_json(HTTPStatus.OK, payload)
```

Wrap payload construction:

```python
try:
    payload = build_ask_payload(
        corpus,
        question,
        use_llm=use_llm,
        source_scope=source_scope,
    )
except ValueError as exc:
    self._send_error(HTTPStatus.BAD_REQUEST, str(exc))
    return
except Exception as exc:
    self._send_error(
        HTTPStatus.INTERNAL_SERVER_ERROR,
        f"agent response failed: {exc}",
    )
    return
self._send_json(HTTPStatus.OK, payload)
```

Add route tests for omitted scope, each valid scope, and invalid scope returning HTTP 400.

- [ ] **Step 7: Implement specific fallback reasons**

Catch in this order:

```python
except LLMTruncationError:
    payload["llm"] = {"requested": True, "used": False, "reason": "truncated"}
    return payload
except LLMGroundingValidationError:
    payload["llm"] = {
        "requested": True,
        "used": False,
        "reason": "invalid_grounding",
    }
    return payload
except LLMRuntimeError as exc:
    payload["llm"] = {
        "requested": True,
        "used": False,
        "reason": "runtime_error",
        "error": str(exc),
    }
    return payload
```

- [ ] **Step 8: Implement clarification buttons**

Add a hidden action container:

```html
<div id="scope-actions" class="actions" hidden>
  <button type="button" data-source-scope="reports">Transmitted reports</button>
  <button type="button" data-source-scope="analysis">Modern analysis</button>
  <button type="button" data-source-scope="both">Both layers</button>
</div>
```

Change JavaScript request construction and clarification visibility:

```javascript
async function askAgent(selectedScope = null) {
  const response = await fetch("/api/ask", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({
    corpus: corpusInput.value.trim() || "data/badr",
    question,
    use_llm: useLlmInput.checked,
    source_scope: selectedScope,
    }),
  });
  const data = await response.json();
  scopeActions.hidden = data.response.output_type !== "clarification_required";
}

for (const button of document.querySelectorAll("[data-source-scope]")) {
  button.addEventListener("click", () => askAgent(button.dataset.sourceScope));
}
```

- [ ] **Step 9: Run and verify GREEN**

Run:

```powershell
python -m unittest tests.test_ihde_web -v
```

Expected: PASS. Clarification makes no LLM call, all scopes work, and truncation/invalid grounding retain deterministic markdown.

- [ ] **Step 10: Commit**

```powershell
git add islamic_history_engine/web.py tests/test_ihde_web.py
git commit -m "feat: add source-scope web clarification"
```

---

### Task 9: CLI Source Scope and Safe LLM Fallback

**Files:**
- Modify: `islamic_history_engine/cli.py`
- Modify: `tests/test_ihde_cli.py`

- [ ] **Step 1: Add failing CLI scope tests**

```python
def test_ask_cli_accepts_reports_analysis_and_both(self):
    expected = {
        "reports": "disagreement_map",
        "analysis": "analysis_comparison",
        "both": "layered_comparison",
    }
    for scope, output_type in expected.items():
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            exit_code = main([
                "ask",
                "--corpus", "data/badr",
                "--source-scope", scope,
                "Where do sources disagree or vary about Badr?",
            ])
        self.assertEqual(0, exit_code)
        self.assertIn(f"Output type: `{output_type}`", stdout.getvalue())


def test_unscoped_broad_cli_question_renders_clarification(self):
    stdout = io.StringIO()
    stderr = io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        exit_code = main([
            "ask",
            "--corpus", "data/badr",
            "Where do sources disagree or vary about Badr?",
        ])
    self.assertEqual(0, exit_code)
    self.assertIn("## Clarification Required", stdout.getvalue())
    self.assertIn("`reports`", stdout.getvalue())
    self.assertIn("`analysis`", stdout.getvalue())
    self.assertIn("`both`", stdout.getvalue())
    self.assertEqual("", stderr.getvalue())
```

- [ ] **Step 2: Add failing truncation and invalid-grounding fallback tests**

```python
def test_cli_truncation_prints_deterministic_answer_and_returns_zero(self):
    client = mock.Mock()
    client.complete.side_effect = LLMTruncationError("truncated")
    stdout = io.StringIO()
    stderr = io.StringIO()
    with patch("islamic_history_engine.cli.configured_llm_client", return_value=client):
        with redirect_stdout(stdout), redirect_stderr(stderr):
            exit_code = main([
                "ask",
                "--llm",
                "--source-scope", "reports",
                "--corpus", "data/badr",
                "What classical reports say about the Muslim force count at Badr?",
            ])
    self.assertEqual(0, exit_code)
    self.assertIn("# Research Response", stdout.getvalue())
    self.assertIn("LLM draft truncated", stderr.getvalue())


def test_cli_invalid_grounding_prints_deterministic_answer_and_returns_zero(self):
    client = FakeLLMClient(["Uncited answer."])
    stdout = io.StringIO()
    stderr = io.StringIO()
    with patch("islamic_history_engine.cli.configured_llm_client", return_value=client):
        with redirect_stdout(stdout), redirect_stderr(stderr):
            exit_code = main([
                "ask",
                "--llm",
                "--source-scope", "reports",
                "--corpus", "data/badr",
                "What classical reports say about the Muslim force count at Badr?",
            ])
    self.assertEqual(0, exit_code)
    self.assertIn("# Research Response", stdout.getvalue())
    self.assertIn("LLM draft failed grounding validation", stderr.getvalue())
```

- [ ] **Step 3: Run and verify RED**

Run:

```powershell
python -m unittest tests.test_ihde_cli -v
```

Expected: FAIL because `--source-scope` and safe fallback do not exist.

- [ ] **Step 4: Implement CLI option and response handling**

Add:

```python
ask.add_argument(
    "--source-scope",
    choices=tuple(scope.value for scope in SourceScope),
    default=None,
)
```

Call:

```python
source_scope = SourceScope(args.source_scope) if args.source_scope else None
response = agent.answer(args.question, source_scope=source_scope)
```

Skip LLM configuration for `clarification_required`.

Catch truncation and grounding errors separately, print deterministic `render_response(response, corpus)` to stdout, print one diagnostic line to stderr, and return `0`.

Keep generic `LLMRuntimeError` behavior unchanged unless tests explicitly require the existing nonzero error.

- [ ] **Step 5: Run and verify GREEN**

Run:

```powershell
python -m unittest tests.test_ihde_cli -v
```

Expected: PASS.

- [ ] **Step 6: Commit**

```powershell
git add islamic_history_engine/cli.py tests/test_ihde_cli.py
git commit -m "feat: add source-scoped cli answers"
```

---

### Task 10: Scoped Retrieval Evaluation and Distinct-Signature Coverage

**Files:**
- Modify: `islamic_history_engine/retrieval_eval.py`
- Modify: `tests/test_ihde_retrieval_evaluation.py`

- [ ] **Step 1: Add failing benchmark schema tests**

Extend expected case assertions:

```python
def test_broad_unscoped_case_is_a_clarification_case(self):
    case = next(c for c in default_badr_retrieval_cases() if c.id == "broad-disagreement")
    self.assertTrue(case.expect_clarification)
    self.assertIsNone(case.source_scope)


def test_scoped_badr_cases_define_scope_and_signature_coverage(self):
    cases = {case.id: case for case in default_badr_retrieval_cases()}
    self.assertIs(SourceScope.REPORTS, cases["badr-report-variants"].source_scope)
    self.assertIs(SourceScope.ANALYSIS, cases["badr-analysis-comparison"].source_scope)
    self.assertIs(SourceScope.BOTH, cases["badr-both-layers"].source_scope)
    self.assertEqual(
        2,
        cases["badr-report-variants"].min_distinct_signatures_per_cluster,
    )
```

- [ ] **Step 2: Add failing fixture coverage tests**

Require:

```python
report_case = RetrievalBenchmarkCase(
    id="badr-report-variants",
    question="Where do classical reports disagree or vary about Badr?",
    source_scope=SourceScope.REPORTS,
    expected_assertion_ids=(
        "assertion:muslim-1763-muslim-count-319",
        "assertion:ibn-sad-badr-logistics-and-shares",
        "assertion:ibn-abi-shayba-badr-date-variants",
        "assertion:muslim-1763-seventy-killed-captured",
        "assertion:waqidi-badr-prisoner-count-variants",
    ),
    min_variant_cluster_count=3,
    min_distinct_signatures_per_cluster=2,
    max_direct_assertion_count=24,
)
```

Add analysis and both-layer cases with expected Watt, Crone, Rubin, and Anthony assertions and caps of 8 or 18+6.

- [ ] **Step 3: Run and verify RED**

Run:

```powershell
python -m unittest tests.test_ihde_retrieval_evaluation -v
```

Expected: FAIL because cases do not carry source scope, clarification expectation, or distinct-signature metrics.

- [ ] **Step 4: Extend benchmark dataclasses**

Add:

```python
expect_clarification: bool = False
min_distinct_signatures_per_cluster: int = 0
```

Add result fields:

```python
resolved_source_scope: str | None
clarification_required: bool
distinct_signature_counts: dict[str, int]
```

Call:

```python
package = orchestrator.retrieve(case.question, source_scope=case.source_scope)
```

Compute:

```python
distinct_signature_counts = {
    cluster_id: len(signatures)
    for cluster_id, signatures in package.distinct_signatures_by_cluster.items()
}
```

Fail when any selected cluster is below the configured minimum.

- [ ] **Step 5: Preserve prompt and route metrics**

Keep existing:

- prompt character cap
- forbidden prompt IDs
- cautioned assertion IDs
- candidate route summary
- selected route summary
- refusal behavior
- vector-mode comparisons

For clarification cases, create an empty prompt package without invoking LLM code that requires evidence.

- [ ] **Step 6: Run and verify GREEN**

Run:

```powershell
python -m unittest tests.test_ihde_retrieval_evaluation -v
python -m islamic_history_engine.cli eval-retrieval --corpus data/badr --case-set all
```

Expected: both commands exit `0`.

- [ ] **Step 7: Commit**

```powershell
git add islamic_history_engine/retrieval_eval.py tests/test_ihde_retrieval_evaluation.py
git commit -m "test: benchmark scoped grounded comparisons"
```

---

### Task 11: Full Regression Verification and Documentation Alignment

**Files:**
- Modify if needed: `docs/islamic-history-discovery-engine-mvp.md`
- Modify if needed: `docs/retrieval-orchestrator-mvp.md`

- [ ] **Step 1: Run each targeted suite**

```powershell
python -m unittest tests.test_ihde_llm -v
python -m unittest tests.test_ihde_retrieval_orchestrator -v
python -m unittest tests.test_ihde_retrieval_evaluation -v
python -m unittest tests.test_ihde_agent -v
python -m unittest tests.test_ihde_web -v
python -m unittest tests.test_ihde_cli -v
```

Expected: every command exits `0`.

- [ ] **Step 2: Run the complete suite**

```powershell
python -m unittest discover -s tests
```

Expected: exit `0`, no failures or errors.

- [ ] **Step 3: Run the offline retrieval benchmark**

```powershell
python -m islamic_history_engine.cli eval-retrieval --corpus data/badr --case-set all
```

Expected: exit `0`; scoped report, analysis, both, clarification, refusal, caution, route, and prompt-cap cases pass.

- [ ] **Step 4: Verify the local environment value without exposing secrets**

```powershell
Select-String -Path .env -Pattern '^IHDE_LLM_MAX_TOKENS=3500$'
git status --short
```

Expected: the first command prints the exact max-token line. `.env` does not appear in git status.

- [ ] **Step 5: Perform local UI acceptance**

Start the server:

```powershell
python -m islamic_history_engine.web --corpus data/badr --host 127.0.0.1 --port 8765
```

In the local UI:

1. Ask `Where do sources disagree or vary about Badr?` and verify three scope buttons appear.
2. Choose reports and verify report variants include force count, date, and casualty/prisoner clusters.
3. Choose modern analysis and verify analytical perspectives are not labeled disagreements unless a structured relation is shown.
4. Choose both and verify separate report and analysis sections.
5. Set `IHDE_LLM_MAX_TOKENS` temporarily low, request an LLM answer, verify deterministic fallback with truncation status, then restore `3500`.

Stop the server after acceptance.

- [ ] **Step 6: Update usage documentation if current examples are stale**

Document exact commands:

```powershell
python -m islamic_history_engine.cli ask --corpus data/badr "Where do sources disagree or vary about Badr?"
python -m islamic_history_engine.cli ask --corpus data/badr --source-scope reports "Where do sources disagree or vary about Badr?"
python -m islamic_history_engine.cli ask --corpus data/badr --source-scope analysis "Where do sources disagree or vary about Badr?"
python -m islamic_history_engine.cli ask --corpus data/badr --source-scope both "Where do sources disagree or vary about Badr?"
```

Explain:

- unscoped broad comparisons clarify
- reports return factual variant clusters
- analysis returns analytical perspectives
- both keeps layers separate
- truncated or invalid drafts retain deterministic output

- [ ] **Step 7: Run diff and whitespace checks**

```powershell
git diff --check
git status --short
```

Expected: no whitespace errors; only intended implementation/documentation changes remain.

- [ ] **Step 8: Commit final documentation adjustments**

If documentation changed:

```powershell
git add docs/islamic-history-discovery-engine-mvp.md docs/retrieval-orchestrator-mvp.md
git commit -m "docs: describe scoped grounded comparisons"
```

If documentation was already accurate, do not create an empty commit.

---

## Final Requirement Audit

Before declaring completion, verify each item against fresh output:

- `IHDE_LLM_MAX_TOKENS` defaults to 3500 and validates positive integers.
- Anthropic `max_tokens` and both providers’ truncation signals are tested offline.
- Clarification occurs after planning and before candidate retrieval.
- API and CLI scope remain optional; explicit wording auto-resolves scope.
- Reports, analysis, and both have defined output types.
- Evidence role, source scope, and variant cluster ID remain independent.
- Source leads use only structured markers.
- Muslim and opposing-force counts cannot share a cluster.
- Every report cluster contains two distinct signatures.
- Analysis selection allows heterogeneous predicates.
- Prompt packages contain atomic claims without sibling passage leakage.
- Citations use exactly `[assertion:<id>; claim:<id>; passage:<id>]`.
- Draft validation checks exact triples and cited-assertion cluster metadata.
- Truncated and invalid drafts never render.
- Web fallback reasons are exactly `truncated` and `invalid_grounding`.
- Existing refusal, caution, vector-mode, and prompt-cap tests still pass.
- No Badr-specific routing or corpus modifications were introduced.
