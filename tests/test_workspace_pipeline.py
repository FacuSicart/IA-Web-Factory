"""Integration tests for workspace-aware pipeline execution."""
import json
import pytest
from pathlib import Path

import core.workspace_context as wsc_module


@pytest.fixture(autouse=True)
def _clear_workspace(monkeypatch):
    monkeypatch.setattr(wsc_module, "_active", None)
    yield
    monkeypatch.setattr(wsc_module, "_active", None)


def test_workspace_pipeline_creates_workspace_dirs(workspace_factory):
    workspace_factory()  # sets CWD with all project files + input/brief.md
    from core.orchestrator import run_pipeline
    run_pipeline(workspace_name="fitzone-studio")
    ws = Path.cwd() / "workspaces" / "fitzone-studio"
    assert ws.is_dir()
    assert (ws / "artifacts").is_dir()
    assert (ws / "output" / "site").is_dir()
    assert (ws / "executions").is_dir()


def test_workspace_artifacts_in_workspace_paths(workspace_factory):
    workspace_factory()
    from core.orchestrator import run_pipeline
    run_pipeline(workspace_name="fitzone-studio")
    artifacts = Path.cwd() / "workspaces" / "fitzone-studio" / "artifacts"
    assert (artifacts / "project.json").exists()
    assert (artifacts / "content.json").exists()
    assert (artifacts / "page_spec.json").exists()
    assert (artifacts / "qa_report.json").exists()
    assert (artifacts / "pipeline_result.json").exists()


def test_workspace_site_output_in_workspace(workspace_factory):
    workspace_factory()
    from core.orchestrator import run_pipeline
    run_pipeline(workspace_name="fitzone-studio")
    site = Path.cwd() / "workspaces" / "fitzone-studio" / "output" / "site"
    assert (site / "index.html").exists()
    assert (site / "styles.css").exists()
    assert (site / "script.js").exists()


def test_workspace_execution_created(workspace_factory):
    workspace_factory()
    from core.orchestrator import run_pipeline
    run_pipeline(workspace_name="fitzone-studio")
    executions = Path.cwd() / "workspaces" / "fitzone-studio" / "executions"
    run_dirs = list(executions.iterdir())
    assert len(run_dirs) == 1
    run_dir = run_dirs[0]
    assert run_dir.name == "run-0001"
    assert (run_dir / "execution.json").exists()
    assert (run_dir / "artifacts").is_dir()
    assert (run_dir / "output" / "site").is_dir()


def test_workspace_execution_json_content(workspace_factory):
    workspace_factory()
    from core.orchestrator import run_pipeline
    run_pipeline(workspace_name="fitzone-studio")
    exec_json = Path.cwd() / "workspaces" / "fitzone-studio" / "executions" / "run-0001" / "execution.json"
    data = json.loads(exec_json.read_text(encoding="utf-8"))
    assert data["run_id"] == "run-0001"
    assert data["workspace"] == "fitzone-studio"
    assert data["status"] == "success"


def test_workspace_metadata_updated_after_run(workspace_factory):
    workspace_factory()
    from core.orchestrator import run_pipeline
    run_pipeline(workspace_name="fitzone-studio")
    meta_path = Path.cwd() / "workspaces" / "fitzone-studio" / "workspace.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    assert meta["last_execution"] == "run-0001"
    assert meta["executions_count"] == 1


def test_workspace_run_id_increments_on_second_run(workspace_factory):
    workspace_factory()
    from core.orchestrator import run_pipeline
    run_pipeline(workspace_name="fitzone-studio")
    run_pipeline(workspace_name="fitzone-studio")
    executions = Path.cwd() / "workspaces" / "fitzone-studio" / "executions"
    names = sorted(d.name for d in executions.iterdir() if d.is_dir())
    assert names == ["run-0001", "run-0002"]


def test_legacy_mode_still_works(run_pipeline_in_workspace):
    workspace = run_pipeline_in_workspace()
    assert (workspace / "output" / "artifacts" / "project.json").exists()
    assert (workspace / "output" / "site" / "index.html").exists()


def test_workspace_migration_copies_brief(workspace_factory):
    workspace_factory()
    ws_root = Path.cwd() / "workspaces" / "fitzone-studio"
    assert not ws_root.exists()
    from core.orchestrator import run_pipeline
    run_pipeline(workspace_name="fitzone-studio")
    brief_in_workspace = ws_root / "brief.md"
    assert brief_in_workspace.exists()


def test_workspace_index_creates_references_json(workspace_factory):
    workspace_factory()
    from core.orchestrator import run_pipeline
    run_pipeline(workspace_name="fitzone-studio")
    refs_path = Path.cwd() / "workspaces" / "fitzone-studio" / "artifacts" / "references.json"
    assert refs_path.exists()
    data = json.loads(refs_path.read_text(encoding="utf-8"))
    assert "references" in data
    assert "count" in data


def test_workspace_legacy_input_not_broken(workspace_factory):
    workspace_factory()
    assert (Path.cwd() / "input" / "brief.md").exists()
    from core.orchestrator import run_pipeline
    run_pipeline(workspace_name="new-client")
    assert (Path.cwd() / "workspaces" / "new-client" / "artifacts" / "project.json").exists()
