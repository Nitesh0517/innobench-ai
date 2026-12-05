"""Unit and integration tests for Phase 6 Harbor 0.25.x Packaging Engine."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

import pytest

from benchmark_pipeline.harbor_packager.instruction_generator import check_instruction_leak_free
from benchmark_pipeline.harbor_packager.pipeline import HarborPackagingPipeline

REPO_ROOT = Path(__file__).resolve().parents[1]
CLICK_BASELINE = REPO_ROOT / "baselines" / "click"
TASKS_JSON = REPO_ROOT / "outputs" / "task_generation" / "generated_tasks.json"
REFS_DIR = REPO_ROOT / "outputs" / "reference_implementations"
TESTS_DIR = REPO_ROOT / "outputs" / "generated_tests"
EXPECTED_COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"


def test_instruction_leak_detector() -> None:
    """Leak detector rejects diff headers or verbatim solution implementation lines."""
    patch = "diff --git a/src/click/types.py b/src/click/types.py\n+    def convert(self, value, param, ctx):\n+        converted_key = self.key_type.convert(raw_key, param, ctx)\n"
    clean_instr = "# Feature Task\nImplement KeyValue(ParamType) in click.types.\n"
    assert check_instruction_leak_free(clean_instr, patch) is True

    leaked_diff = clean_instr + "\ndiff --git a/src/click/types.py b/src/click/types.py\n"
    assert check_instruction_leak_free(leaked_diff, patch) is False

    leaked_line = clean_instr + "\nconverted_key = self.key_type.convert(raw_key, param, ctx)\n"
    assert check_instruction_leak_free(leaked_line, patch) is False


@pytest.mark.skipif(
    not (CLICK_BASELINE.is_dir() and TASKS_JSON.is_file() and REFS_DIR.is_dir() and TESTS_DIR.is_dir()),
    reason="Phase 1-5 outputs required",
)
def test_harbor_packaging_and_lint_validation(tmp_path: Path) -> None:
    """Packages all 5 tasks into Harbor 0.25.x directories and verifies schema, lint, and patches."""
    pipeline = HarborPackagingPipeline()
    out_dir = tmp_path / "harbor_tasks"

    report, written = pipeline.run(
        repo_path=CLICK_BASELINE,
        tasks_json_path=TASKS_JSON,
        refs_dir=REFS_DIR,
        tests_dir=TESTS_DIR,
        output_dir=out_dir,
    )

    assert report.base_commit == EXPECTED_COMMIT
    assert report.total_packages == 5
    assert report.structural_and_harbor_valid_count == 5
    assert report.baseline_git_clean is True
    assert report.environment.harbor_cli_available is True
    assert report.environment.harbor_version_matches_0_25 is True

    for pkg in report.packages:
        assert pkg.required_files_present is True
        assert pkg.toml_parsed is True
        assert pkg.harbor_schema_valid is True
        assert pkg.harbor_lint_passed is True, f"{pkg.task_id} lint findings: {pkg.harbor_lint_findings}"
        assert pkg.base_commit_verified is True
        assert pkg.instruction_leak_free is True
        assert pkg.solution_patch_valid is True
        assert pkg.solution_patch_applies_cleanly is True
        assert pkg.test_files_valid is True
        assert pkg.package_ready_for_harbor_execution is True

        if not report.environment.docker_daemon_available:
            assert pkg.docker_build_status == "skipped_docker_unavailable"

        # Verify task.toml exact Harbor 0.25.0 fields
        toml_data = tomllib.loads((Path(pkg.task_dir) / "task.toml").read_text(encoding="utf-8"))
        assert toml_data["schema_version"] == "1.4"
        assert toml_data["metadata"]["base_commit"] == EXPECTED_COMMIT
        assert toml_data["verifier"]["environment_mode"] == "separate"
        assert toml_data["artifacts"] == ["/app/src"]

    parsed_json = json.loads(written["harbor_package_validation"].read_text(encoding="utf-8"))
    assert parsed_json["structural_and_harbor_valid_count"] == 5
    assert written["harbor_packaging_report"].is_file()
