"""AST Analyzer: extracts classes, functions, arguments, imports, decorators, and module graphs."""

from __future__ import annotations

import ast
from collections import defaultdict
from pathlib import Path

from benchmark_pipeline.repo_analyzer.models import ArgumentInfo
from benchmark_pipeline.repo_analyzer.models import ClassInfo
from benchmark_pipeline.repo_analyzer.models import FunctionInfo
from benchmark_pipeline.repo_analyzer.models import ImportRecord
from benchmark_pipeline.repo_analyzer.models import InheritanceEdge
from benchmark_pipeline.repo_analyzer.models import ManifestFileEntry
from benchmark_pipeline.repo_analyzer.models import ModuleAnalysis
from benchmark_pipeline.repo_analyzer.models import ModuleRelationships
from benchmark_pipeline.repo_analyzer.models import ParseErrorRecord


def _safe_unparse(node: ast.AST | None) -> str | None:
    """Safely unparse an AST node back to source text."""
    if node is None:
        return None
    try:
        return ast.unparse(node)
    except Exception:
        return None


def _summarize_docstring(node: ast.AST) -> str | None:
    """Return the first non-empty line of a docstring if present."""
    if not isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
        return None
    doc = ast.get_docstring(node)
    if not doc:
        return None
    for line in doc.splitlines():
        stripped = line.strip()
        if stripped:
            return stripped
    return None


def _extract_arguments(args: ast.arguments) -> list[ArgumentInfo]:
    """Extract positional-only, positional, vararg, kwonly, and kwarg definitions."""
    extracted: list[ArgumentInfo] = []

    positional = list(args.posonlyargs) + list(args.args)
    pos_defaults_offset = len(positional) - len(args.defaults)
    posonly_count = len(args.posonlyargs)

    for idx, arg in enumerate(positional):
        kind = "posonly" if idx < posonly_count else "positional_or_keyword"
        default_idx = idx - pos_defaults_offset
        default_node = args.defaults[default_idx] if default_idx >= 0 else None
        extracted.append(
            ArgumentInfo(
                name=arg.arg,
                kind=kind,
                annotation=_safe_unparse(arg.annotation),
                default=_safe_unparse(default_node),
            )
        )

    if args.vararg is not None:
        extracted.append(
            ArgumentInfo(
                name=f"*{args.vararg.arg}",
                kind="vararg",
                annotation=_safe_unparse(args.vararg.annotation),
            )
        )

    for kwarg_node, default_node in zip(args.kwonlyargs, args.kw_defaults):
        extracted.append(
            ArgumentInfo(
                name=kwarg_node.arg,
                kind="kwonly",
                annotation=_safe_unparse(kwarg_node.annotation),
                default=_safe_unparse(default_node),
            )
        )

    if args.kwarg is not None:
        extracted.append(
            ArgumentInfo(
                name=f"**{args.kwarg.arg}",
                kind="kwarg",
                annotation=_safe_unparse(args.kwarg.annotation),
            )
        )

    return extracted


def _extract_function(node: ast.FunctionDef | ast.AsyncFunctionDef, qual_prefix: str = "") -> FunctionInfo:
    """Extract FunctionInfo from a FunctionDef or AsyncFunctionDef AST node."""
    qualname = f"{qual_prefix}.{node.name}" if qual_prefix else node.name
    decorators = [d for d in (_safe_unparse(dec) for dec in node.decorator_list) if d]
    return FunctionInfo(
        name=node.name,
        qualname=qualname,
        is_async=isinstance(node, ast.AsyncFunctionDef),
        decorators=decorators,
        arguments=_extract_arguments(node.args),
        return_annotation=_safe_unparse(node.returns),
        docstring_summary=_summarize_docstring(node),
        lineno=node.lineno,
        end_lineno=getattr(node, "end_lineno", None),
    )


def _extract_class(node: ast.ClassDef) -> ClassInfo:
    """Extract ClassInfo including base classes, decorators, and methods."""
    bases = [b for b in (_safe_unparse(base) for base in node.bases) if b]
    decorators = [d for d in (_safe_unparse(dec) for dec in node.decorator_list) if d]
    methods = [
        _extract_function(stmt, qual_prefix=node.name)
        for stmt in node.body
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]
    return ClassInfo(
        name=node.name,
        qualname=node.name,
        bases=bases,
        decorators=decorators,
        docstring_summary=_summarize_docstring(node),
        lineno=node.lineno,
        end_lineno=getattr(node, "end_lineno", None),
        methods=methods,
    )


