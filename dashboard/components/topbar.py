"""Stitch-aligned top navigation bar component for InnoBench AI."""

from __future__ import annotations

import html
from datetime import datetime

import streamlit as st

from dashboard.components.metrics import status_badge_html
from dashboard.services.data_loader import BenchmarkSnapshot
from dashboard.services.evaluation_service import compute_phase_statuses

PAGE_GROUPS = {
    "Executive Overview": "OVERVIEW",
    "Repository Intelligence": "INTELLIGENCE",
    "AI Task Generation": "INTELLIGENCE",
    "Reference Implementations": "INTELLIGENCE",
    "Test Intelligence": "INTELLIGENCE",
    "Harbor Packages": "EVALUATION",
    "NOP vs Oracle Evaluation": "EVALUATION",
    "Execution Logs": "EVALUATION",
    "Report Center": "RESOURCES",
}


def render_topbar(page_name: str, snapshot: BenchmarkSnapshot) -> None:
    """Render Stitch header bar with breadcrumb left, verified badge, sync timestamp & refresh button right."""
    if "last_refreshed_at" not in st.session_state:
        st.session_state["last_refreshed_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    phases = compute_phase_statuses(snapshot)
    all_passed = all(p["status"] == "passed" for p in phases)
    badge = status_badge_html("ALL PHASES VERIFIED" if all_passed else "PARTIAL ARTIFACTS", tone="passed" if all_passed else "warning", dot=True)
    group = PAGE_GROUPS.get(page_name, "WORKSPACE")
    refreshed = st.session_state["last_refreshed_at"]

    col_left, col_mid, col_btn = st.columns([2.1, 1.6, 0.95])
    with col_left:
        st.markdown(
            f'<div class="ib-breadcrumb">'
            f'<span>InnoBench AI</span>'
            f'<span class="ib-breadcrumb-sep">/</span>'
            f'<span>{html.escape(group)}</span>'
            f'<span class="ib-breadcrumb-sep">/</span>'
            f'<span class="ib-breadcrumb-active">{html.escape(page_name)}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with col_mid:
        st.markdown(
            f'<div style="display:flex; justify-content:flex-end; align-items:center; gap:0.65rem; padding-top:0.2rem; flex-wrap:wrap;">'
            f'{badge}'
            f'<span style="font-family:var(--font-mono); font-size:0.74rem; color:#94A3B8; font-variant-numeric:tabular-nums;">Synced {html.escape(refreshed)}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with col_btn:
        if st.button("Refresh Data", key="topbar_refresh", width="stretch"):
            st.cache_data.clear()
            st.session_state["last_refreshed_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            st.rerun()

    st.markdown('<div style="height:1px; background:#1E293B; margin:0.4rem 0 1.15rem 0;"></div>', unsafe_allow_html=True)
