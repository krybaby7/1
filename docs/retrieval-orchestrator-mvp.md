# Retrieval Orchestrator MVP

The retrieval orchestrator replaces Badr-specific agent routing with a generic,
deterministic evidence-selection pipeline:

1. `QueryPlanner` tokenizes the question, detects intent, identifies matching
   corpus entities by labels and aliases, tracks count/source-boundary cues, and
   resolves optional source scope. Ambiguous broad comparisons stop for
   clarification after planning and before candidate retrieval.
2. `HybridRetriever` gathers lexical candidates from a local fielded BM25-style
   assertion index, the original deterministic claim/passage/assertion lexical
   scans, and matched entity neighborhoods.
3. `GraphExpander` expands candidates through shared entity neighborhoods and
   generated variant clusters such as shared subject/predicate groups.
4. `EvidencePackageBuilder` fuses scores, filters unsupported assertion types,
   separates source leads from direct evidence, preserves source-boundary
   cautions, keeps evidence role/source scope/variant cluster IDs independent,
   and returns the evidence package consumed by `ResearchAgent`.

The MVP intentionally stays local and deterministic by default. The fielded
lexical index and `tfidf` vector retriever are in-memory and built from the
loaded corpus. Optional embedding retrieval is available through
`--vector-mode embedding` with a local sentence-transformers model configured by
`IHDE_EMBEDDING_MODEL`; model loading is local-only at evaluation time.
Provider/API embeddings are intentionally out of scope. `LearnedSparseRetriever`
remains a future extension point.

## Source Boundaries

Evidence packages use support-like assertions for answer and comparison modes.
Musa ibn Uqba, Urwa/source-transmission leads, dataset leads, and source
dependencies are separated as source-lead records when the question asks about
source boundaries. Waqidi evidence remains selectable when relevant, with its
existing reliability cautions carried through claim, passage, witness, source
work, and assertion metadata into the LLM prompt package.

## Scoped Comparisons and Draft Grounding

`source_scope` is optional at the API and CLI boundary. Missing scope only
triggers clarification for ambiguous broad comparisons; explicit phrases such as
“classical reports” or “modern historians” resolve scope automatically.
`reports` returns factual variant clusters, `analysis` returns selected
analytical perspectives, and `both` keeps those layers separate.

Report variant clusters require distinct contrast signatures. Signature keys use
the subject/event, predicate, comparison dimensions such as side, object IDs, and
factual qualifiers; provenance, material-type, variant-cluster, caution, and
rights metadata are excluded so Muslim and opposing-force counts cannot collapse
into one false cluster.

LLM prompt packages contain only selected atomic claims. Draft citations must be
machine-parseable as `[assertion:<id>; claim:<id>; passage:<id>]`; validation
checks exact triples and required report-cluster coverage through the cited
assertion metadata. Provider truncation or invalid grounding causes deterministic
fallback rather than rendering the draft.

## Current Limits

The MVP uses local fielded lexical scoring, simple token overlap fallback, alias
matching, generated graph clusters, deterministic fusion, and optional local
embedding retrieval. `tfidf` remains the default vector mode until the local
embedding benchmark shows repeated improvements. The engine does not yet
perform learned sparse retrieval, semantic query rewriting, or calibrated
reranking. Broad scoped questions can still return generous packages; later
iterations should add calibrated reranking and broader corpus coverage.

See `docs/local-embedding-retrieval-benchmark.md` for the local model benchmark
workflow.
