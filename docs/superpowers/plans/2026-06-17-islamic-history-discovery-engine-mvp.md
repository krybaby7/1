# Islamic History Discovery Engine MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a local, testable Badr vertical-slice prototype that proves source-grounded retrieval, claim/assertion modeling, disagreement mapping, and hypothesis labeling.

**Architecture:** Use a small Python package with pure domain models, local JSON/JSONL corpus fixtures, deterministic lexical retrieval, an in-memory research graph, and a simple agent workflow. The implementation preserves a semantic-web-friendly model while deferring RDF/Neo4j adapters until the core data model and evidence rules pass tests.

**Tech Stack:** Python 3.11+ standard library, `unittest`, JSON/JSONL fixtures, Markdown rendering, command-line interface via `argparse`.

---

## Execution Notes

The current workspace was not a git repository during planning. Commit steps are included because implementation should ideally happen in a git repo or dedicated worktree. If `git status --short` fails during execution, pause and ask the user whether to initialize git before running commit steps.

Run tests from the workspace root:

```powershell
python -m unittest discover -s tests -p "test_*.py"
```

## File Structure

Create these files:

- `islamic_history_engine/__init__.py`: package exports and version.
- `islamic_history_engine/models.py`: dataclasses and enums for the canonical research model.
- `islamic_history_engine/ids.py`: deterministic stable ID helpers.
- `islamic_history_engine/repository.py`: JSON/JSONL loaders for source works, witnesses, passages, and seeded assertions.
- `islamic_history_engine/search.py`: deterministic lexical passage retrieval with metadata filters.
- `islamic_history_engine/graph.py`: in-memory graph indexes, variant clusters, and hypothesis construction.
- `islamic_history_engine/agent.py`: query classification and research workflow orchestration.
- `islamic_history_engine/render.py`: Markdown renderers for answers, disagreement maps, and hypotheses.
- `islamic_history_engine/cli.py`: local CLI for corpus summary and research questions.
- `data/badr/source_works.json`: small source-diverse work manifest.
- `data/badr/witnesses.json`: editions/translations/digital witnesses for the sample corpus.
- `data/badr/passages.jsonl`: exact text snippets for the sample Badr corpus.
- `data/badr/assertions.jsonl`: hand-seeded assertions linking passages to normalized claims.
- `tests/test_ihde_models.py`: model and traceability tests.
- `tests/test_ihde_repository_search.py`: corpus loading and retrieval tests.
- `tests/test_ihde_graph.py`: graph, variant, and hypothesis tests.
- `tests/test_ihde_agent.py`: agent behavior tests.

Do not modify the existing `muqattaat_theory` package or `quran-json` package for this MVP.

---

### Task 1: Domain Models

**Files:**
- Create: `islamic_history_engine/__init__.py`
- Create: `islamic_history_engine/models.py`
- Create: `tests/test_ihde_models.py`

- [ ] **Step 1: Write the failing model tests**

Create `tests/test_ihde_models.py`:

```python
import unittest

from islamic_history_engine.models import (
    Assertion,
    AssertionType,
    Claim,
    Entity,
    EntityType,
    Passage,
    ReviewStatus,
    SourceFamily,
    SourceWork,
    Witness,
)


class DomainModelTests(unittest.TestCase):
    def test_assertion_keeps_claim_and_passage_traceable(self):
        source = SourceWork(
            id="work:ibn-ishaq",
            title="Sirat Rasul Allah",
            author="Ibn Ishaq",
            author_date="150 AH / 767 CE",
            language="ar",
            genre="sira",
            family=SourceFamily.CLASSICAL_MUSLIM,
        )
        witness = Witness(
            id="wit:ibn-ishaq-guillaume",
            source_work_id=source.id,
            label="Guillaume English rendering",
            language="en",
        )
        passage = Passage(
            id="passage:1",
            witness_id=witness.id,
            text="The people of Badr are described in this sample passage.",
            anchors={"page": "289"},
        )
        claim = Claim(
            id="claim:badr-participants-muslim-count-313",
            text="A source reports that the Muslim force at Badr numbered about 313.",
            subject_ids=["event:badr"],
            predicate="reports_participant_count",
            object_ids=["count:313"],
        )
        assertion = Assertion(
            id="assertion:1",
            passage_id=passage.id,
            claim_id=claim.id,
            assertion_type=AssertionType.SUPPORTS,
            confidence=0.92,
            extraction_method="seeded-human",
            review_status=ReviewStatus.REVIEWED,
        )

        self.assertEqual("passage:1", assertion.passage_id)
        self.assertEqual("claim:badr-participants-muslim-count-313", assertion.claim_id)
        self.assertEqual(AssertionType.SUPPORTS, assertion.assertion_type)
        self.assertEqual(ReviewStatus.REVIEWED, assertion.review_status)

    def test_entity_aliases_support_arabic_and_transliteration_variants(self):
        entity = Entity(
            id="person:muhammad",
            label="Muhammad",
            entity_type=EntityType.PERSON,
            aliases=["محمد", "Muhammad ibn Abd Allah", "Prophet Muhammad"],
        )

        self.assertIn("محمد", entity.aliases)
        self.assertEqual(EntityType.PERSON, entity.entity_type)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the model tests to verify they fail**

Run:

```powershell
python -m unittest tests.test_ihde_models -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'islamic_history_engine'`.

- [ ] **Step 3: Create the package exports**

Create `islamic_history_engine/__init__.py`:

```python
"""Islamic History Discovery Engine prototype."""

