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
        if limit <= 0:
            return []
        query_terms = _tokens(query)
        if not query_terms:
            return []
        results: list[SearchResult] = []
        for passage in self.corpus.passages.values():
            witness = self.corpus.witnesses[passage.witness_id]
            source_work = self.corpus.source_works[witness.source_work_id]
            if source_families is not None and source_work.family not in source_families:
                continue
            passage_terms = _tokens(" ".join([passage.text, str(passage.metadata.get("topic", ""))]))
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
    terms = set()
    for token in TOKEN_RE.findall(text):
        lowered = token.lower()
        if lowered in stopwords:
            continue
        normalized = _normalize_token(lowered)
        if normalized in stopwords:
            continue
        terms.add(normalized)
    return terms


def _normalize_token(token: str) -> str:
    lowered = token.lower()
    if len(lowered) > 3 and lowered.endswith("s"):
        return lowered[:-1]
    return lowered
