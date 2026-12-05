"""Module 5: Isolated Baseline and Reference Test Validation Engine."""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from benchmark_pipeline.ref_implementer.patch_manager import _create_isolated_clone
from benchmark_pipeline.ref_implementer.patch_manager import _parse_pytest_summary
from benchmark_pipeline.ref_implementer.patch_manager import _resolve_baseline_python
from benchmark_pipeline.ref_implementer.patch_manager import _run_cmd
from benchmark_pipeline.test_suite_generator.models import FailToPassManifest
from benchmark_pipeline.test_suite_generator.models import PassToPassManifest
from benchmark_pipeline.test_suite_generator.models import PytestRunOutcome
from benchmark_pipeline.test_suite_generator.models import TaskTestValidationReport


def _extract_node_outcomes(pytest_stdout: str) -> tuple[list[str], list[str]]:
    """Extract sorted PASSED and FAILED pytest node IDs from `pytest -v` output."""
    passed_nodes: list[str] = []
    failed_nodes: list[str] = []
    for line in pytest_stdout.splitlines():
        m = re.match(r"^(\S+::\S+)\s+(PASSED|FAILED|ERROR)\b", line.strip())
        if not m:
            continue
        node_id, status = m.group(1), m.group(2)
        if status == "PASSED":
            passed_nodes.append(node_id)
        else:
            failed_nodes.append(node_id)
    return passed_nodes, failed_nodes


def _run_pytest_in_clone(
    clone_dir: Path,
    python_bin: str,
    test_targets: list[str],
    phase_label: str,
) -> PytestRunOutcome:
    """Execute pytest inside an isolated clone using its own src/ on PYTHONPATH."""
    src_path = str((clone_dir / "src").resolve())
    cmd = [
        python_bin,
        "-m",
        "pytest",
        "-p",
        "no:cacheprovider",
        "-v",
        "--tb=short",
        *test_targets,
    ]
    started = time.perf_counter()
    res = _run_cmd(
        cmd,
        cwd=clone_dir,
        env_overrides={
            "PYTHONPATH": src_path,
            "PYTHONDONTWRITEBYTECODE": "1",
        },
    )
    elapsed = round(time.perf_counter() - started, 2)
    combined = f"{res.stdout}\n{res.stderr}"
    counts = _parse_pytest_summary(combined)
    passed_nodes, failed_nodes = _extract_node_outcomes(res.stdout)

    return PytestRunOutcome(
        phase_label=phase_label,
        command=" ".join(["python", "-m", "pytest", "-p", "no:cacheprovider", "-v", "--tb=short", *test_targets]),
        exit_code=res.returncode,
        passed=int(counts["passed"]),
        failed=int(counts["failed"]),
        skipped=int(counts["skipped"]),
        xfailed=int(counts["xfailed"]),
        errors=int(counts["errors"]),
        duration_seconds=elapsed,
        summary_line=str(counts["summary_line"]),
        passed_node_ids=passed_nodes,
        failed_node_ids=failed_nodes,
    )


