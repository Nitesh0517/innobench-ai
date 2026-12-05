"""Modules 1 & 2: Task Requirement Reader and Source Code Context Retriever."""

from __future__ import annotations

import json
from pathlib import Path

from benchmark_pipeline.ref_implementer.models import SourceContextBundle
from benchmark_pipeline.task_generator.models import FeatureTaskSpec
from benchmark_pipeline.task_generator.models import GeneratedTasksBundle

CORE_REGRESSION_TESTS: tuple[str, ...] = (
    "tests/test_imports.py",
    "tests/test_info_dict.py",
    "tests/test_basic.py",
)


def read_generated_tasks(tasks_json_path: Path) -> GeneratedTasksBundle:
    """Load and validate Phase 3 generated_tasks.json via Pydantic."""
    if not tasks_json_path.is_file():
        raise FileNotFoundError(f"Generated tasks file not found: {tasks_json_path}")
    raw = json.loads(tasks_json_path.read_text(encoding="utf-8"))
    return GeneratedTasksBundle.model_validate(raw)


def _module_path(module_name: str, analysis_report: dict) -> str | None:
    """Resolve dotted module name to repository relative path."""
    for mod in analysis_report.get("classes_and_functions", []):
        if mod.get("module_name") == module_name:
            return mod.get("path")
    return None


def retrieve_source_context(
    task: FeatureTaskSpec,
    repo_root: Path,
    analysis_report: dict,
) -> SourceContextBundle:
    """Inspect baseline files, symbols, and mapped tests for a single FeatureTaskSpec."""
    repo_root = repo_root.resolve()
    target_files: list[str] = []
    existing_symbols: dict[str, list[str]] = {}
    related_tests: set[str] = set()
    source_to_test = analysis_report.get("test_inventory", {}).get(
        "source_to_test_map", {}
    )
    modules_by_name = {
        m["module_name"]: m for m in analysis_report.get("classes_and_functions", [])
    }

    for mod_name in task.relevant_source_modules:
        rel_path = _module_path(mod_name, analysis_report)
        if rel_path and (repo_root / rel_path).is_file():
            target_files.append(rel_path)
            mod_info = modules_by_name.get(mod_name, {})
            symbols = [
                *[c["name"] for c in mod_info.get("classes", [])],
                *[f["name"] for f in mod_info.get("functions", [])],
            ]
            existing_symbols[rel_path] = symbols
        for test_path in source_to_test.get(mod_name, []):
            if (repo_root / test_path).is_file() and not test_path.startswith("tests/typing/"):
                related_tests.add(test_path)

    # For click.__init__, avoid pulling all 51 test files into per-task targeted regression runs;
    # focus on the primary feature module tests + core regression tests.
    non_init_tests: set[str] = set()
    for mod_name in task.relevant_source_modules:
        if mod_name == "click":
            continue
        for test_path in source_to_test.get(mod_name, []):
            if (repo_root / test_path).is_file() and not test_path.startswith("tests/typing/"):
                non_init_tests.add(test_path)

    selected_tests = sorted(non_init_tests or related_tests)
    core_tests = [t for t in CORE_REGRESSION_TESTS if (repo_root / t).is_file()]

    extension_points: list[str] = []
    constraints: list[str] = [
        "Preserve existing public APIs and Parameter/Option/Command to_info_dict() keys (tested by tests/test_info_dict.py).",
        "Keep top-level `import click` stdlib imports within tests/test_imports.py ALLOWED_IMPORTS.",
        "Introduce zero new third-party runtime dependencies.",
    ]
    if "click.types" in task.relevant_source_modules:
        extension_points.append("click.types.ParamType")
    if "click.formatting" in task.relevant_source_modules:
        extension_points.append("click.formatting.HelpFormatter")
    if "click.core" in task.relevant_source_modules:
        extension_points.extend(["click.core.Parameter", "click.core.Option", "click.core.Command"])
    if "click.shell_completion" in task.relevant_source_modules:
        extension_points.extend(
            ["click.shell_completion.ShellComplete", "click.shell_completion._available_shells"]
        )
    if "click.testing" in task.relevant_source_modules:
        extension_points.extend(["click.testing.Result", "click.testing.CliRunner.invoke"])
        constraints.append("Do not modify deprecated CliRunner.isolated_filesystem().")

    return SourceContextBundle(
        task_id=task.task_id,
        base_commit=task.base_commit,
        target_files=sorted(set(target_files)),
        existing_symbols_by_file=existing_symbols,
        related_test_files=selected_tests,
        core_regression_test_files=core_tests,
        extension_points=extension_points,
        compatibility_constraints=constraints,
    )
