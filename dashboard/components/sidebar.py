"""Stitch-faithful sidebar navigation, SVG hexagon brand header, and workspace footer."""

from __future__ import annotations

import html

import streamlit as st

from dashboard.services.data_loader import BenchmarkSnapshot
from dashboard.services.evaluation_service import compute_phase_statuses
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

PAGE_ICONS: dict[str, str] = {
    "Executive Overview": "◈",
    "Repository Intelligence": "⑂",
    "AI Task Generation": "✦",
    "Reference Implementations": "⌥",
    "Test Intelligence": "✓",
    "Harbor Packages": "◫",
    "NOP vs Oracle Evaluation": "⇄",
    "Execution Logs": ">_",
    "Report Center": "▤",
}


def render_sidebar(snapshot: BenchmarkSnapshot) -> str:
    """Render Stitch sidebar brand logo, status strip, grouped navigation, and workspace footer."""
    kpis = compute_pipeline_kpis(snapshot)
    phases = compute_phase_statuses(snapshot)
    all_passed = all(p["status"] == "passed" for p in phases)
    env_res = snapshot.artifacts["harbor_environment_report"]
    harbor_ver = str(env_res.data.get("harbor_version", "N/A")) if env_res.is_ok else "N/A"
    docker_raw = str(env_res.data.get("docker_cli_version", "N/A")) if env_res.is_ok else "N/A"
    docker_ver = docker_raw.replace("Docker version ", "").split(",")[0].strip()

    with st.sidebar:
        st.markdown(
            '<div class="ib-brand-header">'
            '<div class="ib-brand-logo">'
            '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">'
            '<path d="M12 2L20 6.5V17.5L12 22L4 17.5V6.5L12 2Z" stroke="#38BDF8" stroke-width="1.75" stroke-linejoin="round"></path>'
            '<path d="M12 7L16.5 9.5V14.5L12 17L7.5 14.5V9.5L12 7Z" fill="#38BDF8" fill-opacity="0.25" stroke="#818CF8" stroke-width="1.5"></path>'
            '</svg>'
            '</div>'
            '<div>'
            '<div class="ib-brand-title">INNOBENCH AI</div>'
            '<div class="ib-brand-sub">AI Benchmark Intelligence</div>'
            '</div>'
            '</div>'
            '<div class="ib-suite-strip">'
            '<span class="ib-suite-ver">SUITE v2.0</span>'
            f'<span class="ib-suite-verified"><span class="ib-dot-success"></span>{"VERIFIED" if all_passed else "PARTIAL"}</span>'
            '</div>',
            unsafe_allow_html=True,
        )

        selected = st.radio(
            "Navigation",
            options=PAGE_NAMES,
            format_func=lambda name: f"{PAGE_ICONS.get(name, '•')}  {name}",
            label_visibility="collapsed",
        )

        commit_short = (
            kpis["base_commit"][:12]
            if isinstance(kpis["base_commit"], str) and kpis["base_commit"] != "Unavailable"
            else "N/A"
        )
        st.markdown(
            '<div class="ib-sidebar-workspace">'
            '<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.35rem;">'
            '<span style="font-size:0.68rem; font-weight:600; letter-spacing:0.05em; color:#94A3B8; text-transform:uppercase;">WORKSPACE</span>'
            '<span class="ib-dot-success"></span>'
            '</div>'
            f'<div style="font-family:var(--font-mono); font-size:0.76rem; color:#38BDF8;">{html.escape(str(kpis["repository_name"]))}</div>'
            f'<div style="font-family:var(--font-mono); font-size:0.74rem; color:#94A3B8;">{html.escape(commit_short)}</div>'
            f'<div style="font-size:0.71rem; color:#94A3B8; margin-top:0.25rem;">Harbor {html.escape(harbor_ver)} &middot; Docker {html.escape(docker_ver)}</div>'
            '</div>',
            unsafe_allow_html=True,
        )

    return selected
