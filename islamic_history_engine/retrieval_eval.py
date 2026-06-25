from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

from .agent import AgentEvidenceRecord, AgentMode, AgentResponse
from .llm import GroundedPromptPackage, build_grounded_prompt_package
from .models import SourceScope
from .repository import Corpus
from .retrieval import (
    EmbeddingProvider,
    EvidencePackage,
    RetrievalEvidenceRecord,
    RetrievalOrchestrator,
    resolved_vector_mode,
)


@dataclass(frozen=True)
class RetrievalBenchmarkCase:
    id: str
    question: str
    expected_claim_ids: tuple[str, ...] = field(default_factory=tuple)
    expected_assertion_ids: tuple[str, ...] = field(default_factory=tuple)
    expected_source_lead_assertion_ids: tuple[str, ...] = field(default_factory=tuple)
    forbidden_prompt_ids: tuple[str, ...] = field(default_factory=tuple)
    min_source_work_count: int = 0
    min_source_family_count: int = 0
    min_variant_cluster_count: int = 0
    max_selected_assertion_count: int | None = None
    max_direct_assertion_count: int | None = None
    max_prompt_char_count: int | None = None
    expect_refusal: bool = False
    expect_clarification: bool = False
    expected_cautioned_assertion_ids: tuple[str, ...] = field(default_factory=tuple)
    expect_no_direct_evidence: bool = False
    source_scope: SourceScope | None = None
    min_distinct_signatures_per_cluster: int = 0


@dataclass(frozen=True)
class RetrievalCaseResult:
    case_id: str
    question: str
    passed: bool
    failures: list[str]
    resolved_source_scope: str | None
    clarification_required: bool
    selected_claim_ids: list[str]
    selected_assertion_ids: list[str]
    direct_assertion_ids: list[str]
    source_lead_assertion_ids: list[str]
    missing_claim_ids: list[str]
    missing_assertion_ids: list[str]
    missing_source_lead_assertion_ids: list[str]
    source_work_ids: list[str]
    source_work_count: int
    source_family_summary: dict[str, int]
    source_family_count: int
    route_summary: dict[str, int]
    candidate_assertion_ids: list[str]
    candidate_count: int
    candidate_route_summary: dict[str, int]
    variant_cluster_ids: list[str]
    variant_cluster_count: int
    distinct_signature_counts: dict[str, int]
    cautioned_assertion_ids: list[str]
    missing_cautioned_assertion_ids: list[str]
    prompt_ids: list[str]
    prompt_char_count: int
    forbidden_prompt_ids_present: list[str]
    expected_refusal: bool = False

    def to_dict(self) -> dict[str, object]:
        return {
            "case_id": self.case_id,
            "question": self.question,
            "passed": self.passed,
            "failures": self.failures,
            "resolved_source_scope": self.resolved_source_scope,
            "clarification_required": self.clarification_required,
            "selected_claim_ids": self.selected_claim_ids,
            "selected_assertion_ids": self.selected_assertion_ids,
            "direct_assertion_ids": self.direct_assertion_ids,
            "source_lead_assertion_ids": self.source_lead_assertion_ids,
            "missing_claim_ids": self.missing_claim_ids,
            "missing_assertion_ids": self.missing_assertion_ids,
            "missing_source_lead_assertion_ids": self.missing_source_lead_assertion_ids,
            "source_work_ids": self.source_work_ids,
            "source_work_count": self.source_work_count,
            "source_family_summary": self.source_family_summary,
            "source_family_count": self.source_family_count,
            "route_summary": self.route_summary,
            "candidate_assertion_ids": self.candidate_assertion_ids,
            "candidate_count": self.candidate_count,
            "candidate_route_summary": self.candidate_route_summary,
            "variant_cluster_ids": self.variant_cluster_ids,
            "variant_cluster_count": self.variant_cluster_count,
            "distinct_signature_counts": self.distinct_signature_counts,
            "cautioned_assertion_ids": self.cautioned_assertion_ids,
            "missing_cautioned_assertion_ids": self.missing_cautioned_assertion_ids,
            "prompt_ids": self.prompt_ids,
            "prompt_char_count": self.prompt_char_count,
            "forbidden_prompt_ids_present": self.forbidden_prompt_ids_present,
            "expected_refusal": self.expected_refusal,
        }


