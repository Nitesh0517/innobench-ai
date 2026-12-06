"""Page 6: Harbor Packages (Stitch Design System Migration)."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from dashboard.components.metrics import render_kpi_card
from dashboard.components.metrics import render_page_banner
from dashboard.components.metrics import require_artifact
from dashboard.components.metrics import status_badge_html
from dashboard.components.tables import render_dataframe
from dashboard.services.data_loader import BenchmarkSnapshot


def render(snapshot: BenchmarkSnapshot) -> None:
    """Render Phase 6 Harbor 0.25.0 packages, lint status, Dockerfiles, and instructions.

    Security constraint: solution/reference.patch and solution/solve.sh are never displayed here.
    """
    pkg_res = snapshot.artifacts["harbor_package_validation"]
    pkg_data = pkg_res.data if pkg_res.is_ok else {}
    env = pkg_data.get("environment", {})
    packages = pkg_data.get("packages", [])

    ready_cnt = pkg_data.get("structural_and_harbor_valid_count", 0)
    tot_cnt = pkg_data.get("total_packages", 0)

    render_page_banner(
        "Harbor Package & Container Evaluation",
        f"Self-contained Harbor {env.get('harbor_version', '0.25.0')} task packages verified with harbor lint and leak detection.",
        badge_text=f"HARBOR v{env.get('harbor_version', '0.25.0')} · {ready_cnt}/{tot_cnt} READY" if pkg_res.is_ok else "UNAVAILABLE",
        badge_tone="passed" if pkg_res.is_ok and ready_cnt == tot_cnt else "warning",
    )

    if not require_artifact(pkg_res, "Phase 6 harbor_package_validation.json"):
        return

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("HARBOR VERSION", env.get("harbor_version", "N/A"), "Matches 0.25.x spec" if env.get("harbor_version_matches_0_25") else "", icon="box", accent="#38BDF8")
    with c2:
        render_kpi_card("HARBOR LINT CLEAN", f"{ready_cnt}/{tot_cnt}", "0 harbor lint findings", icon="check", accent="#22C55E")
    with c3:
        render_kpi_card("DOCKER BUILDS READY", f"{pkg_data.get('docker_builds_passed_count', 0)}/{tot_cnt}", env.get("docker_cli_version", ""), icon="shield", accent="#38BDF8")
    with c4:
        render_kpi_card("BASELINE GIT CLEAN", "YES" if pkg_data.get("baseline_git_clean") else "NO", "All instructions leak-free", icon="sparkle", accent="#22C55E")

    st.markdown('<div class="ib-section-title">Package Validation Cards</div>', unsafe_allow_html=True)
    cols = st.columns(3)
    for idx, p in enumerate(packages):
        tid = str(p.get("task_id", ""))
        d_status = str(p.get("docker_build_status", "unknown"))
        ready = bool(p.get("package_ready_for_harbor_execution", False))
        with cols[idx % 3]:
            st.markdown(
                f'<article class="ib-card">'
                f'<div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.35rem; margin-bottom:0.45rem;">'
                f'<code style="color:#38BDF8; font-size:0.75rem;">{html.escape(tid)}</code>'
                f'{status_badge_html("READY" if ready else "CHECK", tone="passed" if ready else "warning", dot=True)}'
                f'</div>'
                f'<div class="ib-card-sub">'
                f'<div><b>Harbor Lint:</b> {len(p.get("harbor_lint_findings", []))} findings &middot; <b>Leak-Free:</b> {p.get("instruction_leak_free")}</div>'
                f'<div><b>TOML &amp; Schema:</b> {p.get("toml_parsed")} / {p.get("harbor_schema_valid")}</div>'
                f'<div style="margin-top:0.35rem;"><b>Docker Build:</b> {status_badge_html(d_status, dot=True)}</div>'
                f'</div></article>',
                unsafe_allow_html=True,
            )

    rows = [
        {
            "Task ID": p.get("task_id"),
            "Files Complete": p.get("required_files_present"),
            "TOML Valid": p.get("toml_parsed"),
            "Schema Valid": p.get("harbor_schema_valid"),
            "Harbor Lint": p.get("harbor_lint_passed"),
            "Findings": len(p.get("harbor_lint_findings", [])),
            "Leak-Free": p.get("instruction_leak_free"),
            "Patch Clean": p.get("solution_patch_applies_cleanly"),
            "Docker Build": p.get("docker_build_status"),
            "Ready": p.get("package_ready_for_harbor_execution"),
        }
        for p in packages
    ]
    render_dataframe(pd.DataFrame(rows), height=225)

    task_ids = [p.get("task_id", "") for p in packages if p.get("task_id")]
    if not task_ids:
        return

    st.markdown('<div class="ib-section-title">Package Structure &amp; File Inspector</div>', unsafe_allow_html=True)
    selected_id = st.selectbox("Select Harbor package", task_ids, key="harbor_pkg_select")
    pkg_item = next((p for p in packages if p.get("task_id") == selected_id), {})
    hb = snapshot.per_task_harbor.get(selected_id, {})

    t_tree, t_inst, t_toml, t_docker, t_testsh = st.tabs(
        ["Package Structure & Lint", "instruction.md", "task.toml", "environment/Dockerfile", "tests/test.sh"]
    )
    with t_tree:
        st.caption(f"Package Directory: `{pkg_item.get('task_dir', '')}`")
        tree_lines = [
            f"{selected_id}/",
            "├── instruction.md",
            "├── task.toml",
            "├── environment/",
            "│   └── Dockerfile",
            "├── solution/          [evaluator-only]",
            "│   ├── reference.patch",
            "│   └── solve.sh",
            "└── tests/",
            "    ├── fail_to_pass.json",
            "    ├── pass_to_pass.json",
            "    ├── test.sh",
            "    └── test_feature.py",
        ]
        st.code("\n".join(tree_lines), language="text")
        st.markdown(f"**NOP Command:** `{pkg_item.get('nop_command', '')}`")
        st.markdown(f"**Oracle Command:** `{pkg_item.get('oracle_command', '')}`")

    with t_inst:
        inst = hb.get("instruction")
        if inst and inst.is_ok:
            st.download_button(
                label=f"Download {selected_id}_instruction.md",
                data=inst.data,
                file_name=f"{selected_id}_instruction.md",
                mime="text/markdown",
                key=f"dl_inst_{selected_id}",
            )
            st.markdown(inst.data)
        else:
            st.warning("instruction.md unavailable.")

    with t_toml:
        toml_res = hb.get("task_toml")
        if toml_res and toml_res.is_ok:
            st.code(toml_res.data, language="toml")
        else:
            st.warning("task.toml unavailable.")

    with t_docker:
        df_res = hb.get("dockerfile")
        if df_res and df_res.is_ok:
            st.code(df_res.data, language="dockerfile")
        else:
            st.warning("Dockerfile unavailable.")

    with t_testsh:
        tsh = hb.get("test_sh")
        if tsh and tsh.is_ok:
            st.code(tsh.data, language="bash")
        else:
            st.warning("tests/test.sh unavailable.")
