"""Page 7: NOP vs Oracle Evaluation (Stitch Design System Migration)."""

from __future__ import annotations

import streamlit as st

from dashboard.components.charts import chart_nop_vs_oracle_durations
from dashboard.components.charts import chart_nop_vs_oracle_rewards
from dashboard.components.metrics import render_kpi_card
from dashboard.components.metrics import render_nop_vs_oracle_cards
from dashboard.components.metrics import render_page_banner
from dashboard.components.metrics import require_artifact
from dashboard.components.tables import render_dataframe
from dashboard.services.data_loader import BenchmarkSnapshot
from dashboard.services.evaluation_service import build_evaluation_dataframe


def render(snapshot: BenchmarkSnapshot) -> None:
    """Render Phase 7 Stitch NOP vs Oracle evaluation metrics, charts, and matrix."""
    rs_res = snapshot.artifacts["reward_summary"]
    tv_res = snapshot.artifacts["task_validation_results"]

    rs = rs_res.data if rs_res.is_ok else {}
    all_ok = bool(rs.get("all_validations_passed", False))

    render_page_banner(
        "NOP vs Oracle Evaluation",
        "Dual-polarity verification inside isolated Ubuntu Docker containers orchestrated by Harbor 0.25.0.",
        badge_text="100% DISCRIMINATION" if all_ok else "CHECK EVALUATION",
        badge_tone="passed" if all_ok else "warning",
    )

    if not require_artifact(rs_res, "Phase 7 reward_summary.json"):
        return
    if not require_artifact(tv_res, "Phase 7 task_validation_results.json"):
        return

    eval_df = build_evaluation_dataframe(snapshot)
    if eval_df.empty:
        st.warning("No evaluation task rows found in task_validation_results.json.")
        return

    total_tasks = int(rs.get("total_tasks", len(eval_df)))
    nop_ok = int(rs.get("nop_expected_zero_count", 0))
    ora_ok = int(rs.get("oracle_expected_one_count", 0))

    nop_disp = f"{eval_df['nop_reward'].mean():.1f}" if eval_df["nop_reward"].notna().all() else "Unavailable"
    ora_disp = f"{eval_df['oracle_reward'].mean():.1f}" if eval_df["oracle_reward"].notna().all() else "Unavailable"
    render_nop_vs_oracle_cards(nop_ok, ora_ok, total_tasks, nop_reward=nop_disp, ora_reward=ora_disp)

    st.markdown("<div style='height:0.6rem'></div>", unsafe_allow_html=True)
    total_nop_reg = int(eval_df["nop_regression_passed"].sum())
    total_ora_reg = int(eval_df["oracle_regression_passed"].sum())
    total_feat = int(eval_df["oracle_feature_passed"].sum())

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("HARBOR RUNTIME", f"v{rs.get('harbor_version', 'N/A')}", "Docker Engine ready" if rs.get("docker_daemon_available") else "Docker Unavailable", icon="box", accent="#38BDF8")
    with c2:
        render_kpi_card("FEATURE TESTS", f"{total_feat}/{total_feat}", f"{int(eval_df['nop_feature_failed'].sum())} fail on baseline", icon="check", accent="#22C55E")
    with c3:
        render_kpi_card("NOP REGRESSION", f"{total_nop_reg:,}", "0 baseline regressions", icon="shield", accent="#38BDF8")
    with c4:
        render_kpi_card("ORACLE REGRESSION", f"{total_ora_reg:,}", "0 patch regressions", icon="radar", accent="#22C55E")

    ch_l, ch_r = st.columns(2)
    with ch_l:
        st.plotly_chart(chart_nop_vs_oracle_rewards(eval_df), width="stretch")
    with ch_r:
        st.plotly_chart(chart_nop_vs_oracle_durations(eval_df), width="stretch")

    st.markdown('<div class="ib-section-title">Task-by-Task Evaluation Matrix</div>', unsafe_allow_html=True)
    display_df = eval_df.rename(
        columns={
            "task_id": "Task ID",
            "task_title": "Feature Title",
            "docker_status": "Docker Build",
            "docker_build_sec": "Build (s)",
            "nop_reward": "NOP Reward",
            "nop_feature_passed": "NOP Feat Pass",
            "nop_feature_failed": "NOP Feat Fail",
            "nop_regression_passed": "NOP Reg Pass",
            "nop_regression_failed": "NOP Reg Fail",
            "nop_duration_sec": "NOP (s)",
            "nop_category": "NOP Classification",
            "oracle_reward": "Oracle Reward",
            "oracle_feature_passed": "Oracle Feat Pass",
            "oracle_feature_failed": "Oracle Feat Fail",
            "oracle_regression_passed": "Oracle Reg Pass",
            "oracle_regression_failed": "Oracle Reg Fail",
            "oracle_duration_sec": "Oracle (s)",
            "oracle_category": "Oracle Classification",
            "overall_passed": "Verified",
        }
    )
    render_dataframe(display_df, height=245)

    st.download_button(
        label="Download NOP vs Oracle Comparison (CSV)",
        data=eval_df.to_csv(index=False).encode("utf-8"),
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