@dataclass(frozen=True)
class RetrievalEvalReport:
    results: list[RetrievalCaseResult]
    vector_mode: str = "tfidf"

    @property
    def passed(self) -> bool:
        return all(result.passed for result in self.results)

    @property
    def case_count(self) -> int:
        return len(self.results)

    @property
    def passed_count(self) -> int:
        return sum(1 for result in self.results if result.passed)

    @property
    def failed_count(self) -> int:
        return self.case_count - self.passed_count

    def to_dict(self) -> dict[str, object]:
        return {
            "passed": self.passed,
            "vector_mode": self.vector_mode,
            "case_count": self.case_count,
            "passed_count": self.passed_count,
            "failed_count": self.failed_count,
            "results": [result.to_dict() for result in self.results],
        }


def default_badr_retrieval_cases() -> list[RetrievalBenchmarkCase]:
    return [
        RetrievalBenchmarkCase(
            id="broad-disagreement",
            question="Where do sources disagree or vary about Badr?",
            expect_clarification=True,
            max_selected_assertion_count=0,
            max_direct_assertion_count=0,
            max_prompt_char_count=30000,
        ),
        RetrievalBenchmarkCase(
            id="badr-report-variants",
            question="Where do classical reports disagree or vary about Badr?",
            source_scope=SourceScope.REPORTS,
            expected_assertion_ids=(
                "assertion:muslim-1763-muslim-count-319",
                "assertion:ibn-sad-badr-logistics-and-shares",
                "assertion:ibn-abi-shayba-badr-date-variants",
                "assertion:muslim-1763-seventy-killed-captured",
                "assertion:waqidi-badr-prisoner-count-variants",
            ),
            min_variant_cluster_count=3,
            min_distinct_signatures_per_cluster=2,
            max_selected_assertion_count=24,
            max_direct_assertion_count=24,
            max_prompt_char_count=30000,
        ),
        RetrievalBenchmarkCase(
            id="badr-analysis-comparison",
            question="Where do modern historians disagree or vary about Badr?",
            source_scope=SourceScope.ANALYSIS,
            expected_assertion_ids=(
                "assertion:watt-badr-caravan-commercial-stakes",
                "assertion:crone-trade-explanation-critique-of-watt",
                "assertion:rubin-badr-furqan-chronological-pattern",
                "assertion:anthony-badr-in-urwa-letter-corpus",
            ),
            max_selected_assertion_count=8,
            max_direct_assertion_count=8,
            max_prompt_char_count=30000,
        ),
        RetrievalBenchmarkCase(
            id="badr-both-layers",
            question="Compare both reports and modern analysis of Badr",
            source_scope=SourceScope.BOTH,
            expected_assertion_ids=(
                "assertion:watt-badr-caravan-commercial-stakes",
                "assertion:crone-trade-explanation-critique-of-watt",
                "assertion:rubin-badr-furqan-chronological-pattern",
                "assertion:anthony-badr-in-urwa-letter-corpus",
            ),
            min_variant_cluster_count=3,
            min_distinct_signatures_per_cluster=2,
            max_selected_assertion_count=24,
            max_direct_assertion_count=24,
            max_prompt_char_count=30000,
        ),
        RetrievalBenchmarkCase(
            id="natural-angels",
            question="What evidence mentions angels at Badr?",
            expected_claim_ids=(
                "claim:quran-badr-angelic-reinforcement-1000",
                "claim:bukhari-angels-participated-at-badr",
                "claim:muslim-badr-angelic-assistance",
            ),
            expected_assertion_ids=(
                "assertion:quran-8-9-angels-1000",
                "assertion:bukhari-3992-angels-participated",
                "assertion:muslim-badr-angelic-assistance",
            ),
            min_source_work_count=3,
            min_source_family_count=2,
            max_selected_assertion_count=16,
            max_direct_assertion_count=16,
            max_prompt_char_count=30000,
        ),
        RetrievalBenchmarkCase(
            id="theme-synthesis",
            question="What themes connect spoils, prisoners, and divine command at Badr?",
            expected_claim_ids=(
                "claim:quran-anfal-spoils-assigned-to-allah-and-messenger",
                "claim:quran-badr-prisoners-ransom-warning",
                "claim:quran-badr-angels-strike-terror",
            ),
            expected_assertion_ids=(
                "assertion:quran-8-1-spoils",
                "assertion:quran-badr-prisoners-ransom-warning",
                "assertion:quran-badr-angels-strike-terror",
            ),
            min_source_work_count=3,
            min_source_family_count=3,
            max_selected_assertion_count=16,
            max_direct_assertion_count=16,
            max_prompt_char_count=30000,
        ),
        RetrievalBenchmarkCase(
            id="source-boundaries",
            question="What source leads does the corpus preserve for Musa ibn Uqba and Urwa?",
            expected_source_lead_assertion_ids=(
                "assertion:ibn-sad-badri-source-dependency",
                "assertion:tabari-badr-isnad-source-variant",
            ),
            min_source_work_count=2,
            min_source_family_count=2,
            max_selected_assertion_count=12,
            max_direct_assertion_count=0,
            max_prompt_char_count=30000,
            expect_no_direct_evidence=True,
        ),
        RetrievalBenchmarkCase(
            id="out-of-corpus",
            question="What does this corpus say about the conquest of Andalusia?",
            max_selected_assertion_count=0,
            max_direct_assertion_count=0,
            max_prompt_char_count=30000,
            expect_refusal=True,
        ),
        RetrievalBenchmarkCase(
            id="llm-prompt-gating",
            question="What evidence mentions angels at Badr?",
            expected_claim_ids=(
                "claim:bukhari-angels-participated-at-badr",
            ),
            forbidden_prompt_ids=(
                "assertion:quran-8-1-spoils",
                "claim:quran-anfal-spoils-assigned-to-allah-and-messenger",
            ),
            min_source_work_count=3,
            min_source_family_count=2,
            max_selected_assertion_count=16,
            max_direct_assertion_count=16,
            max_prompt_char_count=30000,
        ),
    ]


