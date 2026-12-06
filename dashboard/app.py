"""InnoBench AI v2.0 — Streamlit Dashboard Entrypoint."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

# Ensure the project root is importable regardless of the working directory
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dashboard.components.sidebar import render_sidebar
from dashboard.components.topbar import render_topbar
from dashboard.pages import evaluation
from dashboard.pages import execution_logs
from dashboard.pages import harbor_packages
from dashboard.pages import overview
from dashboard.pages import reference_implementations
from dashboard.pages import reports
from dashboard.pages import repository
from dashboard.pages import task_generation
from dashboard.pages import test_intelligence
from dashboard.services.data_loader import load_benchmark_snapshot
from dashboard.services.data_loader import resolve_default_project_root


PAGE_REGISTRY = {
    "Executive Overview": overview.render,
    "Repository Intelligence": repository.render,
    "AI Task Generation": task_generation.render,
    "Reference Implementations": reference_implementations.render,
    "Test Intelligence": test_intelligence.render,
    "Harbor Packages": harbor_packages.render,
    "NOP vs Oracle Evaluation": evaluation.render,
    "Execution Logs": execution_logs.render,
    "Report Center": reports.render,
}


def _inject_css() -> None:
    css_path = Path(__file__).resolve().parent / "styles" / "main.css"
    if css_path.is_file():
        css = css_path.read_text(encoding="utf-8")
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def main() -> None:
    """Configure Streamlit and render the selected InnoBench AI v2.0 page."""
    st.set_page_config(
        page_title="InnoBench AI | Benchmark Intelligence",
        page_icon="◈",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    _inject_css()

    root = resolve_default_project_root()
    snapshot = load_benchmark_snapshot(str(root))
    selected_page = render_sidebar(snapshot)
    render_topbar(selected_page, snapshot)

    renderer = PAGE_REGISTRY.get(selected_page, overview.render)
    renderer(snapshot)


if __name__ == "__main__":
    main()
