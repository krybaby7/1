# Islamic History Discovery Engine Design

Date: 2026-06-17
Status: Design approved in brainstorming; ready for user review

## 1. Purpose

Build a source-diverse Islamic history research engine that can answer questions, compare source traditions, surface relationships, and generate candidate discoveries from Islamic historical corpora.

The system is not primarily a fatwa assistant. Its central purpose is historical and textual discovery: to help a researcher ask what claims exist, where they appear, how sources relate, where accounts agree or diverge, and which patterns might deserve further human investigation.

The long-term target is broad Islamic history. The first prototype should use a bounded vertical slice around the Battle of Badr because it is rich enough to test the architecture while remaining small enough to audit.

## 2. Guiding Principles

1. Source diversity is a first-class requirement.
2. Disagreement must be mapped before any claim is ranked.
3. Every meaningful relationship must trace back to source passages.
4. Model-generated structures are candidates, not facts, until validated.
5. The system should retrieve first, compare second, and hypothesize last.
6. The interface should expose the path from question to evidence to relationship to hypothesis.

## 3. Architecture

The architecture has three main layers:

1. Corpus evidence layer
2. Canonical research graph
3. Research agent and discovery views

### 3.1 Corpus Evidence Layer

The corpus layer stores raw and normalized source material:

- Classical Muslim sources
- Later Muslim scholarship
- Modern academic writing
- Non-Muslim and external historical sources where relevant
- Arabic originals
- Translations
- Manuscripts, print editions, OCR outputs, and digital editions

This layer preserves exact source text, passage anchors, edition metadata, language, translation relationships, full-text indexes, and vector indexes.

The corpus layer is the evidence layer. The agent must not answer substantive questions from model memory when the corpus cannot support the answer.

### 3.2 Canonical Research Graph

The graph layer stores structured research knowledge:

- Entities
- Events
- Places
- Tribes and groups
- Source works
- Editions and witnesses
- Passages
- Claims
- Assertions
- Variant clusters
- Source dependencies
- Candidate hypotheses

The canonical graph should be RDF/OWL-compatible or semantic-web-friendly, even if the first implementation uses simpler storage. Neo4j should be treated as an optional projection and exploration layer, not as the root of truth.

This keeps the project compatible with existing Islamic semantic work and allows the system to use RDF stores, SPARQL, SHACL validation, linked-data conventions, and graph projections as needed.

### 3.3 Graph Projection Options

The canonical graph can be projected into different systems depending on use case:

- RDF triple store such as Apache Jena/Fuseki or GraphDB for ontology, provenance, validation, and SPARQL.
- Neo4j for property-graph exploration, visual traversal, Cypher, and graph algorithms.
- Postgres or another relational/document store for source metadata, text records, and operational application data.
- Vector and full-text indexes for retrieval over passages.

The design should avoid locking the research graph to a single database before the data model and query needs are proven.

## 4. Core Data Model

### 4.1 SourceWork

A work-level source, such as a book, chronicle, tafsir, hadith collection, biography, article, manuscript tradition, or modern study.

Important fields:

- Stable source ID
- Title
- Author
- Author date range
- Language
- Genre
- Source family
- Tradition or perspective where relevant
- Bibliographic metadata
- Reliability/proximity metadata, if available

### 4.2 Witness / Edition

A concrete version of a SourceWork.

Examples:

- Manuscript witness
- Print edition
- Translation
- OCR output
- OpenITI text version
- Dataset release

Important fields:

- Stable witness ID
- Parent SourceWork
- Editor or translator
- Publication or manuscript metadata
- Language
- Version
- Digitization quality
- Rights and provenance metadata

### 4.3 Passage

An exact text span inside a Witness or Edition.

Important fields:

- Stable passage ID
- Witness ID
- Text
- Normalized text, stored separately from raw text
- Language
- Volume, page, section, hadith number, chapter, URI, or character offsets
- Embeddings
- Full-text index terms
- OCR confidence where relevant

### 4.4 Entity

A named or conceptual object.

Entity types include:

- Person
- Tribe
- Place
- Event
- Object
- Concept
- Motif
- Narrator
- Source authority
- Work

Entities need alias handling, language variants, transliteration variants, and entity-resolution status.

### 4.5 Claim

A normalized atomic proposition.

Examples:

- "Person X participated in event Y."
- "Source family A reports number N."
- "Event Y happened at place Z."
- "Author A transmits report R from authority B."

Claims are normalized for comparison. A claim is not itself the evidence. It is the structured proposition that can be supported, denied, qualified, or transmitted by passages.

### 4.6 Assertion

The link between a Passage and a Claim.

Assertion types include:

- Supports
- Denies
- Qualifies
- Mentions
- Quotes
- Transmits
- Repeats
- Omits, when absence is analytically meaningful and bounded by a defined source set

Important fields:

