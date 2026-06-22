from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .repository import Corpus
from .retrieval_eval import (
    RetrievalBenchmarkCase,
    RetrievalCaseResult,
    RetrievalEvalReport,
    default_badr_retrieval_cases,
    evaluate_retrieval,
)


BASELINE_MODE = "none"


@dataclass(frozen=True)
class RetrievalCaseComparison:
    case_id: str
    question: str
    passed: bool
    baseline_passed: bool
    mode_passed: bool
    selected_assertions_added: list[str]
    selected_assertions_removed: list[str]
    candidate_assertions_added: list[str]
    candidate_assertions_removed: list[str]
    selected_assertion_count_delta: int
    candidate_count_delta: int
    source_work_count_delta: int
    source_family_count_delta: int
    selected_vector_route_summary: dict[str, int]
    candidate_vector_route_summary: dict[str, int]
    vector_route_contribution: dict[str, int]
    prompt_char_count_delta: int
    failures: list[str]

    def to_dict(self) -> dict[str, object]:
        return {
            "case_id": self.case_id,
            "question": self.question,
            "passed": self.passed,
            "baseline_passed": self.baseline_passed,
            "mode_passed": self.mode_passed,
            "selected_assertions_added": self.selected_assertions_added,
            "selected_assertions_removed": self.selected_assertions_removed,
            "candidate_assertions_added": self.candidate_assertions_added,
            "candidate_assertions_removed": self.candidate_assertions_removed,
            "selected_assertion_count_delta": self.selected_assertion_count_delta,
            "candidate_count_delta": self.candidate_count_delta,
            "source_work_count_delta": self.source_work_count_delta,
            "source_family_count_delta": self.source_family_count_delta,
            "selected_vector_route_summary": self.selected_vector_route_summary,
            "candidate_vector_route_summary": self.candidate_vector_route_summary,
            "vector_route_contribution": self.vector_route_contribution,
            "prompt_char_count_delta": self.prompt_char_count_delta,
            "failures": self.failures,
        }


@dataclass(frozen=True)
class RetrievalModeComparisonReport:
    mode: str
    baseline_mode: str
    cases: list[RetrievalCaseComparison]

    @property
    def passed(self) -> bool:
        return all(case.passed for case in self.cases)

    @property
    def case_count(self) -> int:
        return len(self.cases)

    @property
    def passed_count(self) -> int:
        return sum(1 for case in self.cases if case.passed)

    @property
    def failed_count(self) -> int:
        return self.case_count - self.passed_count

    def to_dict(self) -> dict[str, object]:
        return {
            "mode": self.mode,
            "baseline_mode": self.baseline_mode,
            "passed": self.passed,
            "case_count": self.case_count,
            "passed_count": self.passed_count,
            "failed_count": self.failed_count,
            "cases": [case.to_dict() for case in self.cases],
        }


@dataclass(frozen=True)
class RetrievalComparisonReport:
    baseline_mode: str
    mode_reports: list[RetrievalModeComparisonReport]

    @property
    def passed(self) -> bool:
        return all(mode_report.passed for mode_report in self.mode_reports)

    @property
    def mode_count(self) -> int:
        return len(self.mode_reports)

    @property
    def passed_mode_count(self) -> int:
        return sum(1 for mode_report in self.mode_reports if mode_report.passed)

    @property
    def failed_mode_count(self) -> int:
        return self.mode_count - self.passed_mode_count

    @property
    def failed_modes(self) -> list[str]:
        return [mode_report.mode for mode_report in self.mode_reports if not mode_report.passed]

    def to_dict(self) -> dict[str, object]:
        return {
            "passed": self.passed,
            "baseline_mode": self.baseline_mode,
            "mode_count": self.mode_count,
            "passed_mode_count": self.passed_mode_count,
            "failed_mode_count": self.failed_mode_count,
            "failed_modes": self.failed_modes,
            "mode_reports": [mode_report.to_dict() for mode_report in self.mode_reports],
        }


def compare_retrieval_modes(
    corpus: Corpus,
    modes: Iterable[str] | str,
    cases: Iterable[RetrievalBenchmarkCase] | None = None,
) -> RetrievalComparisonReport:
    normalized_modes = _normalized_modes(modes)
    benchmark_cases = list(default_badr_retrieval_cases() if cases is None else cases)
    reports = {
        mode: evaluate_retrieval(corpus, benchmark_cases, vector_mode=mode)
        for mode in normalized_modes
    }
    baseline_report = reports[BASELINE_MODE]
    return RetrievalComparisonReport(
        baseline_mode=BASELINE_MODE,
        mode_reports=[
            _mode_comparison_report(
                mode=mode,
                baseline_report=baseline_report,
                mode_report=reports[mode],
            )
            for mode in normalized_modes
        ],
    )


