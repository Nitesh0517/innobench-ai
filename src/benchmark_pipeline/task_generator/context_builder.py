"""Repository Context Builder: loads Phase 2 reports into structured LLM context."""

from __future__ import annotations

import json
from pathlib import Path

from benchmark_pipeline.task_generator.models import ImportantModuleSummary
from benchmark_pipeline.task_generator.models import RepositoryContext
from benchmark_pipeline.task_generator.models import ValidatedOpportunitiesReport


def build_repository_context(analysis_dir: Path) -> tuple[RepositoryContext, dict]:
    """Load Phase 2 analysis outputs and construct a grounded RepositoryContext."""
    report_json_path = analysis_dir / "analysis_report.json"
    manifest_json_path = analysis_dir / "repository_manifest.json"
    report_md_path = analysis_dir / "analysis_report.md"

    if not report_json_path.is_file():
        raise FileNotFoundError(f"Missing Phase 2 report: {report_json_path}")
    if not manifest_json_path.is_file():
        raise FileNotFoundError(f"Missing Phase 2 manifest: {manifest_json_path}")
    if not report_md_path.is_file():
        raise FileNotFoundError(f"Missing Phase 2 markdown report: {report_md_path}")

    report_data = json.loads(report_json_path.read_text(encoding="utf-8"))
    _manifest_data = json.loads(manifest_json_path.read_text(encoding="utf-8"))
    _ = report_md_path.read_text(encoding="utf-8")

    relationships = report_data.get("module_relationships", {})
    imported_by: dict[str, list[str]] = relationships.get("imported_by", {})
    source_to_test: dict[str, list[str]] = report_data.get("test_inventory", {}).get(
        "source_to_test_map", {}
    )

    public_api_exports: list[str] = []
    module_summaries: list[ImportantModuleSummary] = []

    for mod in report_data.get("classes_and_functions", []):
        mod_name = mod["module_name"]
        if mod["path"].endswith("/__init__.py"):
            public_api_exports = sorted(set(mod.get("public_symbols", [])))
            for imp in mod.get("imports", []):
                if imp.get("kind") == "from_import" and imp.get("level", 0) > 0:
                    public_api_exports.extend(
                        name for name in imp.get("names", []) if not name.startswith("_")
                    )
            public_api_exports = sorted(set(public_api_exports))
            continue

        module_summaries.append(
            ImportantModuleSummary(
                module_name=mod_name,
                path=mod["path"],
                line_count=mod["line_count"],
                imported_by_count=len(imported_by.get(mod_name, [])),
                public_symbols=mod.get("public_symbols", []),
                key_classes=[
                    cls["name"]
                    for cls in mod.get("classes", [])
                    if not cls["name"].startswith("_")
                ],
                key_functions=[
                    fn["name"]
                    for fn in mod.get("functions", [])
                    if not fn["name"].startswith("_")
                ],
                related_test_files=source_to_test.get(mod_name, []),
            )
        )

    module_summaries.sort(
        key=lambda item: (-item.imported_by_count, -item.line_count, item.module_name)
    )

    features_summary = [
        {
            "name": feat["name"],
            "modules": ", ".join(feat.get("source_modules", [])),
            "summary": feat.get("summary", ""),
        }
        for feat in report_data.get("existing_features", [])
    ]

    test_inv = report_data.get("test_inventory", {})
    test_org = {
        "test_directories": test_inv.get("test_directories", []),
        "total_test_files": test_inv.get("total_test_files", 0),
        "total_test_cases_static": test_inv.get("total_test_cases_static", 0),
        "total_fixtures": test_inv.get("total_fixtures", 0),
        "configured_markers": test_inv.get("configured_markers", {}),
        "discovered_markers": test_inv.get("discovered_markers", []),
    }

    deps = report_data.get("dependencies", {})
    base_commit = report_data.get("base_commit", {})
    context = RepositoryContext(
        repository_name=report_data["repository_name"],
        repository_url=report_data.get("repository_url", ""),
        base_commit_hash=base_commit["commit_hash"],
        commit_date=base_commit.get("commit_date", ""),
        commit_subject=base_commit.get("commit_subject", ""),
        layout_style=report_data.get("project_structure", {}).get("layout_style", ""),
        requires_python=deps.get("requires_python"),
        runtime_dependencies=deps.get("runtime_dependencies", []),
        dependency_groups=deps.get("dependency_groups", {}),
        public_api_exports=public_api_exports,
        important_modules=module_summaries,
        existing_features_summary=features_summary,
        test_organization=test_org,
        extension_base_classes=relationships.get("extension_base_classes", {}),
        candidate_opportunities_count=len(report_data.get("feature_opportunities", [])),
    )
    return context, report_data


