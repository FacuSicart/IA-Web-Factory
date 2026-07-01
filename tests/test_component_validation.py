import json

import pytest

from core.errors import ComponentValidationError


def test_valid_component_data_passes(workspace_factory):
    workspace = workspace_factory()
    from agents.frontend_builder_agent import FrontendBuilderAgent

    agent = FrontendBuilderAgent()
    # hero_split requires "headline"
    agent._validate_component_data({"headline": "Bienvenidos"}, "hero", "hero_split")


def test_required_field_missing_raises(workspace_factory):
    workspace = workspace_factory()
    from agents.frontend_builder_agent import FrontendBuilderAgent

    agent = FrontendBuilderAgent()
    with pytest.raises(ComponentValidationError) as exc_info:
        agent._validate_component_data({}, "hero", "hero_split")

    assert "hero/hero_split" in str(exc_info.value)
    assert "headline" in str(exc_info.value)


def test_array_type_mismatch_raises(workspace_factory):
    workspace = workspace_factory()
    from agents.frontend_builder_agent import FrontendBuilderAgent

    agent = FrontendBuilderAgent()
    with pytest.raises(ComponentValidationError) as exc_info:
        agent._validate_component_data(
            {"headline": "OK", "stats": "not a list"},
            "hero",
            "hero_split",
        )

    assert "stats" in str(exc_info.value)
    assert "array" in str(exc_info.value)


def test_no_schema_prints_warning_not_raises(workspace_factory, capsys):
    workspace = workspace_factory()
    from agents.frontend_builder_agent import FrontendBuilderAgent

    agent = FrontendBuilderAgent()
    # faq_accordion has no schema.json — should warn, not raise
    agent._validate_component_data({"items": []}, "faq", "faq_accordion")
    captured = capsys.readouterr()
    assert "WARNING" in captured.out


def test_error_message_includes_component_and_field(workspace_factory):
    workspace = workspace_factory()
    from agents.frontend_builder_agent import FrontendBuilderAgent

    agent = FrontendBuilderAgent()
    exc = ComponentValidationError(
        component="hero/hero_split",
        field="headline",
        reason="required field is missing",
    )
    assert "hero/hero_split" in str(exc)
    assert "headline" in str(exc)
    assert "required field is missing" in str(exc)


def test_full_pipeline_passes_validation(run_pipeline_in_workspace):
    """Generated component data must be valid against all schemas."""
    run_pipeline_in_workspace(with_assets=True)