def validate_task_tests(
    baseline_repo: Path,
    pipeline_root: Path,
    test_file_path: Path,
    patch_path: Path,
    f2p: FailToPassManifest,
    p2p: PassToPassManifest,
    generation_mode: str,
    is_ai_generated: bool,
) -> TaskTestValidationReport:
    """Validate test_feature.py and regression tests on untouched baseline and patched reference."""
    python_bin = _resolve_baseline_python(pipeline_root)
    failure_reasons: list[str] = []

    # Verify syntax via py_compile before executing
    syntax_res = _run_cmd(
        [python_bin, "-m", "py_compile", str(test_file_path.resolve())],
        env_overrides={"PYTHONDONTWRITEBYTECODE": "1"},
    )
    syntax_valid = syntax_res.returncode == 0
    if not syntax_valid:
        failure_reasons.append(f"Syntax error in {test_file_path}: {syntax_res.stderr.strip()}")

    # A. Baseline Validation (no patch applied)
    with tempfile.TemporaryDirectory(prefix=f"tval_base_{f2p.task_id}_") as tmp_base:
        base_dir = Path(tmp_base) / "repo"
        _create_isolated_clone(baseline_repo, f2p.base_commit, base_dir)
        dest_test = base_dir / "tests" / "test_feature.py"
        shutil.copyfile(test_file_path, dest_test)

        baseline_feature_run = _run_pytest_in_clone(
            base_dir, python_bin, ["tests/test_feature.py"], "baseline_feature"
        )
        baseline_regression_run = _run_pytest_in_clone(
            base_dir, python_bin, p2p.test_files, "baseline_regression"
        )

    # B. Reference Validation (solution.patch applied)
    with tempfile.TemporaryDirectory(prefix=f"tval_ref_{f2p.task_id}_") as tmp_ref:
        ref_dir = Path(tmp_ref) / "repo"
        _create_isolated_clone(baseline_repo, f2p.base_commit, ref_dir)
        apply_res = _run_cmd(["git", "-C", str(ref_dir), "apply", str(patch_path.resolve())])
        if apply_res.returncode != 0:
            raise RuntimeError(
                f"Failed to apply {patch_path} in reference validation: {apply_res.stderr}"
            )
        dest_test = ref_dir / "tests" / "test_feature.py"
        shutil.copyfile(test_file_path, dest_test)

        reference_feature_run = _run_pytest_in_clone(
            ref_dir, python_bin, ["tests/test_feature.py"], "reference_feature"
        )
        reference_regression_run = _run_pytest_in_clone(
            ref_dir, python_bin, p2p.test_files, "reference_regression"
        )

    # Verify every test case in test_feature.py failed on baseline (zero unexpected baseline passes)
    all_failed_baseline = (
        baseline_feature_run.exit_code != 0
        and baseline_feature_run.passed == 0
        and (baseline_feature_run.failed + baseline_feature_run.errors) >= len(f2p.test_node_ids)
    )
    if not all_failed_baseline:
        failure_reasons.append(
            f"Expected all feature tests to fail on baseline, got passed={baseline_feature_run.passed}, "
            f"failed={baseline_feature_run.failed}, errors={baseline_feature_run.errors}."
        )

    all_passed_reference = (
        reference_feature_run.exit_code == 0
        and reference_feature_run.failed == 0
        and reference_feature_run.errors == 0
        and reference_feature_run.passed >= len(f2p.test_node_ids)
    )
    if not all_passed_reference:
        failure_reasons.append(
            f"Feature tests failed on reference patch: {reference_feature_run.failed_node_ids}"
        )

    all_p2p_passed = (
        baseline_regression_run.exit_code == 0
        and baseline_regression_run.failed == 0
        and reference_regression_run.exit_code == 0
        and reference_regression_run.failed == 0
    )
    if not all_p2p_passed:
        failure_reasons.append("Regression PASS_TO_PASS suite failed on baseline or reference.")

    git_clean_res = _run_cmd(["git", "-C", str(baseline_repo), "status", "--ignored", "--short"])
    baseline_clean = git_clean_res.returncode == 0 and git_clean_res.stdout.strip() == ""
    if not baseline_clean:
        failure_reasons.append("Original baseline repository status is not clean.")

    validation_passed = (
        syntax_valid
        and all_failed_baseline
        and all_passed_reference
        and all_p2p_passed
        and baseline_clean
        and not failure_reasons
    )

    return TaskTestValidationReport(
        task_id=f2p.task_id,
        base_commit=f2p.base_commit,
        generation_mode=generation_mode,
        is_ai_generated=is_ai_generated,
        syntax_valid=syntax_valid,
        baseline_feature_run=baseline_feature_run,
        baseline_regression_run=baseline_regression_run,
        reference_feature_run=reference_feature_run,
        reference_regression_run=reference_regression_run,
        all_fail_to_pass_failed_on_baseline=all_failed_baseline,
        all_fail_to_pass_passed_on_reference=all_passed_reference,
        all_pass_to_pass_passed_both=all_p2p_passed,
        baseline_git_clean=baseline_clean,
        validation_passed=validation_passed,
        failure_reasons=failure_reasons,
    )
