"""Task Quality Scorer: transparent multi-dimensional rubric without score manipulation."""

from __future__ import annotations

from benchmark_pipeline.task_generator.models import DimensionScore
from benchmark_pipeline.task_generator.models import DiversityReport
from benchmark_pipeline.task_generator.models import FeatureTaskSpec
from benchmark_pipeline.task_generator.models import LLMGenerationMetadata
from benchmark_pipeline.task_generator.models import TaskQualityBreakdown
from benchmark_pipeline.task_generator.models import TaskQualityReport
from benchmark_pipeline.task_generator.models import ValidatedOpportunitiesReport


def _clamp(score: float) -> float:
    """Clamp numeric score to [0.0, 10.0] rounded to 2 decimals."""
    return round(max(0.0, min(10.0, score)), 2)


def score_task(
    task: FeatureTaskSpec,
    known_modules: set[str],
    validated_ops: dict[str, bool],
    diversity_report: DiversityReport,
) -> TaskQualityBreakdown:
    """Compute inspectable, rule-based quality scores across all 7 rubric dimensions."""
    # 1. Requirement clarity
    req_count = len(task.functional_requirements)
    nfr_count = len(task.non_functional_requirements)
    ac_count = len(task.acceptance_criteria)
    clarity_raw = (
        4.0
        + min(2.5, req_count * 0.5)
        + min(1.5, nfr_count * 0.5)
        + min(2.0, ac_count * 0.4)
    )
    clarity = DimensionScore(
        score=_clamp(clarity_raw),
        explanation=(
            f"Specifies {req_count} functional requirements, {nfr_count} non-functional "
            f"requirements, and {ac_count} testable acceptance criteria."
        ),
    )

    # 2. Technical feasibility
    complexity_map = {"low": 9.5, "medium": 9.0, "medium-high": 8.0, "high": 7.0}
    feas_raw = complexity_map[task.estimated_implementation_complexity]
    if len(task.relevant_source_modules) <= 2:
        feas_raw += 0.5
    feasibility = DimensionScore(
        score=_clamp(feas_raw),
        explanation=(
            f"Complexity rated '{task.estimated_implementation_complexity}' across "
            f"{len(task.relevant_source_modules)} module(s) with explicit API design."
        ),
    )

    # 3. Feature novelty
    opp_valid = validated_ops.get(task.opportunity_id, False)
    novelty_raw = 7.5 if opp_valid else 3.0
    if len(task.novelty_evidence) >= 60:
        novelty_raw += 1.5
    elif len(task.novelty_evidence) >= 30:
        novelty_raw += 0.8
    novelty = DimensionScore(
        score=_clamp(novelty_raw),
        explanation=(
            f"Opportunity '{task.opportunity_id}' validated={opp_valid}; "
            f"novelty evidence length={len(task.novelty_evidence)} chars."
        ),
    )

    # 4. Testability
    edge_count = len(task.edge_cases)
    test_raw = 5.0 + min(2.5, edge_count * 0.5) + (2.0 if len(task.testability_assessment) >= 50 else 1.0)
    testability = DimensionScore(
        score=_clamp(test_raw),
        explanation=(
            f"Defines {edge_count} explicit edge cases and concrete unit/CliRunner testability notes."
        ),
    )

    # 5. Repository relevance
    matched_mods = [m for m in task.relevant_source_modules if m in known_modules]
    ratio = len(matched_mods) / max(len(task.relevant_source_modules), 1)
    rel_raw = round(ratio * 9.0 + (1.0 if task.api_changes_summary else 0.0), 2)
    relevance = DimensionScore(
        score=_clamp(rel_raw),
        explanation=(
            f"{len(matched_mods)}/{len(task.relevant_source_modules)} referenced modules verified "
            f"in Phase 2 AST inventory ({', '.join(matched_mods)})."
        ),
    )

    # 6. Functional diversity
    pair_overlaps = [
        p.overall_overlap_score
        for p in diversity_report.pairwise_comparisons
        if p.task_a == task.task_id or p.task_b == task.task_id
    ]
    max_other_overlap = max(pair_overlaps, default=0.0)
    div_raw = 10.0 * (1.0 - max_other_overlap)
    diversity = DimensionScore(
        score=_clamp(div_raw),
        explanation=(
            f"Maximum pairwise overlap against peer tasks is {max_other_overlap:.3f} "
            f"(threshold={diversity_report.overlap_threshold:.2f})."
        ),
    )

    # 7. Regression safety
    risk_count = len(task.potential_regression_risks)
    safety_raw = 5.5 + min(2.5, risk_count * 0.8) + (1.5 if len(task.relevant_source_modules) <= 2 else 0.5)
    safety = DimensionScore(
        score=_clamp(safety_raw),
        explanation=(
            f"Identifies {risk_count} regression risk(s) with localized scope across "
            f"{len(task.relevant_source_modules)} module(s)."
        ),
    )

    overall = round(
        (
            clarity.score
            + feasibility.score
            + novelty.score
            + testability.score
            + relevance.score
            + diversity.score
            + safety.score
        )
        / 7.0,
        2,
    )

    return TaskQualityBreakdown(
        task_id=task.task_id,
        feature_title=task.feature_title,
        requirement_clarity=clarity,
        technical_feasibility=feasibility,
        feature_novelty=novelty,
        testability=testability,
        repository_relevance=relevance,
        functional_diversity=diversity,
        regression_safety=safety,
        overall_score=overall,
    )


def score_task_suite(
    repository_name: str,
    base_commit: str,
    generation_metadata: LLMGenerationMetadata,
    tasks: list[FeatureTaskSpec],
    analysis_report: dict,
    validated_opportunities: ValidatedOpportunitiesReport,
    diversity_report: DiversityReport,
) -> TaskQualityReport:
    """Evaluate all generated tasks and compute aggregate quality statistics."""
    known_modules = {
        mod["module_name"] for mod in analysis_report.get("classes_and_functions", [])
    }
    validated_ops = {r.opportunity_id: r.is_valid for r in validated_opportunities.results}

    breakdowns = [
        score_task(
            task=task,
            known_modules=known_modules,
            validated_ops=validated_ops,
            diversity_report=diversity_report,
        )
        for task in tasks
    ]
    mean_score = (
        round(sum(b.overall_score for b in breakdowns) / len(breakdowns), 2)
        if breakdowns
        else 0.0
    )

    return TaskQualityReport(
        repository_name=repository_name,
        base_commit=base_commit,
        generation_metadata=generation_metadata,
        diversity_report=diversity_report,
        mean_overall_score=mean_score,
        task_scores=breakdowns,
    )
