# Feature Implementation Task: Deterministic Markdown and JSON CLI Schema Formatter on Command

## Repository & Environment
- **Repository**: `pallets/click`
- **Base Commit**: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- **Workspace**: `/app`

## Problem Statement
While Click Commands expose raw Python dictionaries via to_info_dict() and render terminal text via HelpFormatter, there is no built-in way to export a deterministic, structured Markdown or JSON CLI reference schema for documentation pipelines or tooling.

## Background
click.formatting.HelpFormatter handles terminal line-wrapped output and click.core.Command.to_info_dict() produces nested dictionaries of parameters and subcommands, including deprecated flags.

## Relevant Source Modules
- `click.formatting`
- `click.core`

## Functional Requirements
1. Add Command.format_schema(ctx, format='json', indent=2) supporting 'json' and 'markdown' formats.
2. Add HelpFormatter.write_schema_section() or dedicated Markdown schema helpers in click.formatting.
3. Include command name, help summary, parameters (names, flags, types, defaults, required, deprecated), and nested subcommands recursively.
4. Guarantee deterministic ordering and JSON-safe serialization of Sentinel.UNSET and non-JSON default objects.
5. Raise ValueError on unsupported schema format names.

## Expected Behavior
Command.format_schema() builds a normalized schema dictionary from Context/Command metadata, safely normalizes Python sentinels and callables, and renders either formatted JSON or structured Markdown documentation.

## Public API Expectations
- Add Command.format_schema(ctx, format='json', ...)
- Add schema rendering helper in click.formatting
- **User Interaction Surface**: Programmatic Command.format_schema() API and HelpFormatter schema rendering.

## Acceptance Criteria
- [ ] Calling cmd.format_schema(ctx, format='json') returns valid JSON describing the full command hierarchy.
- [ ] Calling cmd.format_schema(ctx, format='markdown') produces structured Markdown headings and parameter tables.
- [ ] Hidden parameters/commands respect hidden flags unless explicitly requested or marked consistently.
- [ ] Sentinel.UNSET and callable defaults serialize cleanly without TypeError.

## Edge Cases to Handle
- Commands containing Sentinel.UNSET defaults or dynamic callable defaults.
- Deeply nested Group -> Group -> Command trees and CommandCollection instances.
- Unsupported format parameter such as 'yaml' raising ValueError.
- Empty command with zero parameters.

## Implementation Constraints & Non-Functional Requirements
- Output must be byte-for-byte deterministic across runs for identical command trees.
- Preserve existing Command.format_help() and HelpFormatter plain-text output unchanged.
- Preserve all existing public APIs, CLI help formatting, and `to_info_dict()` compatibility.
- Do not introduce new third-party runtime dependencies.
- Do not rely on network access or external credentials.
- Ensure existing `pytest` regression tests continue to pass (`pytest -p no:cacheprovider`).
