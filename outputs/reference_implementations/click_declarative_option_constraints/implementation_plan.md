# Implementation Plan: `click_declarative_option_constraints`

- **Feature**: Declarative Mutually Exclusive and Co-Required Option Constraints
- **Pinned Base Commit**: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- **Scope Valid**: `True`

## Files to Modify
- `src/click/core.py`

## New Files Required
- None

## Symbols to Introduce
- `Parameter.conflicts_with`
- `Parameter.requires_params`
- `Command._validate_param_constraints`

## Existing Interfaces to Preserve
- `Parameter.__init__ positional and keyword defaults`
- `Option.__init__ forwarding **attrs to super().__init__`
- `Parameter.to_info_dict() and Option.to_info_dict() exact keys`
- `Command.parse_args() resilient_parsing behavior`

## Required Imports
- No new imports required in click/core.py

## Backward Compatibility Considerations
- Commands without conflicts_with/requires_params incur zero behavior change.
- ParameterSource checks ensure unpassed defaults do not falsely trigger conflicts.
- to_info_dict() keys remain unchanged so tests/test_info_dict.py continues to pass.

## Expected Test Scenarios
- Mutually exclusive flags passed together raise UsageError (exit_code=2).
- Co-required option passed without companion option raises UsageError.
- Passing conflicting flag with default=False on peer does not false-positive.
- Passing '--json --help' succeeds cleanly when resilient_parsing=True.

## Related Baseline Regression Tests
- `tests/test_imports.py`
- `tests/test_info_dict.py`
- `tests/test_basic.py`
- `tests/test_context.py`
- `tests/test_defaults.py`
- `tests/test_deprecations.py`
- `tests/test_exceptions/__init__.py`
- `tests/test_exceptions/test_FileError.py`
- `tests/test_options.py`
- `tests/test_shell_completion.py`
- `tests/test_termui.py`
- `tests/test_testing.py`
