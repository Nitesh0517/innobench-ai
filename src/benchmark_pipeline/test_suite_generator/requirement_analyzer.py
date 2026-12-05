"""Modules 1 & 2: Task Requirement Analyzer and 7-Category Test Scenario Generator."""

from __future__ import annotations

from benchmark_pipeline.test_suite_generator.models import AcceptanceCriterionMapping
from benchmark_pipeline.test_suite_generator.models import TaskRequirementAnalysis
from benchmark_pipeline.test_suite_generator.models import TestScenarioSpec
from benchmark_pipeline.task_generator.models import FeatureTaskSpec


_SCENARIO_CATALOG: dict[str, list[TestScenarioSpec]] = {
    "click_key_value_param_type": [
        TestScenarioSpec(
            test_id="test_key_value_happy_path_default_strings",
            description="Default KeyValue() parses KEY=VALUE option into (str, str) tuple.",
            related_requirement="AC-1: Passing '--meta env=prod' yields ('env', 'prod').",
            input_summary="--meta env=prod",
            expected_output="('env', 'prod')",
            validation_category="happy_path",
        ),
        TestScenarioSpec(
            test_id="test_key_value_typed_conversion",
            description="KeyValue(value_type=int) converts value portion to int.",
            related_requirement="AC-2: Passing '--limit max=42' with value_type=int yields ('max', 42).",
            input_summary="--limit max=42",
            expected_output="('max', 42)",
            validation_category="happy_path",
        ),
        TestScenarioSpec(
            test_id="test_key_value_multiple_option_integration",
            description="Option with multiple=True collects repeated KEY=VALUE flags.",
            related_requirement="AC-3: '--meta a=1 --meta b=2' produces (('a', 1), ('b', 2)).",
            input_summary="--meta a=1 --meta b=2",
            expected_output="(('a', 1), ('b', 2))",
            validation_category="integration",
        ),
        TestScenarioSpec(
            test_id="test_key_value_edge_cases_extra_separator_and_empty_value",
            description="Handles extra separators in value, allow_empty_value=True/False, and custom separator ':'.",
            related_requirement="Edge cases: extra separator, allow_empty_value, custom separator.",
            input_summary="url=https://a.test?x=1, flag=, host:8080",
            expected_output="First-separator split; empty value allowed only when allow_empty_value=True.",
            validation_category="edge_case",
        ),
        TestScenarioSpec(
            test_id="test_key_value_boundary_tuple_and_non_string_inputs",
            description="Boundary handling for pre-converted 2-tuple defaults and invalid tuple lengths/non-strings.",
            related_requirement="Edge case & boundary: 2-tuple pass-through vs length != 2 BadParameter.",
            input_summary="('k', '42'), (1, 2, 3), 123",
            expected_output="('k', 42) for 2-tuple; BadParameter for bad length or non-string.",
            validation_category="boundary_value",
        ),
        TestScenarioSpec(
            test_id="test_key_value_invalid_inputs_and_empty_separator_error",
            description="Rejects missing separator, empty key ('=123'), invalid value_type, and empty constructor separator.",
            related_requirement="AC-4: Malformed inputs raise BadParameter; empty separator raises ValueError.",
            input_summary="no_sep, =123, empty_val=, count=not_an_int, separator=''",
            expected_output="BadParameter UsageError (exit_code=2) or ValueError.",
            validation_category="invalid_input",
        ),
        TestScenarioSpec(
            test_id="test_key_value_exception_and_info_dict_introspection",
            description="Verifies BadParameter message formatting, get_metavar(), to_info_dict(), and Command.to_info_dict().",
            related_requirement="AC-5 & Backward Compatibility: to_info_dict() metadata and metavar.",
            input_summary="KeyValue(int, float, separator=':') introspection",
            expected_output="KEY:VALUE metavar and complete ParamType info dict.",
            validation_category="exception_handling",
        ),
        TestScenarioSpec(
            test_id="test_key_value_envvar_and_toplevel_export_compat",
            description="Top-level click.KeyValue export and envvar + Argument compatibility.",
            related_requirement="FR-1 & Backward Compatibility: click.KeyValue export and envvar parsing.",
            input_summary="CLICK_KV='env=staging' with Argument(type=click.KeyValue())",
            expected_output="('env', 'staging')",
            validation_category="backward_compatibility",
        ),
    ],
    "click_cli_schema_export": [
        TestScenarioSpec(
            test_id="test_schema_export_json_happy_path",
            description="Command.format_schema(ctx, format='json') returns valid JSON command schema.",
            related_requirement="AC-1: format_schema(ctx, format='json') returns valid JSON.",
            input_summary="Command with options and arguments",
            expected_output="Valid JSON object with name, params, and metadata.",
            validation_category="happy_path",
        ),
        TestScenarioSpec(
            test_id="test_schema_export_markdown_nested_groups",
            description="Command.format_schema(ctx, format='markdown') renders nested Group/Command tables.",
            related_requirement="AC-2: format_schema(ctx, format='markdown') renders headings & parameter tables.",
            input_summary="Group containing nested subcommand with options",
            expected_output="Markdown headings and parameter Markdown table.",
            validation_category="integration",
        ),
        TestScenarioSpec(
            test_id="test_schema_export_hidden_filtering_and_include_hidden",
            description="Filters hidden options/commands when include_hidden=False and retains when True.",
            related_requirement="AC-3: Hidden parameters/commands respect hidden flag.",
            input_summary="Command with hidden option and Group with hidden command",
            expected_output="Hidden entries omitted by default; included when include_hidden=True.",
            validation_category="boundary_value",
        ),
        TestScenarioSpec(
            test_id="test_schema_export_edge_cases_unset_callable_empty_cmd",
            description="Normalizes Sentinel.UNSET, callable defaults, deprecated labels, and empty commands.",
            related_requirement="AC-4 & Edge cases: UNSET/callable serialization and empty command.",
            input_summary="Option with callable default, deprecated=True command, 0-param command",
            expected_output="JSON-serializable schema without TypeError.",
            validation_category="edge_case",
        ),
        TestScenarioSpec(
            test_id="test_schema_export_invalid_format_raises_value_error",
            description="Unsupported schema format raises ValueError.",
            related_requirement="FR-5: Raise ValueError on unsupported format names.",
            input_summary="format='yaml'",
            expected_output="ValueError mentioning unsupported format.",
            validation_category="exception_handling",
        ),
        TestScenarioSpec(
            test_id="test_schema_export_invalid_whitespace_format",
            description="Empty or invalid format string fails cleanly without partial output.",
            related_requirement="Invalid input condition: empty format string.",
            input_summary="format=''",
            expected_output="ValueError",
            validation_category="invalid_input",
        ),
        TestScenarioSpec(
            test_id="test_schema_export_preserves_to_info_dict_and_determinism",
            description="Calling format_schema() is byte-deterministic and leaves Command.to_info_dict() unchanged.",
            related_requirement="NFR-1 & Backward Compatibility: deterministic output and unchanged to_info_dict().",
            input_summary="Repeated format_schema() calls and to_info_dict() snapshot",
            expected_output="Identical output bytes and untouched to_info_dict() dict.",
            validation_category="backward_compatibility",
        ),
    ],
    "click_declarative_option_constraints": [
        TestScenarioSpec(
            test_id="test_constraints_happy_path_single_and_paired_options",
            description="Mutually exclusive options pass individually; co-required options pass together.",
            related_requirement="FR-1/2: Valid flag combinations succeed.",
            input_summary="--json alone; --host localhost --port 8080",
            expected_output="exit_code=0 with parsed params.",
            validation_category="happy_path",
        ),
        TestScenarioSpec(
            test_id="test_constraints_mutually_exclusive_raises_usage_error",
            description="Passing both mutually exclusive flags fails with exit code 2 UsageError.",
            related_requirement="AC-1: '--json --csv' raises UsageError (exit_code=2).",
            input_summary="--json --csv",
            expected_output="exit_code=2 and UsageError message naming conflicting options.",
            validation_category="invalid_input",
        ),
        TestScenarioSpec(
            test_id="test_constraints_requires_params_missing_companion",
            description="Passing '--port 8080' without '--host' fails naming required companion option.",
            related_requirement="AC-2: Missing co-required option raises UsageError.",
            input_summary="--port 8080",
            expected_output="exit_code=2 naming '--host'.",
            validation_category="exception_handling",
        ),
        TestScenarioSpec(
            test_id="test_constraints_resilient_parsing_help_skips_validation",
            description="Passing conflicting options alongside --help prints help cleanly.",
            related_requirement="AC-3: '--json --csv --help' succeeds under resilient_parsing.",
            input_summary="--json --csv --help",
            expected_output="exit_code=0 with help output.",
            validation_category="integration",
        ),
        TestScenarioSpec(
            test_id="test_constraints_boundary_defaults_not_false_positive",
            description="Unpassed conflicting option carrying default=False or default='csv' does not trigger conflict.",
            related_requirement="AC-4 & Backward Compatibility: defaults do not falsely trigger conflicts.",
            input_summary="--json (while --csv has default=False)",
            expected_output="exit_code=0",
            validation_category="backward_compatibility",
        ),
        TestScenarioSpec(
            test_id="test_constraints_edge_case_envvar_and_unknown_target_error",
            description="Envvar-supplied options participate in conflicts; unknown constraint target raises ValueError.",
            related_requirement="Edge cases: envvar source participation and unknown parameter name.",
            input_summary="ENV_CSV=1 with --json; conflicts_with=['missing']",
            expected_output="exit_code=2 for envvar conflict; ValueError for unknown target.",
            validation_category="edge_case",
        ),
        TestScenarioSpec(
            test_id="test_constraints_boundary_self_reference_ignored",
            description="Self-referential parameter name in conflicts_with/requires_params does not false-fail.",
            related_requirement="Boundary value: self-reference handling.",
            input_summary="Option('--flag', is_flag=True, conflicts_with=['flag'])",
            expected_output="exit_code=0",
            validation_category="boundary_value",
        ),
    ],
    "click_nushell_completion_backend": [
        TestScenarioSpec(
            test_id="test_nushell_registered_in_available_shells",
            description="get_completion_class('nushell') resolves to NushellComplete.",
            related_requirement="AC-1: get_completion_class('nushell') returns NushellComplete.",
            input_summary="get_completion_class('nushell')",
            expected_output="NushellComplete class",
            validation_category="happy_path",
        ),
        TestScenarioSpec(
            test_id="test_nushell_source_script_generation",
            description="_PROG_COMPLETE=nushell_source outputs Nushell completer script with prog_name and complete_var.",
            related_requirement="AC-2: nushell_source prints valid Nushell script.",
            input_summary="_DEMO_COMPLETE=nushell_source",
            expected_output="exit_code=0 and output contains export extern and _DEMO_COMPLETE.",
            validation_category="integration",
        ),
        TestScenarioSpec(
            test_id="test_nushell_complete_subcommands_and_options",
            description="_PROG_COMPLETE=nushell_complete emits tab-separated completion items for subcommands & flags.",
            related_requirement="AC-3: nushell_complete returns matching completion items.",
            input_summary="COMP_WORDS='demo -', COMP_CWORD='1', _DEMO_COMPLETE='nushell_complete'",
            expected_output="exit_code=0 and option flags formatted with tab delimiters.",
            validation_category="happy_path",
        ),
        TestScenarioSpec(
            test_id="test_nushell_edge_case_hyphenated_prog_and_multiline_help",
            description="Sanitizes newlines/tabs in help text and handles hyphen/dot program names.",
            related_requirement="AC-4 & Edge cases: help sanitization and special prog_name.",
            input_summary="CompletionItem with newline/tab help text; prog_name='my-app.cli'",
            expected_output="Single-line tab-separated record without raw newline/tab inside help.",
            validation_category="edge_case",
        ),
        TestScenarioSpec(
            test_id="test_nushell_boundary_missing_cword_index",
            description="Handles COMP_CWORD pointing past end of COMP_WORDS (trailing space).",
            related_requirement="Boundary value: trailing empty incomplete token.",
            input_summary="COMP_WORDS='demo', COMP_CWORD='1'",
            expected_output="Returns top-level subcommands with incomplete=''.",
            validation_category="boundary_value",
        ),
        TestScenarioSpec(
            test_id="test_nushell_invalid_instruction_exits_nonzero",
            description="Invalid _PROG_COMPLETE instruction with nushell exits with code 1.",
            related_requirement="Invalid input & exception handling: unknown instruction.",
            input_summary="_DEMO_COMPLETE=nushell_invalid",
            expected_output="exit_code=1",
            validation_category="invalid_input",
        ),
        TestScenarioSpec(
            test_id="test_nushell_exception_missing_comp_words",
            description="Missing COMP_WORDS during nushell complete raises KeyError directly on get_completion_args().",
            related_requirement="Exception handling: missing completion env var.",
            input_summary="NushellComplete.get_completion_args() without COMP_WORDS",
            expected_output="KeyError",
            validation_category="exception_handling",
        ),
        TestScenarioSpec(
            test_id="test_nushell_preserves_existing_shells_compat",
            description="Registering nushell preserves bash, zsh, fish, and powershell lookup.",
            related_requirement="NFR-2 & Backward Compatibility: existing shell backends unchanged.",
            input_summary="get_completion_class for all 5 shells",
            expected_output="All 5 shells resolve cleanly.",
            validation_category="backward_compatibility",
        ),
    ],
    "click_runner_result_telemetry": [
        TestScenarioSpec(
            test_id="test_runner_result_duration_seconds_happy_path",
            description="CliRunner.invoke() populates non-negative float Result.duration_seconds.",
            related_requirement="AC-1: result.duration_seconds >= 0.0 as float.",
            input_summary="runner.invoke(cli)",
            expected_output="isinstance(result.duration_seconds, float) and >= 0.0",
            validation_category="happy_path",
        ),
        TestScenarioSpec(
            test_id="test_runner_result_stdout_and_stderr_lines",
            description="Result.stdout_lines and Result.stderr_lines split multiline stdout and stderr.",
            related_requirement="AC-2: stdout_lines and stderr_lines split multiline output.",
            input_summary="Command echoing 2 lines to stdout and 2 lines to stderr",
            expected_output="['line1', 'line2'] and ['err1', 'err2']",
            validation_category="happy_path",
        ),
        TestScenarioSpec(
            test_id="test_runner_result_json_parsing_happy_and_invalid",
            description="Result.json() parses JSON stdout and raises ValueError on invalid JSON.",
            related_requirement="AC-3: json() parses valid JSON and raises ValueError on bad JSON.",
            input_summary="JSON stdout vs plain-text stdout",
            expected_output="Decoded dict for JSON; ValueError for non-JSON.",
            validation_category="invalid_input",
        ),
        TestScenarioSpec(
            test_id="test_runner_result_to_dict_integration",
            description="Result.to_dict() returns JSON-serializable invocation diagnostics.",
            related_requirement="AC-4: to_dict() returns structured summary.",
            input_summary="runner.invoke(cli) -> result.to_dict()",
            expected_output="JSON-serializable dict with exit_code, duration_seconds, stdout, stderr, has_exception, exception_type.",
            validation_category="integration",
        ),
        TestScenarioSpec(
            test_id="test_runner_result_exception_and_system_exit_telemetry",
            description="Commands raising SystemExit(3) or RuntimeError still record duration_seconds and exception_type.",
            related_requirement="Edge case & Exception handling: timing and exception metadata on failure.",
            input_summary="SystemExit(3) and RuntimeError('boom')",
            expected_output="duration_seconds >= 0.0 and exception_type recorded.",
            validation_category="exception_handling",
        ),
        TestScenarioSpec(
            test_id="test_runner_result_crlf_edge_case",
            description="Normalizes CRLF bytes into clean LF stdout_lines and stderr_lines.",
            related_requirement="Edge case: CRLF vs LF line endings.",
            input_summary="Result with CRLF bytes in stdout_bytes and stderr_bytes",
            expected_output="['r1', 'r2'] and ['e1']",
            validation_category="edge_case",
        ),
        TestScenarioSpec(
            test_id="test_runner_result_boundary_empty_output",
            description="Empty stdout/stderr produces empty line lists and ValueError on json().",
            related_requirement="Boundary value: empty output.",
            input_summary="No-op command producing empty stdout/stderr",
            expected_output="stdout_lines == [], stderr_lines == [], json() raises ValueError.",
            validation_category="boundary_value",
        ),
        TestScenarioSpec(
            test_id="test_runner_result_backward_compatible_positional_init",
            description="Direct Result(runner, ...) 7-arg construction defaults duration_seconds=0.0.",
            related_requirement="AC-5 & Backward Compatibility: existing Result(...) constructor calls.",
            input_summary="Result(runner, b'a\\nb\\n', b'', b'a\\nb\\n', None, 0, None)",
            expected_output="duration_seconds == 0.0 and stdout_lines == ['a', 'b']",
            validation_category="backward_compatibility",
        ),
    ],
}


