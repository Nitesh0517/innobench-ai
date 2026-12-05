# Implementation Plan: `click_cli_schema_export`

- **Feature**: Deterministic Markdown and JSON CLI Schema Formatter on Command
- **Pinned Base Commit**: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- **Scope Valid**: `True`

## Files to Modify
- `src/click/formatting.py`
- `src/click/core.py`

## New Files Required
- None

## Symbols to Introduce
- `click.formatting.render_schema_markdown`
- `click.core._normalize_schema_value`
- `click.core.Command.format_schema`

## Existing Interfaces to Preserve
- `Command.to_info_dict(ctx)`
- `Group.to_info_dict(ctx)`
- `Command.format_help(ctx, formatter)`
- `HelpFormatter public methods`

## Required Imports
- Lazy `import json` inside Command.format_schema() to satisfy test_imports.py

## Backward Compatibility Considerations
- Command.to_info_dict() output dict keys and values remain completely unchanged.
- Non-JSON-serializable defaults (Sentinel.UNSET, callables, Path objects) normalize safely.

## Expected Test Scenarios
- Command.format_schema(ctx, format='json') across nested Group and Command trees.
- Command.format_schema(ctx, format='markdown') table and subcommand section formatting.
- Hidden parameter/command filtering and UNSET/callable default normalization.
- Unsupported format name raising ValueError.

## Related Baseline Regression Tests
- `tests/test_imports.py`
- `tests/test_info_dict.py`
- `tests/test_basic.py`
- `tests/test_context.py`
- `tests/test_defaults.py`
- `tests/test_deprecations.py`
- `tests/test_formatting.py`
- `tests/test_options.py`
- `tests/test_shell_completion.py`
