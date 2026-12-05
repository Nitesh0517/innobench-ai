"""Reusable table helpers for InnoBench AI dashboard."""

from __future__ import annotations

import pandas as pd
import streamlit as st


def render_dataframe(df: pd.DataFrame, height: int | None = None) -> None:
    """Render a responsive Streamlit DataFrame without index clutter."""
    if df.empty:
        st.info("No records available.")
        return
    kwargs = {"use_container_width": True, "hide_index": True}
    if height is not None:
        kwargs["height"] = height
    st.dataframe(df, **kwargs)