- Passage ID
- Claim ID
- Assertion type
- Confidence
- Extraction method
- Model or tool version
- Prompt version where relevant
- Human review status
- Notes

### 4.7 Variant Cluster

A set of competing or related claims around the same historical question.

Examples:

- Different participant counts
- Different event sequences
- Different named participants
- Different dates
- Different motives or explanations

Variant clusters support disagreement maps and claim ranking.

### 4.8 Hypothesis

A candidate discovery generated from patterns in text and graph data.

A hypothesis must include:

- Evidence path
- Supporting passages
- Counter-evidence or missing evidence
- Source-family distribution
- Confidence level
- Open questions
- Human review status

Hypotheses must remain visibly separate from source-supported claims until reviewed.

## 5. Ingestion and Data Flow

The ingestion pipeline should be staged:

1. Source intake
2. Normalization
3. Passage indexing
4. Extraction
5. Linking
6. Validation
7. Graph build
8. Research views

### 5.1 Source Intake

Initial source families should include:

- OpenITI corpus material
- KITAB-derived text reuse data where available
- SemanticHadith and SemanticTafsir as ontology and modeling references
- PDFs and digitized editions
- Translations
- Modern academic works

### 5.2 Normalization

Normalize metadata without overwriting raw source text.

Normalization includes:

- Stable IDs
- Author metadata
- Source family
- Genre
- Language
- Edition/witness relationships
- Date ranges
- Transliteration variants

### 5.3 Passage Indexing

Segment sources into passages and preserve exact anchors. Build both full-text and vector indexes.

Indexing should support:

- Arabic search
- Translation search
- Metadata filters
- Date filters
- Source-family filters
- Edition filters

### 5.4 Extraction

Extract candidate structure:

- Entities
- Events
- Dates
- Claims
- Isnad and transmission structures where present
- Quotations
- Motifs
- Source references

Extraction results must include model/tool version, confidence, and review status.

### 5.5 Linking

Link extracted objects through:

- Entity resolution
- Claim normalization
- Variant clustering
- Text reuse matching
- Citation matching
- Source dependency detection

Potential source dependencies should be labeled as candidates unless confirmed.

### 5.6 Validation

Validation includes:

- Confidence thresholds
- Schema checks
- Source-anchor checks
- Contradiction checks
- Human review queues
- Regression benchmarks

The graph should not promote generated structure to reviewed knowledge without validation.

## 6. Retrieval and Agent Behavior

The agent should execute a research workflow:

1. Classify the query
2. Retrieve evidence
3. Traverse the graph
4. Compare sources
5. Compose output

### 6.1 Query Types

Supported query types:

- Factual lookup
- Source comparison
- Chronology reconstruction
- Relationship discovery
- Source criticism
- Variant analysis
- Hypothesis generation

### 6.2 Retrieval

Retrieval should combine:

- Full-text search
- Vector search
- Metadata filtering
- Graph traversal
- Source-family filtering
- Passage anchor lookup

The agent should prefer insufficient-evidence responses over unsupported synthesis.

### 6.3 Agent Modes

Answer Mode:
Grounded synthesis with exact citations and uncertainty notes.

Compare Mode:
Tables, timelines, variant clusters, and source-family comparison.

Discovery Mode:
Unusual patterns and candidate hypotheses. These must be labeled as hypotheses, not conclusions.

### 6.4 Required Agent Rules

- Retrieve exact passages before answering substantive questions.
- Show disagreement before ranking claims.
- Label hypotheses separately from claims.
- Expose ranking criteria.
- Avoid flattening source families into one narrative.
- Avoid treating later summaries as equal to early witnesses without saying so.
- Refuse or qualify answers when retrieval is weak.

## 7. Research Views

The product surface should be a research workspace, not only a chat interface.

Core panels:

- Question and answer
- Evidence panel
- Source map
- Claim table
- Graph view
- Timeline and map view

### 7.1 Question and Answer

Shows grounded synthesis, selected agent mode, confidence, uncertainty, and links to evidence.

### 7.2 Evidence Panel

Shows exact passages, Arabic and translation where available, anchors, source metadata, and extraction confidence.

### 7.3 Source Map

Shows source family, author date, genre, proximity, and possible dependencies.

### 7.4 Claim Table

Shows normalized claims, supporting passages, conflicting passages, assertion type, confidence, and review status.

### 7.5 Graph View

Shows people, tribes, places, events, sources, claims, and relationship paths.

### 7.6 Timeline and Map View

Shows date ranges, uncertain chronology, locations, and sequence variants.

## 8. Error Handling and Evaluation

The system should test each layer separately.

### 8.1 Failure Modes

Retrieval failure:

- Relevant passage missing
- Wrong edition retrieved
- Translation mismatch
- Weak recall

Extraction failure:

- Entity split or merge
- False date
- Overbroad claim
- Quotation boundary error

Graph failure:

