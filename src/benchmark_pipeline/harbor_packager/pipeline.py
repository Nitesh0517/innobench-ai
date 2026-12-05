"""Orchestrator for Phase 6 Harbor 0.25.x Packaging and Validation."""

from __future__ import annotations

from pathlib import Path

from benchmark_pipeline.harbor_packager.models import HarborPackagingReport
from benchmark_pipeline.harbor_packager.models import TaskPackageValidationResult
from benchmark_pipeline.harbor_packager.packager import package_single_task
from benchmark_pipeline.harbor_packager.validator import render_packaging_report_md
from benchmark_pipeline.harbor_packager.validator import validate_task_package
from benchmark_pipeline.harbor_packager.validator import verify_environment
from benchmark_pipeline.ref_implementer.context_retriever import read_generated_tasks
from benchmark_pipeline.ref_implementer.patch_manager import _run_cmd
from benchmark_pipeline.ref_implementer.reviewer import write_deterministic_json


class HarborPackagingPipeline:
    """Packages Phase 3-5 outputs into Harbor 0.25.x compliant task directories."""

    def run(
        self,
        repo_path: Path,
        tasks_json_path: Path,
        refs_dir: Path,
        tests_dir: Path,
        output_dir: Path,
        jobs_dir: Path | None = None,
    ) -> tuple[HarborPackagingReport, dict[str, Path]]:
        """Assemble and validate all 5 Harbor 0.25.x task packages."""
        repo_root = Path(repo_path).resolve()
        refs_root = Path(refs_dir).resolve()
        tests_root = Path(tests_dir).resolve()
        out_root = Path(output_dir).resolve()
        out_root.mkdir(parents=True, exist_ok=True)

        pipeline_root = Path.cwd()
        if not (pipeline_root / ".venv-harbor").exists():
            candidate = repo_root.parents[1]
            if (candidate / ".venv-harbor").exists():
                pipeline_root = candidate

        jobs_root = (
            Path(jobs_dir).resolve()
            if jobs_dir is not None
            else (pipeline_root / "outputs" / "evaluation" / "harbor_jobs")
        )

        env_info = verify_environment(pipeline_root)
        tasks_bundle = read_generated_tasks(Path(tasks_json_path))

        package_results: list[TaskPackageValidationResult] = []
        written: dict[str, Path] = {}

        for task in tasks_bundle.tasks:
            task_dest = out_root / task.task_id
            package_single_task(
                task=task,
                ref_task_dir=refs_root / task.task_id,
                tests_task_dir=tests_root / task.task_id,
                dest_task_dir=task_dest,
            )
            validation = validate_task_package(
                task=task,
                task_dir=task_dest,
                baseline_repo=repo_root,
                pipeline_root=pipeline_root,
                env_info=env_info,
                jobs_root=jobs_root,
            )
            package_results.append(validation)
            written[f"{task.task_id}_dir"] = task_dest

        git_clean_res = _run_cmd(["git", "-C", str(repo_root), "status", "--ignored", "--short"])
        baseline_clean = git_clean_res.returncode == 0 and git_clean_res.stdout.strip() == ""

        valid_count = sum(1 for p in package_results if p.package_ready_for_harbor_execution)
        docker_ok_count = sum(1 for p in package_results if p.docker_build_status == "passed")

        report = HarborPackagingReport(
            repository_name=tasks_bundle.repository_name,
            base_commit=tasks_bundle.base_commit,
            environment=env_info,
            total_packages=len(package_results),
            structural_and_harbor_valid_count=valid_count,
            docker_builds_passed_count=docker_ok_count,
            baseline_git_clean=baseline_clean,
            packages=package_results,
        )

        val_json_path = out_root / "harbor_package_validation.json"
        report_md_path = out_root / "harbor_packaging_report.md"
        write_deterministic_json(val_json_path, report.model_dump(mode="json"))
        with report_md_path.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write(render_packaging_report_md(report))

        written["harbor_package_validation"] = val_json_path
        written["harbor_packaging_report"] = report_md_path
        return report, written
