# Feature Implementation Task: Declarative Mutually Exclusive and Co-Required Option Constraints

## Repository & Environment
- **Repository**: `pallets/click`
- **Base Commit**: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- **Workspace**: `/app`

## Problem Statement
Click options currently have no built-in declarative way to express mutual exclusion (e.g., '--json' cannot be used with '--csv') or co-dependency ('--port' requires '--host'), forcing developers to duplicate imperative validation inside command bodies or external libraries.

## Background
click.core.Parameter and Option store parameter declarations and parse CLI tokens via Command.parse_args(), while docs/contrib.md notes constraint groups are missing from core Click.

## Relevant Source Modules
- `click.core`
- `click.exceptions`

## Functional Requirements
1. Add optional conflicts_with and requires_params (sequence of parameter names) arguments on Option/Parameter.
2. Validate constraint rules after all parameters have been parsed and resolved in Command.parse_args() using ParameterSource.
3. Treat only parameters supplied via COMMANDLINE or ENVIRONMENT (or explicit non-default activation) as active participants in conflict checks unless configured otherwise.
4. Raise UsageError with clear parameter flag/name diagnostics when conflicting or missing co-required options occur.
5. Skip constraint enforcement when ctx.resilient_parsing is True (e.g., --help or shell completion).

## Expected Behavior
After Parameter.handle_parse_result() finishes for all parameters, Command evaluates declared conflicts_with and requires_params rules against ctx.get_parameter_source() and raises UsageError on violation.

## Public API Expectations
- Extend Parameter/Option with conflicts_with and requires_params
- Evaluate parameter constraints in Command.parse_args()
- **User Interaction Surface**: Option decorator/class parameters enforcing CLI flag combination rules.

## Acceptance Criteria
- [ ] Passing both '--json' and '--csv' when mutually configured raises UsageError (exit code 2).
- [ ] Passing '--port 8080' without '--host' raises UsageError naming the required companion option.
- [ ] Passing '--json --help' succeeds without triggering constraint failure because resilient_parsing is active.
- [ ] Default values on an unpassed conflicting option do not falsely trigger a conflict.

## Edge Cases to Handle
- Default value present on one conflicting option when only the other option is passed on CLI.
- Boolean flag options where default=False vs passed --flag=True.
- Constraint referencing an unknown parameter name failing explicitly during Command construction or validation.
- Interaction with eager options like --version or --help.

## Implementation Constraints & Non-Functional Requirements
- Zero behavioral changes for existing commands that do not specify constraints.
- Preserve Option.to_info_dict() compatibility.
- Preserve all existing public APIs, CLI help formatting, and `to_info_dict()` compatibility.
- Do not introduce new third-party runtime dependencies.
- Do not rely on network access or external credentials.
- Ensure existing `pytest` regression tests continue to pass (`pytest -p no:cacheprovider`).
