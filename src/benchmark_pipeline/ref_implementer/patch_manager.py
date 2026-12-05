"""Modules 5 & 6: Git-compatible Patch Generator and Isolated Patch Validator."""

from __future__ import annotations

import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from benchmark_pipeline.ref_implementer.models import FileEditOperation
from benchmark_pipeline.ref_implementer.models import ImplementationPlan
from benchmark_pipeline.ref_implementer.models import PatchMetadata
from benchmark_pipeline.ref_implementer.models import PytestExecutionSummary
from benchmark_pipeline.ref_implementer.models import ReferenceImplementationSpec
from benchmark_pipeline.ref_implementer.models import SourceContextBundle
from benchmark_pipeline.ref_implementer.models import ValidationReport
from benchmark_pipeline.ref_implementer.reviewer import build_quality_review


def _run_cmd(
    args: list[str],
    cwd: Path | None = None,
    env_overrides: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run subprocess safely capturing UTF-8 stdout/stderr."""
    import os

    env = os.environ.copy()
    if env_overrides:
        env.update(env_overrides)
    return subprocess.run(
        args,
        cwd=str(cwd) if cwd else None,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def _create_isolated_clone(baseline_repo: Path, base_commit: str, target_dir: Path) -> None:
    """Create a fresh isolated git clone pinned to base_commit without touching baseline."""
    clone_res = _run_cmd(
        [
            "git",
            "clone",
            "--quiet",
            "--config",
            "core.autocrlf=false",
            str(baseline_repo),
            str(target_dir),
        ]
    )
    if clone_res.returncode != 0:
        raise RuntimeError(f"git clone failed: {clone_res.stderr.strip()}")

    checkout_res = _run_cmd(
        ["git", "-C", str(target_dir), "checkout", "--detach", "--quiet", base_commit]
    )
    if checkout_res.returncode != 0:
        raise RuntimeError(
            f"git checkout {base_commit} failed: {checkout_res.stderr.strip()}"
        )


def _apply_edit_operation(work_dir: Path, edit: FileEditOperation) -> None:
    """Apply a single FileEditOperation deterministically inside an isolated clone."""
    target = (work_dir / edit.relative_path).resolve()
    if not str(target).startswith(str(work_dir.resolve())):
        raise ValueError(f"Unsafe edit path escaping workdir: {edit.relative_path}")

    if edit.action == "create":
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write(edit.replace_block)
        return

    if not target.is_file():
        raise FileNotFoundError(f"Target file to modify not found: {edit.relative_path}")

    original = target.read_text(encoding="utf-8")
    normalized_orig = original.replace("\r\n", "\n")
    normalized_search = edit.search_block.replace("\r\n", "\n")
    normalized_replace = edit.replace_block.replace("\r\n", "\n")

    occurrences = normalized_orig.count(normalized_search)
    if occurrences == 0:
        raise ValueError(
            f"Search block not found in {edit.relative_path} ({edit.description})."
        )
    if occurrences > 1:
        raise ValueError(
            f"Ambiguous search block ({occurrences} matches) in {edit.relative_path}."
        )

    updated = normalized_orig.replace(normalized_search, normalized_replace, 1)
    with target.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(updated)


def _count_diff_lines(patch_text: str) -> tuple[int, int]:
    """Count added and removed content lines in a unified diff."""
    added = 0
    removed = 0
    for line in patch_text.splitlines():
        if line.startswith(("+++", "---", "@@")):
            continue
        if line.startswith("+"):
            added += 1
        elif line.startswith("-"):
            removed += 1
    return added, removed


def generate_patch_for_task(
    baseline_repo: Path,
    repository_name: str,
    spec: ReferenceImplementationSpec,
    plan: ImplementationPlan,
    task_output_dir: Path,
) -> tuple[Path, PatchMetadata]:
    """Generate a Git-compatible unified diff patch in an isolated clone."""
    task_output_dir.mkdir(parents=True, exist_ok=True)
    patch_path = task_output_dir / "solution.patch"

    with tempfile.TemporaryDirectory(prefix=f"ref_patch_{spec.task_id}_") as tmp:
        work_dir = Path(tmp) / "repo"
        _create_isolated_clone(baseline_repo, spec.base_commit, work_dir)

        for edit in spec.edits:
            _apply_edit_operation(work_dir, edit)

        diff_files_res = _run_cmd(["git", "-C", str(work_dir), "diff", "--name-only"])
        modified_files = sorted(
            line.strip() for line in diff_files_res.stdout.splitlines() if line.strip()
        )
        if not modified_files:
            raise ValueError(f"Generated patch for {spec.task_id} is empty.")

        unrelated = sorted(set(modified_files) - set(plan.files_to_modify))
        if unrelated:
            raise ValueError(
                f"Patch for {spec.task_id} modified unplanned files: {unrelated}"
            )

        diff_res = _run_cmd(["git", "-C", str(work_dir), "diff", "--no-color"])
        if diff_res.returncode != 0 or not diff_res.stdout.strip():
            raise RuntimeError(f"git diff failed for {spec.task_id}: {diff_res.stderr}")

        patch_text = diff_res.stdout.replace("\r\n", "\n")
        if not patch_text.endswith("\n"):
            patch_text += "\n"
        with patch_path.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write(patch_text)

    patch_bytes = patch_path.read_bytes()
    patch_sha = hashlib.sha256(patch_bytes).hexdigest()
    added, removed = _count_diff_lines(patch_text)

    metadata = PatchMetadata(
        task_id=spec.task_id,
        repository_name=repository_name,
        base_commit=spec.base_commit,
        generation_mode=spec.generation_mode,
        is_ai_generated=spec.is_ai_generated,
        provider_name=spec.provider_name,
        model_name=spec.model_name,
        patch_file="solution.patch",
        patch_sha256=patch_sha,
        patch_bytes=len(patch_bytes),
        modified_files=modified_files,
        lines_added=added,
        lines_removed=removed,
        applies_cleanly_to_baseline=True,
    )
    return patch_path, metadata


def _parse_pytest_summary(output: str) -> dict[str, object]:
    """Extract numeric test counts and summary line from pytest output."""
    summary_line = ""
    for line in reversed(output.splitlines()):
        stripped = line.strip()
        if stripped.startswith("=") and ("passed" in stripped or "failed" in stripped or "error" in stripped):
            summary_line = stripped.strip("= ").strip()
            break

    def _find_count(label: str) -> int:
        m = re.search(rf"(\d+)\s+{label}", summary_line)
        return int(m.group(1)) if m else 0

    return {
        "passed": _find_count("passed"),
        "failed": _find_count("failed"),
        "skipped": _find_count("skipped"),
        "xfailed": _find_count("xfailed"),
        "errors": _find_count("error"),
        "summary_line": summary_line,
    }


def _resolve_baseline_python(pipeline_root: Path) -> str:
    """Prefer the isolated .venv-baseline Python if present, otherwise sys.executable."""
    venv_py = pipeline_root / ".venv-baseline" / "Scripts" / "python.exe"
    if venv_py.is_file():
        return str(venv_py)
    unix_py = pipeline_root / ".venv-baseline" / "bin" / "python"
    if unix_py.is_file():
        return str(unix_py)
    return sys.executable


def validate_patch_in_isolation(
    baseline_repo: Path,
    pipeline_root: Path,
    patch_path: Path,
    patch_meta: PatchMetadata,
    plan: ImplementationPlan,
    context: SourceContextBundle,
    task_spec: object,
) -> ValidationReport:
    """Validate patch application, syntax, imports, and regression tests in a fresh clone."""
    failed_checks: list[str] = []
    patch_applied = False
    modified_verified: list[str] = []
    unrelated_modified: list[str] = []
    syntax_ok = False
    syntax_files: list[str] = []
    import_ok = False
    imported_pkg_path = ""

    test_files = sorted(
        set(context.core_regression_test_files) | set(context.related_test_files)
    )
    pytest_summary = PytestExecutionSummary(command="", test_files=test_files, exit_code=-1)

    python_bin = _resolve_baseline_python(pipeline_root)

    with tempfile.TemporaryDirectory(prefix=f"ref_val_{patch_meta.task_id}_") as tmp:
        val_dir = Path(tmp) / "repo"
        _create_isolated_clone(baseline_repo, patch_meta.base_commit, val_dir)

        check_res = _run_cmd(
            ["git", "-C", str(val_dir), "apply", "--check", str(patch_path.resolve())]
        )
        if check_res.returncode != 0:
            failed_checks.append(f"git apply --check failed: {check_res.stderr.strip()}")
        else:
            apply_res = _run_cmd(
                ["git", "-C", str(val_dir), "apply", str(patch_path.resolve())]
            )
            if apply_res.returncode != 0:
                failed_checks.append(f"git apply failed: {apply_res.stderr.strip()}")
            else:
                patch_applied = True

        if patch_applied:
            diff_names = _run_cmd(["git", "-C", str(val_dir), "diff", "--name-only"])
            modified_verified = sorted(
                line.strip() for line in diff_names.stdout.splitlines() if line.strip()
            )
            unrelated_modified = sorted(set(modified_verified) - set(plan.files_to_modify))
            if unrelated_modified:
                failed_checks.append(f"Unrelated files modified: {unrelated_modified}")

            # Python syntax check on every modified file
            syntax_ok = True
            for rel_file in modified_verified:
                if rel_file.endswith(".py"):
                    syntax_files.append(rel_file)
                    compile_res = _run_cmd(
                        [python_bin, "-m", "py_compile", rel_file],
                        cwd=val_dir,
                        env_overrides={"PYTHONDONTWRITEBYTECODE": "1"},
                    )
                    if compile_res.returncode != 0:
                        syntax_ok = False
                        failed_checks.append(
                            f"py_compile failed on {rel_file}: {compile_res.stderr.strip()}"
                        )

            # Import compatibility check ensuring patched src/ is what Python loads
            patched_src = str((val_dir / "src").resolve())
            import_cmd = [
                python_bin,
                "-c",
                "import click, click.formatting, click.shell_completion, click.testing, click.types; "
                "print(click.__file__)",
            ]
            imp_res = _run_cmd(
                import_cmd,
                cwd=val_dir,
                env_overrides={
                    "PYTHONPATH": patched_src,
                    "PYTHONDONTWRITEBYTECODE": "1",
                },
            )
            if imp_res.returncode != 0:
                failed_checks.append(f"Import check failed: {imp_res.stderr.strip()}")
            else:
                imported_pkg_path = imp_res.stdout.strip()
                expected_prefix = str((val_dir / "src" / "click").resolve()).lower()
                if Path(imported_pkg_path).resolve().as_posix().lower().startswith(
                    Path(expected_prefix).as_posix().lower()
                ):
                    import_ok = True
                else:
                    failed_checks.append(
                        f"Imported click from unexpected path {imported_pkg_path} instead of {expected_prefix}"
                    )

            # Relevant existing repository regression tests
            if test_files:
                t0 = time.perf_counter()
                cmd_args = [
                    python_bin,
                    "-m",
                    "pytest",
                    "-p",
                    "no:cacheprovider",
                    "-v",
                    "--tb=short",
                    *test_files,
                ]
                pt_res = _run_cmd(
                    cmd_args,
                    cwd=val_dir,
                    env_overrides={
                        "PYTHONPATH": patched_src,
                        "PYTHONDONTWRITEBYTECODE": "1",
                    },
                )
                elapsed = round(time.perf_counter() - t0, 2)
                combined_out = f"{pt_res.stdout}\n{pt_res.stderr}"
                parsed_counts = _parse_pytest_summary(combined_out)
                pytest_summary = PytestExecutionSummary(
                    command=" ".join(["python", "-m", "pytest", "-p", "no:cacheprovider", *test_files]),
                    test_files=test_files,
                    exit_code=pt_res.returncode,
                    passed=int(parsed_counts["passed"]),
                    failed=int(parsed_counts["failed"]),
                    skipped=int(parsed_counts["skipped"]),
                    xfailed=int(parsed_counts["xfailed"]),
                    errors=int(parsed_counts["errors"]),
                    duration_seconds=elapsed,
                    summary_line=str(parsed_counts["summary_line"]),
                )
                if pt_res.returncode != 0:
                    failed_checks.append(
                        f"Pytest regression suite failed (exit_code={pt_res.returncode}): "
                        f"{pytest_summary.summary_line or pt_res.stderr.strip()[:200]}"
                    )

    # Verify original baseline repo was never modified
    git_clean_res = _run_cmd(["git", "-C", str(baseline_repo), "status", "--ignored", "--short"])
    baseline_clean = git_clean_res.returncode == 0 and git_clean_res.stdout.strip() == ""
    if not baseline_clean:
        failed_checks.append("Original baseline repository working tree is no longer clean.")

    status = (
        "passed"
        if (
            patch_applied
            and syntax_ok
            and import_ok
            and pytest_summary.exit_code == 0
            and baseline_clean
            and not failed_checks
        )
        else "failed"
    )

    review = build_quality_review(
        task=task_spec,  # type: ignore[arg-type]
        plan=plan,
        patch_meta=patch_meta,
        patch_applied=patch_applied,
        syntax_ok=syntax_ok,
        import_ok=import_ok,
        pytest_summary=pytest_summary,
        unrelated_modified=unrelated_modified,
    )

    return ValidationReport(
        task_id=patch_meta.task_id,
        base_commit=patch_meta.base_commit,
        validation_status=status,
        patch_applied=patch_applied,
        modified_files_verified=modified_verified,
        unrelated_files_modified=unrelated_modified,
        syntax_check_passed=syntax_ok,
        syntax_checked_files=syntax_files,
        import_compatibility_passed=import_ok,
        imported_package_path=imported_pkg_path,
        regression_tests=pytest_summary,
        baseline_git_clean=baseline_clean,
        failed_checks=failed_checks,
        quality_review=review,
    )