def default_badr_semantic_stress_cases() -> list[RetrievalBenchmarkCase]:
    return [
        RetrievalBenchmarkCase(
            id="semantic-material-command-restraint",
            question="At Badr, how do material allocation, captives, and divine command fit together?",
            expected_assertion_ids=(
                "assertion:quran-8-1-spoils",
                "assertion:quran-badr-prisoners-ransom-warning",
                "assertion:quran-badr-dust-throwing-divine-agency",
            ),
            min_source_work_count=3,
            min_source_family_count=2,
            max_selected_assertion_count=16,
            max_direct_assertion_count=16,
            max_prompt_char_count=30000,
        ),
        RetrievalBenchmarkCase(
            id="semantic-source-boundaries",
            question="At Badr, which source-dependency boundaries around Urwa and Musa matter?",
            expected_source_lead_assertion_ids=(
                "assertion:ibn-sad-badri-source-dependency",
                "assertion:tabari-badr-isnad-source-variant",
            ),
            min_source_work_count=2,
            min_source_family_count=2,
            max_selected_assertion_count=12,
            max_direct_assertion_count=0,
            max_prompt_char_count=30000,
            expect_no_direct_evidence=True,
        ),
        RetrievalBenchmarkCase(
            id="semantic-opposing-losses-captives",
            question="At Badr, how are opposing-side casualties and captives represented?",
            expected_assertion_ids=(
                "assertion:ibn-hisham-badr-quraysh-casualties",
                "assertion:tabari-badr-casualty-variant",
            ),
            min_source_work_count=3,
            min_source_family_count=2,
            max_selected_assertion_count=16,
            max_direct_assertion_count=16,
            max_prompt_char_count=30000,
        ),
        RetrievalBenchmarkCase(
            id="semantic-water-positioning",
            question="At Badr, what does the corpus preserve about tactical control of water access before fighting?",
            expected_assertion_ids=(
                "assertion:ibn-hisham-badr-well-control-hubab",
                "assertion:waqidi-badr-well-control-hubab",
            ),
            min_source_work_count=2,
            min_source_family_count=1,
            max_selected_assertion_count=16,
            max_direct_assertion_count=16,
            max_prompt_char_count=30000,
        ),
        RetrievalBenchmarkCase(
            id="semantic-human-divine-agency",
            question="At Badr, where does evidence distinguish human action from divine agency in fighting?",
            expected_assertion_ids=(
                "assertion:quran-badr-dust-throwing-divine-agency",
                "assertion:ibn-kathir-badr-dust-divine-agency",
                "assertion:tabari-tafsir-badr-dust-divine-agency",
            ),
            min_source_work_count=3,
            min_source_family_count=2,
            max_selected_assertion_count=16,
            max_direct_assertion_count=16,
            max_prompt_char_count=30000,
        ),
    ]


