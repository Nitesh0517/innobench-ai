"""Unit and integration tests for Phase 7 Harbor NOP & Oracle Evaluation Engine."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from benchmark_pipeline.harbor_evaluator.analyzer import analyze_harbor_trial
from benchmark_pipeline.harbor_evaluator.analyzer import classify_failure
from benchmark_pipeline.harbor_evaluator.pipeline import HarborEvaluationPipeline

REPO_ROOT = Path(__file__).resolve().parents[1]
CLICK_BASELINE = REPO_ROOT / "baselines" / "click"
TASKS_JSON = REPO_ROOT / "outputs" / "task_generation" / "generated_tasks.json"
HARBOR_TASKS_DIR = REPO_ROOT / "outputs" / "harbor_tasks"


def test_failure_classifier_distinguishes_all_categories() -> None:
    """Classifier separates expected NOP failures from Docker, patch, dep, and crash errors."""
    cat, _ = classify_failure("nop", 0, 0.0, 0, 7, 0, "")
    assert cat == "expected_nop_feature_failure"

    cat, _ = classify_failure("oracle", 0, 1.0, 7, 0, 0, "")
    assert cat == "none"

    cat, _ = classify_failure("oracle", 0, 0.0, 6, 1, 0, "AssertionError")
    assert cat == "genuine_test_failure"

    cat, _ = classify_failure("oracle", 0, 0.0, 0, 0, 0, "error: patch failed: src/click/core.py:10\ngit apply")
    assert cat == "patch_application_failure"

    cat, _ = classify_failure("oracle", 1, None, 0, 0, 0, "ModuleNotFoundError: No module named 'pytest'")
    assert cat == "missing_dependency"

    cat, _ = classify_failure("nop", 1, None, 0, 0, 0, "cannot connect to the docker daemon")
    assert cat == "docker_failure"

    cat, _ = classify_failure("nop", 1, None, 0, 0, 0, "RewardFileNotFoundError")
    assert cat == "environment_crash"


def test_analyze_harbor_trial_parses_verifier_logs(tmp_path: Path) -> None:
    """analyze_harbor_trial extracts reward.txt and pytest log counts accurately."""
    job_dir = tmp_path / "job" / "trial_01"
    ver_dir = job_dir / "verifier"
    ver_dir.mkdir(parents=True)
    (ver_dir / "reward.txt").write_text("1\n", encoding="utf-8")
    (ver_dir / "feature_pytest.log").write_text(
        "======= 8 passed in 0.42s =======\n", encoding="utf-8"
    )
    (ver_dir / "regression_pytest.log").write_text(
        "======= 241 passed, 2 skipped in 1.15s =======\n", encoding="utf-8"
    )
    (ver_dir / "evaluation_summary.json").write_text(
        json.dumps({"reward": 1, "feature_exit_code": 0, "regression_exit_code": 0}),
        encoding="utf-8",
    )

    res = analyze_harbor_trial(
        task_id="click_nushell_completion_backend",
        agent="oracle",
        command="harbor run ...",
        exit_code=0,
        duration_seconds=3.5,
        job_out_dir=tmp_path / "job",
        log_dir=tmp_path / "logs",
        cli_output="ok",
    )
    assert res.reward == 1.0
    assert res.feature_tests_passed == 8
    assert res.feature_tests_failed == 0
    assert res.regression_tests_passed == 241
    assert res.regression_tests_failed == 0
    assert res.failure_category == "none"


@pytest.mark.skipif(
    not (CLICK_BASELINE.is_dir() and TASKS_JSON.is_file() and HARBOR_TASKS_DIR.is_dir()),
    reason="Phase 1-6 outputs required",
)
def test_harbor_evaluation_pipeline_respects_docker_availability(tmp_path: Path) -> None:
    """Pipeline halts honestly without fabricating results when Docker daemon is unavailable."""
    pipeline = HarborEvaluationPipeline()
    out_dir = tmp_path / "harbor_validation"
    all_passed, summary, written = pipeline.run(
        repo_path=CLICK_BASELINE,
        tasks_json_path=TASKS_JSON,
        harbor_tasks_dir=HARBOR_TASKS_DIR,
        output_dir=out_dir,
    )

    assert summary.total_tasks == 5
    assert summary.harbor_version == "0.25.0"
    for key in (
        "harbor_environment_report",
        "task_validation_results",
        "reward_summary",
        "harbor_validation_report",
    ):
        assert written[key].is_file()

    if not summary.docker_daemon_available:
        assert all_passed is False
        assert summary.executed_tasks == 0
        assert summary.all_validations_passed is False
        assert summary.blocker_reason is not None
        assert all(t.execution_status == "blocked_docker_unavailable" for t in summary.tasks)
        assert all(t.nop_reward is None and t.oracle_reward is None for t in summary.tasks)
    else:
        assert all_passed is True
        assert summary.executed_tasks == 5
        assert summary.nop_expected_zero_count == 5
        assert summary.oracle_expected_one_count == 5
