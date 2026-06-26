from __future__ import annotations

from collections import Counter
import hashlib
import math
import os
import re
from dataclasses import dataclass, field
from typing import Iterable, Protocol

from .graph import COUNTER_ASSERTION_TYPES, SUPPORT_ASSERTION_TYPES, ResearchGraph
from .models import (
    Assertion,
    AssertionType,
    Claim,
    Entity,
    EntityType,
    ReviewStatus,
    SourceFamily,
    SourceScope,
)
from .repository import Corpus
from .search import SearchEngine


TOKEN_RE = re.compile(r"[\w']+", re.UNICODE)

STOPWORDS = {
    "a",
    "about",
    "after",
    "an",
    "and",
    "are",
    "around",
    "as",
    "at",
    "be",
    "been",
    "being",
    "before",
    "by",
    "corpus",
    "do",
    "does",
    "did",
    "for",
    "from",
    "how",
    "in",
    "into",
    "is",
    "of",
    "on",
    "or",
    "say",
    "should",
    "source",
    "sources",
    "the",
    "this",
    "to",
    "was",
    "were",
    "what",
    "where",
    "which",
    "with",
}

COMPARE_TOKENS = {
    "compare",
    "comparison",
    "conflict",
    "different",
    "difference",
    "differ",
    "disagree",
    "disagreement",
    "variant",
    "variation",
    "vary",
}
DISCOVERY_TOKENS = {"discover", "discovery"}
RELATIONSHIP_TOKENS = {"connect", "connection", "motif", "pattern", "relationship", "theme"}
COUNT_TOKENS = {"count", "many", "number", "size", "total"}
SOURCE_BOUNDARY_TOKENS = {
    "authority",
    "candidate",
    "dependency",
    "direct",
    "isnad",
    "lead",
    "source",
    "transmission",
}
DIRECT_EVIDENCE_TOKENS = {"evidence", "mention", "report", "say"}
SOURCE_LEAD_PREDICATE_FRAGMENTS = {
    "source_dependency",
    "source_transmission",
    "transmission_variant",
}
SOURCE_LEAD_MATERIAL_TYPES = {"source_lead", "source_dependency"}
NOT_INDEPENDENT_MARKER = "not_independent_direct_event_confirmation"
ANALYSIS_FAMILIES = {SourceFamily.MODERN_ACADEMIC, SourceFamily.MODERN_MUSLIM}
ANALYTICAL_RELATION_KINDS = {
    "challenges_trade_based_rise_of_islam_explanation": "challenge",
}
COMPARISON_DIMENSIONS_BY_PREDICATE = {
    "reports_participant_count": ("side",),
}
COMPARISON_PREDICATE_ALIASES: dict[str, tuple[str, dict[str, str]]] = {
    "reports_expedition_logistics": (
        "reports_participant_count",
        {"side": "muslim"},
    ),
    "reports_event_date_variants": ("reports_event_date", {}),
    "reports_angelic_reinforcement": (
        "reports_angelic_reinforcement_count",
        {},
    ),
    "reports_angelic_reinforcement_numbers": (
        "reports_angelic_reinforcement_count",
        {},
    ),
    "reports_angelic_assistance": (
        "reports_angelic_participation",
        {},
    ),
    "harmonizes_angelic_reinforcement_numbers": (
        "reports_angelic_reinforcement_count",
        {},
    ),
    "limits_badr_angel_count_to_explicit_quranic_number": (
        "reports_angelic_reinforcement_count",
        {},
    ),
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
REPORTS_ONLY_CAP = 24
ANALYSIS_ONLY_CAP = 8
BOTH_REPORT_CAP = 18
BOTH_ANALYSIS_CAP = 6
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
OPPOSING_SIDE_TERMS = {"enemy", "meccan", "nonmuslim", "opposing", "pagan", "quraysh", "qurayshi"}
WEAK_NAME_TOKENS = {"abu", "al", "b", "bin", "ibn"}
SHAPING_TOPIC_STOPWORDS = {"frame", "framing", "source", "sources"}
WEAK_COUNT_TOKENS = {
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
    "hundred",
    "thousand",
}

SYNONYMS = {
    "anfal": {"booty", "khum", "khums", "spoil"},
    "angel": {"angelic"},
    "angelic": {"angel"},
    "army": {"force", "participant", "troop", "warrior"},
    "booty": {"anfal", "spoil"},
    "captive": {"prisoner"},
    "command": {"address", "authority", "order"},
    "count": {"many", "number", "size", "total"},
    "divine": {"allah", "god"},
    "enemy": {"meccan", "opposing", "quraysh"},
    "force": {"army", "participant", "troop"},
    "khum": {"anfal", "khums", "one", "fifth", "spoil"},
    "khums": {"anfal", "khum", "one", "fifth", "spoil"},
    "lead": {"candidate", "dependency", "source", "transmission"},
    "meccan": {"enemy", "opposing", "quraysh"},
    "muslim": {"believer"},
    "opposing": {"enemy", "meccan", "quraysh"},
    "prisoner": {"captive"},
    "quraysh": {"enemy", "meccan", "opposing", "qurayshi"},
    "report": {"account", "evidence", "mention"},
    "spoil": {"anfal", "booty", "khum", "khums"},
    "troop": {"army", "force", "participant", "warrior"},
    "urwa": {"zubayr"},
    "variant": {"different", "variation", "vary"},
}

DEFAULT_DIRECT_RECORD_CAP = 16
DEFAULT_COMPARE_DIRECT_RECORD_CAP = 19
DEFAULT_SOURCE_LEAD_RECORD_CAP = 12
INDEXED_LEXICAL_CANDIDATE_LIMIT = 80
TFIDF_VECTOR_CANDIDATE_LIMIT = 80
EMBEDDING_VECTOR_CANDIDATE_LIMIT = 80
BM25_K1 = 1.2
BM25_B = 0.75
INDEX_FIELD_WEIGHTS = {
    "claim": 2.4,
    "passage": 1.0,
    "assertion": 0.7,
    "source": 0.6,
}


@dataclass(frozen=True)
class RetrievalPlan:
    query: str
    terms: tuple[str, ...]
    expanded_terms: tuple[str, ...]
    intent: str
    target_entity_ids: tuple[str, ...]
    unknown_terms: tuple[str, ...] = field(default_factory=tuple)
    source_boundary: bool = False
    count_query: bool = False
    ambiguous_metric: bool = False
    broad: bool = False
    direct_evidence_query: bool = False
    source_scope: SourceScope | None = None
    clarification_required: bool = False


@dataclass(frozen=True)
class RetrievalCandidate:
    assertion_id: str
    claim_id: str
    passage_id: str
    score: float
    route: str
    matched_terms: tuple[str, ...] = field(default_factory=tuple)
    variant_cluster_id: str = ""


@dataclass(frozen=True)
class FieldedLexicalMatch:
    assertion_id: str
    claim_id: str
    passage_id: str
    score: float
    matched_terms: tuple[str, ...]


@dataclass(frozen=True)
class _FieldedLexicalDocument:
    assertion_id: str
    claim_id: str
    passage_id: str
    field_term_counts: dict[str, Counter[str]]
    field_lengths: dict[str, int]


@dataclass(frozen=True)
class _TfidfVectorDocument:
    assertion_id: str
    claim_id: str
    passage_id: str
    term_counts: Counter[str]


@dataclass(frozen=True)
class _EmbeddingVectorDocument:
    assertion_id: str
    claim_id: str
    passage_id: str
    text: str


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


@dataclass(frozen=True)
class EvidencePackage:
    plan: RetrievalPlan
    direct_records: list[RetrievalEvidenceRecord] = field(default_factory=list)
    source_lead_records: list[RetrievalEvidenceRecord] = field(default_factory=list)
    variant_cluster_ids: list[str] = field(default_factory=list)
    distinct_signatures_by_cluster: dict[
        str,
        tuple[tuple[object, ...], ...],
    ] = field(default_factory=dict)
    candidates: list[RetrievalCandidate] = field(default_factory=list)

    @property
    def evidence_records(self) -> list[RetrievalEvidenceRecord]:
        return [*self.direct_records, *self.source_lead_records]

    @property
    def has_evidence(self) -> bool:
        return bool(self.evidence_records)

    @property
    def assertion_ids(self) -> list[str]:
        return [record.assertion_id for record in self.evidence_records]

    @property
    def claim_ids(self) -> list[str]:
        return sorted({record.claim_id for record in self.evidence_records})

    @property
    def passage_ids(self) -> list[str]:
        return sorted({record.passage_id for record in self.evidence_records})


class VectorRetriever(Protocol):
    def retrieve(self, plan: RetrievalPlan) -> Iterable[RetrievalCandidate]:
        """Return vector candidates for a plan."""


class EmbeddingProvider(Protocol):
    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Return one dense embedding for each input text."""


class LearnedSparseRetriever(Protocol):
    def retrieve(self, plan: RetrievalPlan) -> Iterable[RetrievalCandidate]:
        """Return learned sparse candidates for a plan."""


class VectorRetrievalConfigurationError(ValueError):
    """Raised when the requested vector retrieval mode cannot be configured."""


class NullVectorRetriever:
    def retrieve(self, plan: RetrievalPlan) -> Iterable[RetrievalCandidate]:
        return []


class NullLearnedSparseRetriever:
    def retrieve(self, plan: RetrievalPlan) -> Iterable[RetrievalCandidate]:
        return []


class FakeEmbeddingProvider:
    def __init__(self, *, dimensions: int = 64):
        if dimensions <= 0:
            raise ValueError("FakeEmbeddingProvider dimensions must be positive")
        self.dimensions = dimensions

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_text(text) for text in texts]

    def _embed_text(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        for term in _fake_embedding_terms(text):
            digest = hashlib.sha256(term.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % self.dimensions
            vector[index] += 1.0
        return _normalized_dense_vector(vector)


class SentenceTransformersEmbeddingProvider:
    def __init__(self, model_name: str):
        model_name = model_name.strip()
        if not model_name:
            raise VectorRetrievalConfigurationError(
                "IHDE_EMBEDDING_MODEL is required when IHDE_VECTOR_MODE=embedding"
            )
        try:
            from sentence_transformers import SentenceTransformer
        except ModuleNotFoundError as exc:
            raise VectorRetrievalConfigurationError(
                "sentence-transformers is not installed; install it to use "
                "IHDE_VECTOR_MODE=embedding"
            ) from exc
        try:
            self.model = SentenceTransformer(model_name, local_files_only=True)
        except TypeError as exc:
            raise VectorRetrievalConfigurationError(
                "installed sentence-transformers version does not support local-only "
                "model loading; upgrade sentence-transformers or inject an embedding provider"
            ) from exc
        except Exception as exc:
            raise VectorRetrievalConfigurationError(
                f"failed to load embedding model '{model_name}' from local files: {exc}"
            ) from exc

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        try:
            embeddings = self.model.encode(
                texts,
                convert_to_numpy=False,
                normalize_embeddings=False,
            )
        except Exception as exc:
            raise VectorRetrievalConfigurationError(
                f"failed to embed texts with configured model: {exc}"
            ) from exc
        return [_coerce_embedding_vector(embedding) for embedding in embeddings]


class FieldedLexicalIndex:
    def __init__(self, documents: Iterable[_FieldedLexicalDocument]):
        self.documents = list(documents)
        self.document_count = len(self.documents)
        self.field_document_frequency: dict[str, Counter[str]] = {
            field_name: Counter()
            for field_name in INDEX_FIELD_WEIGHTS
        }
        field_lengths: dict[str, list[int]] = {
            field_name: []
            for field_name in INDEX_FIELD_WEIGHTS
        }
        for document in self.documents:
            for field_name in INDEX_FIELD_WEIGHTS:
                term_counts = document.field_term_counts.get(field_name, Counter())
                self.field_document_frequency[field_name].update(term_counts.keys())
                field_lengths[field_name].append(document.field_lengths.get(field_name, 0))
        self.average_field_lengths = {
            field_name: (sum(lengths) / len(lengths) if lengths else 0.0)
            for field_name, lengths in field_lengths.items()
        }

    @classmethod
    def from_corpus(cls, corpus: Corpus) -> "FieldedLexicalIndex":
        documents: list[_FieldedLexicalDocument] = []
        for assertion in corpus.assertions.values():
            fields = _assertion_index_fields(assertion, corpus)
            if fields is None:
                continue
            field_term_counts = {
                field_name: Counter(_token_list(field_text))
                for field_name, field_text in fields.items()
            }
            documents.append(
                _FieldedLexicalDocument(
                    assertion_id=assertion.id,
                    claim_id=assertion.claim_id,
                    passage_id=assertion.passage_id,
                    field_term_counts=field_term_counts,
                    field_lengths={
                        field_name: sum(term_counts.values())
                        for field_name, term_counts in field_term_counts.items()
                    },
                )
            )
        return cls(documents)

    def search(self, plan: RetrievalPlan, *, limit: int = INDEXED_LEXICAL_CANDIDATE_LIMIT) -> list[FieldedLexicalMatch]:
        if limit <= 0 or not self.documents:
            return []
        query_terms = set(plan.expanded_terms)
        if not query_terms:
            return []
        matches: list[FieldedLexicalMatch] = []
        for document in self.documents:
            score = 0.0
            matched_terms: set[str] = set()
            for field_name, field_weight in INDEX_FIELD_WEIGHTS.items():
                field_counts = document.field_term_counts.get(field_name, Counter())
                field_length = document.field_lengths.get(field_name, 0)
                average_field_length = self.average_field_lengths.get(field_name, 0.0)
                if not field_counts or average_field_length <= 0:
                    continue
                for term in query_terms:
                    term_frequency = field_counts.get(term, 0)
                    if term_frequency <= 0:
                        continue
                    matched_terms.add(term)
                    score += field_weight * self._bm25_term_score(
                        term,
                        term_frequency,
                        field_length,
                        average_field_length,
                        field_name,
                    )
            if matched_terms:
                matches.append(
                    FieldedLexicalMatch(
                        assertion_id=document.assertion_id,
                        claim_id=document.claim_id,
                        passage_id=document.passage_id,
                        score=score,
                        matched_terms=tuple(sorted(matched_terms)),
                    )
                )
        return sorted(matches, key=lambda match: (-match.score, match.assertion_id))[:limit]

    def _bm25_term_score(
        self,
        term: str,
        term_frequency: int,
        field_length: int,
        average_field_length: float,
        field_name: str,
    ) -> float:
        document_frequency = self.field_document_frequency[field_name].get(term, 0)
        if document_frequency <= 0:
            return 0.0
        idf = math.log(1.0 + (self.document_count - document_frequency + 0.5) / (document_frequency + 0.5))
        normalized_length = field_length / average_field_length if average_field_length else 0.0
        denominator = term_frequency + BM25_K1 * (1.0 - BM25_B + BM25_B * normalized_length)
        return idf * ((term_frequency * (BM25_K1 + 1.0)) / denominator)


class TfidfVectorIndex:
    def __init__(self, documents: Iterable[_TfidfVectorDocument]):
        self.documents = list(documents)
        self.document_count = len(self.documents)
        self.document_frequency: Counter[str] = Counter()
        for document in self.documents:
            self.document_frequency.update(document.term_counts.keys())
        self.idf = {
            term: math.log((1.0 + self.document_count) / (1.0 + document_frequency)) + 1.0
            for term, document_frequency in self.document_frequency.items()
        }
        self.vectors = {
            document.assertion_id: self._normalized_vector(document.term_counts)
            for document in self.documents
        }

    @classmethod
    def from_corpus(cls, corpus: Corpus) -> "TfidfVectorIndex":
        documents: list[_TfidfVectorDocument] = []
        for assertion in corpus.assertions.values():
            fields = _assertion_index_fields(assertion, corpus)
            if fields is None:
                continue
            term_counts = Counter(_token_list(" ".join(fields.values())))
            documents.append(
                _TfidfVectorDocument(
                    assertion_id=assertion.id,
                    claim_id=assertion.claim_id,
                    passage_id=assertion.passage_id,
                    term_counts=term_counts,
                )
            )
        return cls(documents)

    def search(
        self,
        plan: RetrievalPlan,
        *,
        limit: int = TFIDF_VECTOR_CANDIDATE_LIMIT,
    ) -> list[FieldedLexicalMatch]:
        if limit <= 0 or not self.documents:
            return []
        query_vector = self._query_vector(plan)
        if not query_vector:
            return []
        matches: list[FieldedLexicalMatch] = []
        for document in self.documents:
            document_vector = self.vectors.get(document.assertion_id, {})
            score = sum(
                query_weight * document_vector.get(term, 0.0)
                for term, query_weight in query_vector.items()
            )
            if score <= 0.0:
                continue
            matches.append(
                FieldedLexicalMatch(
                    assertion_id=document.assertion_id,
                    claim_id=document.claim_id,
                    passage_id=document.passage_id,
                    score=score,
                    matched_terms=tuple(
                        sorted(term for term in query_vector if term in document_vector)
                    ),
                )
            )
        return sorted(matches, key=lambda match: (-match.score, match.assertion_id))[:limit]

    def _query_vector(self, plan: RetrievalPlan) -> dict[str, float]:
        term_counts = Counter(
            term
            for term in plan.expanded_terms
            if term in self.document_frequency
        )
        return self._normalized_vector(term_counts)

    def _normalized_vector(self, term_counts: Counter[str]) -> dict[str, float]:
        weighted = {
            term: (1.0 + math.log(term_frequency)) * self.idf.get(term, 0.0)
            for term, term_frequency in term_counts.items()
            if term_frequency > 0 and self.idf.get(term, 0.0) > 0.0
        }
        norm = math.sqrt(sum(weight * weight for weight in weighted.values()))
        if norm <= 0.0:
            return {}
        return {
            term: weight / norm
            for term, weight in weighted.items()
        }


class TfidfVectorRetriever:
    def __init__(
        self,
        index: TfidfVectorIndex,
        *,
        limit: int = TFIDF_VECTOR_CANDIDATE_LIMIT,
    ):
        self.index = index
        self.limit = limit

    @classmethod
    def from_corpus(cls, corpus: Corpus) -> "TfidfVectorRetriever":
        return cls(TfidfVectorIndex.from_corpus(corpus))

    def retrieve(self, plan: RetrievalPlan) -> Iterable[RetrievalCandidate]:
        return [
            RetrievalCandidate(
                assertion_id=match.assertion_id,
                claim_id=match.claim_id,
                passage_id=match.passage_id,
                score=match.score,
                route="vector_tfidf",
                matched_terms=match.matched_terms,
            )
            for match in self.index.search(plan, limit=self.limit)
        ]


class EmbeddingVectorIndex:
    def __init__(
        self,
        documents: Iterable[_EmbeddingVectorDocument],
        provider: EmbeddingProvider,
    ):
        self.documents = list(documents)
        self.provider = provider
        embeddings = provider.embed_texts([document.text for document in self.documents])
        if len(embeddings) != len(self.documents):
            raise VectorRetrievalConfigurationError(
                "embedding provider returned a different number of vectors than input texts"
            )
        self.vectors: dict[str, list[float]] = {}
        vector_dimensions: int | None = None
        for document, embedding in zip(self.documents, embeddings):
            vector = _normalized_dense_vector(_coerce_embedding_vector(embedding))
            if vector_dimensions is None:
                vector_dimensions = len(vector)
            elif len(vector) != vector_dimensions:
                raise VectorRetrievalConfigurationError(
                    "embedding provider returned vectors with inconsistent dimensions"
                )
            self.vectors[document.assertion_id] = vector

    @classmethod
    def from_corpus(
        cls,
        corpus: Corpus,
        provider: EmbeddingProvider,
    ) -> "EmbeddingVectorIndex":
        documents: list[_EmbeddingVectorDocument] = []
        for assertion in corpus.assertions.values():
            fields = _assertion_index_fields(assertion, corpus)
            if fields is None:
                continue
            documents.append(
                _EmbeddingVectorDocument(
                    assertion_id=assertion.id,
                    claim_id=assertion.claim_id,
                    passage_id=assertion.passage_id,
                    text=" ".join(fields.values()),
                )
            )
        return cls(documents, provider)

    def search(
        self,
        plan: RetrievalPlan,
        *,
        limit: int = EMBEDDING_VECTOR_CANDIDATE_LIMIT,
    ) -> list[FieldedLexicalMatch]:
        if limit <= 0 or not self.documents:
            return []
        query_embedding = self.provider.embed_texts([_embedding_query_text(plan)])
        if len(query_embedding) != 1:
            raise VectorRetrievalConfigurationError(
                "embedding provider returned an invalid query vector count"
            )
        query_vector = _normalized_dense_vector(_coerce_embedding_vector(query_embedding[0]))
        if not query_vector:
            return []
        matches: list[FieldedLexicalMatch] = []
        query_terms = set(plan.expanded_terms)
        for document in self.documents:
            document_vector = self.vectors.get(document.assertion_id, [])
            score = _dense_cosine_similarity(query_vector, document_vector)
            if score <= 0.0:
                continue
            matches.append(
                FieldedLexicalMatch(
                    assertion_id=document.assertion_id,
                    claim_id=document.claim_id,
                    passage_id=document.passage_id,
                    score=score,
                    matched_terms=tuple(sorted(query_terms & _tokens(document.text))),
                )
            )
        return sorted(matches, key=lambda match: (-match.score, match.assertion_id))[:limit]


class EmbeddingVectorRetriever:
    def __init__(
        self,
        index: EmbeddingVectorIndex,
        *,
        limit: int = EMBEDDING_VECTOR_CANDIDATE_LIMIT,
    ):
        self.index = index
        self.limit = limit

    @classmethod
    def from_corpus(
        cls,
        corpus: Corpus,
        provider: EmbeddingProvider,
    ) -> "EmbeddingVectorRetriever":
        return cls(EmbeddingVectorIndex.from_corpus(corpus, provider))

    def retrieve(self, plan: RetrievalPlan) -> Iterable[RetrievalCandidate]:
        return [
            RetrievalCandidate(
                assertion_id=match.assertion_id,
                claim_id=match.claim_id,
                passage_id=match.passage_id,
                score=match.score,
                route="vector_embedding",
                matched_terms=match.matched_terms,
            )
            for match in self.index.search(plan, limit=self.limit)
        ]


class QueryPlanner:
    def __init__(self, corpus: Corpus):
        self.corpus = corpus

    def plan(
        self,
        query: str,
        source_scope: SourceScope | None = None,
    ) -> RetrievalPlan:
        resolved_scope = source_scope or _explicit_scope_from_query(query)
        planning_query = _query_without_scope_phrases(query)
        terms = sorted(_tokens(planning_query))
        expanded_terms = sorted(_expand_terms(terms, planning_query))
        intent = _intent_for_terms(terms)
        target_entity_ids = tuple(
            self._target_entity_ids(planning_query, set(expanded_terms))
        )
        unknown_terms = tuple(sorted(set(terms) - self._known_corpus_terms() - COMPARE_TOKENS - DIRECT_EVIDENCE_TOKENS))
        source_boundary = bool(set(terms) & SOURCE_BOUNDARY_TOKENS)
        count_query = _is_count_query(planning_query, set(terms))
        ambiguous_metric = self._is_ambiguous_metric_query(set(terms), target_entity_ids, count_query)
        direct_evidence_query = bool(set(terms) & DIRECT_EVIDENCE_TOKENS)
        broad = self._is_broad_query(set(terms), target_entity_ids, intent)
        clarification_required = (
            intent == "compare"
            and broad
            and resolved_scope is None
        )
        return RetrievalPlan(
            query=query,
            terms=tuple(terms),
            expanded_terms=tuple(expanded_terms),
            intent=intent,
            target_entity_ids=target_entity_ids,
            unknown_terms=unknown_terms,
            source_boundary=source_boundary,
            count_query=count_query,
            ambiguous_metric=ambiguous_metric,
            broad=broad,
            direct_evidence_query=direct_evidence_query,
            source_scope=resolved_scope,
            clarification_required=clarification_required,
        )

    def _known_corpus_terms(self) -> set[str]:
        values: list[str] = []
        for entity in self.corpus.entities.values():
            values.extend([entity.id, entity.label, *entity.aliases, str(entity.metadata)])
        for claim in self.corpus.claims.values():
            values.extend([claim.id, claim.text, claim.predicate, str(claim.qualifiers), *claim.subject_ids, *claim.object_ids])
        for passage in self.corpus.passages.values():
            values.extend([passage.id, passage.text, str(passage.metadata)])
        for source_work in self.corpus.source_works.values():
            values.extend([source_work.id, source_work.title, source_work.author, str(source_work.metadata)])
        return _tokens(" ".join(values))

    def _target_entity_ids(self, query: str, expanded_terms: set[str]) -> list[str]:
        lowered_query = query.lower()
        core_event_terms = {
            term
            for entity in self.corpus.entities.values()
            if entity.entity_type is EntityType.EVENT and entity.id.startswith("event:")
            for term in _tokens(" ".join([entity.label, *entity.aliases]))
        }
        matches: list[tuple[float, str]] = []
        for entity in self.corpus.entities.values():
            label_texts = [entity.id, entity.label, *entity.aliases]
            label_terms = _tokens(" ".join(label_texts))
            if not label_terms:
                continue
            phrase_hit = any(
                label.lower() in lowered_query
                for label in [entity.label, *entity.aliases]
                if len(label.strip()) > 2
            )
            matched = expanded_terms & label_terms
            distinctive = matched - STOPWORDS - {"event", "concept", "entity", "source"}
            if not entity.id.startswith("event:"):
                distinctive -= core_event_terms
            if not phrase_hit and distinctive and distinctive <= WEAK_NAME_TOKENS:
                continue
            if (
                entity.entity_type is EntityType.COUNT
                and not phrase_hit
                and distinctive
                and distinctive <= WEAK_COUNT_TOKENS
            ):
                continue
            if not phrase_hit and not distinctive:
                continue
            score = float(len(distinctive))
            if phrase_hit:
                score += 4.0
            if entity.entity_type is EntityType.EVENT and entity.id.startswith("event:") and distinctive:
                score += 1.0
            matches.append((-score, entity.id))
        return [entity_id for _, entity_id in sorted(matches)]

    def _is_ambiguous_metric_query(
        self,
        terms: set[str],
        target_entity_ids: tuple[str, ...],
        count_query: bool,
    ) -> bool:
        if not count_query:
            return False
        target_entity_terms = set()
        for entity_id in target_entity_ids:
            entity = self.corpus.entities.get(entity_id)
            if entity is None:
                continue
            if entity.entity_type is EntityType.EVENT:
                target_entity_terms.update(_tokens(entity.label))
                for alias in entity.aliases:
                    target_entity_terms.update(_tokens(alias))
        topic_terms = terms - COUNT_TOKENS - target_entity_terms
        topic_terms -= {"report", "reported", "source", "sources"}
        return not topic_terms

    def _is_broad_query(self, terms: set[str], target_entity_ids: tuple[str, ...], intent: str) -> bool:
        if intent == "compare" and any(_is_event_entity(self.corpus, entity_id) for entity_id in target_entity_ids):
            non_event_targets = [
                entity_id for entity_id in target_entity_ids if not _is_event_entity(self.corpus, entity_id)
            ]
            return not non_event_targets
        return False


class HybridRetriever:
    def __init__(
        self,
        corpus: Corpus,
        graph: ResearchGraph,
        search: SearchEngine,
        lexical_index: FieldedLexicalIndex | None = None,
        use_legacy_lexical_fallback: bool = True,
    ):
        self.corpus = corpus
        self.graph = graph
        self.search = search
        self.lexical_index = lexical_index or FieldedLexicalIndex.from_corpus(corpus)
        self.use_legacy_lexical_fallback = use_legacy_lexical_fallback

    def retrieve(self, plan: RetrievalPlan) -> list[RetrievalCandidate]:
        candidates: list[RetrievalCandidate] = []
        candidates.extend(self._indexed_lexical_candidates(plan))
        if self.use_legacy_lexical_fallback:
            candidates.extend(self._claim_lexical_candidates(plan))
            candidates.extend(self._passage_lexical_candidates(plan))
            candidates.extend(self._assertion_lexical_candidates(plan))
        candidates.extend(self._entity_candidates(plan))
        return candidates

    def _indexed_lexical_candidates(self, plan: RetrievalPlan) -> list[RetrievalCandidate]:
        candidates: list[RetrievalCandidate] = []
        for match in self.lexical_index.search(plan):
            claim = self.corpus.claims.get(match.claim_id)
            score = match.score
            if claim is not None:
                if any(entity_id in claim.subject_ids or entity_id in claim.object_ids for entity_id in plan.target_entity_ids):
                    score += 2.0
                if plan.count_query and _claim_is_count_related(claim, self.corpus):
                    score += 2.0
                if plan.source_boundary and _claim_is_source_boundary_related(claim):
                    score += 3.0
            candidates.append(
                RetrievalCandidate(
                    assertion_id=match.assertion_id,
                    claim_id=match.claim_id,
                    passage_id=match.passage_id,
                    score=score,
                    route="indexed_lexical",
                    matched_terms=match.matched_terms,
                )
            )
        return candidates

    def _claim_lexical_candidates(self, plan: RetrievalPlan) -> list[RetrievalCandidate]:
        candidates: list[RetrievalCandidate] = []
        query_terms = set(plan.expanded_terms)
        for claim in self.corpus.claims.values():
            claim_terms = _claim_terms(claim, self.corpus)
            matched = sorted(query_terms & claim_terms)
            if not matched:
                continue
            score = 1.5 * len(matched)
            if any(entity_id in claim.subject_ids or entity_id in claim.object_ids for entity_id in plan.target_entity_ids):
                score += 2.0
            if plan.count_query and _claim_is_count_related(claim, self.corpus):
                score += 2.0
            if plan.source_boundary and _claim_is_source_boundary_related(claim):
                score += 3.0
            candidates.extend(
                self._candidates_for_claim(claim.id, score, "claim_lexical", matched)
            )
        return candidates

    def _passage_lexical_candidates(self, plan: RetrievalPlan) -> list[RetrievalCandidate]:
        candidates: list[RetrievalCandidate] = []
        query_terms = set(plan.expanded_terms)
        for result in self.search.search(plan.query, limit=25):
            passage_terms = _tokens(
                " ".join(
                    [
                        result.passage.text,
                        str(result.passage.metadata),
                        result.source_work.title,
                        result.source_work.author,
                        str(result.source_work.metadata),
                    ]
                )
            )
            matched = sorted(query_terms & passage_terms)
            score = 1.0 + result.score + 0.8 * len(matched)
            for assertion in self.corpus.assertions.values():
                if assertion.passage_id != result.passage.id:
                    continue
                candidates.append(
                    RetrievalCandidate(
                        assertion_id=assertion.id,
                        claim_id=assertion.claim_id,
                        passage_id=assertion.passage_id,
                        score=score,
                        route="passage_lexical",
                        matched_terms=tuple(matched),
                    )
                )
        return candidates

    def _assertion_lexical_candidates(self, plan: RetrievalPlan) -> list[RetrievalCandidate]:
        candidates: list[RetrievalCandidate] = []
        query_terms = set(plan.expanded_terms)
        for assertion in self.corpus.assertions.values():
            text = " ".join([assertion.id, assertion.notes, assertion.extraction_method])
            matched = sorted(query_terms & _tokens(text))
            if not matched:
                continue
            candidates.append(
                RetrievalCandidate(
                    assertion_id=assertion.id,
                    claim_id=assertion.claim_id,
                    passage_id=assertion.passage_id,
                    score=0.8 + 0.5 * len(matched),
                    route="assertion_lexical",
                    matched_terms=tuple(matched),
                )
            )
        return candidates

    def _entity_candidates(self, plan: RetrievalPlan) -> list[RetrievalCandidate]:
        candidates: list[RetrievalCandidate] = []
        target_entity_ids = list(plan.target_entity_ids)
        non_event_targets = [
            entity_id for entity_id in target_entity_ids if not _is_event_entity(self.corpus, entity_id)
        ]
        active_targets = non_event_targets or target_entity_ids
        if plan.broad:
            return candidates
        for entity_id in active_targets:
            entity = self.corpus.entities.get(entity_id)
            if entity is None:
                continue
            for claim in self.graph.claims_touching_entity(entity_id):
                matched = sorted(set(plan.expanded_terms) & _claim_terms(claim, self.corpus))
                score = 2.5 + 0.8 * len(matched)
                if entity.entity_type is EntityType.MOTIF:
                    score += 1.0
                candidates.extend(
                    self._candidates_for_claim(claim.id, score, f"entity:{entity_id}", matched)
                )
        return candidates

    def _candidates_for_claim(
        self,
        claim_id: str,
        score: float,
        route: str,
        matched_terms: list[str],
    ) -> list[RetrievalCandidate]:
        candidates: list[RetrievalCandidate] = []
        for record in self.graph.evidence_for_claim(claim_id):
            candidates.append(
                RetrievalCandidate(
                    assertion_id=record.assertion.id,
                    claim_id=claim_id,
                    passage_id=record.assertion.passage_id,
                    score=score,
                    route=route,
                    matched_terms=tuple(matched_terms),
                )
            )
        return candidates


class GraphExpander:
    def __init__(self, corpus: Corpus, graph: ResearchGraph):
        self.corpus = corpus
        self.graph = graph

    def expand(self, plan: RetrievalPlan, candidates: list[RetrievalCandidate]) -> list[RetrievalCandidate]:
        expanded = list(candidates)
        expanded.extend(self._same_predicate_variants(plan, candidates))
        expanded.extend(self._broad_event_variants(plan))
        expanded.extend(self._target_entity_neighborhoods(plan))
        return expanded

    def _same_predicate_variants(
        self,
        plan: RetrievalPlan,
        candidates: list[RetrievalCandidate],
    ) -> list[RetrievalCandidate]:
        if not candidates:
            return []
        expanded: list[RetrievalCandidate] = []
        seen_clusters: set[str] = set()
        for candidate in candidates:
            claim = self.corpus.claims.get(candidate.claim_id)
            if claim is None or _source_scope_for_claim(self.corpus, claim) is not SourceScope.REPORTS:
                continue
            cluster_key = _comparison_cluster_key(self.corpus, claim)
            cluster_id = _cluster_id_from_key(cluster_key)
            if cluster_id in seen_clusters:
                continue
            seen_clusters.add(cluster_id)
            support_backed = [
                clustered_claim
                for clustered_claim in self.corpus.claims.values()
                if _source_scope_for_claim(self.corpus, clustered_claim)
                is SourceScope.REPORTS
                and _comparison_cluster_key(self.corpus, clustered_claim)
                == cluster_key
                and _support_records_for_claim(self.graph, clustered_claim.id)
            ]
            if len({_contrast_signature(item) for item in support_backed}) < 2:
                continue
            if not _should_expand_cluster(plan, claim, support_backed, self.corpus):
                continue
            expanded.extend(
                self._cluster_candidates(
                    cluster_id,
                    support_backed,
                    score=2.2 if plan.intent == "compare" else 1.2,
                )
            )
        return expanded

    def _broad_event_variants(self, plan: RetrievalPlan) -> list[RetrievalCandidate]:
        if plan.intent != "compare":
            return []
        event_targets = [
            entity_id for entity_id in plan.target_entity_ids if _is_event_entity(self.corpus, entity_id)
        ]
        if not event_targets:
            return []
        expanded: list[RetrievalCandidate] = []
        seen_clusters: set[str] = set()
        for event_id in event_targets:
            claims = [
                claim
                for claim in self.corpus.claims.values()
                if event_id in claim.subject_ids
                and _source_scope_for_claim(self.corpus, claim)
                is SourceScope.REPORTS
            ]
            grouped: dict[tuple[object, ...], list[Claim]] = {}
            for claim in claims:
                grouped.setdefault(
                    _comparison_cluster_key(self.corpus, claim),
                    [],
                ).append(claim)
            for cluster_key, grouped_claims in grouped.items():
                support_backed = [
                    claim for claim in grouped_claims if _support_records_for_claim(self.graph, claim.id)
                ]
                if len({_contrast_signature(item) for item in support_backed}) < 2:
                    continue
                cluster_id = _cluster_id_from_key(cluster_key)
                if cluster_id in seen_clusters:
                    continue
                seen_clusters.add(cluster_id)
                expanded.extend(self._cluster_candidates(cluster_id, support_backed, score=2.8))
        return expanded

    def _target_entity_neighborhoods(self, plan: RetrievalPlan) -> list[RetrievalCandidate]:
        expanded: list[RetrievalCandidate] = []
        non_event_targets = [
            entity_id for entity_id in plan.target_entity_ids if not _is_event_entity(self.corpus, entity_id)
        ]
        if not non_event_targets:
            return expanded
        for entity_id in non_event_targets:
            claims = self.graph.claims_touching_entity(entity_id)
            if not claims:
                continue
            cluster_id = f"neighborhood:{entity_id}"
            score = 2.0 if plan.intent == "compare" else 1.5
            expanded.extend(self._cluster_candidates(cluster_id, claims, score=score))
        return expanded

    def _cluster_candidates(
        self,
        cluster_id: str,
        claims: list[Claim],
        score: float,
    ) -> list[RetrievalCandidate]:
        candidates: list[RetrievalCandidate] = []
        for claim in claims:
            for record in self.graph.evidence_for_claim(claim.id):
                candidates.append(
                    RetrievalCandidate(
                        assertion_id=record.assertion.id,
                        claim_id=claim.id,
                        passage_id=record.assertion.passage_id,
                        score=score,
                        route="graph_expansion",
                        matched_terms=(),
                        variant_cluster_id=cluster_id,
                    )
                )
        return candidates


class EvidencePackageBuilder:
    def __init__(self, corpus: Corpus):
        self.corpus = corpus

    def build(self, plan: RetrievalPlan, candidates: list[RetrievalCandidate]) -> EvidencePackage:
        has_context_target = any(
            _is_context_entity(self.corpus, entity_id)
            for entity_id in plan.target_entity_ids
        )
        if plan.ambiguous_metric or (plan.unknown_terms and not has_context_target):
            return EvidencePackage(plan=plan)
        fused = _fuse_candidates(candidates)
        direct_records: list[RetrievalEvidenceRecord] = []
        source_lead_records: list[RetrievalEvidenceRecord] = []
        seen_assertions: set[str] = set()
        for candidate in fused:
            assertion = self.corpus.assertions.get(candidate.assertion_id)
            claim = self.corpus.claims.get(candidate.claim_id)
            if assertion is None or claim is None:
                continue
            passage = self.corpus.passages[assertion.passage_id]
            witness = self.corpus.witnesses[passage.witness_id]
            source_work = self.corpus.source_works[witness.source_work_id]
            record_scope = _source_scope_for(
                claim,
                passage,
                witness,
                source_work,
            )
            allowed_assertion_types = (
                SUPPORT_ASSERTION_TYPES | COUNTER_ASSERTION_TYPES
                if plan.intent == "discovery"
                else SUPPORT_ASSERTION_TYPES
            )
            if (
                plan.intent == "compare"
                and plan.source_scope in {SourceScope.ANALYSIS, SourceScope.BOTH}
                and record_scope is SourceScope.ANALYSIS
            ):
                allowed_assertion_types = (
                    SUPPORT_ASSERTION_TYPES
                    | {AssertionType.DENIES, AssertionType.QUALIFIES}
                )
            if assertion.assertion_type not in allowed_assertion_types:
                continue
            if plan.count_query and not self._claim_matches_count_query(plan, claim):
                continue
            if not self._claim_matches_topic_when_needed(plan, claim):
                continue
            if candidate.assertion_id in seen_assertions:
                continue
            seen_assertions.add(candidate.assertion_id)
            record = _evidence_record(
                assertion,
                evidence_role=(
                    "source_lead"
                    if self._is_source_lead(claim, assertion)
                    else "direct"
                ),
                source_scope=record_scope,
                variant_cluster_id=candidate.variant_cluster_id,
                citation_anchors=passage.anchors,
                analysis_relation_kind=(
                    _analysis_relation_kind(assertion, claim)
                    if record_scope is SourceScope.ANALYSIS
                    else ""
                ),
            )
            if record.evidence_role == "source_lead":
                if plan.source_boundary:
                    source_lead_records.append(record)
                elif (
                    record.source_scope is SourceScope.ANALYSIS
                    and plan.source_scope in {SourceScope.ANALYSIS, SourceScope.BOTH}
                ):
                    source_lead_records.append(record)
                continue
            if plan.source_boundary:
                continue
            direct_records.append(record)

        if plan.intent == "compare" and not plan.source_boundary:
            direct_records, source_lead_records = self._shape_compare_evidence(
                plan,
                direct_records,
                source_lead_records,
                fused,
            )
            if not direct_records and not source_lead_records:
                return EvidencePackage(plan=plan, candidates=fused)
        else:
            direct_records = self._shape_direct_records(plan, direct_records, fused)
            source_lead_records = self._shape_source_lead_records(
                plan,
                source_lead_records,
                fused,
            )
        distinct_signatures_by_cluster = _distinct_signatures_by_cluster(
            self.corpus,
            [*direct_records, *source_lead_records],
        )
        variant_cluster_ids = sorted(distinct_signatures_by_cluster)
        return EvidencePackage(
            plan=plan,
            direct_records=direct_records,
            source_lead_records=source_lead_records,
            variant_cluster_ids=variant_cluster_ids,
            distinct_signatures_by_cluster=distinct_signatures_by_cluster,
            candidates=fused,
        )

    def _shape_compare_evidence(
        self,
        plan: RetrievalPlan,
        direct_records: list[RetrievalEvidenceRecord],
        source_lead_records: list[RetrievalEvidenceRecord],
        fused: list[RetrievalCandidate],
    ) -> tuple[list[RetrievalEvidenceRecord], list[RetrievalEvidenceRecord]]:
        report_records = [
            record
            for record in direct_records
            if record.source_scope is SourceScope.REPORTS
        ]
        analysis_records = [
            record
            for record in [*direct_records, *source_lead_records]
            if record.source_scope is SourceScope.ANALYSIS
        ]
        if plan.source_scope is SourceScope.BOTH:
            report_cap = BOTH_REPORT_CAP
            analysis_cap = BOTH_ANALYSIS_CAP
        elif plan.source_scope is SourceScope.ANALYSIS:
            report_cap = 0
            analysis_cap = ANALYSIS_ONLY_CAP
        else:
            report_cap = REPORTS_ONLY_CAP
            analysis_cap = 0

        report_records = self._compare_records_with_cluster_support(
            report_records,
            fused,
        )
        shaped_reports = self._shape_report_compare_records(
            plan,
            report_records,
            fused,
            report_cap,
        )
        shaped_analysis = self._shape_analysis_records(
            analysis_records,
            fused,
            analysis_cap,
        )
        shaped_direct = [
            *shaped_reports,
            *(
                record
                for record in shaped_analysis
                if record.evidence_role == "direct"
            ),
        ]
        shaped_source_leads = [
            record
            for record in shaped_analysis
            if record.evidence_role == "source_lead"
        ]
        return _sort_records(shaped_direct), _sort_records(shaped_source_leads)

    def _shape_analysis_records(
        self,
        records: list[RetrievalEvidenceRecord],
        fused: list[RetrievalCandidate],
        cap: int,
    ) -> list[RetrievalEvidenceRecord]:
        if cap <= 0:
            return []
        score_by_assertion = {
            candidate.assertion_id: candidate.score
            for candidate in fused
        }
        relation_terms = _analysis_relation_context_terms(self.corpus, records)

        def analysis_score(record: RetrievalEvidenceRecord) -> float:
            claim = self.corpus.claims[record.claim_id]
            return (
                score_by_assertion.get(record.assertion_id, 0.0)
                + _analysis_relation_overlap_bonus(claim, relation_terms)
            )

        by_work: dict[str, list[RetrievalEvidenceRecord]] = {}
        for record in records:
            work_id = _source_work_id_for_assertion(
                self.corpus,
                record.assertion_id,
            )
            by_work.setdefault(work_id, []).append(record)
        for work_records in by_work.values():
            work_records.sort(
                key=lambda record: (
                    -analysis_score(record),
                    record.assertion_id,
                )
            )
        selected = [
            work_records.pop(0)
            for _, work_records in sorted(by_work.items())
            if work_records
        ][:cap]
        remaining = sorted(
            (
                record
                for work_records in by_work.values()
                for record in work_records
            ),
            key=lambda record: (
                -analysis_score(record),
                record.assertion_id,
            ),
        )
        return [
            *selected,
            *remaining[: max(0, cap - len(selected))],
        ]

    def _shape_direct_records(
        self,
        plan: RetrievalPlan,
        records: list[RetrievalEvidenceRecord],
        fused: list[RetrievalCandidate],
    ) -> list[RetrievalEvidenceRecord]:
        if plan.intent != "compare":
            return _sort_records(
                self._shape_records(
                    plan,
                    records,
                    fused,
                    DEFAULT_DIRECT_RECORD_CAP,
                )
            )
        report_records = [
            record for record in records
            if record.source_scope is SourceScope.REPORTS
        ]
        analysis_records = [
            record for record in records
            if record.source_scope is SourceScope.ANALYSIS
        ]
        if plan.source_scope is SourceScope.BOTH:
            report_cap = BOTH_REPORT_CAP
            analysis_cap = BOTH_ANALYSIS_CAP
        elif plan.source_scope is SourceScope.ANALYSIS:
            report_cap = 0
            analysis_cap = ANALYSIS_ONLY_CAP
        else:
            report_cap = REPORTS_ONLY_CAP
            analysis_cap = 0
        if plan.intent == "compare":
            shaped_reports = self._shape_report_compare_records(
                plan,
                report_records,
                fused,
                report_cap,
            )
        else:
            shaped_reports = self._shape_records(
                plan,
                report_records,
                fused,
                report_cap,
            )
        shaped_analysis = self._shape_records(
            plan,
            analysis_records,
            fused,
            analysis_cap,
        )
        return _sort_records([*shaped_reports, *shaped_analysis])

    def _shape_report_compare_records(
        self,
        plan: RetrievalPlan,
        records: list[RetrievalEvidenceRecord],
        fused: list[RetrievalCandidate],
        cap: int,
    ) -> list[RetrievalEvidenceRecord]:
        if cap <= 0:
            return []
        candidate_by_assertion = {
            candidate.assertion_id: candidate
            for candidate in fused
        }
        grouped: dict[str, list[RetrievalEvidenceRecord]] = {}
        for record in records:
            if record.variant_cluster_id:
                grouped.setdefault(record.variant_cluster_id, []).append(record)
        cluster_orders = []
        for cluster_id, cluster_records in grouped.items():
            ordered = self._representative_order(
                plan,
                cluster_records,
                candidate_by_assertion,
            )
            distinct = []
            seen_signatures: set[tuple[object, ...]] = set()
            for record in ordered:
                signature = _contrast_signature(self.corpus.claims[record.claim_id])
                if signature in seen_signatures:
                    continue
                seen_signatures.add(signature)
                distinct.append(record)
            if len(distinct) < 2:
                continue
            cluster_orders.append(
                (
                    self._record_quality(
                        plan,
                        distinct[0],
                        candidate_by_assertion,
                    ),
                    cluster_id,
                    distinct,
                    ordered,
                )
            )
        selected: list[RetrievalEvidenceRecord] = []
        remaining_object_distinct: list[RetrievalEvidenceRecord] = []
        remaining_qualifier_distinct: list[RetrievalEvidenceRecord] = []
        corroborating: list[RetrievalEvidenceRecord] = []
        ordered_clusters = sorted(
            cluster_orders,
            key=lambda item: (-item[0], item[1]),
        )
        cluster_limit = max(1, cap // 3)
        for _, _, distinct, ordered in ordered_clusters[:cluster_limit]:
            if len(selected) + 2 > cap:
                continue
            selected.extend(distinct[:2])
            selected_object_signatures = {
                tuple(sorted(self.corpus.claims[record.claim_id].object_ids))
                for record in distinct[:2]
            }
            for record in distinct[2:]:
                object_signature = tuple(
                    sorted(self.corpus.claims[record.claim_id].object_ids)
                )
                if object_signature in selected_object_signatures:
                    remaining_qualifier_distinct.append(record)
                else:
                    remaining_object_distinct.append(record)
                    selected_object_signatures.add(object_signature)
            distinct_ids = {record.assertion_id for record in distinct}
            corroborating.extend(
                record for record in ordered
                if record.assertion_id not in distinct_ids
            )
        remaining_object_distinct = sorted(
            remaining_object_distinct,
            key=lambda record: self._record_quality_key(
                plan,
                record,
                candidate_by_assertion,
            ),
        )
        remaining_qualifier_distinct = sorted(
            remaining_qualifier_distinct,
            key=lambda record: self._record_quality_key(
                plan,
                record,
                candidate_by_assertion,
            ),
        )
        corroborating = sorted(
            corroborating,
            key=lambda record: self._record_quality_key(
                plan,
                record,
                candidate_by_assertion,
            ),
        )
        remaining_slots = max(0, cap - len(selected))
        selected.extend(remaining_object_distinct[:remaining_slots])
        remaining_slots = max(0, cap - len(selected))
        selected.extend(remaining_qualifier_distinct[:remaining_slots])
        remaining_slots = max(0, cap - len(selected))
        selected.extend(corroborating[:remaining_slots])
        return selected

    def _shape_source_lead_records(
        self,
        plan: RetrievalPlan,
        records: list[RetrievalEvidenceRecord],
        fused: list[RetrievalCandidate],
    ) -> list[RetrievalEvidenceRecord]:
        cap = _source_lead_record_cap(plan)
        if len(records) <= cap:
            return _sort_records(records)
        return _sort_records(self._shape_records(plan, records, fused, cap))

    def _shape_records(
        self,
        plan: RetrievalPlan,
        records: list[RetrievalEvidenceRecord],
        fused: list[RetrievalCandidate],
        cap: int,
    ) -> list[RetrievalEvidenceRecord]:
        if cap <= 0:
            return []
        candidate_by_assertion = {candidate.assertion_id: candidate for candidate in fused}
        grouped: dict[str, list[RetrievalEvidenceRecord]] = {}
        for record in records:
            candidate = candidate_by_assertion.get(record.assertion_id)
            cluster_id = candidate.variant_cluster_id if candidate and candidate.variant_cluster_id else f"record:{record.assertion_id}"
            grouped.setdefault(cluster_id, []).append(record)
        ordered_groups = {
            cluster_id: self._representative_order(plan, group_records, candidate_by_assertion)
            for cluster_id, group_records in grouped.items()
        }
        slots: list[tuple[float, int, str, str, RetrievalEvidenceRecord]] = []
        for cluster_id, group_records in ordered_groups.items():
            signature_count = len(
                {
                    _contrast_signature(self.corpus.claims[record.claim_id])
                    for record in group_records
                }
            )
            for representative_index, record in enumerate(group_records):
                quality = (
                    self._record_quality(plan, record, candidate_by_assertion)
                    + _compare_variant_representative_bonus(
                        plan,
                        cluster_id,
                        representative_index,
                        signature_count,
                    )
                    - _cluster_repeat_penalty(representative_index)
                )
                slots.append((-quality, representative_index, cluster_id, record.assertion_id, record))
        return [record for *_, record in sorted(slots)[:cap]]

    def _representative_order(
        self,
        plan: RetrievalPlan,
        records: list[RetrievalEvidenceRecord],
        candidate_by_assertion: dict[str, RetrievalCandidate],
    ) -> list[RetrievalEvidenceRecord]:
        grouped: dict[
            tuple[object, ...],
            list[RetrievalEvidenceRecord],
        ] = {}
        for record in records:
            grouped.setdefault(
                _contrast_signature(self.corpus.claims[record.claim_id]),
                [],
            ).append(record)
        representatives = []
        corroborating = []
        for signature_records in grouped.values():
            ordered_signature_records = sorted(
                signature_records,
                key=lambda record: (
                    -_review_status_bonus(record.review_status),
                    -record.confidence,
                    *self._record_quality_key(
                        plan,
                        record,
                        candidate_by_assertion,
                    ),
                ),
            )
            representatives.append(ordered_signature_records[0])
            corroborating.extend(ordered_signature_records[1:])
        representatives.sort(
            key=lambda record: self._record_quality_key(
                plan,
                record,
                candidate_by_assertion,
            )
        )
        corroborating.sort(
            key=lambda record: self._record_quality_key(
                plan,
                record,
                candidate_by_assertion,
            )
        )
        return [*representatives, *corroborating]

    def _record_quality_key(
        self,
        plan: RetrievalPlan,
        record: RetrievalEvidenceRecord,
        candidate_by_assertion: dict[str, RetrievalCandidate],
    ) -> tuple[float, str]:
        return (-self._record_quality(plan, record, candidate_by_assertion), record.assertion_id)

    def _record_quality(
        self,
        plan: RetrievalPlan,
        record: RetrievalEvidenceRecord,
        candidate_by_assertion: dict[str, RetrievalCandidate],
    ) -> float:
        candidate = candidate_by_assertion.get(record.assertion_id)
        score = candidate.score if candidate else 0.0
        support_bonus = 0.5 if record.assertion_type in SUPPORT_ASSERTION_TYPES else 0.0
        review_bonus = _review_status_bonus(record.review_status)
        claim = self.corpus.claims[record.claim_id]
        return score + record.confidence + support_bonus + review_bonus + _topicality_bonus(plan, claim, self.corpus)

    def _claim_matches_count_query(self, plan: RetrievalPlan, claim: Claim) -> bool:
        if _has_non_muslim_phrase(plan.query) and claim.qualifiers.get("side") == "muslim":
            return False
        if not _claim_is_count_related(claim, self.corpus):
            return False
        topic_terms = _count_topic_terms(plan, self.corpus)
        if not topic_terms:
            return False
        claim_terms = _claim_terms(claim, self.corpus)
        force_count_terms = {"army", "force", "participant", "troop", "warrior"}
        if topic_terms & force_count_terms and claim.predicate != "reports_participant_count":
            return False
        if "muslim" in topic_terms and not _has_non_muslim_phrase(plan.query):
            if topic_terms & OPPOSING_SIDE_TERMS:
                return claim.qualifiers.get("side") in {"muslim", "opposing_force"}
            return claim.qualifiers.get("side") == "muslim"
        if topic_terms & OPPOSING_SIDE_TERMS:
            return claim.qualifiers.get("side") == "opposing_force"
        if "participant" in topic_terms and claim.predicate == "reports_participant_count":
            return True
        return bool(topic_terms & claim_terms)

    def _claim_matches_topic_when_needed(self, plan: RetrievalPlan, claim: Claim) -> bool:
        if plan.source_boundary:
            return True
        if (
            plan.intent == "compare"
            and plan.broad
            and plan.source_scope in {SourceScope.ANALYSIS, SourceScope.BOTH}
            and _source_scope_for_claim(self.corpus, claim) is SourceScope.ANALYSIS
        ):
            return True
        event_targets = {
            entity_id for entity_id in plan.target_entity_ids if _is_event_entity(self.corpus, entity_id)
        }
        core_event_targets = {
            entity_id
            for entity_id in plan.target_entity_ids
            if _is_core_event_entity(self.corpus, entity_id)
        }
        context_targets = core_event_targets or {
            entity_id
            for entity_id in plan.target_entity_ids
            if _is_context_entity(self.corpus, entity_id)
        }
        non_event_targets = [
            entity_id for entity_id in plan.target_entity_ids if entity_id not in event_targets
        ]
        topic_targets = [
            entity_id
            for entity_id in plan.target_entity_ids
            if entity_id not in context_targets
            and _is_topic_entity(self.corpus, entity_id)
        ]
        topic_terms = set(plan.expanded_terms) - _entity_terms_for_ids(self.corpus, context_targets)
        topic_terms -= DIRECT_EVIDENCE_TOKENS | RELATIONSHIP_TOKENS | COUNT_TOKENS
        claim_terms = _claim_terms(claim, self.corpus)
        if context_targets and not _claim_touches_any(claim, context_targets):
            if not (_is_secondary_contextual_analysis(claim) and topic_terms & claim_terms):
                return False
        if topic_targets:
            if not _claim_touches_any(claim, topic_targets) and not (topic_terms & claim_terms):
                return False
        if plan.intent == "compare" or plan.broad:
            return True
        if non_event_targets:
            specific_terms = set(plan.expanded_terms) - _entity_terms_for_ids(self.corpus, context_targets)
            specific_terms -= DIRECT_EVIDENCE_TOKENS | RELATIONSHIP_TOKENS | COUNT_TOKENS
            return any(
                entity_id in claim.subject_ids or entity_id in claim.object_ids
                for entity_id in non_event_targets
            ) or bool(specific_terms & _claim_terms(claim, self.corpus))
        specific_terms = set(plan.expanded_terms) - _entity_terms_for_ids(self.corpus, context_targets)
        specific_terms -= DIRECT_EVIDENCE_TOKENS | RELATIONSHIP_TOKENS | COUNT_TOKENS
        if not specific_terms:
            return False
        return bool(specific_terms & _claim_terms(claim, self.corpus))

    def _is_source_lead(self, claim: Claim, assertion: Assertion) -> bool:
        passage = self.corpus.passages[assertion.passage_id]
        witness = self.corpus.witnesses[passage.witness_id]
        source_work = self.corpus.source_works[witness.source_work_id]
        predicate = claim.predicate.lower()
        material_type = str(claim.qualifiers.get("material_type", "")).lower()
        return (
            source_work.family is SourceFamily.DATASET
            or any(
                fragment in predicate
                for fragment in SOURCE_LEAD_PREDICATE_FRAGMENTS
            )
            or material_type in SOURCE_LEAD_MATERIAL_TYPES
            or _metadata_marks_not_independent(
                claim.qualifiers,
                passage.metadata,
                witness.metadata,
                source_work.metadata,
            )
        )

    def _compare_records_with_cluster_support(
        self,
        records: list[RetrievalEvidenceRecord],
        fused: list[RetrievalCandidate],
    ) -> list[RetrievalEvidenceRecord]:
        assertion_to_clusters: dict[str, set[str]] = {}
        for candidate in fused:
            if candidate.variant_cluster_id:
                assertion_to_clusters.setdefault(candidate.assertion_id, set()).add(candidate.variant_cluster_id)
        cluster_to_signatures: dict[str, set[tuple[object, ...]]] = {}
        for record in records:
            for cluster_id in assertion_to_clusters.get(record.assertion_id, set()):
                if not cluster_id.startswith("variant:"):
                    continue
                cluster_to_signatures.setdefault(cluster_id, set()).add(
                    _contrast_signature(self.corpus.claims[record.claim_id])
                )
        usable_clusters = {
            cluster_id
            for cluster_id, signatures in cluster_to_signatures.items()
            if len(signatures) >= 2
        }
        if not usable_clusters:
            return []
        return [
            record
            for record in records
            if assertion_to_clusters.get(record.assertion_id, set()) & usable_clusters
        ]


class RetrievalOrchestrator:
    def __init__(
        self,
        corpus: Corpus,
        search: SearchEngine,
        graph: ResearchGraph,
        lexical_index: FieldedLexicalIndex | None = None,
        use_legacy_lexical_fallback: bool = True,
        vector_retriever: VectorRetriever | None = None,
        learned_sparse_retriever: LearnedSparseRetriever | None = None,
    ):
        self.corpus = corpus
        self.search = search
        self.graph = graph
        self.planner = QueryPlanner(corpus)
        self.lexical_index = lexical_index or FieldedLexicalIndex.from_corpus(corpus)
        self.hybrid_retriever = HybridRetriever(
            corpus,
            graph,
            search,
            lexical_index=self.lexical_index,
            use_legacy_lexical_fallback=use_legacy_lexical_fallback,
        )
        self.graph_expander = GraphExpander(corpus, graph)
        self.package_builder = EvidencePackageBuilder(corpus)
        self.vector_retriever = vector_retriever or NullVectorRetriever()
        self.learned_sparse_retriever = learned_sparse_retriever or NullLearnedSparseRetriever()

    @classmethod
    def from_corpus(
        cls,
        corpus: Corpus,
        *,
        vector_mode: str | None = None,
        embedding_provider: EmbeddingProvider | None = None,
        embedding_model: str | None = None,
    ) -> "RetrievalOrchestrator":
        return cls(
            corpus=corpus,
            search=SearchEngine(corpus),
            graph=ResearchGraph(corpus),
            vector_retriever=vector_retriever_from_corpus(
                corpus,
                vector_mode=vector_mode,
                embedding_provider=embedding_provider,
                embedding_model=embedding_model,
            ),
        )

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
        candidates = [
            candidate
            for candidate in candidates
            if _candidate_matches_scope(self.corpus, candidate, plan.source_scope)
        ]
        expanded = [
            candidate
            for candidate in self.graph_expander.expand(plan, candidates)
            if _candidate_matches_scope(self.corpus, candidate, plan.source_scope)
        ]
        return self.package_builder.build(plan, expanded)


def vector_retriever_from_corpus(
    corpus: Corpus,
    *,
    vector_mode: str | None = None,
    embedding_provider: EmbeddingProvider | None = None,
    embedding_model: str | None = None,
) -> VectorRetriever:
    mode = resolved_vector_mode(vector_mode)
    if mode == "none":
        return NullVectorRetriever()
    if mode == "tfidf":
        return TfidfVectorRetriever.from_corpus(corpus)
    if mode == "embedding":
        provider = embedding_provider or _sentence_transformers_provider(embedding_model)
        return EmbeddingVectorRetriever.from_corpus(corpus, provider)
    raise VectorRetrievalConfigurationError(
        f"unsupported vector mode '{mode}'; expected one of: none, tfidf, embedding"
    )


def resolved_vector_mode(vector_mode: str | None = None) -> str:
    raw_mode = vector_mode
    if raw_mode is None:
        raw_mode = os.environ.get("IHDE_VECTOR_MODE", "tfidf")
    mode = raw_mode.strip().lower()
    if not mode:
        mode = "tfidf"
    if mode not in {"none", "tfidf", "embedding"}:
        raise VectorRetrievalConfigurationError(
            f"unsupported vector mode '{raw_mode}'; expected one of: none, tfidf, embedding"
        )
    return mode


def _sentence_transformers_provider(embedding_model: str | None) -> EmbeddingProvider:
    model_name = embedding_model
    if model_name is None:
        model_name = os.environ.get("IHDE_EMBEDDING_MODEL", "")
    if not model_name.strip():
        raise VectorRetrievalConfigurationError(
            "IHDE_EMBEDDING_MODEL is required when IHDE_VECTOR_MODE=embedding"
        )
    return SentenceTransformersEmbeddingProvider(model_name)


def _metadata_marks_not_independent(
    *metadata_values: dict[str, object],
) -> bool:
    for metadata in metadata_values:
        if metadata.get("not_independent_confirmation") is True:
            return True
        if any(
            NOT_INDEPENDENT_MARKER in str(value).lower()
            for value in metadata.values()
        ):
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
    qualifier_text = str(claim.qualifiers).lower()
    if any(
        marker in qualifier_text
        for marker in ("modern_analysis", "methodological", "historiographical")
    ):
        return SourceScope.ANALYSIS
    return SourceScope.REPORTS


def _source_scope_for_claim(corpus: Corpus, claim: Claim) -> SourceScope:
    for assertion in corpus.assertions.values():
        if assertion.claim_id != claim.id:
            continue
        passage = corpus.passages.get(assertion.passage_id)
        if passage is None:
            continue
        witness = corpus.witnesses.get(passage.witness_id)
        if witness is None:
            continue
        source_work = corpus.source_works.get(witness.source_work_id)
        if source_work is None:
            continue
        return _source_scope_for(claim, passage, witness, source_work)
    return SourceScope.REPORTS


def _source_work_id_for_assertion(corpus: Corpus, assertion_id: str) -> str:
    assertion = corpus.assertions[assertion_id]
    passage = corpus.passages[assertion.passage_id]
    witness = corpus.witnesses[passage.witness_id]
    return witness.source_work_id


def _analysis_relation_kind(assertion: Assertion, claim: Claim) -> str:
    if assertion.assertion_type is AssertionType.DENIES:
        return "deny"
    if assertion.assertion_type is AssertionType.QUALIFIES:
        return "qualify"
    relation_kind = ANALYTICAL_RELATION_KINDS.get(claim.predicate, "")
    if relation_kind and (claim.subject_ids or claim.object_ids):
        return relation_kind
    return ""


def _analysis_relation_context_terms(
    corpus: Corpus,
    records: Iterable[RetrievalEvidenceRecord],
) -> set[str]:
    terms: set[str] = set()
    for record in records:
        if not record.analysis_relation_kind:
            continue
        claim = corpus.claims.get(record.claim_id)
        if claim is None:
            continue
        terms.update(_analysis_relation_terms(claim))
    return terms


def _analysis_relation_terms(claim: Claim) -> set[str]:
    return _tokens(
        " ".join(
            [
                claim.text,
                claim.predicate,
                *claim.subject_ids,
                *claim.object_ids,
            ]
        )
    )


def _analysis_relation_overlap_bonus(
    claim: Claim,
    relation_terms: set[str],
) -> float:
    if not relation_terms:
        return 0.0
    overlap_count = len(relation_terms & _analysis_relation_terms(claim))
    return min(0.3, 0.05 * overlap_count)


def _candidate_matches_scope(
    corpus: Corpus,
    candidate: RetrievalCandidate,
    source_scope: SourceScope | None,
) -> bool:
    if source_scope in {None, SourceScope.BOTH}:
        return True
    assertion = corpus.assertions.get(candidate.assertion_id)
    if assertion is None:
        return False
    claim = corpus.claims.get(assertion.claim_id)
    passage = corpus.passages.get(assertion.passage_id)
    if claim is None or passage is None:
        return False
    witness = corpus.witnesses.get(passage.witness_id)
    if witness is None:
        return False
    source_work = corpus.source_works.get(witness.source_work_id)
    if source_work is None:
        return False
    return _source_scope_for(claim, passage, witness, source_work) is source_scope


def _intent_for_terms(terms: list[str]) -> str:
    term_set = set(terms)
    if term_set & DISCOVERY_TOKENS:
        return "discovery"
    if term_set & COMPARE_TOKENS:
        return "compare"
    return "answer"


def _explicit_scope_from_query(query: str) -> SourceScope | None:
    lowered = " ".join(query.lower().split())
    if any(phrase in lowered for phrase in BOTH_SCOPE_PHRASES):
        return SourceScope.BOTH
    if any(phrase in lowered for phrase in REPORT_SCOPE_PHRASES):
        return SourceScope.REPORTS
    if any(phrase in lowered for phrase in ANALYSIS_SCOPE_PHRASES):
        return SourceScope.ANALYSIS
    return None


def _query_without_scope_phrases(query: str) -> str:
    cleaned = query
    phrases = sorted(
        {
            *REPORT_SCOPE_PHRASES,
            *ANALYSIS_SCOPE_PHRASES,
            *BOTH_SCOPE_PHRASES,
        },
        key=len,
        reverse=True,
    )
    for phrase in phrases:
        cleaned = re.sub(
            re.escape(phrase),
            " ",
            cleaned,
            flags=re.IGNORECASE,
        )
    return " ".join(cleaned.split())


def _should_refuse_before_retrieval(plan: RetrievalPlan, corpus: Corpus) -> bool:
    has_context_target = any(
        _is_context_entity(corpus, entity_id)
        for entity_id in plan.target_entity_ids
    )
    return plan.ambiguous_metric or (bool(plan.unknown_terms) and not has_context_target)


def _is_count_query(query: str, terms: set[str]) -> bool:
    return bool(terms & COUNT_TOKENS) or _has_token_phrase(query, ["how", "many"])


def _count_topic_terms(plan: RetrievalPlan, corpus: Corpus) -> set[str]:
    terms = set(plan.expanded_terms) - COUNT_TOKENS - COMPARE_TOKENS - DIRECT_EVIDENCE_TOKENS
    event_targets = {
        entity_id for entity_id in plan.target_entity_ids if _is_event_entity(corpus, entity_id)
    }
    terms -= _entity_terms_for_ids(corpus, event_targets)
    terms -= {"report", "reported", "source", "sources"}
    if _has_non_muslim_phrase(plan.query):
        terms |= OPPOSING_SIDE_TERMS
        terms.discard("muslim")
    return terms


def _topicality_bonus(plan: RetrievalPlan, claim: Claim, corpus: Corpus) -> float:
    event_targets = {
        entity_id for entity_id in plan.target_entity_ids if _is_event_entity(corpus, entity_id)
    }
    topic_terms = set(plan.expanded_terms) - _entity_terms_for_ids(corpus, event_targets)
    topic_terms -= DIRECT_EVIDENCE_TOKENS | RELATIONSHIP_TOKENS | COUNT_TOKENS | COMPARE_TOKENS
    topic_terms -= SHAPING_TOPIC_STOPWORDS
    if not topic_terms:
        return 0.0
    matches = topic_terms & _claim_surface_terms(claim)
    return min(9.0, 3.0 * len(matches))


def _claim_surface_terms(claim: Claim) -> set[str]:
    values = [
        claim.id,
        claim.text,
        claim.predicate,
        str(claim.qualifiers),
        *claim.object_ids,
    ]
    return _tokens(" ".join(values))


def _entity_terms_for_ids(corpus: Corpus, entity_ids: Iterable[str]) -> set[str]:
    terms: set[str] = set()
    for entity_id in entity_ids:
        entity = corpus.entities.get(entity_id)
        if entity is None:
            continue
        terms.update(_tokens(" ".join([entity.id, entity.label, *entity.aliases])))
    return terms


def _token_list(text: str) -> list[str]:
    terms: list[str] = []
    for token in TOKEN_RE.findall(text.replace("_", " ").replace("-", " ")):
        lowered = token.lower().strip("'")
        if not lowered:
            continue
        normalized = _normalize_token(lowered)
        if normalized in STOPWORDS:
            continue
        terms.append(normalized)
    return terms


def _fake_embedding_terms(text: str) -> list[str]:
    terms: list[str] = []
    for term in _token_list(text):
        terms.append(term)
        terms.extend(sorted(SYNONYMS.get(term, set())))
    return terms


def _tokens(text: str) -> set[str]:
    return set(_token_list(text))


def _expand_terms(terms: Iterable[str], query: str) -> set[str]:
    expanded = set(terms)
    if _has_non_muslim_phrase(query):
        expanded.add("nonmuslim")
        expanded.update(OPPOSING_SIDE_TERMS)
    for term in list(expanded):
        expanded.update(SYNONYMS.get(term, set()))
    return {_normalize_token(term) for term in expanded if term not in STOPWORDS}


def _normalize_token(token: str) -> str:
    lowered = token.lower()
    if lowered == "angels":
        return "angel"
    if lowered == "angelic":
        return "angel"
    if lowered == "captives":
        return "captive"
    if lowered == "prisoners":
        return "prisoner"
    if lowered == "spoils":
        return "spoil"
    if len(lowered) > 4 and lowered.endswith("ies"):
        return f"{lowered[:-3]}y"
    if len(lowered) > 3 and lowered.endswith("s"):
        return lowered[:-1]
    return lowered


def _has_token_phrase(text: str, phrase: list[str]) -> bool:
    tokens = [_normalize_token(token.lower()) for token in TOKEN_RE.findall(text)]
    phrase_length = len(phrase)
    return any(
        tokens[index : index + phrase_length] == phrase
        for index in range(len(tokens) - phrase_length + 1)
    )


def _has_non_muslim_phrase(query: str) -> bool:
    normalized = query.lower().replace("-", " ")
    return "non muslim" in normalized or "nonmuslim" in normalized


def _embedding_query_text(plan: RetrievalPlan) -> str:
    return " ".join([plan.query, *plan.expanded_terms])


def _coerce_embedding_vector(embedding: Iterable[object]) -> list[float]:
    try:
        values = [float(value) for value in embedding]
    except TypeError as exc:
        raise VectorRetrievalConfigurationError(
            "embedding provider returned a non-iterable vector"
        ) from exc
    except ValueError as exc:
        raise VectorRetrievalConfigurationError(
            "embedding provider returned a vector with non-numeric values"
        ) from exc
    if not values:
        raise VectorRetrievalConfigurationError("embedding provider returned an empty vector")
    if any(math.isnan(value) or math.isinf(value) for value in values):
        raise VectorRetrievalConfigurationError(
            "embedding provider returned a vector with non-finite values"
        )
    return values


def _normalized_dense_vector(vector: Iterable[float]) -> list[float]:
    values = [float(value) for value in vector]
    norm = math.sqrt(sum(value * value for value in values))
    if norm <= 0.0:
        return [0.0 for _ in values]
    return [value / norm for value in values]


def _dense_cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    return sum(left_value * right_value for left_value, right_value in zip(left, right))


def _claim_terms(claim: Claim, corpus: Corpus) -> set[str]:
    return _tokens(_claim_index_text(claim, corpus))


def _assertion_index_fields(assertion: Assertion, corpus: Corpus) -> dict[str, str] | None:
    claim = corpus.claims.get(assertion.claim_id)
    passage = corpus.passages.get(assertion.passage_id)
    if claim is None or passage is None:
        return None
    witness = corpus.witnesses.get(passage.witness_id)
    if witness is None:
        return None
    source_work = corpus.source_works.get(witness.source_work_id)
    if source_work is None:
        return None
    return {
        "claim": _claim_index_text(claim, corpus),
        "passage": " ".join(
            [
                passage.id,
                passage.text,
                passage.normalized_text,
                str(passage.anchors),
                str(passage.metadata),
            ]
        ),
        "assertion": " ".join(
            [
                assertion.id,
                assertion.extraction_method,
                assertion.notes,
                assertion.assertion_type.value,
                assertion.review_status.value,
            ]
        ),
        "source": " ".join(
            [
                source_work.id,
                source_work.title,
                source_work.author,
                source_work.author_date,
                source_work.genre,
                source_work.family.value,
                str(source_work.metadata),
                witness.id,
                witness.label,
                str(witness.metadata),
            ]
        ),
    }


def _claim_index_text(claim: Claim, corpus: Corpus) -> str:
    values = [
        claim.id,
        claim.text,
        claim.predicate,
        str(claim.qualifiers),
        *claim.subject_ids,
        *claim.object_ids,
    ]
    for entity_id in [*claim.subject_ids, *claim.object_ids]:
        entity = corpus.entities.get(entity_id)
        if entity is None:
            continue
        values.extend([entity.label, *entity.aliases, str(entity.metadata)])
    return " ".join(values)


def _claim_is_count_related(claim: Claim, corpus: Corpus) -> bool:
    if "count" in _tokens(claim.predicate):
        return True
    if any(object_id.startswith("count:") for object_id in claim.object_ids):
        return True
    return any(
        corpus.entities.get(object_id)
        and corpus.entities[object_id].entity_type is EntityType.COUNT
        for object_id in claim.object_ids
    )


def _claim_is_source_boundary_related(claim: Claim) -> bool:
    text = " ".join(
        [
            claim.id,
            claim.text,
            claim.predicate,
            str(claim.subject_ids),
            str(claim.object_ids),
            str(claim.qualifiers),
        ]
    ).lower()
    return bool(_tokens(text) & SOURCE_BOUNDARY_TOKENS) or "source_boundary" in text


def _is_event_entity(corpus: Corpus, entity_id: str) -> bool:
    entity = corpus.entities.get(entity_id)
    return entity is not None and entity.entity_type is EntityType.EVENT


def _is_core_event_entity(corpus: Corpus, entity_id: str) -> bool:
    entity = corpus.entities.get(entity_id)
    return entity is not None and entity.entity_type is EntityType.EVENT and entity.id.startswith("event:")


def _is_context_entity(corpus: Corpus, entity_id: str) -> bool:
    entity = corpus.entities.get(entity_id)
    return entity is not None and entity.entity_type in {EntityType.EVENT, EntityType.PLACE}


def _is_topic_entity(corpus: Corpus, entity_id: str) -> bool:
    entity = corpus.entities.get(entity_id)
    if entity is None:
        return False
    if entity.entity_type is EntityType.EVENT:
        return not entity.id.startswith("event:")
    return entity.entity_type not in {EntityType.PLACE, EntityType.WORK}


def _claim_touches_any(claim: Claim, entity_ids: Iterable[str]) -> bool:
    entity_id_set = set(entity_ids)
    return bool(entity_id_set & set(claim.subject_ids)) or bool(entity_id_set & set(claim.object_ids))


def _is_secondary_contextual_analysis(claim: Claim) -> bool:
    text = " ".join([claim.predicate, str(claim.qualifiers)]).lower()
    return "modern_academic_secondary_analysis_only" in text or "contextual_" in text


def _normalized_signature_value(value: object) -> object:
    if isinstance(value, dict):
        return tuple(
            sorted(
                (
                    str(key),
                    _normalized_signature_value(item),
                )
                for key, item in value.items()
            )
        )
    if isinstance(value, (list, tuple, set)):
        return tuple(
            sorted(
                (
                    _normalized_signature_value(item)
                    for item in value
                ),
                key=repr,
            )
        )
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
            if not entity_id.startswith(
                ("work:", "source:", "witness:", "passage:", "verse:")
            )
        )
    )


def _normalized_comparison_predicate(
    claim: Claim,
) -> tuple[str, dict[str, str]]:
    return COMPARISON_PREDICATE_ALIASES.get(
        claim.predicate,
        (claim.predicate, {}),
    )


def _comparison_cluster_key(
    corpus: Corpus,
    claim: Claim,
) -> tuple[object, ...]:
    predicate, inferred_dimensions = _normalized_comparison_predicate(claim)
    dimensions = COMPARISON_DIMENSIONS_BY_PREDICATE.get(predicate, ())
    return (
        _comparison_subject_ids(corpus, claim),
        predicate,
        tuple(
            sorted(
                (
                    key,
                    _normalized_signature_value(
                        claim.qualifiers.get(
                            key,
                            inferred_dimensions.get(key, ""),
                        )
                    ),
                )
                for key in dimensions
            )
        ),
    )


def _cluster_id_from_key(key: tuple[object, ...]) -> str:
    subject_ids, predicate, dimensions = key
    subject_part = "+".join(str(item) for item in subject_ids)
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
        if any(
            fragment in normalized_key
            for fragment in EXCLUDED_SIGNATURE_KEY_FRAGMENTS
        ):
            continue
        qualifiers.append(
            (
                normalized_key,
                _normalized_signature_value(value),
            )
        )
    return (
        tuple(sorted(claim.object_ids)),
        tuple(sorted(qualifiers)),
    )


def _support_records_for_claim(graph: ResearchGraph, claim_id: str):
    return [
        record
        for record in graph.evidence_for_claim(claim_id)
        if record.assertion.assertion_type in SUPPORT_ASSERTION_TYPES
    ]


def _should_expand_cluster(
    plan: RetrievalPlan,
    seed_claim: Claim,
    clustered_claims: list[Claim],
    corpus: Corpus,
) -> bool:
    if plan.intent == "compare":
        return True
    if plan.count_query:
        return True
    if "variant" in seed_claim.qualifiers or seed_claim.qualifiers.get("side"):
        return True
    core_event_targets = {
        entity_id for entity_id in plan.target_entity_ids if _is_core_event_entity(corpus, entity_id)
    }
    topic_terms = set(plan.expanded_terms) - _entity_terms_for_ids(corpus, core_event_targets)
    topic_terms -= DIRECT_EVIDENCE_TOKENS | RELATIONSHIP_TOKENS | COUNT_TOKENS
    cluster_terms = set().union(*(_claim_terms(claim, corpus) for claim in clustered_claims))
    if topic_terms & cluster_terms:
        return True
    return any("variant" in str(claim.qualifiers).lower() for claim in clustered_claims)


def _fuse_candidates(candidates: list[RetrievalCandidate]) -> list[RetrievalCandidate]:
    aggregate: dict[str, dict[str, object]] = {}
    for candidate in candidates:
        bucket = aggregate.setdefault(
            candidate.assertion_id,
            {
                "candidate": candidate,
                "score": 0.0,
                "routes": set(),
                "matched_terms": set(),
                "clusters": set(),
            },
        )
        bucket["score"] = float(bucket["score"]) + candidate.score + _route_bonus(candidate.route)
        bucket["routes"].add(candidate.route)
        bucket["matched_terms"].update(candidate.matched_terms)
        if candidate.variant_cluster_id:
            bucket["clusters"].add(candidate.variant_cluster_id)
    fused: list[RetrievalCandidate] = []
    for bucket in aggregate.values():
        candidate = bucket["candidate"]
        clusters = sorted(bucket["clusters"])
        variant_clusters = [cluster for cluster in clusters if cluster.startswith("variant:")]
        chosen_cluster = variant_clusters[0] if variant_clusters else (clusters[0] if clusters else "")
        fused.append(
            RetrievalCandidate(
                assertion_id=candidate.assertion_id,
                claim_id=candidate.claim_id,
                passage_id=candidate.passage_id,
                score=float(bucket["score"]) + 0.25 * len(bucket["routes"]),
                route="+".join(sorted(bucket["routes"])),
                matched_terms=tuple(sorted(bucket["matched_terms"])),
                variant_cluster_id=chosen_cluster,
            )
        )
    return sorted(fused, key=lambda item: (-item.score, item.assertion_id))


def _route_bonus(route: str) -> float:
    if route.startswith("entity:"):
        return 0.4
    if route == "graph_expansion":
        return 0.3
    if route == "indexed_lexical":
        return 0.25
    if route == "claim_lexical":
        return 0.2
    if route == "vector_tfidf":
        return 0.1
    if route == "vector_embedding":
        return 0.1
    return 0.0


def _evidence_record(
    assertion: Assertion,
    evidence_role: str,
    source_scope: SourceScope = SourceScope.REPORTS,
    variant_cluster_id: str = "",
    citation_anchors: dict[str, str] | None = None,
    analysis_relation_kind: str = "",
) -> RetrievalEvidenceRecord:
    return RetrievalEvidenceRecord(
        assertion_id=assertion.id,
        claim_id=assertion.claim_id,
        passage_id=assertion.passage_id,
        assertion_type=assertion.assertion_type,
        confidence=assertion.confidence,
        review_status=assertion.review_status,
        evidence_role=evidence_role,
        source_scope=source_scope,
        variant_cluster_id=variant_cluster_id,
        citation_anchors=dict(citation_anchors or {}),
        analysis_relation_kind=analysis_relation_kind,
    )


def _sort_records(records: list[RetrievalEvidenceRecord]) -> list[RetrievalEvidenceRecord]:
    return sorted(records, key=lambda record: record.assertion_id)


def _direct_record_cap(plan: RetrievalPlan) -> int:
    if plan.source_boundary:
        return 0
    if plan.intent == "compare" or plan.broad:
        return DEFAULT_COMPARE_DIRECT_RECORD_CAP
    return DEFAULT_DIRECT_RECORD_CAP


def _source_lead_record_cap(plan: RetrievalPlan) -> int:
    if plan.source_boundary:
        return DEFAULT_SOURCE_LEAD_RECORD_CAP
    return 0


def _cluster_repeat_penalty(representative_index: int) -> float:
    return float(representative_index * 2)


def _compare_variant_representative_bonus(
    plan: RetrievalPlan,
    cluster_id: str,
    representative_index: int,
    signature_count: int,
) -> float:
    if (
        plan.intent == "compare"
        and representative_index > 0
        and signature_count > 1
        and cluster_id.startswith("variant:")
    ):
        return 3.0
    return 0.0


def _review_status_bonus(review_status: ReviewStatus) -> float:
    if review_status is ReviewStatus.REVIEWED:
        return 0.3
    if review_status is ReviewStatus.SEEDED:
        return 0.2
    if review_status is ReviewStatus.GENERATED:
        return 0.0
    return -1.0


def _distinct_signatures_by_cluster(
    corpus: Corpus,
    records: list[RetrievalEvidenceRecord],
) -> dict[str, tuple[tuple[object, ...], ...]]:
    grouped: dict[str, set[tuple[object, ...]]] = {}
    for record in records:
        if not record.variant_cluster_id.startswith("variant:"):
            continue
        grouped.setdefault(record.variant_cluster_id, set()).add(
            _contrast_signature(corpus.claims[record.claim_id])
        )
    return {
        cluster_id: tuple(sorted(signatures, key=repr))
        for cluster_id, signatures in sorted(grouped.items())
        if len(signatures) >= 2
    }
