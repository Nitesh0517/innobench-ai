"""CLI entrypoint for Phase 3 AI Task Generation Engine."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from benchmark_pipeline.task_generator.generator import TaskGenerationPipeline
from benchmark_pipeline.task_generator.llm_provider import detect_available_providers


def build_parser() -> argparse.ArgumentParser:
    """Create CLI argument parser for task generation."""
    parser = argparse.ArgumentParser(
        prog="generate-tasks",
        description="Generate validated, diverse feature-development tasks from Phase 2 analysis.",
    )
    parser.add_argument("--repo", type=Path, default=Path("baselines/click"))
    parser.add_argument(
        "--analysis-dir", type=Path, default=Path("outputs/repository_analysis")
    )
    parser.add_argument(
        "--output-dir", type=Path, default=Path("outputs/task_generation")
    )
    parser.add_argument(
        "--provider",
        choices=["auto", "gemini", "openai", "anthropic", "fixture"],
        default="auto",
        help="LLM provider ('auto' uses available env API key or falls back to validated fixture).",
    )
    parser.add_argument("--model", type=str, default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run Phase 3 task generation pipeline."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    args = build_parser().parse_args(argv)
    avail = detect_available_providers()
    print(f"API Key Availability: {avail.env_vars_checked}")

    pipeline = TaskGenerationPipeline()
    validated_ops, tasks_bundle, quality_report, written = pipeline.run(
        repo_path=args.repo,
        analysis_dir=args.analysis_dir,
        output_dir=args.output_dir,
        provider_name=args.provider,
        model=args.model,
    )

    print(
        f"Opportunities: {validated_ops.accepted_count}/{validated_ops.total_evaluated} accepted, "
        f"{validated_ops.rejected_count} rejected"
    )
    print(
        f"Generated {tasks_bundle.task_count} tasks via provider={tasks_bundle.generation_metadata.provider} "
        f"({tasks_bundle.generation_metadata.mode})"
    )
    print(
        f"Diversity passed={quality_report.diversity_report.diversity_passed} | "
        f"Mean quality={quality_report.mean_overall_score}/10.0"
    )
    for label, path in written.items():
        print(f"Wrote {label}: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
