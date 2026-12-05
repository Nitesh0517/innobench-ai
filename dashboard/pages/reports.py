"""Page 9: Report Center."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard.components.metrics import render_hero
from dashboard.components.metrics import render_kpi_card
from dashboard.components.tables import render_dataframe
from dashboard.services.data_loader import BenchmarkSnapshot
from dashboard.services.report_service import build_benchmark_executive_summary_md
from dashboard.services.report_service import get_report_catalog
from dashboard.services.report_service import serialize_artifact_for_download


def render(snapshot: BenchmarkSnapshot) -> None:
    """Render Report Center with authentic JSON/MD reports and download controls."""
    render_hero(
        "Report Center",
        "Downloadable JSON schemas, Markdown engineering reports, and unified benchmark summary",
    )

    catalog = get_report_catalog(snapshot)
    available_count = sum(1 for item in catalog if item.result.is_ok)
    missing_or_bad = [item for item in catalog if not item.result.is_ok]

    c1, c2, c3 = st.columns(3)
    with c1:
        render_kpi_card("Tracked Reports", len(catalog))
    with c2:
        render_kpi_card("Available & Valid", f"{available_count} / {len(catalog)}")
    with c3:
        render_kpi_card("Missing / Malformed", len(missing_or_bad))

    # Executive Summary bundle download
    exec_md = build_benchmark_executive_summary_md(snapshot)
    st.download_button(
        label="Download Executive Benchmark Summary (Markdown)",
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

    # Inventory table
    rows = [
        {
            "Phase": item.phase,
            "Report Title": item.title,
            "Filename": item.filename,
            "Status": item.result.status,
            "Path": str(item.result.path),
        }
        for item in catalog
    ]
    st.markdown('<div class="ib-section-title">Pipeline Report Inventory</div>', unsafe_allow_html=True)
    render_dataframe(pd.DataFrame(rows), height=320)

    # Interactive Report Viewer & Downloader
    st.markdown('<div class="ib-section-title">Inspect & Download Individual Report</div>', unsafe_allow_html=True)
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
