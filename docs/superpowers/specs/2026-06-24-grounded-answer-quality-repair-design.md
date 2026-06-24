# Grounded Answer Quality Repair Design

Date: 2026-06-24
Status: Design approved for implementation planning

## 1. Purpose

Repair broad comparison answers so incomplete LLM drafts are never presented, evidence remains claim-scoped, corroboration is not mistaken for disagreement, and ambiguous comparison questions establish whether the user wants transmitted reports, modern analysis, or both.

The implementation remains generic. The Badr corpus supplies fixtures and acceptance tests only. No Badr-specific routing, ranking, or corpus changes are part of this repair.

## 2. Chosen Approach

Extend the existing retrieval and answer pipeline rather than patching only the presentation layer or creating a parallel workflow.

This approach preserves the existing query planner, hybrid retrieval, graph expansion, agent, LLM, web, CLI, and evaluation boundaries while correcting the semantics at the layer that owns each decision:

- Query planning resolves source scope and detects clarification needs.
- Retrieval identifies genuine variants and packages claim-scoped evidence.
- The agent exposes clarification and grounded deterministic responses.
- The LLM layer detects truncation, constructs bounded prompts, and validates citations.
- Web and CLI surfaces accept optional source scope and preserve deterministic fallback behavior.

## 3. Source Scope

Add the shared enum:

```python
class SourceScope(str, Enum):
    REPORTS = "reports"
    ANALYSIS = "analysis"
    BOTH = "both"
```

`SourceScope` is optional at public boundaries:

- `ResearchAgent.answer(query, source_scope=None)`
- `RetrievalOrchestrator.retrieve(query, source_scope=None)`
- Web API request field `source_scope`
- CLI option `--source-scope`

### 3.1 Scope Resolution

Scope resolution occurs during query planning and classification, before candidate retrieval.

The planner uses this precedence:

1. A valid explicit API or CLI `source_scope` value.
2. Explicit wording in the question.
3. No resolved scope.

Explicit wording includes phrases equivalent to:

- Reports: “classical reports,” “transmitted reports,” “premodern accounts,” or similarly unambiguous wording.
- Analysis: “modern historians,” “modern analysis,” “modern scholarship,” “historiography,” or similarly unambiguous wording.
- Both: “both,” “reports and modern analysis,” or similarly unambiguous wording.

Missing scope triggers clarification only when the planned query is an ambiguous broad comparison. It does not trigger clarification for ordinary factual answers, narrow comparisons whose requested layer is already clear, discovery questions, or queries with explicit scope wording.

### 3.2 Clarification Response

An ambiguous broad comparison with unresolved scope returns:

- `output_type="clarification_required"`
- no evidence records
- no candidate retrieval
- no LLM call
- the original question
- choices for `reports`, `analysis`, and `both`

This response occurs after planning/classification but before candidate retrieval. Query planning itself is not skipped.

### 3.3 Scope Semantics

`reports` includes:

- Scripture
- Transmitted reports
- Premodern narrative and tafsir
- Other non-modern primary evidence

`analysis` includes records explicitly classified as:

- Secondary analysis
- Modern analysis
- Methodological analysis
- Historiographical analysis

`both` retrieves both layers and keeps them separately labeled throughout packaging, prompting, deterministic rendering, and LLM instructions.

### 3.4 Comparison Output Semantics

Comparison output types depend on the resolved source scope:

- Reports-only broad comparisons return `output_type="disagreement_map"` when qualifying factual variant clusters exist.
- Analysis-only comparisons return `output_type="analysis_comparison"`.
- Both-scope comparisons return `output_type="layered_comparison"` with separate report-variant and analytical-perspective sections.

An `analysis_comparison` is a selected set of relevant analytical perspectives. Modern analytical claims are not required to share predicates and are not forced into factual variant clusters.

A reports-only comparison without a qualifying factual variant cluster returns `insufficient_evidence`. An analysis-only comparison without a selected analytical record also returns `insufficient_evidence`. A both-scope comparison requires at least one qualifying report cluster and at least one analytical record; otherwise it returns `insufficient_evidence` rather than silently collapsing to one layer.

The analysis layer uses the word “disagreement” only when the structured package contains an explicit challenge, deny, or qualify relation. An explicit relation means either:

- An assertion type of `DENIES` or `QUALIFIES` directed at the relevant claim.
- A structured analytical relation predicate registered as a challenge, denial, or qualification of another claim, work, or analytical position.

