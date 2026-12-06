"""Page 2: Repository Intelligence (Stitch Design System Migration)."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from dashboard.components.charts import chart_file_categories
from dashboard.components.charts import chart_source_modules_loc
from dashboard.components.metrics import render_kpi_card
from dashboard.components.metrics import render_page_banner
from dashboard.components.metrics import render_repo_bar
from dashboard.components.metrics import require_artifact
from dashboard.components.metrics import status_badge_html
from dashboard.components.tables import render_dataframe
from dashboard.services.data_loader import BenchmarkSnapshot


def render(snapshot: BenchmarkSnapshot) -> None:
    """Render Phase 2 repository intelligence in Stitch layout using real analysis outputs."""
    analysis_res = snapshot.artifacts["analysis_report"]
    manifest_res = snapshot.artifacts["repository_manifest"]
    baseline_res = snapshot.artifacts["baseline_report"]

    analysis = analysis_res.data if analysis_res.is_ok else {}
    parse_errs = len(analysis.get("parse_errors", [])) if analysis else "?"
    repo_label = str(analysis.get("repository_name", "pallets/click"))

    render_page_banner(
        "Repository Intelligence",
        f"Static AST topology, module dependency graph, and feature opportunity discovery for {repo_label}.",
        badge_text=f"AST Parse: {parse_errs} Errors" if analysis_res.is_ok else "Unavailable",
        badge_tone="info" if analysis_res.is_ok else "warning",
    )

    if not require_artifact(analysis_res, "Phase 2 analysis_report.json"):
        return

    stats = analysis.get("summary_statistics", {})
    base_commit = analysis.get("base_commit", {})
    deps = analysis.get("dependencies", {})
    test_inv = analysis.get("test_inventory", {})
    struct = analysis.get("project_structure", {})
    bt = baseline_res.data.get("baseline_tests", {}) if baseline_res.is_ok else {}

    render_repo_bar(
        [
            ("REPOSITORY", repo_label),
            ("BASE COMMIT", str(base_commit.get("commit_hash", "N/A"))),
            ("REQUIRES PYTHON", str(deps.get("requires_python", "N/A"))),
            ("BASELINE TESTS", f"{bt.get('passed', 'N/A')} passed (exit {bt.get('exit_code', 'N/A')})" if bt else "N/A"),
        ]
    )

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        render_kpi_card("FILES SCANNED", stats.get("total_files_scanned", 0), f"{stats.get('source_python_files', 0)} source · {stats.get('test_python_files', 0)} test files", icon="folder", accent="#38BDF8")
    with m2:
        render_kpi_card("SOURCE LINES", f"{stats.get('total_source_lines', 0):,}", f"{stats.get('total_top_level_functions', 0)} top-level functions", icon="code", accent="#38BDF8")
    with m3:
        render_kpi_card("CLASSES EXTRACTED", stats.get("total_classes", 0), f"{stats.get('total_methods', 0)} class methods parsed", icon="hub", accent="#818CF8")
    with m4:
        render_kpi_card(
            "STATIC TEST CASES",
            stats.get("total_test_cases_static", 0),
            f"{stats.get('test_python_files', 0)} test modules · {stats.get('total_fixtures', 0)} fixtures",
            icon="check",
            accent="#22C55E",
        )

    col_l, col_r = st.columns(2)
    with col_l:
        if require_artifact(manifest_res, "repository_manifest.json"):
            st.plotly_chart(chart_file_categories(manifest_res.data.get("category_counts", {})), width="stretch")
    with col_r:
        st.plotly_chart(chart_source_modules_loc(analysis.get("classes_and_functions", [])), width="stretch")

    tabs = st.tabs(
        [
            "Extracted Features",
            "Discovered Opportunities",
            "Module Relationships",
            "Dependency Analytics",
            "Test Inventory",
        ]
    )

    with tabs[0]:
        feats = analysis.get("existing_features", [])
        if feats:
            cols = st.columns(3)
            for idx, feat in enumerate(feats):
                with cols[idx % 3]:
                    mods = html.escape(", ".join(feat.get("source_modules", [])))
                    cls_str = html.escape(", ".join(feat.get("key_classes", [])[:4]) or "Module helpers")
                    st.markdown(
                        f'<article class="ib-card">'
                        f'<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.35rem;">'
                        f'<span style="font-family:var(--font-mono); font-size:0.71rem; color:#38BDF8;">{html.escape(str(feat.get("category_id", "")))}</span>'
                        f'{status_badge_html("MAPPED", tone="info")}'
                        f'</div>'
                        f'<div class="ib-card-title">{html.escape(str(feat.get("name", "")))}</div>'
                        f'<div class="ib-card-sub">{html.escape(str(feat.get("summary", "")))}</div>'
                        f'<div style="margin-top:0.6rem; padding-top:0.5rem; border-top:1px solid #1E293B; font-size:0.73rem; color:#94A3B8;">'
                        f'<div><b>Modules:</b> <code style="color:#7BD0FF;">{mods}</code></div>'
                        f'<div><b>Symbols:</b> {cls_str}</div>'
                        f'</div></article>',
                        unsafe_allow_html=True,
                    )
        else:
            st.info("No extracted features present.")

    with tabs[1]:
        opps = analysis.get("feature_opportunities", [])
        val_res = snapshot.artifacts["opportunities_validated"]
        if opps:
            opp_rows = [
                {
                    "Opportunity ID": o.get("opportunity_id"),
                    "Feature Name": o.get("feature_name"),
                    "Feasibility": o.get("technical_feasibility"),
                    "Modules": ", ".join(o.get("relevant_source_modules", [])),
                    "Proposed Behavior": o.get("proposed_new_behavior", ""),
                }
                for o in opps
            ]
            render_dataframe(pd.DataFrame(opp_rows), height=300)
        if val_res.is_ok:
            st.caption(
                f"Validated Opportunities: {val_res.data.get('accepted_count', 0)} accepted, "
                f"{val_res.data.get('rejected_count', 0)} rejected out of {val_res.data.get('total_evaluated', 0)}."
            )

    with tabs[2]:
        rel = analysis.get("module_relationships", {})
        c_a, c_b = st.columns(2)
        with c_a:
            st.subheader("Internal Module Imports")
            internal_rows = [
                {"Module": mod, "Imports From": ", ".join(targets) or "(none)"}
                for mod, targets in sorted(rel.get("internal_imports", {}).items())
            ]
            render_dataframe(pd.DataFrame(internal_rows), height=340)
        with c_b:
            st.subheader("Class Inheritance Graph")
            inh_rows = rel.get("inheritance_edges", [])
            if inh_rows:
                render_dataframe(pd.DataFrame(inh_rows), height=340)
            else:
                st.info("No inheritance edges recorded.")

    with tabs[3]:
        d1, d2, d3 = st.columns(3)
        with d1:
            render_kpi_card("BUILD BACKEND", deps.get("build_backend", "N/A"), deps.get("project_name", ""), icon="box", accent="#38BDF8")
        with d2:
            rt = deps.get("runtime_dependencies", [])
            render_kpi_card("RUNTIME DEPS", len(rt), "Zero third-party runtime deps" if not rt else ", ".join(rt), icon="shield", accent="#22C55E")
        with d3:
            tools = deps.get("configured_tools", [])
            render_kpi_card("DEV TOOLCHAIN", len(tools), ", ".join(tools[:4]), icon="code", accent="#818CF8")
        c_d1, c_d2 = st.columns(2)
        with c_d1:
            st.json(
                {
                    "project_name": deps.get("project_name"),
                    "project_version": deps.get("project_version"),
                    "requires_python": deps.get("requires_python"),
                    "dependency_groups": deps.get("dependency_groups", {}),
                    "configured_tools": tools,
                }
            )
        with c_d2:
            st.json(struct)

    with tabs[4]:
        st.caption(test_inv.get("coverage_note", ""))
        src_map = test_inv.get("source_to_test_map", {})
        if isinstance(src_map, dict) and src_map:
            map_rows = [
                {"Source Module": k, "Mapped Test Files": ", ".join(v) if isinstance(v, list) else str(v)}
                for k, v in sorted(src_map.items())
            ]
            render_dataframe(pd.DataFrame(map_rows), height=340)
        else:
            st.json(test_inv)
