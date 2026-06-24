# Grounded Answer Quality Repair Design

Date: 2026-06-24
Status: Design approved; ready for written-spec review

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

Evidence records also retain citation anchors needed to identify the exact selected source span. Existing assertion, claim, passage, confidence, review status, source metadata, and caution fields remain available.

Source leads are classified only from the explicit `evidence_role` propagated by retrieval. Name-based prompt heuristics are removed. A direct Urwa-transmitted report remains direct when retrieval marks it direct; an actual dependency record remains a source lead.

## 5. Genuine Variant Retrieval

The retrieval layer replaces predicate equality as the test for disagreement.

### 5.1 Contrast Signatures

Each candidate claim receives a deterministic contrast signature built from:

- Factual object IDs
- Meaningful factual qualifiers
- Other normalized factual values needed to distinguish the proposition

The signature excludes non-factual provenance and packaging metadata, including:

- Source labels and source-family labels
- Passage, witness, collection, and assertion IDs
- Cautions and reliability notes
- Rights and digitization metadata
- Review and extraction metadata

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

For comparison answers, the instructions require coverage of every supplied variant cluster. When both scopes are requested, transmitted variants and modern interpretation must appear as separate sections.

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

The validator parses the citation identifiers used by the draft and checks only deterministic package relationships. Semantic entailment and subjective textual interpretation are out of scope.

It rejects a draft when:

- It contains no evidence citations.
- It cites assertion, claim, or passage IDs outside the supplied package.
- It cites a mismatched assertion/claim/passage triple.
- A supplied comparison variant cluster lacks coverage through at least one valid citation ID mapped to that cluster.

Cluster coverage is established exclusively through valid cited IDs and package metadata. The validator does not infer coverage from prose, topic words, or semantic similarity.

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
- Derive explicit evidence roles and source scopes.
- Build contrast signatures.
- Qualify clusters only with two or more distinct signatures.
- Select representatives under scope-specific budgets.
- Propagate citation anchors and cluster IDs.

### 9.3 `agent.py`

- Accept optional source scope.
- Return `clarification_required` responses with no evidence.
- Preserve evidence role, source scope, cluster ID, and anchors in agent evidence records.
- Keep reports and analysis separately labeled.

### 9.4 `llm.py`

- Parse and apply output-token configuration.
- Detect provider truncation.
- Build claim-scoped prompt packages.
- Remove name-based source-lead heuristics.
- Validate drafts against package citation IDs and cluster mappings before rendering.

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
7. Build contrast signatures and qualifying clusters.
8. Select claim-scoped evidence under the appropriate budgets.
9. Produce the deterministic grounded response.
10. If LLM drafting is requested, build the bounded prompt package.
11. Call the configured provider.
12. Reject truncated output.
13. Validate citations, triples, and cluster coverage.
14. Render the LLM draft only when validation succeeds; otherwise retain the deterministic response.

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
- Unknown citation rejection
- Mismatched triple rejection
- Missing cluster citation coverage rejection
- Valid multi-cluster draft acceptance

### 11.2 Retrieval Tests

- Planning resolves reports, analysis, and both phrases
- Missing scope clarifies only ambiguous broad comparisons
- Clarification occurs before candidate retrieval
- Scope filtering and separate layers
- Identical signatures count as corroboration
- Clusters require at least two distinct signatures
- At least two distinct representatives per included broad report cluster
- Scope-specific package budgets
- Singleton exclusion
- Urwa direct report remains direct
- Dependency lead remains a source lead

### 11.3 Agent, Web, and CLI Tests

- Clarification response has no evidence
- Clarification causes no LLM call
- All three scope selections resubmit successfully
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
4. Choose both and verify separate layers.
5. Temporarily lower `IHDE_LLM_MAX_TOKENS`, verify partial output is rejected, and restore `3500`.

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
4. Every included variant cluster has at least two distinct factual signatures.
5. Prompt packages contain selected atomic claims without sibling leakage.
6. Evidence role, source scope, and variant cluster remain independent.
7. Truncated drafts are never rendered.
8. Invalid citations or incomplete cluster citation coverage are never rendered.
9. Deterministic fallback reasons are machine-readable.
10. The complete offline test and retrieval benchmark suite passes.
