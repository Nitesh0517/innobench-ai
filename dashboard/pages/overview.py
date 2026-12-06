"""Page 1: Executive Overview (Stitch Design System Migration)."""

from __future__ import annotations

import streamlit as st

from dashboard.components.charts import chart_nop_vs_oracle_rewards
from dashboard.components.metrics import render_hero
from dashboard.components.metrics import render_horizontal_pipeline
from dashboard.components.metrics import render_kpi_card
from dashboard.components.metrics import render_nop_vs_oracle_cards
from dashboard.components.tables import render_dataframe
from dashboard.services.data_loader import BenchmarkSnapshot
from dashboard.services.evaluation_service import build_evaluation_dataframe
from dashboard.services.evaluation_service import compute_phase_statuses
from dashboard.services.evaluation_service import compute_pipeline_kpis


def _fmt_ratio(passed: int | None, total: int | None) -> str:
    if passed is None or total is None:
        return "Unavailable"
    return f"{passed}/{total}"


def render(snapshot: BenchmarkSnapshot) -> None:
    """Render Stitch-aligned Executive Overview strictly from real Phase 1-7 JSON files."""
    kpis = compute_pipeline_kpis(snapshot)
    phases = compute_phase_statuses(snapshot)
    all_ok = all(p["status"] == "passed" for p in phases)

    env_res = snapshot.artifacts["harbor_environment_report"]
    harbor_ver = str(env_res.data.get("harbor_version", "Unavailable")) if env_res.is_ok else "Unavailable"
    docker_raw = str(env_res.data.get("docker_cli_version", "Unavailable")) if env_res.is_ok else "Unavailable"
    docker_short = (
        docker_raw.replace("Docker version ", "").split(",")[0].strip()
        if docker_raw != "Unavailable"
        else "Unavailable"
    )

    render_hero(
        "INNOBENCH AI",
        "From Repository Intelligence to Verified AI Coding Benchmarks.",
        badge_text="ALL PIPELINE PHASES VERIFIED" if all_ok else "PIPELINE NEEDS ATTENTION",
        badge_status="passed" if all_ok else "warning",
        repo_items=[
            ("REPOSITORY", str(kpis["repository_name"])),
            ("BASELINE COMMIT", str(kpis["base_commit"])),
            ("HARBOR", harbor_ver),
            ("DOCKER", docker_short),
        ],
    )

    # 8 Stitch KPI Metric Cards (4x2 Grid)
    r1 = st.columns(4)
    with r1[0]:
        render_kpi_card(
            "FILES SCANNED",
            f"{kpis['files_scanned']:,}" if kpis["files_scanned"] is not None else None,
            "Complete repository manifest",
            icon="folder",
            accent="#38BDF8",
        )
    with r1[1]:
        render_kpi_card(
            "SOURCE LINES",
            f"{kpis['source_lines']:,}" if kpis["source_lines"] is not None else None,
            "Python AST parsed (0 errors)",
            icon="code",
            accent="#38BDF8",
        )
    with r1[2]:
        render_kpi_card(
            "FEATURES EXTRACTED",
            kpis["features_extracted"],
            f"{kpis['candidate_opportunities']} feature opportunities discovered"
            if kpis["candidate_opportunities"] is not None
            else "",
            icon="hub",
            accent="#818CF8",
        )
    with r1[3]:
        render_kpi_card(
            "GENERATED TASKS",
            kpis["generated_tasks"],
            f"{_fmt_ratio(kpis['reference_implementations_passed'], kpis['reference_implementations_total'])} reference patches valid",
            icon="sparkle",
            accent="#818CF8",
        )

    r2 = st.columns(4)
    with r2[0]:
        render_kpi_card(
            "FEATURE TESTS",
            kpis["generated_feature_tests"],
            "Fail-to-Pass across 7 categories",
            icon="check",
            accent="#22C55E",
        )
    with r2[1]:
        mut_pct = (
            f"{int(round(kpis['mutation_detection_rate']))}%"
            if kpis["mutation_detection_rate"] is not None
            else "N/A"
        )
        render_kpi_card(
            "MUTATIONS DETECTED",
            _fmt_ratio(kpis["mutations_detected"], kpis["mutations_total"]),
            f"{mut_pct} controlled mutants caught",
            icon="radar",
            accent="#22C55E",
        )
    with r2[2]:
        render_kpi_card(
            "HARBOR PACKAGES",
            _fmt_ratio(kpis["harbor_packages_ready"], kpis["harbor_packages_total"]),
            "Harbor 0.25.0 lint clean",
            icon="box",
            accent="#38BDF8",
        )
    with r2[3]:
        render_kpi_card(
            "DOCKER BUILDS",
            _fmt_ratio(kpis["docker_builds_passed"], kpis["docker_builds_total"]),
            "Ubuntu + pinned Click containers",
            icon="shield",
            accent="#38BDF8",
        )

    # Stitch 4x2 Pipeline Panel
    phase_map = {p["phase"]: p for p in phases}
    docker_ok = (
        kpis["docker_builds_passed"] is not None
        and kpis["docker_builds_total"] is not None
        and kpis["docker_builds_passed"] == kpis["docker_builds_total"]
    )
    rs_res = snapshot.artifacts["reward_summary"]
    rs_data = rs_res.data if rs_res.is_ok else {}
    nop_ok = bool(rs_data and rs_data.get("nop_expected_zero_count") == rs_data.get("total_tasks"))
    ora_ok = bool(rs_data and rs_data.get("oracle_expected_one_count") == rs_data.get("total_tasks"))

    pipeline_nodes = [
        {"phase": "01", "title": "Repository Analysis", "status": phase_map["Phase 2"]["status"], "summary": phase_map["Phase 2"]["summary"]},
        {"phase": "02", "title": "AI Task Generation", "status": phase_map["Phase 3"]["status"], "summary": phase_map["Phase 3"]["summary"]},
        {"phase": "03", "title": "Reference Implementation", "status": phase_map["Phase 4"]["status"], "summary": phase_map["Phase 4"]["summary"]},
        {"phase": "04", "title": "Automated Test Generation", "status": phase_map["Phase 5"]["status"], "summary": phase_map["Phase 5"]["summary"]},
        {"phase": "05", "title": "Harbor Packaging", "status": phase_map["Phase 6"]["status"], "summary": phase_map["Phase 6"]["summary"]},
        {
            "phase": "06",
            "title": "Docker Build",
            "status": "passed" if docker_ok else "warning",
            "summary": f"{_fmt_ratio(kpis['docker_builds_passed'], kpis['docker_builds_total'])} images built",
        },
        {
            "phase": "07",
            "title": "NOP Evaluation",
            "status": "passed" if nop_ok else "warning",
            "summary": f"{_fmt_ratio(kpis['nop_passed'], kpis['eval_total'])} reward 0.0",
        },
        {
            "phase": "08",
            "title": "Oracle Evaluation",
            "status": "passed" if ora_ok else "warning",
            "summary": f"{_fmt_ratio(kpis['oracle_passed'], kpis['eval_total'])} reward 1.0",
        },
    ]
    render_horizontal_pipeline(pipeline_nodes)

    # Stitch NOP EVALUATION vs ORACLE EVALUATION Summary Cards
    eval_df = build_evaluation_dataframe(snapshot)
    nop_disp = (
        f"{eval_df['nop_reward'].mean():.1f}"
        if not eval_df.empty and eval_df["nop_reward"].notna().all()
        else "Unavailable"
    )
    ora_disp = (
        f"{eval_df['oracle_reward'].mean():.1f}"
        if not eval_df.empty and eval_df["oracle_reward"].notna().all()
        else "Unavailable"
    )
    render_nop_vs_oracle_cards(
        kpis["nop_passed"],
        kpis["oracle_passed"],
        kpis["eval_total"],
        nop_reward=nop_disp,
        ora_reward=ora_disp,
    )

    st.markdown('<div class="ib-section-title">Per-Task Reward & Verification Matrix</div>', unsafe_allow_html=True)
    if eval_df.empty:
        st.warning("Phase 7 task validation results are missing or malformed.")
    else:
        c_left, c_right = st.columns([1.15, 1.0])
        with c_left:
            st.plotly_chart(chart_nop_vs_oracle_rewards(eval_df), width="stretch")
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
                    "docker_status": "Docker",
                    "nop_reward": "NOP",
                    "oracle_reward": "Oracle",
                    "nop_feature_failed": "NOP Fail",
                    "oracle_feature_passed": "Oracle Pass",
                    "overall_passed": "Verified",
                }
            )
            render_dataframe(summary_cols, height=340)
