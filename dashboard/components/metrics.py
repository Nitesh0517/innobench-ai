"""Stitch-aligned colorful SVG icon helpers, KPI cards, hero banners, pipeline & reward cards."""

from __future__ import annotations

import html

import streamlit as st

from dashboard.services.data_loader import ArtifactLoadResult

SVG_ICONS: dict[str, str] = {
    "folder": '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7z"/>',
    "code": '<polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/>',
    "hub": '<circle cx="12" cy="12" r="3"/><circle cx="19" cy="5" r="2"/><circle cx="5" cy="5" r="2"/><circle cx="19" cy="19" r="2"/><circle cx="5" cy="19" r="2"/><line x1="14.2" y1="9.8" x2="17.5" y2="6.5"/><line x1="9.8" y1="9.8" x2="6.5" y2="6.5"/><line x1="14.2" y1="14.2" x2="17.5" y2="17.5"/><line x1="9.8" y1="14.2" x2="6.5" y2="17.5"/>',
    "sparkle": '<path d="M12 3l1.9 5.6L19.5 10l-5.6 1.9L12 17.5l-1.9-5.6L4.5 10l5.6-1.4L12 3z"/>',
    "check": '<path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/>',
    "radar": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.5"/>',
    "box": '<path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/><path d="M3.3 7l8.7 5 8.7-5"/><path d="M12 22V12"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    "terminal": '<polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/>',
    "file": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/>',
    "compare": '<polyline points="16 3 21 3 21 8"/><line x1="4" y1="20" x2="21" y2="3"/><polyline points="21 16 21 21 16 21"/><line x1="15" y1="15" x2="21" y2="21"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
}

ACCENT_BOX_STYLES: dict[str, tuple[str, str]] = {
    "#38BDF8": ("rgba(56, 189, 248, 0.16)", "rgba(56, 189, 248, 0.42)"),
    "#818CF8": ("rgba(129, 140, 248, 0.16)", "rgba(129, 140, 248, 0.42)"),
    "#22C55E": ("rgba(34, 197, 94, 0.16)", "rgba(34, 197, 94, 0.42)"),
    "#F59E0B": ("rgba(245, 158, 11, 0.16)", "rgba(245, 158, 11, 0.42)"),
}


def svg_icon_html(name: str, color: str = "#38BDF8") -> str:
    """Return an inline 16x16 stroke SVG matching Stitch component iconography."""
    path = SVG_ICONS.get(name, SVG_ICONS["code"])
    return (
        f'<svg width="16" height="16" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="2" stroke-linecap="round" '
        f'stroke-linejoin="round" aria-hidden="true">{path}</svg>'
    )


def compact_html(snippet: str) -> str:
    """Strip indentation so CommonMark never converts nested HTML into <pre><code>."""
    return "\n".join(line.strip() for line in snippet.splitlines() if line.strip())


