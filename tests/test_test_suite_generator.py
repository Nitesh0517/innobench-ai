"""Unit and integration tests for Phase 5 Automated Test Generation Engine."""

from __future__ import annotations

from pathlib import Path

import pytest

from benchmark_pipeline.ref_implementer.context_retriever import read_generated_tasks
from benchmark_pipeline.test_suite_generator.pipeline import TestGenerationPipeline
from benchmark_pipeline.test_suite_generator.requirement_analyzer import analyze_task_requirements

REPO_ROOT = Path(__file__).resolve().parents[1]
CLICK_BASELINE = REPO_ROOT / "baselines" / "click"
TASKS_JSON = REPO_ROOT / "outputs" / "task_generation" / "generated_tasks.json"
REFS_DIR = REPO_ROOT / "outputs" / "reference_implementations"


def test_requirement_analyzer_maps_all_acceptance_criteria() -> None:
    """Every acceptance criterion across all 5 tasks maps to at least one test and 7 categories."""
    if not TASKS_JSON.is_file():
        pytest.skip("Phase 3 generated_tasks.json required")

    bundle = read_generated_tasks(TASKS_JSON)
    for task in bundle.tasks:
        analysis, scenarios = analyze_task_requirements(task)
        assert len(analysis.acceptance_criteria_mappings) == len(task.acceptance_criteria)
        assert all(len(m.mapped_test_ids) >= 1 for m in analysis.acceptance_criteria_mappings)
        categories = {s.validation_category for s in scenarios}
        assert len(categories) == 7


@pytest.mark.skipif(
    not (CLICK_BASELINE.is_dir() and TASKS_JSON.is_file() and REFS_DIR.is_dir()),
    reason="Phase 1-4 outputs required",
)
def test_phase5_end_to_end_validation_mutation_and_reproducibility(tmp_path: Path) -> None:
    """Runs baseline fail, reference pass, regression pass, mutation detection, and reproducibility."""
    pipeline = TestGenerationPipeline()
    out1 = tmp_path / "tests_run1"
    out2 = tmp_path / "tests_run2"

    vals1, muts1, qual1, files1 = pipeline.run(
        repo_path=CLICK_BASELINE,
        tasks_json_path=TASKS_JSON,
        refs_dir=REFS_DIR,
        output_dir=out1,
    )
    _, _, qual2, files2 = pipeline.run(
        repo_path=CLICK_BASELINE,
        tasks_json_path=TASKS_JSON,
        refs_dir=REFS_DIR,
        output_dir=out2,
    )

    assert len(vals1) == 5
    assert len(muts1) == 5
    assert qual1.all_validations_passed is True
    assert qual1.all_mutations_detected is True
    assert qual1.mean_overall_score >= 9.0

    for val, mut in zip(vals1, muts1):
        assert val.syntax_valid is True
        assert val.all_fail_to_pass_failed_on_baseline is True
        assert val.all_fail_to_pass_passed_on_reference is True
        assert val.all_pass_to_pass_passed_both is True
        assert val.baseline_git_clean is True
        assert val.validation_passed is True
        assert mut.mutations_detected == mut.total_mutations
        assert mut.total_mutations == 2

    # Deterministic artifacts must be byte-for-byte identical across runs
    assert qual1.model_dump() == qual2.model_dump()
    for key, path1 in files1.items():
        if key.endswith("_validation"):
            continue
        assert path1.read_bytes() == files2[key].read_bytes()
