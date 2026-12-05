"""Task Diversity Engine: detects functional overlap and enforces task distinctiveness."""

from __future__ import annotations

import re

from benchmark_pipeline.task_generator.models import DiversityReport
from benchmark_pipeline.task_generator.models import FeatureTaskSpec
from benchmark_pipeline.task_generator.models import RejectedDuplicateRecord
from benchmark_pipeline.task_generator.models import TaskPairOverlap

STOPWORDS: frozenset[str] = frozenset(
    {
        "the", "and", "for", "with", "that", "this", "from", "into", "when", "must",
        "should", "will", "have", "each", "also", "only", "without", "using", "based",
        "click", "command", "option", "parameter", "feature", "value", "values", "support",
        "return", "returns", "raise", "raises", "error", "existing", "behavior", "new",
    }
)


def _tokenize(text: str) -> set[str]:
    """Normalize text into meaningful lowercase alphanumeric tokens."""
    tokens = re.findall(r"[a-z0-9_]+", text.lower())
    return {t for t in tokens if len(t) > 2 and t not in STOPWORDS}


def _jaccard(a: set[str], b: set[str]) -> float:
    """Compute Jaccard similarity in [0.0, 1.0]."""
    if not a and not b:
        return 0.0
    union = a | b
    if not union:
        return 0.0
    return round(len(a & b) / len(union), 4)


def compare_task_pair(
    task_a: FeatureTaskSpec,
    task_b: FeatureTaskSpec,
    overlap_threshold: float = 0.45,
) -> TaskPairOverlap:
    """Compare two FeatureTaskSpec objects across five functional dimensions."""
    core_sim = _jaccard(
        _tokenize(f"{task_a.feature_title} {task_a.problem_statement} {task_a.expected_behavior}"),
        _tokenize(f"{task_b.feature_title} {task_b.problem_statement} {task_b.expected_behavior}"),
    )
    interaction_sim = _jaccard(
        _tokenize(task_a.user_interaction_surface),
        _tokenize(task_b.user_interaction_surface),
    )
    api_sim = _jaccard(
        _tokenize(" ".join(task_a.api_changes_summary)),
        _tokenize(" ".join(task_b.api_changes_summary)),
    )
    arch_modules_a = set(task_a.relevant_source_modules) | _tokenize(task_a.internal_architecture_impact)
    arch_modules_b = set(task_b.relevant_source_modules) | _tokenize(task_b.internal_architecture_impact)
    arch_sim = _jaccard(arch_modules_a, arch_modules_b)
    criteria_sim = _jaccard(
        _tokenize(" ".join(task_a.acceptance_criteria)),
        _tokenize(" ".join(task_b.acceptance_criteria)),
    )

    overall = round(
        (0.30 * core_sim)
        + (0.20 * interaction_sim)
        + (0.20 * api_sim)
        + (0.20 * arch_sim)
        + (0.10 * criteria_sim),
        4,
    )
    same_opportunity = task_a.opportunity_id == task_b.opportunity_id
    flagged = same_opportunity or overall >= overlap_threshold

    if same_opportunity:
        reason = f"Shares identical opportunity_id ({task_a.opportunity_id})."
    elif flagged:
        reason = (
            f"Weighted functional overlap {overall:.3f} >= threshold {overlap_threshold:.2f} "
            f"(core={core_sim:.2f}, api={api_sim:.2f}, arch={arch_sim:.2f})."
        )
    else:
        reason = (
            f"Distinct functional scope (overall={overall:.3f} < {overlap_threshold:.2f}; "
            f"core={core_sim:.2f}, arch={arch_sim:.2f})."
        )

    return TaskPairOverlap(
        task_a=task_a.task_id,
        task_b=task_b.task_id,
        core_behavior_similarity=core_sim,
        user_interaction_similarity=interaction_sim,
        api_changes_similarity=api_sim,
        architecture_similarity=arch_sim,
        acceptance_criteria_similarity=criteria_sim,
        overall_overlap_score=overall,
        flagged_duplicate=flagged,
        reason=reason,
    )


def evaluate_and_filter_diversity(
    candidates: list[FeatureTaskSpec],
    overlap_threshold: float = 0.45,
) -> tuple[list[FeatureTaskSpec], DiversityReport]:
    """Filter overlapping/duplicate candidates and compute full pairwise diversity report."""
    accepted: list[FeatureTaskSpec] = []
    rejected: list[RejectedDuplicateRecord] = []

    for candidate in candidates:
        conflict: TaskPairOverlap | None = None
        for existing in accepted:
            pair = compare_task_pair(existing, candidate, overlap_threshold=overlap_threshold)
            if pair.flagged_duplicate:
                conflict = pair
                break
        if conflict is not None:
            rejected.append(
                RejectedDuplicateRecord(
                    rejected_task_id=candidate.task_id,
                    conflicting_task_id=conflict.task_a,
                    overall_overlap_score=conflict.overall_overlap_score,
                    reason=conflict.reason,
                )
            )
        else:
            accepted.append(candidate)

    comparisons: list[TaskPairOverlap] = []
    for idx, task_a in enumerate(accepted):
        for task_b in accepted[idx + 1 :]:
            comparisons.append(
                compare_task_pair(task_a, task_b, overlap_threshold=overlap_threshold)
            )

    max_overlap = max((c.overall_overlap_score for c in comparisons), default=0.0)
    mean_overlap = (
        round(sum(c.overall_overlap_score for c in comparisons) / len(comparisons), 4)
        if comparisons
        else 0.0
    )
    diversity_passed = (
        len(accepted) == len(candidates)
        and all(not c.flagged_duplicate for c in comparisons)
    )

    report = DiversityReport(
        overlap_threshold=overlap_threshold,
        total_pairs_evaluated=len(comparisons),
        max_pair_overlap=max_overlap,
        mean_pair_overlap=mean_overlap,
        diversity_passed=diversity_passed,
        rejected_candidates=rejected,
        pairwise_comparisons=comparisons,
    )
    return accepted, report
