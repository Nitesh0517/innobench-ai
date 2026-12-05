# Implementation Plan: `click_runner_result_telemetry`

- **Feature**: CliRunner Result Execution Timing and Structured Output Helpers
- **Pinned Base Commit**: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- **Scope Valid**: `True`

## Files to Modify
- `src/click/testing.py`

## New Files Required
- None

## Symbols to Introduce
- `Result.duration_seconds`
- `Result.stdout_lines`
- `Result.stderr_lines`
- `Result.json`
- `Result.to_dict`

## Existing Interfaces to Preserve
- `Result.__init__ 7-arg and 8-arg call compatibility`
- `Result.stdout, Result.stderr, Result.output, Result.__repr__`
- `CliRunner.invoke() signature and return type`

## Required Imports
- time (stdlib perf_counter) and lazy `import json` inside Result.json()

## Backward Compatibility Considerations
- duration_seconds defaults to 0.0 for callers instantiating Result directly.
- Deprecated CliRunner.isolated_filesystem() is left untouched.

## Expected Test Scenarios
- CliRunner.invoke() populates duration_seconds >= 0.0 even when SystemExit or Exception occurs.
- Result.stdout_lines and Result.stderr_lines split lines consistently.
- Result.json() parses valid JSON stdout and raises ValueError on invalid JSON.
- Result.to_dict() produces JSON-serializable summary dict.

## Related Baseline Regression Tests
- `tests/test_imports.py`
- `tests/test_info_dict.py`
- `tests/test_basic.py`
- `tests/test_options.py`
- `tests/test_stream_lifecycle.py`
- `tests/test_testing.py`
