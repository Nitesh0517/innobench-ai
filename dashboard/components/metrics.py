"""KPI card, hero banner, status badge, and safe artifact guard components."""

from __future__ import annotations

import html

import streamlit as st

from dashboard.services.data_loader import ArtifactLoadResult


def render_hero(title: str, subtitle: str) -> None:
    """Render the page top banner."""
    st.markdown(
        f"""
        <div class="ib-hero">
          <p class="ib-hero-title">{html.escape(title)}</p>
          <p class="ib-hero-sub">{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: object, delta: str = "") -> None:
    """Render a dark KPI card without fabricating missing numbers."""
    val_str = "Unavailable" if value is None else str(value)
    delta_html = f'<div class="ib-kpi-delta">{html.escape(delta)}</div>' if delta else ""
    st.markdown(
        f"""
        <div class="ib-kpi-card">
          <div class="ib-kpi-label">{html.escape(label)}</div>
          <div class="ib-kpi-value">{html.escape(val_str)}</div>
          {delta_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def status_badge_html(status: str) -> str:
    """Return color-coded HTML badge for passed/failed/warning/unavailable states."""
    norm = status.lower()
    if norm in {"passed", "ok", "true", "ready", "1.0"}:
        cls = "ib-badge-passed"
    elif norm in {"failed", "malformed", "false", "error"}:
        cls = "ib-badge-failed"
    elif norm in {"warning", "pending", "skipped_docker_unavailable", "blocked_docker_unavailable"}:
        cls = "ib-badge-warning"
    else:
        cls = "ib-badge-info"
    return f'<span class="ib-badge {cls}">{html.escape(status.upper())}</span>'


def require_artifact(result: ArtifactLoadResult, label: str | None = None) -> bool:
    """Display informative warning/error if an artifact is missing or malformed."""
    if result.is_ok:
        return True
    title = label or result.name
    if result.status == "missing":
        st.warning(f"Missing artifact `{title}` ({result.path}). Run the corresponding pipeline stage to generate it.")
    else:
        st.error(f"Malformed artifact `{title}`: {result.error}")
    return False
