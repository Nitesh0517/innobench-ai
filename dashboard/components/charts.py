"""Stitch-aligned dark Plotly charts for InnoBench AI."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

COLORS = {
    "bg": "#080D19",
    "surface": "#111C30",
    "elevated": "#17243A",
    "grid": "#1E293B",
    "text": "#F8FAFC",
    "muted": "#94A3B8",
    "primary": "#38BDF8",
    "secondary": "#818CF8",
    "green": "#22C55E",
    "red": "#EF4444",
    "amber": "#F59E0B",
    "slate": "#64748B",
}


def _apply_dark_layout(fig: go.Figure, title: str, height: int = 340) -> go.Figure:
    """Apply consistent transparent-dark Stitch design tokens to Plotly visualizations."""
    fig.update_layout(
        title=dict(text=title, y=0.96, yanchor="top", font=dict(size=14, color=COLORS["text"])),
        paper_bgcolor="rgba(17,28,48,0.0)",
        plot_bgcolor="rgba(17,28,48,0.55)",
        font=dict(family="Inter, sans-serif", color=COLORS["muted"], size=12),
        height=height,
        margin=dict(l=40, r=20, t=72, b=42),
        xaxis=dict(gridcolor="rgba(30,41,59,0.45)", zerolinecolor=COLORS["grid"], showgrid=False),
        yaxis=dict(gridcolor="rgba(30,41,59,0.65)", griddash="dot", zerolinecolor=COLORS["grid"]),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            orientation="h",
            yanchor="bottom",
            y=1.02,
            x=0,
            xanchor="left",
            font=dict(size=11, color=COLORS["text"]),
        ),
        hoverlabel=dict(
            bgcolor=COLORS["elevated"],
            bordercolor=COLORS["primary"],
            font=dict(family="Inter, sans-serif", size=12, color=COLORS["text"]),
        ),
    )
    return fig


def chart_nop_vs_oracle_rewards(df: pd.DataFrame) -> go.Figure:
    """Grouped bar chart comparing NOP vs Oracle rewards per task."""
    fig = go.Figure()
    labels = df["task_id"].tolist()
    fig.add_trace(
        go.Bar(
            name="NOP Reward (Expected 0.0)",
            x=labels,
            y=[0.0 if v is None else float(v) for v in df["nop_reward"]],
            marker_color=COLORS["amber"],
            text=[str(v) for v in df["nop_reward"]],
            textposition="auto",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Oracle Reward (Expected 1.0)",
            x=labels,
            y=[0.0 if v is None else float(v) for v in df["oracle_reward"]],
            marker_color=COLORS["green"],
            text=[str(v) for v in df["oracle_reward"]],
            textposition="auto",
        )
    )
    fig.update_layout(barmode="group", yaxis_range=[0, 1.25])
    return _apply_dark_layout(fig, "NOP vs Oracle Harbor Rewards by Task", height=350)


def chart_nop_vs_oracle_durations(df: pd.DataFrame) -> go.Figure:
    """Grouped bar chart of Docker build, NOP, and Oracle execution durations."""
    fig = go.Figure()
    labels = df["task_id"].tolist()
    fig.add_trace(go.Bar(name="Docker Build (s)", x=labels, y=df["docker_build_sec"], marker_color=COLORS["slate"]))
    fig.add_trace(go.Bar(name="NOP Trial (s)", x=labels, y=df["nop_duration_sec"], marker_color=COLORS["secondary"]))
    fig.add_trace(go.Bar(name="Oracle Trial (s)", x=labels, y=df["oracle_duration_sec"], marker_color=COLORS["primary"]))
    fig.update_layout(barmode="group")
    return _apply_dark_layout(fig, "Container Build & Trial Execution Time (s)", height=350)


def chart_file_categories(category_counts: dict[str, int]) -> go.Figure:
    """Donut chart of repository file distribution by category."""
    df = pd.DataFrame([{"category": k, "count": v} for k, v in sorted(category_counts.items())])
    fig = px.pie(
        df,
        names="category",
        values="count",
        hole=0.58,
        color_discrete_sequence=["#38BDF8", "#818CF8", "#22C55E", "#F59E0B", "#0EA5E9", "#64748B", "#A78BFA"],
    )
    return _apply_dark_layout(fig, "Repository File Distribution", height=340)


def chart_source_modules_loc(modules: list[dict]) -> go.Figure:
    """Horizontal bar chart of top Python source modules by line count."""
    sorted_mods = sorted(modules, key=lambda m: m.get("line_count", 0), reverse=True)[:12]
    df = pd.DataFrame(
        [
            {"module": m["module_name"], "lines": m["line_count"], "classes": len(m.get("classes", []))}
            for m in reversed(sorted_mods)
        ]
    )
    fig = px.bar(
        df,
        x="lines",
        y="module",
        orientation="h",
        color="classes",
        color_continuous_scale=["#1E3A8A", "#38BDF8"],
    )
    return _apply_dark_layout(fig, "Core Module Density by LOC (Top 12)", height=350)


def chart_task_quality_scores(task_scores: list[dict]) -> go.Figure:
    """Bar chart of Task Quality scores across the generated tasks."""
    rows = [
        {
            "task_id": item["task_id"],
            "Overall": item["overall_score"],
            "Clarity": item["requirement_clarity"]["score"],
            "Feasibility": item["technical_feasibility"]["score"],
            "Novelty": item["feature_novelty"]["score"],
            "Diversity": item["functional_diversity"]["score"],
        }
        for item in task_scores
    ]
    df = pd.DataFrame(rows)
    fig = go.Figure()
    for metric, color in [
        ("Overall", COLORS["primary"]),
        ("Clarity", COLORS["secondary"]),
        ("Feasibility", COLORS["green"]),
        ("Novelty", "#0EA5E9"),
        ("Diversity", COLORS["amber"]),
    ]:
        fig.add_trace(go.Bar(name=metric, x=df["task_id"], y=df[metric], marker_color=color))
    fig.update_layout(barmode="group", yaxis_range=[0, 10.8])
    return _apply_dark_layout(fig, "Task Quality Dimensions (0 - 10 Scale)", height=350)


def chart_test_distribution(df_tests: pd.DataFrame) -> go.Figure:
    """Bar chart showing Baseline Fail vs Reference Pass counts."""
    fig = go.Figure()
    fig.add_trace(go.Bar(name="Baseline Failed (Expected)", x=df_tests["task_id"], y=df_tests["baseline_failed"], marker_color=COLORS["amber"]))
    fig.add_trace(go.Bar(name="Reference Passed (Expected)", x=df_tests["task_id"], y=df_tests["reference_passed"], marker_color=COLORS["green"]))
    fig.update_layout(barmode="group")
    return _apply_dark_layout(fig, "Baseline vs Reference Results", height=340)


def chart_test_categories(category_counts: dict[str, int]) -> go.Figure:
    """Bar chart of generated test scenarios across the 7 validation categories."""
    df = pd.DataFrame([{"category": k, "count": v} for k, v in sorted(category_counts.items())])
    fig = px.bar(df, x="category", y="count", color_discrete_sequence=[COLORS["primary"]])
    return _apply_dark_layout(fig, "Seven Validation Categories", height=340)


def chart_mutation_detection(df_mut: pd.DataFrame) -> go.Figure:
    """Bar chart comparing total vs detected controlled mutations per task."""
    fig = go.Figure()
    fig.add_trace(go.Bar(name="Total Mutations", x=df_mut["task_id"], y=df_mut["total"], marker_color=COLORS["slate"]))
    fig.add_trace(go.Bar(name="Detected Mutations", x=df_mut["task_id"], y=df_mut["detected"], marker_color=COLORS["green"]))
    fig.update_layout(barmode="group")
    return _apply_dark_layout(fig, "Controlled Mutation Detection", height=340)
