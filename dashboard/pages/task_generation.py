"""Page 3: AI Task Generation."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard.components.charts import chart_task_quality_scores
from dashboard.components.metrics import render_hero
from dashboard.components.metrics import render_kpi_card
from dashboard.components.metrics import require_artifact
from dashboard.components.tables import render_dataframe
from dashboard.services.data_loader import BenchmarkSnapshot


def render(snapshot: BenchmarkSnapshot) -> None:
    """Render Phase 3 generated benchmark tasks and quality/diversity evaluation.

    Security constraint: never display reference solution patches on this page.
    """
    render_hero(
        "AI Task Generation",
        "Diverse, non-overlapping benchmark specifications synthesized from repository intelligence",
    )

    tasks_res = snapshot.artifacts["generated_tasks"]
    qual_res = snapshot.artifacts["task_quality_report"]

    if not require_artifact(tasks_res, "Phase 3 generated_tasks.json"):
        return

    tasks_data = tasks_res.data
    tasks = tasks_data.get("tasks", [])
    gen_meta = tasks_data.get("generation_metadata", {})

    qual_data = qual_res.data if qual_res.is_ok else {}
    diversity = qual_data.get("diversity_report", {})
    task_scores = qual_data.get("task_scores", [])
    score_by_id = {s.get("task_id"): s for s in task_scores}

    # Top KPIs
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Tasks Generated", tasks_data.get("task_count", len(tasks)), gen_meta.get("mode", ""))
    with c2:
        mean_q = qual_data.get("mean_overall_score")
        render_kpi_card(
            "Mean Quality Score",
            f"{mean_q:.2f} / 10" if isinstance(mean_q, (int, float)) else "Unavailable",
            f"Provider: {gen_meta.get('provider', 'N/A')}",
        )
    with c3:
        div_passed = diversity.get("diversity_passed")
        render_kpi_card(
            "Diversity Check",
            "PASSED" if div_passed is True else ("FAILED" if div_passed is False else "Unavailable"),
            f"Max overlap: {diversity.get('max_pair_overlap', 'N/A')} (limit {diversity.get('overlap_threshold', 'N/A')})",
        )
    with c4:
        render_kpi_card(
            "Model / Generator",
            gen_meta.get("model", "Unavailable"),
            "Schema validated: Yes" if gen_meta.get("response_validated") else "",
        )

    # Task Summary Table
    st.markdown('<div class="ib-section-title">Generated Task Catalog</div>', unsafe_allow_html=True)
    rows = []
    for t in tasks:
        tid = t.get("task_id", "")
        sc = score_by_id.get(tid, {})
        rows.append(
            {
                "Task ID": tid,
                "Feature Title": t.get("feature_title", ""),
                "Target Modules": ", ".join(t.get("relevant_source_modules", [])),
                "Complexity": t.get("estimated_implementation_complexity", ""),
                "Requirements": len(t.get("functional_requirements", [])),
                "Acceptance Criteria": len(t.get("acceptance_criteria", [])),
                "Quality Score": sc.get("overall_score"),
            }
        )
    render_dataframe(pd.DataFrame(rows), height=230)

    # Quality & Diversity Visualizations
    if task_scores or diversity:
        col_l, col_r = st.columns([1.25, 1.0])
        with col_l:
            st.plotly_chart(chart_task_quality_scores(task_scores), use_container_width=True)
        with col_r:
            st.markdown('<div class="ib-section-title">Pairwise Diversity Matrix</div>', unsafe_allow_html=True)
            pairs = diversity.get("pairwise_comparisons", [])
            if pairs:
                render_dataframe(pd.DataFrame(pairs), height=320)
            else:
                st.json(diversity)

    # Detailed Task Spec Inspector (problem & requirements only; no reference patch!)
    st.markdown('<div class="ib-section-title">Task Specification Inspector</div>', unsafe_allow_html=True)
    task_ids = [t.get("task_id", "") for t in tasks if t.get("task_id")]
    if not task_ids:
        return

    selected_id = st.selectbox("Select task to inspect specification", task_ids, key="task_gen_select")
    task = next((t for t in tasks if t.get("task_id") == selected_id), None)
    if not task:
        return

    st.subheader(f"{task.get('feature_title', selected_id)} ({selected_id})")
    st.markdown(f"**Opportunity ID:** `{task.get('opportunity_id', '')}` | **Complexity:** `{task.get('estimated_implementation_complexity', '')}` | **Interaction Surface:** `{task.get('user_interaction_surface', '')}`")
    st.markdown("**Problem Statement**")
    st.info(task.get("problem_statement", ""))

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("**Functional Requirements**")
        for idx, req in enumerate(task.get("functional_requirements", []), 1):
            st.markdown(f"{idx}. {req}")

        st.markdown("**Edge Cases**")
        for ec in task.get("edge_cases", []):
            st.markdown(f"- {ec}")

    with col_b:
        st.markdown("**Acceptance Criteria**")
        for idx, ac in enumerate(task.get("acceptance_criteria", []), 1):
            st.markdown(f"{idx}. {ac}")

        st.markdown("**Potential Regression Risks**")
        for risk in task.get("potential_regression_risks", []):
            st.markdown(f"- {risk}")

    with st.expander("Architecture Impact, API Changes & Testability"):
        st.markdown("**API Changes Summary:** " + str(task.get("api_changes_summary", "")))
        st.markdown("**Internal Architecture Impact:** " + str(task.get("internal_architecture_impact", "")))
        st.markdown("**Testability Assessment:** " + str(task.get("testability_assessment", "")))
        st.markdown("**Novelty Evidence:** " + str(task.get("novelty_evidence", "")))
