"""Repository Scanner: walks repository safely and builds a deterministic manifest."""

from __future__ import annotations

import hashlib
import os
import subprocess
from collections import Counter
from pathlib import Path

from benchmark_pipeline.repo_analyzer.models import GitCommitInfo
from benchmark_pipeline.repo_analyzer.models import ManifestFileEntry
from benchmark_pipeline.repo_analyzer.models import ProjectStructure
from benchmark_pipeline.repo_analyzer.models import RepositoryManifest

EXCLUDED_DIR_NAMES: frozenset[str] = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        ".venv",
        "venv",
        "env",
        ".env",
        ".tox",
        ".nox",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        ".hypothesis",
        "node_modules",
        "dist",
        "build",
        "_build",
        "htmlcov",
        ".eggs",
    }
)

EXCLUDED_FILE_SUFFIXES: tuple[str, ...] = (".pyc", ".pyo", ".pyd")
DOC_EXTENSIONS: frozenset[str] = frozenset({".md", ".rst", ".txt"})
CONFIG_NAMES: frozenset[str] = frozenset(
    {
        "pyproject.toml",
        "setup.py",
        "setup.cfg",
        "uv.lock",
        "requirements.txt",
        ".pre-commit-config.yaml",
        ".readthedocs.yaml",
        ".editorconfig",
        ".gitignore",
        "tox.ini",
        "Makefile",
    }
)