The initial analytical relation registry is:

```python
ANALYTICAL_RELATION_KINDS = {
    "challenges_trade_based_rise_of_islam_explanation": "challenge",
}
```

Additional predicates require explicit registration and a target claim, work, or position in structured subject/object IDs.

Words in claim prose do not establish a disagreement relation. Analysis records without an explicit structured relation are labeled as perspectives, interpretations, methods, or contextual analyses.

## 4. Evidence Dimensions

Evidence records carry three independent dimensions:

```python
evidence_role: Literal["direct", "source_lead"]
source_scope: Literal["reports", "analysis"]
variant_cluster_id: str
```

Their meanings must not be conflated:

- `evidence_role` says whether the record is usable direct evidence or only a lead about source transmission or dependency.
- `source_scope` says whether the record belongs to the reports layer or analysis layer.
- `variant_cluster_id` groups competing factual signatures for comparison coverage.

Analytical perspective records normally carry an empty `variant_cluster_id`; explicit analytical challenge relations are represented through their structured relation metadata, not through factual variant clusters.

Evidence records also retain citation anchors needed to identify the exact selected source span. Existing assertion, claim, passage, confidence, review status, source metadata, and caution fields remain available.

### 4.1 Evidence-Role Derivation

Retrieval assigns `evidence_role="source_lead"` only when at least one structured marker is present:

- The source work family is `dataset`.
- The normalized claim predicate contains one of the maintained structural fragments for a dependency or transmission proposition. These fragments describe relationships between sources; they do not match ordinary event-report predicates merely because their reports were transmitted.
- `claim.qualifiers["material_type"]` is exactly `source_lead` or `source_dependency`.
- Structured claim, passage, witness, or source-work metadata explicitly marks the record as not independent confirmation, using the normalized marker `not_independent_confirmation=true` or the existing normalized boundary value `not_independent_direct_event_confirmation`.

All other selected evidence is `evidence_role="direct"`.

The initial structural predicate fragments are:

```python
SOURCE_LEAD_PREDICATE_FRAGMENTS = {
    "source_dependency",
    "source_transmission",
    "transmission_variant",
}
```

For the boundary rule, a structured metadata field qualifies when its normalized key is `not_independent_confirmation` with boolean value `true`, or when its normalized scalar value contains the complete marker `not_independent_direct_event_confirmation`. Substring matching is limited to that complete normalized marker.

Evidence role is never inferred from:

- Person or source names, including Urwa or Musa ibn Uqba
- Claim prose
- Author identity
- Merely belonging to secondary or modern analysis
- Generic cautions that do not contain one of the explicit normalized markers above

A direct Urwa-transmitted event report therefore remains direct. A proposition about an Urwa letter dependency, source chain, dataset record, or non-independent transmission remains a source lead when its structured fields match these rules.

The LLM layer consumes the propagated role and performs no independent role inference.

## 5. Genuine Variant Retrieval

The retrieval layer replaces predicate equality as the test for disagreement.

### 5.1 Contrast Signatures

Report variant grouping uses a deterministic cluster key and contrast signature.

The cluster key is:

```text
(
  sorted canonical subject/event IDs,
  normalized predicate,
  sorted comparison-dimension key/value pairs
)
```

Canonical comparison subjects are chosen deterministically:

1. If a claim has event subject IDs, use its sorted event subject IDs.
2. Otherwise use its sorted subject IDs after excluding work, source, witness, passage, and verse identifiers that function only as provenance or citation context.

Comparison dimensions identify which quantity or category is being compared rather than the reported answer. They come from a maintained predicate-to-dimensions registry. The initial registry includes:

```python
COMPARISON_DIMENSIONS_BY_PREDICATE = {
    "reports_participant_count": ("side",),
}
```

Predicates not present in the registry use no comparison dimensions. New dimensions must be added explicitly; they are not inferred from prose. This keeps Muslim and opposing-force participant counts in separate clusters even though they share an event and predicate.

The contrast signature is:

```text
(
  sorted object IDs,
  sorted normalized factual qualifier key/value pairs
)
```

Qualifier values are normalized recursively into deterministic scalar, tuple, or sorted key/value forms.

The signature excludes qualifier keys that describe provenance, packaging, or evidentiary handling rather than the proposition. The fixed excluded keys initially include:

```python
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
```

The exact excluded citation/provenance key fragments are:

