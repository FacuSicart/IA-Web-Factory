from pathlib import Path

from core.file_manager import save_artifact
from core.schema_validator import validate_artifact_data


def _project(*, site_type="one_page", industry="fitness", sections=None, main_goal="conseguir consultas"):
    return {
        "business_name": "Blueprint Test",
        "industry": industry,
        "location": "Buenos Aires",
        "site_type": site_type,
        "main_goal": main_goal,
        "desired_style": "profesional",
        "requested_sections": sections or ["hero", "servicios", "contacto"],
        "requested_features": [],
        "available_assets": {"logo": False, "texts": False, "images": False},
        "missing_info": [],
        "contact": {},
    }


def _business_profile(*, whatsapp="", address=""):
    return {
        "company": {"name": "Blueprint Test", "industry": "fitness", "location": "BA", "target_audience": "", "tone": "", "values": []},
        "branding": {"style": "", "preferred_colors": [], "logo_available": False},
        "contact": {
            "phone": "", "whatsapp": whatsapp, "email": "",
            "instagram": "", "facebook": "", "linkedin": "",
            "address": address, "google_maps": "", "website": "",
        },
        "assets": {"logo": False, "favicon": False, "images": []},
    }


def _assets(**overrides):
    base = {"logo": "", "favicon": "", "hero": "", "gallery": [], "team": [], "other": [], "all": []}
    base.update(overrides)
    return base


def _solution_profile(*, solution_type="one_page", mode="single_page", capabilities=None, warnings=None, questions=None):
    return {
        "solution_type": solution_type,
        "requested_solution_type": solution_type,
        "requested_platform": None,
        "requested_builder": None,
        "recommended_solution_type": solution_type,
        "technical_recommendation": {"platform": "html", "builder": "html_onepage", "reason": "test"},
        "delivery_recommendation": {"builder": "html_onepage", "reason": "test"},
        "fallback_builder": "html_onepage",
        "decision_source": "system_recommendation",
        "support_level": "native",
        "supported_now": True,
        "can_generate_preview": True,
        "complexity": "low",
        "page_strategy": {"mode": mode, "estimated_pages": 1 if mode == "single_page" else 5},
        "required_capabilities": capabilities or {
            "cms": False, "authentication": False, "roles": False,
            "payments": False, "inventory": False, "products": False,
            "orders": False, "booking": False, "blog": False,
            "contact_form": True, "whatsapp": False, "maps": False, "analytics": False,
        },
        "architecture_reasoning": ["test reasoning"],
        "warnings": warnings or [],
        "open_questions": questions or [],
        "future_builders": [],
    }


def _setup(workspace_factory, *, project=None, business_profile=None, assets=None, solution_profile=None):
    workspace_factory()
    save_artifact("project.json", project or _project())
    save_artifact("business_profile.json", business_profile or _business_profile())
    save_artifact("assets.json", assets or _assets())
    save_artifact("solution_profile.json", solution_profile or _solution_profile())
    save_artifact("branding.json", {
        "primary_color": "#111111",
        "secondary_color": "#ffffff",
        "accent_color": "#ff6600",
        "background_color": "#ffffff",
        "text_color": "#111111",
        "font_heading": "Inter",
        "font_body": "Inter",
        "visual_tone": "profesional",
        "button_style": "solid",
    })


def test_site_blueprint_schema_file_exists():
    assert Path("schemas/site_blueprint.schema.json").exists()


def test_generates_site_blueprint_json_and_validates_schema(workspace_factory):
    _setup(workspace_factory)
    from agents.site_blueprint_agent import SiteBlueprintAgent

    result = SiteBlueprintAgent().run()

    validate_artifact_data(result, "site_blueprint.json", producer="SiteBlueprintAgent")
    assert result["site_type"] == "one_page"
    assert result["pages"][0]["slug"] == "/"


def test_single_page_blueprint_keeps_all_content_on_home(workspace_factory):
    _setup(workspace_factory)
    from agents.site_blueprint_agent import SiteBlueprintAgent

    result = SiteBlueprintAgent().run()

    assert result["navigation"]["mode"] == "single_page"
    assert len(result["pages"]) == 1
    assert result["content_distribution"]["separate_pages"] == []
    assert "hero" in result["content_hierarchy"]["primary"]


