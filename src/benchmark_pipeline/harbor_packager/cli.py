"""CLI entrypoint for Phase 6 Harbor 0.25.x Task Packaging Engine."""

from __future__ import annotations

import argparse
from pathlib import Path

from benchmark_pipeline.harbor_packager.pipeline import HarborPackagingPipeline


def build_parser() -> argparse.ArgumentParser:
    """Create CLI argument parser for Harbor packaging."""
    parser = argparse.ArgumentParser(
        prog="package-harbor",
        description="Package generated tasks, patches, and tests into Harbor 0.25.x directories.",
    )
    parser.add_argument("--repo", type=Path, default=Path("baselines/click"))
    parser.add_argument(
        "--tasks-json", type=Path, default=Path("outputs/task_generation/generated_tasks.json")
    )
    parser.add_argument(
        "--refs-dir", type=Path, default=Path("outputs/reference_implementations")
    )
    parser.add_argument(
        "--tests-dir", type=Path, default=Path("outputs/generated_tests")
    )
    parser.add_argument(
        "--output-dir", type=Path, default=Path("outputs/harbor_tasks")
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Execute Phase 6 packaging and validation."""
    args = build_parser().parse_args(argv)
    pipeline = HarborPackagingPipeline()
    report, _ = pipeline.run(
        repo_path=args.repo,
        tasks_json_path=args.tasks_json,
        refs_dir=args.refs_dir,
        tests_dir=args.tests_dir,
        output_dir=args.output_dir,
    )

    env = report.environment
    print(
        f"Environment: Python={env.python_version} | {env.git_version} | "
        f"{env.docker_cli_version} | docker_daemon={env.docker_daemon_available} | "
        f"harbor={env.harbor_version}"
    )
    for pkg in report.packages:
        print(
            f"[{'READY' if pkg.package_ready_for_harbor_execution else 'INVALID'}] "
            f"{pkg.task_id} | toml={pkg.toml_parsed} | schema={pkg.harbor_schema_valid} | "
            f"lint={pkg.harbor_lint_passed} | patch={pkg.solution_patch_applies_cleanly} | "
            f"docker={pkg.docker_build_status}"
        )
    print(
        f"Packages ready={report.structural_and_harbor_valid_count}/{report.total_packages} | "
        f"Docker builds passed={report.docker_builds_passed_count}/{report.total_packages} | "
        f"Baseline clean={report.baseline_git_clean}"
    )
    return 0 if report.structural_and_harbor_valid_count == report.total_packages else 1


if __name__ == "__main__":
    raise SystemExit(main())
