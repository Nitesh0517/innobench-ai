"""Orchestrator for Phase 5 Automated Test Generation, Validation, and Mutation Testing."""

from __future__ import annotations

import json
from pathlib import Path

from benchmark_pipeline.ref_implementer.context_retriever import read_generated_tasks
from benchmark_pipeline.ref_implementer.models import ValidationReport as RefValidationReport
from benchmark_pipeline.ref_implementer.reviewer import write_deterministic_json
from benchmark_pipeline.test_suite_generator.models import TaskMutationReport
from benchmark_pipeline.test_suite_generator.models import TaskTestQualityBreakdown
from benchmark_pipeline.test_suite_generator.models import TaskTestValidationReport
from benchmark_pipeline.test_suite_generator.models import TestQualityReport
from benchmark_pipeline.test_suite_generator.mutation_tester import run_mutation_checks
from benchmark_pipeline.test_suite_generator.pytest_generator import generate_feature_tests_for_task
from benchmark_pipeline.test_suite_generator.requirement_analyzer import analyze_task_requirements
from benchmark_pipeline.test_suite_generator.scorer import build_test_quality_report
from benchmark_pipeline.test_suite_generator.scorer import score_task_tests
from benchmark_pipeline.test_suite_generator.validator import validate_task_tests


def _render_test_generation_report_md(
    quality_report: TestQualityReport,
    validations: list[TaskTestValidationReport],
    mutations: list[TaskMutationReport],
) -> str:
    """Render deterministic Markdown summary of Phase 5 generation, validation, and mutations."""
    lines: list[str] = [
        f"# Phase 5 Automated Test Generation Report: `{quality_report.repository_name}`",
        "",
        "## 1. Overview",
        "",
        f"- **Repository**: `{quality_report.repository_name}`",
        f"- **Pinned Base Commit**: `{quality_report.base_commit}`",
        f"- **Tasks Processed**: {quality_report.total_tasks}",
        f"- **Total Feature Tests Generated (runtime cases)**: {quality_report.total_generated_tests}",
        f"- **All Baseline/Reference Validations Passed**: `{quality_report.all_validations_passed}`",
        f"- **All Controlled Mutations Detected**: `{quality_report.all_mutations_detected}`",
        f"- **Mean Test Quality Score**: `{quality_report.mean_overall_score} / 10.0`",
        "",
        "## 2. Per-Task Test & Mutation Results",
        "",
        "| Task ID | Baseline Feature | Reference Feature | Regression (Base -> Ref) | Mutations Detected | Quality | Status |",
        "| --- | --- | --- | --- | ---: | ---: | --- |",
    ]

    mut_by_id = {m.task_id: m for m in mutations}
    score_by_id = {s.task_id: s for s in quality_report.task_scores}

    for val in validations:
        mut = mut_by_id[val.task_id]
        sc = score_by_id[val.task_id]
        bf = f"{val.baseline_feature_run.passed}P / {val.baseline_feature_run.failed}F (exit={val.baseline_feature_run.exit_code})"
        rf = f"{val.reference_feature_run.passed}P / {val.reference_feature_run.failed}F (exit={val.reference_feature_run.exit_code})"
        reg = f"{val.baseline_regression_run.passed}P -> {val.reference_regression_run.passed}P"
        mut_str = f"{mut.mutations_detected}/{mut.total_mutations}"
        status = "passed" if (val.validation_passed and mut.all_mutations_detected) else "failed"
        lines.append(
            f"| `{val.task_id}` | {bf} | {rf} | {reg} | {mut_str} | {sc.overall_score:.2f} | **{status}** |"
        )

    lines.extend(["", "## 3. Controlled Mutation Details", ""])
    for mut in mutations:
        lines.append(f"### `{mut.task_id}` ({mut.mutations_detected}/{mut.total_mutations} detected)")
        for item in mut.results:
            lines.append(
                f"- `{item.mutation_id}` (`{item.target_file}`): detected=`{item.detected}`, "
                f"exit=`{item.actual_exit_code}`, failed_tests={item.failed_tests_detected}"
            )
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


