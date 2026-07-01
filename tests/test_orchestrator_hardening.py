"""
Tests for Phase 2.8 — Orchestrator Hardening.

Validates that:
- pipeline_result.json is generated on success and failure.
- Step durations, QA passed and full structure are recorded.
- Agent exceptions, schema violations and missing artifacts stop the pipeline.
- Log files are created on each run.
- PipelineError carries step_id, agent and reason.
"""
import pytest

from tests.conftest import load_json
from core.errors import PipelineError


# ---------------------------------------------------------------------------
# Success path
# ---------------------------------------------------------------------------

def test_pipeline_result_generated_on_success(run_pipeline_in_workspace):
    workspace = run_pipeline_in_workspace(with_assets=True)
    result_path = workspace / "output" / "artifacts" / "pipeline_result.json"

    assert result_path.exists(), "pipeline_result.json should be written on success"
    result = load_json(result_path)
    assert result["status"] == "success"
    assert result["steps_total"] == 13
    assert result["steps_executed"] == 13
    assert result["steps_failed"] == 0
    assert result["failed_step"] is None
    assert result["failure_reason"] is None


def test_pipeline_result_full_structure(run_pipeline_in_workspace):
    workspace = run_pipeline_in_workspace()
    result = load_json(workspace / "output" / "artifacts" / "pipeline_result.json")

    top_fields = [
        "status", "started_at", "finished_at", "duration_seconds",
        "steps_total", "steps_executed", "steps_failed",
        "failed_step", "failure_reason", "qa_passed", "warnings", "steps",
    ]
    for field in top_fields:
        assert field in result, f"Top-level field missing: {field}"

    assert len(result["steps"]) == 13

    step_fields = [
        "id", "agent", "status", "started_at", "finished_at",
        "duration_seconds", "produced_artifacts", "validated_artifacts",
        "warnings", "error",
    ]
    for step in result["steps"]:
        for field in step_fields:
            assert field in step, f"Step '{step.get('id')}' missing field: {field}"


def test_step_durations_recorded(run_pipeline_in_workspace):
    workspace = run_pipeline_in_workspace()
    result = load_json(workspace / "output" / "artifacts" / "pipeline_result.json")

    for step in result["steps"]:
        assert step["duration_seconds"] >= 0, (
            f"Step '{step['id']}' has negative duration: {step['duration_seconds']}"
        )


def test_qa_passed_recorded(run_pipeline_in_workspace):
    workspace = run_pipeline_in_workspace(with_assets=True)
    result = load_json(workspace / "output" / "artifacts" / "pipeline_result.json")

    assert result["qa_passed"] is True


def test_logs_generated_on_success(run_pipeline_in_workspace):
    workspace = run_pipeline_in_workspace()
    logs_dir = workspace / "logs"

    assert logs_dir.exists(), "logs/ directory should be created"
    log_files = list(logs_dir.glob("run-*.log"))
    assert len(log_files) == 1, f"Expected 1 log file, found {len(log_files)}"

    content = log_files[0].read_text(encoding="utf-8")
    assert "Pipeline Start" in content
    assert "completed successfully" in content


# ---------------------------------------------------------------------------
# Failure path — pipeline_result.json always written
# ---------------------------------------------------------------------------

def test_pipeline_result_generated_on_failure(workspace_factory, patch_agent):
    workspace = workspace_factory()

    class FailingBriefTranslator:
        def run(self):
            raise RuntimeError("Simulated failure in BriefTranslator")

    patch_agent("BriefTranslatorAgent", FailingBriefTranslator)

    from core.orchestrator import run_pipeline
    with pytest.raises(PipelineError):
        run_pipeline()

    result_path = workspace / "output" / "artifacts" / "pipeline_result.json"
    assert result_path.exists(), "pipeline_result.json must be written even on failure"

    result = load_json(result_path)
    assert result["status"] == "failed"
    assert result["failed_step"] == "brief_translator"
    assert result["steps_failed"] == 1
    assert result["failure_reason"] is not None
    assert result["finished_at"] is not None
    assert result["duration_seconds"] >= 0


def test_logs_generated_on_failure(workspace_factory, patch_agent):
    workspace = workspace_factory()

    class FailingAgent:
        def run(self):
            raise RuntimeError("Test failure")

    patch_agent("BriefTranslatorAgent", FailingAgent)

    from core.orchestrator import run_pipeline
    with pytest.raises(PipelineError):
        run_pipeline()

    logs_dir = workspace / "logs"
    assert logs_dir.exists()
    log_files = list(logs_dir.glob("run-*.log"))
    assert len(log_files) == 1

    content = log_files[0].read_text(encoding="utf-8")
    assert "ERROR" in content or "failed" in content.lower()


# ---------------------------------------------------------------------------
# Exception handling
# ---------------------------------------------------------------------------

