"""Module 4: Harbor 0.25.x compliant task.toml Generator."""

from __future__ import annotations

import json
import tomllib

from benchmark_pipeline.task_generator.models import FeatureTaskSpec


def _toml_str(value: str) -> str:
    """Serialize a Python string as a valid TOML basic string."""
    return json.dumps(value, ensure_ascii=False)


def _toml_str_list(values: list[str]) -> str:
    """Serialize a list of strings as a TOML array."""
    return "[" + ", ".join(_toml_str(v) for v in values) + "]"


def render_task_toml(
    task: FeatureTaskSpec,
    *,
    fail_to_pass_count: int,
    pass_to_pass_count: int,
) -> str:
    """Render a task.toml strictly matching Harbor 0.25.0 TaskConfig schema (schema_version 1.4)."""
    keywords = sorted(
        {
            "pallets/click",
            "python",
            "cli",
            "feature-development",
            task.estimated_implementation_complexity,
        }
    )

    lines: list[str] = [
        'schema_version = "1.4"',
        f"artifacts = {_toml_str_list(['/app/src'])}",
        "",
        "[task]",
        f"name = {_toml_str(f'innodata/{task.task_id}')}",
        'version = "0.1.0"',
        f"description = {_toml_str(task.feature_title)}",
        f"keywords = {_toml_str_list(keywords)}",
        "",
        "[[task.authors]]",
        'name = "Innodata AI Hackathon 2026 Pipeline"',
        "",
        "[metadata]",
        f"task_id = {_toml_str(task.task_id)}",
        f"opportunity_id = {_toml_str(task.opportunity_id)}",
        f"repository = {_toml_str(task.repository_name)}",
        'repository_url = "https://github.com/pallets/click.git"',
        f"base_commit = {_toml_str(task.base_commit)}",
        'license = "BSD-3-Clause"',
        f"difficulty = {_toml_str(task.estimated_implementation_complexity)}",
        'harbor_spec_version = "0.25.0"',
        f"fail_to_pass_count = {fail_to_pass_count}",
        f"pass_to_pass_count = {pass_to_pass_count}",
        "",
        "[verifier]",
        "timeout_sec = 600.0",
        'environment_mode = "separate"',
        "",
        "[agent]",
        "timeout_sec = 900.0",
        "",
        "[environment]",
        "build_timeout_sec = 600.0",
        'workdir = "/app"',
        "",
        "[solution]",
    ]
    rendered = "\n".join(lines).rstrip() + "\n"
    # Confirm TOML syntax locally before writing
    tomllib.loads(rendered)
    return rendered
