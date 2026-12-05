"""Modules 5 & 6: Reward Analyzer and Failure Taxonomy Diagnostics."""

from __future__ import annotations

import json
import re
from pathlib import Path

from benchmark_pipeline.harbor_evaluator.models import FailureCategory
from benchmark_pipeline.harbor_evaluator.models import HarborTrialResult


def _parse_pytest_counts_from_log(log_path: Path) -> tuple[int, int]:
    """Parse (passed, failed) counts from a pytest output log file."""
    if not log_path.is_file():
        return 0, 0
    text = log_path.read_text(encoding="utf-8", errors="replace")
    summary = ""
    for line in reversed(text.splitlines()):
        stripped = line.strip()
        if stripped.startswith("=") and ("passed" in stripped or "failed" in stripped or "error" in stripped):
            summary = stripped
            break
    if not summary:
        return 0, 0

    p_match = re.search(r"(\d+)\s+passed", summary)
    f_match = re.search(r"(\d+)\s+failed", summary)
    e_match = re.search(r"(\d+)\s+error", summary)
    passed = int(p_match.group(1)) if p_match else 0
    failed = (int(f_match.group(1)) if f_match else 0) + (int(e_match.group(1)) if e_match else 0)
    return passed, failed


def find_trial_verifier_dirs(job_out_dir: Path) -> tuple[Path | None, Path | None]:
    """Locate Harbor's verifier/ and agent/ directories inside a job output directory."""
    if not job_out_dir.is_dir():
        return None, None
    verifier_dirs = sorted(job_out_dir.rglob("verifier"))
    agent_dirs = sorted(job_out_dir.rglob("agent"))
    v_dir = next((p for p in verifier_dirs if p.is_dir()), None)
    a_dir = next((p for p in agent_dirs if p.is_dir()), None)
    return v_dir, a_dir


def classify_failure(
    agent: str,
    cli_exit_code: int,
    reward: float | None,
    feature_passed: int,
    feature_failed: int,
    regression_failed: int,
    combined_logs: str,
) -> tuple[FailureCategory, str]:
    """Distinguish genuine test failures from Docker, env, dependency, or patch failures."""
    lower = combined_logs.lower()

    if "dockerdesktoplinuxengine" in lower or "cannot connect to the docker daemon" in lower:
        return "docker_failure", "Docker daemon connection failed during Harbor execution."

    if "git apply" in lower and ("patch failed" in lower or "error:" in lower or "hunk failed" in lower):
        return "patch_application_failure", "Oracle reference.patch failed to apply inside /app."

    if "modulenotfounderror" in lower or "no module named" in lower:
        return "missing_dependency", "Python dependency missing inside container environment."

    if cli_exit_code != 0 or reward is None or "rewardfilenotfounderror" in lower or "rewardfileemptyerror" in lower:
        return "environment_crash", f"Harbor trial exited abnormally (exit={cli_exit_code}, reward={reward})."

    if agent == "nop":
        if reward == 0.0 and feature_failed > 0 and regression_failed == 0:
            return (
                "expected_nop_feature_failure",
                f"Expected NOP behavior: {feature_failed} feature test(s) failed, 0 regression failures, reward=0.0.",
            )
        if reward != 0.0:
            return (
                "genuine_test_failure",
                f"Unexpected NOP reward {reward} != 0.0 (feature_passed={feature_passed}, feature_failed={feature_failed}).",
            )
        if regression_failed > 0:
            return (
                "genuine_test_failure",
                f"Baseline regression suite failed under NOP ({regression_failed} failed).",
            )
        return "expected_nop_feature_failure", "NOP produced reward 0.0."

    # Oracle agent
    if reward == 1.0 and feature_failed == 0 and regression_failed == 0:
        return "none", f"Oracle passed: {feature_passed} feature tests passed, 0 regression failures, reward=1.0."

    return (
        "genuine_test_failure",
        f"Oracle failed (reward={reward}, feature_failed={feature_failed}, regression_failed={regression_failed}).",
    )


def analyze_harbor_trial(
    task_id: str,
    agent: str,
    command: str,
    exit_code: int,
    duration_seconds: float,
    job_out_dir: Path,
    log_dir: Path,
    cli_output: str,
) -> HarborTrialResult:
    """Analyze Harbor 0.25.0 trial outputs and build structured HarborTrialResult."""
    verifier_dir, agent_dir = find_trial_verifier_dirs(job_out_dir)

    reward: float | None = None
    feat_p, feat_f = 0, 0
    reg_p, reg_f = 0, 0
    extra_logs: list[str] = [cli_output]
    errors: list[str] = []

    if verifier_dir is not None:
        reward_txt = verifier_dir / "reward.txt"
        if reward_txt.is_file():
            try:
                reward = float(reward_txt.read_text(encoding="utf-8").strip())
            except ValueError as exc:
                errors.append(f"Invalid reward.txt content: {exc}")

        feat_log = verifier_dir / "feature_pytest.log"
        reg_log = verifier_dir / "regression_pytest.log"
        feat_p, feat_f = _parse_pytest_counts_from_log(feat_log)
        reg_p, reg_f = _parse_pytest_counts_from_log(reg_log)
        for lp in (feat_log, reg_log):
            if lp.is_file():
                extra_logs.append(lp.read_text(encoding="utf-8", errors="replace"))

        summary_json = verifier_dir / "evaluation_summary.json"
        if summary_json.is_file():
            try:
                _ = json.loads(summary_json.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                errors.append(f"Invalid evaluation_summary.json: {exc}")
    else:
        errors.append("Harbor verifier output directory not found.")

    if agent_dir is not None:
        oracle_log = agent_dir / "oracle.txt"
        if oracle_log.is_file():
            extra_logs.append(oracle_log.read_text(encoding="utf-8", errors="replace"))

    category, diag = classify_failure(
        agent=agent,
        cli_exit_code=exit_code,
        reward=reward,
        feature_passed=feat_p,
        feature_failed=feat_f,
        regression_failed=reg_f,
        combined_logs="\n".join(extra_logs),
    )

    if exit_code != 0:
        errors.append(f"Harbor CLI exited with code {exit_code}")

    return HarborTrialResult(
        task_id=task_id,
        agent=agent,  # type: ignore[arg-type]
        command=command,
        exit_code=exit_code,
        duration_seconds=duration_seconds,
        reward=reward,
        feature_tests_passed=feat_p,
        feature_tests_failed=feat_f,
        regression_tests_passed=reg_p,
        regression_tests_failed=reg_f,
        container_status="completed" if exit_code == 0 else "failed",
        failure_category=category,
        execution_errors=errors,
        log_dir=log_dir.as_posix(),
        diagnostics=diag,
    )