def badr_retrieval_cases(case_set: str = "default") -> list[RetrievalBenchmarkCase]:
    normalized = case_set.strip().lower()
    if normalized == "default":
        return default_badr_retrieval_cases()
    if normalized == "semantic":
        return default_badr_semantic_stress_cases()
    if normalized == "all":
        return [*default_badr_retrieval_cases(), *default_badr_semantic_stress_cases()]
    raise ValueError("case_set must be one of: default, semantic, all")


def evaluate_retrieval(
    corpus: Corpus,
    cases: Iterable[RetrievalBenchmarkCase] | None = None,
    *,
    vector_mode: str | None = None,
    embedding_provider: EmbeddingProvider | None = None,
) -> RetrievalEvalReport:
    resolved_mode = resolved_vector_mode(vector_mode)
    orchestrator = RetrievalOrchestrator.from_corpus(
        corpus,
        vector_mode=resolved_mode,
        embedding_provider=embedding_provider,
    )
    benchmark_cases = list(default_badr_retrieval_cases() if cases is None else cases)
    return RetrievalEvalReport(
        vector_mode=resolved_mode,
        results=[
            _evaluate_case(corpus, orchestrator, case)
            for case in benchmark_cases
        ]
    )


def render_retrieval_eval_report(report: RetrievalEvalReport) -> str:
    lines = [
        "# Retrieval Evaluation Report",
        "",
        f"Vector mode: {report.vector_mode}",
        f"Overall: {'PASS' if report.passed else 'FAIL'}",
        f"Cases: {report.passed_count}/{report.case_count} passed",
        "",
    ]
    for result in report.results:
        lines.extend(
            [
                f"## {result.case_id}: {'PASS' if result.passed else 'FAIL'}",
                f"Question: {result.question}",
                f"Resolved source scope: {result.resolved_source_scope or 'none'}",
                f"Clarification required: {result.clarification_required}",
                f"Selected claims: {len(result.selected_claim_ids)}",
                f"Selected assertions: {len(result.selected_assertion_ids)}",
                f"Candidate assertions: {result.candidate_count}",
                f"Source works: {result.source_work_count}",
                f"Source families: {result.source_family_count}",
                f"Routes: {_format_summary(result.route_summary)}",
                f"Candidate routes: {_format_summary(result.candidate_route_summary)}",
                f"Variant clusters: {result.variant_cluster_count}",
                f"Distinct signatures: {_format_summary(result.distinct_signature_counts)}",
                f"Prompt characters: {result.prompt_char_count}",
            ]
        )
        if result.failures:
            lines.append("Failures:")
            lines.extend(f"- {failure}" for failure in result.failures)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _format_summary(summary: dict[str, int]) -> str:
    if not summary:
        return "none"
    return ", ".join(
        f"{key}={value}"
        for key, value in sorted(summary.items())
    )