def _run_git(repo_root: Path, args: list[str]) -> str:
    """Run a read-only git command against repo_root and return stripped stdout."""
    completed = subprocess.run(
        ["git", "-C", str(repo_root), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if completed.returncode != 0:
        return ""
    return completed.stdout.strip()


def collect_git_info(repo_root: Path) -> tuple[str, str, GitCommitInfo]:
    """Collect read-only repository name, remote URL, and commit metadata."""
    top_level = _run_git(repo_root, ["rev-parse", "--show-toplevel"])
    is_exact_git_repo = bool(top_level) and Path(top_level).resolve() == repo_root.resolve()
    if not is_exact_git_repo:
        return (
            repo_root.name,
            "",
            GitCommitInfo(
                commit_hash="",
                short_hash="",
                commit_date="",
                commit_subject="",
                branch_or_ref="",
                tags=[],
                working_tree_clean=False,
            ),
        )

    remote_url = _run_git(repo_root, ["config", "--get", "remote.origin.url"])
    repo_name = _infer_repo_name(remote_url, repo_root)

    commit_hash = _run_git(repo_root, ["rev-parse", "HEAD"])
    short_hash = _run_git(repo_root, ["rev-parse", "--short", "HEAD"])
    commit_date = _run_git(repo_root, ["show", "-s", "--format=%ci", "HEAD"])
    commit_subject = _run_git(repo_root, ["show", "-s", "--format=%s", "HEAD"])
    branch_ref = _run_git(repo_root, ["rev-parse", "--abbrev-ref", "HEAD"])
    tags_raw = _run_git(repo_root, ["tag", "--points-at", "HEAD"])
    tags = sorted(t for t in tags_raw.splitlines() if t.strip())
    status_raw = _run_git(repo_root, ["status", "--porcelain"])

    info = GitCommitInfo(
        commit_hash=commit_hash,
        short_hash=short_hash,
        commit_date=commit_date,
        commit_subject=commit_subject,
        branch_or_ref=branch_ref,
        tags=tags,
        working_tree_clean=(status_raw == ""),
    )
    return repo_name, remote_url, info


def _infer_repo_name(remote_url: str, repo_root: Path) -> str:
    """Extract 'owner/repo' from a GitHub URL when possible."""
    if not remote_url:
        return repo_root.name
    cleaned = remote_url.removesuffix(".git").rstrip("/")
    if "github.com" in cleaned:
        separator = ":" if ":" in cleaned and not cleaned.startswith("http") else "/"
        parts = cleaned.split(separator)
        if len(parts) >= 2:
            return f"{parts[-2]}/{parts[-1]}"
    return repo_root.name


def _should_exclude_dir(name: str) -> bool:
    """Return True if a directory name matches excluded cache/vcs/venv patterns."""
    return name in EXCLUDED_DIR_NAMES or name.endswith(".egg-info")


def _detect_source_roots(repo_root: Path, top_dirs: list[str]) -> tuple[str, list[str], list[str]]:
    """Detect src-layout vs flat-layout source roots and top-level packages."""
    src_dir = repo_root / "src"
    if src_dir.is_dir():
        packages = sorted(
            p.relative_to(repo_root).as_posix()
            for p in src_dir.iterdir()
            if p.is_dir() and not _should_exclude_dir(p.name) and (p / "__init__.py").is_file()
        )
        if packages:
            return "src-layout", ["src"], packages

    packages = sorted(
        d
        for d in top_dirs
        if d not in {"tests", "test", "docs", "examples", "scripts"}
        and (repo_root / d / "__init__.py").is_file()
    )
    layout = "flat-package-layout" if packages else "custom-layout"
    return layout, ["."], packages


def _categorize_file(rel_path: str, source_roots: list[str]) -> str:
    """Classify a repository relative path into a deterministic file category."""
    parts = rel_path.split("/")
    top = parts[0]
    name = parts[-1]
    suffix = Path(name).suffix.lower()

    if top in {"tests", "test"} or name.startswith("test_") or name.endswith("_test.py"):
        if suffix == ".py":
            return "python_test"
        return "test_asset"

    if top in {"docs", "doc"}:
        if suffix == ".py":
            return "doc_script"
        return "documentation" if suffix in DOC_EXTENSIONS else "doc_asset"

    if top in {"examples", "example"}:
        return "example_python" if suffix == ".py" else "example_asset"

    if name in CONFIG_NAMES or top.startswith(".") or suffix in {".toml", ".yaml", ".yml", ".ini", ".cfg"}:
        return "config"

    if suffix == ".py":
        is_under_src = "src" in source_roots and top == "src"
        if is_under_src or source_roots == ["."]:
            return "python_source"
        return "python_other"

    if suffix in DOC_EXTENSIONS and len(parts) == 1:
        return "documentation"

    return "other"


def _file_sha256_and_lines(path: Path) -> tuple[str, int | None]:
    """Compute SHA-256 digest and line count for text files."""
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if b"\x00" in data[:4096]:
        return digest, None
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return digest, None
    return digest, len(text.splitlines())


def scan_repository(repo_root: Path) -> RepositoryManifest:
    """Scan repo_root deterministically and return a complete RepositoryManifest."""
    resolved_root = repo_root.resolve()
    if not resolved_root.is_dir():
        raise FileNotFoundError(f"Repository path does not exist: {resolved_root}")

    repo_name, remote_url, commit_info = collect_git_info(resolved_root)

    top_dirs = sorted(
        entry.name
        for entry in resolved_root.iterdir()
        if entry.is_dir() and not _should_exclude_dir(entry.name)
    )
    top_files = sorted(
        entry.name for entry in resolved_root.iterdir() if entry.is_file()
    )
    layout_style, source_roots, package_dirs = _detect_source_roots(resolved_root, top_dirs)

    test_dirs = [d for d in top_dirs if d in {"tests", "test"}]
    docs_dirs = [d for d in top_dirs if d in {"docs", "doc"}]
    example_dirs = [d for d in top_dirs if d in {"examples", "example"}]

    dir_count = 0
    entries: list[ManifestFileEntry] = []
    category_counts: Counter[str] = Counter()
    extension_counts: Counter[str] = Counter()

    for current_dir, dirnames, filenames in os.walk(resolved_root, topdown=True):
        dirnames[:] = sorted(d for d in dirnames if not _should_exclude_dir(d))
        current_path = Path(current_dir)
        if current_path != resolved_root:
            dir_count += 1

        for fname in sorted(filenames):
            if fname.endswith(EXCLUDED_FILE_SUFFIXES):
                continue
            fpath = current_path / fname
            rel_path = fpath.relative_to(resolved_root).as_posix()
            category = _categorize_file(rel_path, source_roots)
            ext = fpath.suffix.lower() if fpath.suffix else "(no_ext)"
            digest, line_count = _file_sha256_and_lines(fpath)
            entries.append(
                ManifestFileEntry(
                    path=rel_path,
                    category=category,
                    extension=ext,
                    size_bytes=fpath.stat().st_size,
                    line_count=line_count,
                    sha256=digest,
                )
            )
            category_counts[category] += 1
            extension_counts[ext] += 1

    entries.sort(key=lambda item: item.path)

    structure = ProjectStructure(
        layout_style=layout_style,
        top_level_directories=top_dirs,
        top_level_files=top_files,
        source_roots=source_roots,
        package_directories=package_dirs,
        test_directories=test_dirs,
        docs_directories=docs_dirs,
        example_directories=example_dirs,
    )

    return RepositoryManifest(
        repository_name=repo_name,
        repository_url=remote_url,
        root_path=resolved_root.as_posix(),
        base_commit=commit_info,
        excluded_patterns=sorted([*EXCLUDED_DIR_NAMES, "*.egg-info", "*.pyc", "*.pyo", "*.pyd"]),
        total_directories=dir_count,
        total_files=len(entries),
        category_counts=dict(sorted(category_counts.items())),
        extension_counts=dict(sorted(extension_counts.items())),
        project_structure=structure,
        files=entries,
    )
