"""Test Analyzer: statically inventories pytest files, fixtures, markers, and source-test links."""

from __future__ import annotations

import ast
import tomllib
from collections import defaultdict
from pathlib import Path
from typing import Any

from benchmark_pipeline.repo_analyzer.ast_analyzer import _summarize_docstring
from benchmark_pipeline.repo_analyzer.models import FixtureInfo
from benchmark_pipeline.repo_analyzer.models import ManifestFileEntry
from benchmark_pipeline.repo_analyzer.models import ModuleAnalysis
from benchmark_pipeline.repo_analyzer.models import ParseErrorRecord
from benchmark_pipeline.repo_analyzer.models import TestClassInfo
from benchmark_pipeline.repo_analyzer.models import TestFileAnalysis
from benchmark_pipeline.repo_analyzer.models import TestInventory


def _read_pytest_config(repo_root: Path) -> tuple[dict[str, Any], dict[str, str]]:
    """Read pytest configuration and configured markers from pyproject.toml."""
    pyproject_path = repo_root / "pyproject.toml"
    if not pyproject_path.is_file():
        return {}, {}
    try:
        data = tomllib.loads(pyproject_path.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, OSError):
        return {}, {}

    pytest_cfg = data.get("tool", {}).get("pytest", {}).get("ini_options", {})
    if not isinstance(pytest_cfg, dict):
        return {}, {}

    markers_map: dict[str, str] = {}
    raw_markers = pytest_cfg.get("markers", [])
    if isinstance(raw_markers, list):
        for entry in raw_markers:
            text = str(entry)
            if ":" in text:
                name, desc = text.split(":", 1)
                markers_map[name.strip()] = desc.strip()
            elif text.strip():
                markers_map[text.strip()] = ""

    return dict(sorted(pytest_cfg.items())), dict(sorted(markers_map.items()))


def _parse_fixture_decorator(dec: ast.AST) -> tuple[bool, str, bool]:
    """Return (is_fixture, scope, autouse) from a decorator AST node."""
    target = dec.func if isinstance(dec, ast.Call) else dec
    name: str | None = None
    if isinstance(target, ast.Name):
        name = target.id
    elif isinstance(target, ast.Attribute):
        name = target.attr

    if name != "fixture":
        return False, "function", False

    scope = "function"
    autouse = False
    if isinstance(dec, ast.Call):
        for kw in dec.keywords:
            if kw.arg == "scope" and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                scope = kw.value.value
            elif kw.arg == "autouse" and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, bool):
                autouse = kw.value.value
    return True, scope, autouse


def _extract_marker_names(node: ast.AST) -> list[str]:
    """Extract pytest.mark.<name> markers from decorators or expressions."""
    markers: set[str] = set()
    for sub in ast.walk(node):
        if isinstance(sub, ast.Attribute) and isinstance(sub.value, ast.Attribute):
            if (
                sub.value.attr == "mark"
                and isinstance(sub.value.value, ast.Name)
                and sub.value.value.id == "pytest"
            ):
                markers.add(sub.attr)
    return sorted(markers)


def _build_symbol_to_module(modules: list[ModuleAnalysis]) -> dict[str, str]:
    """Map unique public symbol names back to their defining source modules."""
    candidates: dict[str, set[str]] = defaultdict(set)
    for mod in modules:
        # Skip package __init__ re-exports when a submodule owns the definition.
        if mod.path.endswith("/__init__.py"):
            continue
        for cls in mod.classes:
            candidates[cls.name].add(mod.module_name)
        for fn in mod.functions:
            candidates[fn.name].add(mod.module_name)

    return {
        sym: sorted(mods)[0]
        for sym, mods in candidates.items()
        if len(mods) == 1
    }


def _infer_source_links(
    tree: ast.Module,
    test_rel_path: str,
    known_modules: set[str],
    top_packages: set[str],
    symbol_to_module: dict[str, str],
) -> tuple[list[str], list[str], dict[str, list[str]]]:
    """Map a test file to repository source modules with explicit evidence reasons."""
    imported_modules: set[str] = set()
    reasons: dict[str, set[str]] = defaultdict(set)

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root in top_packages:
                    imported_modules.add(alias.name)
                    if alias.name in known_modules:
                        reasons[alias.name].add("direct_import")
        elif isinstance(node, ast.ImportFrom) and node.module:
            root = node.module.split(".")[0]
            if root in top_packages:
                imported_modules.add(node.module)
                if node.module in known_modules:
                    reasons[node.module].add("direct_import")
                for alias in node.names:
                    candidate = f"{node.module}.{alias.name}"
                    if candidate in known_modules:
                        imported_modules.add(candidate)
                        reasons[candidate].add("direct_import")
                    elif alias.name in symbol_to_module:
                        owner = symbol_to_module[alias.name]
                        reasons[owner].add(f"symbol_import:{alias.name}")

    # Filename and subpackage convention matching (e.g., tests/test_types/... -> click.types)
    parts = test_rel_path.split("/")
    stem = Path(test_rel_path).stem
    candidates_from_name: list[str] = []
    if len(parts) >= 3 and parts[1].startswith("test_"):
        candidates_from_name.append(parts[1].removeprefix("test_"))
    if stem.startswith("test_"):
        candidates_from_name.append(stem.removeprefix("test_").lstrip("_"))

    for pkg in sorted(top_packages):
        for suffix in candidates_from_name:
            mod_candidate = f"{pkg}.{suffix}"
            if mod_candidate in known_modules:
                reasons[mod_candidate].add("name_convention")

    related_modules = sorted(reasons.keys())
    mapping_reasons = {k: sorted(v) for k, v in sorted(reasons.items())}
    return sorted(imported_modules), related_modules, mapping_reasons


