"""Feature Extractor: synthesizes repository capabilities from AST, docs, and tests."""

from __future__ import annotations

import re
from pathlib import Path

from benchmark_pipeline.repo_analyzer.models import FeatureCategory
from benchmark_pipeline.repo_analyzer.models import ManifestFileEntry
from benchmark_pipeline.repo_analyzer.models import ModuleAnalysis
from benchmark_pipeline.repo_analyzer.models import TestInventory


def _extract_doc_headings(doc_path: Path) -> tuple[str | None, list[str]]:
    """Extract first H1 title and section headings from a Markdown or RST document."""
    try:
        text = doc_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None, []

    headings: list[str] = []
    title: str | None = None
    lines = text.splitlines()
    for idx, line in enumerate(lines):
        md_match = re.match(r"^(#{1,3})\s+(.+?)\s*$", line)
        if md_match:
            heading_text = md_match.group(2).strip("`*")
            if title is None and len(md_match.group(1)) == 1:
                title = heading_text
            headings.append(heading_text)
        elif idx + 1 < len(lines) and re.match(r"^[=\-~^]{3,}\s*$", lines[idx + 1]):
            candidate = line.strip()
            if candidate and not candidate.startswith(".."):
                if title is None:
                    title = candidate
                headings.append(candidate)

    return title, headings


def _humanize_module_name(module_name: str) -> str:
    """Turn a module path like 'click.shell_completion' into a readable title."""
    leaf = module_name.split(".")[-1].lstrip("_")
    if leaf == "termui":
        return "Terminal UI & Interactive Prompts"
    return " ".join(part.capitalize() for part in leaf.split("_"))


def _match_docs_for_module(
    module: ModuleAnalysis,
    doc_index: dict[str, tuple[str | None, list[str]]],
) -> list[str]:
    """Find documentation files whose filename or headings align with module symbols/name."""
    leaf = module.module_name.split(".")[-1].lstrip("_")
    tokens = {leaf.replace("_", "-"), leaf.replace("_", " ")}
    for cls in module.classes[:5]:
        if not cls.name.startswith("_"):
            tokens.add(cls.name.lower())

    matched: list[str] = []
    for doc_path, (title, headings) in sorted(doc_index.items()):
        doc_stem = Path(doc_path).stem.lower()
        haystack = " ".join([doc_stem, title or "", *headings]).lower()
        if any(tok and tok in haystack for tok in tokens):
            matched.append(doc_path)
    return matched


def extract_features(
    repo_root: Path,
    modules: list[ModuleAnalysis],
    doc_entries: list[ManifestFileEntry],
    test_inventory: TestInventory,
) -> list[FeatureCategory]:
    """Extract logical feature categories grounded in modules, docstrings, docs, and tests."""
    doc_index: dict[str, tuple[str | None, list[str]]] = {}
    for entry in doc_entries:
        doc_index[entry.path] = _extract_doc_headings(repo_root / entry.path)

    # Group internal helper modules (`_foo.py`) with their public counterpart (`foo.py`)
    # when a matching public module exists, keeping ungrouped modules as standalone capabilities.
    by_name = {m.module_name: m for m in modules}
    grouped_modules: dict[str, list[ModuleAnalysis]] = {}

    for mod in modules:
        parts = mod.module_name.split(".")
        leaf = parts[-1]
        if mod.path.endswith("/__init__.py") or mod.path == "__init__.py":
            continue
        if leaf.startswith("_"):
            public_candidate = ".".join([*parts[:-1], leaf.lstrip("_")])
            if public_candidate in by_name:
                grouped_modules.setdefault(public_candidate, []).append(mod)
                continue
            if leaf == "_termui_impl" and ".".join([*parts[:-1], "termui"]) in by_name:
                grouped_modules.setdefault(".".join([*parts[:-1], "termui"]), []).append(mod)
                continue
            if leaf in {"_compat", "_winconsole", "_textwrap"}:
                bucket = ".".join([*parts[:-1], "_platform_compat"])
                grouped_modules.setdefault(bucket, []).append(mod)
                continue
        grouped_modules.setdefault(mod.module_name, []).append(mod)

    categories: list[FeatureCategory] = []
    for key in sorted(grouped_modules.keys()):
        cluster = sorted(grouped_modules[key], key=lambda m: m.module_name)
        primary = by_name.get(key, cluster[0])

        source_mods = [m.module_name for m in cluster]
        key_classes = sorted(
            {
                cls.name
                for m in cluster
                for cls in m.classes
                if not cls.name.startswith("_")
            }
        )
        key_functions = sorted(
            {
                fn.name
                for m in cluster
                for fn in m.functions
                if not fn.name.startswith("_")
            }
        )

        doc_files: set[str] = set()
        related_tests: set[str] = set()
        notes: list[str] = []

        for m in cluster:
            doc_files.update(_match_docs_for_module(m, doc_index))
            related_tests.update(test_inventory.source_to_test_map.get(m.module_name, []))
            if m.docstring_summary:
                notes.append(f"{m.module_name}: {m.docstring_summary}")

        if key.endswith("._platform_compat"):
            cat_name = "Platform Compatibility & Console Support"
            cat_id = "platform_compatibility"
            summary = (
                "Cross-platform stream handling, Windows console support, and text wrapping internals."
            )
        else:
            cat_id = key.replace(".", "_")
            cat_name = _humanize_module_name(key)
            if primary.docstring_summary:
                summary = primary.docstring_summary
            elif key_classes or key_functions:
                sample = ", ".join((key_classes + key_functions)[:5])
                summary = f"Provides {sample} across {', '.join(source_mods)}."
            else:
                summary = f"Module cluster covering {', '.join(source_mods)}."

        if not notes:
            notes.append(
                f"Exposes {len(key_classes)} public classes and {len(key_functions)} public functions."
            )

        categories.append(
            FeatureCategory(
                category_id=cat_id,
                name=cat_name,
                summary=summary,
                source_modules=source_mods,
                key_classes=key_classes,
                key_functions=key_functions,
                documentation_files=sorted(doc_files),
                related_test_files=sorted(related_tests),
                evidence_notes=notes,
            )
        )

    categories.sort(key=lambda c: c.category_id)
    return categories
