"""Page 1: Executive Overview."""

from __future__ import annotations

import html

import streamlit as st

from dashboard.components.charts import chart_nop_vs_oracle_rewards
from dashboard.components.metrics import render_hero
from dashboard.components.metrics import render_kpi_card
from dashboard.components.metrics import status_badge_html
from dashboard.components.tables import render_dataframe
from dashboard.services.data_loader import BenchmarkSnapshot
from dashboard.services.evaluation_service import build_evaluation_dataframe
from dashboard.services.evaluation_service import compute_phase_statuses
from dashboard.services.evaluation_service import compute_pipeline_kpis


def _fmt_ratio(passed: int | None, total: int | None) -> str:
    if passed is None or total is None:
        return "Unavailable"
    return f"{passed} / {total}"


def render(snapshot: BenchmarkSnapshot) -> None:
    """Render the Executive Overview page strictly from real Phase 1-7 artifacts."""
    render_hero(
        "InnoBench AI",
        "From Repository Intelligence to Verified AI Coding Benchmarks",
    )

    kpis = compute_pipeline_kpis(snapshot)
    phases = compute_phase_statuses(snapshot)

    repo_name = html.escape(str(kpis["repository_name"]))
    commit_hash = html.escape(str(kpis["base_commit"]))
    env_res = snapshot.artifacts["harbor_environment_report"]
    harbor_ver = (
        html.escape(str(env_res.data.get("harbor_version", "Unavailable")))
        if env_res.is_ok
        else "Unavailable"
    )
    docker_cli = (
        html.escape(str(env_res.data.get("docker_cli_version", "Unavailable")))
        if env_res.is_ok
        else "Unavailable"
    )
    baseline_passed = (
        f"{kpis['baseline_tests_passed']} passed"
        if kpis["baseline_tests_passed"] is not None
        else "Unavailable"
    )

    st.markdown(
        f"""
        <div class="ib-highlight-strip">
          <div><b>Target Repository:</b> {repo_name}</div>
          <div><b>Pinned Base Commit:</b> <code>{commit_hash[:12]}</code> ({commit_hash})</div>
          <div><b>Baseline Test Suite:</b> {html.escape(baseline_passed)}</div>
          <div><b>Harbor Runtime:</b> v{harbor_ver} | <b>Docker CLI:</b> {docker_cli}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Row 1 KPIs (6 metrics)
    row1 = st.columns(6)
    with row1[0]:
        render_kpi_card(
            "Repositories Analyzed",
            kpis["repositories_analyzed"],
            "pallets/click" if kpis["repositories_analyzed"] else "No repo data",
        )
    with row1[1]:
        render_kpi_card(
            "Files Scanned",
            kpis["files_scanned"] if kpis["files_scanned"] is not None else "Unavailable",
            f"{kpis['source_lines']:,} source LOC" if kpis["source_lines"] is not None else "",
        )
    with row1[2]:
        render_kpi_card(
            "Features Extracted",
            kpis["features_extracted"] if kpis["features_extracted"] is not None else "Unavailable",
            f"{kpis['candidate_opportunities']} opportunities"
            if kpis["candidate_opportunities"] is not None
            else "",
        )
    with row1[3]:
        render_kpi_card(
            "Generated Tasks",
            kpis["generated_tasks"] if kpis["generated_tasks"] is not None else "Unavailable",
            "Target: 5 distinct tasks",
        )
    with row1[4]:
        render_kpi_card(
            "Reference Patches Passed",
            _fmt_ratio(
                kpis["reference_implementations_passed"],
                kpis["reference_implementations_total"],
            ),
            "Clean apply + AST + regression",
        )
    with row1[5]:
        render_kpi_card(
            "Generated Feature Tests",
            kpis["generated_feature_tests"]
            if kpis["generated_feature_tests"] is not None
            else "Unavailable",
            "Fail-to-Pass verified",
        )

    st.markdown("<div style='height:0.6rem'></div>", unsafe_allow_html=True)

    # Row 2 KPIs (4 metrics)
    row2 = st.columns(4)
    with row2[0]:
        mut_rate = (
            f"{kpis['mutation_detection_rate']}%"
            if kpis["mutation_detection_rate"] is not None
            else "Unavailable"
        )
        mut_delta = (
            f"{kpis['mutations_detected']}/{kpis['mutations_total']} mutations caught"
            if kpis["mutations_detected"] is not None
            else ""
        )
        render_kpi_card("Mutation Detection Rate", mut_rate, mut_delta)
    with row2[1]:
        render_kpi_card(
            "Harbor Packages Ready",
            _fmt_ratio(kpis["harbor_packages_ready"], kpis["harbor_packages_total"]),
            "Harbor 0.25.x lint clean",
        )
    with row2[2]:
        render_kpi_card(
            "Docker Builds Passed",
            _fmt_ratio(kpis["docker_builds_passed"], kpis["docker_builds_total"]),
            "Containerized Ubuntu + Click",
        )
    with row2[3]:
        nop_val = _fmt_ratio(kpis["nop_passed"], kpis["eval_total"])
        ora_val = _fmt_ratio(kpis["oracle_passed"], kpis["eval_total"])
        render_kpi_card(
            "NOP & Oracle Pass Rates",
            f"{nop_val} | {ora_val}",
            "NOP=0.0 & Oracle=1.0",
        )

    st.markdown(
        '<div class="ib-section-title">End-to-End Pipeline Stage Status</div>',
        unsafe_allow_html=True,
    )
    phase_cols = st.columns(4)
    for idx, ph in enumerate(phases):
        with phase_cols[idx % 4]:
            badge = status_badge_html(ph["status"])
            st.markdown(
                f"""
                <div class="ib-phase-box">
                  <div style="display:flex; justify-content:space-between; align-items:center;">
                    <span class="ib-phase-num">{html.escape(ph['phase'])}</span>
                    {badge}
                  </div>
                  <div class="ib-phase-title">{html.escape(ph['title'])}</div>
                  <div class="ib-phase-summary">{html.escape(ph['summary'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown(
        '<div class="ib-section-title">Verification Matrix & Reward Summary</div>',
        unsafe_allow_html=True,
    )
    eval_df = build_evaluation_dataframe(snapshot)
    if eval_df.empty:
        st.warning(
            "Phase 7 task validation results are missing or malformed. "
            "Run Phase 7 validation to populate NOP vs Oracle telemetry."
        )
    else:
        c_left, c_right = st.columns([1.15, 1.0])
        with c_left:
            st.plotly_chart(chart_nop_vs_oracle_rewards(eval_df), use_container_width=True)
        with c_right:
            summary_cols = eval_df[
                [
                    "task_id",
                    "docker_status",
                    "nop_reward",
                    "oracle_reward",
                    "nop_feature_failed",
                    "oracle_feature_passed",
                    "overall_passed",
                ]
            ].rename(
                columns={
                    "task_id": "Task ID",
                    "docker_status": "Docker Build",
                    "nop_reward": "NOP Reward",
                    "oracle_reward": "Oracle Reward",
                    "nop_feature_failed": "NOP Feat Failed",
                    "oracle_feature_passed": "Oracle Feat Passed",
                    "overall_passed": "Spec Validated",
                }
            )
            render_dataframe(summary_cols, height=290)
