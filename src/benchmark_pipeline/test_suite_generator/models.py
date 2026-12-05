"""Pydantic schemas for Phase 5 test generation, validation, mutation checks, and scoring."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel
from pydantic import Field


class AcceptanceCriterionMapping(BaseModel):
    """Maps a task acceptance criterion to concrete scenario/test IDs."""

    criterion: str
    mapped_test_ids: list[str] = Field(min_length=1)


class TaskRequirementAnalysis(BaseModel):
    """Structured extraction of requirements, edge cases, and AC coverage."""

    task_id: str
    base_commit: str
    functional_requirements: list[str] = Field(default_factory=list)
    acceptance_criteria: list[str] = Field(default_factory=list)
    expected_behavior: str
    edge_cases: list[str] = Field(default_factory=list)
    invalid_input_conditions: list[str] = Field(default_factory=list)
    backward_compatibility_requirements: list[str] = Field(default_factory=list)
    acceptance_criteria_mappings: list[AcceptanceCriterionMapping] = Field(default_factory=list)


class TestScenarioSpec(BaseModel):
    """Single deterministic test scenario across the 7 validation categories."""

    test_id: str
    description: str
    related_requirement: str
    input_summary: str
    expected_output: str
    validation_category: Literal[
        "happy_path",
        "boundary_value",
        "invalid_input",
        "exception_handling",
        "edge_case",
        "backward_compatibility",
        "integration",
    ]


class FailToPassManifest(BaseModel):
    """Harbor 0.25.x compatible FAIL_TO_PASS test manifest."""

    task_id: str
    base_commit: str
    test_file: str = "test_feature.py"
    test_node_ids: list[str] = Field(min_length=1)
    expected_on_baseline: Literal["fail"] = "fail"
    expected_on_reference: Literal["pass"] = "pass"


class PassToPassManifest(BaseModel):
    """Harbor 0.25.x compatible PASS_TO_PASS regression manifest."""

    task_id: str
    base_commit: str
    test_files: list[str] = Field(min_length=1)
    expected_on_baseline: Literal["pass"] = "pass"
    expected_on_reference: Literal["pass"] = "pass"


class PytestRunOutcome(BaseModel):
    """Actual pytest execution record without fabricated metrics."""

    phase_label: str
    command: str
    exit_code: int
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    xfailed: int = 0
    errors: int = 0
    duration_seconds: float = 0.0
    summary_line: str = ""
    passed_node_ids: list[str] = Field(default_factory=list)
    failed_node_ids: list[str] = Field(default_factory=list)


class TaskTestValidationReport(BaseModel):
    """Baseline vs Reference validation report for a single task's generated tests."""

    task_id: str
    base_commit: str
    generation_mode: str
    is_ai_generated: bool
    syntax_valid: bool
    baseline_feature_run: PytestRunOutcome
    baseline_regression_run: PytestRunOutcome
    reference_feature_run: PytestRunOutcome
    reference_regression_run: PytestRunOutcome
    all_fail_to_pass_failed_on_baseline: bool
    all_fail_to_pass_passed_on_reference: bool
    all_pass_to_pass_passed_both: bool
    baseline_git_clean: bool
    validation_passed: bool
    failure_reasons: list[str] = Field(default_factory=list)


class MutationCheckResult(BaseModel):
    """Result of executing feature tests against a controlled code mutation."""

    mutation_id: str
    target_file: str
    mutation_description: str
    expected_test_failure: str
    actual_exit_code: int
    failed_tests_detected: list[str] = Field(default_factory=list)
    detected: bool


class TaskMutationReport(BaseModel):
    """Mutation testing summary for one task."""

    task_id: str
    base_commit: str
    total_mutations: int
    mutations_detected: int
    detection_rate: float
    all_mutations_detected: bool
    results: list[MutationCheckResult] = Field(default_factory=list)


class ScoreItem(BaseModel):
    """Numeric quality dimension (0-10) with factual explanation."""

    score: float
    explanation: str


class TaskTestQualityBreakdown(BaseModel):
    """Per-task Phase 5 test quality breakdown."""

    task_id: str
    total_generated_tests: int
    acceptance_criteria_coverage: ScoreItem
    edge_case_coverage: ScoreItem
    baseline_failure_evidence: ScoreItem
    reference_pass_evidence: ScoreItem
    regression_safety: ScoreItem
    mutation_detection: ScoreItem
    overall_score: float


class TestQualityReport(BaseModel):
    """Consolidated Phase 5 test quality report."""

    repository_name: str
    base_commit: str
    total_tasks: int
    total_generated_tests: int
    mean_overall_score: float
    all_validations_passed: bool
    all_mutations_detected: bool
    task_scores: list[TaskTestQualityBreakdown] = Field(default_factory=list)
