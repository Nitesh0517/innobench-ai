"""Evaluation, KPI, and Execution Log aggregation service."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from dashboard.services.data_loader import ArtifactLoadResult
from dashboard.services.data_loader import BenchmarkSnapshot
from dashboard.services.data_loader import load_text_artifact


def compute_pipeline_kpis(snapshot: BenchmarkSnapshot) -> dict[str, Any]:
    """Derive executive KPIs directly from loaded Phase 1-7 JSON artifacts."""
    arts = snapshot.artifacts

    analysis = arts["analysis_report"].data if arts["analysis_report"].is_ok else None
    tasks_bundle = arts["generated_tasks"].data if arts["generated_tasks"].is_ok else None
    test_quality = arts["test_quality_report"].data if arts["test_quality_report"].is_ok else None
    pkg_val = arts["harbor_package_validation"].data if arts["harbor_package_validation"].is_ok else None
    reward_sum = arts["reward_summary"].data if arts["reward_summary"].is_ok else None
    docker_build = arts["docker_build_report"].data if arts["docker_build_report"].is_ok else None
    baseline = arts["baseline_report"].data if arts["baseline_report"].is_ok else None

    stats = (analysis or {}).get("summary_statistics", {})
    repos_analyzed = 1 if analysis else 0

    refs_passed = sum(
        1
        for refs in snapshot.per_task_refs.values()
        if refs["validation_report"].is_ok
        and refs["validation_report"].data.get("validation_status") == "passed"
    )
    refs_total = len(snapshot.per_task_refs)

    total_mutations = 0
    detected_mutations = 0
    for tst in snapshot.per_task_tests.values():
        mut = tst["mutation_report"]
        if mut.is_ok:
            total_mutations += int(mut.data.get("total_mutations", 0))
            detected_mutations += int(mut.data.get("mutations_detected", 0))

    docker_passed = (
        int(docker_build.get("passed_builds", 0))
        if docker_build
        else (int(pkg_val.get("docker_builds_passed_count", 0)) if pkg_val else None)
    )
    docker_total = (
        int(docker_build.get("total_builds", 0))
        if docker_build
        else (int(pkg_val.get("total_packages", 0)) if pkg_val else None)
    )

    return {
        "repositories_analyzed": repos_analyzed,
        "repository_name": (analysis or {}).get("repository_name", "Unavailable"),
        "base_commit": ((analysis or {}).get("base_commit") or {}).get("commit_hash", "Unavailable"),
        "files_scanned": stats.get("total_files_scanned"),
        "source_lines": stats.get("total_source_lines"),
        "features_extracted": stats.get("feature_categories_count"),
        "candidate_opportunities": stats.get("feature_opportunities_count"),
        "generated_tasks": (tasks_bundle or {}).get("task_count"),
        "reference_implementations_passed": refs_passed if refs_total else None,
        "reference_implementations_total": refs_total or None,
        "generated_feature_tests": (test_quality or {}).get("total_generated_tests"),
        "mutations_detected": detected_mutations if total_mutations else None,
        "mutations_total": total_mutations or None,
        "mutation_detection_rate": (
            round((detected_mutations / total_mutations) * 100.0, 1)
            if total_mutations
            else None
        ),
        "harbor_packages_ready": (pkg_val or {}).get("structural_and_harbor_valid_count"),
        "harbor_packages_total": (pkg_val or {}).get("total_packages"),
        "docker_builds_passed": docker_passed,
        "docker_builds_total": docker_total,
        "nop_passed": (reward_sum or {}).get("nop_expected_zero_count"),
        "oracle_passed": (reward_sum or {}).get("oracle_expected_one_count"),
        "eval_total": (reward_sum or {}).get("total_tasks"),
        "baseline_tests_passed": ((baseline or {}).get("baseline_tests") or {}).get("passed"),
    }


def compute_phase_statuses(snapshot: BenchmarkSnapshot) -> list[dict[str, str]]:
    """Compute authentic status for each of the 8 project phases from artifacts."""
    arts = snapshot.artifacts
    kpis = compute_pipeline_kpis(snapshot)

    def _status(ok_cond: bool, partial_cond: bool = False) -> str:
        if ok_cond:
            return "passed"
        if partial_cond:
            return "warning"
        return "unavailable"

    baseline_ok = arts["baseline_report"].is_ok and (
        arts["baseline_report"].data.get("baseline_tests", {}).get("exit_code") == 0
    )
    analysis_ok = arts["analysis_report"].is_ok and arts["repository_manifest"].is_ok
    task_gen_ok = (
        arts["generated_tasks"].is_ok
        and arts["task_quality_report"].is_ok
        and (arts["generated_tasks"].data.get("task_count", 0) == 5)
    )
    refs_ok = (
        bool(kpis["reference_implementations_total"])
        and kpis["reference_implementations_passed"] == kpis["reference_implementations_total"]
    )
    tests_ok = arts["test_quality_report"].is_ok and bool(
        arts["test_quality_report"].data.get("all_validations_passed")
        and arts["test_quality_report"].data.get("all_mutations_detected")
    )
    pkg_ok = arts["harbor_package_validation"].is_ok and (
        arts["harbor_package_validation"].data.get("structural_and_harbor_valid_count") == 5
    )
    eval_ok = arts["reward_summary"].is_ok and bool(
        arts["reward_summary"].data.get("all_validations_passed")
    )
    eval_partial = arts["reward_summary"].is_ok and not eval_ok

    return [
        {
            "phase": "Phase 1",
            "title": "Baseline & Tests",
            "status": _status(baseline_ok, arts["baseline_report"].is_ok),
            "summary": (
                f"{kpis['baseline_tests_passed']} passed"
                if baseline_ok
                else "Missing or incomplete"
            ),
        },
        {
            "phase": "Phase 2",
            "title": "Repository Intelligence",
            "status": _status(analysis_ok),
            "summary": (
                f"{kpis['files_scanned']} files, {kpis['features_extracted']} features"
                if analysis_ok
                else "Unavailable"
            ),
        },
        {
            "phase": "Phase 3",
            "title": "AI Task Generation",
            "status": _status(task_gen_ok, arts["generated_tasks"].is_ok),
            "summary": (
                f"{kpis['generated_tasks']} tasks generated"
                if arts["generated_tasks"].is_ok
                else "Unavailable"
            ),
        },
        {
            "phase": "Phase 4",
            "title": "Reference Patches",
            "status": _status(refs_ok, bool(kpis["reference_implementations_total"])),
            "summary": (
                f"{kpis['reference_implementations_passed']}/{kpis['reference_implementations_total']} validated"
                if kpis["reference_implementations_total"]
                else "Unavailable"
            ),
        },
        {
            "phase": "Phase 5",
            "title": "Test Generation",
            "status": _status(tests_ok, arts["test_quality_report"].is_ok),
            "summary": (
                f"{kpis['generated_feature_tests']} tests, {kpis['mutations_detected']}/{kpis['mutations_total']} muts"
                if arts["test_quality_report"].is_ok
                else "Unavailable"
            ),
        },
        {
            "phase": "Phase 6",
            "title": "Harbor Packaging",
            "status": _status(pkg_ok, arts["harbor_package_validation"].is_ok),
            "summary": (
                f"{kpis['harbor_packages_ready']}/{kpis['harbor_packages_total']} packages ready"
                if arts["harbor_package_validation"].is_ok
                else "Unavailable"
            ),
        },
        {
            "phase": "Phase 7",
            "title": "NOP & Oracle Eval",
            "status": _status(eval_ok, eval_partial),
            "summary": (
                f"NOP {kpis['nop_passed']}/{kpis['eval_total']} | Oracle {kpis['oracle_passed']}/{kpis['eval_total']}"
                if arts["reward_summary"].is_ok
                else "Unavailable"
            ),
        },
        {
            "phase": "Phase 8",
            "title": "InnoBench Dashboard",
            "status": "passed",
            "summary": "Live Streamlit UI",
        },
    ]


def build_evaluation_dataframe(snapshot: BenchmarkSnapshot) -> pd.DataFrame:
    """Build per-task NOP vs Oracle DataFrame directly from Phase 7 outputs."""
    val_res = snapshot.artifacts["task_validation_results"]
    tasks_res = snapshot.artifacts["generated_tasks"]
    if not val_res.is_ok:
        return pd.DataFrame()

    titles = {}
    if tasks_res.is_ok:
        for t in tasks_res.data.get("tasks", []):
            titles[t["task_id"]] = t.get("feature_title", t["task_id"])

    rows: list[dict[str, Any]] = []
    for item in val_res.data.get("tasks", []):
        tid = item["task_id"]
        nop = item.get("nop_result", {})
        ora = item.get("oracle_result", {})
        db = item.get("docker_build", {})
        rows.append(
            {
                "task_id": tid,
                "task_title": titles.get(tid, tid),
                "docker_status": db.get("status", "unknown"),
                "docker_build_sec": db.get("duration_seconds", 0.0),
                "nop_reward": nop.get("reward"),
                "nop_feature_passed": nop.get("feature_tests_passed", 0),
                "nop_feature_failed": nop.get("feature_tests_failed", 0),
                "nop_regression_passed": nop.get("regression_tests_passed", 0),
                "nop_regression_failed": nop.get("regression_tests_failed", 0),
                "nop_duration_sec": nop.get("duration_seconds", 0.0),
                "nop_category": nop.get("failure_category", "unknown"),
                "nop_passed_spec": bool(item.get("nop_passed_spec", False)),
                "oracle_reward": ora.get("reward"),
                "oracle_feature_passed": ora.get("feature_tests_passed", 0),
                "oracle_feature_failed": ora.get("feature_tests_failed", 0),
                "oracle_regression_passed": ora.get("regression_tests_passed", 0),
                "oracle_regression_failed": ora.get("regression_tests_failed", 0),
                "oracle_duration_sec": ora.get("duration_seconds", 0.0),
                "oracle_category": ora.get("failure_category", "unknown"),
                "oracle_passed_spec": bool(item.get("oracle_passed_spec", False)),
                "overall_passed": bool(item.get("overall_passed", False)),
            }
        )
    return pd.DataFrame(rows)


def load_stage_logs(
    snapshot: BenchmarkSnapshot,
    task_id: str,
    stage: str,
) -> dict[str, ArtifactLoadResult]:
    """Load real execution logs (Docker build, Harbor CLI, verifier pytest) for task & stage."""
    val_dir = snapshot.paths.harbor_validation_dir
    logs_task_dir = val_dir / "logs" / task_id
    loaded: dict[str, ArtifactLoadResult] = {}

    if stage == "docker_build":
        loaded["docker_build.log"] = load_text_artifact(
            logs_task_dir / "docker_build.log", "docker_build.log"
        )
        return loaded

    agent = "nop" if stage == "nop" else "oracle"
    loaded["harbor_cli.log"] = load_text_artifact(
        logs_task_dir / agent / "harbor_cli.log", f"{agent}/harbor_cli.log"
    )

    job_dir = val_dir / "harbor_jobs" / task_id / agent
    if job_dir.is_dir():
        for verifier_dir in sorted(job_dir.rglob("verifier")):
            if verifier_dir.is_dir():
                for fname in ("feature_pytest.log", "regression_pytest.log", "reward.txt", "evaluation_summary.json"):
                    fpath = verifier_dir / fname
                    if fpath.is_file():
                        loaded[f"verifier/{fname}"] = load_text_artifact(fpath, f"verifier/{fname}")
                break
        if agent == "oracle":
            for agent_dir in sorted(job_dir.rglob("agent")):
                oracle_txt = agent_dir / "oracle.txt"
                if oracle_txt.is_file():
                    loaded["agent/oracle.txt"] = load_text_artifact(oracle_txt, "agent/oracle.txt")
                break
    return loaded
