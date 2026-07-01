"""
Tests for core/execution_engine.py — Phase 2.9.

Validates that:
- pipeline_name and pipeline_version appear in pipeline_result.json.
- Disabled steps are excluded from steps_total and steps_executed.
- An unknown agent name in the YAML causes PipelineError.
- The pipeline YAML drives execution (not hard-coded step list).
- pipeline_result.json is written even when the engine encounters an unknown agent.
"""
import pytest

from core.errors import PipelineError
from tests.conftest import load_json


# ---------------------------------------------------------------------------
# pipeline_name / pipeline_version in result
# ---------------------------------------------------------------------------

def test_pipeline_name_and_version_in_result(run_pipeline_in_workspace):
    workspace = run_pipeline_in_workspace()
    result = load_json(workspace / "output" / "artifacts" / "pipeline_result.json")

    assert "pipeline_name" in result, "pipeline_result must contain pipeline_name"
    assert "pipeline_version" in result, "pipeline_result must contain pipeline_version"
    assert result["pipeline_name"] == "html_onepage_pipeline"
    assert isinstance(result["pipeline_name"], str)
    assert isinstance(result["pipeline_version"], str)


def test_pipeline_version_matches_yaml(run_pipeline_in_workspace):
    workspace = run_pipeline_in_workspace()
    result = load_json(workspace / "output" / "artifacts" / "pipeline_result.json")
    assert result["pipeline_version"] == "1.0"


# ---------------------------------------------------------------------------
# disabled steps
# ---------------------------------------------------------------------------

def test_disabled_step_excluded_from_total(workspace_factory, monkeypatch):
    """A step with enabled: false must not appear in steps_total or steps."""
    workspace = workspace_factory()

    from core.pipeline_loader import PipelineLoader

    original_load = PipelineLoader.load

    def patched_load(self, path):
        pipeline = original_load(self, path)
        for step in pipeline.steps:
            if step.id == "qa_agent":
                step.enabled = False
        return pipeline

    monkeypatch.setattr(PipelineLoader, "load", patched_load)

    from core.orchestrator import run_pipeline
    run_pipeline()

    result = load_json(workspace / "output" / "artifacts" / "pipeline_result.json")
    assert result["status"] == "success"
    assert result["steps_total"] == 12, "qa_agent is disabled — only 12 steps expected"
    assert result["steps_executed"] == 12
    executed_ids = [s["id"] for s in result["steps"]]
    assert "qa_agent" not in executed_ids


# ---------------------------------------------------------------------------
# unknown agent in pipeline definition
# ---------------------------------------------------------------------------

def test_unknown_agent_causes_pipeline_error(workspace_factory, monkeypatch):
    """If the YAML references an agent not in the registry, PipelineError is raised."""
    workspace = workspace_factory()

    from core import agent_registry
    monkeypatch.delitem(agent_registry._REGISTRY, "BriefTranslatorAgent")

    from core.orchestrator import run_pipeline
    with pytest.raises(PipelineError) as exc_info:
        run_pipeline()

    err = exc_info.value
    assert err.step_id == "brief_translator"
    assert "BriefTranslatorAgent" in str(err)

    result = load_json(workspace / "output" / "artifacts" / "pipeline_result.json")
    assert result["status"] == "failed"
    assert result["failed_step"] == "brief_translator"


# ---------------------------------------------------------------------------
# pipeline_result written even on agent resolution failure
# ---------------------------------------------------------------------------

def test_pipeline_result_written_on_unknown_agent_failure(workspace_factory, monkeypatch):
    workspace = workspace_factory()

    from core import agent_registry
    monkeypatch.delitem(agent_registry._REGISTRY, "BriefTranslatorAgent")

    from core.orchestrator import run_pipeline
    with pytest.raises(PipelineError):
        run_pipeline()

    result_path = workspace / "output" / "artifacts" / "pipeline_result.json"
    assert result_path.exists(), "pipeline_result.json must be written even on agent failure"


# ---------------------------------------------------------------------------
# YAML drives execution (not hard-coded list)
# ---------------------------------------------------------------------------

def test_pipeline_driven_by_yaml_not_hardcoded(run_pipeline_in_workspace):
    """Step IDs in pipeline_result must match what is declared in the YAML."""
    import yaml
    workspace = run_pipeline_in_workspace()

    yaml_path = workspace / "config" / "pipeline_definition.yaml"
    with open(yaml_path, encoding="utf-8") as f:
        definition = yaml.safe_load(f)

    expected_ids = [
        s["id"] for s in definition["steps"] if s.get("enabled", True)
    ]
    result = load_json(workspace / "output" / "artifacts" / "pipeline_result.json")
    actual_ids = [s["id"] for s in result["steps"]]

    assert actual_ids == expected_ids, (
        f"Executed step IDs do not match YAML definition.\n"
        f"Expected: {expected_ids}\n"
        f"Actual:   {actual_ids}"
    )
