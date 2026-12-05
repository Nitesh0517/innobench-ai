"""Pydantic schemas for Phase 4 planning, patching, validation, and quality review."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel
from pydantic import Field


class SourceContextBundle(BaseModel):
    """Source files, symbols, extension points, and regression tests retrieved for a task."""

    task_id: str
    base_commit: str
    target_files: list[str] = Field(default_factory=list)
    existing_symbols_by_file: dict[str, list[str]] = Field(default_factory=dict)
    related_test_files: list[str] = Field(default_factory=list)
    core_regression_test_files: list[str] = Field(default_factory=list)
    extension_points: list[str] = Field(default_factory=list)
    compatibility_constraints: list[str] = Field(default_factory=list)


class ImplementationPlan(BaseModel):
    """Structured implementation plan produced prior to patch generation."""

    task_id: str
    feature_title: str
    base_commit: str
    files_to_modify: list[str] = Field(default_factory=list)
    new_files_required: list[str] = Field(default_factory=list)
    symbols_to_introduce: list[str] = Field(default_factory=list)
    interfaces_to_preserve: list[str] = Field(default_factory=list)
    required_imports: list[str] = Field(default_factory=list)
    backward_compatibility_notes: list[str] = Field(default_factory=list)
    expected_test_scenarios: list[str] = Field(default_factory=list)
    scope_valid: bool = True
    scope_rejection_reason: str | None = None


class FileEditOperation(BaseModel):
    """Deterministic search-and-replace or file creation edit on a baseline file."""

    relative_path: str
    action: Literal["modify", "create"] = "modify"
    search_block: str = ""
    replace_block: str = ""
    description: str = ""


class ReferenceImplementationSpec(BaseModel):
    """Complete generated implementation edits and provenance metadata for one task."""

    task_id: str
    base_commit: str
    generation_mode: Literal["live_llm", "manually_authored_fixture"]
    is_ai_generated: bool
    provider_name: str
    model_name: str
    edits: list[FileEditOperation] = Field(min_length=1)


class PatchMetadata(BaseModel):
    """Metadata describing the generated Git-compatible unified diff patch."""

    task_id: str
    repository_name: str
    base_commit: str
    generation_mode: Literal["live_llm", "manually_authored_fixture"]
    is_ai_generated: bool
    provider_name: str
    model_name: str
    patch_file: str
    patch_sha256: str
    patch_bytes: int
    modified_files: list[str] = Field(default_factory=list)
    lines_added: int
    lines_removed: int
    applies_cleanly_to_baseline: bool


class PytestExecutionSummary(BaseModel):
    """Actual observed pytest regression run output on a patched isolated copy."""

    command: str
    test_files: list[str] = Field(default_factory=list)
    exit_code: int
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    xfailed: int = 0
    errors: int = 0
    duration_seconds: float = 0.0
    summary_line: str = ""


class ImplementationQualityReview(BaseModel):
    """Quality & compatibility assessment grounded in actual validation outputs."""

    requirement_coverage: str
    code_quality: str
    repository_compatibility: str
    api_compatibility: str
    patch_integrity: str
    regression_risk: str
    missing_acceptance_criteria: list[str] = Field(default_factory=list)


class ValidationReport(BaseModel):
    """Complete Phase 4 validation and review report for one task implementation."""

    task_id: str
    base_commit: str
    validation_status: Literal["passed", "failed"]
    patch_applied: bool
    modified_files_verified: list[str] = Field(default_factory=list)
    unrelated_files_modified: list[str] = Field(default_factory=list)
    syntax_check_passed: bool
    syntax_checked_files: list[str] = Field(default_factory=list)
    import_compatibility_passed: bool
    imported_package_path: str = ""
    regression_tests: PytestExecutionSummary
    baseline_git_clean: bool
    failed_checks: list[str] = Field(default_factory=list)
    quality_review: ImplementationQualityReview
