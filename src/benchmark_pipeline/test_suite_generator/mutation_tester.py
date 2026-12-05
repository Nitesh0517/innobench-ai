"""Module 6: Controlled Mutation Testing Engine."""

from __future__ import annotations

import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path

from benchmark_pipeline.ref_implementer.patch_manager import _create_isolated_clone
from benchmark_pipeline.ref_implementer.patch_manager import _resolve_baseline_python
from benchmark_pipeline.ref_implementer.patch_manager import _run_cmd
from benchmark_pipeline.test_suite_generator.models import MutationCheckResult
from benchmark_pipeline.test_suite_generator.models import TaskMutationReport
from benchmark_pipeline.test_suite_generator.validator import _run_pytest_in_clone


@dataclass(frozen=True)
class MutationSpec:
    """Single controlled code mutation applied to a patched isolated clone."""

    mutation_id: str
    target_file: str
    description: str
    search_block: str
    replace_block: str
    expected_test_failure: str


_MUTATION_CATALOG: dict[str, list[MutationSpec]] = {
    "click_key_value_param_type": [
        MutationSpec(
            mutation_id="mut_kv_return_raw_string",
            target_file="src/click/types.py",
            description="Return raw string instead of converted (key, value) tuple in KeyValue.convert().",
            search_block="        converted_key = self.key_type.convert(raw_key, param, ctx)\n        converted_val = self.value_type.convert(raw_val, param, ctx)\n        return (converted_key, converted_val)",
            replace_block="        converted_key = self.key_type.convert(raw_key, param, ctx)\n        converted_val = self.value_type.convert(raw_val, param, ctx)\n        return value  # mutated",
            expected_test_failure="KeyValue happy-path and typed conversion tests must fail.",
        ),
        MutationSpec(
            mutation_id="mut_kv_allow_empty_key",
            target_file="src/click/types.py",
            description="Remove empty-key validation guard in KeyValue.convert().",
            search_block="""        if not raw_key:
            self.fail(
                _("Key in {value!r} cannot be empty.").format(value=value),
                param=param,
                ctx=ctx,
            )""",
            replace_block="        pass  # mutated: skipped empty key validation",
            expected_test_failure="Invalid-input test with '=no_key' must fail.",
        ),
    ],
    "click_cli_schema_export": [
        MutationSpec(
            mutation_id="mut_schema_skip_hidden_filter",
            target_file="src/click/core.py",
            description="Disable hidden parameter/subcommand filtering when include_hidden=False.",
            search_block="        if not include_hidden:\n            normalized = _filter_hidden_schema(normalized)",
            replace_block="        # mutated: hidden filter disabled",
            expected_test_failure="Hidden filtering test must fail.",
        ),
        MutationSpec(
            mutation_id="mut_schema_ignore_bad_format",
            target_file="src/click/core.py",
            description="Return empty string instead of raising ValueError on unsupported format.",
            search_block="        raise ValueError(f\"Unsupported schema format: {format!r}. Use 'json' or 'markdown'.\")",
            replace_block='        return ""  # mutated',
            expected_test_failure="Invalid format ValueError tests must fail.",
        ),
    ],
    "click_declarative_option_constraints": [
        MutationSpec(
            mutation_id="mut_constraints_disable_validation",
            target_file="src/click/core.py",
            description="Disable _validate_param_constraints() call in Command.parse_args().",
            search_block="        if not ctx.resilient_parsing:\n            self._validate_param_constraints(ctx)",
            replace_block="        # mutated: constraint validation disabled",
            expected_test_failure="Mutually exclusive and co-required tests must fail.",
        ),
        MutationSpec(
            mutation_id="mut_constraints_drop_resilient_guard",
            target_file="src/click/core.py",
            description="Remove ctx.resilient_parsing guard so --help triggers conflict failure.",
            search_block="        if not ctx.resilient_parsing:\n            self._validate_param_constraints(ctx)",
            replace_block="        self._validate_param_constraints(ctx)  # mutated",
            expected_test_failure="Resilient --help parsing test must fail.",
        ),
    ],
    "click_nushell_completion_backend": [
        MutationSpec(
            mutation_id="mut_nushell_unregister_shell",
            target_file="src/click/shell_completion.py",
            description="Remove 'nushell' registration from _available_shells.",
            search_block='    "nushell": NushellComplete,\n',
            replace_block="",
            expected_test_failure="Nushell registration and CLI completion tests must fail.",
        ),
        MutationSpec(
            mutation_id="mut_nushell_break_format_tab",
            target_file="src/click/shell_completion.py",
            description="Break tab-delimited format_completion() output by replacing tabs with spaces.",
            search_block='        return f"{item.type}\\t{item.value}\\t{help_}"',
            replace_block='        return f"{item.type} {item.value} {help_}"  # mutated',
            expected_test_failure="Nushell completion formatting tests must fail.",
        ),
    ],
    "click_runner_result_telemetry": [
        MutationSpec(
            mutation_id="mut_runner_negative_duration",
            target_file="src/click/testing.py",
            description="Set Result.duration_seconds to -1.0 in CliRunner.invoke().",
            search_block="                duration_seconds = max(0.0, time.perf_counter() - started_at)",
            replace_block="                duration_seconds = -1.0  # mutated",
            expected_test_failure="Duration >= 0.0 assertions must fail.",
        ),
        MutationSpec(
            mutation_id="mut_runner_json_swallow_error",
            target_file="src/click/testing.py",
            description="Return None instead of raising ValueError when Result.json() fails to parse.",
            search_block="""        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Failed to decode Result.stdout as JSON (exit_code={self.exit_code}): {exc}"
            ) from exc""",
            replace_block="""        except json.JSONDecodeError:
            return None  # mutated""",
            expected_test_failure="Invalid JSON ValueError tests must fail.",
        ),
    ],
}


