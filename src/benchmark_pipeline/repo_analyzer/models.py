"""Pydantic data schemas for deterministic repository analysis outputs."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel
from pydantic import Field


class GitCommitInfo(BaseModel):
    """Git commit metadata recorded without modifying the repository."""

    commit_hash: str
    short_hash: str
    commit_date: str
    commit_subject: str
    branch_or_ref: str
    tags: list[str] = Field(default_factory=list)
    working_tree_clean: bool


class ManifestFileEntry(BaseModel):
    """Single file record inside the repository manifest."""

    path: str
    category: str
    extension: str
    size_bytes: int
    line_count: int | None = None
    sha256: str


class ProjectStructure(BaseModel):
    """High-level layout classification of the repository."""

    layout_style: str
    top_level_directories: list[str] = Field(default_factory=list)
    top_level_files: list[str] = Field(default_factory=list)
    source_roots: list[str] = Field(default_factory=list)
    package_directories: list[str] = Field(default_factory=list)
    test_directories: list[str] = Field(default_factory=list)
    docs_directories: list[str] = Field(default_factory=list)
    example_directories: list[str] = Field(default_factory=list)


class RepositoryManifest(BaseModel):
    """Complete file manifest produced by the Repository Scanner."""

    repository_name: str
    repository_url: str
    root_path: str
    base_commit: GitCommitInfo
    excluded_patterns: list[str] = Field(default_factory=list)
    total_directories: int
    total_files: int
    category_counts: dict[str, int] = Field(default_factory=dict)
    extension_counts: dict[str, int] = Field(default_factory=dict)
    project_structure: ProjectStructure
    files: list[ManifestFileEntry] = Field(default_factory=list)


class ArgumentInfo(BaseModel):
    """Extracted function or method argument metadata."""

    name: str
    kind: str
    annotation: str | None = None
    default: str | None = None


class FunctionInfo(BaseModel):
    """Extracted function or method AST metadata."""

    name: str
    qualname: str
    is_async: bool = False
    decorators: list[str] = Field(default_factory=list)
    arguments: list[ArgumentInfo] = Field(default_factory=list)
    return_annotation: str | None = None
    docstring_summary: str | None = None
    lineno: int
    end_lineno: int | None = None


class ClassInfo(BaseModel):
    """Extracted class AST metadata."""

    name: str
    qualname: str
    bases: list[str] = Field(default_factory=list)
    decorators: list[str] = Field(default_factory=list)
    docstring_summary: str | None = None
    lineno: int
    end_lineno: int | None = None
    methods: list[FunctionInfo] = Field(default_factory=list)


class ImportRecord(BaseModel):
    """Normalized import statement extracted from a Python module."""

    kind: str
    module: str
    names: list[str] = Field(default_factory=list)
    level: int = 0
    resolved_module: str | None = None


class ParseErrorRecord(BaseModel):
    """Gracefully captured file reading or AST parsing error."""

    path: str
    error_type: str
    message: str
    lineno: int | None = None


class ModuleAnalysis(BaseModel):
    """AST analysis of a single Python source module."""

    path: str
    module_name: str
    line_count: int
    docstring_summary: str | None = None
    public_symbols: list[str] = Field(default_factory=list)
    explicit_all: list[str] | None = None
    imports: list[ImportRecord] = Field(default_factory=list)
    classes: list[ClassInfo] = Field(default_factory=list)
    functions: list[FunctionInfo] = Field(default_factory=list)


class InheritanceEdge(BaseModel):
    """Class inheritance relationship extracted from AST."""

    child_module: str
    child_class: str
    base_expression: str
    resolved_base_module: str | None = None


class ModuleRelationships(BaseModel):
    """Internal dependency and inheritance graph across source modules."""

    internal_imports: dict[str, list[str]] = Field(default_factory=dict)
    imported_by: dict[str, list[str]] = Field(default_factory=dict)
    external_imports_by_module: dict[str, list[str]] = Field(default_factory=dict)
    inheritance_edges: list[InheritanceEdge] = Field(default_factory=list)
    extension_base_classes: dict[str, list[str]] = Field(default_factory=dict)


class DependencyInventory(BaseModel):
    """Parsed dependency, build system, and tooling configuration metadata."""

    pyproject_present: bool = False
    project_name: str | None = None
    project_version: str | None = None
    requires_python: str | None = None
    build_backend: str | None = None
    build_requires: list[str] = Field(default_factory=list)
    runtime_dependencies: list[str] = Field(default_factory=list)
    optional_dependencies: dict[str, list[str]] = Field(default_factory=dict)
    dependency_groups: dict[str, list[str]] = Field(default_factory=dict)
    requirements_files: dict[str, list[str]] = Field(default_factory=dict)
    setup_files_present: list[str] = Field(default_factory=list)
    lock_files_present: list[str] = Field(default_factory=list)
    external_packages_referenced: list[str] = Field(default_factory=list)
    configured_tools: list[str] = Field(default_factory=list)
    parse_warnings: list[str] = Field(default_factory=list)


class FixtureInfo(BaseModel):
    """Pytest fixture extracted from conftest or test modules."""

    name: str
    file_path: str
    scope: str = "function"
    autouse: bool = False
    lineno: int
    docstring_summary: str | None = None


class TestClassInfo(BaseModel):
    """Test class extracted from a pytest file."""

    name: str
    test_methods: list[str] = Field(default_factory=list)
    markers: list[str] = Field(default_factory=list)
    lineno: int


class TestFileAnalysis(BaseModel):
    """Static AST analysis of a single pytest or conftest file."""

    path: str
    is_conftest: bool = False
    subpackage: str
    test_functions: list[str] = Field(default_factory=list)
    test_classes: list[TestClassInfo] = Field(default_factory=list)
    fixtures: list[FixtureInfo] = Field(default_factory=list)
    markers_used: list[str] = Field(default_factory=list)
    imported_repo_modules: list[str] = Field(default_factory=list)
    related_source_modules: list[str] = Field(default_factory=list)
    mapping_reasons: dict[str, list[str]] = Field(default_factory=dict)


class TestInventory(BaseModel):
    """Complete static inventory of the repository's pytest suite."""

    coverage_collected: bool = False
    coverage_note: str = (
        "Static AST analysis only; no runtime code coverage data was collected."
    )
    pytest_config: dict[str, Any] = Field(default_factory=dict)
    test_directories: list[str] = Field(default_factory=list)
    conftest_files: list[str] = Field(default_factory=list)
    test_files: list[TestFileAnalysis] = Field(default_factory=list)
    total_test_files: int = 0
    total_test_functions: int = 0
    total_test_classes: int = 0
    total_test_methods: int = 0
    total_test_cases_static: int = 0
    total_fixtures: int = 0
    configured_markers: dict[str, str] = Field(default_factory=dict)
    discovered_markers: list[str] = Field(default_factory=list)
    source_to_test_map: dict[str, list[str]] = Field(default_factory=dict)
    parse_errors: list[ParseErrorRecord] = Field(default_factory=list)


