"""Report Center inventory and downloadable summary generation service."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from dashboard.services.data_loader import ArtifactLoadResult
from dashboard.services.data_loader import BenchmarkSnapshot
from dashboard.services.evaluation_service import compute_pipeline_kpis


@dataclass(frozen=True)
class ReportCatalogItem:
    """Metadata for a single downloadable pipeline report in Report Center."""

    key: str
    title: str
    phase: str
    mime: str
    filename: str
    result: ArtifactLoadResult


def get_report_catalog(snapshot: BenchmarkSnapshot) -> list[ReportCatalogItem]:
    """Return ordered list of all Phase 1-7 downloadable reports."""
    arts = snapshot.artifacts
    specs = [
        ("baseline_report", "Phase 1 Baseline Report (JSON)", "Phase 1", "application/json", "baseline_report.json"),
        ("repository_manifest", "Repository Manifest (JSON)", "Phase 2", "application/json", "repository_manifest.json"),
        ("analysis_report", "Repository Analysis Report (JSON)", "Phase 2", "application/json", "analysis_report.json"),
        ("analysis_report_md", "Repository Analysis Report (Markdown)", "Phase 2", "text/markdown", "analysis_report.md"),
        ("opportunities_validated", "Validated Opportunities (JSON)", "Phase 3", "application/json", "opportunities_validated.json"),
        ("generated_tasks", "Generated Tasks Specification (JSON)", "Phase 3", "application/json", "generated_tasks.json"),
        ("task_quality_report", "Task Quality & Diversity Report (JSON)", "Phase 3", "application/json", "task_quality_report.json"),
        ("task_generation_report_md", "Task Generation Report (Markdown)", "Phase 3", "text/markdown", "task_generation_report.md"),
        ("reference_generation_report_md", "Reference Implementations Report (Markdown)", "Phase 4", "text/markdown", "reference_generation_report.md"),
        ("test_generation_report_md", "Automated Test Generation Report (Markdown)", "Phase 5", "text/markdown", "test_generation_report.md"),
        ("test_quality_report", "Test Quality Report (JSON)", "Phase 5", "application/json", "test_quality_report.json"),
        ("harbor_package_validation", "Harbor Package Validation (JSON)", "Phase 6", "application/json", "harbor_package_validation.json"),
        ("harbor_packaging_report_md", "Harbor Packaging Report (Markdown)", "Phase 6", "text/markdown", "harbor_packaging_report.md"),
        ("docker_environment_report", "Docker Environment Report (JSON)", "Phase 7", "application/json", "docker_environment_report.json"),
        ("docker_build_report", "Docker Build Report (JSON)", "Phase 7", "application/json", "docker_build_report.json"),
        ("harbor_environment_report", "Harbor Environment Report (JSON)", "Phase 7", "application/json", "harbor_environment_report.json"),
        ("task_validation_results", "Task Validation Results (JSON)", "Phase 7", "application/json", "task_validation_results.json"),
        ("reward_summary", "Reward Summary (JSON)", "Phase 7", "application/json", "reward_summary.json"),
        ("harbor_validation_report_md", "Harbor Validation Report (Markdown)", "Phase 7", "text/markdown", "harbor_validation_report.md"),
    ]
    return [
        ReportCatalogItem(
            key=key,
            title=title,
            phase=phase,
            mime=mime,
            filename=fname,
            result=arts[key],
        )
        for key, title, phase, mime, fname in specs
        if key in arts
    ]


def serialize_artifact_for_download(result: ArtifactLoadResult) -> str:
    """Return raw UTF-8 text of a loaded JSON or Markdown artifact."""
    if not result.is_ok:
        return ""
    if isinstance(result.data, str):
        return result.data
    return result.path.read_text(encoding="utf-8")


def build_benchmark_executive_summary_md(snapshot: BenchmarkSnapshot) -> str:
    """Build a downloadable Markdown summary strictly from loaded artifacts."""
    kpis = compute_pipeline_kpis(snapshot)
    lines = [
        "# InnoBench AI — Benchmark Pipeline Executive Summary",
        "",
        f"- **Repository**: `{kpis['repository_name']}`",
        f"- **Base Commit**: `{kpis['base_commit']}`",
        f"- **Files Scanned**: {kpis['files_scanned']}",
        f"- **Source Lines**: {kpis['source_lines']}",
        f"- **Generated Tasks**: {kpis['generated_tasks']}",
        f"- **Reference Implementations Validated**: {kpis['reference_implementations_passed']} / {kpis['reference_implementations_total']}",
        f"- **Generated Feature Tests**: {kpis['generated_feature_tests']}",
        f"- **Mutations Detected**: {kpis['mutations_detected']} / {kpis['mutations_total']}",
        f"- **Harbor Packages Ready**: {kpis['harbor_packages_ready']} / {kpis['harbor_packages_total']}",
        f"- **Docker Builds Passed**: {kpis['docker_builds_passed']} / {kpis['docker_builds_total']}",
        f"- **NOP Evaluations (Reward = 0.0)**: {kpis['nop_passed']} / {kpis['eval_total']}",
        f"- **Oracle Evaluations (Reward = 1.0)**: {kpis['oracle_passed']} / {kpis['eval_total']}",
    ]
    return "\n".join(lines) + "\n"