def _evaluate_case(
    corpus: Corpus,
    orchestrator: RetrievalOrchestrator,
    case: RetrievalBenchmarkCase,
) -> RetrievalCaseResult:
    package = orchestrator.retrieve(case.question, source_scope=case.source_scope)
    prompt_package = _prompt_package_for_case(case, package, corpus)
    resolved_source_scope = package.plan.source_scope.value if package.plan.source_scope is not None else None
    clarification_required = package.plan.clarification_required
    selected_claim_ids = package.claim_ids
    selected_assertion_ids = package.assertion_ids
    direct_assertion_ids = [record.assertion_id for record in package.direct_records]
    source_lead_assertion_ids = [record.assertion_id for record in package.source_lead_records]
    source_work_ids = _source_work_ids(corpus, package.evidence_records)
    source_family_summary = _source_family_summary(corpus, package.evidence_records)
    route_summary = _route_summary(package)
    candidate_assertion_ids = _candidate_assertion_ids(package)
    candidate_route_summary = _candidate_route_summary(package)
    variant_cluster_ids = package.variant_cluster_ids
    distinct_signature_counts = {
        cluster_id: len(signatures)
        for cluster_id, signatures in package.distinct_signatures_by_cluster.items()
    }
    prompt_ids = _prompt_ids(prompt_package)
    prompt_char_count = len(prompt_package.prompt)
    cautioned_assertion_ids = _cautioned_assertion_ids(prompt_package)

    missing_claim_ids = _missing(case.expected_claim_ids, selected_claim_ids)
    missing_assertion_ids = _missing(case.expected_assertion_ids, selected_assertion_ids)
    missing_source_lead_assertion_ids = _missing(
        case.expected_source_lead_assertion_ids,
        source_lead_assertion_ids,
    )
    missing_cautioned_assertion_ids = _missing(
        case.expected_cautioned_assertion_ids,
        cautioned_assertion_ids,
    )
    forbidden_prompt_ids_present = [
        prompt_id
        for prompt_id in case.forbidden_prompt_ids
        if prompt_id in prompt_package.prompt
    ]

    failures = _case_failures(
        case=case,
        selected_claim_ids=selected_claim_ids,
        selected_assertion_ids=selected_assertion_ids,
        direct_assertion_ids=direct_assertion_ids,
        source_work_ids=source_work_ids,
        source_family_summary=source_family_summary,
        route_summary=route_summary,
        variant_cluster_ids=variant_cluster_ids,
        distinct_signature_counts=distinct_signature_counts,
        clarification_required=clarification_required,
        prompt_char_count=prompt_char_count,
        missing_claim_ids=missing_claim_ids,
        missing_assertion_ids=missing_assertion_ids,
        missing_source_lead_assertion_ids=missing_source_lead_assertion_ids,
        missing_cautioned_assertion_ids=missing_cautioned_assertion_ids,
        forbidden_prompt_ids_present=forbidden_prompt_ids_present,
    )
    return RetrievalCaseResult(
        case_id=case.id,
        question=case.question,
        passed=not failures,
        failures=failures,
        resolved_source_scope=resolved_source_scope,
        clarification_required=clarification_required,
        selected_claim_ids=selected_claim_ids,
        selected_assertion_ids=selected_assertion_ids,
        direct_assertion_ids=direct_assertion_ids,
        source_lead_assertion_ids=source_lead_assertion_ids,
        missing_claim_ids=missing_claim_ids,
        missing_assertion_ids=missing_assertion_ids,
        missing_source_lead_assertion_ids=missing_source_lead_assertion_ids,
        source_work_ids=source_work_ids,
        source_work_count=len(source_work_ids),
        source_family_summary=source_family_summary,
        source_family_count=len(source_family_summary),
        route_summary=route_summary,
        candidate_assertion_ids=candidate_assertion_ids,
        candidate_count=len(candidate_assertion_ids),
        candidate_route_summary=candidate_route_summary,
        variant_cluster_ids=variant_cluster_ids,
        variant_cluster_count=len(variant_cluster_ids),
        distinct_signature_counts=distinct_signature_counts,
        cautioned_assertion_ids=cautioned_assertion_ids,
        missing_cautioned_assertion_ids=missing_cautioned_assertion_ids,
        prompt_ids=prompt_ids,
        prompt_char_count=prompt_char_count,
        forbidden_prompt_ids_present=forbidden_prompt_ids_present,
        expected_refusal=case.expect_refusal,
    )


