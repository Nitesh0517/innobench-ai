# Phase 5 Automated Test Generation Report: `pallets/click`

## 1. Overview

- **Repository**: `pallets/click`
- **Pinned Base Commit**: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- **Tasks Processed**: 5
- **Total Feature Tests Generated (runtime cases)**: 41
- **All Baseline/Reference Validations Passed**: `True`
- **All Controlled Mutations Detected**: `True`
- **Mean Test Quality Score**: `10.0 / 10.0`

## 2. Per-Task Test & Mutation Results

| Task ID | Baseline Feature | Reference Feature | Regression (Base -> Ref) | Mutations Detected | Quality | Status |
| --- | --- | --- | --- | ---: | ---: | --- |
| `click_key_value_param_type` | 0P / 11F (exit=1) | 11P / 0F (exit=0) | 272P -> 272P | 2/2 | 10.00 | **passed** |
| `click_cli_schema_export` | 0P / 7F (exit=1) | 7P / 0F (exit=0) | 1023P -> 1023P | 2/2 | 10.00 | **passed** |
| `click_declarative_option_constraints` | 0P / 7F (exit=1) | 7P / 0F (exit=0) | 1280P -> 1280P | 2/2 | 10.00 | **passed** |
| `click_nushell_completion_backend` | 0P / 8F (exit=1) | 8P / 0F (exit=0) | 241P -> 241P | 2/2 | 10.00 | **passed** |
| `click_runner_result_telemetry` | 0P / 8F (exit=1) | 8P / 0F (exit=0) | 883P -> 883P | 2/2 | 10.00 | **passed** |

## 3. Controlled Mutation Details

### `click_key_value_param_type` (2/2 detected)
- `mut_kv_return_raw_string` (`src/click/types.py`): detected=`True`, exit=`1`, failed_tests=['tests/test_feature.py::test_key_value_happy_path_default_strings', 'tests/test_feature.py::test_key_value_typed_conversion', 'tests/test_feature.py::test_key_value_multiple_option_integration', 'tests/test_feature.py::test_key_value_edge_cases_extra_separator_and_empty_value', 'tests/test_feature.py::test_key_value_envvar_and_toplevel_export_compat']
- `mut_kv_allow_empty_key` (`src/click/types.py`): detected=`True`, exit=`1`, failed_tests=['tests/test_feature.py::test_key_value_invalid_inputs_and_empty_separator_error[=123]']

### `click_cli_schema_export` (2/2 detected)
- `mut_schema_skip_hidden_filter` (`src/click/core.py`): detected=`True`, exit=`1`, failed_tests=['tests/test_feature.py::test_schema_export_hidden_filtering_and_include_hidden']
- `mut_schema_ignore_bad_format` (`src/click/core.py`): detected=`True`, exit=`1`, failed_tests=['tests/test_feature.py::test_schema_export_invalid_format_raises_value_error', 'tests/test_feature.py::test_schema_export_invalid_whitespace_format']

### `click_declarative_option_constraints` (2/2 detected)
- `mut_constraints_disable_validation` (`src/click/core.py`): detected=`True`, exit=`1`, failed_tests=['tests/test_feature.py::test_constraints_mutually_exclusive_raises_usage_error', 'tests/test_feature.py::test_constraints_requires_params_missing_companion', 'tests/test_feature.py::test_constraints_edge_case_envvar_and_unknown_target_error']
- `mut_constraints_drop_resilient_guard` (`src/click/core.py`): detected=`True`, exit=`1`, failed_tests=['tests/test_feature.py::test_constraints_resilient_parsing_help_skips_validation']

### `click_nushell_completion_backend` (2/2 detected)
- `mut_nushell_unregister_shell` (`src/click/shell_completion.py`): detected=`True`, exit=`1`, failed_tests=['tests/test_feature.py::test_nushell_registered_in_available_shells', 'tests/test_feature.py::test_nushell_source_script_generation', 'tests/test_feature.py::test_nushell_complete_subcommands_and_options', 'tests/test_feature.py::test_nushell_boundary_missing_cword_index', 'tests/test_feature.py::test_nushell_invalid_instruction_exits_nonzero', 'tests/test_feature.py::test_nushell_preserves_existing_shells_compat']
- `mut_nushell_break_format_tab` (`src/click/shell_completion.py`): detected=`True`, exit=`1`, failed_tests=['tests/test_feature.py::test_nushell_complete_subcommands_and_options', 'tests/test_feature.py::test_nushell_edge_case_hyphenated_prog_and_multiline_help']

### `click_runner_result_telemetry` (2/2 detected)
- `mut_runner_negative_duration` (`src/click/testing.py`): detected=`True`, exit=`1`, failed_tests=['tests/test_feature.py::test_runner_result_duration_seconds_happy_path', 'tests/test_feature.py::test_runner_result_exception_and_system_exit_telemetry']
- `mut_runner_json_swallow_error` (`src/click/testing.py`): detected=`True`, exit=`1`, failed_tests=['tests/test_feature.py::test_runner_result_json_parsing_happy_and_invalid', 'tests/test_feature.py::test_runner_result_boundary_empty_output']
