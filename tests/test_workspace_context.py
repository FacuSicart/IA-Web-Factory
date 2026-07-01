"""Tests for WorkspaceContext path properties and execution tracking."""
import pytest
from pathlib import Path

import core.workspace_context as wsc_module
from core.workspace_context import WorkspaceContext, set_active_workspace, get_active_workspace, clear_active_workspace


@pytest.fixture(autouse=True)
def _clear_workspace(monkeypatch):
    monkeypatch.setattr(wsc_module, "_active", None)
    yield
    monkeypatch.setattr(wsc_module, "_active", None)


@pytest.fixture
def ctx(tmp_path) -> WorkspaceContext:
    return WorkspaceContext(workspace_name="test-client", workspace_root=tmp_path / "workspaces" / "test-client")


def test_path_properties(ctx):
    root = ctx.workspace_root
    assert ctx.brief_path == root / "brief.md"
    assert ctx.assets_path == root / "assets"
    assert ctx.references_path == root / "references"
    assert ctx.notes_path == root / "notes"
    assert ctx.brand_path == root / "brand"
    assert ctx.artifacts_path == root / "artifacts"
    assert ctx.site_output_path == root / "output" / "site"
    assert ctx.executions_path == root / "executions"
    assert ctx.metadata_path == root / "workspace.json"


def test_ensure_dirs_creates_structure(ctx, tmp_path):
    ctx.ensure_dirs()
    assert ctx.artifacts_path.is_dir()
    assert ctx.site_output_path.is_dir()
    assert (ctx.assets_path / "gallery").is_dir()
    assert (ctx.assets_path / "team").is_dir()
    assert ctx.references_path.is_dir()
    assert ctx.notes_path.is_dir()
    assert ctx.brand_path.is_dir()
    assert ctx.executions_path.is_dir()


def test_current_execution_path_none_before_start(ctx):
    assert ctx.current_execution_path is None


def test_logs_path_before_execution(ctx):
    assert ctx.logs_path == ctx.workspace_root / "logs"


def test_start_execution_creates_run_dirs(ctx):
    ctx.ensure_dirs()
    ctx.start_execution("run-0001")
    run_dir = ctx.executions_path / "run-0001"
    assert (run_dir / "logs").is_dir()
    assert (run_dir / "artifacts").is_dir()
    assert (run_dir / "output" / "site").is_dir()


def test_start_execution_sets_run_id(ctx):
    ctx.ensure_dirs()
    ctx.start_execution("run-0001")
    assert ctx._current_run_id == "run-0001"
    assert ctx.current_execution_path == ctx.executions_path / "run-0001"
    assert ctx.logs_path == ctx.executions_path / "run-0001" / "logs"


def test_singleton_set_and_get(ctx):
    set_active_workspace(ctx)
    assert get_active_workspace() is ctx


def test_get_raises_when_no_active():
    with pytest.raises(RuntimeError, match="No active workspace"):
        get_active_workspace()


def test_clear_active_workspace(ctx):
    set_active_workspace(ctx)
    clear_active_workspace()
    with pytest.raises(RuntimeError):
        get_active_workspace()


def test_workspace_name_preserved(ctx):
    assert ctx.workspace_name == "test-client"