```python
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

It also excludes every qualifier whose normalized key:

- Contains `caution`
- Starts with `rights`
- Ends with `_rights`
- Contains any value in `EXCLUDED_SIGNATURE_KEY_FRAGMENTS`

Comparison-dimension qualifiers such as `side` may remain in the signature, but the cluster key already guarantees that records from different dimensions cannot be grouped together.

A cluster qualifies as a comparison variant cluster only when it contains at least two distinct contrast signatures.

Multiple records with an identical signature are corroboration. They may support an ordinary answer but do not create or qualify a broad disagreement cluster.

Singleton records do not enter a disagreement map merely because they share an event or predicate.

### 5.2 Cluster Selection

For broad report comparisons, every included cluster supplies at least two representative assertions with distinct signatures.

The package budgets are:

- Reports only: up to 24 report records
- Analysis only: up to 8 analysis records
- Both: up to 18 report records and 6 analysis records

Selection preserves cluster coverage before adding corroborating records. Differences are described as “variants” unless structured evidence explicitly establishes incompatibility.

### 5.3 Analytical Perspective Selection

Analysis-only retrieval does not use factual contrast signatures as an inclusion gate.

It selects up to eight relevant analytical records. Selection sorts eligible records by the existing fused retrieval score, then round-robins the highest-ranked record from each source work before filling remaining budget slots by score. Different predicates are expected because analytical records may address economic framing, source criticism, chronology, narrative construction, or historiography.

For both-scope retrieval:

- The reports section uses qualifying factual variant clusters and the 18-record report budget.
- The analysis section uses analytical perspective selection and the 6-record analysis budget.

Analytical challenge, denial, or qualification relations are displayed when explicitly structured, but unrelated perspectives are not presented as if they formed one disagreement cluster.

## 6. Claim-Scoped Prompt Packages

The LLM prompt package uses the selected atomic claim as the usable evidence text.

For each evidence item, the package includes:

- Assertion ID
- Claim ID
- Passage ID
- Atomic `claim_text`
- Citation anchors
- Evidence role
- Source scope
- Variant cluster ID
- Assertion type
- Confidence and review status
- Source and witness metadata
- Relevant cautions

Full passage text is not sent when it contains sibling claims outside the selected assertion. This prevents an unselected fact from entering the prompt merely because it shares a passage with selected evidence.

Prompt evidence is grouped first by source scope and then by variant cluster where applicable. Source leads remain visibly separate from direct evidence.

For report comparison answers, the instructions require coverage of every supplied variant cluster. Analysis comparisons require coverage of the selected analytical perspectives without inventing factual clusters. When both scopes are requested, transmitted variants and modern interpretation must appear as separate sections.

Every evidence citation in an LLM draft must use exactly this machine-parseable form:

```text
[assertion:<id>; claim:<id>; passage:<id>]
```

The grammar is:

```regex
\[assertion:([A-Za-z0-9._:-]+); claim:([A-Za-z0-9._:-]+); passage:([A-Za-z0-9._:-]+)\]
```

Spacing, field order, delimiters, and field names are fixed. Each citation contains exactly one assertion ID, one claim ID, and one passage ID. Combined citations, abbreviated citations, ID lists, and alternate citation syntaxes are invalid.

## 7. Generation Integrity

Add `IHDE_LLM_MAX_TOKENS`, defaulting to `3500`.

Configuration rules:

- Parse it as an integer.
- Reject zero, negative, fractional, or non-numeric values with `LLMConfigurationError`.
- Pass it to Anthropic.
- Keep request timeout independent from output-token length.

The local `.env` receives:

```env
IHDE_LLM_MAX_TOKENS=3500
```

Add:

```python
class LLMTruncationError(LLMRuntimeError):
    pass
