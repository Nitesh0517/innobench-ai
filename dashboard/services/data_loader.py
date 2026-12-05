"""Centralized read-only artifact loader with explicit missing/malformed handling."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from typing import Literal

import streamlit as st
from pydantic import BaseModel
from pydantic import Field

ArtifactStatus = Literal["ok", "missing", "malformed"]


@dataclass(frozen=True)
class ArtifactLoadResult:
    """Explicit load outcome distinguishing valid, missing, and malformed artifacts."""

    name: str
    path: Path
    status: ArtifactStatus
    data: Any | None = None
    error: str | None = None

    @property
    def is_ok(self) -> bool:
        return self.status == "ok" and self.data is not None


class DashboardPaths(BaseModel):
    """Canonical project output paths resolved via pathlib."""

    project_root: Path
    outputs_dir: Path
    reports_dir: Path
    repo_analysis_dir: Path
    task_generation_dir: Path
    ref_impl_dir: Path
    generated_tests_dir: Path
    harbor_tasks_dir: Path
    harbor_validation_dir: Path

    @classmethod
    def from_project_root(cls, project_root: Path) -> "DashboardPaths":
        root = project_root.resolve()
        out = root / "outputs"
        return cls(
            project_root=root,
            outputs_dir=out,
            reports_dir=root / "reports",
            repo_analysis_dir=out / "repository_analysis",
            task_generation_dir=out / "task_generation",
            ref_impl_dir=out / "reference_implementations",
            generated_tests_dir=out / "generated_tests",
            harbor_tasks_dir=out / "harbor_tasks",
            harbor_validation_dir=out / "harbor_validation",
        )


def resolve_default_project_root() -> Path:
    """Locate the Innodata-AI-Hackathon root directory relative to dashboard/."""
    return Path(__file__).resolve().parents[2]


def load_json_artifact(path: Path, name: str | None = None) -> ArtifactLoadResult:
    """Read and parse a JSON artifact safely without fabricating defaults."""
    label = name or path.name
    if not path.is_file():
        return ArtifactLoadResult(
            name=label,
            path=path,
            status="missing",
            data=None,
            error=f"File not found: {path}",
        )
    try:
        raw = path.read_text(encoding="utf-8")
        parsed = json.loads(raw)
        if not isinstance(parsed, (dict, list)):
            return ArtifactLoadResult(
                name=label,
                path=path,
                status="malformed",
                data=None,
                error=f"Expected JSON object or array in {path.name}, got {type(parsed).__name__}.",
            )
        return ArtifactLoadResult(name=label, path=path, status="ok", data=parsed)
    except json.JSONDecodeError as exc:
        return ArtifactLoadResult(
            name=label,
            path=path,
            status="malformed",
            data=None,
            error=f"Malformed JSON in {path.name}: {exc}",
        )
    except OSError as exc:
        return ArtifactLoadResult(
            name=label,
            path=path,
            status="malformed",
            data=None,
            error=f"Failed reading {path.name}: {exc}",
        )


def load_text_artifact(path: Path, name: str | None = None) -> ArtifactLoadResult:
    """Read a Markdown, patch, or log text artifact safely."""
    label = name or path.name
    if not path.is_file():
        return ArtifactLoadResult(
            name=label,
            path=path,
            status="missing",
            data=None,
            error=f"File not found: {path}",
        )
    try:
        content = path.read_text(encoding="utf-8", errors="replace")
        return ArtifactLoadResult(name=label, path=path, status="ok", data=content)
    except OSError as exc:
        return ArtifactLoadResult(
            name=label,
            path=path,
            status="malformed",
            data=None,
            error=f"Failed reading {path.name}: {exc}",
        )


class BenchmarkSnapshot(BaseModel):
    """Typed container holding all raw load results without hiding failures."""

    model_config = {"arbitrary_types_allowed": True}

    paths: DashboardPaths
    artifacts: dict[str, ArtifactLoadResult] = Field(default_factory=dict)
    per_task_refs: dict[str, dict[str, ArtifactLoadResult]] = Field(default_factory=dict)
    per_task_tests: dict[str, dict[str, ArtifactLoadResult]] = Field(default_factory=dict)
    per_task_harbor: dict[str, dict[str, ArtifactLoadResult]] = Field(default_factory=dict)


def load_benchmark_snapshot_uncached(project_root: Path) -> BenchmarkSnapshot:
    """Load all pipeline outputs from disk without Streamlit caching (test-friendly)."""
    paths = DashboardPaths.from_project_root(project_root)

    artifacts: dict[str, ArtifactLoadResult] = {
        "baseline_report": load_json_artifact(paths.reports_dir / "baseline_report.json", "baseline_report.json"),
        "repository_manifest": load_json_artifact(paths.repo_analysis_dir / "repository_manifest.json", "repository_manifest.json"),
        "analysis_report": load_json_artifact(paths.repo_analysis_dir / "analysis_report.json", "analysis_report.json"),
        "analysis_report_md": load_text_artifact(paths.repo_analysis_dir / "analysis_report.md", "analysis_report.md"),
        "opportunities_validated": load_json_artifact(paths.task_generation_dir / "opportunities_validated.json", "opportunities_validated.json"),
        "generated_tasks": load_json_artifact(paths.task_generation_dir / "generated_tasks.json", "generated_tasks.json"),
        "task_quality_report": load_json_artifact(paths.task_generation_dir / "task_quality_report.json", "task_quality_report.json"),
        "task_generation_report_md": load_text_artifact(paths.task_generation_dir / "task_generation_report.md", "task_generation_report.md"),
        "reference_generation_report_md": load_text_artifact(paths.ref_impl_dir / "reference_generation_report.md", "reference_generation_report.md"),
        "test_quality_report": load_json_artifact(paths.generated_tests_dir / "test_quality_report.json", "test_quality_report.json"),
        "test_generation_report_md": load_text_artifact(paths.generated_tests_dir / "test_generation_report.md", "test_generation_report.md"),
        "harbor_package_validation": load_json_artifact(paths.harbor_tasks_dir / "harbor_package_validation.json", "harbor_package_validation.json"),
        "harbor_packaging_report_md": load_text_artifact(paths.harbor_tasks_dir / "harbor_packaging_report.md", "harbor_packaging_report.md"),
        "docker_environment_report": load_json_artifact(paths.harbor_validation_dir / "docker_environment_report.json", "docker_environment_report.json"),
        "docker_build_report": load_json_artifact(paths.harbor_validation_dir / "docker_build_report.json", "docker_build_report.json"),
        "harbor_environment_report": load_json_artifact(paths.harbor_validation_dir / "harbor_environment_report.json", "harbor_environment_report.json"),
        "task_validation_results": load_json_artifact(paths.harbor_validation_dir / "task_validation_results.json", "task_validation_results.json"),
        "reward_summary": load_json_artifact(paths.harbor_validation_dir / "reward_summary.json", "reward_summary.json"),
        "harbor_validation_report_md": load_text_artifact(paths.harbor_validation_dir / "harbor_validation_report.md", "harbor_validation_report.md"),
    }

    task_ids: list[str] = []
    if artifacts["generated_tasks"].is_ok:
        task_ids = [
            t.get("task_id", "")
            for t in artifacts["generated_tasks"].data.get("tasks", [])
            if isinstance(t, dict) and t.get("task_id")
        ]

    per_task_refs: dict[str, dict[str, ArtifactLoadResult]] = {}
    per_task_tests: dict[str, dict[str, ArtifactLoadResult]] = {}
    per_task_harbor: dict[str, dict[str, ArtifactLoadResult]] = {}

    for tid in task_ids:
        ref_dir = paths.ref_impl_dir / tid
        per_task_refs[tid] = {
            "implementation_plan": load_text_artifact(ref_dir / "implementation_plan.md"),
            "patch_metadata": load_json_artifact(ref_dir / "patch_metadata.json"),
            "validation_report": load_json_artifact(ref_dir / "validation_report.json"),
            "solution_patch": load_text_artifact(ref_dir / "solution.patch"),
        }

        tst_dir = paths.generated_tests_dir / tid
        per_task_tests[tid] = {
            "test_feature": load_text_artifact(tst_dir / "test_feature.py"),
            "fail_to_pass": load_json_artifact(tst_dir / "fail_to_pass.json"),
            "pass_to_pass": load_json_artifact(tst_dir / "pass_to_pass.json"),
            "test_scenarios": load_json_artifact(tst_dir / "test_scenarios.json"),
            "validation_report": load_json_artifact(tst_dir / "validation_report.json"),
            "mutation_report": load_json_artifact(tst_dir / "mutation_report.json"),
        }

        pkg_dir = paths.harbor_tasks_dir / tid
        per_task_harbor[tid] = {
            "instruction": load_text_artifact(pkg_dir / "instruction.md"),
            "task_toml": load_text_artifact(pkg_dir / "task.toml"),
            "dockerfile": load_text_artifact(pkg_dir / "environment" / "Dockerfile"),
            "test_sh": load_text_artifact(pkg_dir / "tests" / "test.sh"),
            "solve_sh": load_text_artifact(pkg_dir / "solution" / "solve.sh"),
        }

    return BenchmarkSnapshot(
        paths=paths,
        artifacts=artifacts,
        per_task_refs=per_task_refs,
        per_task_tests=per_task_tests,
        per_task_harbor=per_task_harbor,
    )


@st.cache_data(ttl=30, show_spinner=False)
def load_benchmark_snapshot(project_root_str: str) -> BenchmarkSnapshot:
    """Cached Streamlit wrapper around load_benchmark_snapshot_uncached."""
    return load_benchmark_snapshot_uncached(Path(project_root_str))
