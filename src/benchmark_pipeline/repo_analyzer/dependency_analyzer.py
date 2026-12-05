"""Dependency Analyzer: extracts dependencies, Python requirements, and tooling config."""

from __future__ import annotations

import sys
import tomllib
from pathlib import Path

from benchmark_pipeline.repo_analyzer.models import DependencyInventory
from benchmark_pipeline.repo_analyzer.models import ManifestFileEntry
from benchmark_pipeline.repo_analyzer.models import ModuleRelationships

STDLIB_MODULE_NAMES: frozenset[str] = sys.stdlib_module_names


def _parse_requirements_file(path: Path) -> list[str]:
    """Parse non-empty, non-comment requirement specifiers from a requirements file."""
    lines: list[str] = []
    try:
        content = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return lines

    for raw_line in content.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if line:
            lines.append(line)
    return lines


def analyze_dependencies(
    repo_root: Path,
    manifest_files: list[ManifestFileEntry],
    relationships: ModuleRelationships,
) -> DependencyInventory:
    """Analyze pyproject.toml, requirements files, lockfiles, and external imports."""
    inventory = DependencyInventory()
    warnings: list[str] = []

    pyproject_path = repo_root / "pyproject.toml"
    if pyproject_path.is_file():
        inventory.pyproject_present = True
        try:
            data = tomllib.loads(pyproject_path.read_text(encoding="utf-8"))
        except (tomllib.TOMLDecodeError, OSError) as exc:
            warnings.append(f"Failed to parse pyproject.toml: {exc}")
            data = {}

        project = data.get("project", {})
        if isinstance(project, dict):
            inventory.project_name = project.get("name")
            inventory.project_version = project.get("version")
            inventory.requires_python = project.get("requires-python")
            deps = project.get("dependencies", [])
            if isinstance(deps, list):
                inventory.runtime_dependencies = [str(d) for d in deps]
            opt_deps = project.get("optional-dependencies", {})
            if isinstance(opt_deps, dict):
                inventory.optional_dependencies = {
                    str(k): [str(v) for v in vals]
                    for k, vals in sorted(opt_deps.items())
                    if isinstance(vals, list)
                }

        build_system = data.get("build-system", {})
        if isinstance(build_system, dict):
            inventory.build_backend = build_system.get("build-backend")
            build_reqs = build_system.get("requires", [])
            if isinstance(build_reqs, list):
                inventory.build_requires = [str(r) for r in build_reqs]

        dep_groups = data.get("dependency-groups", {})
        if isinstance(dep_groups, dict):
            inventory.dependency_groups = {
                str(k): [str(v) for v in vals]
                for k, vals in sorted(dep_groups.items())
                if isinstance(vals, list)
            }

        tools = data.get("tool", {})
        if isinstance(tools, dict):
            inventory.configured_tools = sorted(str(k) for k in tools.keys())

    req_files: dict[str, list[str]] = {}
    setup_files: list[str] = []
    lock_files: list[str] = []

    for entry in manifest_files:
        filename = Path(entry.path).name
        if filename.startswith("requirements") and filename.endswith(".txt"):
            req_files[entry.path] = _parse_requirements_file(repo_root / entry.path)
        elif filename in {"setup.py", "setup.cfg"}:
            setup_files.append(entry.path)
        elif filename in {"uv.lock", "poetry.lock", "Pipfile.lock"}:
            lock_files.append(entry.path)

    ext_packages: set[str] = set()
    for pkgs in relationships.external_imports_by_module.values():
        for pkg in pkgs:
            if pkg not in STDLIB_MODULE_NAMES and pkg != "__future__":
                ext_packages.add(pkg)

    inventory.requirements_files = dict(sorted(req_files.items()))
    inventory.setup_files_present = sorted(setup_files)
    inventory.lock_files_present = sorted(lock_files)
    inventory.external_packages_referenced = sorted(ext_packages)
    inventory.parse_warnings = warnings
    return inventory
