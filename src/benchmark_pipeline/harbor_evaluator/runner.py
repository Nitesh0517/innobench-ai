"""Modules 1, 2, 3, 4: Environment Verification, Docker Builds, and Harbor Trial Runners."""

from __future__ import annotations

import shutil
import time
from pathlib import Path

from benchmark_pipeline.harbor_evaluator.analyzer import analyze_harbor_trial
from benchmark_pipeline.harbor_evaluator.models import DockerBuildResult
from benchmark_pipeline.harbor_evaluator.models import EnvironmentReport
from benchmark_pipeline.harbor_evaluator.models import HarborTrialResult
from benchmark_pipeline.harbor_packager.validator import REQUIRED_PACKAGE_FILES
from benchmark_pipeline.harbor_packager.validator import resolve_harbor_executable
from benchmark_pipeline.harbor_packager.validator import verify_environment
from benchmark_pipeline.ref_implementer.patch_manager import _run_cmd


def verify_evaluation_environment(
    pipeline_root: Path,
    harbor_tasks_dir: Path,
    expected_task_ids: list[str],
) -> EnvironmentReport:
    """Verify Python, Git, Docker CLI/daemon, Harbor 0.25.0, and all 5 task packages."""
    base_env = verify_environment(pipeline_root)

    verified_dirs: list[str] = []
    missing_dirs: list[str] = []
    for task_id in expected_task_ids:
        tdir = harbor_tasks_dir / task_id
        if tdir.is_dir() and all((tdir / rel).is_file() for rel in REQUIRED_PACKAGE_FILES):
            verified_dirs.append(tdir.as_posix())
        else:
            missing_dirs.append(tdir.as_posix())

    blockers: list[str] = []
    if not base_env.docker_daemon_available:
        blockers.append(f"Docker daemon unavailable: {base_env.docker_daemon_message}")
    if not base_env.harbor_cli_available or not base_env.harbor_version_matches_0_25:
        blockers.append(f"Harbor 0.25.x CLI unavailable (detected: {base_env.harbor_version})")
    if missing_dirs:
        blockers.append(f"Incomplete or missing Harbor task directories: {missing_dirs}")

    ready = len(blockers) == 0
    return EnvironmentReport(
        python_version=base_env.python_version,
        git_version=base_env.git_version,
        docker_cli_version=base_env.docker_cli_version,
        docker_daemon_available=base_env.docker_daemon_available,
        docker_daemon_message=base_env.docker_daemon_message,
        harbor_cli_available=base_env.harbor_cli_available,
        harbor_version=base_env.harbor_version,
        harbor_version_matches_0_25=base_env.harbor_version_matches_0_25,
        harbor_executable=base_env.harbor_executable,
        expected_task_ids=expected_task_ids,
        verified_task_dirs=verified_dirs,
        missing_task_dirs=missing_dirs,
        ready_for_container_execution=ready,
        blocker_reason="; ".join(blockers) if blockers else None,
    )


def build_task_docker_image(
    task_id: str,
    task_dir: Path,
    log_dir: Path,
) -> DockerBuildResult:
    """Build a Harbor task environment Dockerfile and record actual logs/timing."""
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "docker_build.log"
    tag = f"harbor-eval-{task_id.replace('_', '-')}:latest"
    env_dir = task_dir / "environment"
    cmd = ["docker", "build", "-t", tag, "-f", str(env_dir / "Dockerfile"), str(env_dir)]
    cmd_str = f"docker build -t {tag} -f { (env_dir / 'Dockerfile').as_posix() } {env_dir.as_posix()}"

    t0 = time.perf_counter()
    res = _run_cmd(cmd)
    duration = round(time.perf_counter() - t0, 2)
    combined = f"{res.stdout}\n{res.stderr}".strip()
    log_path.write_text(combined + "\n", encoding="utf-8")

    image_id = ""
    if res.returncode == 0:
        inspect_res = _run_cmd(["docker", "image", "inspect", "--format", "{{.Id}}", tag])
        if inspect_res.returncode == 0:
            image_id = inspect_res.stdout.strip()

    return DockerBuildResult(
        task_id=task_id,
        command=cmd_str,
        exit_code=res.returncode,
        duration_seconds=duration,
        image_tag=tag,
        image_id=image_id,
        status="passed" if res.returncode == 0 else "failed",
        log_path=log_path.as_posix(),
        error_message="" if res.returncode == 0 else combined[-500:],
    )


def run_harbor_trial(
    pipeline_root: Path,
    task_id: str,
    task_dir: Path,
    agent: str,
    job_out_dir: Path,
    log_dir: Path,
) -> HarborTrialResult:
    """Execute `harbor run -p <task_dir> -a <agent> -k 1 -o <out_dir> --no-delete -y`."""
    harbor_bin = resolve_harbor_executable(pipeline_root)
    if harbor_bin is None:
        raise FileNotFoundError("Harbor 0.25.x executable not found.")

    log_dir.mkdir(parents=True, exist_ok=True)
    if job_out_dir.exists():
        shutil.rmtree(job_out_dir)
    job_out_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        str(harbor_bin),
        "run",
        "-p",
        str(task_dir),
        "-a",
        agent,
        "-k",
        "1",
        "-o",
        str(job_out_dir),
        "--no-delete",
        "-y",
    ]
    cmd_str = (
        f"harbor run -p {task_dir.as_posix()} -a {agent} -k 1 "
        f"-o {job_out_dir.as_posix()} --no-delete -y"
    )

    t0 = time.perf_counter()
    res = _run_cmd(cmd)
    duration = round(time.perf_counter() - t0, 2)
    combined = f"{res.stdout}\n{res.stderr}".strip()
    (log_dir / "harbor_cli.log").write_text(combined + "\n", encoding="utf-8")

    return analyze_harbor_trial(
        task_id=task_id,
        agent=agent,
        command=cmd_str,
        exit_code=res.returncode,
        duration_seconds=duration,
        job_out_dir=job_out_dir,
        log_dir=log_dir,
        cli_output=combined,
    )
