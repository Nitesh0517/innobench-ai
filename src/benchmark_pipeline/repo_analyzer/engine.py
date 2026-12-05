"""Repository Analyzer Engine: orchestrates scanning, AST, deps, tests, features, and reports."""

from __future__ import annotations

from pathlib import Path

from benchmark_pipeline.repo_analyzer.ast_analyzer import analyze_python_sources
from benchmark_pipeline.repo_analyzer.dependency_analyzer import analyze_dependencies
from benchmark_pipeline.repo_analyzer.feature_extractor import extract_features
from benchmark_pipeline.repo_analyzer.models import AnalysisReport
from benchmark_pipeline.repo_analyzer.models import RepositoryManifest
from benchmark_pipeline.repo_analyzer.models import SummaryStatistics
from benchmark_pipeline.repo_analyzer.opportunity_discoverer import (
    discover_feature_opportunities,
)
from benchmark_pipeline.repo_analyzer.report_generator import write_analysis_outputs
from benchmark_pipeline.repo_analyzer.scanner import scan_repository
from benchmark_pipeline.repo_analyzer.test_analyzer import analyze_tests


class RepositoryAnalyzerEngine:
    """Reusable, deterministic static analysis engine for Python repositories."""

    def analyze(
        self,
        repo_path: Path,
        output_dir: Path | None = None,
    ) -> tuple[RepositoryManifest, AnalysisReport, dict[str, Path]]:
        """Run full static repository analysis and optionally write output artifacts."""
        repo_root = Path(repo_path).resolve()
        manifest = scan_repository(repo_root)

        source_entries = [f for f in manifest.files if f.category == "python_source"]
        test_entries = [f for f in manifest.files if f.category == "python_test"]
        doc_entries = [f for f in manifest.files if f.category == "documentation"]

        modules, relationships, src_parse_errors = analyze_python_sources(
            repo_root=repo_root,
            source_entries=source_entries,
            source_roots=manifest.project_structure.source_roots,
        )

        dependencies = analyze_dependencies(
            repo_root=repo_root,
            manifest_files=manifest.files,
            relationships=relationships,
        )

        test_inventory = analyze_tests(
            repo_root=repo_root,
            test_entries=test_entries,
            modules=modules,
        )

        all_parse_errors = sorted(
            [*src_parse_errors, *test_inventory.parse_errors],
            key=lambda err: (err.path, err.lineno or 0),
        )

        existing_features = extract_features(
            repo_root=repo_root,
            modules=modules,
            doc_entries=doc_entries,
            test_inventory=test_inventory,
        )

        opportunities = discover_feature_opportunities(
            modules=modules,
            relationships=relationships,
            features=existing_features,
            test_inventory=test_inventory,
        )

        summary = SummaryStatistics(
            total_files_scanned=manifest.total_files,
            source_python_files=len(source_entries),
            test_python_files=len(test_entries),
            documentation_files=len(doc_entries),
            total_source_lines=sum(m.line_count for m in modules),
            total_classes=sum(len(m.classes) for m in modules),
            total_methods=sum(len(c.methods) for m in modules for c in m.classes),
            total_top_level_functions=sum(len(m.functions) for m in modules),
            total_test_cases_static=test_inventory.total_test_cases_static,
            total_fixtures=test_inventory.total_fixtures,
            feature_categories_count=len(existing_features),
            feature_opportunities_count=len(opportunities),
            parse_errors_count=len(all_parse_errors),
        )

        report = AnalysisReport(
            repository_name=manifest.repository_name,
            repository_url=manifest.repository_url,
            base_commit=manifest.base_commit,
            repository_language="Python",
            project_structure=manifest.project_structure,
            source_file_inventory=source_entries,
            classes_and_functions=modules,
            dependencies=dependencies,
            test_inventory=test_inventory,
            existing_features=existing_features,
            module_relationships=relationships,
            feature_opportunities=opportunities,
            parse_errors=all_parse_errors,
            summary_statistics=summary,
        )

        written_paths: dict[str, Path] = {}
        if output_dir is not None:
            written_paths = write_analysis_outputs(
                output_dir=Path(output_dir),
                manifest=manifest,
                report=report,
            )

        return manifest, report, written_paths
