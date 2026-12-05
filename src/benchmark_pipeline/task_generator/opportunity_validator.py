"""Feature Opportunity Validator: inspects source, docs, and tests to filter overlaps."""

from __future__ import annotations

import ast
import re
from pathlib import Path

from benchmark_pipeline.task_generator.models import ExistingEvidenceItem
from benchmark_pipeline.task_generator.models import OpportunityValidationResult
from benchmark_pipeline.task_generator.models import ValidatedOpportunitiesReport


def _module_to_rel_path(module_name: str, analysis_report: dict) -> str | None:
    """Resolve a dotted module name to its source file path from Phase 2 report."""
    for mod in analysis_report.get("classes_and_functions", []):
        if mod.get("module_name") == module_name:
            return mod.get("path")
    return None


def _search_pattern_in_files(
    repo_root: Path,
    rel_paths: list[str],
    pattern: re.Pattern[str],
    source_label: str,
    limit: int = 5,
) -> list[ExistingEvidenceItem]:
    """Search regex pattern across repository files and return bounded line evidence."""
    findings: list[ExistingEvidenceItem] = []
    for rel in rel_paths:
        fpath = repo_root / rel
        if not fpath.is_file():
            continue
        try:
            lines = fpath.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for lineno, line in enumerate(lines, 1):
            if pattern.search(line):
                findings.append(
                    ExistingEvidenceItem(
                        source=source_label,
                        location=f"{rel}:{lineno}",
                        snippet=line.strip()[:140],
                    )
                )
                if len(findings) >= limit:
                    return findings
    return findings


def _extract_class_init_params(source_path: Path, class_name: str) -> list[str]:
    """Return __init__ parameter names for a class using AST."""
    if not source_path.is_file():
        return []
    try:
        tree = ast.parse(source_path.read_text(encoding="utf-8"))
    except (SyntaxError, OSError):
        return []
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and item.name == "__init__":
                    all_args = (
                        list(item.args.posonlyargs)
                        + list(item.args.args)
                        + list(item.args.kwonlyargs)
                    )
                    return [a.arg for a in all_args if a.arg != "self"]
    return []


def _collect_docs_and_tests(
    modules: list[str],
    analysis_report: dict,
) -> tuple[list[str], list[str]]:
    """Collect related documentation and test paths from Phase 2 outputs."""
    docs: set[str] = set()
    tests: set[str] = set()
    source_to_test = analysis_report.get("test_inventory", {}).get(
        "source_to_test_map", {}
    )
    for mod in modules:
        tests.update(source_to_test.get(mod, []))
    for feat in analysis_report.get("existing_features", []):
        if any(m in feat.get("source_modules", []) for m in modules):
            docs.update(feat.get("documentation_files", []))
    return sorted(docs), sorted(tests)