def test_multi_page_blueprint_models_conceptual_pages_without_builder_changes(workspace_factory):
    solution = _solution_profile(solution_type="institutional_site", mode="multi_page")
    _setup(workspace_factory, project=_project(site_type="institutional"), solution_profile=solution)
    from agents.site_blueprint_agent import SiteBlueprintAgent

    result = SiteBlueprintAgent().run()
    slugs = {page["slug"] for page in result["pages"]}

    assert result["navigation"]["mode"] == "multi_page"
    assert "/" in slugs
    assert "/servicios" in slugs
    assert "/contacto" in slugs
    assert result["page_relationships"]
    assert any("builder actual" in warning.lower() for warning in result["warnings"])


def test_product_assets_create_catalog_structure_and_purchase_cta(workspace_factory):
    capabilities = _solution_profile()["required_capabilities"] | {"products": True, "payments": True}
    solution = _solution_profile(solution_type="ecommerce", mode="multi_page", capabilities=capabilities)
    assets = _assets(other=["assets/products/item-1.jpg"], all=["assets/products/item-1.jpg"])
    _setup(workspace_factory, assets=assets, solution_profile=solution)
    from agents.site_blueprint_agent import SiteBlueprintAgent

    result = SiteBlueprintAgent().run()

    assert result["cta_strategy"]["objective"] == "purchase"
    assert "/catalogo" in result["content_distribution"]["separate_pages"]
    assert "catalog" in result["future_sections"]
    assert "products" in result["content_hierarchy"]["primary"]
    assert any("catalogo" in line.lower() for line in result["architecture_reasoning"])


def test_gallery_assets_add_gallery_content_and_questions(workspace_factory):
    assets = _assets(gallery=["assets/gallery/a.jpg"], all=["assets/gallery/a.jpg"])
    _setup(workspace_factory, assets=assets)
    from agents.site_blueprint_agent import SiteBlueprintAgent

    result = SiteBlueprintAgent().run()

    assert "gallery" in result["content_hierarchy"]["secondary"]
    assert "gallery" in result["future_sections"]
    assert any("galeria" in question.lower() for question in result["open_questions"])


def test_team_assets_add_team_content_and_questions(workspace_factory):
    assets = _assets(team=["assets/team/person.jpg"], all=["assets/team/person.jpg"])
    _setup(workspace_factory, assets=assets)
    from agents.site_blueprint_agent import SiteBlueprintAgent

    result = SiteBlueprintAgent().run()

    assert "team" in result["content_hierarchy"]["secondary"]
    assert "team" in result["future_sections"]
    assert any("equipo" in question.lower() for question in result["open_questions"])


def test_existing_brand_is_reflected_in_reasoning_and_questions(workspace_factory):
    assets = _assets(logo="assets/logo.png", favicon="assets/favicon.ico", all=["assets/logo.png", "assets/favicon.ico"])
    _setup(workspace_factory, assets=assets)
    from agents.site_blueprint_agent import SiteBlueprintAgent

    result = SiteBlueprintAgent().run()

    assert any("marca" in line.lower() for line in result["architecture_reasoning"])
    assert any("identidad visual" in question.lower() for question in result["open_questions"])


def test_booking_capability_creates_booking_cta_and_future_section(workspace_factory):
    capabilities = _solution_profile()["required_capabilities"] | {"booking": True}
    solution = _solution_profile(solution_type="booking", mode="multi_page", capabilities=capabilities)
    _setup(workspace_factory, solution_profile=solution)
    from agents.site_blueprint_agent import SiteBlueprintAgent

    result = SiteBlueprintAgent().run()

    assert result["cta_strategy"]["objective"] == "booking"
    assert "booking" in result["future_sections"]
    assert "/reservas" in result["content_distribution"]["separate_pages"]


def test_preserves_solution_architect_warnings_and_open_questions(workspace_factory):
    solution = _solution_profile(warnings=["warning desde solution architect"], questions=["pregunta desde solution architect"])
    _setup(workspace_factory, solution_profile=solution)
    from agents.site_blueprint_agent import SiteBlueprintAgent

    result = SiteBlueprintAgent().run()

    assert "warning desde solution architect" in result["warnings"]
    assert "pregunta desde solution architect" in result["open_questions"]
