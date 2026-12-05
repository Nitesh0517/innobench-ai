"""Module 7: Transparent Test Quality Scorer."""

from __future__ import annotations

from benchmark_pipeline.test_suite_generator.models import ScoreItem
from benchmark_pipeline.test_suite_generator.models import TaskMutationReport
from benchmark_pipeline.test_suite_generator.models import TaskRequirementAnalysis
from benchmark_pipeline.test_suite_generator.models import TaskTestQualityBreakdown
from benchmark_pipeline.test_suite_generator.models import TaskTestValidationReport
from benchmark_pipeline.test_suite_generator.models import TestQualityReport
from benchmark_pipeline.test_suite_generator.models import TestScenarioSpec


def _clamp(value: float) -> float:
    return round(max(0.0, min(10.0, value)), 2)


def score_task_tests(
    req_analysis: TaskRequirementAnalysis,
    scenarios: list[TestScenarioSpec],
    validation: TaskTestValidationReport,
    mutation: TaskMutationReport,
) -> TaskTestQualityBreakdown:
    """Score generated tests across 6 transparent dimensions using real evidence."""
    total_ac = len(req_analysis.acceptance_criteria)
    covered_ac = sum(1 for m in req_analysis.acceptance_criteria_mappings if m.mapped_test_ids)
    ac_ratio = (covered_ac / total_ac) if total_ac else 0.0
    ac_score = ScoreItem(
        score=_clamp(ac_ratio * 10.0),
        explanation=f"{covered_ac}/{total_ac} acceptance criteria mapped to concrete tests.",
    )

    categories = {s.validation_category for s in scenarios}
    edge_count = sum(
        1 for s in scenarios if s.validation_category in {"edge_case", "boundary_value", "invalid_input"}
    )
    edge_score = ScoreItem(
        score=_clamp(min(10.0, 4.0 + len(categories) * 0.6 + edge_count * 0.6)),
        explanation=f"Covers {len(categories)}/7 validation categories with {edge_count} edge/boundary/invalid scenarios.",
    )

    base_score = ScoreItem(
        score=10.0 if validation.all_fail_to_pass_failed_on_baseline else 0.0,
        explanation=(
            f"Untouched baseline feature run: {validation.baseline_feature_run.passed} passed, "
            f"{validation.baseline_feature_run.failed} failed (exit={validation.baseline_feature_run.exit_code})."
        ),
    )

    ref_score = ScoreItem(
        score=10.0 if validation.all_fail_to_pass_passed_on_reference else 0.0,
        explanation=(
            f"Patched reference feature run: {validation.reference_feature_run.passed} passed, "
            f"{validation.reference_feature_run.failed} failed (exit={validation.reference_feature_run.exit_code})."
        ),
    )

    reg_score = ScoreItem(
        score=10.0 if validation.all_pass_to_pass_passed_both else 0.0,
        explanation=(
            f"PASS_TO_PASS regression run: baseline={validation.baseline_regression_run.passed} passed "
            f"(failed={validation.baseline_regression_run.failed}), reference={validation.reference_regression_run.passed} passed "
            f"(failed={validation.reference_regression_run.failed})."
        ),
    )

    mut_score = ScoreItem(
        score=_clamp(mutation.detection_rate * 10.0),
        explanation=f"Detected {mutation.mutations_detected}/{mutation.total_mutations} controlled mutations.",
    )

    overall = round(
        (
            ac_score.score
            + edge_score.score
            + base_score.score
            + ref_score.score
            + reg_score.score
            + mut_score.score
        )
        / 6.0,
        2,
    )

    return TaskTestQualityBreakdown(
        task_id=req_analysis.task_id,
        total_generated_tests=validation.reference_feature_run.passed
        + validation.reference_feature_run.failed,
        acceptance_criteria_coverage=ac_score,
        edge_case_coverage=edge_score,
        baseline_failure_evidence=base_score,
        reference_pass_evidence=ref_score,
        regression_safety=reg_score,
        mutation_detection=mut_score,
        overall_score=overall,
    )


def build_test_quality_report(
    repository_name: str,
    base_commit: str,
    breakdowns: list[TaskTestQualityBreakdown],
    validations: list[TaskTestValidationReport],
    mutations: list[TaskMutationReport],
) -> TestQualityReport:
    """Build consolidated Phase 5 TestQualityReport."""
    mean_score = (
        round(sum(b.overall_score for b in breakdowns) / len(breakdowns), 2)
        if breakdowns
        else 0.0
    )
    total_tests = sum(b.total_generated_tests for b in breakdowns)
    return TestQualityReport(
        repository_name=repository_name,
        base_commit=base_commit,
        total_tasks=len(breakdowns),
        total_generated_tests=total_tests,
        mean_overall_score=mean_score,
        all_validations_passed=all(v.validation_passed for v in validations),
        all_mutations_detected=all(m.all_mutations_detected for m in mutations),
        task_scores=breakdowns,
    )
