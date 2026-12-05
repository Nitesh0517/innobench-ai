"""Pydantic schemas for Phase 3 task generation, validation, diversity, and scoring."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel
from pydantic import Field
from pydantic import field_validator


class ProviderAvailability(BaseModel):
    """Availability status of configured external LLM API keys."""

    gemini: bool
    openai: bool
    anthropic: bool
    env_vars_checked: dict[str, bool] = Field(default_factory=dict)


class LLMGenerationMetadata(BaseModel):
    """Structured audit metadata for an LLM or fixture generation call."""

    provider: str
    model: str
    mode: Literal["live_api", "sample_fixture"]
    attempts: int = 1
    latency_ms: float = 0.0
    timeout_seconds: float = 60.0
    response_validated: bool = True


class ImportantModuleSummary(BaseModel):
    """Summarized source module context derived from Phase 2 analysis."""

    module_name: str
    path: str
    line_count: int
    imported_by_count: int
    public_symbols: list[str] = Field(default_factory=list)
    key_classes: list[str] = Field(default_factory=list)
    key_functions: list[str] = Field(default_factory=list)
    related_test_files: list[str] = Field(default_factory=list)


class RepositoryContext(BaseModel):
    """Grounded repository context constructed from Phase 2 analysis artifacts."""

    repository_name: str
    repository_url: str
    base_commit_hash: str
    commit_date: str
    commit_subject: str
    layout_style: str
    requires_python: str | None = None
    runtime_dependencies: list[str] = Field(default_factory=list)
    dependency_groups: dict[str, list[str]] = Field(default_factory=dict)
    public_api_exports: list[str] = Field(default_factory=list)
    important_modules: list[ImportantModuleSummary] = Field(default_factory=list)
    existing_features_summary: list[dict[str, str]] = Field(default_factory=list)
    test_organization: dict[str, object] = Field(default_factory=dict)
    extension_base_classes: dict[str, list[str]] = Field(default_factory=dict)
    candidate_opportunities_count: int = 0


class ExistingEvidenceItem(BaseModel):
    """Observed code, documentation, or test evidence for an opportunity check."""

    source: str
    location: str
    snippet: str


class OpportunityValidationResult(BaseModel):
    """Result of validating a Phase 2 candidate opportunity against baseline code."""

    opportunity_id: str
    feature_name: str
    relevant_source_modules: list[str] = Field(default_factory=list)
    inspected_docs: list[str] = Field(default_factory=list)
    inspected_tests: list[str] = Field(default_factory=list)
    existing_overlaps: list[ExistingEvidenceItem] = Field(default_factory=list)
    identified_extension_points: list[str] = Field(default_factory=list)
    is_valid: bool
    decision: Literal["accepted", "accepted_scoped", "rejected"]
    rationale: str
    recommended_scope: str


class ValidatedOpportunitiesReport(BaseModel):
    """Deterministic report of all evaluated Phase 2 candidate opportunities."""

    repository_name: str
    base_commit: str
    total_evaluated: int
    accepted_count: int
    rejected_count: int
    results: list[OpportunityValidationResult] = Field(default_factory=list)


class FeatureTaskSpec(BaseModel):
    """Complete specification for a generated feature-development benchmark task."""

    task_id: str = Field(..., min_length=3)
    opportunity_id: str = Field(..., min_length=3)
    repository_name: str
    base_commit: str = Field(..., min_length=40, max_length=40)
    feature_title: str = Field(..., min_length=5)
    problem_statement: str = Field(..., min_length=20)
    background: str = Field(..., min_length=20)
    functional_requirements: list[str] = Field(..., min_length=3)
    non_functional_requirements: list[str] = Field(..., min_length=2)
    acceptance_criteria: list[str] = Field(..., min_length=3)
    relevant_source_modules: list[str] = Field(..., min_length=1)
    expected_behavior: str = Field(..., min_length=20)
    edge_cases: list[str] = Field(..., min_length=3)
    potential_regression_risks: list[str] = Field(..., min_length=2)
    testability_assessment: str = Field(..., min_length=15)
    estimated_implementation_complexity: Literal["low", "medium", "medium-high", "high"]
    novelty_evidence: str = Field(..., min_length=20)
    user_interaction_surface: str = Field(..., min_length=10)
    api_changes_summary: list[str] = Field(..., min_length=1)
    internal_architecture_impact: str = Field(..., min_length=15)

    @field_validator("base_commit")
    @classmethod
    def _validate_commit_hex(cls, value: str) -> str:
        if len(value) != 40 or any(ch not in "0123456789abcdef" for ch in value.lower()):
            raise ValueError("base_commit must be a 40-character hexadecimal SHA-1 hash")
        return value.lower()


class TaskGenerationLLMOutput(BaseModel):
    """Expected JSON payload schema from an LLM provider or fixture."""

    tasks: list[FeatureTaskSpec] = Field(..., min_length=1)


class TaskPairOverlap(BaseModel):
    """Pairwise functional similarity assessment between two generated tasks."""

    task_a: str
    task_b: str
    core_behavior_similarity: float
    user_interaction_similarity: float
    api_changes_similarity: float
    architecture_similarity: float
    acceptance_criteria_similarity: float
    overall_overlap_score: float
    flagged_duplicate: bool
    reason: str


class RejectedDuplicateRecord(BaseModel):
    """Record of a candidate task rejected by the diversity engine."""

    rejected_task_id: str
    conflicting_task_id: str
    overall_overlap_score: float
    reason: str


class DiversityReport(BaseModel):
    """Functional diversity evaluation across generated tasks."""

    overlap_threshold: float
    total_pairs_evaluated: int
    max_pair_overlap: float
    mean_pair_overlap: float
    diversity_passed: bool
    rejected_candidates: list[RejectedDuplicateRecord] = Field(default_factory=list)
    pairwise_comparisons: list[TaskPairOverlap] = Field(default_factory=list)


class DimensionScore(BaseModel):
    """Single quality scoring dimension with numeric score (0-10) and rationale."""

    score: float
    explanation: str


class TaskQualityBreakdown(BaseModel):
    """Multi-dimensional quality evaluation for a single generated task."""

    task_id: str
    feature_title: str
    requirement_clarity: DimensionScore
    technical_feasibility: DimensionScore
    feature_novelty: DimensionScore
    testability: DimensionScore
    repository_relevance: DimensionScore
    functional_diversity: DimensionScore
    regression_safety: DimensionScore
    overall_score: float


class TaskQualityReport(BaseModel):
    """Aggregate quality and diversity report for the generated task suite."""

    repository_name: str
    base_commit: str
    generation_metadata: LLMGenerationMetadata
    diversity_report: DiversityReport
    mean_overall_score: float
    task_scores: list[TaskQualityBreakdown] = Field(default_factory=list)


class GeneratedTasksBundle(BaseModel):
    """Top-level deterministic bundle saved to generated_tasks.json."""

    repository_name: str
    base_commit: str
    generation_metadata: LLMGenerationMetadata
    task_count: int
    tasks: list[FeatureTaskSpec] = Field(default_factory=list)
