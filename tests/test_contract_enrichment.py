"""
Tests for Phase 5.2 — Contract Enrichment.

Verifies:
- site_blueprint.json estimated_sections are enriched objects with funnel_stage/visual_weight
- assets.json includes filename-inferred metadata
- branding.json button_style is always consistent with visual_identity.button_style
- QA warns on cross-artifact inconsistencies
"""
from core.file_manager import save_artifact
from core.schema_validator import validate_artifact_data


# ---------------------------------------------------------------------------
# Factories
# ---------------------------------------------------------------------------

def _project(*, industry="fitness", site_type="one_page", sections=None):
    return {
        "business_name": "Test",
        "industry": industry,
        "location": "BA",
        "site_type": site_type,
        "main_goal": "conseguir clientes",
        "desired_style": "energico",
        "requested_sections": sections or ["hero", "servicios", "planes", "testimonios", "contacto"],
        "requested_features": [],
        "available_assets": {"logo": False, "texts": False, "images": False},
        "missing_info": [],
        "contact": {},
    }


def _business_profile():
    return {
        "company": {"name": "Test", "industry": "fitness", "location": "BA", "target_audience": "", "tone": "", "values": []},
        "branding": {"style": "", "preferred_colors": [], "logo_available": False},
        "contact": {
            "phone": "", "whatsapp": "", "email": "",
            "instagram": "", "facebook": "", "linkedin": "",
            "address": "", "google_maps": "", "website": "",
        },
        "assets": {"logo": False, "favicon": False, "images": []},
    }


def _solution_profile(*, mode="single_page"):
    return {
        "solution_type": "one_page",
        "requested_solution_type": "one_page",
        "requested_platform": None,
        "requested_builder": None,
        "recommended_solution_type": "one_page",
        "technical_recommendation": {"platform": "html", "builder": "html_onepage", "reason": "test"},
        "delivery_recommendation": {"builder": "html_onepage", "reason": "test"},
        "fallback_builder": "html_onepage",
        "decision_source": "system_recommendation",
        "support_level": "native",
        "supported_now": True,
        "can_generate_preview": True,
        "complexity": "low",
        "page_strategy": {"mode": mode, "estimated_pages": 1},
        "required_capabilities": {
            "cms": False, "authentication": False, "roles": False,
            "payments": False, "inventory": False, "products": False,
            "orders": False, "booking": False, "blog": False,
            "contact_form": True, "whatsapp": False, "maps": False, "analytics": False,
        },
        "architecture_reasoning": ["test"],
        "warnings": [],
        "open_questions": [],
        "future_builders": [],
    }


def _empty_assets():
    return {"logo": "", "favicon": "", "hero": "", "gallery": [], "team": [], "other": [], "all": []}


def _setup_blueprint(workspace_factory, *, sections=None):
    workspace_factory()
    save_artifact("project.json", _project(sections=sections))
    save_artifact("business_profile.json", _business_profile())
    save_artifact("assets.json", _empty_assets())
    save_artifact("solution_profile.json", _solution_profile())


# ---------------------------------------------------------------------------
# SiteBlueprintAgent — enriched sections
# ---------------------------------------------------------------------------

