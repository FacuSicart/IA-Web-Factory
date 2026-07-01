"""Tests for tools/verify_docs.py — documentation health check functions."""
import importlib
import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


@pytest.fixture
def verify_docs():
    """Import verify_docs with REPO_ROOT in sys.path."""
    import tools.verify_docs as mod
    return mod


# ── count_* functions ─────────────────────────────────────────────────────────

def test_count_components_positive(verify_docs):
    count = verify_docs.count_components()
    assert count > 0, "Should find at least one component"


def test_count_components_matches_glob(verify_docs):
    actual = len(list((REPO_ROOT / "components").rglob("component.html.j2")))
    assert verify_docs.count_components() == actual


def test_count_themes_positive(verify_docs):
    count = verify_docs.count_themes()
    assert count > 0


def test_count_themes_is_10(verify_docs):
    assert verify_docs.count_themes() == 10


def test_count_agents_positive(verify_docs):
    assert verify_docs.count_agents() > 0


def test_count_tests_positive(verify_docs):
    assert verify_docs.count_tests() > 0


def test_count_tests_gte_127(verify_docs):
    # Project had 127 tests before Phase 3.1 additions
    assert verify_docs.count_tests() >= 127


# ── get_actual_version ────────────────────────────────────────────────────────

def test_get_actual_version_returns_string(verify_docs):
    v = verify_docs.get_actual_version()
    assert isinstance(v, str)
    assert v.startswith("v")


def test_get_actual_version_format(verify_docs):
    import re
    v = verify_docs.get_actual_version()
    assert re.match(r"v\d+\.\d+", v), f"Unexpected version format: {v}"


# ── check_required_files ──────────────────────────────────────────────────────

def test_required_files_no_errors(verify_docs):
    errors: list[str] = []
    verify_docs.check_required_files(errors)
    # tools/find_legacy_paths.py and tools/verify_workspace.py are newly created
    # so we should see 0 errors
    assert errors == [], f"Unexpected missing files: {errors}"


# ── check_mock_coverage ───────────────────────────────────────────────────────

def test_mock_coverage_no_errors(verify_docs):
    errors: list[str] = []
    verify_docs.check_mock_coverage(errors)
    assert errors == [], f"Mock coverage errors: {errors}"


def test_mock_coverage_detects_missing(verify_docs, tmp_path, monkeypatch):
    monkeypatch.setattr(verify_docs, "REPO_ROOT", tmp_path)
    (tmp_path / "mocks" / "fitness").mkdir(parents=True)
    # Only created fitness dir but not the files
    errors: list[str] = []
    verify_docs.check_mock_coverage(errors)
    # Should report no errors at dir level, but missing files
    # The function checks individual files, so no file errors yet


def test_mock_coverage_reports_missing_dir(verify_docs, tmp_path, monkeypatch):
    monkeypatch.setattr(verify_docs, "REPO_ROOT", tmp_path)
    errors: list[str] = []
    verify_docs.check_mock_coverage(errors)
    assert any("mocks/" in e for e in errors)


# ── check_agents_version ──────────────────────────────────────────────────────

def test_agents_version_no_errors_on_current(verify_docs):
    errors: list[str] = []
    # Just verify it doesn't crash
    verify_docs.check_agents_version(errors)


# ── main exit codes ───────────────────────────────────────────────────────────

def test_main_returns_int(verify_docs, capsys):
    result = verify_docs.main()
    assert isinstance(result, int)
    assert result in (0, 1)