def analyze_tests(
    repo_root: Path,
    test_entries: list[ManifestFileEntry],
    modules: list[ModuleAnalysis],
) -> TestInventory:
    """Analyze pytest files, fixtures, markers, and source-to-test relationships."""
    pytest_cfg, configured_markers = _read_pytest_config(repo_root)
    known_modules = {m.module_name for m in modules}
    top_packages = {m.split(".")[0] for m in known_modules if m}
    symbol_to_module = _build_symbol_to_module(modules)

    test_files: list[TestFileAnalysis] = []
    conftest_files: list[str] = []
    test_dirs: set[str] = set()
    discovered_markers: set[str] = set()
    source_to_test: dict[str, set[str]] = defaultdict(set)
    parse_errors: list[ParseErrorRecord] = []

    total_test_functions = 0
    total_test_classes = 0
    total_test_methods = 0
    total_fixtures = 0

    for entry in sorted(test_entries, key=lambda e: e.path):
        rel_path = entry.path
        parent_dir = Path(rel_path).parent.as_posix()
        test_dirs.add(parent_dir)
        is_conftest = Path(rel_path).name == "conftest.py"
        if is_conftest:
            conftest_files.append(rel_path)

        try:
            source_text = (repo_root / rel_path).read_text(encoding="utf-8")
            tree = ast.parse(source_text, filename=rel_path)
        except SyntaxError as exc:
            parse_errors.append(
                ParseErrorRecord(
                    path=rel_path,
                    error_type="SyntaxError",
                    message=exc.msg or str(exc),
                    lineno=exc.lineno,
                )
            )
            continue
        except (UnicodeDecodeError, OSError) as exc:
            parse_errors.append(
                ParseErrorRecord(
                    path=rel_path,
                    error_type=type(exc).__name__,
                    message=str(exc),
                )
            )
            continue

        file_markers: set[str] = set(_extract_marker_names(tree))
        test_functions: list[str] = []
        test_classes: list[TestClassInfo] = []
        fixtures: list[FixtureInfo] = []

        for stmt in tree.body:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for dec in stmt.decorator_list:
                    is_fix, scope, autouse = _parse_fixture_decorator(dec)
                    if is_fix:
                        fixtures.append(
                            FixtureInfo(
                                name=stmt.name,
                                file_path=rel_path,
                                scope=scope,
                                autouse=autouse,
                                lineno=stmt.lineno,
                                docstring_summary=_summarize_docstring(stmt),
                            )
                        )
                        break
                if stmt.name.startswith("test_"):
                    test_functions.append(stmt.name)
            elif isinstance(stmt, ast.ClassDef) and stmt.name.startswith("Test"):
                methods = [
                    m.name
                    for m in stmt.body
                    if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and m.name.startswith("test_")
                ]
                cls_markers = _extract_marker_names(stmt)
                test_classes.append(
                    TestClassInfo(
                        name=stmt.name,
                        test_methods=methods,
                        markers=cls_markers,
                        lineno=stmt.lineno,
                    )
                )

        imported_mods, related_mods, mapping_reasons = _infer_source_links(
            tree=tree,
            test_rel_path=rel_path,
            known_modules=known_modules,
            top_packages=top_packages,
            symbol_to_module=symbol_to_module,
        )

        for mod_name in related_mods:
            if not is_conftest:
                source_to_test[mod_name].add(rel_path)

        discovered_markers.update(file_markers)
        total_test_functions += len(test_functions)
        total_test_classes += len(test_classes)
        total_test_methods += sum(len(tc.test_methods) for tc in test_classes)
        total_fixtures += len(fixtures)

        parts = rel_path.split("/")
        subpackage = "/".join(parts[:-1]) if len(parts) > 1 else "."

        test_files.append(
            TestFileAnalysis(
                path=rel_path,
                is_conftest=is_conftest,
                subpackage=subpackage,
                test_functions=test_functions,
                test_classes=test_classes,
                fixtures=fixtures,
                markers_used=sorted(file_markers),
                imported_repo_modules=imported_mods,
                related_source_modules=related_mods,
                mapping_reasons=mapping_reasons,
            )
        )

    actual_test_file_count = sum(
        1
        for tf in test_files
        if not tf.is_conftest and (tf.test_functions or tf.test_classes or Path(tf.path).name.startswith("test_"))
    )

    return TestInventory(
        coverage_collected=False,
        pytest_config=pytest_cfg,
        test_directories=sorted(test_dirs),
        conftest_files=sorted(conftest_files),
        test_files=test_files,
        total_test_files=actual_test_file_count,
        total_test_functions=total_test_functions,
        total_test_classes=total_test_classes,
        total_test_methods=total_test_methods,
        total_test_cases_static=total_test_functions + total_test_methods,
        total_fixtures=total_fixtures,
        configured_markers=configured_markers,
        discovered_markers=sorted(discovered_markers),
        source_to_test_map={
            mod: sorted(files) for mod, files in sorted(source_to_test.items())
        },
        parse_errors=parse_errors,
    )
