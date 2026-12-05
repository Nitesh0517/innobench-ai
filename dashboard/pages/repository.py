"""Page 2: Repository Intelligence."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard.components.charts import chart_file_categories
from dashboard.components.charts import chart_source_modules_loc
from dashboard.components.metrics import render_hero
from dashboard.components.metrics import render_kpi_card
from dashboard.components.metrics import require_artifact
from dashboard.components.tables import render_dataframe
from dashboard.services.data_loader import BenchmarkSnapshot


def render(snapshot: BenchmarkSnapshot) -> None:
    """Render Phase 2 repository intelligence from analysis_report & manifest."""
    render_hero(
        "Repository Intelligence",
        "Automated AST, dependency, architecture, and test inventory analysis of pallets/click",
    )

    analysis_res = snapshot.artifacts["analysis_report"]
    manifest_res = snapshot.artifacts["repository_manifest"]
    baseline_res = snapshot.artifacts["baseline_report"]

    if not require_artifact(analysis_res, "Phase 2 analysis_report.json"):
        return

    analysis = analysis_res.data
    stats = analysis.get("summary_statistics", {})
    base_commit = analysis.get("base_commit", {})
    deps = analysis.get("dependencies", {})
    test_inv = analysis.get("test_inventory", {})
    struct = analysis.get("project_structure", {})

    # Metadata bar
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Repository", analysis.get("repository_name", "Unknown"), analysis.get("repository_language", ""))
    with c2:
        tags = ", ".join(base_commit.get("tags", [])) or "Pinned Commit"
        render_kpi_card("Base Commit", base_commit.get("short_hash", "N/A"), tags)
    with c3:
        render_kpi_card("Requires Python", deps.get("requires_python", "N/A"), deps.get("build_backend", ""))
    with c4:
        bt = baseline_res.data.get("baseline_tests", {}) if baseline_res.is_ok else {}
        render_kpi_card(
            "Baseline Tests",
            f"{bt.get('passed', 'N/A')} passed" if bt else "N/A",
            f"Exit code {bt.get('exit_code', 'N/A')}" if bt else "",
        )

    # AST & Test Statistics
    st.markdown('<div class="ib-section-title">AST & Codebase Metrics</div>', unsafe_allow_html=True)
    m1, m2, m3, m4, m5 = st.columns(5)
    with m1:
        render_kpi_card("Source Modules", stats.get("source_python_files", 0), struct.get("layout_style", ""))
    with m2:
        render_kpi_card("Total Source LOC", f"{stats.get('total_source_lines', 0):,}")
    with m3:
        render_kpi_card("Classes Extracted", stats.get("total_classes", 0), f"{stats.get('total_methods', 0)} methods")
    with m4:
        render_kpi_card("Top-Level Functions", stats.get("total_top_level_functions", 0))
    with m5:
        render_kpi_card(
            "Static Test Cases",
            stats.get("total_test_cases_static", 0),
            f"{stats.get('test_python_files', 0)} test files / {stats.get('total_fixtures', 0)} fixtures",
        )

    # Charts
    col_l, col_r = st.columns(2)
    with col_l:
        if require_artifact(manifest_res, "repository_manifest.json"):
            cat_counts = manifest_res.data.get("category_counts", {})
            st.plotly_chart(chart_file_categories(cat_counts), use_container_width=True)
    with col_r:
        classes_funcs = analysis.get("classes_and_functions", [])
        st.plotly_chart(chart_source_modules_loc(classes_funcs), use_container_width=True)

    # Tabs for detailed inspection
    tabs = st.tabs(
        [
            "Extracted Features",
            "Candidate Opportunities",
            "Module Relationships",
            "Dependencies & Structure",
            "Test Inventory",
        ]
    )

    with tabs[0]:
        feats = analysis.get("existing_features", [])
        if feats:
            feat_rows = [
                {
                    "Category ID": f.get("category_id"),
                    "Feature Name": f.get("name"),
                    "Modules": ", ".join(f.get("source_modules", [])),
                    "Key Classes": ", ".join(f.get("key_classes", [])[:5]),
                    "Test Files": ", ".join(f.get("related_test_files", [])[:4]),
                    "Summary": f.get("summary", ""),
                }
                for f in feats
            ]
            render_dataframe(pd.DataFrame(feat_rows), height=380)
        else:
            st.info("No extracted features present in analysis_report.json.")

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
            render_dataframe(pd.DataFrame(opp_rows), height=280)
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
            render_dataframe(pd.DataFrame(internal_rows), height=320)
        with c_b:
            st.subheader("Class Inheritance Graph")
            inh_rows = rel.get("inheritance_edges", [])
            if inh_rows:
                render_dataframe(pd.DataFrame(inh_rows), height=320)
            else:
                st.info("No inheritance edges recorded.")

    with tabs[3]:
        c_d1, c_d2 = st.columns(2)
        with c_d1:
            st.subheader("Package & Dependency Metadata")
            st.json(
                {
                    "project_name": deps.get("project_name"),
                    "project_version": deps.get("project_version"),
                    "requires_python": deps.get("requires_python"),
                    "build_backend": deps.get("build_backend"),
                    "runtime_dependencies": deps.get("runtime_dependencies", []),
                    "dependency_groups": deps.get("dependency_groups", {}),
                    "configured_tools": deps.get("configured_tools", []),
                }
            )
        with c_d2:
            st.subheader("Project Directory Structure")
            st.json(struct)

    with tabs[4]:
        st.caption(test_inv.get("coverage_note", ""))
        src_map = test_inv.get("source_to_test_map", {})
        if isinstance(src_map, dict) and src_map:
            map_rows = [
                {"Source Module": k, "Mapped Test Files": ", ".join(v) if isinstance(v, list) else str(v)}
                for k, v in sorted(src_map.items())
            ]
            render_dataframe(pd.DataFrame(map_rows), height=320)
        else:
            st.json(test_inv)