def run_mutation_checks(
    baseline_repo: Path,
    pipeline_root: Path,
    task_id: str,
    base_commit: str,
    patch_path: Path,
    test_file_path: Path,
) -> TaskMutationReport:
    """Apply controlled mutations in fresh patched clones and verify feature tests detect them."""
    mutations = _MUTATION_CATALOG.get(task_id, [])
    python_bin = _resolve_baseline_python(pipeline_root)
    results: list[MutationCheckResult] = []

    for mut in mutations:
        with tempfile.TemporaryDirectory(prefix=f"tmut_{task_id}_") as tmp_dir:
            mut_dir = Path(tmp_dir) / "repo"
            _create_isolated_clone(baseline_repo, base_commit, mut_dir)

            apply_res = _run_cmd(["git", "-C", str(mut_dir), "apply", str(patch_path.resolve())])
            if apply_res.returncode != 0:
                raise RuntimeError(
                    f"Patch application failed during mutation {mut.mutation_id}: {apply_res.stderr}"
                )

            shutil.copyfile(test_file_path, mut_dir / "tests" / "test_feature.py")

            target_path = mut_dir / mut.target_file
            original = target_path.read_text(encoding="utf-8").replace("\r\n", "\n")
            if mut.search_block not in original:
                raise ValueError(
                    f"Mutation search block not found for {mut.mutation_id} in {mut.target_file}"
                )
            mutated = original.replace(mut.search_block, mut.replace_block, 1)
            with target_path.open("w", encoding="utf-8", newline="\n") as fh:
                fh.write(mutated)

            outcome = _run_pytest_in_clone(
                mut_dir, python_bin, ["tests/test_feature.py"], mut.mutation_id
            )
            detected = outcome.exit_code != 0 and len(outcome.failed_node_ids) > 0
            results.append(
                MutationCheckResult(
                    mutation_id=mut.mutation_id,
                    target_file=mut.target_file,
                    mutation_description=mut.description,
                    expected_test_failure=mut.expected_test_failure,
                    actual_exit_code=outcome.exit_code,
                    failed_tests_detected=outcome.failed_node_ids,
                    detected=detected,
                )
            )

    detected_count = sum(1 for r in results if r.detected)
    total = len(results)
    rate = round(detected_count / total, 4) if total else 0.0
    return TaskMutationReport(
        task_id=task_id,
        base_commit=base_commit,
        total_mutations=total,
        mutations_detected=detected_count,
        detection_rate=rate,
        all_mutations_detected=(total > 0 and detected_count == total),
        results=results,
    )
