from __future__ import annotations

import argparse
import sys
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
    corpus_path = Path(args.corpus)
    try:
        corpus = load_corpus(corpus_path)
    except (OSError, ValueError) as exc:
        print(f"failed to load corpus {args.corpus}: {exc}", file=sys.stderr)
        return 1

    if args.command == "summary":
        print(f"Source works: {len(corpus.source_works)}")
        print(f"Entities: {len(corpus.entities)}")
        print(f"Witnesses: {len(corpus.witnesses)}")
        print(f"Passages: {len(corpus.passages)}")
        print(f"Claims: {len(corpus.claims)}")
        print(f"Assertions: {len(corpus.assertions)}")
        return 0

    if args.command == "ask":
        agent = ResearchAgent.from_corpus(corpus)
        response = agent.answer(args.question)
        try:
            rendered = render_response(response, corpus)
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        print(rendered)
        return 0

    parser.error(f"unsupported command {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
