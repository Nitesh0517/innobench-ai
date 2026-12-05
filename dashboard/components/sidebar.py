"""Sidebar navigation, refresh control, and pipeline status badge."""

from __future__ import annotations

import streamlit as st

from dashboard.services.data_loader import BenchmarkSnapshot
from dashboard.services.evaluation_service import compute_pipeline_kpis

PAGE_NAMES: list[str] = [
    "Executive Overview",
    "Repository Intelligence",
    "AI Task Generation",
    "Reference Implementations",
    "Test Intelligence",
    "Harbor Packages",
    "NOP vs Oracle Evaluation",
    "Execution Logs",
    "Report Center",
]


def render_sidebar(snapshot: BenchmarkSnapshot) -> str:
    """Render sidebar branding, page navigation, refresh trigger, and metadata."""
    kpis = compute_pipeline_kpis(snapshot)

    with st.sidebar:
        st.markdown(
            """
            <div style="padding: 0.4rem 0 0.8rem 0;">
              <div style="font-size:1.25rem;font-weight:700;color:#F8FAFC;">InnoBench AI</div>
              <div style="font-size:0.78rem;color:#22D3EE;">Innodata AI Hackathon 2026</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        selected = st.radio(
            "Navigation",
            options=PAGE_NAMES,
            label_visibility="collapsed",
        )

        st.divider()
        if st.button("Refresh Data", use_container_width=True, type="secondary"):
            st.cache_data.clear()
            st.rerun()

        commit_short = (
            kpis["base_commit"][:12]
            if isinstance(kpis["base_commit"], str) and kpis["base_commit"] != "Unavailable"
            else "N/A"
        )
        st.caption(f"Repo: `{kpis['repository_name']}`")
        st.caption(f"Baseline: `{commit_short}`")
        st.caption("Mode: Read-Only Artifact View")
        st.caption("Security: Credentials Hidden")

    return selected