class TestGenerationPipeline:
    """End-to-end Phase 5 Automated Test Generation & Validation Pipeline."""

    def run(
        self,
        repo_path: Path,
        tasks_json_path: Path,
        refs_dir: Path,
        output_dir: Path,
    ) -> tuple[list[TaskTestValidationReport], list[TaskMutationReport], TestQualityReport, dict[str, Path]]:
        """Generate, validate, and mutation-test suites for all Phase 3/4 tasks."""
        repo_root = Path(repo_path).resolve()
        refs_root = Path(refs_dir).resolve()
        pipeline_root = Path.cwd()
        if not (pipeline_root / ".venv-baseline").exists():
            candidate = repo_root.parents[1]
            if (candidate / ".venv-baseline").exists():
                pipeline_root = candidate

        tasks_bundle = read_generated_tasks(Path(tasks_json_path))
        out_root = Path(output_dir)
        out_root.mkdir(parents=True, exist_ok=True)

        validations: list[TaskTestValidationReport] = []
        mutations: list[TaskMutationReport] = []
        breakdowns: list[TaskTestQualityBreakdown] = []
        written: dict[str, Path] = {}

        for task in tasks_bundle.tasks:
            task_out_dir = out_root / task.task_id
            task_out_dir.mkdir(parents=True, exist_ok=True)

            ref_task_dir = refs_root / task.task_id
            patch_path = ref_task_dir / "solution.patch"
            ref_val_path = ref_task_dir / "validation_report.json"
            if not patch_path.is_file() or not ref_val_path.is_file():
                raise FileNotFoundError(
                    f"Missing Phase 4 patch or validation report in {ref_task_dir}"
                )

            ref_val = RefValidationReport.model_validate(
                json.loads(ref_val_path.read_text(encoding="utf-8"))
            )
            regression_files = list(ref_val.regression_tests.test_files)

            req_analysis, scenarios = analyze_task_requirements(task)
            test_file_path, f2p, p2p, gen_mode = generate_feature_tests_for_task(
                task=task,
                regression_test_files=regression_files,
                output_task_dir=task_out_dir,
            )

            scenarios_payload = {
                "task_id": task.task_id,
                "base_commit": task.base_commit,
                "generation_mode": gen_mode,
                "is_ai_generated": False,
                "requirement_analysis": req_analysis.model_dump(mode="json"),
                "scenarios": [s.model_dump(mode="json") for s in scenarios],
            }
            scenarios_path = task_out_dir / "test_scenarios.json"
            f2p_path = task_out_dir / "fail_to_pass.json"
            p2p_path = task_out_dir / "pass_to_pass.json"
            write_deterministic_json(scenarios_path, scenarios_payload)
            write_deterministic_json(f2p_path, f2p.model_dump(mode="json"))
            write_deterministic_json(p2p_path, p2p.model_dump(mode="json"))

            validation_report = validate_task_tests(
                baseline_repo=repo_root,
                pipeline_root=pipeline_root,
                test_file_path=test_file_path,
                patch_path=patch_path,
                f2p=f2p,
                p2p=p2p,
                generation_mode=gen_mode,
                is_ai_generated=False,
            )
            val_path = task_out_dir / "validation_report.json"
            write_deterministic_json(val_path, validation_report.model_dump(mode="json"))

            mutation_report = run_mutation_checks(
                baseline_repo=repo_root,
                pipeline_root=pipeline_root,
                task_id=task.task_id,
                base_commit=task.base_commit,
                patch_path=patch_path,
                test_file_path=test_file_path,
            )
            mut_path = task_out_dir / "mutation_report.json"
            write_deterministic_json(mut_path, mutation_report.model_dump(mode="json"))

            breakdown = score_task_tests(
                req_analysis=req_analysis,
                scenarios=scenarios,
                validation=validation_report,
                mutation=mutation_report,
            )

            validations.append(validation_report)
            mutations.append(mutation_report)
            breakdowns.append(breakdown)
            written[f"{task.task_id}_test_feature"] = test_file_path
            written[f"{task.task_id}_fail_to_pass"] = f2p_path
            written[f"{task.task_id}_pass_to_pass"] = p2p_path
            written[f"{task.task_id}_scenarios"] = scenarios_path
            written[f"{task.task_id}_validation"] = val_path
            written[f"{task.task_id}_mutation"] = mut_path

        quality_report = build_test_quality_report(
            repository_name=tasks_bundle.repository_name,
            base_commit=tasks_bundle.base_commit,
            breakdowns=breakdowns,
            validations=validations,
            mutations=mutations,
        )
        quality_path = out_root / "test_quality_report.json"
        write_deterministic_json(quality_path, quality_report.model_dump(mode="json"))

        report_md_path = out_root / "test_generation_report.md"
        with report_md_path.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write(_render_test_generation_report_md(quality_report, validations, mutations))

        written["test_quality_report"] = quality_path
        written["test_generation_report"] = report_md_path
        return validations, mutations, quality_report, written
