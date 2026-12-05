"""Modules 1 & 8: Environment Verification and Harbor 0.25.x Package Validator."""

from __future__ import annotations

import ast
import json
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

from benchmark_pipeline.harbor_packager.instruction_generator import check_instruction_leak_free
from benchmark_pipeline.harbor_packager.models import EnvironmentVerificationResult
from benchmark_pipeline.harbor_packager.models import HarborPackagingReport
from benchmark_pipeline.harbor_packager.models import TaskPackageValidationResult
from benchmark_pipeline.harbor_packager.packager import build_harbor_commands
from benchmark_pipeline.ref_implementer.patch_manager import _create_isolated_clone
from benchmark_pipeline.ref_implementer.patch_manager import _run_cmd
from benchmark_pipeline.task_generator.models import FeatureTaskSpec

REQUIRED_PACKAGE_FILES: tuple[str, ...] = (
    "instruction.md",
    "task.toml",
    "solution/reference.patch",
    "solution/solve.sh",
    "tests/test.sh",
    "tests/test_feature.py",
    "tests/fail_to_pass.json",
    "tests/pass_to_pass.json",
    "environment/Dockerfile",
)


def resolve_harbor_executable(pipeline_root: Path) -> Path | None:
    """Locate harbor executable on PATH or inside .venv-harbor."""
    which_harbor = shutil.which("harbor")
    if which_harbor:
        return Path(which_harbor)
    for rel in (
        ".venv-harbor/Scripts/harbor.exe",
        ".venv-harbor/bin/harbor",
    ):
        candidate = pipeline_root / rel
        if candidate.is_file():
            return candidate
    return None


def resolve_harbor_python(pipeline_root: Path) -> Path | None:
    """Locate Python interpreter inside .venv-harbor when available."""
    for rel in (
        ".venv-harbor/Scripts/python.exe",
        ".venv-harbor/bin/python",
    ):
        candidate = pipeline_root / rel
        if candidate.is_file():
            return candidate
    return None


def verify_environment(pipeline_root: Path) -> EnvironmentVerificationResult:
    """Verify Python, Git, Docker CLI/daemon, and Harbor 0.25.x availability."""
    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"

    git_res = _run_cmd(["git", "--version"])
    git_ver = git_res.stdout.strip() if git_res.returncode == 0 else "unavailable"

    docker_ver_res = _run_cmd(["docker", "--version"])
    docker_cli_ver = (
        docker_ver_res.stdout.strip() if docker_ver_res.returncode == 0 else "unavailable"
    )

    docker_info_res = _run_cmd(["docker", "info", "--format", "{{.ServerVersion}}"])
    docker_daemon_ok = docker_info_res.returncode == 0 and bool(docker_info_res.stdout.strip())
    docker_msg = (
        f"Docker daemon running (server {docker_info_res.stdout.strip()})"
        if docker_daemon_ok
        else (docker_info_res.stderr.strip() or docker_info_res.stdout.strip() or "Docker daemon unavailable")
    )

    harbor_bin = resolve_harbor_executable(pipeline_root)
    harbor_avail = harbor_bin is not None
    harbor_ver = "unavailable"
    matches_0_25 = False
    if harbor_bin is not None:
        h_res = _run_cmd([str(harbor_bin), "--version"])
        if h_res.returncode == 0:
            harbor_ver = h_res.stdout.strip()
            matches_0_25 = harbor_ver.startswith("0.25.")

    return EnvironmentVerificationResult(
        python_version=py_ver,
        git_version=git_ver,
        docker_cli_version=docker_cli_ver,
        docker_daemon_available=docker_daemon_ok,
        docker_daemon_message=docker_msg,
        harbor_cli_available=harbor_avail,
        harbor_version=harbor_ver,
        harbor_version_matches_0_25=matches_0_25,
        harbor_executable=harbor_bin.as_posix() if harbor_bin else "",
    )


def _validate_with_harbor_schema(harbor_py: Path | None, task_dir: Path) -> tuple[bool, str]:
    """Validate task_dir with Harbor's TaskConfig & Task loader when Harbor is installed."""
    if harbor_py is None:
        return False, "Harbor Python environment not found"
    script = (
        "from pathlib import Path; "
        "from harbor.models.task.task import Task; "
        f"t = Task(Path({task_dir.as_posix()!r})); "
        "print(t.config.schema_version, t.config.task.name)"
    )
    res = _run_cmd([str(harbor_py), "-c", script])
    if res.returncode == 0:
        return True, res.stdout.strip()
    return False, (res.stderr.strip() or res.stdout.strip())