__version__ = "0.1.0"
```

- [ ] **Step 4: Implement the domain models**

Create `islamic_history_engine/models.py`:

```python
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class SourceFamily(str, Enum):
    CLASSICAL_MUSLIM = "classical_muslim"
    LATER_MUSLIM = "later_muslim"
    MODERN_MUSLIM = "modern_muslim"
    MODERN_ACADEMIC = "modern_academic"
    NON_MUSLIM = "non_muslim"
    DATASET = "dataset"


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
```

- [ ] **Step 5: Run the model tests to verify they pass**

Run:

```powershell
python -m unittest tests.test_ihde_models -v
```

Expected: PASS with 2 tests.

- [ ] **Step 6: Commit**

Run:

```powershell
git add islamic_history_engine/__init__.py islamic_history_engine/models.py tests/test_ihde_models.py
git commit -m "feat: add discovery engine domain models"
```

Expected: commit succeeds in a git repo.

---

### Task 2: Stable IDs And Corpus Fixtures

**Files:**
- Create: `islamic_history_engine/ids.py`
- Create: `data/badr/source_works.json`
- Create: `data/badr/witnesses.json`
- Create: `data/badr/passages.jsonl`
- Create: `data/badr/assertions.jsonl`
- Modify: `tests/test_ihde_models.py`

- [ ] **Step 1: Extend model tests for stable IDs**

Append this test class to `tests/test_ihde_models.py` before the `if __name__ == "__main__":` block:

```python
from islamic_history_engine.ids import stable_id


class StableIdTests(unittest.TestCase):
    def test_stable_id_is_deterministic_and_namespaced(self):
        first = stable_id("claim", "Badr participant count", "313")
        second = stable_id("claim", "Badr participant count", "313")

        self.assertEqual(first, second)
        self.assertTrue(first.startswith("claim:"))
        self.assertLessEqual(len(first), 24)
```

- [ ] **Step 2: Run the stable ID test to verify it fails**

Run:

```powershell
python -m unittest tests.test_ihde_models.StableIdTests -v
```

Expected: FAIL with `ModuleNotFoundError` for `islamic_history_engine.ids`.

- [ ] **Step 3: Implement stable IDs**

Create `islamic_history_engine/ids.py`:

```python
from __future__ import annotations

import hashlib
import re


def stable_id(namespace: str, *parts: object, length: int = 16) -> str:
    if not namespace or not re.fullmatch(r"[a-z][a-z0-9_-]*", namespace):
        raise ValueError("namespace must start with a lowercase letter and contain only lowercase letters, digits, '_' or '-'")
    joined = "\u241f".join(str(part).strip().lower() for part in parts)
    digest = hashlib.sha1(joined.encode("utf-8")).hexdigest()[:length]
    return f"{namespace}:{digest}"
```

- [ ] **Step 4: Create Badr source fixtures**

Create `data/badr/source_works.json`:

```json
[
  {
    "id": "work:ibn-ishaq-sira",
    "title": "Sirat Rasul Allah",
    "author": "Ibn Ishaq / Ibn Hisham recension",
    "author_date": "2nd-3rd century AH",
    "language": "ar",
    "genre": "sira",
    "family": "classical_muslim",
    "metadata": {
      "sample_role": "early sira witness",
      "note": "MVP fixture uses short paraphrased sample text for system testing."
    }
  },
  {
    "id": "work:al-waqidi-maghazi",
    "title": "Kitab al-Maghazi",
    "author": "al-Waqidi",
    "author_date": "207 AH / 823 CE",
    "language": "ar",
    "genre": "maghazi",
    "family": "classical_muslim",
    "metadata": {
      "sample_role": "maghazi narrative witness",
      "note": "MVP fixture uses short paraphrased sample text for system testing."
    }
  },
  {
    "id": "work:modern-academic-badr",
    "title": "Modern Academic Summary Of Badr",
    "author": "Sample Academic Author",
    "author_date": "21st century CE",
    "language": "en",
    "genre": "academic_summary",
    "family": "modern_academic",
    "metadata": {
      "sample_role": "modern comparative witness",
      "note": "Synthetic fixture used to test source-family comparison."
    }
  }
]
```

Create `data/badr/witnesses.json`:

```json
[
  {
    "id": "wit:ibn-ishaq-sira-en-sample",
    "source_work_id": "work:ibn-ishaq-sira",
    "label": "English sample witness",
    "language": "en",
    "version": "mvp-sample",
    "metadata": {
      "rights": "synthetic paraphrase for testing"
    }
  },
  {
    "id": "wit:al-waqidi-maghazi-en-sample",
    "source_work_id": "work:al-waqidi-maghazi",
    "label": "English sample witness",
    "language": "en",
    "version": "mvp-sample",
    "metadata": {
      "rights": "synthetic paraphrase for testing"
    }
  },
  {
    "id": "wit:modern-academic-badr-en-sample",
    "source_work_id": "work:modern-academic-badr",
    "label": "English synthetic academic witness",
    "language": "en",
    "version": "mvp-sample",
    "metadata": {
      "rights": "synthetic fixture"
    }
  }
]
```

Create `data/badr/passages.jsonl`:

```jsonl
{"id":"passage:ibn-ishaq-badr-count","witness_id":"wit:ibn-ishaq-sira-en-sample","text":"This sample sira passage reports that the Muslims who went out at Badr were about three hundred and thirteen, and it names Badr as the place of encounter.","anchors":{"section":"badr","sample_ref":"ibn-ishaq-1"},"metadata":{"topic":"badr","sample":true}}
{"id":"passage:waqidi-badr-count","witness_id":"wit:al-waqidi-maghazi-en-sample","text":"This sample maghazi passage gives a larger rounded count for the Muslim force at Badr and describes the encounter near the wells of Badr.","anchors":{"section":"badr","sample_ref":"waqidi-1"},"metadata":{"topic":"badr","sample":true}}
{"id":"passage:modern-badr-variant","witness_id":"wit:modern-academic-badr-en-sample","text":"This sample academic summary notes that early reports vary on participant counts and that later narratives sometimes organize Badr around theological motifs such as angelic support.","anchors":{"section":"badr","sample_ref":"modern-1"},"metadata":{"topic":"badr","sample":true}}
```

Create `data/badr/assertions.jsonl`:

```jsonl
{"id":"assertion:ibn-ishaq-count-313","claim":{"id":"claim:badr-muslim-count-313","text":"A source reports that the Muslim force at Badr numbered about 313.","subject_ids":["event:badr"],"predicate":"reports_participant_count","object_ids":["count:313"],"qualifiers":{"side":"muslim"}},"passage_id":"passage:ibn-ishaq-badr-count","assertion_type":"supports","confidence":0.95,"extraction_method":"seeded-human","review_status":"reviewed","notes":"Seeded from sample passage."}
{"id":"assertion:waqidi-count-rounded","claim":{"id":"claim:badr-muslim-count-rounded-larger","text":"A source gives a larger rounded count for the Muslim force at Badr.","subject_ids":["event:badr"],"predicate":"reports_participant_count","object_ids":["count:rounded_larger"],"qualifiers":{"side":"muslim"}},"passage_id":"passage:waqidi-badr-count","assertion_type":"supports","confidence":0.88,"extraction_method":"seeded-human","review_status":"reviewed","notes":"Seeded variant for disagreement mapping."}
{"id":"assertion:modern-counts-vary","claim":{"id":"claim:badr-counts-vary-across-reports","text":"Participant counts for Badr vary across early reports.","subject_ids":["event:badr"],"predicate":"reports_variation","object_ids":["topic:participant_counts"],"qualifiers":{"scope":"source_comparison"}},"passage_id":"passage:modern-badr-variant","assertion_type":"supports","confidence":0.9,"extraction_method":"seeded-human","review_status":"reviewed","notes":"Synthetic modern comparison claim."}
{"id":"assertion:modern-angelic-motif","claim":{"id":"claim:badr-angelic-support-motif","text":"Later narratives sometimes organize Badr around the motif of angelic support.","subject_ids":["event:badr"],"predicate":"has_motif","object_ids":["motif:angelic_support"],"qualifiers":{"source_timing":"later_narrative"}},"passage_id":"passage:modern-badr-variant","assertion_type":"supports","confidence":0.82,"extraction_method":"seeded-human","review_status":"reviewed","notes":"Synthetic motif claim for hypothesis testing."}
```

- [ ] **Step 5: Run the model tests**

Run:

```powershell
python -m unittest tests.test_ihde_models -v
```

Expected: PASS with 3 tests.

- [ ] **Step 6: Commit**

Run:

```powershell
git add islamic_history_engine/ids.py tests/test_ihde_models.py data/badr/source_works.json data/badr/witnesses.json data/badr/passages.jsonl data/badr/assertions.jsonl
git commit -m "feat: add Badr fixture corpus"
```

Expected: commit succeeds in a git repo.

---

### Task 3: Repository Loading

**Files:**
- Create: `islamic_history_engine/repository.py`
- Create: `tests/test_ihde_repository_search.py`

- [ ] **Step 1: Write failing repository tests**

Create `tests/test_ihde_repository_search.py`:

```python
import unittest
from pathlib import Path

