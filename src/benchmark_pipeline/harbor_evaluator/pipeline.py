"""Modules 7 & 8: Harbor Evaluation Pipeline Orchestrator & Report Generator."""

from __future__ import annotations

from pathlib import Path

from benchmark_pipeline.harbor_evaluator.models import DockerBuildResult
from benchmark_pipeline.harbor_evaluator.models import HarborTrialResult
from benchmark_pipeline.harbor_evaluator.models import RewardSummary
from benchmark_pipeline.harbor_evaluator.models import TaskRewardEntry
from benchmark_pipeline.harbor_evaluator.models import TaskValidationResultsReport
from benchmark_pipeline.harbor_evaluator.models import TaskValidationSummary
from benchmark_pipeline.harbor_evaluator.runner import build_task_docker_image
from benchmark_pipeline.harbor_evaluator.runner import run_harbor_trial
from benchmark_pipeline.harbor_evaluator.runner import verify_evaluation_environment
from benchmark_pipeline.ref_implementer.context_retriever import read_generated_tasks
from benchmark_pipeline.ref_implementer.patch_manager import _run_cmd
from benchmark_pipeline.ref_implementer.reviewer import write_deterministic_json


def _collect_docker_and_wsl_env(env_report_dict: dict) -> dict:
    """Collect live Docker Engine, context, and WSL version details without modifying state."""
    ctx_res = _run_cmd(["docker", "context", "show"])
    ver_res = _run_cmd(["docker", "version", "--format", "{{json .}}"])
    wsl_res = _run_cmd(["wsl", "--version"])
    wsl_text = wsl_res.stdout.replace("\x00", "").strip() if wsl_res.returncode == 0 else ""
    return {
        "docker_cli_version": env_report_dict["docker_cli_version"],
        "docker_daemon_available": env_report_dict["docker_daemon_available"],
        "docker_daemon_message": env_report_dict["docker_daemon_message"],
        "docker_context": ctx_res.stdout.strip() if ctx_res.returncode == 0 else "",
        "docker_version_raw": ver_res.stdout.strip() if ver_res.returncode == 0 else "",
        "wsl_version_output": wsl_text,
    }


