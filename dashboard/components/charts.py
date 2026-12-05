"""Dark-themed Plotly visualizations for InnoBench AI."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

COLORS = {
    "bg": "#0B1120",
    "card": "#111827",
    "grid": "#1F2937",
    "text": "#E5E7EB",
    "blue": "#3B82F6",
    "cyan": "#22D3EE",
    "green": "#10B981",
    "red": "#EF4444",
    "amber": "#F59E0B",
    "slate": "#64748B",
}


def _apply_dark_layout(fig: go.Figure, title: str, height: int = 340) -> go.Figure:
    """Apply consistent dark navy styling to all Plotly figures."""
    fig.update_layout(
        title=dict(text=title, y=0.96, yanchor="top", font=dict(size=15, color="#F8FAFC")),
        paper_bgcolor=COLORS["card"],
        plot_bgcolor=COLORS["card"],
        font=dict(color=COLORS["text"], size=12),
        height=height,
        margin=dict(l=40, r=24, t=78, b=44),
        xaxis=dict(gridcolor=COLORS["grid"], zerolinecolor=COLORS["grid"]),
        yaxis=dict(gridcolor=COLORS["grid"], zerolinecolor=COLORS["grid"]),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            orientation="h",
            yanchor="bottom",
            y=1.02,
            x=0,
            xanchor="left",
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
    return _apply_dark_layout(fig, "NOP vs Oracle Harbor Rewards by Task", height=360)


def chart_nop_vs_oracle_durations(df: pd.DataFrame) -> go.Figure:
    """Grouped bar chart of Docker build, NOP, and Oracle execution durations."""
    fig = go.Figure()
    labels = df["task_id"].tolist()
    fig.add_trace(go.Bar(name="Docker Build (s)", x=labels, y=df["docker_build_sec"], marker_color=COLORS["slate"]))
    fig.add_trace(go.Bar(name="NOP Trial (s)", x=labels, y=df["nop_duration_sec"], marker_color=COLORS["blue"]))
    fig.add_trace(go.Bar(name="Oracle Trial (s)", x=labels, y=df["oracle_duration_sec"], marker_color=COLORS["cyan"]))
    fig.update_layout(barmode="group")
    return _apply_dark_layout(fig, "Container Execution Duration Comparison (Seconds)", height=340)


def chart_file_categories(category_counts: dict[str, int]) -> go.Figure:
    """Donut chart of repository file distribution by category."""
    df = pd.DataFrame(
        [{"category": k, "count": v} for k, v in sorted(category_counts.items())]
    )
    fig = px.pie(
        df,
        names="category",
        values="count",
        hole=0.52,
        color_discrete_sequence=["#3B82F6", "#22D3EE", "#10B981", "#F59E0B", "#6366F1", "#64748B", "#0EA5E9"],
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
        color_continuous_scale=["#1E3A8A", "#22D3EE"],
    )
    return _apply_dark_layout(fig, "Source Modules by Lines of Code (Top 12)", height=360)


def chart_task_quality_scores(task_scores: list[dict]) -> go.Figure:
    """Bar chart of Task Quality scores across the 5 generated tasks."""
    rows = []
    for item in task_scores:
        rows.append(
            {
                "task_id": item["task_id"],
                "Overall": item["overall_score"],
                "Clarity": item["requirement_clarity"]["score"],
                "Feasibility": item["technical_feasibility"]["score"],
                "Novelty": item["feature_novelty"]["score"],
                "Diversity": item["functional_diversity"]["score"],
            }
        )
    df = pd.DataFrame(rows)
    fig = go.Figure()
    for metric, color in [
        ("Overall", COLORS["cyan"]),
        ("Clarity", COLORS["blue"]),
        ("Feasibility", COLORS["green"]),
        ("Novelty", "#6366F1"),
        ("Diversity", COLORS["amber"]),
    ]:
        fig.add_trace(go.Bar(name=metric, x=df["task_id"], y=df[metric], marker_color=color))
    fig.update_layout(barmode="group", yaxis_range=[0, 10.8])
    return _apply_dark_layout(fig, "Task Quality Dimensions (0 - 10 Scale)", height=360)


def chart_test_distribution(df_tests: pd.DataFrame) -> go.Figure:
    """Stacked bar chart showing Baseline vs Reference feature test pass/fail counts."""
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Baseline Failed (Expected)",
            x=df_tests["task_id"],
            y=df_tests["baseline_failed"],
            marker_color=COLORS["red"],
        )
    )
    fig.add_trace(
        go.Bar(
            name="Reference Passed (Expected)",
            x=df_tests["task_id"],
            y=df_tests["reference_passed"],
            marker_color=COLORS["green"],
        )
    )
    fig.update_layout(barmode="group")
    return _apply_dark_layout(fig, "Feature Test Outcomes: Baseline Fail vs Reference Pass", height=340)


def chart_test_categories(category_counts: dict[str, int]) -> go.Figure:
    """Bar chart of generated test scenarios across the 7 validation categories."""
    df = pd.DataFrame(
        [{"category": k, "count": v} for k, v in sorted(category_counts.items())]
    )
    fig = px.bar(df, x="category", y="count", color_discrete_sequence=[COLORS["cyan"]])
    return _apply_dark_layout(fig, "Test Scenario Distribution Across 7 Categories", height=320)


def chart_mutation_detection(df_mut: pd.DataFrame) -> go.Figure:
    """Bar chart comparing total vs detected controlled mutations per task."""
    fig = go.Figure()
    fig.add_trace(go.Bar(name="Total Mutations", x=df_mut["task_id"], y=df_mut["total"], marker_color=COLORS["slate"]))
    fig.add_trace(go.Bar(name="Detected Mutations", x=df_mut["task_id"], y=df_mut["detected"], marker_color=COLORS["green"]))
    fig.update_layout(barmode="group")
    return _apply_dark_layout(fig, "Mutation Testing Detection by Task", height=320)
