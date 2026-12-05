"""Page 7: NOP vs Oracle Evaluation."""

from __future__ import annotations

import streamlit as st

from dashboard.components.charts import chart_nop_vs_oracle_durations
from dashboard.components.charts import chart_nop_vs_oracle_rewards
from dashboard.components.metrics import render_hero
from dashboard.components.metrics import render_kpi_card
from dashboard.components.metrics import require_artifact
from dashboard.components.tables import render_dataframe
from dashboard.services.data_loader import BenchmarkSnapshot
from dashboard.services.evaluation_service import build_evaluation_dataframe


def render(snapshot: BenchmarkSnapshot) -> None:
    """Render Phase 7 NOP vs Oracle execution comparison strictly from outputs."""
    render_hero(
        "NOP vs Oracle Evaluation",
        "Containerized Harbor 0.25.x verification comparing baseline (NOP) and reference (Oracle) runs",
    )

    rs_res = snapshot.artifacts["reward_summary"]
    tv_res = snapshot.artifacts["task_validation_results"]
    if not require_artifact(rs_res, "Phase 7 reward_summary.json"):
        return
    if not require_artifact(tv_res, "Phase 7 task_validation_results.json"):
        return

    rs = rs_res.data
    eval_df = build_evaluation_dataframe(snapshot)
    if eval_df.empty:
        st.warning("No evaluation task rows found in task_validation_results.json.")
        return

    total_tasks = int(rs.get("total_tasks", len(eval_df)))
    nop_ok = int(rs.get("nop_expected_zero_count", 0))
    ora_ok = int(rs.get("oracle_expected_one_count", 0))
    all_ok = bool(rs.get("all_validations_passed", False))

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Harbor Version", f"v{rs.get('harbor_version', 'N/A')}", "Docker Ready" if rs.get("docker_daemon_available") else "Docker Unavailable")
    with c2:
        render_kpi_card("NOP Passed Spec (0.0)", f"{nop_ok} / {total_tasks}", "Feature fail + regression pass")
    with c3:
        render_kpi_card("Oracle Passed Spec (1.0)", f"{ora_ok} / {total_tasks}", "Feature pass + regression pass")
    with c4:
        render_kpi_card("Overall Validation", "ALL PASSED" if all_ok else "NEEDS ATTENTION", f"{rs.get('executed_tasks', total_tasks)}/{total_tasks} executed")

    st.markdown('<div class="ib-section-title">Reward & Execution Duration Charts</div>', unsafe_allow_html=True)
    ch_l, ch_r = st.columns(2)
    with ch_l:
        st.plotly_chart(chart_nop_vs_oracle_rewards(eval_df), use_container_width=True)
    with ch_r:
        st.plotly_chart(chart_nop_vs_oracle_durations(eval_df), use_container_width=True)

    st.markdown('<div class="ib-section-title">Full NOP vs Oracle Comparison Matrix</div>', unsafe_allow_html=True)
    display_df = eval_df.rename(
        columns={
            "task_id": "Task ID",
            "task_title": "Feature Title",
            "docker_status": "Docker Build",
            "docker_build_sec": "Docker Sec",
            "nop_reward": "NOP Reward",
            "nop_feature_passed": "NOP Feat Pass",
            "nop_feature_failed": "NOP Feat Fail",
            "nop_regression_passed": "NOP Reg Pass",
            "nop_regression_failed": "NOP Reg Fail",
            "nop_duration_sec": "NOP Sec",
            "nop_category": "NOP Classification",
            "oracle_reward": "Oracle Reward",
            "oracle_feature_passed": "Oracle Feat Pass",
            "oracle_feature_failed": "Oracle Feat Fail",
            "oracle_regression_passed": "Oracle Reg Pass",
            "oracle_regression_failed": "Oracle Reg Fail",
            "oracle_duration_sec": "Oracle Sec",
            "oracle_category": "Oracle Classification",
            "overall_passed": "Overall Passed",
        }
    )
    render_dataframe(display_df, height=250)

    csv_bytes = eval_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download NOP vs Oracle Comparison (CSV)",
        data=csv_bytes,
        file_name="nop_vs_oracle_evaluation.csv",
        mime="text/csv",
        key="dl_eval_csv",
    )

    with st.expander("Docker Build & Environment Telemetry"):
        db_res = snapshot.artifacts["docker_build_report"]
        if db_res.is_ok:
            st.json(db_res.data)
        else:
            st.warning(db_res.error or "Docker build report unavailable.")
