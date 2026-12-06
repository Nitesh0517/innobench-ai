"""Page 9: Report Center & Artifact Management (Stitch Design System Migration)."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from dashboard.components.metrics import render_kpi_card
from dashboard.components.metrics import render_page_banner
from dashboard.components.metrics import status_badge_html
from dashboard.components.tables import render_dataframe
from dashboard.services.data_loader import BenchmarkSnapshot
from dashboard.services.report_service import build_benchmark_executive_summary_md
from dashboard.services.report_service import get_report_catalog
from dashboard.services.report_service import serialize_artifact_for_download


def render(snapshot: BenchmarkSnapshot) -> None:
    """Render Stitch Report Center with JSON/Markdown cards, previewer, and downloads."""
    catalog = get_report_catalog(snapshot)
    available_count = sum(1 for item in catalog if item.result.is_ok)
    missing_or_bad = [item for item in catalog if not item.result.is_ok]
    json_cnt = sum(1 for item in catalog if item.mime == "application/json")
    md_cnt = sum(1 for item in catalog if item.mime == "text/markdown")

    render_page_banner(
        "Report Center & Artifact Management",
        "Downloadable JSON telemetry, Markdown audit summaries, Harbor lint manifests, and NOP/Oracle results.",
        badge_text=f"{available_count} Verified Artifacts",
        badge_tone="info" if not missing_or_bad else "warning",
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("TRACKED REPORTS", len(catalog), f"{available_count} available & valid", icon="file", accent="#38BDF8")
    with c2:
        render_kpi_card("JSON SCHEMAS", json_cnt, "Machine-readable telemetry", icon="code", accent="#818CF8")
    with c3:
        render_kpi_card("MARKDOWN REPORTS", md_cnt, "Engineering summaries", icon="sparkle", accent="#22C55E")
    with c4:
        render_kpi_card("MISSING / MALFORMED", len(missing_or_bad), "Zero silent failures", icon="shield", accent="#22C55E" if not missing_or_bad else "#F59E0B")

    exec_md = build_benchmark_executive_summary_md(snapshot)
    st.download_button(
        label="Download Unified Executive Summary (Markdown)",
        data=exec_md,
        file_name="innobench_executive_summary.md",
        mime="text/markdown",
        key="dl_exec_summary_md",
    )

    if missing_or_bad:
        st.warning(
            "Unavailable or invalid artifacts detected: "
            + ", ".join(f"{m.filename} ({m.result.status})" for m in missing_or_bad)
        )

    st.markdown('<div class="ib-section-title">Verified Artifact Catalog</div>', unsafe_allow_html=True)
    cols = st.columns(3)
    for idx, item in enumerate(catalog):
        fmt_label = "JSON" if item.mime == "application/json" else "MARKDOWN"
        fmt_tone = "info" if fmt_label == "JSON" else "secondary"
        st_badge = status_badge_html(item.result.status, tone="passed" if item.result.is_ok else "warning", dot=True)
        with cols[idx % 3]:
            st.markdown(
                f'<article class="ib-card">'
                f'<div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.35rem; margin-bottom:0.4rem;">'
                f'<span style="font-size:0.7rem; color:#94A3B8; font-weight:600; text-transform:uppercase;">{html.escape(item.phase)}</span>'
                f'<div style="display:flex; gap:0.35rem;">{status_badge_html(fmt_label, tone=fmt_tone)}{st_badge}</div>'
                f'</div>'
                f'<div class="ib-card-title" style="font-size:0.9rem;">{html.escape(item.title)}</div>'
                f'<div style="font-family:var(--font-mono); font-size:0.74rem; color:#38BDF8;">{html.escape(item.filename)}</div>'
                f'</article>',
                unsafe_allow_html=True,
            )

    rows = [
        {
            "Phase": item.phase,
            "Report Title": item.title,
            "Format": "JSON" if item.mime == "application/json" else "Markdown",
            "Filename": item.filename,
            "Status": item.result.status,
            "Path": str(item.result.path),
        }
        for item in catalog
    ]
    with st.expander("Full Report Inventory Table"):
        render_dataframe(pd.DataFrame(rows), height=320)

    st.markdown('<div class="ib-section-title">Inspect &amp; Download Individual Report</div>', unsafe_allow_html=True)
    titles = [f"[{item.phase}] {item.title}" for item in catalog]
    selected_label = st.selectbox("Choose report", titles, key="report_center_select")
    chosen = catalog[titles.index(selected_label)]

    if not chosen.result.is_ok:
        st.error(
            f"Cannot preview {chosen.filename}: status={chosen.result.status}. "
            f"Details: {chosen.result.error}"
        )
        return

    raw_text = serialize_artifact_for_download(chosen.result)
    st.download_button(
        label=f"Download {chosen.filename}",
        data=raw_text,
        file_name=chosen.filename,
        mime=chosen.mime,
        key=f"dl_report_{chosen.key}",
    )

    if chosen.mime == "text/markdown":
        st.markdown(raw_text)
    else:
        st.json(chosen.result.data)
