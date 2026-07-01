"""Tests for WorkspaceManager CRUD, migration, indexing and snapshots."""
import json
import shutil
import pytest
from pathlib import Path

import core.workspace_context as wsc_module
from core.workspace_context import WorkspaceContext
from core.workspace_manager import WorkspaceManager


@pytest.fixture(autouse=True)
def _clear_workspace(monkeypatch):
    monkeypatch.setattr(wsc_module, "_active", None)
    yield
    monkeypatch.setattr(wsc_module, "_active", None)


@pytest.fixture
def manager(tmp_path) -> WorkspaceManager:
    return WorkspaceManager(base_path=tmp_path / "workspaces")


def test_create_workspace(manager):
    ctx = manager.create("fitzone")
    assert ctx.workspace_name == "fitzone"
    assert ctx.workspace_root.is_dir()
    assert ctx.artifacts_path.is_dir()
    assert ctx.site_output_path.is_dir()
    assert ctx.metadata_path.exists()


def test_create_writes_metadata(manager):
    ctx = manager.create("fitzone")
    meta = json.loads(ctx.metadata_path.read_text(encoding="utf-8"))
    assert meta["workspace"] == "fitzone"
    assert "created_at" in meta
    assert meta["executions_count"] == 0
    assert meta["status"] == "ready"


def test_list_workspaces_empty(manager):
    assert manager.list_workspaces() == []


def test_list_workspaces(manager):
    manager.create("alpha")
    manager.create("beta")
    manager.create("gamma")
    assert manager.list_workspaces() == ["alpha", "beta", "gamma"]


def test_exists(manager):
    assert not manager.exists("fitzone")
    manager.create("fitzone")
    assert manager.exists("fitzone")


def test_open_workspace(manager):
    manager.create("fitzone")
    ctx = manager.open("fitzone")
    assert ctx.workspace_name == "fitzone"
    assert ctx.workspace_root.is_dir()


def test_open_nonexistent_raises(manager):
    with pytest.raises(FileNotFoundError, match="not found"):
        manager.open("nonexistent")


def test_load_or_create_creates_if_not_exists(manager):
    ctx = manager.load_or_create("newspace")
    assert ctx.workspace_root.is_dir()
    assert manager.exists("newspace")


def test_load_or_create_opens_if_exists(manager):
    manager.create("existing")
    ctx = manager.load_or_create("existing")
    assert ctx.workspace_name == "existing"


def test_validate_valid_workspace(manager):
    manager.create("valid")
    assert manager.validate("valid") is True


def test_validate_nonexistent(manager):
    assert manager.validate("ghost") is False


def test_get_next_run_id_first_run(manager):
    ctx = manager.create("fitzone")
    assert manager.get_next_run_id(ctx) == "run-0001"


def test_get_next_run_id_increments(manager):
    ctx = manager.create("fitzone")
    ctx.start_execution("run-0001")
    assert manager.get_next_run_id(ctx) == "run-0002"


def test_update_metadata_after_run(manager):
    ctx = manager.create("fitzone")
    ctx.start_execution("run-0001")
    manager.update_metadata_after_run(ctx, "run-0001")
    meta = json.loads(ctx.metadata_path.read_text(encoding="utf-8"))
    assert meta["last_execution"] == "run-0001"
    assert meta["executions_count"] == 1


def test_snapshot_execution_copies_artifacts(manager):
    ctx = manager.create("fitzone")
    ctx.start_execution("run-0001")
    (ctx.artifacts_path / "project.json").write_text('{"a":1}', encoding="utf-8")
    pipeline_result = {"status": "success", "started_at": "2026-01-01T00:00:00+00:00",
                       "finished_at": "2026-01-01T00:01:00+00:00", "duration_seconds": 60.0,
                       "pipeline_name": "test", "pipeline_version": "1.0", "qa_passed": True,
                       "failed_step": None, "warnings": []}
    manager.snapshot_execution(ctx, pipeline_result)
    exec_path = ctx.executions_path / "run-0001"
    assert (exec_path / "artifacts" / "project.json").exists()
    assert (exec_path / "execution.json").exists()


def test_snapshot_execution_writes_execution_json(manager):
    ctx = manager.create("fitzone")
    ctx.start_execution("run-0001")
    pipeline_result = {"status": "success", "started_at": "2026-01-01T00:00:00+00:00",
                       "finished_at": "2026-01-01T00:01:00+00:00", "duration_seconds": 60.0,
                       "pipeline_name": "html_pipeline", "pipeline_version": "1.0",
                       "qa_passed": True, "failed_step": None, "warnings": []}
    manager.snapshot_execution(ctx, pipeline_result)
    exec_data = json.loads((ctx.executions_path / "run-0001" / "execution.json").read_text())
    assert exec_data["run_id"] == "run-0001"
    assert exec_data["workspace"] == "fitzone"
    assert exec_data["status"] == "success"
    assert exec_data["qa_passed"] is True


def test_index_workspace_creates_json_files(manager):
    ctx = manager.create("fitzone")
    manager.index_workspace(ctx)
    assert (ctx.artifacts_path / "references.json").exists()
    assert (ctx.artifacts_path / "notes_index.json").exists()
    assert (ctx.artifacts_path / "brand_assets.json").exists()


def test_index_workspace_indexes_notes(manager, tmp_path):
    ctx = manager.create("fitzone")
    (ctx.notes_path / "ideas.md").write_text("# Ideas", encoding="utf-8")
    (ctx.notes_path / "draft.txt").write_text("Draft text", encoding="utf-8")
    manager.index_workspace(ctx)
    notes_data = json.loads((ctx.artifacts_path / "notes_index.json").read_text())
    assert notes_data["count"] == 2


def test_index_workspace_indexes_references(manager):
    ctx = manager.create("fitzone")
    (ctx.references_path / "logo.png").write_bytes(b"PNG")
    manager.index_workspace(ctx)
    refs_data = json.loads((ctx.artifacts_path / "references.json").read_text())
    assert refs_data["count"] == 1
    assert refs_data["references"][0]["filename"] == "logo.png"


def test_migrate_from_legacy_brief(manager, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "input").mkdir()
    (tmp_path / "input" / "brief.md").write_text("# Brief\nTest content", encoding="utf-8")

    base = tmp_path / "workspaces"
    mgr = WorkspaceManager(base_path=base)
    ctx = mgr.create("migrated")
    assert not ctx.brief_path.exists()
    mgr.migrate_from_legacy(ctx)
    assert ctx.brief_path.exists()
    assert "Test content" in ctx.brief_path.read_text(encoding="utf-8")


def test_migrate_skips_if_brief_exists(manager, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "input").mkdir()
    (tmp_path / "input" / "brief.md").write_text("Legacy brief", encoding="utf-8")

    base = tmp_path / "workspaces"
    mgr = WorkspaceManager(base_path=base)
    ctx = mgr.create("migrated")
    ctx.brief_path.write_text("Workspace brief", encoding="utf-8")
    mgr.migrate_from_legacy(ctx)
    assert ctx.brief_path.read_text(encoding="utf-8") == "Workspace brief"