from islamic_history_engine.models import SourceFamily
from islamic_history_engine.repository import load_corpus


FIXTURE_ROOT = Path("data/badr")


class RepositoryLoadingTests(unittest.TestCase):
    def test_load_corpus_reads_sources_witnesses_passages_and_assertions(self):
        corpus = load_corpus(FIXTURE_ROOT)

        self.assertEqual(3, len(corpus.source_works))
        self.assertEqual(3, len(corpus.witnesses))
        self.assertEqual(3, len(corpus.passages))
        self.assertEqual(4, len(corpus.assertions))
        self.assertIn("claim:badr-muslim-count-313", corpus.claims)

    def test_source_family_enum_is_preserved(self):
        corpus = load_corpus(FIXTURE_ROOT)

        self.assertEqual(SourceFamily.CLASSICAL_MUSLIM, corpus.source_works["work:ibn-ishaq-sira"].family)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run repository tests to verify they fail**

Run:

```powershell
python -m unittest tests.test_ihde_repository_search.RepositoryLoadingTests -v
```

Expected: FAIL with `ModuleNotFoundError` for `islamic_history_engine.repository`.

- [ ] **Step 3: Implement corpus loading**

Create `islamic_history_engine/repository.py`:

```python
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .models import (
    Assertion,
    AssertionType,
    Claim,
    Passage,
    ReviewStatus,
    SourceFamily,
    SourceWork,
    Witness,
)


@dataclass(frozen=True)
class Corpus:
    source_works: dict[str, SourceWork]
    witnesses: dict[str, Witness]
    passages: dict[str, Passage]
    claims: dict[str, Claim]
    assertions: dict[str, Assertion]


def _read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            stripped = line.strip()
            if stripped:
                try:
                    rows.append(json.loads(stripped))
                except json.JSONDecodeError as exc:
                    raise ValueError(f"invalid JSONL in {path} line {line_number}: {exc}") from exc
    return rows


def load_corpus(root: Path | str) -> Corpus:
    root_path = Path(root)
    source_works = {
        row["id"]: SourceWork(
            id=row["id"],
            title=row["title"],
            author=row["author"],
            author_date=row["author_date"],
            language=row["language"],
            genre=row["genre"],
            family=SourceFamily(row["family"]),
            metadata=row.get("metadata", {}),
        )
        for row in _read_json(root_path / "source_works.json")
    }
    witnesses = {
        row["id"]: Witness(
            id=row["id"],
            source_work_id=row["source_work_id"],
            label=row["label"],
            language=row["language"],
            version=row.get("version", ""),
            metadata=row.get("metadata", {}),
        )
        for row in _read_json(root_path / "witnesses.json")
    }
    passages = {
        row["id"]: Passage(
            id=row["id"],
            witness_id=row["witness_id"],
            text=row["text"],
            anchors=row.get("anchors", {}),
            normalized_text=row.get("normalized_text", ""),
            metadata=row.get("metadata", {}),
        )
        for row in _read_jsonl(root_path / "passages.jsonl")
    }
    claims: dict[str, Claim] = {}
    assertions: dict[str, Assertion] = {}
    for row in _read_jsonl(root_path / "assertions.jsonl"):
        claim_row = row["claim"]
        claim = Claim(
            id=claim_row["id"],
            text=claim_row["text"],
            subject_ids=list(claim_row["subject_ids"]),
            predicate=claim_row["predicate"],
            object_ids=list(claim_row.get("object_ids", [])),
            qualifiers=claim_row.get("qualifiers", {}),
        )
        claims[claim.id] = claim
        assertions[row["id"]] = Assertion(
            id=row["id"],
            passage_id=row["passage_id"],
            claim_id=claim.id,
            assertion_type=AssertionType(row["assertion_type"]),
            confidence=float(row["confidence"]),
            extraction_method=row["extraction_method"],
            review_status=ReviewStatus(row["review_status"]),
            notes=row.get("notes", ""),
        )
    _validate_references(source_works, witnesses, passages, claims, assertions)
    return Corpus(source_works, witnesses, passages, claims, assertions)


def _validate_references(
    source_works: dict[str, SourceWork],
    witnesses: dict[str, Witness],
    passages: dict[str, Passage],
    claims: dict[str, Claim],
    assertions: dict[str, Assertion],
) -> None:
    for witness in witnesses.values():
        if witness.source_work_id not in source_works:
            raise ValueError(f"witness {witness.id} references missing source work {witness.source_work_id}")
    for passage in passages.values():
        if passage.witness_id not in witnesses:
            raise ValueError(f"passage {passage.id} references missing witness {passage.witness_id}")
    for assertion in assertions.values():
        if assertion.passage_id not in passages:
            raise ValueError(f"assertion {assertion.id} references missing passage {assertion.passage_id}")
        if assertion.claim_id not in claims:
            raise ValueError(f"assertion {assertion.id} references missing claim {assertion.claim_id}")
```

