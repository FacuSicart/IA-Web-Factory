"""
Tests for Phase 5.1 — Blueprint Integration.

Verifies that FunctionalAnalystAgent, UXStructureAgent and PageSpecAgent
optionally consume site_blueprint.json and enrich their artifacts with
blueprint_context while remaining backward-compatible when the blueprint
is absent.
"""
from pathlib import Path

import pytest

from core.file_manager import save_artifact
from core.schema_validator import validate_artifact_data


# ---------------------------------------------------------------------------
# Test data factories
# ---------------------------------------------------------------------------

def _project(*, industry="legal", site_type="one_page"):
    return {
        "business_name": "Blueprint Integration Test",
        "industry": industry,
        "location": "Buenos Aires",
        "site_type": site_type,
        "main_goal": "conseguir consultas",
        "desired_style": "profesional",
        "requested_sections": ["hero", "servicios", "contacto"],
        "requested_features": [],
        "available_assets": {"logo": False, "texts": False, "images": False},
        "missing_info": [],
        "contact": {},
    }


def _functional_spec():
    return {
        "scope": "One page para estudio juridico",
        "pages": ["index.html"],
        "sections": ["hero", "servicios", "contacto"],
        "features": ["whatsapp"],
        "constraints": [],
        "pending_questions": [],
        "deliverables": ["output/site/index.html"],
    }


def _assets():
    return {"logo": "", "favicon": "", "hero": "", "gallery": [], "team": [], "other": [], "all": []}


def _business_profile():
    return {
        "company": {"name": "Test Legal", "industry": "legal", "location": "BA", "target_audience": "", "tone": "", "values": []},
        "branding": {"style": "", "preferred_colors": [], "logo_available": False},
        "contact": {"phone": "", "whatsapp": "", "email": "", "instagram": "", "facebook": "", "linkedin": "", "address": "", "google_maps": "", "website": ""},
        "assets": {"logo": False, "favicon": False, "images": []},
    }


def _content():
    return {
        "site_title": "Estudio Juridico Test",
        "meta_description": "Estudio juridico en Buenos Aires",
        "sections": [
            {"section_name": "hero", "headline": "Expertos en Derecho", "body": "Calidad y compromiso", "cta_text": "Consultar", "cta_link": None, "items": []},
            {"section_name": "servicios", "headline": "Servicios Legales", "body": "Areas de practica", "cta_text": "Ver servicios", "cta_link": None, "items": ["Derecho Civil", "Derecho Penal"]},
            {"section_name": "contacto", "headline": "Contacto", "body": "Escribinos", "cta_text": "Contactar", "cta_link": None, "items": []},
        ],
        "whatsapp_number": "+5491112345678",
        "address": "Av. Cabildo 1234, Buenos Aires",
        "phone": "",
        "email": "test@test.com",
        "instagram": None,
        "facebook": None,
        "linkedin": None,
        "google_maps": None,
        "website": None,
    }


