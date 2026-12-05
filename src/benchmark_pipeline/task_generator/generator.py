"""Task Generation Pipeline orchestrator and deterministic report writer."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from benchmark_pipeline.task_generator.context_builder import build_repository_context
from benchmark_pipeline.task_generator.context_builder import render_task_generation_prompt
from benchmark_pipeline.task_generator.diversity_engine import evaluate_and_filter_diversity
from benchmark_pipeline.task_generator.llm_provider import FixtureLLMProvider
from benchmark_pipeline.task_generator.llm_provider import LLMProvider
from benchmark_pipeline.task_generator.llm_provider import create_live_provider
from benchmark_pipeline.task_generator.llm_provider import detect_available_providers
from benchmark_pipeline.task_generator.models import FeatureTaskSpec
from benchmark_pipeline.task_generator.models import GeneratedTasksBundle
from benchmark_pipeline.task_generator.models import LLMGenerationMetadata
from benchmark_pipeline.task_generator.models import TaskGenerationLLMOutput
from benchmark_pipeline.task_generator.models import TaskQualityReport
from benchmark_pipeline.task_generator.models import ValidatedOpportunitiesReport
from benchmark_pipeline.task_generator.opportunity_validator import validate_opportunities
from benchmark_pipeline.task_generator.quality_scorer import score_task_suite
from benchmark_pipeline.task_generator.sample_fixtures import get_validated_click_fixture_json

logger = logging.getLogger(__name__)


def _write_deterministic_json(path: Path, payload: dict) -> None:
    """Write sorted-key JSON with LF line endings for byte-level reproducibility."""
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def _render_markdown_report(
    validated_ops: ValidatedOpportunitiesReport,
    tasks_bundle: GeneratedTasksBundle,
    quality_report: TaskQualityReport,
) -> str:
    """Render a comprehensive Markdown summary of Phase 3 task generation."""
    meta = tasks_bundle.generation_metadata
    lines: list[str] = [
        f"# Phase 3 Task Generation Report: `{tasks_bundle.repository_name}`",
        "",
        "## 1. Execution & Provider Metadata",
        "",
        f"- **Repository**: `{tasks_bundle.repository_name}`",
        f"- **Pinned Base Commit**: `{tasks_bundle.base_commit}`",
        f"- **Provider**: `{meta.provider}` (`mode={meta.mode}`)",
        f"- **Model**: `{meta.model}`",
        f"- **Attempts**: {meta.attempts}",
        f"- **Tasks Generated**: {tasks_bundle.task_count}",
        f"- **Mean Quality Score**: {quality_report.mean_overall_score} / 10.0",
        f"- **Diversity Passed**: `{quality_report.diversity_report.diversity_passed}` "
        f"(max pairwise overlap = `{quality_report.diversity_report.max_pair_overlap:.4f}`, "
        f"mean = `{quality_report.diversity_report.mean_pair_overlap:.4f}`)",
        "",
        "## 2. Opportunity Validation Summary",
        "",
        f"Evaluated **{validated_ops.total_evaluated}** Phase 2 candidates: "
        f"**{validated_ops.accepted_count}** accepted, **{validated_ops.rejected_count}** rejected.",
        "",
        "| Opportunity ID | Decision | Valid | Overlaps Found | Modules |",
        "| --- | --- | --- | ---: | --- |",
    ]

    for res in validated_ops.results:
        mods = ", ".join(f"`{m}`" for m in res.relevant_source_modules)
        lines.append(
            f"| `{res.opportunity_id}` | `{res.decision}` | `{res.is_valid}` | "
            f"{len(res.existing_overlaps)} | {mods} |"
        )

    lines.extend(["", "## 3. Generated Feature-Development Tasks", ""])
    scores_by_id = {s.task_id: s for s in quality_report.task_scores}

    for idx, task in enumerate(tasks_bundle.tasks, 1):
        sc = scores_by_id.get(task.task_id)
        score_str = f"{sc.overall_score}/10.0" if sc else "N/A"
        lines.extend(
            [
                f"### {idx}. {task.feature_title} (`{task.task_id}`)",
                f"- **Opportunity**: `{task.opportunity_id}` | **Complexity**: `{task.estimated_implementation_complexity}` | **Quality**: `{score_str}`",
                f"- **Target Modules**: {', '.join(f'`{m}`' for m in task.relevant_source_modules)}",
                f"- **Base Commit**: `{task.base_commit}`",
                f"- **Problem Statement**: {task.problem_statement}",
                f"- **Novelty Evidence**: {task.novelty_evidence}",
                f"- **API Changes**: {', '.join(f'`{a}`' for a in task.api_changes_summary)}",
                "",
            ]
        )

    lines.extend(
        [
            "## 4. Pairwise Diversity Matrix",
            "",
            "| Task A | Task B | Core | Interaction | API | Arch | Criteria | Overall | Duplicate |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
        ]
    )
    for pair in quality_report.diversity_report.pairwise_comparisons:
        lines.append(
            f"| `{pair.task_a}` | `{pair.task_b}` | {pair.core_behavior_similarity:.2f} | "
            f"{pair.user_interaction_similarity:.2f} | {pair.api_changes_similarity:.2f} | "
            f"{pair.architecture_similarity:.2f} | {pair.acceptance_criteria_similarity:.2f} | "
            f"{pair.overall_overlap_score:.4f} | `{pair.flagged_duplicate}` |"
        )

    lines.extend(
        [
            "",
            "## 5. Task Quality Breakdown",
            "",
            "| Task ID | Clarity | Feasibility | Novelty | Testability | Relevance | Diversity | Safety | Overall |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for sc in quality_report.task_scores:
        lines.append(
            f"| `{sc.task_id}` | {sc.requirement_clarity.score:.2f} | "
            f"{sc.technical_feasibility.score:.2f} | {sc.feature_novelty.score:.2f} | "
            f"{sc.testability.score:.2f} | {sc.repository_relevance.score:.2f} | "
            f"{sc.functional_diversity.score:.2f} | {sc.regression_safety.score:.2f} | "
            f"**{sc.overall_score:.2f}** |"
        )

    return "\n".join(lines).rstrip() + "\n"


class TaskGenerationPipeline:
    """End-to-end Phase 3 AI Task Generation Pipeline."""

    def run(
        self,
        repo_path: Path,
        analysis_dir: Path,
        output_dir: Path,
        provider_name: str = "auto",
        model: str | None = None,
        custom_provider: LLMProvider | None = None,
        overlap_threshold: float = 0.45,
        target_task_count: int = 5,
    ) -> tuple[ValidatedOpportunitiesReport, GeneratedTasksBundle, TaskQualityReport, dict[str, Path]]:
        """Execute context building, opportunity validation, generation, diversity, and scoring."""
        repo_root = Path(repo_path).resolve()
        context, analysis_report = build_repository_context(Path(analysis_dir))
        validated_ops = validate_opportunities(repo_root=repo_root, analysis_report=analysis_report)
        prompt_text = render_task_generation_prompt(context, validated_ops)

        provider = self._resolve_provider(
            provider_name=provider_name,
            model=model,
            custom_provider=custom_provider,
        )

        llm_output, metadata = provider.generate_structured(
            prompt=prompt_text,
            response_schema=TaskGenerationLLMOutput,
        )

        # Normalize fixture latency for byte-level determinism while keeping real API timing.
        if metadata.mode == "sample_fixture":
            metadata = LLMGenerationMetadata(
                provider=metadata.provider,
                model=metadata.model,
                mode=metadata.mode,
                attempts=metadata.attempts,
                latency_ms=0.0,
                timeout_seconds=metadata.timeout_seconds,
                response_validated=metadata.response_validated,
            )

        accepted_tasks, diversity_report = evaluate_and_filter_diversity(
            candidates=llm_output.tasks,
            overlap_threshold=overlap_threshold,
        )

        # If a live provider returned overlapping candidates, request targeted replacements once.
        if (
            len(accepted_tasks) < target_task_count
            and metadata.mode == "live_api"
            and diversity_report.rejected_candidates
        ):
            needed = target_task_count - len(accepted_tasks)
            existing_titles = [t.feature_title for t in accepted_tasks]
            regen_prompt = (
                f"{prompt_text}\n\n"
                f"REGENERATION REQUIRED: Generate {needed} replacement task(s) that do NOT overlap "
                f"with these already-accepted tasks: {existing_titles}. "
                f"Rejected overlaps: {[r.reason for r in diversity_report.rejected_candidates]}"
            )
            extra_output, _ = provider.generate_structured(
                prompt=regen_prompt,
                response_schema=TaskGenerationLLMOutput,
            )
            combined: list[FeatureTaskSpec] = [*accepted_tasks, *extra_output.tasks]
            accepted_tasks, diversity_report = evaluate_and_filter_diversity(
                candidates=combined,
                overlap_threshold=overlap_threshold,
            )

        final_tasks = accepted_tasks[:target_task_count]
        if len(final_tasks) != target_task_count:
            raise ValueError(
                f"Expected {target_task_count} distinct validated tasks, got {len(final_tasks)} "
                f"(rejected {len(diversity_report.rejected_candidates)} duplicate candidates)."
            )

        # Verify every task pins the exact baseline commit and valid opportunity
        for task in final_tasks:
            if task.base_commit != context.base_commit_hash:
                raise ValueError(
                    f"Task {task.task_id} targets commit {task.base_commit}, "
                    f"expected {context.base_commit_hash}."
                )

        tasks_bundle = GeneratedTasksBundle(
            repository_name=context.repository_name,
            base_commit=context.base_commit_hash,
            generation_metadata=metadata,
            task_count=len(final_tasks),
            tasks=final_tasks,
        )

        quality_report = score_task_suite(
            repository_name=context.repository_name,
            base_commit=context.base_commit_hash,
            generation_metadata=metadata,
            tasks=final_tasks,
            analysis_report=analysis_report,
            validated_opportunities=validated_ops,
            diversity_report=diversity_report,
        )

        written = self._write_outputs(
            output_dir=Path(output_dir),
            prompt_text=prompt_text,
            validated_ops=validated_ops,
            tasks_bundle=tasks_bundle,
            quality_report=quality_report,
        )
        return validated_ops, tasks_bundle, quality_report, written

    def _resolve_provider(
        self,
        provider_name: str,
        model: str | None,
        custom_provider: LLMProvider | None,
    ) -> LLMProvider:
        if custom_provider is not None:
            return custom_provider

        normalized = provider_name.strip().lower()
        if normalized == "fixture":
            return FixtureLLMProvider(raw_response=get_validated_click_fixture_json())

        if normalized == "auto":
            availability = detect_available_providers()
            if availability.gemini:
                return create_live_provider("gemini", model=model)
            if availability.openai:
                return create_live_provider("openai", model=model)
            if availability.anthropic:
                return create_live_provider("anthropic", model=model)
            logger.warning(
                "No external LLM API keys detected (%s); falling back to validated sample fixture.",
                availability.env_vars_checked,
            )
            return FixtureLLMProvider(raw_response=get_validated_click_fixture_json())

        return create_live_provider(normalized, model=model)

    def _write_outputs(
        self,
        output_dir: Path,
        prompt_text: str,
        validated_ops: ValidatedOpportunitiesReport,
        tasks_bundle: GeneratedTasksBundle,
        quality_report: TaskQualityReport,
    ) -> dict[str, Path]:
        output_dir.mkdir(parents=True, exist_ok=True)
        prompts_dir = output_dir / "prompts"
        prompts_dir.mkdir(parents=True, exist_ok=True)

        opp_path = output_dir / "opportunities_validated.json"
        tasks_path = output_dir / "generated_tasks.json"
        quality_path = output_dir / "task_quality_report.json"
        md_path = output_dir / "task_generation_report.md"
        prompt_path = prompts_dir / "task_generation_prompt.md"

        _write_deterministic_json(opp_path, validated_ops.model_dump(mode="json"))
        _write_deterministic_json(tasks_path, tasks_bundle.model_dump(mode="json"))
        _write_deterministic_json(quality_path, quality_report.model_dump(mode="json"))

        with prompt_path.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write(prompt_text)

        md_content = _render_markdown_report(validated_ops, tasks_bundle, quality_report)
        with md_path.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write(md_content)

        return {
            "opportunities_validated": opp_path,
            "generated_tasks": tasks_path,
            "task_quality_report": quality_path,
            "task_generation_report": md_path,
            "task_generation_prompt": prompt_path,
        }
