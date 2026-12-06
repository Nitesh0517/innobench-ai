"""Page 5: Test Intelligence & Mutation Coverage (Stitch Design System Migration)."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard.components.charts import chart_mutation_detection
from dashboard.components.charts import chart_test_categories
from dashboard.components.charts import chart_test_distribution
from dashboard.components.metrics import render_kpi_card
from dashboard.components.metrics import render_page_banner
from dashboard.components.metrics import require_artifact
from dashboard.components.tables import render_dataframe
from dashboard.services.data_loader import BenchmarkSnapshot


def render(snapshot: BenchmarkSnapshot) -> None:
    """Render Phase 5 Stitch test intelligence, 7 categories, and mutation verification."""
    tq_res = snapshot.artifacts["test_quality_report"]
    tq = tq_res.data if tq_res.is_ok else {}
    all_ok = bool(tq.get("all_validations_passed") and tq.get("all_mutations_detected"))

    render_page_banner(
        "Test Intelligence & Mutation Coverage",
        "Automated Fail-to-Pass test synthesis, acceptance criteria verification, and controlled mutation testing.",
        badge_text="100% MUTATIONS CAUGHT" if all_ok else "CHECK TESTS",
        badge_tone="passed" if all_ok else "warning",
    )

    if not require_artifact(tq_res, "Phase 5 test_quality_report.json"):
        return

    task_scores = tq.get("task_scores", [])
    cat_counts: dict[str, int] = {}
    dist_rows: list[dict] = []
    mut_rows: list[dict] = []
    total_muts = 0
    detected_muts = 0
    for tid, bundle in snapshot.per_task_tests.items():
        scen_res = bundle["test_scenarios"]
        if scen_res.is_ok:
            for sc in scen_res.data.get("scenarios", []):
                cat = str(sc.get("validation_category", "unknown"))
                cat_counts[cat] = cat_counts.get(cat, 0) + 1
        vr_res = bundle["validation_report"]
        if vr_res.is_ok:
            bf = vr_res.data.get("baseline_feature_run", {})
            rf = vr_res.data.get("reference_feature_run", {})
            dist_rows.append(
                {
                    "task_id": tid,
                    "baseline_failed": int(bf.get("failed", 0)),
                    "reference_passed": int(rf.get("passed", 0)),
                }
            )
        mut_res = bundle["mutation_report"]
        if mut_res.is_ok:
            t_m = int(mut_res.data.get("total_mutations", 0))
            d_m = int(mut_res.data.get("mutations_detected", 0))
            total_muts += t_m
            detected_muts += d_m
            mut_rows.append(
                {
                    "task_id": tid,
                    "total": t_m,
                    "detected": d_m,
                    "detection_rate": mut_res.data.get("detection_rate", 0.0),
                }
            )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("FEATURE TESTS", tq.get("total_generated_tests", 0), f"Across {tq.get('total_tasks', 0)} tasks", icon="check", accent="#22C55E")
    with c2:
        mean_score = tq.get("mean_overall_score")
        render_kpi_card(
            "AC COVERAGE & QUALITY",
            f"{mean_score:.1f}/10" if isinstance(mean_score, (int, float)) else "N/A",
            "100% acceptance criteria mapped",
            icon="sparkle",
            accent="#818CF8",
        )
    with c3:
        render_kpi_card("VALIDATION CATEGORIES", len(cat_counts), f"{sum(cat_counts.values())} scenarios total", icon="hub", accent="#38BDF8")
    with c4:
        rate = f"{int(round((detected_muts / total_muts) * 100.0))}%" if total_muts else "Unavailable"
        render_kpi_card("MUTATION DETECTION", f"{detected_muts}/{total_muts}", f"{rate} controlled mutants killed", icon="radar", accent="#22C55E")

    df_tests = pd.DataFrame(dist_rows)
    ch1, ch2, ch3 = st.columns(3)
    with ch1:
        st.plotly_chart(chart_test_categories(cat_counts), width="stretch")
    with ch2:
        st.plotly_chart(chart_test_distribution(df_tests), width="stretch")
    with ch3:
        st.plotly_chart(chart_mutation_detection(pd.DataFrame(mut_rows)), width="stretch")

    st.markdown('<div class="ib-section-title">Per-Task Test Quality Matrix</div>', unsafe_allow_html=True)
    render_dataframe(pd.DataFrame(task_scores), height=225)

    task_ids = list(snapshot.per_task_tests.keys())
    if not task_ids:
        return

    st.markdown('<div class="ib-section-title">Scenario, Validation & Mutation Inspector</div>', unsafe_allow_html=True)
    selected_id = st.selectbox("Select task to inspect tests", task_ids, key="test_intel_select")
    bundle = snapshot.per_task_tests[selected_id]

    t1, t2, t3, t4 = st.tabs(
        ["Scenarios & AC Mapping", "Baseline vs Reference Validation", "Mutation Report", "Generated Test Code"]
    )
    with t1:
        scen_res = bundle["test_scenarios"]
        if scen_res.is_ok:
            render_dataframe(pd.DataFrame(scen_res.data.get("scenarios", [])), height=300)
            mappings = scen_res.data.get("requirement_analysis", {}).get("acceptance_criteria_mappings", {})
            if mappings:
                with st.expander("Acceptance Criteria -> Test Case Mappings"):
                    st.json(mappings)
        else:
            st.warning(scen_res.error or "Test scenarios unavailable.")
    with t2:
        vr_res = bundle["validation_report"]
        if vr_res.is_ok:
            vr = vr_res.data
            st.markdown(
                f"**Validation Passed:** `{vr.get('validation_passed')}` | "
                f"**F2P Failed on Baseline:** `{vr.get('all_fail_to_pass_failed_on_baseline')}` | "
                f"**F2P Passed on Reference:** `{vr.get('all_fail_to_pass_passed_on_reference')}` | "
                f"**P2P Passed Both:** `{vr.get('all_pass_to_pass_passed_both')}`"
            )
            col_a, col_b = st.columns(2)
            with col_a:
                st.subheader("Baseline (NOP) Feature Run")
                st.json(vr.get("baseline_feature_run", {}))
            with col_b:
                st.subheader("Reference (Oracle) Feature Run")
                st.json(vr.get("reference_feature_run", {}))
        else:
            st.warning(vr_res.error or "Test validation report unavailable.")
    with t3:
        mut_res = bundle["mutation_report"]
        if mut_res.is_ok:
            render_dataframe(pd.DataFrame(mut_res.data.get("results", [])), height=240)
        else:
            st.warning(mut_res.error or "Mutation report unavailable.")
    with t4:
        tf_res = bundle["test_feature"]
        if tf_res.is_ok:
            st.download_button(
                label=f"Download {selected_id}_test_feature.py",
                data=tf_res.data,
                file_name=f"{selected_id}_test_feature.py",
                mime="text/x-python",
                key=f"dl_test_{selected_id}",
            )
            st.code(tf_res.data, language="python")
        else:
            st.warning(tf_res.error or "Generated test file unavailable.")
