"""Module 3: Implementation Planner with strict scope validation."""

from __future__ import annotations

from benchmark_pipeline.ref_implementer.models import ImplementationPlan
from benchmark_pipeline.ref_implementer.models import SourceContextBundle
from benchmark_pipeline.task_generator.models import FeatureTaskSpec


def validate_plan_scope(
    plan: ImplementationPlan,
    context: SourceContextBundle,
) -> ImplementationPlan:
    """Reject plans that attempt to modify files outside the task's scoped source files."""
    allowed = set(context.target_files)
    unrelated = sorted(set(plan.files_to_modify) - allowed)
    if unrelated or plan.new_files_required:
        reasons: list[str] = []
        if unrelated:
            reasons.append(f"Unrelated files in modification list: {unrelated}")
        if plan.new_files_required:
            reasons.append(f"Unrequested new files proposed: {plan.new_files_required}")
        return plan.model_copy(
            update={
                "scope_valid": False,
                "scope_rejection_reason": "; ".join(reasons),
            }
        )
    return plan


def build_implementation_plan(
    task: FeatureTaskSpec,
    context: SourceContextBundle,
) -> ImplementationPlan:
    """Construct a scoped, deterministic ImplementationPlan for a FeatureTaskSpec."""
    plan_map: dict[str, dict[str, list[str]]] = {
        "click_key_value_param_type": {
            "files_to_modify": ["src/click/types.py", "src/click/__init__.py"],
            "symbols_to_introduce": [
                "click.types.KeyValue",
                "click.KeyValue",
            ],
            "interfaces_to_preserve": [
                "ParamType.convert(value, param, ctx)",
                "ParamType.get_metavar(param, ctx)",
                "ParamType.to_info_dict()",
                "Parameter.type_cast_value(ctx, value)",
            ],
            "required_imports": ["Already available in click/types.py (typing as t, convert_type, ParamType)"],
            "backward_compatibility_notes": [
                "Existing tuple defaults of length 2 are returned after converting key and value elements.",
                "Existing ParamType subclasses and convert_type() signatures remain untouched.",
            ],
            "expected_test_scenarios": [
                "Default string=string parsing ('env=prod' -> ('env', 'prod')).",
                "Typed key_type/value_type conversion (e.g., value_type=int).",
                "multiple=True option aggregation and custom separator (':').",
                "Empty key, missing separator, and invalid typed value BadParameter errors.",
            ],
        },
        "click_cli_schema_export": {
            "files_to_modify": ["src/click/formatting.py", "src/click/core.py"],
            "symbols_to_introduce": [
                "click.formatting.render_schema_markdown",
                "click.core._normalize_schema_value",
                "click.core.Command.format_schema",
            ],
            "interfaces_to_preserve": [
                "Command.to_info_dict(ctx)",
                "Group.to_info_dict(ctx)",
                "Command.format_help(ctx, formatter)",
                "HelpFormatter public methods",
            ],
            "required_imports": ["Lazy `import json` inside Command.format_schema() to satisfy test_imports.py"],
            "backward_compatibility_notes": [
                "Command.to_info_dict() output dict keys and values remain completely unchanged.",
                "Non-JSON-serializable defaults (Sentinel.UNSET, callables, Path objects) normalize safely.",
            ],
            "expected_test_scenarios": [
                "Command.format_schema(ctx, format='json') across nested Group and Command trees.",
                "Command.format_schema(ctx, format='markdown') table and subcommand section formatting.",
                "Hidden parameter/command filtering and UNSET/callable default normalization.",
                "Unsupported format name raising ValueError.",
            ],
        },
        "click_declarative_option_constraints": {
            "files_to_modify": ["src/click/core.py"],
            "symbols_to_introduce": [
                "Parameter.conflicts_with",
                "Parameter.requires_params",
                "Command._validate_param_constraints",
            ],
            "interfaces_to_preserve": [
                "Parameter.__init__ positional and keyword defaults",
                "Option.__init__ forwarding **attrs to super().__init__",
                "Parameter.to_info_dict() and Option.to_info_dict() exact keys",
                "Command.parse_args() resilient_parsing behavior",
            ],
            "required_imports": ["No new imports required in click/core.py"],
            "backward_compatibility_notes": [
                "Commands without conflicts_with/requires_params incur zero behavior change.",
                "ParameterSource checks ensure unpassed defaults do not falsely trigger conflicts.",
                "to_info_dict() keys remain unchanged so tests/test_info_dict.py continues to pass.",
            ],
            "expected_test_scenarios": [
                "Mutually exclusive flags passed together raise UsageError (exit_code=2).",
                "Co-required option passed without companion option raises UsageError.",
                "Passing conflicting flag with default=False on peer does not false-positive.",
                "Passing '--json --help' succeeds cleanly when resilient_parsing=True.",
            ],
        },
        "click_nushell_completion_backend": {
            "files_to_modify": ["src/click/shell_completion.py"],
            "symbols_to_introduce": [
                "click.shell_completion._SOURCE_NUSHELL",
                "click.shell_completion.NushellComplete",
            ],
            "interfaces_to_preserve": [
                "ShellComplete base class contract",
                "BashComplete, ZshComplete, FishComplete, PowerShellComplete behavior",
                "add_completion_class() and get_completion_class()",
            ],
            "required_imports": ["Lazy `import json` inside NushellComplete.format_completion() or TSV formatting"],
            "backward_compatibility_notes": [
                "Existing shells ('bash', 'zsh', 'fish', 'powershell') retain identical behavior.",
            ],
            "expected_test_scenarios": [
                "get_completion_class('nushell') resolves to NushellComplete.",
                "_PROG_COMPLETE=nushell_source generates valid Nushell script referencing complete_var and prog_name.",
                "_PROG_COMPLETE=nushell_complete outputs completion records with escaped help text.",
            ],
        },
        "click_runner_result_telemetry": {
            "files_to_modify": ["src/click/testing.py"],
            "symbols_to_introduce": [
                "Result.duration_seconds",
                "Result.stdout_lines",
                "Result.stderr_lines",
                "Result.json",
                "Result.to_dict",
            ],
            "interfaces_to_preserve": [
                "Result.__init__ 7-arg and 8-arg call compatibility",
                "Result.stdout, Result.stderr, Result.output, Result.__repr__",
                "CliRunner.invoke() signature and return type",
            ],
            "required_imports": ["time (stdlib perf_counter) and lazy `import json` inside Result.json()"],
            "backward_compatibility_notes": [
                "duration_seconds defaults to 0.0 for callers instantiating Result directly.",
                "Deprecated CliRunner.isolated_filesystem() is left untouched.",
            ],
            "expected_test_scenarios": [
                "CliRunner.invoke() populates duration_seconds >= 0.0 even when SystemExit or Exception occurs.",
                "Result.stdout_lines and Result.stderr_lines split lines consistently.",
                "Result.json() parses valid JSON stdout and raises ValueError on invalid JSON.",
                "Result.to_dict() produces JSON-serializable summary dict.",
            ],
        },
    }

    spec = plan_map.get(task.task_id)
    if spec is None:
        plan = ImplementationPlan(
            task_id=task.task_id,
            feature_title=task.feature_title,
            base_commit=task.base_commit,
            files_to_modify=context.target_files,
            symbols_to_introduce=task.api_changes_summary,
            interfaces_to_preserve=context.extension_points,
            required_imports=["Standard library only"],
            backward_compatibility_notes=context.compatibility_constraints,
            expected_test_scenarios=task.acceptance_criteria,
        )
    else:
        plan = ImplementationPlan(
            task_id=task.task_id,
            feature_title=task.feature_title,
            base_commit=task.base_commit,
            files_to_modify=spec["files_to_modify"],
            symbols_to_introduce=spec["symbols_to_introduce"],
            interfaces_to_preserve=spec["interfaces_to_preserve"],
            required_imports=spec["required_imports"],
            backward_compatibility_notes=spec["backward_compatibility_notes"],
            expected_test_scenarios=spec["expected_test_scenarios"],
        )

    return validate_plan_scope(plan, context)