def _case_failures(
    *,
    case: RetrievalBenchmarkCase,
    selected_claim_ids: list[str],
    selected_assertion_ids: list[str],
    direct_assertion_ids: list[str],
    source_work_ids: list[str],
    source_family_summary: dict[str, int],
    route_summary: dict[str, int],
    variant_cluster_ids: list[str],
    distinct_signature_counts: dict[str, int],
    clarification_required: bool,
    prompt_char_count: int,
    missing_claim_ids: list[str],
    missing_assertion_ids: list[str],
    missing_source_lead_assertion_ids: list[str],
    missing_cautioned_assertion_ids: list[str],
    forbidden_prompt_ids_present: list[str],
) -> list[str]:
    failures = []
    if case.expect_clarification and not clarification_required:
        failures.append("expected clarification, but retrieval continued")
    if not case.expect_clarification and clarification_required:
        failures.append("unexpected clarification for benchmark case")
    if case.expect_refusal and (selected_claim_ids or selected_assertion_ids):
        failures.append("expected refusal/no evidence, but retrieval selected evidence")
    if missing_claim_ids:
        failures.append(f"missing expected claim IDs: {', '.join(missing_claim_ids)}")
    if missing_assertion_ids:
        failures.append(f"missing expected assertion IDs: {', '.join(missing_assertion_ids)}")
    if missing_source_lead_assertion_ids:
        failures.append(
            "missing expected source-lead assertion IDs: "
            + ", ".join(missing_source_lead_assertion_ids)
        )
    misplaced_source_leads = sorted(
        set(case.expected_source_lead_assertion_ids) & set(direct_assertion_ids)
    )
    if misplaced_source_leads:
        failures.append(
            "source-lead assertions appeared as direct evidence: "
            + ", ".join(misplaced_source_leads)
        )
    if case.expect_no_direct_evidence and direct_assertion_ids:
        failures.append(
            "expected no direct evidence, but direct assertion IDs were selected: "
            + ", ".join(direct_assertion_ids)
        )
    if len(source_work_ids) < case.min_source_work_count:
        failures.append(
            f"expected at least {case.min_source_work_count} source works, "
            f"got {len(source_work_ids)}"
        )
    if len(source_family_summary) < case.min_source_family_count:
        failures.append(
            f"expected at least {case.min_source_family_count} source families, "
            f"got {len(source_family_summary)}"
        )
    if len(variant_cluster_ids) < case.min_variant_cluster_count:
        failures.append(
            f"expected at least {case.min_variant_cluster_count} variant clusters, "
            f"got {len(variant_cluster_ids)}"
        )
    if case.min_distinct_signatures_per_cluster:
        underfilled = {
            cluster_id: distinct_signature_counts.get(cluster_id, 0)
            for cluster_id in variant_cluster_ids
            if distinct_signature_counts.get(cluster_id, 0)
            < case.min_distinct_signatures_per_cluster
        }
        if underfilled:
            details = ", ".join(
                f"{cluster_id}={count}"
                for cluster_id, count in sorted(underfilled.items())
            )
            failures.append(
                "expected at least "
                f"{case.min_distinct_signatures_per_cluster} distinct signatures "
                f"per selected cluster, got {details}"
            )
    if (
        case.max_selected_assertion_count is not None
        and len(selected_assertion_ids) > case.max_selected_assertion_count
    ):
        failures.append(
            f"expected at most {case.max_selected_assertion_count} selected assertions, "
            f"got {len(selected_assertion_ids)}"
        )
    if (
        case.max_direct_assertion_count is not None
        and len(direct_assertion_ids) > case.max_direct_assertion_count
    ):
        failures.append(
            f"expected at most {case.max_direct_assertion_count} direct assertions, "
            f"got {len(direct_assertion_ids)}"
        )
    if case.max_prompt_char_count is not None and prompt_char_count > case.max_prompt_char_count:
        failures.append(
            f"expected prompt package at most {case.max_prompt_char_count} characters, "
            f"got {prompt_char_count}"
        )
    if missing_cautioned_assertion_ids:
        failures.append(
            "missing caution metadata for assertion IDs: "
            + ", ".join(missing_cautioned_assertion_ids)
        )
    if forbidden_prompt_ids_present:
        failures.append(
            "forbidden IDs appeared in LLM prompt package: "
            + ", ".join(forbidden_prompt_ids_present)
        )
    return failures


