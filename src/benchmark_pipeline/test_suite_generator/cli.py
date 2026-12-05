"""CLI entrypoint for Phase 5 Automated Test Generation Engine."""

from __future__ import annotations

import argparse
from pathlib import Path

from benchmark_pipeline.test_suite_generator.pipeline import TestGenerationPipeline


def build_parser() -> argparse.ArgumentParser:
    """Create CLI argument parser for Phase 5 test generation."""
    parser = argparse.ArgumentParser(
        prog="generate-tests",
        description="Generate, validate, and mutation-test feature suites for Phase 3/4 tasks.",
    )
    parser.add_argument("--repo", type=Path, default=Path("baselines/click"))
    parser.add_argument(
        "--tasks-json", type=Path, default=Path("outputs/task_generation/generated_tasks.json")
    )
    parser.add_argument(
        "--refs-dir", type=Path, default=Path("outputs/reference_implementations")
    )
    parser.add_argument(
        "--output-dir", type=Path, default=Path("outputs/generated_tests")
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Execute Phase 5 test generation and validation pipeline."""
    args = build_parser().parse_args(argv)
    pipeline = TestGenerationPipeline()
    validations, mutations, quality_report, _ = pipeline.run(
        repo_path=args.repo,
        tasks_json_path=args.tasks_json,
        refs_dir=args.refs_dir,
        output_dir=args.output_dir,
    )

    mut_by_id = {m.task_id: m for m in mutations}
    for val in validations:
        mut = mut_by_id[val.task_id]
        print(
            f"[{'PASSED' if val.validation_passed and mut.all_mutations_detected else 'FAILED'}] "
            f"{val.task_id} | baseline_feat={val.baseline_feature_run.passed}P/{val.baseline_feature_run.failed}F "
            f"| ref_feat={val.reference_feature_run.passed}P/{val.reference_feature_run.failed}F "
            f"| reg={val.reference_regression_run.passed}P/{val.reference_regression_run.failed}F "
            f"| mutations={mut.mutations_detected}/{mut.total_mutations}"
        )

    print(
        f"Total generated tests={quality_report.total_generated_tests} | "
        f"Mean quality={quality_report.mean_overall_score}/10.0"
    )
    return 0 if (quality_report.all_validations_passed and quality_report.all_mutations_detected) else 1


if __name__ == "__main__":
    raise SystemExit(main())