```

Raise it when:

- Anthropic returns `stop_reason == "max_tokens"`.
- OpenAI-compatible output returns `finish_reason == "length"`.

The response body may contain partial text, but the client must raise before returning it. No continuation request is made.

Web handling falls back to the deterministic grounded response with:

```json
{"requested": true, "used": false, "reason": "truncated"}
```

The CLI likewise prints the deterministic response rather than partial LLM text and exposes a clear truncation diagnostic without converting the deterministic answer into an error response.

## 8. Deterministic Draft Validation

Add a provider-independent validator between LLM completion and rendering.

The validator parses only the fixed citation grammar and checks deterministic package relationships. Semantic entailment and subjective textual interpretation are out of scope.

It rejects a draft when:

- It contains no evidence citations.
- It contains a malformed citation-like bracket that attempts to cite assertion, claim, or passage IDs outside the fixed grammar.
- It cites assertion, claim, or passage IDs outside the supplied package.
- It cites a mismatched assertion/claim/passage triple.
- A supplied comparison variant cluster lacks coverage through at least one valid citation ID mapped to that cluster.

For each valid citation, the validator resolves the cited assertion in the prompt package and verifies that its packaged claim ID and passage ID exactly match the citation. Cluster coverage is then measured through that cited assertion’s `variant_cluster_id` in package metadata.

The validator does not infer cluster coverage from claim prose, topic words, passage text, semantic similarity, or uncited IDs.

A rejected draft is never rendered. Web handling returns the deterministic response with:

```json
{"requested": true, "used": false, "reason": "invalid_grounding"}
```

## 9. Component Boundaries

### 9.1 `models.py`

- Define `SourceScope`.
- Keep it independent from source-family and evidence-role concepts.

### 9.2 `retrieval.py`

- Extend `RetrievalPlan` with optional resolved source scope and clarification state.
- Resolve explicit scope wording during planning.
- Return a clarification package before candidate retrieval when required.
- Filter candidates by scope.
- Derive evidence roles only from the fixed structured marker rules.
- Assign source scope independently from evidence role.
- Build exact cluster keys and contrast signatures.
- Qualify clusters only with two or more distinct signatures.
- Select representatives under scope-specific budgets.
- Select heterogeneous analytical perspectives without requiring predicate equality.
- Propagate citation anchors and cluster IDs.

### 9.3 `agent.py`

- Accept optional source scope.
- Return `clarification_required` responses with no evidence.
- Return `analysis_comparison` for analysis-only comparisons.
- Return `layered_comparison` for both-scope comparisons.
- Preserve evidence role, source scope, cluster ID, and anchors in agent evidence records.
- Keep reports and analysis separately labeled.

### 9.4 `llm.py`

- Parse and apply output-token configuration.
- Detect provider truncation.
- Build claim-scoped prompt packages.
- Remove name-based source-lead heuristics.
- Require the fixed citation grammar.
- Validate exact citation triples and assertion-metadata cluster mappings before rendering.

### 9.5 `web.py`

- Accept optional `source_scope`.
- Render three clarification action buttons.
- Resubmit the original question with the chosen scope.
- Skip LLM configuration and calls for clarification responses.
- Fall back deterministically for `truncated` and `invalid_grounding`.

### 9.6 `cli.py`

- Add optional `--source-scope {reports,analysis,both}` to `ask`.
- Render clarification choices when unresolved.
- Preserve deterministic fallback on truncation or invalid grounding.

### 9.7 `retrieval_eval.py`

- Add expected source scope to benchmark cases.
- Add minimum distinct-signature coverage.
- Measure cluster validity and representative coverage.
- Keep prompt leakage and character-cap checks.

## 10. Data Flow

The broad-comparison flow is:

1. Receive question and optional source scope.
2. Plan and classify the query.
3. Resolve explicit source wording or supplied scope.
4. If the query is an ambiguous broad comparison and scope is unresolved, return clarification.
5. Retrieve candidates within the resolved scope.
6. Expand graph relationships.
7. For reports, build exact cluster keys, contrast signatures, and qualifying clusters.
8. For analysis, select heterogeneous analytical perspectives without forcing predicate alignment.
9. Select claim-scoped evidence under the appropriate budgets.
10. Produce the deterministic grounded response with the scope-specific output type.
11. If LLM drafting is requested, build the bounded prompt package.
12. Call the configured provider.
13. Reject truncated output.
14. Validate fixed-grammar citations, exact triples, and assertion-metadata cluster coverage.
15. Render the LLM draft only when validation succeeds; otherwise retain the deterministic response.

## 11. Testing

All automated tests remain offline. Anthropic and OpenAI-compatible responses are simulated.

### 11.1 LLM Tests

- Default and explicit max-token parsing
- Invalid max-token values
- Anthropic payload propagation
- Anthropic `stop_reason=max_tokens`
- OpenAI-compatible `finish_reason=length`
- Partial text never returned
- Claim-scoped sibling isolation
- Explicit source-lead propagation
- Fixed citation grammar acceptance
- Alternate or malformed citation grammar rejection
- Unknown citation rejection
- Mismatched triple rejection
- Missing cluster citation coverage rejection
- Valid multi-cluster draft acceptance

### 11.2 Retrieval Tests

- Planning resolves reports, analysis, and both phrases
- Missing scope clarifies only ambiguous broad comparisons
- Clarification occurs before candidate retrieval
- Scope filtering and separate layers
- Analysis-only output uses heterogeneous analytical perspectives
- Analysis disagreement labels require explicit structured challenge, deny, or qualify relations
- Both-scope output keeps report variants and analysis perspectives separate
- Participant-count cluster keys separate Muslim and opposing-force sides
- Identical signatures count as corroboration
- Clusters require at least two distinct signatures
- At least two distinct representatives per included broad report cluster
- Scope-specific package budgets
- Singleton exclusion
- Urwa direct report remains direct
- Merely being modern or secondary does not create a source lead
- Names and prose do not create source leads
- Dataset family, structural dependency/transmission predicate fragment, exact material type, and explicit non-independent-confirmation markers create source leads
- Dependency lead remains a source lead

### 11.3 Agent, Web, and CLI Tests

- Clarification response has no evidence
- Clarification causes no LLM call
- All three scope selections resubmit successfully
- Reports, analysis, and both return their defined comparison output types
- API scope remains optional
- CLI scope remains optional
- Truncation falls back with `reason="truncated"`
- Invalid grounding falls back with `reason="invalid_grounding"`
- Existing refusal, caution, vector-mode, and prompt-cap behavior remains passing

### 11.4 Evaluation Fixtures

Add scoped Badr cases for:

- Report variants
- Modern analysis
- Both layers

The report fixture requires representative coverage of:

- Muslim force-count variants, including Muslim and Ibn Sa‘d
- Date variants, including Ibn Abi Shayba
- Casualty/prisoner-count variants

Every selected variant cluster must contain at least two distinct contrast signatures.

Add a synthetic sibling-claim fixture proving an unselected fact in the same passage never enters the prompt.

## 12. Verification

Run:

```powershell
python -m unittest tests.test_ihde_llm -v
python -m unittest tests.test_ihde_retrieval_orchestrator -v
python -m unittest tests.test_ihde_retrieval_evaluation -v
python -m unittest tests.test_ihde_agent -v
python -m unittest tests.test_ihde_web -v
python -m unittest tests.test_ihde_cli -v
python -m unittest discover -s tests
python -m islamic_history_engine.cli eval-retrieval --corpus data/badr --case-set all
```

Manual UI acceptance:

1. Ask the unscoped broad disagreement question and receive three scope choices.
2. Choose reports and verify complete report-variant coverage.
3. Choose modern analysis and verify classical reports are not presented as modern scholarship.
4. Verify modern analysis is rendered as selected analytical perspectives and uses “disagreement” only for explicit structured relations.
5. Choose both and verify separate report-variant and analytical-perspective layers.
6. Temporarily lower `IHDE_LLM_MAX_TOKENS`, verify partial output is rejected, and restore `3500`.

## 13. Constraints and Non-Goals

- No corpus record changes.
- No Badr-specific production logic.
- No automatic continuation after truncation.
- Existing prompt character limits remain.
- No semantic entailment or faithfulness model in this phase.
- No historical ranking or adjudication is added.
- Existing uncommitted Anthropic and `.env` work is preserved and incorporated during implementation.

## 14. Success Criteria

The repair succeeds when:

1. Ambiguous broad comparisons request source scope after planning and before candidate retrieval.
2. Explicit wording or an optional API/CLI scope resolves the layer without clarification.
3. Corroboration cannot qualify as disagreement.
4. Muslim and opposing-force counts cannot enter the same cluster.
5. Every included report variant cluster has at least two distinct factual signatures.
6. Analysis-only results are selected analytical perspectives rather than synthetic factual variant clusters.
7. Analysis disagreement labels require explicit structured challenge, deny, or qualify relations.
8. Prompt packages contain selected atomic claims without sibling leakage.
9. Evidence role, source scope, and variant cluster remain independent.
10. Source-lead classification uses only the fixed structured markers.
11. Draft citations use one fixed machine-parseable triple grammar.
12. Cluster coverage is measured through cited assertion package metadata.
13. Truncated drafts are never rendered.
14. Invalid citations or incomplete cluster citation coverage are never rendered.
15. Deterministic fallback reasons are machine-readable.
16. The complete offline test and retrieval benchmark suite passes.
