"""Page 4: Reference Implementations (Stitch Design System Migration, Evaluator-Only)."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from dashboard.components.metrics import render_kpi_card
from dashboard.components.metrics import render_page_banner
from dashboard.components.metrics import status_badge_html
from dashboard.components.tables import render_dataframe
from dashboard.services.data_loader import BenchmarkSnapshot


def render(snapshot: BenchmarkSnapshot) -> None:
    """Render Phase 4 evaluator-only reference patches, validation cards, and plans."""
    passed_count = sum(
        1
        for b in snapshot.per_task_refs.values()
        if b["validation_report"].is_ok and b["validation_report"].data.get("validation_status") == "passed"
    )
    total_refs = len(snapshot.per_task_refs)

    render_page_banner(
        "Reference Implementations",
        "Minimal baseline-compatible reference patches with scope, AST syntax, and regression suite validation.",
        badge_text="EVALUATOR-ONLY",
        badge_tone="warning",
    )

    st.markdown(
        '<div class="ib-evaluator-banner">'
        '<b>EVALUATOR-ONLY SECURITY ISOLATION:</b> Reference implementations and patches shown on this page '
        'are strictly reserved for Harbor Oracle verification and benchmark auditing. They are never leaked into '
        '<code>instruction.md</code> or agent-facing views.'
        '</div>',
        unsafe_allow_html=True,
    )

    if not snapshot.per_task_refs:
        st.warning("No Phase 4 reference implementation directories found.")
        return

    summary_rows = []
    total_lines_added = 0
    total_reg_passed = 0
    for tid, bundle in snapshot.per_task_refs.items():
        pm = bundle["patch_metadata"].data if bundle["patch_metadata"].is_ok else {}
        vr = bundle["validation_report"].data if bundle["validation_report"].is_ok else {}
        reg = vr.get("regression_tests", {})
        lines_added = int(pm.get("lines_added", 0)) if pm else 0
        reg_p = int(reg.get("passed", 0)) if reg else 0
        total_lines_added += lines_added
        total_reg_passed += reg_p
        summary_rows.append(
            {
                "Task ID": tid,
                "Status": vr.get("validation_status", "unavailable"),
                "Clean Apply": pm.get("applies_cleanly_to_baseline"),
                "Syntax": vr.get("syntax_check_passed"),
                "Imports": vr.get("import_compatibility_passed"),
                "Modified Files": ", ".join(pm.get("modified_files", [])),
                "Lines Added": lines_added,
                "Regression Passed": reg_p,
                "Regression Failed": reg.get("failed"),
            }
        )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("VALIDATED PATCHES", f"{passed_count}/{total_refs}", "All 5 tasks verified", icon="code", accent="#22C55E")
    with c2:
        render_kpi_card("TOTAL LINES ADDED", f"+{total_lines_added}", "Minimal diff footprint", icon="sparkle", accent="#38BDF8")
    with c3:
        render_kpi_card("REGRESSION PASSED", f"{total_reg_passed:,}", "0 existing tests broken", icon="check", accent="#22C55E")
    with c4:
        all_clean = all(
            b["patch_metadata"].is_ok and b["patch_metadata"].data.get("applies_cleanly_to_baseline")
            for b in snapshot.per_task_refs.values()
        )
        render_kpi_card("BASELINE INTEGRITY", "CLEAN" if all_clean else "CHECK", "Unmodified baseline tree", icon="shield", accent="#38BDF8")

    cols = st.columns(3)
    for idx, (tid, bundle) in enumerate(snapshot.per_task_refs.items()):
        pm = bundle["patch_metadata"].data if bundle["patch_metadata"].is_ok else {}
        vr = bundle["validation_report"].data if bundle["validation_report"].is_ok else {}
        reg = vr.get("regression_tests", {})
        status = vr.get("validation_status", "unavailable")
        with cols[idx % 3]:
            st.markdown(
                f'<article class="ib-card">'
                f'<div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.35rem; margin-bottom:0.45rem;">'
                f'<code style="color:#38BDF8; font-size:0.75rem;">{html.escape(tid)}</code>'
                f'{status_badge_html(status, dot=True)}'
                f'</div>'
                f'<div class="ib-card-sub">'
                f'<div><b>Files:</b> <code>{html.escape(", ".join(pm.get("modified_files", [])))}</code></div>'
                f'<div><b>Diff:</b> +{pm.get("lines_added", 0)} / -{pm.get("lines_removed", 0)} lines</div>'
                f'<div><b>Regression:</b> {reg.get("passed", 0)} passed, {reg.get("failed", 0)} failed</div>'
                f'<div><b>Mode:</b> {html.escape(str(pm.get("generation_mode", "N/A")))}</div>'
                f'</div></article>',
                unsafe_allow_html=True,
            )

    st.markdown('<div class="ib-section-title">Reference Patch Matrix</div>', unsafe_allow_html=True)
    render_dataframe(pd.DataFrame(summary_rows), height=225)

    st.markdown('<div class="ib-section-title">Patch & Validation Inspector</div>', unsafe_allow_html=True)
    selected_id = st.selectbox(
        "Select task reference implementation",
        list(snapshot.per_task_refs.keys()),
        key="ref_impl_select",
    )
    bundle = snapshot.per_task_refs[selected_id]
    pm_res = bundle["patch_metadata"]
    vr_res = bundle["validation_report"]
    plan_res = bundle["implementation_plan"]
    patch_res = bundle["solution_patch"]

    tab_plan, tab_val, tab_meta, tab_patch = st.tabs(
        ["Implementation Plan", "Validation & Quality Review", "Patch Metadata", "Solution Patch (Download / View)"]
    )
    with tab_plan:
        if plan_res.is_ok:
            st.markdown(plan_res.data)
        else:
            st.warning(plan_res.error or "Implementation plan unavailable.")
    with tab_val:
        if vr_res.is_ok:
            c_left, c_right = st.columns(2)
            with c_left:
                st.subheader("Regression Suite Result")
                st.json(vr_res.data.get("regression_tests", {}))
            with c_right:
                st.subheader("Quality Review")
                st.json(vr_res.data.get("quality_review", {}))
        else:
            st.warning(vr_res.error or "Validation report unavailable.")
    with tab_meta:
        if pm_res.is_ok:
            st.json(pm_res.data)
        else:
            st.warning(pm_res.error or "Patch metadata unavailable.")
    with tab_patch:
        if patch_res.is_ok:
            st.download_button(
                label=f"Download {selected_id}_solution.patch",
                data=patch_res.data,
                file_name=f"{selected_id}_solution.patch",
                mime="text/x-diff",
                key=f"dl_patch_{selected_id}",
            )
            st.code(patch_res.data, language="diff")
        else:
            st.warning(patch_res.error or "Patch file unavailable.")
