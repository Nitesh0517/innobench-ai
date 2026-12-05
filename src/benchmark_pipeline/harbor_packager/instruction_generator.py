"""Module 3: Agent-facing instruction.md Generator (strictly free of hidden solution leaks)."""

from __future__ import annotations

from benchmark_pipeline.task_generator.models import FeatureTaskSpec


def render_instruction_md(task: FeatureTaskSpec) -> str:
    """Generate standalone instruction.md for an evaluated coding agent."""
    lines: list[str] = [
        f"# Feature Implementation Task: {task.feature_title}",
        "",
        "## Repository & Environment",
        f"- **Repository**: `{task.repository_name}`",
        f"- **Base Commit**: `{task.base_commit}`",
        "- **Workspace**: `/app`",
        "",
        "## Problem Statement",
        task.problem_statement,
        "",
        "## Background",
        task.background,
        "",
        "## Relevant Source Modules",
        *[f"- `{mod}`" for mod in task.relevant_source_modules],
        "",
        "## Functional Requirements",
        *[f"{idx}. {req}" for idx, req in enumerate(task.functional_requirements, 1)],
        "",
        "## Expected Behavior",
        task.expected_behavior,
        "",
        "## Public API Expectations",
        *[f"- {api}" for api in task.api_changes_summary],
        f"- **User Interaction Surface**: {task.user_interaction_surface}",
        "",
        "## Acceptance Criteria",
        *[f"- [ ] {ac}" for ac in task.acceptance_criteria],
        "",
        "## Edge Cases to Handle",
        *[f"- {ec}" for ec in task.edge_cases],
        "",
        "## Implementation Constraints & Non-Functional Requirements",
        *[f"- {nfr}" for nfr in task.non_functional_requirements],
        "- Preserve all existing public APIs, CLI help formatting, and `to_info_dict()` compatibility.",
        "- Do not introduce new third-party runtime dependencies.",
        "- Do not rely on network access or external credentials.",
        "- Ensure existing `pytest` regression tests continue to pass (`pytest -p no:cacheprovider`).",
    ]
    return "\n".join(lines).rstrip() + "\n"


def check_instruction_leak_free(instruction_text: str, patch_text: str) -> bool:
    """Verify instruction.md does not leak unified diff hunks or solution patch lines."""
    if "diff --git " in instruction_text or "\n@@ " in instruction_text:
        return False

    # Check that substantial multi-line implementation blocks from the patch do not appear verbatim.
    added_lines = [
        line[1:].strip()
        for line in patch_text.splitlines()
        if line.startswith("+") and not line.startswith("+++") and len(line[1:].strip()) >= 35
    ]
    for code_line in added_lines:
        if code_line in instruction_text:
            return False
    return True