def _render_validation_report_md(
    env_report_dict: dict,
    results_report: TaskValidationResultsReport,
    reward_summary: RewardSummary,
) -> str:
    """Render consolidated Phase 7 Harbor Validation Markdown report."""
    lines: list[str] = [
        f"# Phase 7 Harbor 0.25.0 Validation Report: `{results_report.repository_name}`",
        "",
        "## 1. Environment Verification",
        "",
        f"- **Python**: `{env_report_dict['python_version']}`",
        f"- **Git**: `{env_report_dict['git_version']}`",
        f"- **Docker CLI**: `{env_report_dict['docker_cli_version']}`",
        f"- **Docker Daemon Available**: `{env_report_dict['docker_daemon_available']}` ({env_report_dict['docker_daemon_message']})",
        f"- **Harbor CLI**: `{env_report_dict['harbor_version']}` (`matches 0.25.x={env_report_dict['harbor_version_matches_0_25']}`)",
        f"- **Ready for Container Execution**: `{env_report_dict['ready_for_container_execution']}`",
        f"- **Baseline Git Clean**: `{results_report.baseline_git_clean}`",
        "",
    ]

    if results_report.blocker_reason:
        lines.extend(
            [
                "## 2. Execution Blocker",
                "",
                f"> **STOPPED PER MODULE 1**: {results_report.blocker_reason}",
                "",
                "Container builds and `harbor run` NOP/Oracle executions were **not fabricated** and were halted because the Docker daemon is unavailable.",
                "",
            ]
        )

    lines.extend(
        [
            "## 3. Task Validation & Reward Summary",
            "",
            f"- **Executed Tasks**: {reward_summary.executed_tasks} / {reward_summary.total_tasks}",
            f"- **NOP Rewards == 0.0**: {reward_summary.nop_expected_zero_count} / {reward_summary.total_tasks}",
            f"- **Oracle Rewards == 1.0**: {reward_summary.oracle_expected_one_count} / {reward_summary.total_tasks}",
            f"- **All Validations Passed**: `{reward_summary.all_validations_passed}`",
            "",
            "| Task ID | Docker Build | NOP Status / Reward | Oracle Status / Reward | NOP Spec | Oracle Spec | Overall |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
    )

    for task in results_report.tasks:
        nop_r = "N/A" if task.nop_result.reward is None else f"{task.nop_result.reward:.1f}"
        ora_r = "N/A" if task.oracle_result.reward is None else f"{task.oracle_result.reward:.1f}"
        lines.append(
            f"| `{task.task_id}` | `{task.docker_build.status}` | "
            f"`{task.nop_result.failure_category}` ({nop_r}) | "
            f"`{task.oracle_result.failure_category}` ({ora_r}) | "
            f"`{task.nop_passed_spec}` | `{task.oracle_passed_spec}` | **{task.overall_passed}** |"
        )

    return "\n".join(lines).rstrip() + "\n"


class HarborEvaluationPipeline:
    """Executes Phase 7 Docker builds, Harbor NOP/Oracle trials, and diagnostics."""

    def run(
        self,
        repo_path: Path,
        tasks_json_path: Path,
        harbor_tasks_dir: Path,
        output_dir: Path,
    ) -> tuple[bool, RewardSummary, dict[str, Path]]:
        """Run Module 1-8 evaluation and write all Phase 7 outputs."""
        repo_root = Path(repo_path).resolve()
        harbor_tasks_root = Path(harbor_tasks_dir).resolve()
        out_root = Path(output_dir).resolve()
        logs_root = out_root / "logs"
        out_root.mkdir(parents=True, exist_ok=True)
        logs_root.mkdir(parents=True, exist_ok=True)

        pipeline_root = Path.cwd()
        if not (pipeline_root / ".venv-harbor").exists():
            candidate = repo_root.parents[1]
            if (candidate / ".venv-harbor").exists():
                pipeline_root = candidate

        tasks_bundle = read_generated_tasks(Path(tasks_json_path))
        task_ids = [t.task_id for t in tasks_bundle.tasks]

        # Module 1: Verify environment
        env_report = verify_evaluation_environment(
            pipeline_root=pipeline_root,
            harbor_tasks_dir=harbor_tasks_root,
            expected_task_ids=task_ids,
        )

        summaries: list[TaskValidationSummary] = []
        reward_entries: list[TaskRewardEntry] = []

        if not env_report.ready_for_container_execution:
            # Stop container execution and record explicit blocker artifacts per Module 1
            blocker_msg = env_report.blocker_reason or "Container execution environment unavailable."
            for task_id in task_ids:
                task_dir = harbor_tasks_root / task_id
                task_log_dir = logs_root / task_id
                nop_log_dir = task_log_dir / "nop"
                oracle_log_dir = task_log_dir / "oracle"
                nop_log_dir.mkdir(parents=True, exist_ok=True)
                oracle_log_dir.mkdir(parents=True, exist_ok=True)

                (nop_log_dir / "blocker.log").write_text(blocker_msg + "\n", encoding="utf-8")
                (oracle_log_dir / "blocker.log").write_text(blocker_msg + "\n", encoding="utf-8")

                docker_res = DockerBuildResult(
                    task_id=task_id,
                    command=f"docker build -t harbor-eval-{task_id.replace('_', '-')} ...",
                    exit_code=None,
                    image_tag=f"harbor-eval-{task_id.replace('_', '-')}:latest",
                    status="blocked_docker_unavailable",
                    log_path=(task_log_dir / "docker_build.log").as_posix(),
                    error_message=blocker_msg,
                )
                nop_out = (out_root / "harbor_jobs" / task_id / "nop").as_posix()
                oracle_out = (out_root / "harbor_jobs" / task_id / "oracle").as_posix()
                nop_res = HarborTrialResult(
                    task_id=task_id,
                    agent="nop",
                    command=f"harbor run -p {task_dir.as_posix()} -a nop -k 1 -o {nop_out} --no-delete -y",
                    container_status="not_executed_docker_unavailable",
                    failure_category="blocked_docker_unavailable",
                    execution_errors=[blocker_msg],
                    log_dir=nop_log_dir.as_posix(),
                    diagnostics=blocker_msg,
                )
                oracle_res = HarborTrialResult(
                    task_id=task_id,
                    agent="oracle",
                    command=f"harbor run -p {task_dir.as_posix()} -a oracle -k 1 -o {oracle_out} --no-delete -y",
                    container_status="not_executed_docker_unavailable",
                    failure_category="blocked_docker_unavailable",
                    execution_errors=[blocker_msg],
                    log_dir=oracle_log_dir.as_posix(),
                    diagnostics=blocker_msg,
                )
                summaries.append(
                    TaskValidationSummary(
                        task_id=task_id,
                        docker_build=docker_res,
                        nop_result=nop_res,
                        oracle_result=oracle_res,
                        nop_passed_spec=False,
                        oracle_passed_spec=False,
                        overall_passed=False,
                    )
                )
                reward_entries.append(
                    TaskRewardEntry(
                        task_id=task_id,
                        nop_reward=None,
                        oracle_reward=None,
                        nop_passed_spec=False,
                        oracle_passed_spec=False,
                        execution_status="blocked_docker_unavailable",
                    )
                )
        else:
            for task_id in task_ids:
                task_dir = harbor_tasks_root / task_id
                task_log_dir = logs_root / task_id
                docker_res = build_task_docker_image(task_id, task_dir, task_log_dir)

                nop_res = run_harbor_trial(
                    pipeline_root=pipeline_root,
                    task_id=task_id,
                    task_dir=task_dir,
                    agent="nop",
                    job_out_dir=out_root / "harbor_jobs" / task_id / "nop",
                    log_dir=task_log_dir / "nop",
                )
                oracle_res = run_harbor_trial(
                    pipeline_root=pipeline_root,
                    task_id=task_id,
                    task_dir=task_dir,
                    agent="oracle",
                    job_out_dir=out_root / "harbor_jobs" / task_id / "oracle",
                    log_dir=task_log_dir / "oracle",
                )

                nop_ok = (
                    nop_res.reward == 0.0
                    and nop_res.failure_category == "expected_nop_feature_failure"
                    and nop_res.regression_tests_failed == 0
                )
                oracle_ok = (
                    oracle_res.reward == 1.0
                    and oracle_res.failure_category == "none"
                    and oracle_res.feature_tests_failed == 0
                    and oracle_res.regression_tests_failed == 0
                )
                overall = docker_res.status == "passed" and nop_ok and oracle_ok

                summaries.append(
                    TaskValidationSummary(
                        task_id=task_id,
                        docker_build=docker_res,
                        nop_result=nop_res,
                        oracle_result=oracle_res,
                        nop_passed_spec=nop_ok,
                        oracle_passed_spec=oracle_ok,
                        overall_passed=overall,
                    )
                )
                reward_entries.append(
                    TaskRewardEntry(
                        task_id=task_id,
                        nop_reward=nop_res.reward,
                        oracle_reward=oracle_res.reward,
                        nop_passed_spec=nop_ok,
                        oracle_passed_spec=oracle_ok,
                        execution_status="passed" if overall else "failed",
                    )
                )

        git_clean_res = _run_cmd(["git", "-C", str(repo_root), "status", "--ignored", "--short"])
        baseline_clean = git_clean_res.returncode == 0 and git_clean_res.stdout.strip() == ""

        executed_count = sum(
            1 for s in summaries if s.nop_result.container_status != "not_executed_docker_unavailable"
        )
        nop_zero_count = sum(1 for s in summaries if s.nop_passed_spec)
        oracle_one_count = sum(1 for s in summaries if s.oracle_passed_spec)
        all_passed = (
            env_report.ready_for_container_execution
            and baseline_clean
            and len(summaries) == len(task_ids)
            and all(s.overall_passed for s in summaries)
        )

        results_report = TaskValidationResultsReport(
            repository_name=tasks_bundle.repository_name,
            base_commit=tasks_bundle.base_commit,
            harbor_version=env_report.harbor_version,
            docker_daemon_available=env_report.docker_daemon_available,
            baseline_git_clean=baseline_clean,
            blocker_reason=env_report.blocker_reason,
            tasks=summaries,
        )
        reward_summary = RewardSummary(
            repository_name=tasks_bundle.repository_name,
            base_commit=tasks_bundle.base_commit,
            harbor_version=env_report.harbor_version,
            docker_daemon_available=env_report.docker_daemon_available,
            total_tasks=len(summaries),
            executed_tasks=executed_count,
            nop_expected_zero_count=nop_zero_count,
            oracle_expected_one_count=oracle_one_count,
            all_validations_passed=all_passed,
            blocker_reason=env_report.blocker_reason,
            tasks=reward_entries,
        )

        docker_env_json = out_root / "docker_environment_report.json"
        docker_build_json = out_root / "docker_build_report.json"
        env_json = out_root / "harbor_environment_report.json"
        res_json = out_root / "task_validation_results.json"
        rew_json = out_root / "reward_summary.json"
        rep_md = out_root / "harbor_validation_report.md"

        docker_env_payload = _collect_docker_and_wsl_env(env_report.model_dump(mode="json"))
        docker_build_payload = {
            "repository_name": tasks_bundle.repository_name,
            "base_commit": tasks_bundle.base_commit,
            "total_builds": len(summaries),
            "passed_builds": sum(1 for s in summaries if s.docker_build.status == "passed"),
            "failed_builds": sum(1 for s in summaries if s.docker_build.status == "failed"),
            "builds": [s.docker_build.model_dump(mode="json") for s in summaries],
        }

        write_deterministic_json(docker_env_json, docker_env_payload)
        write_deterministic_json(docker_build_json, docker_build_payload)
        write_deterministic_json(env_json, env_report.model_dump(mode="json"))
        write_deterministic_json(res_json, results_report.model_dump(mode="json"))
        write_deterministic_json(rew_json, reward_summary.model_dump(mode="json"))

        md_text = _render_validation_report_md(
            env_report.model_dump(mode="json"), results_report, reward_summary
        )
        with rep_md.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write(md_text)

        written = {
            "docker_environment_report": docker_env_json,
            "docker_build_report": docker_build_json,
            "harbor_environment_report": env_json,
            "task_validation_results": res_json,
            "reward_summary": rew_json,
            "harbor_validation_report": rep_md,
        }
        return all_passed, reward_summary, written