def render_retrieval_comparison_report(report: RetrievalComparisonReport) -> str:
    lines = [
        "# Retrieval Mode Comparison",
        "",
        f"Baseline: {report.baseline_mode}",
        f"Overall: {'PASS' if report.passed else 'FAIL'}",
        f"Modes: {report.passed_mode_count}/{report.mode_count} passed",
        "",
    ]
    for mode_report in report.mode_reports:
        lines.extend(
            [
                f"## {mode_report.mode}: {'PASS' if mode_report.passed else 'FAIL'}",
                f"Cases: {mode_report.passed_count}/{mode_report.case_count} passed",
                "",
            ]
        )
        for case in mode_report.cases:
            lines.extend(
                [
                    f"### {case.case_id}: {'PASS' if case.passed else 'FAIL'}",
                    f"Selected assertion delta: +{len(case.selected_assertions_added)}/-{len(case.selected_assertions_removed)}",
                    f"Candidate assertion delta: +{len(case.candidate_assertions_added)}/-{len(case.candidate_assertions_removed)}",
                    "Source diversity delta: "
                    f"source works {case.source_work_count_delta:+d}, "
                    f"families {case.source_family_count_delta:+d}",
                    f"Vector selected routes: {_format_summary(case.selected_vector_route_summary)}",
                    f"Vector candidate routes: {_format_summary(case.candidate_vector_route_summary)}",
                    f"Prompt characters delta: {case.prompt_char_count_delta:+d}",
                ]
            )
            if case.failures:
                lines.append("Failures:")
                lines.extend(f"- {failure}" for failure in case.failures)
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _mode_comparison_report(
    *,
    mode: str,
    baseline_report: RetrievalEvalReport,
    mode_report: RetrievalEvalReport,
) -> RetrievalModeComparisonReport:
    baseline_by_case = {result.case_id: result for result in baseline_report.results}
    return RetrievalModeComparisonReport(
        mode=mode,
        baseline_mode=BASELINE_MODE,
        cases=[
            _case_comparison(
                baseline=baseline_by_case[result.case_id],
                mode_result=result,
            )
            for result in mode_report.results
        ],
    )


def _case_comparison(
    *,
    baseline: RetrievalCaseResult,
    mode_result: RetrievalCaseResult,
) -> RetrievalCaseComparison:
    selected_added, selected_removed = _set_delta(
        baseline.selected_assertion_ids,
        mode_result.selected_assertion_ids,
    )
    candidate_added, candidate_removed = _set_delta(
        baseline.candidate_assertion_ids,
        mode_result.candidate_assertion_ids,
    )
    candidate_vector_routes = _vector_routes(mode_result.candidate_route_summary)
    return RetrievalCaseComparison(
        case_id=mode_result.case_id,
        question=mode_result.question,
        passed=mode_result.passed,
        baseline_passed=baseline.passed,
        mode_passed=mode_result.passed,
        selected_assertions_added=selected_added,
        selected_assertions_removed=selected_removed,
        candidate_assertions_added=candidate_added,
        candidate_assertions_removed=candidate_removed,
        selected_assertion_count_delta=(
            len(mode_result.selected_assertion_ids) - len(baseline.selected_assertion_ids)
        ),
        candidate_count_delta=mode_result.candidate_count - baseline.candidate_count,
        source_work_count_delta=mode_result.source_work_count - baseline.source_work_count,
        source_family_count_delta=mode_result.source_family_count - baseline.source_family_count,
        selected_vector_route_summary=_vector_routes(mode_result.route_summary),
        candidate_vector_route_summary=candidate_vector_routes,
        vector_route_contribution=candidate_vector_routes,
        prompt_char_count_delta=mode_result.prompt_char_count - baseline.prompt_char_count,
        failures=mode_result.failures,
    )


def _normalized_modes(modes: Iterable[str] | str) -> list[str]:
    if isinstance(modes, str):
        raw_modes = modes.split(",")
    else:
        raw_modes = list(modes)
    normalized: list[str] = []
    for raw_mode in raw_modes:
        mode = raw_mode.strip().lower()
        if not mode or mode in normalized:
            continue
        normalized.append(mode)
    if BASELINE_MODE in normalized:
        normalized.remove(BASELINE_MODE)
    return [BASELINE_MODE, *normalized]


def _set_delta(baseline_values: Iterable[str], mode_values: Iterable[str]) -> tuple[list[str], list[str]]:
    baseline_set = set(baseline_values)
    mode_set = set(mode_values)
    return sorted(mode_set - baseline_set), sorted(baseline_set - mode_set)


def _vector_routes(route_summary: dict[str, int]) -> dict[str, int]:
    return {
        route: count
        for route, count in sorted(route_summary.items())
        if route.startswith("vector_")
    }


def _format_summary(summary: dict[str, int]) -> str:
    if not summary:
        return "none"
    return ", ".join(f"{key}={value}" for key, value in sorted(summary.items()))