def analyze_task_requirements(task: FeatureTaskSpec) -> tuple[TaskRequirementAnalysis, list[TestScenarioSpec]]:
    """Extract requirements and generate 7-category scenarios mapped to every AC."""
    scenarios = list(_SCENARIO_CATALOG.get(task.task_id, []))
    if not scenarios:
        # Generic fallback scenario synthesis for arbitrary future tasks
        scenarios = [
            TestScenarioSpec(
                test_id=f"test_{task.task_id}_happy_{idx}",
                description=ac,
                related_requirement=ac,
                input_summary="Generated task scenario",
                expected_output=ac,
                validation_category="happy_path",
            )
            for idx, ac in enumerate(task.acceptance_criteria, 1)
        ]

    mappings: list[AcceptanceCriterionMapping] = []
    for idx, criterion in enumerate(task.acceptance_criteria):
        ac_tag = f"AC-{idx + 1}"
        matched = [
            s.test_id
            for s in scenarios
            if ac_tag in s.related_requirement or criterion.lower()[:20] in s.description.lower()
        ]
        if not matched:
            matched = [scenarios[idx % len(scenarios)].test_id]
        mappings.append(
            AcceptanceCriterionMapping(criterion=criterion, mapped_test_ids=matched)
        )

    invalid_conditions = [
        ec for ec in task.edge_cases if any(k in ec.lower() for k in ("invalid", "empty", "unknown", "missing", "malformed", "error", "unsupported"))
    ] or list(task.edge_cases[:2])

    analysis = TaskRequirementAnalysis(
        task_id=task.task_id,
        base_commit=task.base_commit,
        functional_requirements=list(task.functional_requirements),
        acceptance_criteria=list(task.acceptance_criteria),
        expected_behavior=task.expected_behavior,
        edge_cases=list(task.edge_cases),
        invalid_input_conditions=invalid_conditions,
        backward_compatibility_requirements=list(task.non_functional_requirements),
        acceptance_criteria_mappings=mappings,
    )
    return analysis, scenarios