def render_implementation_plan_md(
    plan: ImplementationPlan,
    context: SourceContextBundle,
) -> str:
    """Render an ImplementationPlan to Markdown."""
    lines: list[str] = [
        f"# Implementation Plan: `{plan.task_id}`",
        "",
        f"- **Feature**: {plan.feature_title}",
        f"- **Pinned Base Commit**: `{plan.base_commit}`",
        f"- **Scope Valid**: `{plan.scope_valid}`",
        "",
        "## Files to Modify",
        *[f"- `{f}`" for f in plan.files_to_modify],
        "",
        "## New Files Required",
        *(["- None"] if not plan.new_files_required else [f"- `{f}`" for f in plan.new_files_required]),
        "",
        "## Symbols to Introduce",
        *[f"- `{s}`" for s in plan.symbols_to_introduce],
        "",
        "## Existing Interfaces to Preserve",
        *[f"- `{i}`" for i in plan.interfaces_to_preserve],
        "",
        "## Required Imports",
        *[f"- {r}" for r in plan.required_imports],
        "",
        "## Backward Compatibility Considerations",
        *[f"- {b}" for b in plan.backward_compatibility_notes],
        "",
        "## Expected Test Scenarios",
        *[f"- {s}" for s in plan.expected_test_scenarios],
        "",
        "## Related Baseline Regression Tests",
        *[f"- `{t}`" for t in context.core_regression_test_files + context.related_test_files],
    ]
    return "\n".join(lines).rstrip() + "\n"
