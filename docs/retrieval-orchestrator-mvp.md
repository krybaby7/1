# Retrieval Orchestrator MVP

The retrieval orchestrator replaces Badr-specific agent routing with a generic,
deterministic evidence-selection pipeline:

1. `QueryPlanner` tokenizes the question, detects intent, identifies matching
   corpus entities by labels and aliases, tracks count/source-boundary cues, and
   records unknown terms for refusal behavior.
2. `HybridRetriever` gathers lexical candidates from a local fielded BM25-style
   assertion index, the original deterministic claim/passage/assertion lexical
   scans, and matched entity neighborhoods.
3. `GraphExpander` expands candidates through shared entity neighborhoods and
   generated variant clusters such as shared subject/predicate groups.
4. `EvidencePackageBuilder` fuses scores, filters unsupported assertion types,
   separates source leads from direct evidence, preserves source-boundary
   cautions, and returns the evidence package consumed by `ResearchAgent`.

The MVP intentionally stays local and deterministic. The fielded lexical index
is in-memory and built from the loaded corpus; it does not call external vector
or sparse-retrieval services. `VectorRetriever` and `LearnedSparseRetriever`
protocols remain future extension points.

## Source Boundaries

Evidence packages use support-like assertions for answer and comparison modes.
Musa ibn Uqba, Urwa/source-transmission leads, dataset leads, and source
dependencies are separated as source-lead records when the question asks about
source boundaries. Waqidi evidence remains selectable when relevant, with its
existing reliability cautions carried through claim, passage, witness, source
work, and assertion metadata into the LLM prompt package.

## Current Limits

The MVP uses local fielded lexical scoring, simple token overlap fallback, alias
matching, generated graph clusters, and deterministic fusion. It does not yet
perform embeddings, learned sparse retrieval, semantic query rewriting, or
calibrated reranking. Broad questions can still return generous packages; later
iterations should add package shaping, coverage-aware caps, and faithfulness
checks over the drafted answer text.
