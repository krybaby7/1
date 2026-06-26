from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .models import (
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


@dataclass(frozen=True)
class Corpus:
    source_works: dict[str, SourceWork]
    entities: dict[str, Entity]
    witnesses: dict[str, Witness]
    passages: dict[str, Passage]
    claims: dict[str, Claim]
    assertions: dict[str, Assertion]


def _read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _read_json_list(path: Path) -> list[tuple[int, dict[str, Any]]]:
    data = _read_json(path)
    if not isinstance(data, list):
        raise ValueError(f"{path}: expected list")
    rows: list[tuple[int, dict[str, Any]]] = []
    for row_number, row in enumerate(data, start=1):
        if not isinstance(row, dict):
            raise ValueError(f"{path} row {row_number}: expected object")
        rows.append((row_number, row))
    return rows


def _read_jsonl(path: Path) -> list[tuple[int, dict[str, Any]]]:
    rows: list[tuple[int, dict[str, Any]]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            stripped = line.strip()
            if stripped:
                try:
                    row = json.loads(stripped)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"invalid JSONL in {path} line {line_number}: {exc}") from exc
                if not isinstance(row, dict):
                    raise ValueError(f"{path} line {line_number}: expected object")
                rows.append((line_number, row))
    return rows


def _required_field(row: dict[str, Any], field_name: str, context: str) -> Any:
    if field_name not in row:
        raise ValueError(f"{context}: missing required field {field_name}")
    return row[field_name]


def _required_str(row: dict[str, Any], field_name: str, context: str) -> str:
    value = _required_field(row, field_name, context)
    if not isinstance(value, str):
        raise ValueError(f"{context}: field {field_name} expected string")
    return value


def _optional_str(row: dict[str, Any], field_name: str, context: str) -> str:
    value = row.get(field_name, "")
    if not isinstance(value, str):
        raise ValueError(f"{context}: field {field_name} expected string")
    return value


def _required_object(row: dict[str, Any], field_name: str, context: str) -> dict[str, Any]:
    value = _required_field(row, field_name, context)
    if not isinstance(value, dict):
        raise ValueError(f"{context}: field {field_name} expected object")
    return value


def _required_str_list(row: dict[str, Any], field_name: str, context: str) -> list[str]:
    value = _required_field(row, field_name, context)
    if not isinstance(value, list):
        raise ValueError(f"{context}: field {field_name} expected list")
    if not all(isinstance(item, str) for item in value):
        raise ValueError(f"{context}: field {field_name} expected list of strings")
    return value


def _optional_str_list(row: dict[str, Any], field_name: str, context: str) -> list[str]:
    value = row.get(field_name, [])
    if not isinstance(value, list):
        raise ValueError(f"{context}: field {field_name} expected list")
    if not all(isinstance(item, str) for item in value):
        raise ValueError(f"{context}: field {field_name} expected list of strings")
    return value


def _optional_dict(row: dict[str, Any], field_name: str, context: str) -> dict[str, Any]:
    value = row.get(field_name, {})
    if not isinstance(value, dict):
        raise ValueError(f"{context}: field {field_name} expected object")
    return value


def _enum_field(enum_type: Any, row: dict[str, Any], field_name: str, context: str) -> Any:
    value = _required_field(row, field_name, context)
    try:
        return enum_type(value)
    except ValueError as exc:
        raise ValueError(f"{context}: invalid {field_name} {value!r}") from exc


def _float_field(row: dict[str, Any], field_name: str, context: str) -> float:
    value = _required_field(row, field_name, context)
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{context}: field {field_name} expected number") from exc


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
    for row_number, row in _read_json_list(root_path / "source_works.json"):
        context = f"{root_path / 'source_works.json'} row {row_number}"
        source_work = SourceWork(
            id=_required_str(row, "id", context),
            title=_required_str(row, "title", context),
            author=_required_str(row, "author", context),
            author_date=_required_str(row, "author_date", context),
            language=_required_str(row, "language", context),
            genre=_required_str(row, "genre", context),
            family=_enum_field(SourceFamily, row, "family", context),
            metadata=_optional_dict(row, "metadata", context),
        )
        _insert_unique(source_works, source_work.id, source_work, "source work")

    entities: dict[str, Entity] = {}
    entities_path = root_path / "entities.json"
    if entities_path.exists():
        for row_number, row in _read_json_list(entities_path):
            context = f"{entities_path} row {row_number}"
            entity = Entity(
                id=_required_str(row, "id", context),
                label=_required_str(row, "label", context),
                entity_type=_enum_field(EntityType, row, "entity_type", context),
                aliases=list(_optional_str_list(row, "aliases", context)),
                metadata=_optional_dict(row, "metadata", context),
            )
            _insert_unique(entities, entity.id, entity, "entity")

    witnesses: dict[str, Witness] = {}
    for row_number, row in _read_json_list(root_path / "witnesses.json"):
        context = f"{root_path / 'witnesses.json'} row {row_number}"
        witness = Witness(
            id=_required_str(row, "id", context),
            source_work_id=_required_str(row, "source_work_id", context),
            label=_required_str(row, "label", context),
            language=_required_str(row, "language", context),
            version=_optional_str(row, "version", context),
            metadata=_optional_dict(row, "metadata", context),
        )
        _insert_unique(witnesses, witness.id, witness, "witness")

    passages: dict[str, Passage] = {}
    for line_number, row in _read_jsonl(root_path / "passages.jsonl"):
        context = f"{root_path / 'passages.jsonl'} line {line_number}"
        passage = Passage(
            id=_required_str(row, "id", context),
            witness_id=_required_str(row, "witness_id", context),
            text=_required_str(row, "text", context),
            anchors=_optional_dict(row, "anchors", context),
            normalized_text=_optional_str(row, "normalized_text", context),
            metadata=_optional_dict(row, "metadata", context),
        )
        _insert_unique(passages, passage.id, passage, "passage")

    claims: dict[str, Claim] = {}
    assertions: dict[str, Assertion] = {}
    for line_number, row in _read_jsonl(root_path / "assertions.jsonl"):
        context = f"{root_path / 'assertions.jsonl'} line {line_number}"
        claim_row = _required_object(row, "claim", context)
        claim_context = f"{context} claim"
        claim = Claim(
            id=_required_str(claim_row, "id", claim_context),
            text=_required_str(claim_row, "text", claim_context),
            subject_ids=list(_required_str_list(claim_row, "subject_ids", claim_context)),
            predicate=_required_str(claim_row, "predicate", claim_context),
            object_ids=list(_optional_str_list(claim_row, "object_ids", claim_context)),
            qualifiers=_optional_dict(claim_row, "qualifiers", claim_context),
        )
        _insert_claim(claims, claim)
        assertion = Assertion(
            id=_required_str(row, "id", context),
            passage_id=_required_str(row, "passage_id", context),
            claim_id=claim.id,
            assertion_type=_enum_field(AssertionType, row, "assertion_type", context),
            confidence=_float_field(row, "confidence", context),
            extraction_method=_required_str(row, "extraction_method", context),
            review_status=_enum_field(ReviewStatus, row, "review_status", context),
            notes=_optional_str(row, "notes", context),
        )
        _insert_unique(assertions, assertion.id, assertion, "assertion")
    _validate_references(source_works, witnesses, passages, claims, assertions)
    return Corpus(source_works, entities, witnesses, passages, claims, assertions)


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
