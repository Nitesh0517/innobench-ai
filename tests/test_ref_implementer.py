"""Unit and integration tests for Phase 4 Reference Implementation Generator."""

from __future__ import annotations

from pathlib import Path

import pytest

from benchmark_pipeline.ref_implementer.context_retriever import read_generated_tasks
from benchmark_pipeline.ref_implementer.context_retriever import retrieve_source_context
from benchmark_pipeline.ref_implementer.models import ImplementationPlan
from benchmark_pipeline.ref_implementer.pipeline import ReferenceImplementationPipeline
from benchmark_pipeline.ref_implementer.planner import validate_plan_scope

REPO_ROOT = Path(__file__).resolve().parents[1]
CLICK_BASELINE = REPO_ROOT / "baselines" / "click"
ANALYSIS_DIR = REPO_ROOT / "outputs" / "repository_analysis"
TASKS_JSON = REPO_ROOT / "outputs" / "task_generation" / "generated_tasks.json"


def test_plan_scope_validator_rejects_unrelated_files(tmp_path: Path) -> None:
    """Scope guard flags plans attempting to touch unplanned or new files."""
    if not (CLICK_BASELINE.is_dir() and ANALYSIS_DIR.is_dir() and TASKS_JSON.is_file()):
        pytest.skip("Phase 1-3 outputs required")

    import json

    analysis_report = json.loads(
        (ANALYSIS_DIR / "analysis_report.json").read_text(encoding="utf-8")
    )
    bundle = read_generated_tasks(TASKS_JSON)
    task = bundle.tasks[0]
    context = retrieve_source_context(task, CLICK_BASELINE, analysis_report)

    bad_plan = ImplementationPlan(
        task_id=task.task_id,
        feature_title=task.feature_title,
        base_commit=task.base_commit,
        files_to_modify=["src/click/types.py", "src/click/termui.py"],
        new_files_required=["src/click/extra_new.py"],
    )
    checked = validate_plan_scope(bad_plan, context)
    assert checked.scope_valid is False
    assert "src/click/termui.py" in (checked.scope_rejection_reason or "")
    assert "src/click/extra_new.py" in (checked.scope_rejection_reason or "")


@pytest.mark.skipif(
    not (CLICK_BASELINE.is_dir() and ANALYSIS_DIR.is_dir() and TASKS_JSON.is_file()),
    reason="Phase 1-3 outputs required",
)
def test_reference_pipeline_generates_and_validates_all_five_patches(tmp_path: Path) -> None:
    """All 5 generated patches apply cleanly, compile, import, pass regression tests, and are reproducible."""
    pipeline = ReferenceImplementationPipeline()
    out1 = tmp_path / "refs1"
    out2 = tmp_path / "refs2"

    metas1, vals1, _ = pipeline.run(
        repo_path=CLICK_BASELINE,
        analysis_dir=ANALYSIS_DIR,
        tasks_json_path=TASKS_JSON,
        output_dir=out1,
        provider_name="fixture",
    )
    metas2, _, _ = pipeline.run(
        repo_path=CLICK_BASELINE,
        analysis_dir=ANALYSIS_DIR,
        tasks_json_path=TASKS_JSON,
        output_dir=out2,
        provider_name="fixture",
    )

    assert len(metas1) == 5
    assert len(vals1) == 5
    for meta, val in zip(metas1, vals1):
        assert meta.is_ai_generated is False
        assert meta.generation_mode == "manually_authored_fixture"
        assert meta.applies_cleanly_to_baseline is True
        assert meta.lines_added > 0
        assert val.validation_status == "passed", f"{meta.task_id} failed: {val.failed_checks}"
        assert val.patch_applied is True
        assert val.syntax_check_passed is True
        assert val.import_compatibility_passed is True
        assert val.unrelated_files_modified == []
        assert val.regression_tests.exit_code == 0
        assert val.regression_tests.passed > 0
        assert val.regression_tests.failed == 0
        assert val.baseline_git_clean is True

    # Verify byte-for-byte patch reproducibility across two runs
    for m1, m2 in zip(metas1, metas2):
        assert m1.patch_sha256 == m2.patch_sha256
        assert (out1 / m1.task_id / "solution.patch").read_bytes() == (
            out2 / m2.task_id / "solution.patch"
        ).read_bytes()