def render_page_banner(
    title: str,
    subtitle: str,
    badge_text: str | None = None,
    badge_tone: str = "passed",
) -> None:
    """Render colorful surface-card page header banner used across Pages 2-9."""
    badge = status_badge_html(badge_text, tone=badge_tone, dot=True) if badge_text else ""
    st.markdown(
        f'<div class="ib-surface-card" style="border-top:2px solid #38BDF8; display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:1rem;">'
        f'<div style="min-width:240px;">'
        f'<h1 class="ib-page-title">{html.escape(title)}</h1>'
        f'<p class="ib-hero-sub">{html.escape(subtitle)}</p>'
        f'</div>'
        f'<div>{badge}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_hero(
    title: str,
    subtitle: str,
    badge_text: str | None = None,
    badge_status: str = "passed",
    repo_items: list[tuple[str, str]] | None = None,
) -> None:
    """Render vibrant Stitch Executive Overview hero card with gradient title & repo strip."""
    badge_html = status_badge_html(badge_text, tone=badge_status, dot=True) if badge_text else ""
    repo_strip_html = ""
    if repo_items:
        val_colors = ("#38BDF8", "#C7D2FE", "#4ADE80", "#FBBF24")
        pills = "".join(
            f'<div class="ib-repo-pill">'
            f'<div class="ib-repo-pill-label">{html.escape(label)}</div>'
            f'<div class="ib-repo-pill-val" style="color:{val_colors[idx % len(val_colors)]};">{html.escape(val)}</div>'
            f'</div>'
            for idx, (label, val) in enumerate(repo_items)
        )
        repo_strip_html = f'<div class="ib-repo-strip">{pills}</div>'

    st.markdown(
        f'<section class="ib-hero-surface">'
        f'<div style="display:flex; flex-wrap:wrap; align-items:center; gap:0.85rem;">'
        f'<h1 class="ib-hero-title">{html.escape(title)}</h1>'
        f'{badge_html}'
        f'</div>'
        f'<p class="ib-hero-sub">{html.escape(subtitle)}</p>'
        f'{repo_strip_html}'
        f'</section>',
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: object,
    delta: str = "",
    icon: str = "code",
    accent: str = "#38BDF8",
) -> None:
    """Render colorful Stitch-styled KPI card with accented top highlight and icon badge."""
    val_str = "Unavailable" if value is None else str(value)
    val_cls = "ib-kpi-value-compact" if len(val_str) > 12 else "ib-kpi-value"
    delta_html = f'<div class="ib-kpi-delta">{html.escape(delta)}</div>' if delta else ""
    icon_svg = svg_icon_html(icon, accent) if icon in SVG_ICONS else html.escape(icon)
    bg_tint, border_tint = ACCENT_BOX_STYLES.get(
        accent.upper(), ("rgba(56, 189, 248, 0.16)", "rgba(56, 189, 248, 0.42)")
    )
    st.markdown(
        f'<article class="ib-kpi-card" style="--kpi-accent:{accent};">'
        f'<div class="ib-kpi-head">'
        f'<span class="ib-kpi-label">{html.escape(label)}</span>'
        f'<span class="ib-kpi-icon-box" style="background:{bg_tint}; border:1px solid {border_tint};">{icon_svg}</span>'
        f'</div>'
        f'<div>'
        f'<div class="{val_cls}">{html.escape(val_str)}</div>'
        f'{delta_html}'
        f'</div>'
        f'</article>',
        unsafe_allow_html=True,
    )


def render_repo_bar(items: list[tuple[str, str]]) -> None:
    """Standalone colorful repository strip helper."""
    val_colors = ("#38BDF8", "#C7D2FE", "#4ADE80", "#FBBF24")
    pills = "".join(
        f'<div class="ib-repo-pill">'
        f'<div class="ib-repo-pill-label">{html.escape(label)}</div>'
        f'<div class="ib-repo-pill-val" style="color:{val_colors[idx % len(val_colors)]};">{html.escape(val)}</div>'
        f'</div>'
        for idx, (label, val) in enumerate(items)
    )
    st.markdown(f'<div class="ib-repo-strip" style="margin-top:0; padding-top:0; border-top:none; margin-bottom:1.1rem;">{pills}</div>', unsafe_allow_html=True)


def render_horizontal_pipeline(stages: list[dict[str, str]]) -> None:
    """Render vibrant 4x2 pipeline panel with numbered stage cards."""
    passed_count = sum(1 for s in stages if s["status"] == "passed")
    pill = status_badge_html(
        f"{passed_count} / {len(stages)} STAGES PASSED",
        tone="passed" if passed_count == len(stages) else "warning",
        dot=True,
    )
    cards: list[str] = []
    for idx, stg in enumerate(stages, 1):
        is_ok = stg["status"] == "passed"
        card_cls = "ib-stage-card" if is_ok else "ib-stage-card ib-stage-card-warning"
        dot_color = "#22C55E" if is_ok else "#F59E0B"
        txt_color = "#4ADE80" if is_ok else "#FBBF24"
        cards.append(
            f'<div class="{card_cls}">'
            f'<div style="display:flex; justify-content:space-between; align-items:center;">'
            f'<span class="ib-stage-num">{idx:02d}</span>'
            f'<span style="width:8px; height:8px; border-radius:9999px; background:{dot_color}; box-shadow:0 0 8px {dot_color}; display:inline-block;"></span>'
            f'</div>'
            f'<div>'
            f'<div class="ib-stage-title">{html.escape(stg["title"])}</div>'
            f'<div class="ib-stage-meta">{html.escape(stg["summary"])}</div>'
            f'</div>'
            f'<span style="font-size:0.68rem; font-weight:700; letter-spacing:0.04em; color:{txt_color}; text-transform:uppercase;">{html.escape(stg["status"])}</span>'
            f'</div>'
        )
    st.markdown(
        f'<section class="ib-surface-card" style="border-left:3px solid #22C55E;">'
        f'<div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:0.75rem;">'
        f'<div>'
        f'<h2 style="font-size:1.14rem; font-weight:700; color:#F8FAFC; margin:0;">Verified Benchmark Generation Pipeline</h2>'
        f'<p style="font-size:0.81rem; color:#CBD5E1; margin:0.2rem 0 0 0;">End-to-end gated workflow from AST intelligence to containerized Harbor execution.</p>'
        f'</div>'
        f'{pill}'
        f'</div>'
        f'<div class="ib-pipeline-grid">{"".join(cards)}</div>'
        f'</section>',
        unsafe_allow_html=True,
    )