def _site_blueprint(*, mode="single_page", site_type="one_page"):
    pages = [
        {
            "slug": "/",
            "title": "Inicio",
            "purpose": "landing",
            "goal": "lead_generation",
            "priority": 1,
            "estimated_sections": [
                {"id": "hero", "label": "Hero", "funnel_stage": "awareness", "visual_weight": "primary"},
                {"id": "services", "label": "Servicios", "funnel_stage": "interest", "visual_weight": "secondary"},
                {"id": "cta", "label": "Llamada a la Acción", "funnel_stage": "action", "visual_weight": "primary"},
            ],
            "future_components": [],
        }
    ]
    if mode == "multi_page":
        pages.append({
            "slug": "/servicios",
            "title": "Servicios",
            "purpose": "services",
            "goal": "lead_generation",
            "priority": 2,
            "estimated_sections": [
                {"id": "services", "label": "Servicios", "funnel_stage": "interest", "visual_weight": "secondary"},
                {"id": "cta", "label": "Llamada a la Acción", "funnel_stage": "action", "visual_weight": "primary"},
            ],
            "future_components": [],
        })
        pages.append({
            "slug": "/contacto",
            "title": "Contacto",
            "purpose": "contact",
            "goal": "contact",
            "priority": 3,
            "estimated_sections": [
                {"id": "contact", "label": "Contacto", "funnel_stage": "action", "visual_weight": "primary"},
                {"id": "location", "label": "Ubicación", "funnel_stage": "action", "visual_weight": "supporting"},
                {"id": "cta", "label": "Llamada a la Acción", "funnel_stage": "action", "visual_weight": "primary"},
            ],
            "future_components": [],
        })

    return {
        "site_type": site_type,
        "navigation": {
            "mode": mode,
            "menu_style": "anchor_menu" if mode == "single_page" else "hierarchical_menu",
            "estimated_depth": 1 if mode == "single_page" else 2,
        },
        "pages": pages,
        "page_relationships": [
            {"from_page": "/", "to_page": "/servicios", "relationship": "primary_navigation", "reason": "Servicios extiende Home."}
        ] if mode == "multi_page" else [],
        "content_hierarchy": {
            "primary": ["hero", "services", "cta"],
            "secondary": ["team", "location"],
            "tertiary": ["contact", "privacy"],
        },
        "cta_strategy": {
            "objective": "lead_generation",
            "primary_cta": "Solicitar consulta",
            "secondary_ctas": ["Ver servicios"],
            "distribution": "home_primary",
        },
        "content_distribution": {
            "home": ["hero", "services", "cta"] if mode == "single_page" else ["hero", "overview", "cta"],
            "separate_pages": [] if mode == "single_page" else ["/servicios", "/contacto"],
            "shared_sections": ["cta", "contact"],
            "deferred": [],
        },
        "future_sections": ["team"],
        "architecture_reasoning": [f"Blueprint derivado de solution_profile: site_type={site_type}, mode={mode}."],
        "warnings": [] if mode == "single_page" else ["El blueprint puede modelar multipagina, pero el builder actual sigue generando la salida vigente."],
        "open_questions": ["Que areas de practica necesita destacar?"],
    }


# ---------------------------------------------------------------------------
# FunctionalAnalystAgent — with blueprint
# ---------------------------------------------------------------------------

def test_functional_analyst_adds_blueprint_context_when_blueprint_exists(workspace_factory):
    workspace_factory()
    save_artifact("project.json", _project())
    save_artifact("site_blueprint.json", _site_blueprint())

    from agents.functional_analyst_agent import FunctionalAnalystAgent

    result = FunctionalAnalystAgent().run()

    assert "blueprint_context" in result
    ctx = result["blueprint_context"]
    assert ctx is not None
    assert ctx["site_type"] == "one_page"
    assert ctx["navigation_mode"] == "single_page"
    assert ctx["page_strategy"] == "single_page"
    assert isinstance(ctx["pages"], list)
    assert len(ctx["pages"]) >= 1
    assert ctx["pages"][0]["slug"] == "/"
    assert isinstance(ctx["page_goals"], list)
    assert "lead_generation" in ctx["page_goals"]
    assert isinstance(ctx["content_distribution"], dict)
    assert isinstance(ctx["open_questions"], list)
    assert "required_features_by_page" in ctx


def test_functional_analyst_blueprint_context_has_per_page_features(workspace_factory):
    workspace_factory()
    save_artifact("project.json", _project())
    save_artifact("site_blueprint.json", _site_blueprint(mode="multi_page", site_type="institutional_site"))

    from agents.functional_analyst_agent import FunctionalAnalystAgent

    result = FunctionalAnalystAgent().run()

    ctx = result["blueprint_context"]
    assert ctx["navigation_mode"] == "multi_page"
    features = ctx["required_features_by_page"]
    assert "/" in features
    assert isinstance(features["/"], list)