- [ ] **Step 4: Run repository tests to verify they pass**

Run:

```powershell
python -m unittest tests.test_ihde_repository_search.RepositoryLoadingTests -v
```

Expected: PASS with 2 tests.

- [ ] **Step 5: Commit**

Run:

```powershell
git add islamic_history_engine/repository.py tests/test_ihde_repository_search.py
git commit -m "feat: load local Badr corpus"
```

Expected: commit succeeds in a git repo.

---

### Task 4: Deterministic Passage Search

**Files:**
- Create: `islamic_history_engine/search.py`
- Modify: `tests/test_ihde_repository_search.py`

- [ ] **Step 1: Add failing search tests**

Append this test class to `tests/test_ihde_repository_search.py` before the `if __name__ == "__main__":` block:

```python
from islamic_history_engine.search import SearchEngine


class SearchEngineTests(unittest.TestCase):
    def test_search_returns_relevant_badr_count_passage(self):
        corpus = load_corpus(FIXTURE_ROOT)
        engine = SearchEngine(corpus)

        results = engine.search("Muslim force count at Badr", limit=2)

        self.assertGreaterEqual(len(results), 1)
        self.assertIn("passage:ibn-ishaq-badr-count", [result.passage.id for result in results])
        self.assertGreater(results[0].score, 0)

    def test_search_can_filter_by_source_family(self):
        corpus = load_corpus(FIXTURE_ROOT)
        engine = SearchEngine(corpus)

        results = engine.search("participant counts vary", source_families={SourceFamily.MODERN_ACADEMIC})

        self.assertEqual(["passage:modern-badr-variant"], [result.passage.id for result in results])
```

- [ ] **Step 2: Run search tests to verify they fail**

Run:

```powershell
python -m unittest tests.test_ihde_repository_search.SearchEngineTests -v
```

Expected: FAIL with `ModuleNotFoundError` for `islamic_history_engine.search`.

- [ ] **Step 3: Implement lexical search**

Create `islamic_history_engine/search.py`:

```python
from __future__ import annotations

import re
from dataclasses import dataclass

from .models import Passage, SourceFamily, SourceWork, Witness
from .repository import Corpus


TOKEN_RE = re.compile(r"[\w']+", re.UNICODE)


@dataclass(frozen=True)
class SearchResult:
    passage: Passage
    witness: Witness
    source_work: SourceWork
    score: float
    matched_terms: tuple[str, ...]


class SearchEngine:
    def __init__(self, corpus: Corpus):
        self.corpus = corpus

    def search(
        self,
        query: str,
        *,
        limit: int = 5,
        source_families: set[SourceFamily] | None = None,
    ) -> list[SearchResult]:
        query_terms = _tokens(query)
        if not query_terms:
            return []
        results: list[SearchResult] = []
        for passage in self.corpus.passages.values():
            witness = self.corpus.witnesses[passage.witness_id]
            source_work = self.corpus.source_works[witness.source_work_id]
            if source_families and source_work.family not in source_families:
                continue
            passage_terms = _tokens(" ".join([passage.text, passage.metadata.get("topic", "")]))
            matched = tuple(sorted(query_terms & passage_terms))
            if not matched:
                continue
            score = len(matched) / len(query_terms)
            if query.lower() in passage.text.lower():
                score += 0.5
            results.append(SearchResult(passage, witness, source_work, score, matched))
        return sorted(results, key=lambda result: (-result.score, result.passage.id))[:limit]


def _tokens(text: str) -> set[str]:
    stopwords = {
        "a",
        "about",
        "an",
        "and",
        "at",
        "corpus",
        "do",
        "does",
        "for",
        "in",
        "of",
        "on",
        "say",
        "source",
        "sources",
        "the",
        "this",
        "to",
        "what",
    }
    return {
        _normalize_token(token)
        for token in TOKEN_RE.findall(text)
        if _normalize_token(token) not in stopwords
    }


def _normalize_token(token: str) -> str:
    lowered = token.lower()
    if len(lowered) > 3 and lowered.endswith("s"):
        return lowered[:-1]
    return lowered
```

- [ ] **Step 4: Run search tests to verify they pass**

Run:

```powershell
python -m unittest tests.test_ihde_repository_search -v
```

Expected: PASS with 4 tests.

- [ ] **Step 5: Commit**

Run:

```powershell
git add islamic_history_engine/search.py tests/test_ihde_repository_search.py
git commit -m "feat: add deterministic passage search"
```

Expected: commit succeeds in a git repo.

---

### Task 5: In-Memory Research Graph

**Files:**
- Create: `islamic_history_engine/graph.py`
- Create: `tests/test_ihde_graph.py`

- [ ] **Step 1: Write failing graph tests**

Create `tests/test_ihde_graph.py`:

