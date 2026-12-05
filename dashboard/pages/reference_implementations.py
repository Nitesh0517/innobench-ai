"""Page 4: Reference Implementations (Evaluator-Only)."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from dashboard.components.metrics import render_hero
from dashboard.components.metrics import render_kpi_card
from dashboard.components.metrics import status_badge_html
from dashboard.components.tables import render_dataframe
from dashboard.services.data_loader import BenchmarkSnapshot


def render(snapshot: BenchmarkSnapshot) -> None:
    """Render Phase 4 reference implementations (evaluator-only section)."""
    render_hero(
        "Reference Implementations",
        "Verified baseline-compatible reference patches, implementation plans, and regression checks",
    )

    st.markdown(
        """
        <div class="ib-evaluator-banner">
          <b>EVALUATOR-ONLY ARTIFACTS:</b> Reference implementations and patches shown on this page
          are strictly reserved for Harbor Oracle verification and benchmark auditing. They are
          <b>never</b> included in public task instructions (<code>instruction.md</code>) or agent-visible containers.
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not snapshot.per_task_refs:
        st.warning("No Phase 4 reference implementation directories found.")
        return

    summary_rows = []
    passed_count = 0
    total_lines_added = 0
    for tid, bundle in snapshot.per_task_refs.items():
        pm = bundle["patch_metadata"].data if bundle["patch_metadata"].is_ok else {}
        vr = bundle["validation_report"].data if bundle["validation_report"].is_ok else {}
        reg = vr.get("regression_tests", {})
        status = vr.get("validation_status", "unavailable")
        if status == "passed":
            passed_count += 1
        lines_added = int(pm.get("lines_added", 0)) if pm else 0
        total_lines_added += lines_added
        summary_rows.append(
            {
                "Task ID": tid,
                "Validation Status": status,
                "Clean Apply": pm.get("applies_cleanly_to_baseline"),
                "Syntax Check": vr.get("syntax_check_passed"),
                "Import Compat": vr.get("import_compatibility_passed"),
                "Modified Files": ", ".join(pm.get("modified_files", [])),
                "Lines Added": lines_added,
                "Regression Passed": reg.get("passed"),
                "Regression Failed": reg.get("failed"),
            }
        )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Reference Patches", len(snapshot.per_task_refs))
    with c2:
        render_kpi_card("Validated Patches", f"{passed_count} / {len(snapshot.per_task_refs)}")
    with c3:
        render_kpi_card("Total Lines Added", total_lines_added)
    with c4:
        all_clean = all(
            b["patch_metadata"].is_ok and b["patch_metadata"].data.get("applies_cleanly_to_baseline")
            for b in snapshot.per_task_refs.values()
        )
        render_kpi_card("Baseline Git Clean Apply", "YES (5/5)" if all_clean else "Check Details")

    st.markdown('<div class="ib-section-title">Reference Patch Matrix</div>', unsafe_allow_html=True)
    render_dataframe(pd.DataFrame(summary_rows), height=230)

    # Task Inspector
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

    vr_data = vr_res.data if vr_res.is_ok else {}
    status_str = vr_data.get("validation_status", "unavailable")
    st.markdown(
        f"**Task:** `{html.escape(selected_id)}` &nbsp; {status_badge_html(status_str)}",
        unsafe_allow_html=True,
    )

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
                st.json(vr_data.get("regression_tests", {}))
            with c_right:
                st.subheader("Quality Review")
                st.json(vr_data.get("quality_review", {}))
            st.markdown(
                f"**Baseline Git Clean:** `{vr_data.get('baseline_git_clean')}` | "
                f"**Unrelated Files Modified:** `{vr_data.get('unrelated_files_modified')}` | "
                f"**Failed Checks:** `{vr_data.get('failed_checks')}`"
            )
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
                label=f"Download {selected_id}/solution.patch",
                data=patch_res.data,
                file_name=f"{selected_id}_solution.patch",
                mime="text/x-diff",
                key=f"dl_patch_{selected_id}",
            )
            st.code(patch_res.data, language="diff")
        else:
            st.warning(patch_res.error or "Patch file unavailable.")