def test_functional_analyst_preserves_open_questions_from_blueprint(workspace_factory):
    workspace_factory()
    save_artifact("project.json", _project())
    save_artifact("site_blueprint.json", _site_blueprint())

    from agents.functional_analyst_agent import FunctionalAnalystAgent

    result = FunctionalAnalystAgent().run()

    ctx = result["blueprint_context"]
    assert any("practica" in q.lower() for q in ctx["open_questions"])


# ---------------------------------------------------------------------------
# FunctionalAnalystAgent — without blueprint (backward compat)
# ---------------------------------------------------------------------------

def test_functional_analyst_works_without_blueprint(workspace_factory):
    workspace_factory()
    save_artifact("project.json", _project())
    # No site_blueprint.json saved

    from agents.functional_analyst_agent import FunctionalAnalystAgent

    result = FunctionalAnalystAgent().run()

    assert "scope" in result
    assert "sections" in result
    assert result.get("blueprint_context") is None


def test_functional_spec_schema_valid_with_blueprint(workspace_factory):
    workspace_factory()
    save_artifact("project.json", _project())
    save_artifact("site_blueprint.json", _site_blueprint())

    from agents.functional_analyst_agent import FunctionalAnalystAgent

    result = FunctionalAnalystAgent().run()
    validate_artifact_data(result, "functional_spec.json", producer="FunctionalAnalystAgent")


def test_functional_spec_schema_valid_without_blueprint(workspace_factory):
    workspace_factory()
    save_artifact("project.json", _project())

    from agents.functional_analyst_agent import FunctionalAnalystAgent

    result = FunctionalAnalystAgent().run()
    validate_artifact_data(result, "functional_spec.json", producer="FunctionalAnalystAgent")


# ---------------------------------------------------------------------------
# UXStructureAgent — with blueprint
# ---------------------------------------------------------------------------

def test_ux_structure_adds_blueprint_context_when_blueprint_exists(workspace_factory):
    workspace_factory()
    save_artifact("functional_spec.json", _functional_spec())
    save_artifact("site_blueprint.json", _site_blueprint())

    from agents.ux_structure_agent import UXStructureAgent

    result = UXStructureAgent().run()

    assert "blueprint_context" in result
    ctx = result["blueprint_context"]
    assert ctx is not None
    assert ctx["navigation_mode"] == "single_page"
    assert isinstance(ctx["primary_flow"], list)
    assert isinstance(ctx["secondary_flow"], list)
    assert "hero" in ctx["primary_flow"]
    assert "services" in ctx["primary_flow"]
    assert isinstance(ctx["content_priority"], list)
    assert ctx["cta_placement"] == "home_primary"


def test_ux_structure_primary_flow_reflects_blueprint_hierarchy(workspace_factory):
    workspace_factory()
    save_artifact("functional_spec.json", _functional_spec())
    save_artifact("site_blueprint.json", _site_blueprint(mode="multi_page", site_type="institutional_site"))

    from agents.ux_structure_agent import UXStructureAgent

    result = UXStructureAgent().run()

    ctx = result["blueprint_context"]
    assert ctx["navigation_mode"] == "multi_page"
    assert ctx["primary_flow"] == ["hero", "services", "cta"]
    assert "team" in ctx["secondary_flow"]


# ---------------------------------------------------------------------------
# UXStructureAgent — without blueprint (backward compat)
# ---------------------------------------------------------------------------

def test_ux_structure_works_without_blueprint(workspace_factory):
    workspace_factory()
    save_artifact("functional_spec.json", _functional_spec())
    # No site_blueprint.json

    from agents.ux_structure_agent import UXStructureAgent

    result = UXStructureAgent().run()

    assert "sections" in result
    assert "main_cta" in result
    assert result.get("blueprint_context") is None