class TestBlueprintEnrichment:

    def test_estimated_sections_are_objects_not_strings(self, workspace_factory):
        _setup_blueprint(workspace_factory)
        from agents.site_blueprint_agent import SiteBlueprintAgent

        result = SiteBlueprintAgent().run()

        sections = result["pages"][0]["estimated_sections"]
        assert len(sections) > 0
        for sec in sections:
            assert isinstance(sec, dict)
            assert "id" in sec
            assert "label" in sec
            assert "funnel_stage" in sec
            assert "visual_weight" in sec

    def test_hero_is_awareness_primary(self, workspace_factory):
        _setup_blueprint(workspace_factory, sections=["hero", "contacto"])
        from agents.site_blueprint_agent import SiteBlueprintAgent

        result = SiteBlueprintAgent().run()

        by_id = {s["id"]: s for s in result["pages"][0]["estimated_sections"]}
        assert "hero" in by_id
        assert by_id["hero"]["funnel_stage"] == "awareness"
        assert by_id["hero"]["visual_weight"] == "primary"

    def test_contacto_is_action_primary(self, workspace_factory):
        _setup_blueprint(workspace_factory, sections=["hero", "contacto"])
        from agents.site_blueprint_agent import SiteBlueprintAgent

        result = SiteBlueprintAgent().run()

        by_id = {s["id"]: s for s in result["pages"][0]["estimated_sections"]}
        contact = by_id.get("contacto") or by_id.get("contact")
        assert contact is not None
        assert contact["funnel_stage"] == "action"
        assert contact["visual_weight"] == "primary"

    def test_testimonios_is_trust_secondary(self, workspace_factory):
        _setup_blueprint(workspace_factory, sections=["hero", "testimonios", "contacto"])
        from agents.site_blueprint_agent import SiteBlueprintAgent

        result = SiteBlueprintAgent().run()

        by_id = {s["id"]: s for s in result["pages"][0]["estimated_sections"]}
        assert "testimonios" in by_id
        assert by_id["testimonios"]["funnel_stage"] == "trust"
        assert by_id["testimonios"]["visual_weight"] == "secondary"

    def test_planes_is_desire_primary(self, workspace_factory):
        _setup_blueprint(workspace_factory, sections=["hero", "planes", "contacto"])
        from agents.site_blueprint_agent import SiteBlueprintAgent

        result = SiteBlueprintAgent().run()

        by_id = {s["id"]: s for s in result["pages"][0]["estimated_sections"]}
        assert "planes" in by_id
        assert by_id["planes"]["funnel_stage"] == "desire"
        assert by_id["planes"]["visual_weight"] == "primary"

    def test_faq_is_interest_supporting(self, workspace_factory):
        _setup_blueprint(workspace_factory, sections=["hero", "faq", "contacto"])
        from agents.site_blueprint_agent import SiteBlueprintAgent

        result = SiteBlueprintAgent().run()

        by_id = {s["id"]: s for s in result["pages"][0]["estimated_sections"]}
        assert "faq" in by_id
        assert by_id["faq"]["funnel_stage"] == "interest"
        assert by_id["faq"]["visual_weight"] == "supporting"

    def test_servicios_is_interest_secondary(self, workspace_factory):
        _setup_blueprint(workspace_factory, sections=["hero", "servicios", "contacto"])
        from agents.site_blueprint_agent import SiteBlueprintAgent

        result = SiteBlueprintAgent().run()

        by_id = {s["id"]: s for s in result["pages"][0]["estimated_sections"]}
        assert "servicios" in by_id
        assert by_id["servicios"]["funnel_stage"] == "interest"
        assert by_id["servicios"]["visual_weight"] == "secondary"

    def test_section_ids_contain_no_spaces(self, workspace_factory):
        _setup_blueprint(workspace_factory)
        from agents.site_blueprint_agent import SiteBlueprintAgent

        result = SiteBlueprintAgent().run()

        for section in result["pages"][0]["estimated_sections"]:
            assert isinstance(section["id"], str)
            assert " " not in section["id"], f"Section ID has spaces: '{section['id']}'"

    def test_section_labels_are_non_empty(self, workspace_factory):
        _setup_blueprint(workspace_factory)
        from agents.site_blueprint_agent import SiteBlueprintAgent

        result = SiteBlueprintAgent().run()

        for section in result["pages"][0]["estimated_sections"]:
            assert section["label"], f"Empty label for section '{section['id']}'"

    def test_inference_is_deterministic(self, workspace_factory):
        _setup_blueprint(workspace_factory)
        from agents.site_blueprint_agent import SiteBlueprintAgent

        result1 = SiteBlueprintAgent().run()
        result2 = SiteBlueprintAgent().run()

        assert result1["pages"][0]["estimated_sections"] == result2["pages"][0]["estimated_sections"]

    def test_site_blueprint_schema_valid_with_enriched_sections(self, workspace_factory):
        _setup_blueprint(workspace_factory)
        from agents.site_blueprint_agent import SiteBlueprintAgent

        result = SiteBlueprintAgent().run()

        validate_artifact_data(result, "site_blueprint.json", producer="SiteBlueprintAgent")


# ---------------------------------------------------------------------------
# BrandingAgent — button_style consistency
# ---------------------------------------------------------------------------

class TestBrandingButtonStyle:

    def test_button_style_matches_visual_identity(self, workspace_factory):
        workspace_factory()
        save_artifact("project.json", _project())
        save_artifact("business_profile.json", _business_profile())
        save_artifact("assets.json", _empty_assets())

        from agents.branding_agent import BrandingAgent

        result = BrandingAgent().run()

        vi_btn = result["visual_identity"]["button_style"]["value"]
        top_btn = result["button_style"]
        _mapping = {"outlined": "sharp"}
        expected = _mapping.get(vi_btn, vi_btn)
        assert top_btn == expected, (
            f"button_style='{top_btn}' does not match visual_identity.button_style='{vi_btn}'"
        )

    def test_branding_schema_valid_with_derived_button_style(self, workspace_factory):
        workspace_factory()
        save_artifact("project.json", _project())
        save_artifact("business_profile.json", _business_profile())
        save_artifact("assets.json", _empty_assets())

        from agents.branding_agent import BrandingAgent

        result = BrandingAgent().run()

        validate_artifact_data(result, "branding.json", producer="BrandingAgent")

    def test_button_style_is_valid_enum_value(self, workspace_factory):
        workspace_factory()
        save_artifact("project.json", _project())
        save_artifact("business_profile.json", _business_profile())
        save_artifact("assets.json", _empty_assets())

        from agents.branding_agent import BrandingAgent

        result = BrandingAgent().run()

        assert result["button_style"] in ("rounded", "pill", "sharp")


