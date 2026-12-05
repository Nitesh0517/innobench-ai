"""Analysis Report Generator: writes deterministic JSON, manifest, and Markdown reports."""

from __future__ import annotations

import json
from pathlib import Path

from benchmark_pipeline.repo_analyzer.models import AnalysisReport
from benchmark_pipeline.repo_analyzer.models import RepositoryManifest


def _write_deterministic_json(path: Path, payload: dict) -> None:
    """Serialize payload with sorted keys and LF line endings for byte-level reproducibility."""
    path.parent.mkdir(parents=True, exist_ok=True)
    rendered = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(rendered)


def render_markdown_report(report: AnalysisReport) -> str:
    """Render a concise, human-readable Markdown analysis report."""
    lines: list[str] = [
        f"# Repository Analysis Report: `{report.repository_name}`",
        "",
        "## 1. Repository & Baseline Metadata",
        "",
        f"- **Repository**: `{report.repository_name}`",
        f"- **Remote URL**: {report.repository_url or 'N/A'}",
        f"- **Language**: `{report.repository_language}`",
        f"- **Base Commit**: `{report.base_commit.commit_hash}`",
        f"- **Commit Date**: `{report.base_commit.commit_date}`",
        f"- **Commit Subject**: {report.base_commit.commit_subject}",
        f"- **Tags at HEAD**: {', '.join(report.base_commit.tags) or 'None'}",
        f"- **Working Tree Clean**: `{report.base_commit.working_tree_clean}`",
        f"- **Layout Style**: `{report.project_structure.layout_style}`",
        f"- **Source Roots**: {', '.join(f'`{s}`' for s in report.project_structure.source_roots)}",
        f"- **Package Directories**: {', '.join(f'`{p}`' for p in report.project_structure.package_directories)}",
        "",
        "## 2. Summary Statistics",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Total Files Scanned (excluding VCS/caches) | {report.summary_statistics.total_files_scanned} |",
        f"| Python Source Files | {report.summary_statistics.source_python_files} |",
        f"| Python Test Files (incl. conftest) | {report.summary_statistics.test_python_files} |",
        f"| Documentation Files | {report.summary_statistics.documentation_files} |",
        f"| Total Source Lines | {report.summary_statistics.total_source_lines} |",
        f"| Classes Extracted | {report.summary_statistics.total_classes} |",
        f"| Methods Extracted | {report.summary_statistics.total_methods} |",
        f"| Top-Level Functions Extracted | {report.summary_statistics.total_top_level_functions} |",
        f"| Static Test Cases (`test_*` funcs + methods) | {report.summary_statistics.total_test_cases_static} |",
        f"| Pytest Fixtures | {report.summary_statistics.total_fixtures} |",
        f"| Feature Categories | {report.summary_statistics.feature_categories_count} |",
        f"| Feature Opportunities | {report.summary_statistics.feature_opportunities_count} |",
        f"| AST / Read Parse Errors | {report.summary_statistics.parse_errors_count} |",
        "",
        "## 3. Source Modules & AST Inventory",
        "",
        "| Module | File | Lines | Classes | Functions | Public Symbols |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]

    for mod in report.classes_and_functions:
        lines.append(
            f"| `{mod.module_name}` | `{mod.path}` | {mod.line_count} | "
            f"{len(mod.classes)} | {len(mod.functions)} | {len(mod.public_symbols)} |"
        )

    lines.extend(
        [
            "",
            "## 4. Dependencies & Tooling",
            "",
            f"- **Project Name**: `{report.dependencies.project_name or 'N/A'}`",
            f"- **Version**: `{report.dependencies.project_version or 'N/A'}`",
            f"- **Requires Python**: `{report.dependencies.requires_python or 'N/A'}`",
            f"- **Build Backend**: `{report.dependencies.build_backend or 'N/A'}`",
            f"- **Runtime Dependencies**: {', '.join(f'`{d}`' for d in report.dependencies.runtime_dependencies) or 'None (stdlib only)'}",
            f"- **Lock Files**: {', '.join(f'`{l}`' for l in report.dependencies.lock_files_present) or 'None'}",
            f"- **Configured Tools (`pyproject.toml`)**: {', '.join(f'`{t}`' for t in report.dependencies.configured_tools) or 'None'}",
            f"- **External Non-Stdlib Imports Referenced**: {', '.join(f'`{p}`' for p in report.dependencies.external_packages_referenced) or 'None'}",
            "",
        ]
    )

    if report.dependencies.dependency_groups:
        lines.append("### Dependency Groups")
        lines.append("")
        for group_name, items in report.dependencies.dependency_groups.items():
            joined = ", ".join(f"`{i}`" for i in items) if items else "None"
            lines.append(f"- **`{group_name}`**: {joined}")
        lines.append("")

    lines.extend(
        [
            "## 5. Test Suite Analysis (Static AST)",
            "",
            f"> {report.test_inventory.coverage_note}",
            "",
            f"- **Test Directories**: {', '.join(f'`{d}`' for d in report.test_inventory.test_directories)}",
            f"- **Conftest Files**: {', '.join(f'`{c}`' for c in report.test_inventory.conftest_files) or 'None'}",
            f"- **Test Files (`test_*`)**: {report.test_inventory.total_test_files}",
            f"- **Top-Level Test Functions**: {report.test_inventory.total_test_functions}",
            f"- **Test Classes / Methods**: {report.test_inventory.total_test_classes} / {report.test_inventory.total_test_methods}",
            f"- **Fixtures Defined**: {report.test_inventory.total_fixtures}",
            f"- **Configured Markers**: {', '.join(f'`{m}`' for m in report.test_inventory.configured_markers) or 'None'}",
            f"- **Markers Used in AST**: {', '.join(f'`{m}`' for m in report.test_inventory.discovered_markers) or 'None'}",
            "",
            "### Source-to-Test Module Mapping",
            "",
            "| Source Module | Mapped Test Files |",
            "| --- | ---: |",
        ]
    )

    for src_mod, test_paths in report.test_inventory.source_to_test_map.items():
        lines.append(f"| `{src_mod}` | {len(test_paths)} |")

    lines.extend(["", "## 6. Existing Features by Category", ""])
    for feat in report.existing_features:
        lines.extend(
            [
                f"### {feat.name}",
                f"- **Summary**: {feat.summary}",
                f"- **Modules**: {', '.join(f'`{m}`' for m in feat.source_modules)}",
                f"- **Key Classes**: {', '.join(f'`{c}`' for c in feat.key_classes[:12]) or 'None'}",
                f"- **Key Functions**: {', '.join(f'`{fn}`' for fn in feat.key_functions[:12]) or 'None'}",
                f"- **Docs**: {', '.join(f'`{d}`' for d in feat.documentation_files[:8]) or 'None'}",
                f"- **Related Tests**: {len(feat.related_test_files)} file(s)",
                "",
            ]
        )

    lines.extend(["## 7. Candidate Feature Opportunities", ""])
    for opp in report.feature_opportunities:
        lines.extend(
            [
                f"### {opp.feature_name}",
                f"- **Opportunity ID**: `{opp.opportunity_id}`",
                f"- **Relevant Modules**: {', '.join(f'`{m}`' for m in opp.relevant_source_modules)}",
                f"- **Existing Functionality**: {opp.existing_functionality}",
                f"- **Proposed New Behavior**: {opp.proposed_new_behavior}",
                f"- **Technical Feasibility**: {opp.technical_feasibility}",
                "- **Potential Regression Risks**:",
            ]
        )
        for risk in opp.potential_regression_risks:
            lines.append(f"  - {risk}")
        lines.append("")

    if report.parse_errors:
        lines.extend(["## 8. Parse Errors", ""])
        for err in report.parse_errors:
            lines.append(f"- `{err.path}` ({err.error_type}, line {err.lineno}): {err.message}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def write_analysis_outputs(
    output_dir: Path,
    manifest: RepositoryManifest,
    report: AnalysisReport,
) -> dict[str, Path]:
    """Write repository_manifest.json, analysis_report.json, and analysis_report.md."""
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = output_dir / "repository_manifest.json"
    json_path = output_dir / "analysis_report.json"
    md_path = output_dir / "analysis_report.md"

    _write_deterministic_json(manifest_path, manifest.model_dump(mode="json"))
    _write_deterministic_json(json_path, report.model_dump(mode="json"))

    md_content = render_markdown_report(report)
    with md_path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(md_content)

    return {
        "repository_manifest": manifest_path,
        "analysis_report_json": json_path,
        "analysis_report_md": md_path,
    }
