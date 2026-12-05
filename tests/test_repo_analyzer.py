"""Tests for the Phase 2 Repository Analysis Engine."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from benchmark_pipeline.repo_analyzer.engine import RepositoryAnalyzerEngine

REPO_ROOT = Path(__file__).resolve().parents[1]
CLICK_BASELINE = REPO_ROOT / "baselines" / "click"
EXPECTED_CLICK_COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"


def test_generic_repo_analysis_and_syntax_error_handling(tmp_path: Path) -> None:
    """Analyzer handles arbitrary Python repos, exclusions, and SyntaxErrors gracefully."""
    repo = tmp_path / "sample_pkg"
    (repo / "src" / "sample").mkdir(parents=True)
    (repo / "tests").mkdir()
    (repo / "docs").mkdir()
    (repo / "__pycache__").mkdir()
    (repo / ".venv").mkdir()

    (repo / "pyproject.toml").write_text(
        """
[project]
name = "sample-pkg"
version = "0.2.0"
requires-python = ">=3.11"
dependencies = ["pydantic>=2.0"]

[dependency-groups]
tests = ["pytest>=8.0"]

[tool.pytest.ini_options]
markers = ["slow: slow tests"]
""".strip()
        + "\n",
        encoding="utf-8",
    )
    (repo / "requirements-dev.txt").write_text("ruff>=0.5\n# comment\n", encoding="utf-8")
    (repo / "docs" / "guide.md").write_text("# User Guide\n\n## BasePlugin\n", encoding="utf-8")
    (repo / "src" / "sample" / "__init__.py").write_text(
        '"""Sample package."""\nfrom .core import BasePlugin, CustomPlugin\n__all__ = ["BasePlugin", "CustomPlugin"]\n',
        encoding="utf-8",
    )
    (repo / "src" / "sample" / "core.py").write_text(
        '''"""Core plugin module."""

def register(name: str) -> str:
    """Register plugin name."""
    return name

class BasePlugin:
    """Base plugin contract."""
    def run(self, item: str, *, strict: bool = False) -> str:
        return item

class CustomPlugin(BasePlugin):
    """Custom plugin implementation."""
    pass
''',
        encoding="utf-8",
    )
    (repo / "src" / "sample" / "broken.py").write_text("def invalid(:\n", encoding="utf-8")
    (repo / "__pycache__" / "ignored.py").write_text("x = 1\n", encoding="utf-8")
    (repo / ".venv" / "ignored.py").write_text("x = 2\n", encoding="utf-8")
    (repo / "tests" / "conftest.py").write_text(
        'import pytest\n\n@pytest.fixture(scope="module")\ndef plugin_name():\n    return "demo"\n',
        encoding="utf-8",
    )
    (repo / "tests" / "test_core.py").write_text(
        'import pytest\nfrom sample.core import CustomPlugin\n\n@pytest.mark.slow\ndef test_custom(plugin_name):\n    assert CustomPlugin().run(plugin_name) == "demo"\n',
        encoding="utf-8",
    )

    out_dir = tmp_path / "out"
    engine = RepositoryAnalyzerEngine()
    manifest, report, written = engine.analyze(repo, output_dir=out_dir)

    scanned_paths = {f.path for f in manifest.files}
    assert "__pycache__/ignored.py" not in scanned_paths
    assert ".venv/ignored.py" not in scanned_paths
    assert "src/sample/core.py" in scanned_paths

    assert len(report.parse_errors) == 1
    assert report.parse_errors[0].path == "src/sample/broken.py"
    assert report.parse_errors[0].error_type == "SyntaxError"

    assert report.dependencies.runtime_dependencies == ["pydantic>=2.0"]
    assert report.dependencies.requirements_files == {"requirements-dev.txt": ["ruff>=0.5"]}
    assert report.test_inventory.coverage_collected is False
    assert report.test_inventory.total_fixtures == 1
    assert report.test_inventory.total_test_cases_static == 1
    assert "sample.core" in report.test_inventory.source_to_test_map
    assert "BasePlugin" in report.module_relationships.extension_base_classes
    assert len(report.feature_opportunities) >= 2
    assert report.base_commit.commit_hash == ""
    assert written["analysis_report_json"].is_file()
    assert written["analysis_report_md"].is_file()
    assert written["repository_manifest"].is_file()


@pytest.mark.skipif(not CLICK_BASELINE.is_dir(), reason="Click baseline clone not present")
def test_click_baseline_analysis_and_reproducibility(tmp_path: Path) -> None:
    """Analyzer discovers all click modules, passes schema checks, and is byte-reproducible."""
    engine = RepositoryAnalyzerEngine()
    run1_dir = tmp_path / "run1"
    run2_dir = tmp_path / "run2"

    manifest1, report1, written1 = engine.analyze(CLICK_BASELINE, output_dir=run1_dir)
    _, report2, written2 = engine.analyze(CLICK_BASELINE, output_dir=run2_dir)

    assert report1.repository_name == "pallets/click"
    assert report1.base_commit.commit_hash == EXPECTED_CLICK_COMMIT
    assert report1.base_commit.working_tree_clean is True
    assert report1.parse_errors == []

    # Verify all 17 src/click/*.py modules are discovered and parsed
    src_paths = {entry.path for entry in report1.source_file_inventory}
    assert len(src_paths) == 17
    assert "src/click/core.py" in src_paths
    assert "src/click/types.py" in src_paths
    assert "src/click/shell_completion.py" in src_paths

    # Verify AST extraction & test inventory
    assert report1.summary_statistics.total_classes > 30
    assert report1.summary_statistics.total_methods > 150
    assert report1.test_inventory.coverage_collected is False
    assert report1.test_inventory.total_test_files >= 30
    assert report1.test_inventory.total_test_cases_static > 300
    assert "stress" in report1.test_inventory.configured_markers
    assert len(report1.existing_features) >= 8
    assert len(report1.feature_opportunities) >= 5

    # Verify required JSON keys
    parsed = json.loads(written1["analysis_report_json"].read_text(encoding="utf-8"))
    for key in (
        "repository_name",
        "repository_url",
        "base_commit",
        "repository_language",
        "project_structure",
        "source_file_inventory",
        "classes_and_functions",
        "dependencies",
        "test_inventory",
        "existing_features",
        "module_relationships",
        "feature_opportunities",
    ):
        assert key in parsed

    # Verify byte-for-byte deterministic reproducibility across two independent runs
    assert report1.model_dump() == report2.model_dump()
    for artifact_key in ("repository_manifest", "analysis_report_json", "analysis_report_md"):
        assert written1[artifact_key].read_bytes() == written2[artifact_key].read_bytes()
    assert manifest1.total_files > 100
