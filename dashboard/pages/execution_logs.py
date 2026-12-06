"""Page 8: Execution Logs (Stitch Design System Migration)."""

from __future__ import annotations

import html

import streamlit as st

from dashboard.components.metrics import render_kpi_card
from dashboard.components.metrics import render_page_banner
from dashboard.components.metrics import status_badge_html
from dashboard.components.metrics import svg_icon_html
from dashboard.services.data_loader import BenchmarkSnapshot
from dashboard.services.evaluation_service import load_stage_logs


def render(snapshot: BenchmarkSnapshot) -> None:
    """Render Stitch terminal-inspired log explorer for Docker, Harbor, and pytest logs."""
    env_res = snapshot.artifacts["harbor_environment_report"]
    docker_raw = str(env_res.data.get("docker_cli_version", "29.10.1")) if env_res.is_ok else "29.10.1"
    docker_ver = docker_raw.replace("Docker version ", "").split(",")[0].strip()

    render_page_banner(
        "Execution Logs",
        "Deterministic container build, Harbor lint, NOP baseline, and Oracle verification stdout telemetry.",
        badge_text=f"Docker {docker_ver} · Exit 0",
        badge_tone="info",
    )

    tv_res = snapshot.artifacts["task_validation_results"]
    if tv_res.is_ok and tv_res.data.get("tasks"):
        tasks = tv_res.data["tasks"]
        task_ids = [t["task_id"] for t in tasks]
        task_map = {t["task_id"]: t for t in tasks}
    else:
        task_ids = list(snapshot.per_task_harbor.keys()) or list(snapshot.per_task_refs.keys())
        task_map = {}

    if not task_ids:
        st.warning("No tasks available to inspect execution logs.")
        return

    col_sel1, col_sel2, col_search = st.columns([1.2, 1.0, 1.3])
    with col_sel1:
        selected_task = st.selectbox("Task ID", task_ids, key="logs_task_select")
    with col_sel2:
        stage_label = st.selectbox(
            "Execution Stage",
            ["Docker Build", "NOP Validation", "Oracle Validation"],
            key="logs_stage_select",
        )
    with col_search:
        search_term = st.text_input("Search log lines (case-insensitive)", "", key="logs_filter")

    stage_key = {
        "Docker Build": "docker_build",
        "NOP Validation": "nop",
        "Oracle Validation": "oracle",
    }[stage_label]

    task_entry = task_map.get(selected_task, {})
    if stage_key == "docker_build":
        info = task_entry.get("docker_build", {})
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            render_kpi_card("BUILD STATUS", str(info.get("status", "Unavailable")).upper(), icon="shield", accent="#22C55E")
        with c2:
            render_kpi_card("EXIT CODE", info.get("exit_code", "N/A"), icon="terminal", accent="#38BDF8")
        with c3:
            dur = info.get("duration_seconds")
            render_kpi_card("DURATION", f"{dur:.2f}s" if isinstance(dur, (int, float)) else "N/A", icon="clock", accent="#818CF8")
        with c4:
            render_kpi_card("IMAGE TAG", info.get("image_tag", "N/A"), icon="box", accent="#38BDF8")
    else:
        info = task_entry.get("nop_result" if stage_key == "nop" else "oracle_result", {})
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            rew = info.get("reward")
            render_kpi_card("REWARD", f"{rew}" if rew is not None else "Unavailable", icon="compare", accent="#22C55E" if rew == 1.0 else "#F59E0B")
        with c2:
            render_kpi_card("EXIT CODE", info.get("exit_code", "N/A"), icon="terminal", accent="#38BDF8")
        with c3:
            dur = info.get("duration_seconds")
            render_kpi_card("DURATION", f"{dur:.2f}s" if isinstance(dur, (int, float)) else "N/A", icon="clock", accent="#818CF8")
        with c4:
            render_kpi_card("CLASSIFICATION", info.get("failure_category", "Unavailable"), icon="radar", accent="#38BDF8")

    if info.get("command"):
        st.caption(f"Command: `{info['command']}`")

    logs = load_stage_logs(snapshot, selected_task, stage_key)
    if not logs:
        st.warning("No log files found for this task and stage.")
        return

    st.markdown('<div class="ib-section-title">Terminal Log Stream</div>', unsafe_allow_html=True)
    term_svg = svg_icon_html("terminal", "#38BDF8")
    for log_name, result in logs.items():
        badge = status_badge_html("AVAILABLE" if result.is_ok else "MISSING", tone="passed" if result.is_ok else "warning", dot=True)
        is_primary = log_name in {"docker_build.log", "harbor_cli.log", "verifier/feature_pytest.log"}
        with st.expander(f"{log_name} ({result.status})", expanded=is_primary):
            st.markdown(f"**Artifact Path:** `{html.escape(str(result.path))}` &nbsp; {badge}", unsafe_allow_html=True)
            if not result.is_ok:
                st.warning(result.error or f"Log file {log_name} is missing or unreadable.")
                continue

            content = str(result.data)
            lines = content.splitlines()
            if search_term.strip():
                needle = search_term.strip().lower()
                matched = [ln for ln in lines if needle in ln.lower()]
                shown = "\n".join(matched) if matched else f"(No lines matched '{search_term}')"
                meta_txt = f"{len(matched)} / {len(lines)} lines matched"
            else:
                shown = "\n".join(lines[-220:]) if len(lines) > 220 else content
                meta_txt = f"Showing {'last 220 of ' if len(lines) > 220 else ''}{len(lines)} lines"

            st.download_button(
                label=f"Download {log_name}",
                data=content,
                file_name=f"{selected_task}_{stage_key}_{log_name.replace('/', '_')}",
                mime="text/plain",
                key=f"dl_{selected_task}_{stage_key}_{log_name}",
            )

            st.markdown(
                f'<div class="ib-terminal-shell">'
                f'<div class="ib-terminal-bar">'
                f'<div style="display:flex; align-items:center; gap:0.55rem;">{term_svg}<span>{html.escape(selected_task)}/{html.escape(stage_key)}/{html.escape(log_name)}</span></div>'
                f'<span class="ib-badge ib-badge-passed">{html.escape(meta_txt)}</span>'
                f'</div>'
                f'<pre class="ib-terminal-body">{html.escape(shown)}</pre>'
                f'</div>',
                unsafe_allow_html=True,
            )