def test_unexpected_agent_exception_stops_pipeline(workspace_factory, patch_agent):
    workspace = workspace_factory()

    class ExplodingBusinessProfile:
        def run(self):
            raise ValueError("Internal state corruption")

    patch_agent("BusinessProfileAgent", ExplodingBusinessProfile)

    from core.orchestrator import run_pipeline
    with pytest.raises(PipelineError) as exc_info:
        run_pipeline()

    err = exc_info.value
    assert err.step_id == "business_profile"
    assert err.agent == "BusinessProfileAgent"
    assert "ValueError" in err.reason

    result = load_json(workspace / "output" / "artifacts" / "pipeline_result.json")
    assert result["status"] == "failed"
    assert result["failed_step"] == "business_profile"
    assert "ValueError" in result["failure_reason"]

    # Agents after the failed step must not have run.
    assert not (workspace / "output" / "artifacts" / "qa_report.json").exists()


def test_pipeline_error_carries_step_info(workspace_factory, patch_agent):
    workspace = workspace_factory()

    class FailingFunctionalAnalyst:
        def run(self):
            raise Exception("Analyst exploded")

    patch_agent("FunctionalAnalystAgent", FailingFunctionalAnalyst)

    from core.orchestrator import run_pipeline
    with pytest.raises(PipelineError) as exc_info:
        run_pipeline()

    err = exc_info.value
    assert err.step_id == "functional_analyst"
    assert err.agent == "FunctionalAnalystAgent"
    assert err.reason is not None and len(err.reason) > 0


# ---------------------------------------------------------------------------
# Artifact contract violations
# ---------------------------------------------------------------------------

def test_schema_violation_stops_pipeline(workspace_factory, patch_agent):
    workspace = workspace_factory()

    from core.file_manager import save_artifact

    class BadBriefTranslator:
        def run(self):
            save_artifact("project.json", {
                "business_name": "Test",
                "industry": "fitness",
                "location": "BA",
                "site_type": "blog",          # not in enum
                "main_goal": "test",
                "desired_style": "modern",
                "requested_sections": ["hero"],
                "requested_features": [],
                "available_assets": {"logo": False, "texts": True, "images": False},
                "missing_info": [],
                "contact": {
                    "phone": "", "whatsapp": "", "email": "",
                    "instagram": "", "facebook": "", "linkedin": "",
                    "address": "", "google_maps": "", "website": "",
                },
            })

    patch_agent("BriefTranslatorAgent", BadBriefTranslator)

    from core.orchestrator import run_pipeline
    with pytest.raises(PipelineError) as exc_info:
        run_pipeline()

    err = exc_info.value
    assert err.step_id == "brief_translator"
    assert "site_type" in err.reason or "blog" in err.reason

    result = load_json(workspace / "output" / "artifacts" / "pipeline_result.json")
    assert result["status"] == "failed"
    assert result["failed_step"] == "brief_translator"
    assert not (workspace / "output" / "artifacts" / "business_profile.json").exists()


def test_missing_produced_artifact_stops_pipeline(workspace_factory, patch_agent):
    workspace = workspace_factory()

    class SilentBriefTranslator:
        def run(self):
            pass  # Does not write project.json

    patch_agent("BriefTranslatorAgent", SilentBriefTranslator)

    from core.orchestrator import run_pipeline
    with pytest.raises(PipelineError) as exc_info:
        run_pipeline()

    err = exc_info.value
    assert err.step_id == "brief_translator"

    result = load_json(workspace / "output" / "artifacts" / "pipeline_result.json")
    assert result["status"] == "failed"
    assert result["steps_executed"] == 1  # BriefTranslator ran but failed post-validation
    assert not (workspace / "output" / "artifacts" / "business_profile.json").exists()


def test_missing_required_input_stops_pipeline(workspace_factory, patch_agent):
    """If a required input artifact is absent before agent runs, pipeline stops."""
    workspace = workspace_factory()

    from core.file_manager import save_artifact

    class BriefTranslatorThatDeletesItsOutput:
        def run(self):
            save_artifact("project.json", {
                "business_name": "Test",
                "industry": "fitness",
                "location": "BA",
                "site_type": "one_page",
                "main_goal": "test",
                "desired_style": "modern",
                "requested_sections": ["hero"],
                "requested_features": [],
                "available_assets": {"logo": False, "texts": True, "images": False},
                "missing_info": [],
                "contact": {
                    "phone": "", "whatsapp": "", "email": "",
                    "instagram": "", "facebook": "", "linkedin": "",
                    "address": "", "google_maps": "", "website": "",
                },
            })
            # Delete the artifact right after writing — simulates a corrupted state.
            (workspace / "output" / "artifacts" / "project.json").unlink()

    patch_agent("BriefTranslatorAgent", BriefTranslatorThatDeletesItsOutput)

    from core.orchestrator import run_pipeline
    with pytest.raises(PipelineError) as exc_info:
        run_pipeline()

    # brief_translator fails at post-validation (project.json missing after run).
    # business_profile is skipped because the pipeline stopped.
    err = exc_info.value
    assert err.step_id == "brief_translator"

    result = load_json(workspace / "output" / "artifacts" / "pipeline_result.json")
    assert result["status"] == "failed"
    assert not (workspace / "output" / "artifacts" / "business_profile.json").exists()