def test_layout_schema_valid_with_blueprint(workspace_factory):
    workspace_factory()
    save_artifact("functional_spec.json", _functional_spec())
    save_artifact("site_blueprint.json", _site_blueprint())

    from agents.ux_structure_agent import UXStructureAgent

    result = UXStructureAgent().run()
    validate_artifact_data(result, "layout.json", producer="UXStructureAgent")


def test_layout_schema_valid_without_blueprint(workspace_factory):
    workspace_factory()
    save_artifact("functional_spec.json", _functional_spec())

    from agents.ux_structure_agent import UXStructureAgent

    result = UXStructureAgent().run()
    validate_artifact_data(result, "layout.json", producer="UXStructureAgent")


# ---------------------------------------------------------------------------
# PageSpecAgent — with blueprint
# ---------------------------------------------------------------------------

def test_page_spec_adds_blueprint_context_when_blueprint_exists(workspace_factory):
    workspace_factory()
    save_artifact("project.json", _project())
    save_artifact("content.json", _content())
    save_artifact("assets.json", _assets())
    save_artifact("business_profile.json", _business_profile())
    save_artifact("site_blueprint.json", _site_blueprint())

    from agents.page_spec_agent import PageSpecAgent

    result = PageSpecAgent().run()

    assert "blueprint_context" in result
    ctx = result["blueprint_context"]
    assert ctx is not None
    assert ctx["site_type"] == "one_page"
    assert ctx["navigation_mode"] == "single_page"
    assert ctx["page_strategy"] == "single_page"
    assert "content_hierarchy" in ctx
    assert ctx["content_hierarchy"]["primary"] == ["hero", "services", "cta"]
    assert "cta_strategy" in ctx
    assert ctx["cta_strategy"]["objective"] == "lead_generation"


def test_page_spec_blueprint_context_carries_multi_page_mode(workspace_factory):
    workspace_factory()
    save_artifact("project.json", _project())
    save_artifact("content.json", _content())
    save_artifact("assets.json", _assets())
    save_artifact("business_profile.json", _business_profile())
    save_artifact("site_blueprint.json", _site_blueprint(mode="multi_page", site_type="institutional_site"))

    from agents.page_spec_agent import PageSpecAgent

    result = PageSpecAgent().run()

    ctx = result["blueprint_context"]
    assert ctx["navigation_mode"] == "multi_page"


# ---------------------------------------------------------------------------
# PageSpecAgent — without blueprint (backward compat)
# ---------------------------------------------------------------------------

def test_page_spec_works_without_blueprint(workspace_factory):
    workspace_factory()
    save_artifact("project.json", _project())
    save_artifact("content.json", _content())
    save_artifact("assets.json", _assets())
    save_artifact("business_profile.json", _business_profile())
    # No site_blueprint.json

    from agents.page_spec_agent import PageSpecAgent

    result = PageSpecAgent().run()

    assert "theme" in result
    assert "pages" in result
    assert result.get("blueprint_context") is None


def test_page_spec_still_compatible_with_frontend_builder(workspace_factory):
    """page_spec.json must remain valid for FrontendBuilderAgent regardless of blueprint."""
    workspace_factory()
    save_artifact("project.json", _project())
    save_artifact("content.json", _content())
    save_artifact("assets.json", _assets())
    save_artifact("business_profile.json", _business_profile())
    save_artifact("site_blueprint.json", _site_blueprint())

    from agents.page_spec_agent import PageSpecAgent

    result = PageSpecAgent().run()

    pages = result["pages"]
    assert len(pages) == 1
    sections = pages[0]["sections"]
    assert sections

    for section in sections:
        assert "type" in section
        assert "component" in section
        assert "data" in section

    navbar = sections[0]
    assert navbar["type"] == "navbar"
    for item in navbar["data"]["navigation_items"]:
        assert item["url"].startswith("#")


