"""Pydantic schemas for Phase 7 Docker builds, Harbor NOP/Oracle trials, and diagnostics."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel
from pydantic import Field


class EnvironmentReport(BaseModel):
    """Module 1 environment verification report."""

    python_version: str
    git_version: str
    docker_cli_version: str
    docker_daemon_available: bool
    docker_daemon_message: str
    harbor_cli_available: bool
    harbor_version: str
    harbor_version_matches_0_25: bool
    harbor_executable: str
    expected_task_ids: list[str] = Field(default_factory=list)
    verified_task_dirs: list[str] = Field(default_factory=list)
    missing_task_dirs: list[str] = Field(default_factory=list)
    ready_for_container_execution: bool
    blocker_reason: str | None = None


class DockerBuildResult(BaseModel):
    """Module 2 Docker environment build record."""

    task_id: str
    command: str
    exit_code: int | None = None
    duration_seconds: float = 0.0
    image_tag: str
    image_id: str = ""
    status: Literal["passed", "failed", "blocked_docker_unavailable"]
    log_path: str
    error_message: str = ""


FailureCategory = Literal[
    "none",
    "expected_nop_feature_failure",
    "genuine_test_failure",
    "docker_failure",
    "environment_crash",
    "missing_dependency",
    "patch_application_failure",
    "blocked_docker_unavailable",
]


class HarborTrialResult(BaseModel):
    """Modules 3, 4, 5, 6 result and diagnostics for one NOP or Oracle Harbor trial."""

    task_id: str
    agent: Literal["nop", "oracle"]
    command: str
    exit_code: int | None = None
    duration_seconds: float = 0.0
    reward: float | None = None
    feature_tests_passed: int = 0
    feature_tests_failed: int = 0
    regression_tests_passed: int = 0
    regression_tests_failed: int = 0
    container_status: Literal[
        "completed",
        "failed",
        "not_executed_docker_unavailable",
    ]
    failure_category: FailureCategory
    execution_errors: list[str] = Field(default_factory=list)
    log_dir: str
    diagnostics: str = ""


class TaskValidationSummary(BaseModel):
    """Consolidated NOP + Oracle outcome for one Harbor task package."""

    task_id: str
    docker_build: DockerBuildResult
    nop_result: HarborTrialResult
    oracle_result: HarborTrialResult
    nop_passed_spec: bool
    oracle_passed_spec: bool
    overall_passed: bool


class TaskRewardEntry(BaseModel):
    """Compact per-task reward entry for reward_summary.json."""

    task_id: str
    nop_reward: float | None = None
    oracle_reward: float | None = None
    nop_passed_spec: bool
    oracle_passed_spec: bool
    execution_status: Literal["passed", "failed", "blocked_docker_unavailable"]


class RewardSummary(BaseModel):
    """Consolidated Phase 7 reward summary."""

    repository_name: str
    base_commit: str
    harbor_version: str
    docker_daemon_available: bool
    total_tasks: int
    executed_tasks: int
    nop_expected_zero_count: int
    oracle_expected_one_count: int
    all_validations_passed: bool
    blocker_reason: str | None = None
    tasks: list[TaskRewardEntry] = Field(default_factory=list)


class TaskValidationResultsReport(BaseModel):
    """Top-level task_validation_results.json schema."""

    repository_name: str
    base_commit: str
    harbor_version: str
    docker_daemon_available: bool
    baseline_git_clean: bool
    blocker_reason: str | None = None
    tasks: list[TaskValidationSummary] = Field(default_factory=list)