def _derive_module_name(rel_path: str, source_roots: list[str]) -> str:
    """Convert a source file relative path into a dotted Python module name."""
    cleaned = rel_path
    for root in source_roots:
        if root != "." and cleaned.startswith(f"{root}/"):
            cleaned = cleaned[len(root) + 1 :]
            break
    if cleaned.endswith("/__init__.py"):
        cleaned = cleaned[: -len("/__init__.py")]
    elif cleaned.endswith(".py"):
        cleaned = cleaned[: -len(".py")]
    return cleaned.replace("/", ".")


def _resolve_relative_import(current_module: str, is_init: bool, module: str | None, level: int) -> str:
    """Resolve a relative import (level > 0) against the importing module."""
    if level == 0:
        return module or ""
    parts = current_module.split(".")
    package_parts = parts if is_init else parts[:-1]
    drop = max(level - 1, 0)
    base_parts = package_parts[: len(package_parts) - drop] if drop <= len(package_parts) else []
    if module:
        return ".".join([*base_parts, module])
    return ".".join(base_parts)


def _extract_explicit_all(tree: ast.Module) -> list[str] | None:
    """Extract string literals from top-level `__all__ = [...]` if present."""
    for stmt in tree.body:
        target_value: ast.AST | None = None
        if isinstance(stmt, ast.Assign):
            for target in stmt.targets:
                if isinstance(target, ast.Name) and target.id == "__all__":
                    target_value = stmt.value
                    break
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
            if stmt.target.id == "__all__":
                target_value = stmt.value
        if isinstance(target_value, (ast.List, ast.Tuple)):
            items = [
                elt.value
                for elt in target_value.elts
                if isinstance(elt, ast.Constant) and isinstance(elt.value, str)
            ]
            return items
    return None


def _extract_imports(
    tree: ast.Module,
    module_name: str,
    is_init: bool,
    known_modules: set[str],
) -> list[ImportRecord]:
    """Extract all import statements from a module AST."""
    records: list[ImportRecord] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                resolved = alias.name if alias.name in known_modules else None
                records.append(
                    ImportRecord(
                        kind="import",
                        module=alias.name,
                        names=[],
                        level=0,
                        resolved_module=resolved,
                    )
                )
        elif isinstance(node, ast.ImportFrom):
            resolved_base = _resolve_relative_import(
                module_name, is_init, node.module, node.level
            )
            imported_names = [alias.name for alias in node.names]
            resolved_target = resolved_base if resolved_base in known_modules else None
            if resolved_target is None and resolved_base:
                for name in imported_names:
                    candidate = f"{resolved_base}.{name}"
                    if candidate in known_modules:
                        resolved_target = candidate
                        break
            records.append(
                ImportRecord(
                    kind="from_import",
                    module=node.module or "",
                    names=imported_names,
                    level=node.level,
                    resolved_module=resolved_target or (resolved_base if node.level > 0 else None),
                )
            )
    records.sort(key=lambda r: (r.kind, r.module, r.level, tuple(r.names)))
    return records


def _build_symbol_index(modules: list[ModuleAnalysis]) -> dict[str, set[str]]:
    """Map class names to the internal modules defining them."""
    index: dict[str, set[str]] = defaultdict(set)
    for mod in modules:
        for cls in mod.classes:
            index[cls.name].add(mod.module_name)
    return index


