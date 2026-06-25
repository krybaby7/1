from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from .agent import ResearchAgent
from .llm import (
    LLMConfigurationError,
    LLMGroundingValidationError,
    LLMRuntimeError,
    LLMTruncationError,
    configured_llm_client,
    draft_grounded_answer,
    render_llm_draft,
)
from .models import SourceScope
from .render import render_response
from .repository import load_corpus
from .retrieval import VectorRetrievalConfigurationError
from .retrieval_compare import compare_retrieval_modes, render_retrieval_comparison_report
from .retrieval_eval import badr_retrieval_cases, evaluate_retrieval, render_retrieval_eval_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ihde", description="Islamic History Discovery Engine MVP")
    subparsers = parser.add_subparsers(dest="command", required=True)

    summary = subparsers.add_parser("summary", help="Show corpus summary")
    summary.add_argument("--corpus", default="data/badr")

    ask = subparsers.add_parser("ask", help="Ask a grounded research question")
    ask.add_argument("--corpus", default="data/badr")
    ask.add_argument("--llm", action="store_true", help="Draft an optional LLM answer from selected evidence")
    ask.add_argument(
        "--source-scope",
        choices=tuple(scope.value for scope in SourceScope),
        default=None,
    )
    ask.add_argument("question")

    eval_retrieval = subparsers.add_parser("eval-retrieval", help="Run deterministic retrieval benchmark cases")
    eval_retrieval.add_argument("--corpus", default="data/badr")
    eval_retrieval.add_argument(
        "--vector-mode",
        choices=("tfidf", "none", "embedding"),
        default=None,
        help="Vector retrieval mode for the benchmark comparison",
    )
    eval_retrieval.add_argument(
        "--case-set",
        choices=("default", "semantic", "all"),
        default="default",
        help="Retrieval benchmark case set",
    )
    eval_retrieval.add_argument("--json", action="store_true", help="Render the retrieval report as JSON")

    compare_retrieval = subparsers.add_parser(
        "compare-retrieval",
        help="Compare retrieval benchmark results across vector modes",
    )
    compare_retrieval.add_argument("--corpus", default="data/badr")
    compare_retrieval.add_argument(
        "--modes",
        default="none,tfidf",
        help="Comma-separated vector retrieval modes to compare against none",
    )
    compare_retrieval.add_argument(
        "--case-set",
        choices=("default", "semantic", "all"),
        default="default",
        help="Retrieval benchmark case set",
    )
    compare_retrieval.add_argument("--json", action="store_true", help="Render the comparison report as JSON")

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
        try:
            agent = ResearchAgent.from_corpus(corpus)
        except VectorRetrievalConfigurationError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        source_scope = SourceScope(args.source_scope) if args.source_scope else None
        response = agent.answer(args.question, source_scope=source_scope)
        if args.llm and response.output_type != "clarification_required":
            try:
                client = configured_llm_client()
            except LLMConfigurationError as exc:
                print(str(exc), file=sys.stderr)
                return 1
            if client is not None:
                try:
                    draft = draft_grounded_answer(args.question, response, corpus, client)
                    print(render_llm_draft(draft))
                except LLMTruncationError:
                    try:
                        print(render_response(response, corpus))
                    except ValueError as exc:
                        print(str(exc), file=sys.stderr)
                        return 1
                    print("LLM draft truncated; rendered deterministic response instead.", file=sys.stderr)
                    return 0
                except LLMGroundingValidationError:
                    try:
                        print(render_response(response, corpus))
                    except ValueError as exc:
                        print(str(exc), file=sys.stderr)
                        return 1
                    print(
                        "LLM draft failed grounding validation; rendered deterministic response instead.",
                        file=sys.stderr,
                    )
                    return 0
                except (ValueError, LLMRuntimeError) as exc:
                    print(str(exc), file=sys.stderr)
                    return 1
                return 0
        try:
            rendered = render_response(response, corpus)
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        print(rendered)
        return 0

    if args.command == "eval-retrieval":
        try:
            report = evaluate_retrieval(
                corpus,
                cases=badr_retrieval_cases(args.case_set),
                vector_mode=args.vector_mode,
            )
        except VectorRetrievalConfigurationError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps(report.to_dict(), indent=2, sort_keys=True))
        else:
            rendered = render_retrieval_eval_report(report)
            print(rendered, end="" if rendered.endswith("\n") else "\n")
        return 0 if report.passed else 1

    if args.command == "compare-retrieval":
        try:
            report = compare_retrieval_modes(
                corpus,
                args.modes,
                badr_retrieval_cases(args.case_set),
            )
        except VectorRetrievalConfigurationError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps(report.to_dict(), indent=2, sort_keys=True))
        else:
            rendered = render_retrieval_comparison_report(report)
            print(rendered, end="" if rendered.endswith("\n") else "\n")
        return 0 if report.passed else 1

    parser.error(f"unsupported command {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
