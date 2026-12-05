"""Page 8: Execution Logs."""

from __future__ import annotations

import html

import streamlit as st

from dashboard.components.metrics import render_hero
from dashboard.components.metrics import render_kpi_card
from dashboard.components.metrics import status_badge_html
from dashboard.services.data_loader import BenchmarkSnapshot
from dashboard.services.evaluation_service import load_stage_logs


def render(snapshot: BenchmarkSnapshot) -> None:
    """Render searchable Phase 7 Docker build, NOP, and Oracle execution logs."""
    render_hero(
        "Execution Logs",
        "Inspect real Docker build logs, Harbor CLI transcripts, and verifier pytest outputs",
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
        search_term = st.text_input("Filter log lines (case-insensitive)", "", key="logs_filter")

    stage_key = {
        "Docker Build": "docker_build",
        "NOP Validation": "nop",
        "Oracle Validation": "oracle",
    }[stage_label]

    # Stage metadata cards
    task_entry = task_map.get(selected_task, {})
    if stage_key == "docker_build":
        info = task_entry.get("docker_build", {})
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            render_kpi_card("Status", str(info.get("status", "Unavailable")).upper())
        with c2:
            render_kpi_card("Exit Code", info.get("exit_code", "N/A"))
        with c3:
            dur = info.get("duration_seconds")
            render_kpi_card("Duration", f"{dur:.2f}s" if isinstance(dur, (int, float)) else "N/A")
        with c4:
            render_kpi_card("Image Tag", info.get("image_tag", "N/A"))
    else:
        info = task_entry.get("nop_result" if stage_key == "nop" else "oracle_result", {})
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            rew = info.get("reward")
            render_kpi_card("Reward", f"{rew}" if rew is not None else "Unavailable")
        with c2:
            render_kpi_card("Exit Code", info.get("exit_code", "N/A"))
        with c3:
            dur = info.get("duration_seconds")
            render_kpi_card("Duration", f"{dur:.2f}s" if isinstance(dur, (int, float)) else "N/A")
        with c4:
            render_kpi_card("Classification", info.get("failure_category", "Unavailable"))

    if info.get("command"):
        st.caption(f"Command: `{info['command']}`")

    logs = load_stage_logs(snapshot, selected_task, stage_key)
    if not logs:
        st.warning("No log files found for this task and stage.")
        return

    st.markdown('<div class="ib-section-title">Captured Log Files</div>', unsafe_allow_html=True)
    for log_name, result in logs.items():
        badge = status_badge_html("passed" if result.is_ok else "missing")
        with st.expander(f"{log_name} ({result.status})", expanded=(log_name in {"docker_build.log", "harbor_cli.log", "verifier/feature_pytest.log"})):
            st.markdown(f"**Path:** `{html.escape(str(result.path))}` &nbsp; {badge}", unsafe_allow_html=True)
            if not result.is_ok:
                st.warning(result.error or f"Log file {log_name} is missing or unreadable.")
                continue

            content = str(result.data)
            if search_term.strip():
                needle = search_term.strip().lower()
                matched = [ln for ln in content.splitlines() if needle in ln.lower()]
                shown = "\n".join(matched) if matched else f"(No lines matched '{search_term}')"
                st.caption(f"Showing {len(matched)} matching line(s) out of {len(content.splitlines())}")
            else:
                lines = content.splitlines()
                if len(lines) > 250:
                    shown = "\n".join(lines[-250:])
                    st.caption(f"Showing last 250 of {len(lines)} lines (download full log below).")
                else:
                    shown = content

            st.download_button(
                label=f"Download {log_name}",
                data=content,
                file_name=f"{selected_task}_{stage_key}_{log_name.replace('/', '_')}",
                mime="text/plain",
                key=f"dl_{selected_task}_{stage_key}_{log_name}",
            )
            st.code(shown, language="text")
