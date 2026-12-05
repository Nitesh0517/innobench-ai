"""Validated sample task fixture for offline/no-API-key pipeline execution & testing."""

from __future__ import annotations

import json

CLICK_BASE_COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"

VALIDATED_CLICK_TASKS_PAYLOAD: dict = {
    "tasks": [
        {
            "task_id": "click_key_value_param_type",
            "opportunity_id": "opp_structured_param_types",
            "repository_name": "pallets/click",
            "base_commit": CLICK_BASE_COMMIT,
            "feature_title": "KeyValue Structured Parameter Type for Key-Value CLI Pairs",
            "problem_statement": (
                "Users frequently pass structured configuration pairs such as '--meta env=prod' "
                "or '--tag count=3' to Click commands. Currently click.types lacks a built-in "
                "ParamType for parsing, validating, and typing delimited key-value pairs, forcing "
                "CLI authors to write repetitive custom callbacks."
            ),
            "background": (
                "click.types provides ParamType subclasses including Choice, IntRange, FloatRange, "
                "DateTime, and Tuple, plus convert_type() and Parameter.type_cast_value(). None of "
                "the existing types parse single-token delimited 'key=value' pairs with independent "
                "key/value type conversion."
            ),
            "functional_requirements": [
                "Add KeyValue(ParamType) in click.types and export it from click.__init__.",
                "Support configurable key_type, value_type, separator (default '='), and allow_empty_value.",
                "Convert raw string inputs into a (key, value) tuple using convert_type() for both sides.",
                "Raise ParamType.fail() with contextual messages on missing separator, empty key, or inner type conversion failure.",
                "Implement to_info_dict() and get_metavar() reflecting configured key/value types and separator.",
            ],
            "non_functional_requirements": [
                "Maintain full static type annotations compatible with mypy strict mode and Python >=3.10.",
                "Introduce zero external runtime dependencies.",
            ],
            "acceptance_criteria": [
                "Passing '--meta env=prod' to an Option(type=click.KeyValue()) yields ('env', 'prod').",
                "Passing '--limit max=42' with value_type=int yields ('max', 42).",
                "Using multiple=True with '--meta a=1 --meta b=2' produces (('a', 1), ('b', 2)).",
                "Malformed inputs without separator or with invalid typed values produce a BadParameter UsageError.",
                "Command.to_info_dict() serializes KeyValue metadata cleanly.",
            ],
            "relevant_source_modules": ["click.types", "click"],
            "expected_behavior": (
                "KeyValue.convert() splits on the first occurrence of separator, validates non-empty "
                "keys, converts key and value via convert_type(), preserves existing tuples of length 2, "
                "and integrates with Option, Argument, and envvar parsing."
            ),
            "edge_cases": [
                "Values containing additional separator characters (e.g., 'url=https://a.test?x=1').",
                "Empty value after separator when allow_empty_value=False vs True.",
                "Already-converted 2-tuple passed as default value.",
                "Custom separator such as ':' alongside whitespace handling.",
            ],
            "potential_regression_risks": [
                "Tuple-default handling in Parameter.type_cast_value() accidentally unpacking a 2-tuple incorrectly.",
                "Breaking convert_type() behavior for existing ParamType subclasses.",
            ],
            "testability_assessment": (
                "Directly testable via click.testing.CliRunner and unit tests on KeyValue.convert(), "
                "get_metavar(), and to_info_dict() without network or filesystem side effects."
            ),
            "estimated_implementation_complexity": "medium",
            "novelty_evidence": (
                "Inspected click/types.py: DateTime, IntRange, FloatRange, Choice, Tuple, and UUID "
                "exist, whereas no KeyValue or delimited pair ParamType exists anywhere in src/click/."
            ),
            "user_interaction_surface": "CLI option and argument values formatted as KEY=VALUE tokens.",
            "api_changes_summary": [
                "Add class KeyValue(ParamType) in click.types",
                "Export KeyValue in click.__init__",
            ],
            "internal_architecture_impact": (
                "Localized addition in click/types.py extending ParamType and re-exported in __init__.py."
            ),
        },
        {
            "task_id": "click_cli_schema_export",
            "opportunity_id": "opp_structured_help_and_schema",
            "repository_name": "pallets/click",
            "base_commit": CLICK_BASE_COMMIT,
            "feature_title": "Deterministic Markdown and JSON CLI Schema Formatter on Command",
            "problem_statement": (
                "While Click Commands expose raw Python dictionaries via to_info_dict() and render "
                "terminal text via HelpFormatter, there is no built-in way to export a deterministic, "
                "structured Markdown or JSON CLI reference schema for documentation pipelines or tooling."
            ),
            "background": (
                "click.formatting.HelpFormatter handles terminal line-wrapped output and "
                "click.core.Command.to_info_dict() produces nested dictionaries of parameters and "
                "subcommands, including deprecated flags."
            ),
            "functional_requirements": [
                "Add Command.format_schema(ctx, format='json', indent=2) supporting 'json' and 'markdown' formats.",
                "Add HelpFormatter.write_schema_section() or dedicated Markdown schema helpers in click.formatting.",
                "Include command name, help summary, parameters (names, flags, types, defaults, required, deprecated), and nested subcommands recursively.",
                "Guarantee deterministic ordering and JSON-safe serialization of Sentinel.UNSET and non-JSON default objects.",
                "Raise ValueError on unsupported schema format names.",
            ],
            "non_functional_requirements": [
                "Output must be byte-for-byte deterministic across runs for identical command trees.",
                "Preserve existing Command.format_help() and HelpFormatter plain-text output unchanged.",
            ],
            "acceptance_criteria": [
                "Calling cmd.format_schema(ctx, format='json') returns valid JSON describing the full command hierarchy.",
                "Calling cmd.format_schema(ctx, format='markdown') produces structured Markdown headings and parameter tables.",
                "Hidden parameters/commands respect hidden flags unless explicitly requested or marked consistently.",
                "Sentinel.UNSET and callable defaults serialize cleanly without TypeError.",
            ],
            "relevant_source_modules": ["click.formatting", "click.core"],
            "expected_behavior": (
                "Command.format_schema() builds a normalized schema dictionary from Context/Command metadata, "
                "safely normalizes Python sentinels and callables, and renders either formatted JSON or "
                "structured Markdown documentation."
            ),
            "edge_cases": [
                "Commands containing Sentinel.UNSET defaults or dynamic callable defaults.",
                "Deeply nested Group -> Group -> Command trees and CommandCollection instances.",
                "Unsupported format parameter such as 'yaml' raising ValueError.",
                "Empty command with zero parameters.",
            ],
            "potential_regression_risks": [
                "Mutating dictionaries returned by existing Command.to_info_dict() callers.",
                "Breaking existing HelpFormatter width/indentation defaults during text help rendering.",
            ],
            "testability_assessment": (
                "Fully testable using json.loads(), snapshot/string assertions on Markdown sections, "
                "and Context creation across nested Group hierarchies."
            ),
            "estimated_implementation_complexity": "medium",
            "novelty_evidence": (
                "Inspected click/formatting.py and click/core.py: to_info_dict() and deprecated labels "
                "already exist, but neither format_schema() nor structured Markdown/JSON schema export exists."
            ),
            "user_interaction_surface": "Programmatic Command.format_schema() API and HelpFormatter schema rendering.",
            "api_changes_summary": [
                "Add Command.format_schema(ctx, format='json', ...)",
                "Add schema rendering helper in click.formatting",
            ],
            "internal_architecture_impact": (
                "Extends click/core.py Command introspection and adds deterministic Markdown rendering in click/formatting.py."
            ),
        },
        {
            "task_id": "click_declarative_option_constraints",
            "opportunity_id": "opp_declarative_param_constraints",
            "repository_name": "pallets/click",
            "base_commit": CLICK_BASE_COMMIT,
            "feature_title": "Declarative Mutually Exclusive and Co-Required Option Constraints",
            "problem_statement": (
                "Click options currently have no built-in declarative way to express mutual exclusion "
                "(e.g., '--json' cannot be used with '--csv') or co-dependency ('--port' requires '--host'), "
                "forcing developers to duplicate imperative validation inside command bodies or external libraries."
            ),
            "background": (
                "click.core.Parameter and Option store parameter declarations and parse CLI tokens via "
                "Command.parse_args(), while docs/contrib.md notes constraint groups are missing from core Click."
            ),
            "functional_requirements": [
                "Add optional conflicts_with and requires_params (sequence of parameter names) arguments on Option/Parameter.",
                "Validate constraint rules after all parameters have been parsed and resolved in Command.parse_args() using ParameterSource.",
                "Treat only parameters supplied via COMMANDLINE or ENVIRONMENT (or explicit non-default activation) as active participants in conflict checks unless configured otherwise.",
                "Raise UsageError with clear parameter flag/name diagnostics when conflicting or missing co-required options occur.",
                "Skip constraint enforcement when ctx.resilient_parsing is True (e.g., --help or shell completion).",
            ],
            "non_functional_requirements": [
                "Zero behavioral changes for existing commands that do not specify constraints.",
                "Preserve Option.to_info_dict() compatibility.",
            ],
            "acceptance_criteria": [
                "Passing both '--json' and '--csv' when mutually configured raises UsageError (exit code 2).",
                "Passing '--port 8080' without '--host' raises UsageError naming the required companion option.",
                "Passing '--json --help' succeeds without triggering constraint failure because resilient_parsing is active.",
                "Default values on an unpassed conflicting option do not falsely trigger a conflict.",
            ],
            "relevant_source_modules": ["click.core", "click.exceptions"],
            "expected_behavior": (
                "After Parameter.handle_parse_result() finishes for all parameters, Command evaluates "
                "declared conflicts_with and requires_params rules against ctx.get_parameter_source() "
                "and raises UsageError on violation."
            ),
            "edge_cases": [
                "Default value present on one conflicting option when only the other option is passed on CLI.",
                "Boolean flag options where default=False vs passed --flag=True.",
                "Constraint referencing an unknown parameter name failing explicitly during Command construction or validation.",
                "Interaction with eager options like --version or --help.",
            ],
            "potential_regression_risks": [
                "Breaking resilient_parsing during shell completion or help invocation.",
                "Falsely triggering conflicts due to default parameter values.",
            ],
            "testability_assessment": (
                "Easily testable via CliRunner with combinations of CLI flags, envvars, defaults, and --help."
            ),
            "estimated_implementation_complexity": "medium-high",
            "novelty_evidence": (
                "Inspected click/core.py Option.__init__ and Parameter.__init__: no conflicts_with, "
                "mutually_exclusive, or requires_params arguments exist; docs/contrib.md confirms external Cloup is needed."
            ),
            "user_interaction_surface": "Option decorator/class parameters enforcing CLI flag combination rules.",
            "api_changes_summary": [
                "Extend Parameter/Option with conflicts_with and requires_params",
                "Evaluate parameter constraints in Command.parse_args()",
            ],
            "internal_architecture_impact": (
                "Modifies Parameter/Option state and post-parse validation in click/core.py using UsageError."
            ),
        },
        {
            "task_id": "click_nushell_completion_backend",
            "opportunity_id": "opp_shell_completion_targets",
            "repository_name": "pallets/click",
            "base_commit": CLICK_BASE_COMMIT,
            "feature_title": "Nushell Completion Backend Registered via ShellComplete",
            "problem_statement": (
                "Click currently provides built-in tab completion backends for bash, zsh, fish, and "
                "powershell, leaving Nushell users without native completion script generation or "
                "command-line completion integration."
            ),
            "background": (
                "click.shell_completion defines ShellComplete, CompletionItem, and _available_shells "
                "registry with add_completion_class() and get_completion_class()."
            ),
            "functional_requirements": [
                "Implement NushellComplete(ShellComplete) with name = 'nushell' in click.shell_completion.",
                "Register NushellComplete in _available_shells so get_completion_class('nushell') resolves it.",
                "Generate a valid Nushell completion script from source() that invokes the CLI with complete_var and instruction 'nushell_complete'.",
                "Format CompletionItem entries in format_completion() cleanly for Nushell consumption (including value, help text, and type handling).",
                "Support file/directory completion item types cleanly without breaking existing backends.",
            ],
            "non_functional_requirements": [
                "Follow the exact ShellComplete subclass contract and template style used by FishComplete/PowerShellComplete.",
                "Keep BashComplete, ZshComplete, FishComplete, and PowerShellComplete outputs unchanged.",
            ],
            "acceptance_criteria": [
                "get_completion_class('nushell') returns NushellComplete.",
                "Invoking a CLI with _PROG_COMPLETE=nushell_source outputs a Nushell script referencing the prog_name and complete_var.",
                "Invoking with _PROG_COMPLETE=nushell_complete and COMP_WORDS/COMP_CWORD environment variables emits expected completions.",
                "CompletionItem help strings and special characters are properly escaped/serialized.",
            ],
            "relevant_source_modules": ["click.shell_completion"],
            "expected_behavior": (
                "Setting _<PROG>_COMPLETE=nushell_source produces a Nushell extern/completer script, "
                "and setting _<PROG>_COMPLETE=nushell_complete runs get_completions() and formats "
                "each CompletionItem for Nushell."
            ),
            "edge_cases": [
                "Program names containing hyphens or dots.",
                "Completion items with empty help strings vs help text containing tabs or newlines.",
                "Incomplete partial flags vs subcommand arguments in nested Groups.",
            ],
            "potential_regression_risks": [
                "Breaking _complete_internal dispatching or COMP_WORDS parsing shared across shells.",
                "Accidental changes to _available_shells assumptions in existing tests.",
            ],
            "testability_assessment": (
                "Testable directly via CliRunner with env overrides (_FOO_COMPLETE='nushell_source' / "
                "'nushell_complete') and direct unit tests on NushellComplete."
            ),
            "estimated_implementation_complexity": "medium",
            "novelty_evidence": (
                "Inspected click/shell_completion.py _available_shells: only 'bash', 'zsh', 'fish', and "
                "'powershell' exist; no NushellComplete class or 'nushell' entry is present."
            ),
            "user_interaction_surface": "Shell completion envvar protocol (_PROG_COMPLETE=nushell_source / nushell_complete).",
            "api_changes_summary": [
                "Add NushellComplete(ShellComplete) in click.shell_completion",
                "Register 'nushell' in _available_shells",
            ],
            "internal_architecture_impact": (
                "Self-contained addition to click/shell_completion.py following the existing ShellComplete plugin pattern."
            ),
        },
        {
            "task_id": "click_runner_result_telemetry",
            "opportunity_id": "opp_cli_runner_diagnostics",
            "repository_name": "pallets/click",
            "base_commit": CLICK_BASE_COMMIT,
            "feature_title": "CliRunner Result Execution Timing and Structured Output Helpers",
            "problem_statement": (
                "Tests using CliRunner.invoke() frequently parse JSON from stdout, split output into "
                "trimmed lines, or assert execution duration/structured summaries, yet click.testing.Result "
                "only exposes raw bytes and decoded full strings."
            ),
            "background": (
                "click.testing.Result captures stdout_bytes, stderr_bytes, output_bytes, return_value, "
                "exit_code, exception, and exc_info. Note that CliRunner.isolated_filesystem() is deprecated "
                "in 8.5.0 and stdout/stderr separation is already implemented in 8.2+."
            ),
            "functional_requirements": [
                "Record invocation wall-clock execution duration (duration_seconds: float) in CliRunner.invoke() and store it on Result (defaulting to 0.0 for direct Result construction compatibility).",
                "Add Result.stdout_lines and Result.stderr_lines properties returning splitlines() of decoded stdout/stderr.",
                "Add Result.json() method parsing stdout as JSON (raising ValueError with clear context if stdout is not valid JSON).",
                "Add Result.to_dict() returning a structured summary dictionary (exit_code, duration_seconds, stdout, stderr, has_exception, exception_type).",
                "Do not modify deprecated isolated_filesystem() or alter existing stdout_bytes/stderr_bytes/output_bytes capture semantics.",
            ],
            "non_functional_requirements": [
                "Preserve full backward compatibility for callers instantiating Result(...) with positional/keyword arguments.",
                "Use monotonic clock timing (time.perf_counter) with non-negative float duration.",
            ],
            "acceptance_criteria": [
                "result = runner.invoke(cli) sets result.duration_seconds >= 0.0 as a float.",
                "result.stdout_lines and result.stderr_lines accurately split multiline outputs.",
                "result.json() parses JSON stdout from a CLI command and raises ValueError on non-JSON output.",
                "result.to_dict() returns JSON-serializable invocation diagnostics.",
                "Existing Result(...) instantiation without duration_seconds continues to succeed.",
            ],
            "relevant_source_modules": ["click.testing"],
            "expected_behavior": (
                "CliRunner.invoke() measures execution around command invocation using perf_counter(), "
                "populates Result.duration_seconds, and Result exposes stdout_lines, stderr_lines, "
                "json(), and to_dict()."
            ),
            "edge_cases": [
                "Invoking a command that raises SystemExit or an unhandled exception still records duration_seconds.",
                "Calling Result.json() when stdout is empty or contains invalid JSON.",
                "Direct construction of Result(runner, b'', b'', b'', None, 0, None) without passing duration_seconds.",
                "Output containing CRLF vs LF line endings.",
            ],
            "potential_regression_risks": [
                "Breaking existing tests that instantiate Result directly with 7 or 8 positional arguments.",
                "Altering Result.__repr__ or stream decoding behavior.",
            ],
            "testability_assessment": (
                "Directly testable with CliRunner.invoke() against commands emitting JSON, multiline "
                "stdout/stderr, and raised exceptions."
            ),
            "estimated_implementation_complexity": "low",
            "novelty_evidence": (
                "Inspected click/testing.py lines 231-315: Result currently has no duration_seconds, "
                "stdout_lines, stderr_lines, json(), or to_dict() members."
            ),
            "user_interaction_surface": "Test assertion ergonomics on click.testing.Result objects.",
            "api_changes_summary": [
                "Add Result.duration_seconds attribute (optional default 0.0)",
                "Add Result.stdout_lines, Result.stderr_lines, Result.json(), and Result.to_dict()",
            ],
            "internal_architecture_impact": (
                "Strictly confined to click/testing.py Result and CliRunner.invoke()."
            ),
        },
    ]
}


def get_validated_click_fixture_json() -> str:
    """Return deterministic JSON string of the validated 5-task Click sample fixture."""
    return json.dumps(VALIDATED_CLICK_TASKS_PAYLOAD, indent=2, sort_keys=True)