def test_page_spec_schema_valid_with_blueprint(workspace_factory):
    workspace_factory()
    save_artifact("project.json", _project())
    save_artifact("content.json", _content())
    save_artifact("assets.json", _assets())
    save_artifact("business_profile.json", _business_profile())
    save_artifact("site_blueprint.json", _site_blueprint())

    from agents.page_spec_agent import PageSpecAgent

    result = PageSpecAgent().run()
    validate_artifact_data(result, "page_spec.json", producer="PageSpecAgent")


# ---------------------------------------------------------------------------
# Pipeline-level checks
# ---------------------------------------------------------------------------

def test_full_pipeline_generates_all_artifacts_with_blueprint(run_pipeline_in_workspace):
    workspace = run_pipeline_in_workspace(with_assets=True)

    artifacts = workspace / "output" / "artifacts"
    for name in [
        "project.json",
        "business_profile.json",
        "assets.json",
        "solution_profile.json",
        "site_blueprint.json",
        "functional_spec.json",
        "layout.json",
        "branding.json",
        "content.json",
        "page_spec.json",
        "art_direction.json",
        "qa_report.json",
    ]:
        assert (artifacts / name).exists(), f"Missing artifact: {name}"


def test_pipeline_does_not_generate_multiple_html_files(run_pipeline_in_workspace):
    workspace = run_pipeline_in_workspace()

    site_dir = workspace / "output" / "site"
    html_files = list(site_dir.glob("*.html"))
    assert len(html_files) == 1, f"Expected 1 HTML file, found {len(html_files)}: {html_files}"
    assert html_files[0].name == "index.html"


def test_output_html_is_generated_normally_with_blueprint(run_pipeline_in_workspace):
    workspace = run_pipeline_in_workspace(with_assets=True)

    index_html = workspace / "output" / "site" / "index.html"
    assert index_html.exists()
    content = index_html.read_text(encoding="utf-8")
    assert "<html" in content
    assert "<body" in content
    assert len(content) > 500


def test_qa_passes_when_blueprint_integration_active(run_pipeline_in_workspace):
    import json as _json

    workspace = run_pipeline_in_workspace(with_assets=True)
    qa_path = workspace / "output" / "artifacts" / "qa_report.json"
    qa = _json.loads(qa_path.read_text(encoding="utf-8"))
    assert qa["passed"] is True


def test_functional_spec_has_blueprint_context_in_full_pipeline(run_pipeline_in_workspace):
    import json as _json

    workspace = run_pipeline_in_workspace(with_assets=True)
    spec_path = workspace / "output" / "artifacts" / "functional_spec.json"
    spec = _json.loads(spec_path.read_text(encoding="utf-8"))

    assert "blueprint_context" in spec
    ctx = spec["blueprint_context"]
    assert ctx is not None
    assert "site_type" in ctx
    assert "navigation_mode" in ctx
    assert "pages" in ctx


def test_layout_has_blueprint_context_in_full_pipeline(run_pipeline_in_workspace):
    import json as _json

    workspace = run_pipeline_in_workspace(with_assets=True)
    layout_path = workspace / "output" / "artifacts" / "layout.json"
    layout = _json.loads(layout_path.read_text(encoding="utf-8"))

    assert "blueprint_context" in layout
    ctx = layout["blueprint_context"]
    assert ctx is not None
    assert "navigation_mode" in ctx
    assert "primary_flow" in ctx
    assert isinstance(ctx["primary_flow"], list)


def test_page_spec_has_blueprint_context_in_full_pipeline(run_pipeline_in_workspace):
    import json as _json

    workspace = run_pipeline_in_workspace(with_assets=True)
    spec_path = workspace / "output" / "artifacts" / "page_spec.json"
    spec = _json.loads(spec_path.read_text(encoding="utf-8"))

    assert "blueprint_context" in spec
    ctx = spec["blueprint_context"]
    assert ctx is not None
    assert "site_type" in ctx
    assert "content_hierarchy" in ctx
    assert "cta_strategy" in ctx