def render_task_generation_prompt(
    context: RepositoryContext,
    validated_opportunities: ValidatedOpportunitiesReport,
) -> str:
    """Build a deterministic, repository-grounded prompt for LLM task generation."""
    accepted = [item for item in validated_opportunities.results if item.is_valid]
    rejected = [item for item in validated_opportunities.results if not item.is_valid]

    lines: list[str] = [
        f"# Feature-Development Task Generation Prompt for `{context.repository_name}`",
        "",
        "## Target Baseline",
        f"- **Repository**: `{context.repository_name}` ({context.repository_url})",
        f"- **Pinned Base Commit**: `{context.base_commit_hash}`",
        f"- **Layout**: `{context.layout_style}` | **Python**: `{context.requires_python}`",
        f"- **Runtime Dependencies**: {', '.join(context.runtime_dependencies) or 'None (Python stdlib only)'}",
        "",
        "## Important Modules & Public Surfaces",
    ]

    for mod in context.important_modules[:10]:
        lines.append(
            f"- `{mod.module_name}` (`{mod.path}`, {mod.line_count} lines, "
            f"imported_by={mod.imported_by_count}): classes={mod.key_classes[:6]}, "
            f"functions={mod.key_functions[:6]}, tests={len(mod.related_test_files)}"
        )

    lines.extend(["", "## Existing Capabilities (Do Not Duplicate)"])
    for feat in context.existing_features_summary:
        lines.append(f"- **{feat['name']}** (`{feat['modules']}`): {feat['summary']}")

    lines.extend(["", "## Validated Candidate Opportunities (Scoped to Genuine Gaps)"])
    for opp in accepted:
        lines.extend(
            [
                f"### `{opp.opportunity_id}` — {opp.feature_name} ({opp.decision})",
                f"- **Modules**: {', '.join(f'`{m}`' for m in opp.relevant_source_modules)}",
                f"- **Extension Points**: {', '.join(f'`{e}`' for e in opp.identified_extension_points)}",
                f"- **Recommended Novel Scope**: {opp.recommended_scope}",
                f"- **Existing Overlaps to Avoid**: {len(opp.existing_overlaps)} noted",
                "",
            ]
        )

    if rejected:
        lines.extend(["## Rejected Opportunities (Already Implemented / Out of Scope)"])
        for opp in rejected:
            lines.append(f"- `{opp.opportunity_id}`: {opp.rationale}")
        lines.append("")

    lines.extend(
        [
            "## Generation Instructions",
            "Generate exactly 5 substantively different feature-development tasks as valid JSON "
            "matching `TaskGenerationLLMOutput`.",
            "Rules:",
            "1. Every task must target the exact pinned 40-char commit hash above.",
            "2. Focus on genuinely new features (not bug fixes, not renames, not existing features).",
            "3. Introduce zero third-party runtime dependencies and zero network/credential requirements.",
            "4. Each task must differ in core behavior, user interaction surface, API surface, "
            "target internal architecture, and acceptance criteria.",
        ]
    )
    return "\n".join(lines).rstrip() + "\n"
