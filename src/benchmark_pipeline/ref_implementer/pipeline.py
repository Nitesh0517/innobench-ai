"""Orchestrator for Phase 4 Reference Implementation Generation & Validation."""

from __future__ import annotations

import json
from pathlib import Path

from benchmark_pipeline.ref_implementer.context_retriever import read_generated_tasks
from benchmark_pipeline.ref_implementer.context_retriever import retrieve_source_context
from benchmark_pipeline.ref_implementer.implementer import generate_reference_implementation
from benchmark_pipeline.ref_implementer.models import PatchMetadata
from benchmark_pipeline.ref_implementer.models import ValidationReport
from benchmark_pipeline.ref_implementer.patch_manager import generate_patch_for_task
from benchmark_pipeline.ref_implementer.patch_manager import validate_patch_in_isolation
from benchmark_pipeline.ref_implementer.planner import build_implementation_plan
from benchmark_pipeline.ref_implementer.planner import render_implementation_plan_md
from benchmark_pipeline.ref_implementer.reviewer import render_reference_generation_report_md
from benchmark_pipeline.ref_implementer.reviewer import write_deterministic_json
from benchmark_pipeline.task_generator.llm_provider import LLMProvider


class ReferenceImplementationPipeline:
    """Generates and validates isolated reference patches for all generated tasks."""

    def run(
        self,
        repo_path: Path,
        analysis_dir: Path,
        tasks_json_path: Path,
        output_dir: Path,
        provider_name: str = "auto",
        model: str | None = None,
        custom_provider: LLMProvider | None = None,
    ) -> tuple[list[PatchMetadata], list[ValidationReport], dict[str, Path]]:
        """Execute Modules 1-8 across all five tasks in tasks_json_path."""
        repo_root = Path(repo_path).resolve()
        pipeline_root = Path(analysis_dir).resolve().parents[1]
        if not (pipeline_root / ".venv-baseline").exists():
            pipeline_root = Path.cwd()

        analysis_report = json.loads(
            (Path(analysis_dir) / "analysis_report.json").read_text(encoding="utf-8")
        )
        tasks_bundle = read_generated_tasks(Path(tasks_json_path))

        out_root = Path(output_dir)
        out_root.mkdir(parents=True, exist_ok=True)

        patch_metas: list[PatchMetadata] = []
        validations: list[ValidationReport] = []
        written: dict[str, Path] = {}

        for task in tasks_bundle.tasks:
            task_dir = out_root / task.task_id
            task_dir.mkdir(parents=True, exist_ok=True)

            context = retrieve_source_context(task, repo_root, analysis_report)
            plan = build_implementation_plan(task, context)
            plan_md_path = task_dir / "implementation_plan.md"
            with plan_md_path.open("w", encoding="utf-8", newline="\n") as fh:
                fh.write(render_implementation_plan_md(plan, context))

            impl_spec = generate_reference_implementation(
                task=task,
                plan=plan,
                context=context,
                repo_root=repo_root,
                provider_name=provider_name,
                model=model,
                custom_provider=custom_provider,
            )

            patch_path, patch_meta = generate_patch_for_task(
                baseline_repo=repo_root,
                repository_name=tasks_bundle.repository_name,
                spec=impl_spec,
                plan=plan,
                task_output_dir=task_dir,
            )
            meta_path = task_dir / "patch_metadata.json"
            write_deterministic_json(meta_path, patch_meta.model_dump(mode="json"))

            validation = validate_patch_in_isolation(
                baseline_repo=repo_root,
                pipeline_root=pipeline_root,
                patch_path=patch_path,
                patch_meta=patch_meta,
                plan=plan,
                context=context,
                task_spec=task,
            )
            val_path = task_dir / "validation_report.json"
            write_deterministic_json(val_path, validation.model_dump(mode="json"))

            patch_metas.append(patch_meta)
            validations.append(validation)
            written[f"{task.task_id}_plan"] = plan_md_path
            written[f"{task.task_id}_patch"] = patch_path
            written[f"{task.task_id}_metadata"] = meta_path
            written[f"{task.task_id}_validation"] = val_path

        summary_md_path = out_root / "reference_generation_report.md"
        with summary_md_path.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write(
                render_reference_generation_report_md(
                    repository_name=tasks_bundle.repository_name,
                    base_commit=tasks_bundle.base_commit,
                    patch_metas=patch_metas,
                    validations=validations,
                )
            )
        written["reference_generation_report"] = summary_md_path
        return patch_metas, validations, written