- Incorrect linking
- Hallucinated source dependency
- Confused variant cluster

Agent failure:

- Overconfident synthesis
- Hidden ranking
- Unsupported hypothesis
- Flattened source traditions

### 8.2 Evaluation Layers

Corpus QA:
Source metadata, OCR quality, passage anchors, edition tracking.

Retrieval Bench:
Known questions with expected passages and source families.

Extraction Bench:
Gold-labeled people, events, dates, claims, and citations.

Graph Bench:
Known relationships, conflict clusters, and text-reuse links.

Answer Bench:
Citation faithfulness, disagreement mapping, refusal behavior, and hypothesis labeling.

### 8.3 Discovery Guardrails

Candidate discoveries require:

- Evidence paths
- Supporting passages
- Counter-evidence
- Source-family distribution
- Uncertainty notes
- Open questions
- Human review status

The system must not promote a hypothesis to accepted knowledge without review.

## 9. First Prototype Scope

The first prototype should use the Battle of Badr as a vertical slice.

This is not because the final project is about Badr. Badr is a bounded test case with enough historical, textual, geographical, Quranic, hadith, biographical, and source-critical complexity to test the full architecture.

The prototype should include all major system behaviors in thin form:

- Source intake from a small source-diverse corpus
- Passage indexing
- Entity extraction
- Claim extraction
- Assertion tracking
- Variant clustering
- Source-family comparison
- Relationship graph
- Timeline or event sequence view
- Candidate hypothesis output
- Evaluation against a small gold set

The first prototype should stay small enough for manual audit.

## 10. Existing Work To Reuse

The project should reuse or learn from:

- OpenITI for machine-actionable Islamicate texts.
- KITAB for text reuse and source-dependency methods.
- SemanticHadith for hadith RDF and ontology modeling.
- SemanticTafsir for Quranic exegesis knowledge graph modeling.
- Ilm for practical Islamic hybrid search, GraphRAG, narrator graphs, and hadith tooling ideas.
- RDF/OWL tooling such as Apache Jena/Fuseki or GraphDB.
- Neo4j and neosemantics for graph exploration and RDF/property-graph bridging.

These projects accelerate corpus acquisition, modeling, and search. The proposed system remains distinct because it focuses on source-diverse, claim-level historical discovery across Islamic history.

## 11. Deferred Decisions

These decisions should be made during implementation planning, after the design is accepted:

- Exact first source list for the Badr slice.
- Whether the canonical graph starts in RDF directly or in an internal schema that exports RDF.
- First vector database or search engine.
- First LLM/provider stack for extraction and agent behavior.
- UI framework and visualization libraries.
- Human review workflow depth for the first prototype.

The implementation plan should choose the smallest stack that proves the architecture without preventing later RDF/OWL and Neo4j projections.

## 12. Success Criteria

The prototype succeeds if it can:

1. Ingest a small, source-diverse Badr corpus with stable source metadata.
2. Retrieve exact passages for research questions.
3. Extract entities, claims, assertions, and variant clusters with review status.
4. Show disagreement before ranking.
5. Produce source-grounded answers with exact citations.
6. Surface at least a few candidate relationship or source-dependency hypotheses with evidence paths.
7. Refuse or qualify answers when the corpus is insufficient.
8. Pass a small benchmark for retrieval, extraction, graph links, and answer faithfulness.

## 13. Non-Goals For The First Prototype

- Full coverage of Islamic history.
- Final historical judgments.
- Autonomous fatwa-like answers.
- Fully automated source reliability scoring.
- Production-scale ingestion.
- Replacing human scholarly review.

The first prototype should prove that the architecture can preserve evidence, compare source diversity, and surface candidate discoveries in a bounded domain.

## 14. References And Starting Points

- OpenITI Zenodo release: https://zenodo.org/records/17767721
- OpenITI affiliated projects, including KITAB and Digital Sira: https://openiti.org/projects/Projects%20Affiliated%20with%20OpenITI.html
- SemanticHadith RDF: https://figshare.com/articles/journal_contribution/Semantic_Hadith_RDF/7964558
- SemanticTafsir: https://www.semantic-web-journal.net/content/semantictafsir-building-cultural-heritage-ontology-and-knowledge-graph-quranic-exegesis-al
- Ilm: https://github.com/arriqaaq/ilm
- Apache Jena Fuseki: https://jena.apache.org/documentation/fuseki2/
- GraphDB reasoning: https://graphdb.ontotext.com/documentation/11.3/reasoning.html
- GraphDB SHACL validation: https://graphdb.ontotext.com/documentation/11.3/shacl-validation.html
- Neo4j neosemantics: https://neo4j.com/labs/neosemantics/
- BADR Project overview: https://digitalorientalist.com/2026/02/03/the-badr-project-7th-21st-c-a-tei-based-approach-to-premodern-islamic-texts/
