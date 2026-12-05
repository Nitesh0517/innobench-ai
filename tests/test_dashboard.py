"""Automated unit, resilience, security, and UI smoke tests for InnoBench AI Dashboard."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dashboard.components.sidebar import PAGE_NAMES
from dashboard.services.data_loader import load_benchmark_snapshot_uncached
from dashboard.services.data_loader import load_json_artifact
from dashboard.services.data_loader import load_text_artifact
from dashboard.services.evaluation_service import build_evaluation_dataframe
from dashboard.services.evaluation_service import compute_phase_statuses
from dashboard.services.evaluation_service import compute_pipeline_kpis
from dashboard.services.evaluation_service import load_stage_logs
from dashboard.services.report_service import build_benchmark_executive_summary_md
from dashboard.services.report_service import get_report_catalog
from dashboard.services.report_service import serialize_artifact_for_download


def test_real_snapshot_loads_all_artifacts() -> None:
    """All Phase 1-7 top-level and per-task artifacts load cleanly from disk."""
    snapshot = load_benchmark_snapshot_uncached(PROJECT_ROOT)
    assert len(snapshot.artifacts) == 19
    failed = {k: (v.status, v.error) for k, v in snapshot.artifacts.items() if not v.is_ok}
    assert failed == {}, f"Unexpected failed top-level artifacts: {failed}"

    assert len(snapshot.per_task_refs) == 5
    assert len(snapshot.per_task_tests) == 5
    assert len(snapshot.per_task_harbor) == 5

    for tid, bundle in snapshot.per_task_refs.items():
        for k, res in bundle.items():
            assert res.is_ok, f"{tid} ref artifact {k} failed: {res.status} {res.error}"
    for tid, bundle in snapshot.per_task_tests.items():
        for k, res in bundle.items():
            assert res.is_ok, f"{tid} test artifact {k} failed: {res.status} {res.error}"
    for tid, bundle in snapshot.per_task_harbor.items():
        for k, res in bundle.items():
            assert res.is_ok, f"{tid} harbor artifact {k} failed: {res.status} {res.error}"


def test_kpis_and_evaluation_match_real_outputs() -> None:
    """KPIs and evaluation table strictly mirror real Phase 1-7 JSON numbers."""
    snapshot = load_benchmark_snapshot_uncached(PROJECT_ROOT)
    kpis = compute_pipeline_kpis(snapshot)

    assert kpis["repositories_analyzed"] == 1
    assert kpis["repository_name"] == "pallets/click"
    assert kpis["base_commit"] == "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
    assert kpis["generated_tasks"] == 5
    assert kpis["reference_implementations_passed"] == 5
    assert kpis["reference_implementations_total"] == 5
    assert kpis["generated_feature_tests"] == 41
    assert kpis["mutations_detected"] == 10
    assert kpis["mutations_total"] == 10
    assert kpis["mutation_detection_rate"] == 100.0
    assert kpis["harbor_packages_ready"] == 5
    assert kpis["docker_builds_passed"] == 5
    assert kpis["nop_passed"] == 5
    assert kpis["oracle_passed"] == 5
    assert kpis["eval_total"] == 5

    eval_df = build_evaluation_dataframe(snapshot)
    assert len(eval_df) == 5
    assert (eval_df["nop_reward"] == 0.0).all()
    assert (eval_df["oracle_reward"] == 1.0).all()
    assert eval_df["overall_passed"].all()

    phases = compute_phase_statuses(snapshot)
    assert len(phases) == 8
    assert all(p["status"] == "passed" for p in phases)


def test_missing_and_malformed_json_handled_gracefully(tmp_path: Path) -> None:
    """Missing files and malformed JSON never crash loaders or KPI calculators."""
    missing_json = load_json_artifact(tmp_path / "does_not_exist.json", "missing_json")
    assert missing_json.status == "missing"
    assert not missing_json.is_ok

    missing_text = load_text_artifact(tmp_path / "missing.log", "missing_log")
    assert missing_text.status == "missing"
    assert not missing_text.is_ok

    bad_json_path = tmp_path / "broken.json"
    bad_json_path.write_text("{not valid json", encoding="utf-8")
    malformed = load_json_artifact(bad_json_path, "broken")
    assert malformed.status == "malformed"
    assert not malformed.is_ok
    assert malformed.error is not None

    # Empty project root should load cleanly with unavailable KPIs and zero crashes
    empty_snapshot = load_benchmark_snapshot_uncached(tmp_path)
    kpis = compute_pipeline_kpis(empty_snapshot)
    assert kpis["repositories_analyzed"] == 0
    assert kpis["repository_name"] == "Unavailable"
    assert kpis["generated_tasks"] is None
    assert build_evaluation_dataframe(empty_snapshot).empty


def test_logs_and_report_service() -> None:
    """Log loader retrieves Docker/NOP/Oracle logs and Report Center serializes artifacts."""
    snapshot = load_benchmark_snapshot_uncached(PROJECT_ROOT)
    tid = "click_key_value_param_type"

    docker_logs = load_stage_logs(snapshot, tid, "docker_build")
    assert "docker_build.log" in docker_logs
    assert docker_logs["docker_build.log"].is_ok

    nop_logs = load_stage_logs(snapshot, tid, "nop")
    assert "harbor_cli.log" in nop_logs and nop_logs["harbor_cli.log"].is_ok
    assert "verifier/feature_pytest.log" in nop_logs and nop_logs["verifier/feature_pytest.log"].is_ok

    oracle_logs = load_stage_logs(snapshot, tid, "oracle")
    assert "harbor_cli.log" in oracle_logs and oracle_logs["harbor_cli.log"].is_ok
    assert "agent/oracle.txt" in oracle_logs and oracle_logs["agent/oracle.txt"].is_ok

    catalog = get_report_catalog(snapshot)
    assert len(catalog) == 19
    assert all(item.result.is_ok for item in catalog)
    raw = serialize_artifact_for_download(catalog[0].result)
    assert json.loads(raw)["repository"]["commit_hash"] == "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"

    summary_md = build_benchmark_executive_summary_md(snapshot)
    assert "InnoBench AI" in summary_md
    assert "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1" in summary_md


def test_streamlit_all_nine_pages_render_and_enforce_security(monkeypatch) -> None:
    """Every page renders via Streamlit AppTest without exceptions or secret/patch leakage."""
    sentinel_secret = "SUPER_SECRET_API_KEY_987654"
    monkeypatch.setenv("OPENAI_API_KEY", sentinel_secret)
    monkeypatch.setenv("GEMINI_API_KEY", sentinel_secret)
    monkeypatch.setenv("ANTHROPIC_API_KEY", sentinel_secret)

    app_path = str(PROJECT_ROOT / "dashboard" / "app.py")
    at = AppTest.from_file(app_path, default_timeout=30)
    at.run()
    assert not at.exception, f"Default page raised exception: {at.exception}"

    # Collect evaluator-only patch snippets that must NEVER appear on public task/harbor pages
    snapshot = load_benchmark_snapshot_uncached(PROJECT_ROOT)
    sample_patch_snippet = snapshot.per_task_refs["click_key_value_param_type"]["solution_patch"].data[:120]

    for page_name in PAGE_NAMES:
        at.sidebar.radio[0].set_value(page_name).run()
        assert not at.exception, f"Page '{page_name}' raised exception: {at.exception}"

        # Concatenate rendered markdown & code blocks to audit content
        rendered_chunks = [el.value for el in at.markdown] + [el.value for el in at.code]
        joined = "\n".join(str(c) for c in rendered_chunks)
        assert sentinel_secret not in joined, f"API key leaked on page '{page_name}'"

        if page_name in {"AI Task Generation", "Harbor Packages"}:
            assert sample_patch_snippet not in joined, (
                f"Reference solution patch leaked onto public page '{page_name}'"
            )
