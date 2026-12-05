"""Pydantic schemas for Phase 6 Harbor 0.25.x task packaging and validation."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel
from pydantic import Field


class EnvironmentVerificationResult(BaseModel):
    """Status of Python, Git, Docker, and Harbor 0.25.x tooling."""

    python_version: str
    git_version: str
    docker_cli_version: str
    docker_daemon_available: bool
    docker_daemon_message: str
    harbor_cli_available: bool
    harbor_version: str
    harbor_version_matches_0_25: bool
    harbor_executable: str = ""


class TaskPackageValidationResult(BaseModel):
    """Per-task validation record covering structure, Harbor lint, patch, and Docker."""

    task_id: str
    task_dir: str
    base_commit: str
    required_files_present: bool
    missing_files: list[str] = Field(default_factory=list)
    toml_parsed: bool
    harbor_schema_valid: bool
    harbor_lint_passed: bool
    harbor_lint_findings: list[str] = Field(default_factory=list)
    base_commit_verified: bool
    instruction_leak_free: bool
    solution_patch_valid: bool
    solution_patch_applies_cleanly: bool
    test_files_valid: bool
    docker_build_status: Literal["passed", "failed", "skipped_docker_unavailable"]
    docker_build_message: str
    nop_command: str
    oracle_command: str
    package_ready_for_harbor_execution: bool
    failure_reasons: list[str] = Field(default_factory=list)


class HarborPackagingReport(BaseModel):
    """Consolidated Phase 6 packaging and validation report."""

    repository_name: str
    base_commit: str
    environment: EnvironmentVerificationResult
    total_packages: int
    structural_and_harbor_valid_count: int
    docker_builds_passed_count: int
    baseline_git_clean: bool
    packages: list[TaskPackageValidationResult] = Field(default_factory=list)
