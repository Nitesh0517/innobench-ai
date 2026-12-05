# Feature Implementation Task: KeyValue Structured Parameter Type for Key-Value CLI Pairs

## Repository & Environment
- **Repository**: `pallets/click`
- **Base Commit**: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- **Workspace**: `/app`

## Problem Statement
Users frequently pass structured configuration pairs such as '--meta env=prod' or '--tag count=3' to Click commands. Currently click.types lacks a built-in ParamType for parsing, validating, and typing delimited key-value pairs, forcing CLI authors to write repetitive custom callbacks.

## Background
click.types provides ParamType subclasses including Choice, IntRange, FloatRange, DateTime, and Tuple, plus convert_type() and Parameter.type_cast_value(). None of the existing types parse single-token delimited 'key=value' pairs with independent key/value type conversion.

## Relevant Source Modules
- `click.types`
- `click`

## Functional Requirements
1. Add KeyValue(ParamType) in click.types and export it from click.__init__.
2. Support configurable key_type, value_type, separator (default '='), and allow_empty_value.
3. Convert raw string inputs into a (key, value) tuple using convert_type() for both sides.
4. Raise ParamType.fail() with contextual messages on missing separator, empty key, or inner type conversion failure.
5. Implement to_info_dict() and get_metavar() reflecting configured key/value types and separator.

## Expected Behavior
KeyValue.convert() splits on the first occurrence of separator, validates non-empty keys, converts key and value via convert_type(), preserves existing tuples of length 2, and integrates with Option, Argument, and envvar parsing.

## Public API Expectations
- Add class KeyValue(ParamType) in click.types
- Export KeyValue in click.__init__
- **User Interaction Surface**: CLI option and argument values formatted as KEY=VALUE tokens.

## Acceptance Criteria
- [ ] Passing '--meta env=prod' to an Option(type=click.KeyValue()) yields ('env', 'prod').
- [ ] Passing '--limit max=42' with value_type=int yields ('max', 42).
- [ ] Using multiple=True with '--meta a=1 --meta b=2' produces (('a', 1), ('b', 2)).
- [ ] Malformed inputs without separator or with invalid typed values produce a BadParameter UsageError.
- [ ] Command.to_info_dict() serializes KeyValue metadata cleanly.

## Edge Cases to Handle
- Values containing additional separator characters (e.g., 'url=https://a.test?x=1').
- Empty value after separator when allow_empty_value=False vs True.
- Already-converted 2-tuple passed as default value.
- Custom separator such as ':' alongside whitespace handling.

## Implementation Constraints & Non-Functional Requirements
- Maintain full static type annotations compatible with mypy strict mode and Python >=3.10.
- Introduce zero external runtime dependencies.
- Preserve all existing public APIs, CLI help formatting, and `to_info_dict()` compatibility.
- Do not introduce new third-party runtime dependencies.
- Do not rely on network access or external credentials.
- Ensure existing `pytest` regression tests continue to pass (`pytest -p no:cacheprovider`).
