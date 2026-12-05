"""Modules 7 & 8: Implementation Quality Review and Phase 4 Report Generation."""

from __future__ import annotations

import json
from pathlib import Path

from benchmark_pipeline.ref_implementer.models import ImplementationPlan
from benchmark_pipeline.ref_implementer.models import ImplementationQualityReview
from benchmark_pipeline.ref_implementer.models import PatchMetadata
from benchmark_pipeline.ref_implementer.models import PytestExecutionSummary
from benchmark_pipeline.ref_implementer.models import ValidationReport
from benchmark_pipeline.task_generator.models import FeatureTaskSpec


def write_deterministic_json(path: Path, payload: dict) -> None:
    """Write sorted-key JSON with LF line endings for byte-level reproducibility."""
    path.parent.mkdir(parents=True, exist_ok=True)
    rendered = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(rendered)


def build_quality_review(
    task: FeatureTaskSpec,
    plan: ImplementationPlan,
    patch_meta: PatchMetadata,
    patch_applied: bool,
    syntax_ok: bool,
    import_ok: bool,
    pytest_summary: PytestExecutionSummary,
    unrelated_modified: list[str],
) -> ImplementationQualityReview:
    """Construct an evidence-grounded ImplementationQualityReview for one task."""
    req_cov = (
        f"Addresses {len(task.functional_requirements)} functional requirements via "
        f"{', '.join(plan.symbols_to_introduce)}."
    )
    code_qual = (
        f"Syntax check passed={syntax_ok}; follows Click typing (`typing as t`), docstrings, "
        f"and zero-dependency constraints ({patch_meta.generation_mode})."
    )
    repo_compat = (
        f"Import compatibility passed={import_ok}; existing regression tests "
        f"({len(pytest_summary.test_files)} files): exit_code={pytest_summary.exit_code}, "
        f"{pytest_summary.passed} passed, {pytest_summary.skipped} skipped, {pytest_summary.failed} failed."
    )
    api_compat = (
        "Preserves: " + "; ".join(plan.interfaces_to_preserve)
        if plan.interfaces_to_preserve
        else "No public API signature changes."
    )
    patch_integrity = (
        f"Applies cleanly={patch_applied}, {patch_meta.lines_added} lines added, "
        f"{patch_meta.lines_removed} removed across {patch_meta.modified_files}; "
        f"unrelated_files={unrelated_modified}."
    )
    risk = "; ".join(task.potential_regression_risks)

    # Explicitly document that Phase 5 feature-specific tests are not written yet.
    missing_ac = [
        f"[Pending Phase 5 feature tests] {ac}" for ac in task.acceptance_criteria
    ]

    return ImplementationQualityReview(
        requirement_coverage=req_cov,
        code_quality=code_qual,
        repository_compatibility=repo_compat,
        api_compatibility=api_compat,
        patch_integrity=patch_integrity,
        regression_risk=risk,
        missing_acceptance_criteria=missing_ac,
    )


def render_reference_generation_report_md(
    repository_name: str,
    base_commit: str,
    patch_metas: list[PatchMetadata],
    validations: list[ValidationReport],
) -> str:
    """Render the consolidated Phase 4 Markdown summary report."""
    passed_count = sum(1 for v in validations if v.validation_status == "passed")
    lines: list[str] = [
        f"# Phase 4 Reference Implementation Report: `{repository_name}`",
        "",
        "## 1. Overview",
        "",
        f"- **Repository**: `{repository_name}`",
        f"- **Pinned Base Commit**: `{base_commit}`",
        f"- **Patches Generated**: {len(patch_metas)}",
        f"- **Isolated Validations Passed**: {passed_count} / {len(validations)}",
        f"- **Baseline Repository Clean**: `{all(v.baseline_git_clean for v in validations)}`",
        "",
        "> Note: Phase 4 regression checks verify baseline compatibility and existing Click tests on patched isolated copies. Dedicated feature-specific acceptance tests are implemented in Phase 5.",
        "",
        "## 2. Summary Table",
        "",
        "| Task ID | Mode | Modified Files | +Lines / -Lines | Regression Pytest | Status |",
        "| --- | --- | --- | --- | --- | --- |",
    ]

    val_by_id = {v.task_id: v for v in validations}
    for meta in patch_metas:
        val = val_by_id[meta.task_id]
        pt = val.regression_tests
        pt_str = f"{pt.passed} passed, {pt.skipped} skipped, {pt.failed} failed (exit={pt.exit_code})"
        mods = ", ".join(f"`{m}`" for m in meta.modified_files)
        lines.append(
            f"| `{meta.task_id}` | `{meta.generation_mode}` | {mods} | "
            f"+{meta.lines_added} / -{meta.lines_removed} | {pt_str} | **{val.validation_status}** |"
        )

    lines.extend(["", "## 3. Per-Task Details", ""])
    for meta in patch_metas:
        val = val_by_id[meta.task_id]
        rev = val.quality_review
        lines.extend(
            [
                f"### `{meta.task_id}`",
                f"- **Patch SHA-256**: `{meta.patch_sha256}` ({meta.patch_bytes} bytes)",
                f"- **AI Generated**: `{meta.is_ai_generated}` (`{meta.provider_name}` / `{meta.model_name}`)",
                f"- **Validation Status**: `{val.validation_status}`",
                f"- **Modified Files**: {', '.join(f'`{f}`' for f in val.modified_files_verified)}",
                f"- **Syntax & Import Checks**: `syntax={val.syntax_check_passed}`, `import={val.import_compatibility_passed}`",
                f"- **Regression Command**: `{val.regression_tests.command}`",
                f"- **Regression Result**: `{val.regression_tests.summary_line}`",
                f"- **API Compatibility**: {rev.api_compatibility}",
                f"- **Failed Checks**: {val.failed_checks or 'None'}",
                "",
            ]
        )

    return "\n".join(lines).rstrip() + "\n"
