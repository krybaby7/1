"""Domain models for the Islamic History Discovery Engine MVP.

Dataclasses are frozen to prevent top-level field reassignment. Nested list and
dict fields remain mutable by design for JSON-first MVP loader ergonomics.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class SourceFamily(str, Enum):
    SCRIPTURE = "scripture"
    CLASSICAL_MUSLIM = "classical_muslim"
    LATER_MUSLIM = "later_muslim"
    MODERN_MUSLIM = "modern_muslim"
    MODERN_ACADEMIC = "modern_academic"
    NON_MUSLIM = "non_muslim"
    DATASET = "dataset"


class SourceScope(str, Enum):
    REPORTS = "reports"
    ANALYSIS = "analysis"
    BOTH = "both"


class EntityType(str, Enum):
    PERSON = "person"
    TRIBE = "tribe"
    PLACE = "place"
    EVENT = "event"
    OBJECT = "object"
    CONCEPT = "concept"
    MOTIF = "motif"
    SOURCE_AUTHORITY = "source_authority"
    WORK = "work"
    COUNT = "count"


class AssertionType(str, Enum):
    SUPPORTS = "supports"
    DENIES = "denies"
    QUALIFIES = "qualifies"
    MENTIONS = "mentions"
    QUOTES = "quotes"
    TRANSMITS = "transmits"
    REPEATS = "repeats"
    OMITS = "omits"


class ReviewStatus(str, Enum):
    GENERATED = "generated"
    SEEDED = "seeded"
    REVIEWED = "reviewed"
    REJECTED = "rejected"


@dataclass(frozen=True)
class SourceWork:
    id: str
    title: str
    author: str
    author_date: str
    language: str
    genre: str
    family: SourceFamily
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Witness:
    id: str
    source_work_id: str
    label: str
    language: str
    version: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Passage:
    id: str
    witness_id: str
    text: str
    anchors: dict[str, str] = field(default_factory=dict)
    normalized_text: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Entity:
    id: str
    label: str
    entity_type: EntityType
    aliases: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Claim:
    id: str
    text: str
    subject_ids: list[str]
    predicate: str
    object_ids: list[str] = field(default_factory=list)
    qualifiers: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Assertion:
    id: str
    passage_id: str
    claim_id: str
    assertion_type: AssertionType
    confidence: float
    extraction_method: str
    review_status: ReviewStatus
    notes: str = ""

    def __post_init__(self) -> None:
        if not 0 <= self.confidence <= 1:
            raise ValueError("assertion confidence must be between 0 and 1")


@dataclass(frozen=True)
class VariantCluster:
    id: str
    question: str
    claim_ids: list[str]
    notes: str = ""


@dataclass(frozen=True)
class Hypothesis:
    id: str
    text: str
    evidence_assertion_ids: list[str]
    counter_evidence_assertion_ids: list[str] = field(default_factory=list)
    confidence: float = 0.0
    open_questions: list[str] = field(default_factory=list)
    review_status: ReviewStatus = ReviewStatus.GENERATED

    def __post_init__(self) -> None:
        if not 0 <= self.confidence <= 1:
            raise ValueError("hypothesis confidence must be between 0 and 1")
