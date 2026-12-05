"""Page 6: Harbor Packages."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard.components.metrics import render_hero
from dashboard.components.metrics import render_kpi_card
from dashboard.components.metrics import require_artifact
from dashboard.components.tables import render_dataframe
from dashboard.services.data_loader import BenchmarkSnapshot


def render(snapshot: BenchmarkSnapshot) -> None:
    """Render Phase 6 Harbor 0.25.x package validation, structure, and instructions.

    Security note: does NOT expose solution/reference.patch or solution/solve.sh contents here.
    """
    render_hero(
        "Harbor Packages",
        "Harbor 0.25.x task package verification, lint results, Dockerfile, and instruction inspection",
    )

    pkg_res = snapshot.artifacts["harbor_package_validation"]
    if not require_artifact(pkg_res, "Phase 6 harbor_package_validation.json"):
        return

    pkg_data = pkg_res.data
    env = pkg_data.get("environment", {})
    packages = pkg_data.get("packages", [])

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Harbor Version", env.get("harbor_version", "N/A"), "Matches 0.25.x" if env.get("harbor_version_matches_0_25") else "")
    with c2:
        render_kpi_card("Structural & Lint Valid", f"{pkg_data.get('structural_and_harbor_valid_count', 0)} / {pkg_data.get('total_packages', 0)}")
    with c3:
        render_kpi_card("Docker Builds Ready", f"{pkg_data.get('docker_builds_passed_count', 0)} / {pkg_data.get('total_packages', 0)}")
    with c4:
        render_kpi_card("Baseline Git Clean", "YES" if pkg_data.get("baseline_git_clean") else "NO", env.get("docker_cli_version", ""))

    # Validation Matrix
    st.markdown('<div class="ib-section-title">Harbor 0.25.x Package Matrix</div>', unsafe_allow_html=True)
    rows = []
    for p in packages:
        rows.append(
            {
                "Task ID": p.get("task_id"),
                "Required Files": p.get("required_files_present"),
                "TOML Parsed": p.get("toml_parsed"),
                "Harbor Schema": p.get("harbor_schema_valid"),
                "Harbor Lint": p.get("harbor_lint_passed"),
                "Lint Findings": len(p.get("harbor_lint_findings", [])),
                "Leak-Free Instruction": p.get("instruction_leak_free"),
                "Patch Applies": p.get("solution_patch_applies_cleanly"),
                "Docker Build": p.get("docker_build_status"),
                "Ready": p.get("package_ready_for_harbor_execution"),
            }
        )
    render_dataframe(pd.DataFrame(rows), height=230)

    # Package File Inspector (agent-visible specs only; solution files intentionally omitted)
    task_ids = [p.get("task_id", "") for p in packages if p.get("task_id")]
    if not task_ids:
        return

    st.markdown('<div class="ib-section-title">Harbor Package Inspector</div>', unsafe_allow_html=True)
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
        st.markdown("**Lint Findings:** " + ("None (0 findings)" if not pkg_item.get("harbor_lint_findings") else str(pkg_item.get("harbor_lint_findings"))))

    with t_inst:
        inst = hb.get("instruction")
        if inst and inst.is_ok:
            st.download_button(
                label=f"Download {selected_id}/instruction.md",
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