# ---------------------------------------------------------------------------
# AssetsAgent — metadata inference
# ---------------------------------------------------------------------------

class TestAssetMetadata:

    def test_no_files_produces_no_metadata(self, workspace_factory):
        workspace_factory()
        from agents.assets_agent import AssetsAgent

        result = AssetsAgent().run()

        assert result.get("logo_metadata") is None
        assert result.get("favicon_metadata") is None
        assert result.get("hero_metadata") is None
        assert result.get("gallery_metadata") == []
        assert result.get("team_metadata") == []

    def test_assets_schema_valid_without_files(self, workspace_factory):
        workspace_factory()
        from agents.assets_agent import AssetsAgent

        result = AssetsAgent().run()

        validate_artifact_data(result, "assets.json", producer="AssetsAgent")

    def test_infer_metadata_has_required_fields(self, workspace_factory):
        workspace_factory()
        from agents.assets_agent import AssetsAgent

        meta = AssetsAgent()._infer_asset_metadata("assets/logo.svg", "logo")

        assert meta["source"] == "filename_inference"
        assert "subject" in meta
        assert "style" in meta
        assert "confidence" in meta
        assert 0.0 <= meta["confidence"] <= 1.0

    def test_svg_logo_is_vector(self, workspace_factory):
        workspace_factory()
        from agents.assets_agent import AssetsAgent

        meta = AssetsAgent()._infer_asset_metadata("assets/logo.svg", "logo")

        assert meta["style"] == "vector"
        assert meta["subject"] == "logo"

    def test_ico_favicon_is_vector(self, workspace_factory):
        workspace_factory()
        from agents.assets_agent import AssetsAgent

        meta = AssetsAgent()._infer_asset_metadata("assets/favicon.ico", "favicon")

        assert meta["style"] == "vector"
        assert meta["subject"] == "logo"

    def test_jpg_hero_is_photography(self, workspace_factory):
        workspace_factory()
        from agents.assets_agent import AssetsAgent

        meta = AssetsAgent()._infer_asset_metadata("assets/hero-gym.jpg", "hero")

        assert meta["style"] == "photography"

    def test_team_category_is_portrait(self, workspace_factory):
        workspace_factory()
        from agents.assets_agent import AssetsAgent

        meta = AssetsAgent()._infer_asset_metadata("assets/team/person.jpg", "team")

        assert meta["subject"] == "portrait"

    def test_gym_keyword_gives_people_action(self, workspace_factory):
        workspace_factory()
        from agents.assets_agent import AssetsAgent

        meta = AssetsAgent()._infer_asset_metadata("assets/hero-gym.jpg", "hero")

        assert meta["subject"] == "people_action"

    def test_confidence_is_float_between_0_and_1(self, workspace_factory):
        workspace_factory()
        from agents.assets_agent import AssetsAgent

        for path, cat in [
            ("assets/logo.svg", "logo"),
            ("assets/hero.jpg", "hero"),
            ("assets/team/person.jpg", "team"),
            ("assets/random.png", "gallery"),
        ]:
            meta = AssetsAgent()._infer_asset_metadata(path, cat)
            assert 0.0 <= meta["confidence"] <= 1.0, f"Invalid confidence for {path}"

    def test_assets_schema_valid_with_metadata(self, workspace_factory):
        workspace_factory()
        from core.schemas import AssetsSchema, AssetMetadataSchema

        assets_data = AssetsSchema(
            logo="assets/logo.svg",
            logo_metadata=AssetMetadataSchema(
                source="filename_inference",
                subject="logo",
                style="vector",
                mood=None,
                confidence=0.95,
            ),
            gallery_metadata=[
                AssetMetadataSchema(
                    source="filename_inference",
                    subject="people_action",
                    style="photography",
                    mood="energetic",
                    confidence=0.80,
                )
            ],
        ).model_dump()

        validate_artifact_data(assets_data, "assets.json", producer="AssetsAgent")


# ---------------------------------------------------------------------------
# QAAgent — cross-artifact consistency
# ---------------------------------------------------------------------------

