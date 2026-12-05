# Feature Implementation Task: CliRunner Result Execution Timing and Structured Output Helpers

## Repository & Environment
- **Repository**: `pallets/click`
- **Base Commit**: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- **Workspace**: `/app`

## Problem Statement
Tests using CliRunner.invoke() frequently parse JSON from stdout, split output into trimmed lines, or assert execution duration/structured summaries, yet click.testing.Result only exposes raw bytes and decoded full strings.

## Background
click.testing.Result captures stdout_bytes, stderr_bytes, output_bytes, return_value, exit_code, exception, and exc_info. Note that CliRunner.isolated_filesystem() is deprecated in 8.5.0 and stdout/stderr separation is already implemented in 8.2+.

## Relevant Source Modules
- `click.testing`

## Functional Requirements
1. Record invocation wall-clock execution duration (duration_seconds: float) in CliRunner.invoke() and store it on Result (defaulting to 0.0 for direct Result construction compatibility).
2. Add Result.stdout_lines and Result.stderr_lines properties returning splitlines() of decoded stdout/stderr.
3. Add Result.json() method parsing stdout as JSON (raising ValueError with clear context if stdout is not valid JSON).
4. Add Result.to_dict() returning a structured summary dictionary (exit_code, duration_seconds, stdout, stderr, has_exception, exception_type).
5. Do not modify deprecated isolated_filesystem() or alter existing stdout_bytes/stderr_bytes/output_bytes capture semantics.

## Expected Behavior
CliRunner.invoke() measures execution around command invocation using perf_counter(), populates Result.duration_seconds, and Result exposes stdout_lines, stderr_lines, json(), and to_dict().

## Public API Expectations
- Add Result.duration_seconds attribute (optional default 0.0)
- Add Result.stdout_lines, Result.stderr_lines, Result.json(), and Result.to_dict()
- **User Interaction Surface**: Test assertion ergonomics on click.testing.Result objects.

## Acceptance Criteria
- [ ] result = runner.invoke(cli) sets result.duration_seconds >= 0.0 as a float.
- [ ] result.stdout_lines and result.stderr_lines accurately split multiline outputs.
- [ ] result.json() parses JSON stdout from a CLI command and raises ValueError on non-JSON output.
- [ ] result.to_dict() returns JSON-serializable invocation diagnostics.
- [ ] Existing Result(...) instantiation without duration_seconds continues to succeed.

## Edge Cases to Handle
- Invoking a command that raises SystemExit or an unhandled exception still records duration_seconds.
- Calling Result.json() when stdout is empty or contains invalid JSON.
- Direct construction of Result(runner, b'', b'', b'', None, 0, None) without passing duration_seconds.
- Output containing CRLF vs LF line endings.

## Implementation Constraints & Non-Functional Requirements
- Preserve full backward compatibility for callers instantiating Result(...) with positional/keyword arguments.
- Use monotonic clock timing (time.perf_counter) with non-negative float duration.
- Preserve all existing public APIs, CLI help formatting, and `to_info_dict()` compatibility.
- Do not introduce new third-party runtime dependencies.
- Do not rely on network access or external credentials.
- Ensure existing `pytest` regression tests continue to pass (`pytest -p no:cacheprovider`).