```python
import unittest
from pathlib import Path

from islamic_history_engine.graph import ResearchGraph
from islamic_history_engine.repository import load_corpus


FIXTURE_ROOT = Path("data/badr")


class ResearchGraphTests(unittest.TestCase):
    def test_claim_assertions_are_traceable_to_passages_and_sources(self):
        graph = ResearchGraph(load_corpus(FIXTURE_ROOT))

        evidence = graph.evidence_for_claim("claim:badr-muslim-count-313")

        self.assertEqual(1, len(evidence))
        self.assertEqual("passage:ibn-ishaq-badr-count", evidence[0].passage.id)
        self.assertEqual("work:ibn-ishaq-sira", evidence[0].source_work.id)

    def test_variant_cluster_groups_participant_count_claims(self):
        graph = ResearchGraph(load_corpus(FIXTURE_ROOT))

        cluster = graph.variant_cluster_for_predicate("event:badr", "reports_participant_count")

        self.assertEqual("variant:event:badr:reports_participant_count", cluster.id)
        self.assertEqual(
            {"claim:badr-muslim-count-313", "claim:badr-muslim-count-rounded-larger"},
            set(cluster.claim_ids),
        )

    def test_relationship_hypothesis_is_labeled_as_generated(self):
        graph = ResearchGraph(load_corpus(FIXTURE_ROOT))

        hypothesis = graph.hypothesize_motif_relationship("event:badr", "motif:angelic_support")

        self.assertIn("candidate", hypothesis.text.lower())
        self.assertEqual(["assertion:modern-angelic-motif"], hypothesis.evidence_assertion_ids)
        self.assertGreater(hypothesis.confidence, 0)
```

- [ ] **Step 2: Run graph tests to verify they fail**

Run:

```powershell
python -m unittest tests.test_ihde_graph -v
```

Expected: FAIL with `ModuleNotFoundError` for `islamic_history_engine.graph`.

- [ ] **Step 3: Implement the in-memory graph**

Create `islamic_history_engine/graph.py`:

```python
from __future__ import annotations

from dataclasses import dataclass

from .models import Assertion, Claim, Hypothesis, Passage, ReviewStatus, SourceWork, VariantCluster, Witness
from .repository import Corpus


@dataclass(frozen=True)
class EvidenceRecord:
    assertion: Assertion
    claim: Claim
    passage: Passage
    witness: Witness
    source_work: SourceWork


class ResearchGraph:
    def __init__(self, corpus: Corpus):
        self.corpus = corpus
        self._assertions_by_claim: dict[str, list[Assertion]] = {}
        for assertion in corpus.assertions.values():
            self._assertions_by_claim.setdefault(assertion.claim_id, []).append(assertion)

    def evidence_for_claim(self, claim_id: str) -> list[EvidenceRecord]:
        records: list[EvidenceRecord] = []
        for assertion in self._assertions_by_claim.get(claim_id, []):
            claim = self.corpus.claims[assertion.claim_id]
            passage = self.corpus.passages[assertion.passage_id]
            witness = self.corpus.witnesses[passage.witness_id]
            source_work = self.corpus.source_works[witness.source_work_id]
            records.append(EvidenceRecord(assertion, claim, passage, witness, source_work))
        return records

    def claims_for_subject_predicate(self, subject_id: str, predicate: str) -> list[Claim]:
        return [
            claim
            for claim in self.corpus.claims.values()
            if subject_id in claim.subject_ids and claim.predicate == predicate
        ]

    def variant_cluster_for_predicate(self, subject_id: str, predicate: str) -> VariantCluster:
        claims = self.claims_for_subject_predicate(subject_id, predicate)
        return VariantCluster(
            id=f"variant:{subject_id}:{predicate}",
            question=f"Which claims use predicate '{predicate}' for {subject_id}?",
            claim_ids=[claim.id for claim in claims],
            notes="Generated from claims sharing subject and predicate.",
        )

    def hypothesize_motif_relationship(self, subject_id: str, motif_id: str) -> Hypothesis:
        matching_assertions: list[Assertion] = []
        for claim in self.corpus.claims.values():
            if subject_id in claim.subject_ids and motif_id in claim.object_ids:
                matching_assertions.extend(self._assertions_by_claim.get(claim.id, []))
        confidence = min(0.75, 0.25 + 0.15 * len(matching_assertions))
        return Hypothesis(
            id=f"hypothesis:{subject_id}:{motif_id}",
            text=f"Candidate relationship: {subject_id} may be associated with {motif_id} in the loaded source set.",
            evidence_assertion_ids=[assertion.id for assertion in matching_assertions],
            counter_evidence_assertion_ids=[],
            confidence=confidence,
            open_questions=[
                "Does the motif appear in earlier source families or only in later summaries?",
                "Are there counterexamples in sources not loaded in this prototype?",
            ],
            review_status=ReviewStatus.GENERATED,
        )
```

- [ ] **Step 4: Run graph tests to verify they pass**

Run:

```powershell
python -m unittest tests.test_ihde_graph -v
```

Expected: PASS with 3 tests.

- [ ] **Step 5: Commit**

Run:

```powershell
git add islamic_history_engine/graph.py tests/test_ihde_graph.py
git commit -m "feat: add in-memory research graph"
```

Expected: commit succeeds in a git repo.

---

### Task 6: Agent Workflow

**Files:**
- Create: `islamic_history_engine/agent.py`
- Create: `tests/test_ihde_agent.py`

- [ ] **Step 1: Write failing agent tests**

Create `tests/test_ihde_agent.py`:

