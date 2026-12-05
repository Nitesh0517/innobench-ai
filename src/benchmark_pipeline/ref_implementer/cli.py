"""CLI entrypoint for Phase 4 Reference Implementation Generator."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from benchmark_pipeline.ref_implementer.pipeline import ReferenceImplementationPipeline


def build_parser() -> argparse.ArgumentParser:
    """Create CLI parser for reference implementation generation."""
    parser = argparse.ArgumentParser(
        prog="generate-refs",
        description="Generate and validate reference patches for Phase 3 tasks.",
    )
    parser.add_argument("--repo", type=Path, default=Path("baselines/click"))
    parser.add_argument(
        "--analysis-dir", type=Path, default=Path("outputs/repository_analysis")
    )
    parser.add_argument(
        "--tasks-json", type=Path, default=Path("outputs/task_generation/generated_tasks.json")
    )
    parser.add_argument(
        "--output-dir", type=Path, default=Path("outputs/reference_implementations")
    )
    parser.add_argument(
        "--provider",
        choices=["auto", "gemini", "openai", "anthropic", "fixture"],
        default="auto",
    )
    parser.add_argument("--model", type=str, default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run Phase 4 reference implementation generation and validation."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    args = build_parser().parse_args(argv)
    pipeline = ReferenceImplementationPipeline()
    patch_metas, validations, _ = pipeline.run(
        repo_path=args.repo,
        analysis_dir=args.analysis_dir,
        tasks_json_path=args.tasks_json,
        output_dir=args.output_dir,
        provider_name=args.provider,
        model=args.model,
    )

    for meta, val in zip(patch_metas, validations):
        print(
            f"[{val.validation_status.upper()}] {meta.task_id} | mode={meta.generation_mode} | "
            f"files={meta.modified_files} | +{meta.lines_added}/-{meta.lines_removed} | "
            f"pytest={val.regression_tests.passed} passed, {val.regression_tests.failed} failed"
        )

    all_passed = all(v.validation_status == "passed" for v in validations)
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