def _build_module_relationships(
    modules: list[ModuleAnalysis],
    top_level_packages: set[str],
) -> ModuleRelationships:
    """Compute internal import graph, reverse import map, external imports, and inheritance."""
    known_modules = {m.module_name for m in modules}
    internal_imports: dict[str, set[str]] = {m.module_name: set() for m in modules}
    imported_by: dict[str, set[str]] = {m.module_name: set() for m in modules}
    external_imports: dict[str, set[str]] = {}
    symbol_index = _build_symbol_index(modules)
    inheritance_edges: list[InheritanceEdge] = []
    extension_bases: dict[str, set[str]] = defaultdict(set)

    for mod in modules:
        ext_set: set[str] = set()
        for imp in mod.imports:
            target = imp.resolved_module
            if target and target in known_modules and target != mod.module_name:
                internal_imports[mod.module_name].add(target)
                imported_by[target].add(mod.module_name)
                continue

            if imp.level > 0:
                continue

            root_pkg = imp.module.split(".")[0] if imp.module else ""
            if root_pkg and root_pkg not in top_level_packages:
                ext_set.add(root_pkg)
            elif imp.kind == "from_import":
                for name in imp.names:
                    candidate = f"{imp.module}.{name}" if imp.module else name
                    if candidate in known_modules and candidate != mod.module_name:
                        internal_imports[mod.module_name].add(candidate)
                        imported_by[candidate].add(mod.module_name)

        if ext_set:
            external_imports[mod.module_name] = ext_set

        for cls in mod.classes:
            for base_expr in cls.bases:
                base_simple = base_expr.split(".")[-1].split("[")[0]
                candidate_modules = symbol_index.get(base_simple, set())
                resolved_base_mod = (
                    sorted(candidate_modules)[0] if len(candidate_modules) == 1 else None
                )
                inheritance_edges.append(
                    InheritanceEdge(
                        child_module=mod.module_name,
                        child_class=cls.name,
                        base_expression=base_expr,
                        resolved_base_module=resolved_base_mod,
                    )
                )
                if candidate_modules:
                    extension_bases[base_simple].add(f"{mod.module_name}.{cls.name}")

    inheritance_edges.sort(key=lambda e: (e.child_module, e.child_class, e.base_expression))
    return ModuleRelationships(
        internal_imports={k: sorted(v) for k, v in sorted(internal_imports.items())},
        imported_by={k: sorted(v) for k, v in sorted(imported_by.items())},
        external_imports_by_module={
            k: sorted(v) for k, v in sorted(external_imports.items())
        },
        inheritance_edges=inheritance_edges,
        extension_base_classes={
            k: sorted(v) for k, v in sorted(extension_bases.items())
        },
    )


def analyze_python_sources(
    repo_root: Path,
    source_entries: list[ManifestFileEntry],
    source_roots: list[str],
) -> tuple[list[ModuleAnalysis], ModuleRelationships, list[ParseErrorRecord]]:
    """Parse all Python source files via AST and build module relationships."""
    path_to_module = {
        entry.path: _derive_module_name(entry.path, source_roots)
        for entry in source_entries
    }
    known_modules = set(path_to_module.values())
    top_level_packages = {mod.split(".")[0] for mod in known_modules if mod}

    modules: list[ModuleAnalysis] = []
    parse_errors: list[ParseErrorRecord] = []

    for entry in sorted(source_entries, key=lambda e: e.path):
        full_path = repo_root / entry.path
        module_name = path_to_module[entry.path]
        is_init = entry.path.endswith("/__init__.py") or entry.path == "__init__.py"

        try:
            source_text = full_path.read_text(encoding="utf-8")
            tree = ast.parse(source_text, filename=entry.path)
        except SyntaxError as exc:
            parse_errors.append(
                ParseErrorRecord(
                    path=entry.path,
                    error_type="SyntaxError",
                    message=exc.msg or str(exc),
                    lineno=exc.lineno,
                )
            )
            continue
        except (UnicodeDecodeError, OSError) as exc:
            parse_errors.append(
                ParseErrorRecord(
                    path=entry.path,
                    error_type=type(exc).__name__,
                    message=str(exc),
                )
            )
            continue

        classes: list[ClassInfo] = []
        functions: list[FunctionInfo] = []
        for stmt in tree.body:
            if isinstance(stmt, ast.ClassDef):
                classes.append(_extract_class(stmt))
            elif isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions.append(_extract_function(stmt))

        explicit_all = _extract_explicit_all(tree)
        if explicit_all is not None:
            public_symbols = list(explicit_all)
        else:
            public_symbols = sorted(
                [c.name for c in classes if not c.name.startswith("_")]
                + [f.name for f in functions if not f.name.startswith("_")]
            )

        imports = _extract_imports(tree, module_name, is_init, known_modules)
        modules.append(
            ModuleAnalysis(
                path=entry.path,
                module_name=module_name,
                line_count=len(source_text.splitlines()),
                docstring_summary=_summarize_docstring(tree),
                public_symbols=public_symbols,
                explicit_all=explicit_all,
                imports=imports,
                classes=classes,
                functions=functions,
            )
        )

    modules.sort(key=lambda m: m.module_name)
    relationships = _build_module_relationships(modules, top_level_packages)
    return modules, relationships, parse_errors