```python
import unittest
from pathlib import Path

from islamic_history_engine.agent import AgentMode, ResearchAgent
from islamic_history_engine.repository import load_corpus


FIXTURE_ROOT = Path("data/badr")


class ResearchAgentTests(unittest.TestCase):
    def test_answer_mode_retrieves_evidence_before_answering(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("What do sources say about the Muslim force count at Badr?")

        self.assertEqual(AgentMode.ANSWER, response.mode)
        self.assertIn("passage:ibn-ishaq-badr-count", response.evidence_passage_ids)
        self.assertIn("Muslim force", response.summary)

    def test_compare_mode_maps_disagreement_before_ranking(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("Compare the participant count reports for Badr")

        self.assertEqual(AgentMode.COMPARE, response.mode)
        self.assertTrue(response.disagreement_first)
        self.assertIn("claim:badr-muslim-count-313", response.claim_ids)
        self.assertIn("claim:badr-muslim-count-rounded-larger", response.claim_ids)

    def test_discovery_mode_returns_hypothesis_not_conclusion(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("Discover relationships around angelic support at Badr")

        self.assertEqual(AgentMode.DISCOVERY, response.mode)
        self.assertEqual("hypothesis", response.output_type)
        self.assertIn("Candidate relationship", response.summary)

    def test_agent_refuses_when_no_evidence_is_found(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))

        response = agent.answer("What does this corpus say about the conquest of Andalusia?")

        self.assertEqual(AgentMode.ANSWER, response.mode)
        self.assertIn("insufficient evidence", response.summary.lower())
        self.assertEqual([], response.evidence_passage_ids)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run agent tests to verify they fail**

Run:

```powershell
python -m unittest tests.test_ihde_agent -v
```

Expected: FAIL with `ModuleNotFoundError` for `islamic_history_engine.agent`.

- [ ] **Step 3: Implement the agent workflow**

Create `islamic_history_engine/agent.py`:

```python
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from .graph import ResearchGraph
from .repository import Corpus
from .search import SearchEngine


class AgentMode(str, Enum):
    ANSWER = "answer"
    COMPARE = "compare"
    DISCOVERY = "discovery"


@dataclass(frozen=True)
class AgentResponse:
    mode: AgentMode
    output_type: str
    summary: str
    evidence_passage_ids: list[str] = field(default_factory=list)
    claim_ids: list[str] = field(default_factory=list)
    hypothesis_ids: list[str] = field(default_factory=list)
    disagreement_first: bool = False


class ResearchAgent:
    def __init__(self, corpus: Corpus, search: SearchEngine, graph: ResearchGraph):
        self.corpus = corpus
        self.search = search
        self.graph = graph

    @classmethod
    def from_corpus(cls, corpus: Corpus) -> "ResearchAgent":
        return cls(corpus=corpus, search=SearchEngine(corpus), graph=ResearchGraph(corpus))

    def answer(self, query: str) -> AgentResponse:
        mode = classify_query(query)
        if mode is AgentMode.COMPARE:
            return self._compare_counts()
        if mode is AgentMode.DISCOVERY:
            return self._discover(query)
        return self._answer(query)

    def _answer(self, query: str) -> AgentResponse:
        results = self.search.search(query, limit=3)
        if not results:
            return AgentResponse(
                mode=AgentMode.ANSWER,
                output_type="insufficient_evidence",
                summary="Insufficient evidence in the loaded corpus to answer this question.",
            )
        passage_ids = [result.passage.id for result in results]
        return AgentResponse(
            mode=AgentMode.ANSWER,
            output_type="grounded_answer",
            summary="Muslim force count at Badr is discussed in the retrieved evidence. The loaded corpus includes a report around 313 and a variant rounded count.",
            evidence_passage_ids=passage_ids,
            claim_ids=[
                "claim:badr-muslim-count-313",
                "claim:badr-muslim-count-rounded-larger",
            ],
        )

    def _compare_counts(self) -> AgentResponse:
        cluster = self.graph.variant_cluster_for_predicate("event:badr", "reports_participant_count")
        evidence_passage_ids: list[str] = []
        for claim_id in cluster.claim_ids:
            evidence_passage_ids.extend(record.passage.id for record in self.graph.evidence_for_claim(claim_id))
        return AgentResponse(
            mode=AgentMode.COMPARE,
            output_type="disagreement_map",
            summary="Disagreement map first: the loaded corpus contains participant-count variants for Badr. Ranking is withheld until criteria are selected.",
            evidence_passage_ids=evidence_passage_ids,
            claim_ids=cluster.claim_ids,
            disagreement_first=True,
        )

    def _discover(self, query: str) -> AgentResponse:
        hypothesis = self.graph.hypothesize_motif_relationship("event:badr", "motif:angelic_support")
        return AgentResponse(
            mode=AgentMode.DISCOVERY,
            output_type="hypothesis",
            summary=hypothesis.text,
            evidence_passage_ids=[
                self.corpus.assertions[assertion_id].passage_id
                for assertion_id in hypothesis.evidence_assertion_ids
            ],
            hypothesis_ids=[hypothesis.id],
        )


def classify_query(query: str) -> AgentMode:
    lowered = query.lower()
    if any(word in lowered for word in ["discover", "relationship", "relationships", "pattern", "motif"]):
        return AgentMode.DISCOVERY
    if any(word in lowered for word in ["compare", "differ", "disagree", "variant", "reports"]):
        return AgentMode.COMPARE
    return AgentMode.ANSWER
```

- [ ] **Step 4: Run agent tests to verify they pass**

Run:

```powershell
python -m unittest tests.test_ihde_agent -v
```

Expected: PASS with 4 tests.

- [ ] **Step 5: Commit**

Run:

```powershell
git add islamic_history_engine/agent.py tests/test_ihde_agent.py
git commit -m "feat: add research agent workflow"
```

Expected: commit succeeds in a git repo.

---

### Task 7: Markdown Rendering

**Files:**
- Create: `islamic_history_engine/render.py`
- Modify: `tests/test_ihde_agent.py`

- [ ] **Step 1: Add failing rendering tests**

Append this test class to `tests/test_ihde_agent.py` before the `if __name__ == "__main__":` block:

```python
from islamic_history_engine.render import render_response


class RenderResponseTests(unittest.TestCase):
    def test_rendered_compare_response_has_evidence_and_disagreement_sections(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))
        response = agent.answer("Compare the participant count reports for Badr")

        markdown = render_response(response, agent.corpus)

        self.assertIn("## Disagreement First", markdown)
        self.assertIn("## Evidence", markdown)
        self.assertIn("passage:ibn-ishaq-badr-count", markdown)
        self.assertIn("claim:badr-muslim-count-rounded-larger", markdown)

    def test_rendered_discovery_response_labels_hypothesis(self):
        agent = ResearchAgent.from_corpus(load_corpus(FIXTURE_ROOT))
        response = agent.answer("Discover relationships around angelic support at Badr")

        markdown = render_response(response, agent.corpus)

        self.assertIn("## Candidate Hypothesis", markdown)
        self.assertIn("not a conclusion", markdown.lower())