def render_nop_vs_oracle_cards(
    nop_passed: int | None,
    ora_passed: int | None,
    total_tasks: int | None,
    nop_reward: str = "0.0",
    ora_reward: str = "1.0",
) -> None:
    """Render vibrant side-by-side NOP EVALUATION (amber) vs ORACLE EVALUATION (emerald) cards."""
    tot = total_tasks if total_tasks is not None else "?"
    nop_cnt = nop_passed if nop_passed is not None else "?"
    ora_cnt = ora_passed if ora_passed is not None else "?"
    nop_badge = status_badge_html("EXPECTED 0.0" if nop_cnt == tot else "CHECK", tone="warning", dot=True)
    ora_badge = status_badge_html("PASSED 1.0" if ora_cnt == tot else "CHECK", tone="passed", dot=True)

    c_l, c_r = st.columns(2)
    with c_l:
        st.markdown(
            f'<article class="ib-eval-card ib-eval-card-nop">'
            f'<div style="display:flex; justify-content:space-between; align-items:center; gap:0.5rem;">'
            f'<div><div style="font-size:0.68rem; font-weight:700; letter-spacing:0.06em; color:#FBBF24; text-transform:uppercase;">BASELINE AGENT (-a nop)</div>'
            f'<div style="font-size:1.15rem; font-weight:700; color:#F8FAFC;">NOP EVALUATION</div></div>'
            f'{nop_badge}'
            f'</div>'
            f'<div class="ib-eval-footer">'
            f'<div><div style="font-size:0.72rem; color:#94A3B8;">Expected Reward</div>'
            f'<div class="ib-eval-score" style="color:#FBBF24;">{html.escape(nop_reward)}</div></div>'
            f'<div style="font-size:0.81rem; color:#CBD5E1; text-align:right;">{html.escape(str(nop_cnt))}/{html.escape(str(tot))} tasks fail feature tests cleanly</div>'
            f'</div>'
            f'</article>',
            unsafe_allow_html=True,
        )
    with c_r:
        st.markdown(
            f'<article class="ib-eval-card ib-eval-card-oracle">'
            f'<div style="display:flex; justify-content:space-between; align-items:center; gap:0.5rem;">'
            f'<div><div style="font-size:0.68rem; font-weight:700; letter-spacing:0.06em; color:#4ADE80; text-transform:uppercase;">REFERENCE PATCH AGENT (-a oracle)</div>'
            f'<div style="font-size:1.15rem; font-weight:700; color:#F8FAFC;">ORACLE EVALUATION</div></div>'
            f'{ora_badge}'
            f'</div>'
            f'<div class="ib-eval-footer">'
            f'<div><div style="font-size:0.72rem; color:#94A3B8;">Verified Reward</div>'
            f'<div class="ib-eval-score" style="color:#4ADE80;">{html.escape(ora_reward)}</div></div>'
            f'<div style="font-size:0.81rem; color:#CBD5E1; text-align:right;">{html.escape(str(ora_cnt))}/{html.escape(str(tot))} tasks pass feature &amp; regression suites</div>'
            f'</div>'
            f'</article>',
            unsafe_allow_html=True,
        )


def status_badge_html(status: str, tone: str | None = None, dot: bool = False) -> str:
    """Return Stitch semantic pill badge HTML."""
    norm = (tone or status).lower()
    if norm in {"passed", "ok", "true", "ready", "1.0", "completed", "verified"}:
        cls, dot_clr = "ib-badge-passed", "#22C55E"
    elif norm in {"failed", "malformed", "false", "error"}:
        cls, dot_clr = "ib-badge-failed", "#EF4444"
    elif norm in {"warning", "pending", "skipped_docker_unavailable", "blocked_docker_unavailable"}:
        cls, dot_clr = "ib-badge-warning", "#F59E0B"
    elif norm in {"secondary"}:
        cls, dot_clr = "ib-badge-secondary", "#818CF8"
    else:
        cls, dot_clr = "ib-badge-info", "#38BDF8"
    dot_span = f'<span style="width:6px; height:6px; border-radius:9999px; background:{dot_clr}; box-shadow:0 0 6px {dot_clr}; display:inline-block;"></span>' if dot else ""
    return f'<span class="ib-badge {cls}">{dot_span}{html.escape(status.upper())}</span>'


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
