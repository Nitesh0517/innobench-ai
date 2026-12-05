"""CLI entrypoint for Phase 7 Harbor NOP & Oracle Validation Engine."""

from __future__ import annotations

import argparse
from pathlib import Path

from benchmark_pipeline.harbor_evaluator.pipeline import HarborEvaluationPipeline


def build_parser() -> argparse.ArgumentParser:
    """Create CLI parser for Harbor NOP/Oracle evaluation."""
    parser = argparse.ArgumentParser(
        prog="evaluate-harbor",
        description="Execute Harbor 0.25.0 Docker builds, NOP, and Oracle validations.",
    )
    parser.add_argument("--repo", type=Path, default=Path("baselines/click"))
    parser.add_argument(
        "--tasks-json", type=Path, default=Path("outputs/task_generation/generated_tasks.json")
    )
    parser.add_argument(
        "--harbor-tasks-dir", type=Path, default=Path("outputs/harbor_tasks")
    )
    parser.add_argument(
        "--output-dir", type=Path, default=Path("outputs/harbor_validation")
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run Phase 7 Harbor evaluation pipeline."""
    args = build_parser().parse_args(argv)
    pipeline = HarborEvaluationPipeline()
    all_passed, summary, _ = pipeline.run(
        repo_path=args.repo,
        tasks_json_path=args.tasks_json,
        harbor_tasks_dir=args.harbor_tasks_dir,
        output_dir=args.output_dir,
    )

    if summary.blocker_reason:
        print(f"[BLOCKED] {summary.blocker_reason}")
    for entry in summary.tasks:
        print(
            f"[{entry.execution_status.upper()}] {entry.task_id} | "
            f"nop_reward={entry.nop_reward} | oracle_reward={entry.oracle_reward}"
        )
    print(
        f"Executed={summary.executed_tasks}/{summary.total_tasks} | "
        f"NOP=0.0: {summary.nop_expected_zero_count}/{summary.total_tasks} | "
        f"Oracle=1.0: {summary.oracle_expected_one_count}/{summary.total_tasks}"
    )
    if summary.blocker_reason:
        return 2
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
