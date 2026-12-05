# Implementation Plan: `click_nushell_completion_backend`

- **Feature**: Nushell Completion Backend Registered via ShellComplete
- **Pinned Base Commit**: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- **Scope Valid**: `True`

## Files to Modify
- `src/click/shell_completion.py`

## New Files Required
- None

## Symbols to Introduce
- `click.shell_completion._SOURCE_NUSHELL`
- `click.shell_completion.NushellComplete`

## Existing Interfaces to Preserve
- `ShellComplete base class contract`
- `BashComplete, ZshComplete, FishComplete, PowerShellComplete behavior`
- `add_completion_class() and get_completion_class()`

## Required Imports
- Lazy `import json` inside NushellComplete.format_completion() or TSV formatting

## Backward Compatibility Considerations
- Existing shells ('bash', 'zsh', 'fish', 'powershell') retain identical behavior.

## Expected Test Scenarios
- get_completion_class('nushell') resolves to NushellComplete.
- _PROG_COMPLETE=nushell_source generates valid Nushell script referencing complete_var and prog_name.
- _PROG_COMPLETE=nushell_complete outputs completion records with escaped help text.

## Related Baseline Regression Tests
- `tests/test_imports.py`
- `tests/test_info_dict.py`
- `tests/test_basic.py`
- `tests/test_deprecations.py`
- `tests/test_parser.py`
- `tests/test_shell_completion.py`