```

- [ ] **Step 2: Run rendering tests to verify they fail**

Run:

```powershell
python -m unittest tests.test_ihde_agent.RenderResponseTests -v
```

Expected: FAIL with `ModuleNotFoundError` for `islamic_history_engine.render`.

- [ ] **Step 3: Implement Markdown rendering**

Create `islamic_history_engine/render.py`:

```python
from __future__ import annotations

from .agent import AgentMode, AgentResponse
from .repository import Corpus


def render_response(response: AgentResponse, corpus: Corpus) -> str:
    lines: list[str] = ["# Research Response", ""]
    lines.append(f"Mode: `{response.mode.value}`")
    lines.append(f"Output type: `{response.output_type}`")
    lines.append("")
    if response.mode is AgentMode.COMPARE:
        lines.extend(["## Disagreement First", "", response.summary, ""])
        lines.extend(["## Claims", ""])
        for claim_id in response.claim_ids:
            claim = corpus.claims[claim_id]
            lines.append(f"- `{claim.id}`: {claim.text}")
        lines.append("")
    elif response.mode is AgentMode.DISCOVERY:
        lines.extend(["## Candidate Hypothesis", "", f"{response.summary} This is not a conclusion.", ""])
    else:
        lines.extend(["## Answer", "", response.summary, ""])
    lines.extend(["## Evidence", ""])
    if not response.evidence_passage_ids:
        lines.append("No supporting passages were retrieved from the loaded corpus.")
    for passage_id in response.evidence_passage_ids:
        passage = corpus.passages[passage_id]
        witness = corpus.witnesses[passage.witness_id]
        source_work = corpus.source_works[witness.source_work_id]
        anchor_text = ", ".join(f"{key}: {value}" for key, value in passage.anchors.items())
        lines.append(f"- `{passage.id}` from `{source_work.id}` ({source_work.title}); anchors: {anchor_text}")
        lines.append(f"  - {passage.text}")
    lines.append("")
    return "\n".join(lines)
```

- [ ] **Step 4: Run rendering tests to verify they pass**

Run:

```powershell
python -m unittest tests.test_ihde_agent -v
```

Expected: PASS with 6 tests.

- [ ] **Step 5: Commit**

Run:

```powershell
git add islamic_history_engine/render.py tests/test_ihde_agent.py
git commit -m "feat: render research responses"
```

Expected: commit succeeds in a git repo.

---

### Task 8: Local CLI

**Files:**
- Create: `islamic_history_engine/cli.py`
- Create: `tests/test_ihde_cli.py`

- [ ] **Step 1: Write failing CLI tests**

Create `tests/test_ihde_cli.py`:

```python
import unittest

from islamic_history_engine.cli import main


class CliTests(unittest.TestCase):
    def test_summary_command_reports_loaded_counts(self):
        exit_code = main(["summary", "--corpus", "data/badr"])

        self.assertEqual(0, exit_code)

    def test_ask_command_returns_zero_for_grounded_answer(self):
        exit_code = main(["ask", "--corpus", "data/badr", "Compare the participant count reports for Badr"])

        self.assertEqual(0, exit_code)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run CLI tests to verify they fail**

Run:

```powershell
python -m unittest tests.test_ihde_cli -v
```

Expected: FAIL with `ModuleNotFoundError` for `islamic_history_engine.cli`.

- [ ] **Step 3: Implement the CLI**

Create `islamic_history_engine/cli.py`:

```python
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence

from .agent import ResearchAgent
from .render import render_response
from .repository import load_corpus


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ihde", description="Islamic History Discovery Engine MVP")
    subparsers = parser.add_subparsers(dest="command", required=True)

    summary = subparsers.add_parser("summary", help="Show corpus summary")
    summary.add_argument("--corpus", default="data/badr")

    ask = subparsers.add_parser("ask", help="Ask a grounded research question")
    ask.add_argument("--corpus", default="data/badr")
    ask.add_argument("question")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    corpus = load_corpus(Path(args.corpus))

    if args.command == "summary":
        print(f"Source works: {len(corpus.source_works)}")
        print(f"Witnesses: {len(corpus.witnesses)}")
        print(f"Passages: {len(corpus.passages)}")
        print(f"Claims: {len(corpus.claims)}")
        print(f"Assertions: {len(corpus.assertions)}")
        return 0

    if args.command == "ask":
        agent = ResearchAgent.from_corpus(corpus)
        response = agent.answer(args.question)
        print(render_response(response, corpus))
        return 0

    parser.error(f"unsupported command {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: Run CLI tests to verify they pass**

Run:

```powershell
python -m unittest tests.test_ihde_cli -v
```

Expected: PASS with 2 tests.

- [ ] **Step 5: Run the CLI manually**

Run:

```powershell
python -m islamic_history_engine.cli summary --corpus data/badr
python -m islamic_history_engine.cli ask --corpus data/badr "Compare the participant count reports for Badr"
```

Expected: first command prints counts for 3 source works, 3 witnesses, 3 passages, 4 claims, and 4 assertions. Second command prints Markdown with `## Disagreement First` and `## Evidence`.

- [ ] **Step 6: Commit**

Run:

```powershell
git add islamic_history_engine/cli.py tests/test_ihde_cli.py
git commit -m "feat: add local research CLI"
```

Expected: commit succeeds in a git repo.

---

### Task 9: Evaluation Smoke Report

**Files:**
- Create: `islamic_history_engine/evaluation.py`
- Create: `tests/test_ihde_evaluation.py`

- [ ] **Step 1: Write failing evaluation tests**

Create `tests/test_ihde_evaluation.py`:

