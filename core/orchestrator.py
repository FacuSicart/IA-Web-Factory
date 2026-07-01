"""
Orchestrator — thin entry point for the pipeline.

Responsibilities (only):
1. Load configuration from config/orchestrator.json and config/pipeline.json.
2. Load the pipeline definition from config/pipeline_definition.yaml.
3. Set up the Workspace context when a workspace_name is given.
4. Instantiate the Execution Engine and run the pipeline.
5. Snapshot execution results and update workspace metadata.
6. Print the final success summary.

All step execution logic lives in core/execution_engine.py.
All agent resolution lives in core/agent_registry.py.
All pipeline structure lives in config/pipeline_definition.yaml.
"""
import json
from pathlib import Path

from core.execution_engine import ExecutionEngine
from core.file_manager import ensure_dirs
from core.pipeline_loader import PipelineLoader


ORCHESTRATOR_CONFIG_PATH = Path("config/orchestrator.json")
PIPELINE_CONFIG_PATH = Path("config/pipeline.json")
PIPELINE_DEFINITION_PATH = Path("config/pipeline_definition.yaml")

DEFAULT_CONFIG: dict = {
    "default_pipeline": "html_onepage_pipeline",
    "validate_dependencies": True,
    "validate_schemas": True,
    "stop_on_error": True,
    "max_retries": 0,
    "retry_agents": [],
    "log_level": "INFO",
    "write_pipeline_result_on_failure": True,
}


def _load_config() -> dict:
    config = dict(DEFAULT_CONFIG)
    for path in (ORCHESTRATOR_CONFIG_PATH, PIPELINE_CONFIG_PATH):
        if path.exists():
            try:
                config.update(json.loads(path.read_text(encoding="utf-8")))
            except Exception:
                pass
    return config


def run_pipeline(workspace_name: str | None = None) -> dict:
    print("\n=== AI Web Factory MVP ===\n")

    workspace_ctx = None
    manager = None
    run_id = None

    if workspace_name is not None:
        from core.workspace_manager import WorkspaceManager
        from core.workspace_context import set_active_workspace

        manager = WorkspaceManager()
        workspace_ctx = manager.load_or_create(workspace_name)
        manager.migrate_from_legacy(workspace_ctx)
        set_active_workspace(workspace_ctx)
        run_id = manager.get_next_run_id(workspace_ctx)
        workspace_ctx.start_execution(run_id)
        print(f"Workspace: {workspace_name}  Run: {run_id}\n")
        manager.index_workspace(workspace_ctx)

    ensure_dirs()
    config = _load_config()
    pipeline = PipelineLoader().load(PIPELINE_DEFINITION_PATH)

    pipeline_result: dict = {}
    try:
        pipeline_result = ExecutionEngine().run(pipeline, config)
    except Exception:
        # Recover pipeline_result written to disk by the engine on failure.
        try:
            from core.file_manager import _get_artifacts_dir
            pr_path = _get_artifacts_dir() / "pipeline_result.json"
            if pr_path.exists():
                pipeline_result = json.loads(pr_path.read_text(encoding="utf-8"))
        except Exception:
            pass
        raise
    finally:
        if workspace_ctx is not None and manager is not None and run_id is not None:
            try:
                manager.snapshot_execution(workspace_ctx, pipeline_result)
                manager.update_metadata_after_run(workspace_ctx, run_id)
            except Exception as exc:
                print(f"  [Workspace] WARNING: Snapshot failed: {exc}")

    site_path = (
        workspace_ctx.site_output_path / "index.html"
        if workspace_ctx
        else Path("output/site/index.html")
    )
    print(f"\nPipeline completed successfully.")
    print(f"Site generated at: {site_path}")
    print(f"QA passed: {pipeline_result.get('qa_passed')}")

    for warning in pipeline_result.get("warnings", []):
        print(f"  [WARNING] {warning}")

    return pipeline_result
