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


def _insert_unique(target: dict[str, Any], item_id: str, item: Any, label: str) -> None:
    if item_id in target:
        raise ValueError(f"duplicate {label} id {item_id}")
    target[item_id] = item


def _insert_claim(claims: dict[str, Claim], claim: Claim) -> None:
    existing = claims.get(claim.id)
    if existing is None:
        claims[claim.id] = claim
        return
    if existing != claim:
        raise ValueError(f"conflicting claim {claim.id}")


def load_corpus(root: Path | str) -> Corpus:
    root_path = Path(root)
    source_works: dict[str, SourceWork] = {}
    for row in _read_json(root_path / "source_works.json"):
        source_work = SourceWork(
            id=row["id"],
            title=row["title"],
            author=row["author"],
            author_date=row["author_date"],
            language=row["language"],
            genre=row["genre"],
            family=SourceFamily(row["family"]),
            metadata=row.get("metadata", {}),
        )
        _insert_unique(source_works, source_work.id, source_work, "source work")

    witnesses: dict[str, Witness] = {}
    for row in _read_json(root_path / "witnesses.json"):
        witness = Witness(
            id=row["id"],
            source_work_id=row["source_work_id"],
            label=row["label"],
            language=row["language"],
            version=row.get("version", ""),
            metadata=row.get("metadata", {}),
        )
        _insert_unique(witnesses, witness.id, witness, "witness")

    passages: dict[str, Passage] = {}
    for row in _read_jsonl(root_path / "passages.jsonl"):
        passage = Passage(
            id=row["id"],
            witness_id=row["witness_id"],
            text=row["text"],
            anchors=row.get("anchors", {}),
            normalized_text=row.get("normalized_text", ""),
            metadata=row.get("metadata", {}),
        )
        _insert_unique(passages, passage.id, passage, "passage")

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
        _insert_claim(claims, claim)
        assertion = Assertion(
            id=row["id"],
            passage_id=row["passage_id"],
            claim_id=claim.id,
            assertion_type=AssertionType(row["assertion_type"]),
            confidence=float(row["confidence"]),
            extraction_method=row["extraction_method"],
            review_status=ReviewStatus(row["review_status"]),
            notes=row.get("notes", ""),
        )
        _insert_unique(assertions, assertion.id, assertion, "assertion")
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