class FeatureCategory(BaseModel):
    """Logical capability category extracted from source, docs, and tests."""

    category_id: str
    name: str
    summary: str
    source_modules: list[str] = Field(default_factory=list)
    key_classes: list[str] = Field(default_factory=list)
    key_functions: list[str] = Field(default_factory=list)
    documentation_files: list[str] = Field(default_factory=list)
    related_test_files: list[str] = Field(default_factory=list)
    evidence_notes: list[str] = Field(default_factory=list)


class FeatureOpportunity(BaseModel):
    """Grounded candidate opportunity for future feature development."""

    opportunity_id: str
    feature_name: str
    relevant_source_modules: list[str] = Field(default_factory=list)
    existing_functionality: str
    proposed_new_behavior: str
    technical_feasibility: str
    potential_regression_risks: list[str] = Field(default_factory=list)
    related_test_files: list[str] = Field(default_factory=list)


class SummaryStatistics(BaseModel):
    """Rollup metrics for quick verification and reporting."""

    total_files_scanned: int
    source_python_files: int
    test_python_files: int
    documentation_files: int
    total_source_lines: int
    total_classes: int
    total_methods: int
    total_top_level_functions: int
    total_test_cases_static: int
    total_fixtures: int
    feature_categories_count: int
    feature_opportunities_count: int
    parse_errors_count: int


class AnalysisReport(BaseModel):
    """Top-level deterministic repository analysis report schema."""

    repository_name: str
    repository_url: str
    base_commit: GitCommitInfo
    repository_language: str
    project_structure: ProjectStructure
    source_file_inventory: list[ManifestFileEntry] = Field(default_factory=list)
    classes_and_functions: list[ModuleAnalysis] = Field(default_factory=list)
    dependencies: DependencyInventory
    test_inventory: TestInventory
    existing_features: list[FeatureCategory] = Field(default_factory=list)
    module_relationships: ModuleRelationships
    feature_opportunities: list[FeatureOpportunity] = Field(default_factory=list)
    parse_errors: list[ParseErrorRecord] = Field(default_factory=list)
    summary_statistics: SummaryStatistics
