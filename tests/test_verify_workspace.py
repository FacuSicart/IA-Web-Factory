"""Tests for tools/verify_workspace.py — workspace health check."""
import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import tools.verify_workspace as vw_module
from tools.verify_workspace import (
    check_artifacts,
    check_brief,
    check_directory_structure,
    check_workspace_json,
    check_workspace_exists,
    main,
)


@pytest.fixture
def ws_root(tmp_path) -> Path:
    """Empty workspace directory."""
    root = tmp_path / "workspaces" / "test-client"
    root.mkdir(parents=True)
    return root


@pytest.fixture
def full_workspace(ws_root) -> Path:
    """Workspace with all expected structure and files."""
    (ws_root / "artifacts").mkdir()
    (ws_root / "output" / "site").mkdir(parents=True)
    (ws_root / "assets").mkdir()
    (ws_root / "executions").mkdir()
    (ws_root / "references").mkdir()
    (ws_root / "notes").mkdir()
    (ws_root / "brand").mkdir()
    (ws_root / "brief.md").write_text("Cliente: Test\nRubro: tech", encoding="utf-8")
    (ws_root / "workspace.json").write_text(json.dumps({
        "workspace": "test-client",
        "created_at": "2026-06-30T00:00:00",
        "status": "completed",
        "executions_count": 1,
        "last_execution": "run-0001",
    }), encoding="utf-8")
    return ws_root


# ── check_workspace_exists ────────────────────────────────────────────────────

def test_workspace_exists_returns_true(full_workspace):
    errors: list[str] = []
    result = check_workspace_exists(full_workspace, errors)
    assert result is True
    assert errors == []


def test_workspace_missing_returns_false(tmp_path):
    errors: list[str] = []
    result = check_workspace_exists(tmp_path / "nonexistent", errors)
    assert result is False
    assert len(errors) == 1


# ── check_workspace_json ──────────────────────────────────────────────────────

def test_workspace_json_valid(full_workspace):
    errors: list[str] = []
    check_workspace_json(full_workspace, errors)
    assert errors == []


def test_workspace_json_missing_adds_error(ws_root):
    errors: list[str] = []
    check_workspace_json(ws_root, errors)
    assert any("workspace.json" in e for e in errors)


def test_workspace_json_invalid_json(ws_root):
    (ws_root / "workspace.json").write_text("not valid json", encoding="utf-8")
    errors: list[str] = []
    check_workspace_json(ws_root, errors)
    assert any("parse error" in e for e in errors)


def test_workspace_json_missing_fields(ws_root):
    (ws_root / "workspace.json").write_text(json.dumps({"workspace": "test"}), encoding="utf-8")
    errors: list[str] = []
    check_workspace_json(ws_root, errors)
    # Missing created_at and status → warnings, not errors
    assert errors == []


# ── check_directory_structure ─────────────────────────────────────────────────

def test_directory_structure_full(full_workspace):
    errors: list[str] = []
    check_directory_structure(full_workspace, errors)
    assert errors == []


def test_directory_structure_empty_workspace(ws_root):
    errors: list[str] = []
    check_directory_structure(ws_root, errors)
    # Missing dirs → warnings only, not errors
    assert errors == []


# ── check_brief ──────────────────────────────────────────────────────────────

def test_brief_md_exists(full_workspace):
    errors: list[str] = []
    check_brief(full_workspace, errors)
    assert errors == []


def test_brief_txt_fallback(ws_root):
    (ws_root / "brief.txt").write_text("Cliente: Test", encoding="utf-8")
    errors: list[str] = []
    check_brief(ws_root, errors)
    # brief.txt is a warning, not an error
    assert errors == []


def test_brief_missing_adds_error(ws_root):
    errors: list[str] = []
    check_brief(ws_root, errors)
    assert any("brief" in e.lower() for e in errors)


# ── check_artifacts ───────────────────────────────────────────────────────────

def test_artifacts_dir_missing_is_warning(ws_root):
    errors: list[str] = []
    check_artifacts(ws_root, errors)
    # Missing artifacts dir is a warning, not an error
    assert errors == []


def test_artifacts_with_pipeline_result(full_workspace):
    pipeline_result = {
        "status": "success",
        "qa_passed": True,
        "duration_seconds": 12.5,
    }
    (full_workspace / "artifacts" / "pipeline_result.json").write_text(
        json.dumps(pipeline_result), encoding="utf-8"
    )
    errors: list[str] = []
    check_artifacts(full_workspace, errors)
    assert errors == []


def test_artifacts_partial_is_warning(full_workspace):
    (full_workspace / "artifacts" / "project.json").write_text("{}", encoding="utf-8")
    errors: list[str] = []
    check_artifacts(full_workspace, errors)
    assert errors == []


# ── main ──────────────────────────────────────────────────────────────────────

def test_main_no_args_returns_1(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["verify_workspace.py"])
    result = main()
    assert result == 1


def test_main_nonexistent_workspace_returns_1(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(sys, "argv", ["verify_workspace.py", "nonexistent"])
    monkeypatch.setattr(vw_module, "WORKSPACES_ROOT", tmp_path / "workspaces")
    result = main()
    assert result == 1


def test_main_healthy_workspace_returns_0(monkeypatch, tmp_path, capsys, full_workspace):
    monkeypatch.setattr(sys, "argv", ["verify_workspace.py", "test-client"])
    monkeypatch.setattr(vw_module, "WORKSPACES_ROOT", full_workspace.parent)
    result = main()
    assert result == 0


def test_main_workspace_missing_brief_returns_1(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(sys, "argv", ["verify_workspace.py", "no-brief"])
    ws_dir = tmp_path / "workspaces" / "no-brief"
    ws_dir.mkdir(parents=True)
    (ws_dir / "workspace.json").write_text(
        json.dumps({"workspace": "no-brief", "created_at": "2026-06-30", "status": "active"}),
        encoding="utf-8",
    )
    monkeypatch.setattr(vw_module, "WORKSPACES_ROOT", tmp_path / "workspaces")
    result = main()
    assert result == 1
