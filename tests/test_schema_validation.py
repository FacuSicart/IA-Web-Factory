import pytest

from core.errors import PipelineError
from core.file_manager import save_artifact
from core.schema_validator import ArtifactValidationError, validate_artifact_data


def valid_project_artifact() -> dict:
    return {
        "business_name": "Gym Pro",
        "industry": "fitness",
        "location": "Buenos Aires",
        "site_type": "one_page",
        "main_goal": "conseguir clientes",
        "desired_style": "moderno",
        "requested_sections": ["hero", "servicios", "contacto"],
        "requested_features": ["whatsapp"],
        "available_assets": {"logo": True, "texts": True, "images": False},
        "missing_info": [],
        "contact": {
            "phone": "",
            "whatsapp": "",
            "email": "",
            "instagram": "",
            "facebook": "",
            "linkedin": "",
            "address": "",
            "google_maps": "",
            "website": "",
        },
    }


def test_valid_artifact_passes_schema_validation():
    validate_artifact_data(valid_project_artifact(), "project.json", producer="test")


def test_missing_required_field_fails_schema_validation():
    artifact = valid_project_artifact()
    artifact.pop("industry")

    with pytest.raises(ArtifactValidationError) as exc:
        validate_artifact_data(artifact, "project.json", producer="BriefTranslatorAgent")

    assert exc.value.producer == "BriefTranslatorAgent"
    assert exc.value.artifact_name == "project.json"
    assert "industry" in exc.value.reason


def test_wrong_type_fails_schema_validation():
    artifact = valid_project_artifact()
    artifact["requested_sections"] = "hero"

    with pytest.raises(ArtifactValidationError) as exc:
        validate_artifact_data(artifact, "project.json", producer="BriefTranslatorAgent")

    assert exc.value.field_path == "requested_sections"
    assert "array" in exc.value.reason


def test_invalid_enum_fails_schema_validation():
    artifact = valid_project_artifact()
    artifact["site_type"] = "blog"

    with pytest.raises(ArtifactValidationError) as exc:
        validate_artifact_data(artifact, "project.json", producer="BriefTranslatorAgent")

    assert exc.value.field_path == "site_type"
    assert "one_page" in exc.value.reason


def test_pipeline_stops_after_invalid_artifact(workspace_factory, patch_agent):
    workspace = workspace_factory()

    class InvalidBriefTranslatorAgent:
        def run(self):
            artifact = valid_project_artifact()
            artifact["site_type"] = "blog"
            save_artifact("project.json", artifact)
            return artifact

    patch_agent("BriefTranslatorAgent", InvalidBriefTranslatorAgent)

    from core.orchestrator import run_pipeline
    with pytest.raises(PipelineError) as exc:
        run_pipeline()

    assert exc.value.step_id == "brief_translator"
    assert exc.value.agent == "BriefTranslatorAgent"
    assert "site_type" in exc.value.reason
    assert not (workspace / "output" / "artifacts" / "business_profile.json").exists()