def validate_task_package(
    task: FeatureTaskSpec,
    task_dir: Path,
    baseline_repo: Path,
    pipeline_root: Path,
    env_info: EnvironmentVerificationResult,
    jobs_root: Path,
) -> TaskPackageValidationResult:
    """Run all structural, Harbor 0.25.x, patch, and Docker checks on a task package."""
    task_dir = task_dir.resolve()
    failures: list[str] = []

    # 1. Required files check
    missing = [rel for rel in REQUIRED_PACKAGE_FILES if not (task_dir / rel).is_file()]
    req_present = len(missing) == 0
    if not req_present:
        failures.append(f"Missing required files: {missing}")

    # 2 & 3. task.toml parse & base commit verification
    toml_parsed = False
    base_commit_ok = False
    toml_path = task_dir / "task.toml"
    if toml_path.is_file():
        try:
            parsed_toml = tomllib.loads(toml_path.read_text(encoding="utf-8"))
            toml_parsed = True
            actual_commit = parsed_toml.get("metadata", {}).get("base_commit", "")
            base_commit_ok = actual_commit == task.base_commit
            if not base_commit_ok:
                failures.append(
                    f"task.toml base_commit {actual_commit!r} != {task.base_commit!r}"
                )
        except tomllib.TOMLDecodeError as exc:
            failures.append(f"Invalid task.toml syntax: {exc}")

    # 4. Harbor schema validation & `harbor lint`
    harbor_py = resolve_harbor_python(pipeline_root)
    harbor_schema_ok, schema_msg = _validate_with_harbor_schema(harbor_py, task_dir)
    if not harbor_schema_ok:
        failures.append(f"Harbor TaskConfig validation failed: {schema_msg}")

    harbor_lint_ok = False
    lint_findings_list: list[str] = []
    harbor_bin = resolve_harbor_executable(pipeline_root)
    if harbor_bin is not None:
        lint_res = _run_cmd([str(harbor_bin), "lint", str(task_dir), "--json"])
        try:
            findings_json = json.loads(lint_res.stdout or "[]")
            lint_findings_list = [
                f"[{item['rule']}] {item['message']}" for item in findings_json
            ]
        except json.JSONDecodeError:
            if lint_res.stderr.strip():
                lint_findings_list = [lint_res.stderr.strip()]
        harbor_lint_ok = lint_res.returncode == 0 and len(lint_findings_list) == 0
        if not harbor_lint_ok:
            failures.append(f"harbor lint reported findings: {lint_findings_list}")
    else:
        failures.append("Harbor CLI unavailable for `harbor lint`.")

    # 5. Instruction leak check
    instr_path = task_dir / "instruction.md"
    patch_path = task_dir / "solution" / "reference.patch"
    instr_ok = False
    if instr_path.is_file() and patch_path.is_file():
        instr_text = instr_path.read_text(encoding="utf-8")
        patch_text = patch_path.read_text(encoding="utf-8")
        instr_ok = bool(instr_text.strip()) and check_instruction_leak_free(instr_text, patch_text)
        if not instr_ok:
            failures.append("instruction.md is empty or contains leaked patch code.")

    # 6. Solution patch check & isolated apply
    patch_valid = False
    patch_applies = False
    if patch_path.is_file():
        patch_text = patch_path.read_text(encoding="utf-8")
        patch_valid = "diff --git " in patch_text and "--- a/" in patch_text and "+++ b/" in patch_text
        if patch_valid:
            with tempfile.TemporaryDirectory(prefix=f"hpkg_patch_{task.task_id}_") as tmp_dir:
                clone_dir = Path(tmp_dir) / "repo"
                _create_isolated_clone(baseline_repo, task.base_commit, clone_dir)
                chk = _run_cmd(["git", "-C", str(clone_dir), "apply", "--check", str(patch_path)])
                patch_applies = chk.returncode == 0
                if not patch_applies:
                    failures.append(f"solution/reference.patch failed git apply --check: {chk.stderr}")
        else:
            failures.append("solution/reference.patch is not a valid unified diff.")

    # 7. Test files validation
    test_files_ok = True
    try:
        ast.parse((task_dir / "tests" / "test_feature.py").read_text(encoding="utf-8"))
        f2p = json.loads((task_dir / "tests" / "fail_to_pass.json").read_text(encoding="utf-8"))
        p2p = json.loads((task_dir / "tests" / "pass_to_pass.json").read_text(encoding="utf-8"))
        if not f2p.get("test_node_ids") or not p2p.get("test_files"):
            test_files_ok = False
            failures.append("fail_to_pass.json or pass_to_pass.json is empty.")
    except Exception as exc:
        test_files_ok = False
        failures.append(f"Test artifact validation error: {exc}")

    # 8. Docker build (only if Docker daemon is available, per Module 1 rule)
    if not env_info.docker_daemon_available:
        docker_status = "skipped_docker_unavailable"
        docker_msg = f"Docker daemon unavailable; skipped build ({env_info.docker_daemon_message})"
    else:
        tag = f"harbor-validate-{task.task_id.replace('_', '-')}"
        build_res = _run_cmd(
            ["docker", "build", "-t", tag, "-f", str(task_dir / "environment" / "Dockerfile"), str(task_dir / "environment")]
        )
        if build_res.returncode == 0:
            docker_status = "passed"
            docker_msg = f"Docker image built successfully ({tag})"
        else:
            docker_status = "failed"
            docker_msg = (build_res.stderr.strip() or build_res.stdout.strip())[:500]
            failures.append(f"Docker build failed: {docker_msg}")

    nop_cmd, oracle_cmd = build_harbor_commands(task_dir, jobs_root)
    package_ready = (
        req_present
        and toml_parsed
        and harbor_schema_ok
        and harbor_lint_ok
        and base_commit_ok
        and instr_ok
        and patch_valid
        and patch_applies
        and test_files_ok
    )

    return TaskPackageValidationResult(
        task_id=task.task_id,
        task_dir=task_dir.as_posix(),
        base_commit=task.base_commit,
        required_files_present=req_present,
        missing_files=missing,
        toml_parsed=toml_parsed,
        harbor_schema_valid=harbor_schema_ok,
        harbor_lint_passed=harbor_lint_ok,
        harbor_lint_findings=lint_findings_list,
        base_commit_verified=base_commit_ok,
        instruction_leak_free=instr_ok,
        solution_patch_valid=patch_valid,
        solution_patch_applies_cleanly=patch_applies,
        test_files_valid=test_files_ok,
        docker_build_status=docker_status,  # type: ignore[arg-type]
        docker_build_message=docker_msg,
        nop_command=nop_cmd,
        oracle_command=oracle_cmd,
        package_ready_for_harbor_execution=package_ready,
        failure_reasons=failures,
    )