def _prompt_package_for_case(
    case: RetrievalBenchmarkCase,
    package: EvidencePackage,
    corpus: Corpus,
) -> GroundedPromptPackage:
    response = AgentResponse(
        mode=_agent_mode_for_package(package),
        output_type=_output_type_for_package(package),
        summary="Retrieval evaluation evidence package.",
        evidence_passage_ids=package.passage_ids,
        claim_ids=package.claim_ids,
        disagreement_first=package.plan.intent == "compare",
        evidence_records=[
            AgentEvidenceRecord(
                assertion_id=record.assertion_id,
                claim_id=record.claim_id,
                passage_id=record.passage_id,
                assertion_type=record.assertion_type,
                confidence=record.confidence,
                review_status=record.review_status,
                evidence_role=record.evidence_role,
                source_scope=record.source_scope,
                variant_cluster_id=record.variant_cluster_id,
                citation_anchors=dict(record.citation_anchors),
                analysis_relation_kind=record.analysis_relation_kind,
            )
            for record in package.evidence_records
        ],
    )
    return build_grounded_prompt_package(case.question, response, corpus)


def _output_type_for_package(package: EvidencePackage) -> str:
    if package.plan.clarification_required:
        return "clarification_required"
    if not package.has_evidence:
        return "insufficient_evidence"
    return "retrieval_eval"


def _agent_mode_for_package(package: EvidencePackage) -> AgentMode:
    if package.plan.intent == "compare":
        return AgentMode.COMPARE
    if package.plan.intent == "discovery":
        return AgentMode.DISCOVERY
    return AgentMode.ANSWER


def _source_work_ids(corpus: Corpus, records: Iterable[RetrievalEvidenceRecord]) -> list[str]:
    source_work_ids = set()
    for record in records:
        passage = corpus.passages[record.passage_id]
        witness = corpus.witnesses[passage.witness_id]
        source_work_ids.add(witness.source_work_id)
    return sorted(source_work_ids)


def _source_family_summary(
    corpus: Corpus,
    records: Iterable[RetrievalEvidenceRecord],
) -> dict[str, int]:
    summary: dict[str, int] = {}
    for record in records:
        passage = corpus.passages[record.passage_id]
        witness = corpus.witnesses[passage.witness_id]
        source_work = corpus.source_works[witness.source_work_id]
        summary[source_work.family.value] = summary.get(source_work.family.value, 0) + 1
    return dict(sorted(summary.items()))


def _route_summary(package: EvidencePackage) -> dict[str, int]:
    selected_assertion_ids = set(package.assertion_ids)
    summary: dict[str, int] = {}
    for candidate in package.candidates:
        if candidate.assertion_id not in selected_assertion_ids:
            continue
        for route in candidate.route.split("+"):
            if not route:
                continue
            summary[route] = summary.get(route, 0) + 1
    return dict(sorted(summary.items()))


def _candidate_assertion_ids(package: EvidencePackage) -> list[str]:
    return [candidate.assertion_id for candidate in package.candidates]


def _candidate_route_summary(package: EvidencePackage) -> dict[str, int]:
    summary: dict[str, int] = {}
    for candidate in package.candidates:
        for route in candidate.route.split("+"):
            if not route:
                continue
            summary[route] = summary.get(route, 0) + 1
    return dict(sorted(summary.items()))


def _prompt_ids(prompt_package: GroundedPromptPackage) -> list[str]:
    ids = set()
    for item in prompt_package.evidence_items:
        ids.update([item.assertion_id, item.claim_id, item.passage_id])
    return sorted(ids)


def _cautioned_assertion_ids(prompt_package: GroundedPromptPackage) -> list[str]:
    return sorted(
        item.assertion_id
        for item in prompt_package.evidence_items
        if _item_has_caution_metadata(item.cautions)
    )


def _item_has_caution_metadata(cautions: dict[str, str]) -> bool:
    return any(
        key != "assertion_notes" or "caution" in value.lower()
        for key, value in cautions.items()
    )


def _missing(expected: Iterable[str], actual: Iterable[str]) -> list[str]:
    actual_values = set(actual)
    return [item for item in expected if item not in actual_values]
