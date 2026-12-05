"""Command-line interface for the Benchmark Pipeline."""

from __future__ import annotations

import argparse
from pathlib import Path

from benchmark_pipeline.repo_analyzer.engine import RepositoryAnalyzerEngine


def build_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="analyze-repo",
        description="Analyze a target Python repository and generate deterministic reports.",
    )
    parser.add_argument(
        "--repo",
        type=Path,
        default=Path("baselines/click"),
        help="Path to the local git repository to analyze (default: baselines/click).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("outputs/repository_analysis"),
        help="Directory for generated JSON and Markdown reports.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the repository analysis CLI."""
    args = build_parser().parse_args(argv)
    engine = RepositoryAnalyzerEngine()
    _, report, written = engine.analyze(repo_path=args.repo, output_dir=args.output_dir)

    stats = report.summary_statistics
    print(f"Repository: {report.repository_name} @ {report.base_commit.commit_hash}")
    print(
        f"Scanned {stats.total_files_scanned} files | "
        f"{stats.source_python_files} source modules | "
        f"{stats.total_classes} classes | "
        f"{stats.total_methods} methods | "
        f"{stats.total_top_level_functions} functions"
    )
    print(
        f"Tests: {report.test_inventory.total_test_files} test files | "
        f"{stats.total_test_cases_static} static test cases | "
        f"{stats.total_fixtures} fixtures | "
        f"parse_errors={stats.parse_errors_count}"
    )
    for label, path in written.items():
        print(f"Wrote {label}: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