def render_packaging_report_md(report: HarborPackagingReport) -> str:
    """Render consolidated Phase 6 Harbor Packaging Markdown report."""
    env = report.environment
    lines: list[str] = [
        f"# Phase 6 Harbor 0.25.x Packaging Report: `{report.repository_name}`",
        "",
        "## 1. Environment Verification",
        "",
        f"- **Python**: `{env.python_version}`",
        f"- **Git**: `{env.git_version}`",
        f"- **Docker CLI**: `{env.docker_cli_version}`",
        f"- **Docker Daemon Available**: `{env.docker_daemon_available}` ({env.docker_daemon_message})",
        f"- **Harbor CLI Available**: `{env.harbor_cli_available}` (`{env.harbor_version}` | matches `0.25.x`: `{env.harbor_version_matches_0_25}`)",
        f"- **Baseline Git Clean**: `{report.baseline_git_clean}`",
        "",
        "## 2. Package Validation Summary",
        "",
        f"- **Packages Generated**: {report.total_packages}",
        f"- **Harbor 0.25.x Structural & Lint Valid**: {report.structural_and_harbor_valid_count} / {report.total_packages}",
        f"- **Docker Builds Passed**: {report.docker_builds_passed_count} / {report.total_packages}",
        "",
        "| Task ID | Files | Schema | `harbor lint` | Patch Apply | Docker Build | Ready |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]

    for pkg in report.packages:
        lines.append(
            f"| `{pkg.task_id}` | `{pkg.required_files_present}` | `{pkg.harbor_schema_valid}` | "
            f"`{pkg.harbor_lint_passed}` | `{pkg.solution_patch_applies_cleanly}` | "
            f"`{pkg.docker_build_status}` | **{pkg.package_ready_for_harbor_execution}** |"
        )

    lines.extend(["", "## 3. Prepared Harbor 0.25.x Phase 7 Commands", ""])
    for pkg in report.packages:
        lines.extend(
            [
                f"### `{pkg.task_id}`",
                f"- **NOP**: `{pkg.nop_command}`",
                f"- **ORACLE**: `{pkg.oracle_command}`",
                f"- **Docker Status**: {pkg.docker_build_message}",
                "",
            ]
        )

    return "\n".join(lines).rstrip() + "\n"
