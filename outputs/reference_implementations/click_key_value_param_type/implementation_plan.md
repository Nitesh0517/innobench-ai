# Implementation Plan: `click_key_value_param_type`

- **Feature**: KeyValue Structured Parameter Type for Key-Value CLI Pairs
- **Pinned Base Commit**: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- **Scope Valid**: `True`

## Files to Modify
- `src/click/types.py`
- `src/click/__init__.py`

## New Files Required
- None

## Symbols to Introduce
- `click.types.KeyValue`
- `click.KeyValue`

## Existing Interfaces to Preserve
- `ParamType.convert(value, param, ctx)`
- `ParamType.get_metavar(param, ctx)`
- `ParamType.to_info_dict()`
- `Parameter.type_cast_value(ctx, value)`

## Required Imports
- Already available in click/types.py (typing as t, convert_type, ParamType)

## Backward Compatibility Considerations
- Existing tuple defaults of length 2 are returned after converting key and value elements.
- Existing ParamType subclasses and convert_type() signatures remain untouched.

## Expected Test Scenarios
- Default string=string parsing ('env=prod' -> ('env', 'prod')).
- Typed key_type/value_type conversion (e.g., value_type=int).
- multiple=True option aggregation and custom separator (':').
- Empty key, missing separator, and invalid typed value BadParameter errors.

## Related Baseline Regression Tests
- `tests/test_imports.py`
- `tests/test_info_dict.py`
- `tests/test_basic.py`
- `tests/test_info_dict.py`
- `tests/test_shell_completion.py`
- `tests/test_types/__init__.py`
- `tests/test_types/test_Choice.py`
- `tests/test_types/test_File.py`
- `tests/test_types/test_FloatRange.py`
- `tests/test_types/test_FuncParamType.py`
- `tests/test_types/test_IntRange.py`
- `tests/test_types/test_ParamType.py`
- `tests/test_types/test_Path.py`
- `tests/test_types/test_convert_type.py`
