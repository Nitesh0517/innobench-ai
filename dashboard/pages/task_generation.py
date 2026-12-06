"""Page 3: AI Task Generation & Task Intelligence (Stitch Design System Migration)."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from dashboard.components.charts import chart_task_quality_scores
from dashboard.components.metrics import render_kpi_card
from dashboard.components.metrics import render_page_banner
from dashboard.components.metrics import require_artifact
from dashboard.components.metrics import status_badge_html
from dashboard.components.tables import render_dataframe
from dashboard.services.data_loader import BenchmarkSnapshot


def render(snapshot: BenchmarkSnapshot) -> None:
    """Render Phase 3 Stitch task cards, quality scores, diversity & inspector (no patch leaks)."""
    tasks_res = snapshot.artifacts["generated_tasks"]
    qual_res = snapshot.artifacts["task_quality_report"]

    tasks_data = tasks_res.data if tasks_res.is_ok else {}
    qual_data = qual_res.data if qual_res.is_ok else {}
    diversity = qual_data.get("diversity_report", {})
    tasks = tasks_data.get("tasks", [])
    div_passed = diversity.get("diversity_passed")

    render_page_banner(
        "AI Task Generation & Task Intelligence",
        f"{len(tasks)} self-contained coding benchmark tasks synthesized from {tasks_data.get('repository_name', 'pallets/click')} feature opportunities.",
        badge_text=f"{len(tasks)} / 5 VALIDATED" if tasks else "UNAVAILABLE",
        badge_tone="passed" if div_passed else "warning",
    )

    if not require_artifact(tasks_res, "Phase 3 generated_tasks.json"):
        return

    gen_meta = tasks_data.get("generation_metadata", {})
    task_scores = qual_data.get("task_scores", [])
    score_by_id = {s.get("task_id"): s for s in task_scores}

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("TASKS GENERATED", tasks_data.get("task_count", len(tasks)), f"Mode: {gen_meta.get('mode', 'N/A')}", icon="sparkle", accent="#818CF8")
    with c2:
        mean_q = qual_data.get("mean_overall_score")
        render_kpi_card(
            "MEAN QUALITY SCORE",
            f"{mean_q:.2f}/10" if isinstance(mean_q, (int, float)) else None,
            f"Provider: {gen_meta.get('provider', 'N/A')}",
            icon="check",
            accent="#22C55E",
        )
    with c3:
        render_kpi_card(
            "MAX PAIRWISE OVERLAP",
            diversity.get("max_pair_overlap"),
            f"Threshold < {diversity.get('overlap_threshold', 'N/A')}",
            icon="radar",
            accent="#38BDF8",
        )
    with c4:
        render_kpi_card(
            "MODEL / GENERATOR",
            gen_meta.get("model", "Unavailable"),
            "Pydantic schema validated" if gen_meta.get("response_validated") else "",
            icon="code",
            accent="#38BDF8",
        )

    st.markdown('<div class="ib-section-title">Benchmark Task Cards</div>', unsafe_allow_html=True)
    cols = st.columns(2)
    for idx, t in enumerate(tasks):
        tid = t.get("task_id", "")
        sc = score_by_id.get(tid, {})
        q_val = sc.get("overall_score", "N/A")
        nov = sc.get("feature_novelty", {}).get("score", "N/A")
        comp = str(t.get("estimated_implementation_complexity", "unknown"))
        mods = html.escape(", ".join(t.get("relevant_source_modules", [])))
        with cols[idx % 2]:
            st.markdown(
                f'<article class="ib-card">'
                f'<div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:0.5rem; margin-bottom:0.5rem;">'
                f'<div>'
                f'<div class="ib-card-title" style="margin-bottom:0.15rem;">{html.escape(str(t.get("feature_title", "")))}</div>'
                f'<code style="color:#38BDF8; font-size:0.75rem;">{html.escape(tid)}</code>'
                f'</div>'
                f'<div style="display:flex; gap:0.35rem; flex-wrap:wrap;">'
                f'{status_badge_html(comp, tone="info")}'
                f'{status_badge_html(f"Quality {q_val}", tone="passed", dot=True)}'
                f'</div></div>'
                f'<div class="ib-card-sub">{html.escape(str(t.get("problem_statement", ""))[:210])}...</div>'
                f'<div style="margin-top:0.75rem; padding-top:0.6rem; border-top:1px solid #1E293B; font-size:0.74rem; color:#94A3B8; display:flex; justify-content:space-between; flex-wrap:wrap; gap:0.4rem;">'
                f'<span><b>Modules:</b> <code style="color:#7BD0FF;">{mods}</code></span>'
                f'<span><b>Novelty:</b> {html.escape(str(nov))}/10 &middot; {len(t.get("functional_requirements", []))} Reqs &middot; {len(t.get("acceptance_criteria", []))} AC</span>'
                f'</div></article>',
                unsafe_allow_html=True,
            )

    if task_scores or diversity:
        col_l, col_r = st.columns([1.25, 1.0])
        with col_l:
            st.plotly_chart(chart_task_quality_scores(task_scores), width="stretch")
        with col_r:
            st.markdown('<div class="ib-section-title">Pairwise Diversity Matrix</div>', unsafe_allow_html=True)
            pairs = diversity.get("pairwise_comparisons", [])
            if pairs:
                render_dataframe(pd.DataFrame(pairs), height=320)
            else:
                st.json(diversity)

    st.markdown('<div class="ib-section-title">Interactive Task Specification Inspector</div>', unsafe_allow_html=True)
    task_ids = [t.get("task_id", "") for t in tasks if t.get("task_id")]
    if not task_ids:
        return

    selected_id = st.selectbox("Select task specification", task_ids, key="task_gen_select")
    task = next((t for t in tasks if t.get("task_id") == selected_id), None)
    if not task:
        return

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

    with st.expander("Architecture Impact, API Changes, Novelty & Testability"):
        st.markdown("**API Changes Summary:** " + str(task.get("api_changes_summary", "")))
        st.markdown("**Internal Architecture Impact:** " + str(task.get("internal_architecture_impact", "")))
        st.markdown("**Testability Assessment:** " + str(task.get("testability_assessment", "")))
        st.markdown("**Novelty Evidence:** " + str(task.get("novelty_evidence", "")))