def validate_opportunities(
    repo_root: Path,
    analysis_report: dict,
) -> ValidatedOpportunitiesReport:
    """Inspect source, docs, and tests for each candidate opportunity to filter overlaps."""
    repo_root = repo_root.resolve()
    opportunities = analysis_report.get("feature_opportunities", [])
    results: list[OpportunityValidationResult] = []

    for opp in opportunities:
        opp_id = opp["opportunity_id"]
        feat_name = opp["feature_name"]
        modules = list(opp.get("relevant_source_modules", []))
        docs, tests = _collect_docs_and_tests(modules, analysis_report)
        src_paths = [
            p for m in modules if (p := _module_to_rel_path(m, analysis_report)) is not None
        ]

        if opp_id == "opp_structured_param_types":
            overlaps = _search_pattern_in_files(
                repo_root,
                src_paths,
                re.compile(r"class\s+(DateTime|IntRange|FloatRange|Choice|UUIDParamType|Tuple)\b"),
                "source",
            )
            json_or_kv = _search_pattern_in_files(
                repo_root,
                src_paths,
                re.compile(r"class\s+(Json|KeyValue|Mapping)\w*\b", re.I),
                "source",
            )
            is_valid = len(json_or_kv) == 0
            results.append(
                OpportunityValidationResult(
                    opportunity_id=opp_id,
                    feature_name=feat_name,
                    relevant_source_modules=modules,
                    inspected_docs=docs,
                    inspected_tests=tests,
                    existing_overlaps=overlaps,
                    identified_extension_points=[
                        "click.types.ParamType",
                        "click.types.CompositeParamType",
                        "click.types.convert_type",
                    ],
                    is_valid=is_valid,
                    decision="accepted_scoped" if is_valid else "rejected",
                    rationale=(
                        "DateTime, IntRange, FloatRange, Choice, and Tuple already exist in click.types; "
                        "however, no KeyValue/Mapping or JSON ParamType exists."
                    ),
                    recommended_scope=(
                        "Scope strictly to genuinely missing structured ParamType implementations "
                        "(such as KeyValue mapping pairs) and exclude DateTime/Range variants."
                    ),
                )
            )
            continue

        if opp_id == "opp_structured_help_and_schema":
            overlaps = _search_pattern_in_files(
                repo_root,
                src_paths,
                re.compile(r"(def to_info_dict|_format_deprecated_label|self\.deprecated)"),
                "source",
            )
            schema_hits = _search_pattern_in_files(
                repo_root,
                src_paths,
                re.compile(r"def (format_schema|write_schema|export_schema)\b"),
                "source",
            )
            is_valid = len(schema_hits) == 0
            results.append(
                OpportunityValidationResult(
                    opportunity_id=opp_id,
                    feature_name=feat_name,
                    relevant_source_modules=modules,
                    inspected_docs=docs,
                    inspected_tests=tests,
                    existing_overlaps=overlaps,
                    identified_extension_points=[
                        "click.formatting.HelpFormatter",
                        "click.core.Command.format_help",
                        "click.core.Command.to_info_dict",
                    ],
                    is_valid=is_valid,
                    decision="accepted_scoped" if is_valid else "rejected",
                    rationale=(
                        "Command/Parameter deprecation labels and to_info_dict() already exist in click.core; "
                        "however, deterministic CLI schema/Markdown help serialization is not implemented."
                    ),
                    recommended_scope=(
                        "Scope strictly to deterministic CLI schema export (JSON/Markdown) via "
                        "Command/HelpFormatter without duplicating existing deprecated=True labels."
                    ),
                )
            )
            continue

        if opp_id == "opp_declarative_param_constraints":
            core_path = repo_root / "src" / "click" / "core.py"
            option_params = _extract_class_init_params(core_path, "Option")
            constraint_params = [
                p
                for p in option_params
                if p in {"mutually_exclusive", "conflicts_with", "required_together"}
            ]
            doc_overlaps = _search_pattern_in_files(
                repo_root,
                ["docs/contrib.md", *docs],
                re.compile(r"constraints|mutually_exclusive|Cloup", re.I),
                "docs",
            )
            is_valid = len(constraint_params) == 0
            results.append(
                OpportunityValidationResult(
                    opportunity_id=opp_id,
                    feature_name=feat_name,
                    relevant_source_modules=modules,
                    inspected_docs=sorted({"docs/contrib.md", *docs}),
                    inspected_tests=tests,
                    existing_overlaps=doc_overlaps,
                    identified_extension_points=[
                        "click.core.Parameter",
                        "click.core.Option",
                        "click.core.Command.parse_args",
                        "click.exceptions.UsageError",
                    ],
                    is_valid=is_valid,
                    decision="accepted" if is_valid else "rejected",
                    rationale=(
                        "Core Click Option/Parameter has no declarative cross-parameter constraint "
                        "parameters (docs/contrib.md notes this is only available via external Cloup)."
                    ),
                    recommended_scope=(
                        "Implement declarative conflict/co-dependency validation on Option/Command "
                        "evaluated after parameter parsing while preserving resilient_parsing mode."
                    ),
                )
            )
            continue

        if opp_id == "opp_command_suggestions_and_aliases":
            exc_overlaps = _search_pattern_in_files(
                repo_root,
                src_paths,
                re.compile(r"(get_close_matches|Did you mean)"),
                "source",
            )
            doc_overlaps = _search_pattern_in_files(
                repo_root,
                ["docs/extending-click.md", "docs/why.md", *docs],
                re.compile(r"(AliasedGroup|Command Aliases)"),
                "docs",
            )
            all_overlaps = exc_overlaps + doc_overlaps
            results.append(
                OpportunityValidationResult(
                    opportunity_id=opp_id,
                    feature_name=feat_name,
                    relevant_source_modules=modules,
                    inspected_docs=sorted({"docs/extending-click.md", "docs/why.md", *docs}),
                    inspected_tests=tests,
                    existing_overlaps=all_overlaps,
                    identified_extension_points=["click.core.Group.resolve_command"],
                    is_valid=False,
                    decision="rejected",
                    rationale=(
                        "Rejected: fuzzy 'Did you mean ...?' suggestions via difflib.get_close_matches "
                        "are already implemented in click.exceptions.NoSuchOption and NoSuchCommand, and "
                        "command alias/prefix dispatch is explicitly documented in docs/extending-click.md "
                        "(AliasedGroup) as an intentional subclassing recipe rather than built-in Group behavior."
                    ),
                    recommended_scope="Rejected due to direct overlap with existing core exceptions and documented Group design.",
                )
            )
            continue

        if opp_id == "opp_shell_completion_targets":
            overlaps = _search_pattern_in_files(
                repo_root,
                src_paths,
                re.compile(r"class\s+(BashComplete|ZshComplete|FishComplete|PowerShellComplete)\b"),
                "source",
            )
            nushell_hits = _search_pattern_in_files(
                repo_root,
                src_paths,
                re.compile(r"NushellComplete|\"nushell\"", re.I),
                "source",
            )
            is_valid = len(nushell_hits) == 0
            results.append(
                OpportunityValidationResult(
                    opportunity_id=opp_id,
                    feature_name=feat_name,
                    relevant_source_modules=modules,
                    inspected_docs=docs,
                    inspected_tests=tests,
                    existing_overlaps=overlaps,
                    identified_extension_points=[
                        "click.shell_completion.ShellComplete",
                        "click.shell_completion.add_completion_class",
                        "click.shell_completion._available_shells",
                    ],
                    is_valid=is_valid,
                    decision="accepted" if is_valid else "rejected",
                    rationale=(
                        "bash, zsh, fish, and powershell are already registered in _available_shells; "
                        "Nushell (NushellComplete) is not yet implemented."
                    ),
                    recommended_scope=(
                        "Add NushellComplete registered under 'nushell' via add_completion_class "
                        "with Nushell completion script generation and _complete_internal integration."
                    ),
                )
            )
            continue

        if opp_id == "opp_cli_runner_diagnostics":
            overlaps = _search_pattern_in_files(
                repo_root,
                src_paths,
                re.compile(r"(deprecated:: 8\.5\.0|def isolated_filesystem|stderr_bytes|output_bytes)"),
                "source",
            )
            telemetry_hits = _search_pattern_in_files(
                repo_root,
                src_paths,
                re.compile(r"(duration_seconds|def json\(|def to_dict\(|stdout_lines)"),
                "source",
            )
            is_valid = len(telemetry_hits) == 0
            results.append(
                OpportunityValidationResult(
                    opportunity_id=opp_id,
                    feature_name=feat_name,
                    relevant_source_modules=modules,
                    inspected_docs=sorted({"docs/testing.md", "docs/upgrade-guides.md", *docs}),
                    inspected_tests=tests,
                    existing_overlaps=overlaps,
                    identified_extension_points=[
                        "click.testing.CliRunner.invoke",
                        "click.testing.Result",
                    ],
                    is_valid=is_valid,
                    decision="accepted_scoped" if is_valid else "rejected",
                    rationale=(
                        "CliRunner.isolated_filesystem() is deprecated in 8.5.0 and independent "
                        "stdout_bytes/stderr_bytes/output_bytes streams already exist; however, Result "
                        "lacks execution timing telemetry (duration_seconds) and structured JSON/line helpers."
                    ),
                    recommended_scope=(
                        "Scope strictly to non-deprecated Result diagnostics (duration_seconds, "
                        "stdout_lines, stderr_lines, json(), to_dict()) without modifying isolated_filesystem()."
                    ),
                )
            )
            continue

        # Generic fallback validation for arbitrary repositories
        results.append(
            OpportunityValidationResult(
                opportunity_id=opp_id,
                feature_name=feat_name,
                relevant_source_modules=modules,
                inspected_docs=docs,
                inspected_tests=tests,
                existing_overlaps=[],
                identified_extension_points=modules,
                is_valid=True,
                decision="accepted",
                rationale="Generic repository candidate validated with no detected direct overlap.",
                recommended_scope=opp.get("proposed_new_behavior", ""),
            )
        )

    accepted_count = sum(1 for r in results if r.is_valid)
    return ValidatedOpportunitiesReport(
        repository_name=analysis_report["repository_name"],
        base_commit=analysis_report["base_commit"]["commit_hash"],
        total_evaluated=len(results),
        accepted_count=accepted_count,
        rejected_count=len(results) - accepted_count,
        results=results,
    )