class TestQACrossArtifact:

    def _branding_divergent(self):
        """branding.json with button_style='rounded' but vi.button_style='pill'."""
        return {
            "primary_color": "#1a1a2e",
            "secondary_color": "#16213e",
            "accent_color": "#ff6b35",
            "background_color": "#0f0f1a",
            "text_color": "#eaeaea",
            "font_heading": "Montserrat",
            "font_body": "Open Sans",
            "visual_tone": "Energético",
            "button_style": "rounded",
            "primary_color_source": "theme",
            "secondary_color_source": "theme",
            "accent_color_source": "theme",
            "typography_source": "theme",
            "logo_palette": [],
            "visual_identity": {
                "button_style": {"value": "pill", "source": "industry_recommendation", "confidence": 0.75},
                "mood": {"value": "energetic", "source": "industry_recommendation", "confidence": 0.75},
                "palette": {"value": "dark_vibrant", "source": "industry_recommendation", "confidence": 0.75},
                "spacing": {"value": "compact", "source": "industry_recommendation", "confidence": 0.75},
                "corner_radius": {"value": "rounded", "source": "industry_recommendation", "confidence": 0.75},
                "shadow_style": {"value": "dramatic", "source": "industry_recommendation", "confidence": 0.75},
                "card_style": {"value": "elevated", "source": "industry_recommendation", "confidence": 0.75},
                "hero_style": {"value": "fullscreen", "source": "industry_recommendation", "confidence": 0.75},
                "icon_style": {"value": "bold", "source": "industry_recommendation", "confidence": 0.75},
                "typography_style": {"value": "strong", "source": "industry_recommendation", "confidence": 0.75},
                "animation_level": {"value": "high", "source": "industry_recommendation", "confidence": 0.75},
                "imagery_style": {"value": "action", "source": "industry_recommendation", "confidence": 0.75},
                "section_density": {"value": "dense", "source": "industry_recommendation", "confidence": 0.75},
                "cta_style": {"value": "prominent", "source": "industry_recommendation", "confidence": 0.75},
                "background_style": {"value": "dark", "source": "industry_recommendation", "confidence": 0.75},
            },
        }

    def test_qa_warns_on_button_style_divergence(self, workspace_factory):
        workspace_factory()
        save_artifact("branding.json", self._branding_divergent())

        from agents.qa_agent import QAAgent

        issues = QAAgent()._validate_cross_artifact_consistency()
        messages = [i.message for i in issues]

        assert any("button_style" in m for m in messages)

    def test_qa_no_warning_when_button_style_consistent(self, workspace_factory):
        workspace_factory()
        branding = self._branding_divergent()
        branding["button_style"] = "pill"  # now matches visual_identity
        save_artifact("branding.json", branding)

        from agents.qa_agent import QAAgent

        issues = QAAgent()._validate_cross_artifact_consistency()
        button_issues = [i for i in issues if "button_style" in i.message]

        assert len(button_issues) == 0

    def test_qa_warns_on_navigation_mode_divergence(self, workspace_factory):
        workspace_factory()
        save_artifact("solution_profile.json", _solution_profile(mode="single_page"))
        save_artifact("site_blueprint.json", {
            "site_type": "one_page",
            "navigation": {"mode": "multi_page", "menu_style": "hierarchical_menu", "estimated_depth": 2},
            "pages": [{
                "slug": "/",
                "title": "Inicio",
                "purpose": "landing",
                "goal": "lead_generation",
                "priority": 1,
                "estimated_sections": [
                    {"id": "hero", "label": "Hero", "funnel_stage": "awareness", "visual_weight": "primary"},
                ],
                "future_components": [],
            }],
            "page_relationships": [],
            "content_hierarchy": {"primary": ["hero"], "secondary": [], "tertiary": []},
            "cta_strategy": {"objective": "contact", "primary_cta": "Contactar", "secondary_ctas": [], "distribution": "home_primary"},
            "content_distribution": {"home": ["hero"], "separate_pages": [], "shared_sections": [], "deferred": []},
            "future_sections": [],
            "architecture_reasoning": ["test"],
            "warnings": [],
            "open_questions": [],
        })

        from agents.qa_agent import QAAgent

        issues = QAAgent()._validate_cross_artifact_consistency()
        messages = [i.message for i in issues]

        assert any("navigation.mode" in m or "mode" in m.lower() for m in messages)

    def test_qa_no_issue_when_no_artifacts(self, workspace_factory):
        workspace_factory()
        # No artifacts saved — should gracefully return empty list

        from agents.qa_agent import QAAgent

        issues = QAAgent()._validate_cross_artifact_consistency()

        assert isinstance(issues, list)

    def test_consistency_issues_are_warnings_not_errors(self, workspace_factory):
        workspace_factory()
        save_artifact("branding.json", self._branding_divergent())

        from agents.qa_agent import QAAgent

        issues = QAAgent()._validate_cross_artifact_consistency()
        button_issues = [i for i in issues if "button_style" in i.message]

        assert len(button_issues) > 0
        for issue in button_issues:
            assert issue.severity == "warning", "Cross-artifact issues must be warnings, not errors"