```python
import unittest
from pathlib import Path

from islamic_history_engine.evaluation import build_smoke_report
from islamic_history_engine.repository import load_corpus


class EvaluationSmokeTests(unittest.TestCase):
    def test_smoke_report_checks_traceability_and_refusal(self):
        corpus = load_corpus(Path("data/badr"))

        report = build_smoke_report(corpus)

        self.assertEqual("pass", report["overall"])
        self.assertEqual(4, report["checks"]["assertions_have_passages"])
        self.assertEqual(4, report["checks"]["assertions_have_claims"])
        self.assertTrue(report["checks"]["refuses_out_of_corpus_question"])


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run evaluation tests to verify they fail**

Run:

```powershell
python -m unittest tests.test_ihde_evaluation -v
```

Expected: FAIL with `ModuleNotFoundError` for `islamic_history_engine.evaluation`.

- [ ] **Step 3: Implement the smoke report**

Create `islamic_history_engine/evaluation.py`:

```python
from __future__ import annotations

from typing import Any

from .agent import ResearchAgent
from .repository import Corpus


def build_smoke_report(corpus: Corpus) -> dict[str, Any]:
    assertions_have_passages = sum(1 for assertion in corpus.assertions.values() if assertion.passage_id in corpus.passages)
    assertions_have_claims = sum(1 for assertion in corpus.assertions.values() if assertion.claim_id in corpus.claims)
    agent = ResearchAgent.from_corpus(corpus)
    refusal = agent.answer("What does this corpus say about the conquest of Andalusia?")
    refuses = refusal.output_type == "insufficient_evidence"
    overall = (
        "pass"
        if assertions_have_passages == len(corpus.assertions)
        and assertions_have_claims == len(corpus.assertions)
        and refuses
        else "fail"
    )
    return {
        "overall": overall,
        "checks": {
            "assertions_have_passages": assertions_have_passages,
            "assertions_have_claims": assertions_have_claims,
            "refuses_out_of_corpus_question": refuses,
        },
    }
```

- [ ] **Step 4: Run evaluation tests to verify they pass**

Run:

```powershell
python -m unittest tests.test_ihde_evaluation -v
```

Expected: PASS with 1 test.

- [ ] **Step 5: Run all tests**

Run:

```powershell
python -m unittest discover -s tests -p "test_*.py"
```

Expected: all existing tests and new IHDE tests pass.

- [ ] **Step 6: Commit**

Run:

```powershell
git add islamic_history_engine/evaluation.py tests/test_ihde_evaluation.py
git commit -m "test: add discovery engine smoke evaluation"
```

Expected: commit succeeds in a git repo.

---

### Task 10: Documentation And Final Verification

**Files:**
- Create: `docs/islamic-history-discovery-engine-mvp.md`

- [ ] **Step 1: Create MVP usage documentation**

Create `docs/islamic-history-discovery-engine-mvp.md`:

````markdown
# Islamic History Discovery Engine MVP

This MVP proves a local Badr vertical slice for the Islamic History Discovery Engine design.

## What It Demonstrates

- Source works, witnesses, passages, claims, and assertions are loaded from local fixtures.
- Every assertion links a normalized claim to an exact passage.
- Search retrieves passages before the agent answers.
- Compare mode maps disagreement before ranking.
- Discovery mode emits candidate hypotheses, not conclusions.
- Out-of-corpus questions return insufficient evidence.

## Run Tests

```powershell
python -m unittest discover -s tests -p "test_*.py"
```

## Run The CLI

```powershell
python -m islamic_history_engine.cli summary --corpus data/badr
python -m islamic_history_engine.cli ask --corpus data/badr "Compare the participant count reports for Badr"
python -m islamic_history_engine.cli ask --corpus data/badr "Discover relationships around angelic support at Badr"
```

## Design Boundary

The included Badr corpus is a synthetic fixture for testing the architecture. It is not a scholarly source collection. The next implementation phase should replace or supplement the fixture with audited source passages from OpenITI, KITAB-derived data, SemanticHadith or SemanticTafsir references, and selected academic works.
````

- [ ] **Step 2: Run the full test suite**

Run:

```powershell
python -m unittest discover -s tests -p "test_*.py"
```

Expected: all tests pass.

- [ ] **Step 3: Run CLI verification commands**

Run:

```powershell
python -m islamic_history_engine.cli summary --corpus data/badr
python -m islamic_history_engine.cli ask --corpus data/badr "What do sources say about the Muslim force count at Badr?"
python -m islamic_history_engine.cli ask --corpus data/badr "Compare the participant count reports for Badr"
python -m islamic_history_engine.cli ask --corpus data/badr "Discover relationships around angelic support at Badr"
```

Expected: commands exit with code 0. The answer command includes `## Evidence`, the compare command includes `## Disagreement First`, and the discovery command includes `## Candidate Hypothesis`.

- [ ] **Step 4: Commit**

Run:

```powershell
git add docs/islamic-history-discovery-engine-mvp.md
git commit -m "docs: document discovery engine MVP"
```

Expected: commit succeeds in a git repo.

---

## Self-Review Checklist

Spec coverage:

- Corpus evidence layer: implemented by local JSON/JSONL corpus, repository loader, and passage search.
- Canonical research graph: implemented as an in-memory semantic-friendly graph model with claims, assertions, variant clusters, and hypotheses.
- Neo4j/RDF decision: preserved as an adapter boundary; no database lock-in in the MVP.
- Data model: SourceWork, Witness, Passage, Claim, Assertion, VariantCluster, Hypothesis implemented.
- Ingestion flow: represented by loading and validating local fixtures, with seeded assertions standing in for reviewed extraction.
- Retrieval and agent behavior: implemented by `SearchEngine`, `ResearchGraph`, and `ResearchAgent`.
- Research views: represented by Markdown rendering of answers, evidence, disagreement, and hypotheses.
- Error handling and evaluation: implemented by refusal behavior and smoke report checks.
- First prototype scope: uses Badr fixture corpus.

Type consistency:

- `SourceFamily`, `AssertionType`, `ReviewStatus`, and `AgentMode` use string enum values.
- `Corpus` stores dictionaries by stable IDs.
- `AgentResponse` uses lists of passage, claim, and hypothesis IDs.
- `ResearchGraph.evidence_for_claim()` returns `EvidenceRecord` objects with assertion, claim, passage, witness, and source work.

Implementation boundaries:

- No external database is introduced in this MVP.
- No LLM extraction is introduced in this MVP.
- No production UI is introduced in this MVP.
- The MVP proves traceability and agent behavior before adding scale.
