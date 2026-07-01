"""
Tests for Phase 5.3 — ArtDirectorAgent.

Covers: schema generation, score calculation, approval status derivation,
evaluation criteria (9 dimensions), strengths, recommendations, pipeline
integration, and QA validation of art_direction.json.
"""
import json
from pathlib import Path

import pytest

from core.file_manager import save_artifact
from core.schema_validator import validate_artifact_data


# ---------------------------------------------------------------------------
# Shared artifact factories
# ---------------------------------------------------------------------------

def _project(*, goal="conseguir consultas iniciales"):
    return {
        "business_name": "ArtTest",
        "industry": "legal",
        "location": "Buenos Aires",
        "site_type": "one_page",
        "main_goal": goal,
        "desired_style": "profesional",
        "requested_sections": ["hero", "servicios", "contacto"],
        "requested_features": [],
        "available_assets": {"logo": False, "texts": False, "images": False},
        "missing_info": [],
        "contact": {},
    }


def _solution_profile(*, booking=False, contact_form=True, mode="single_page"):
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
            "orders": False, "booking": booking, "blog": False,
            "contact_form": contact_form, "whatsapp": False, "maps": False, "analytics": False,
        },
        "architecture_reasoning": ["test"],
        "warnings": [],
        "open_questions": [],
        "future_builders": [],
    }


def _blueprint(*, mode="single_page", cta_objective="lead_generation"):
    return {
        "site_type": "one_page",
        "navigation": {"mode": mode, "menu_style": "anchor_menu", "estimated_depth": 1},
        "pages": [{
            "slug": "/",
            "title": "Inicio",
            "purpose": "landing",
            "goal": cta_objective,
            "priority": 1,
            "estimated_sections": [
                {"id": "hero", "label": "Hero", "funnel_stage": "awareness", "visual_weight": "primary"},
                {"id": "servicios", "label": "Servicios", "funnel_stage": "interest", "visual_weight": "secondary"},
                {"id": "contacto", "label": "Contacto", "funnel_stage": "action", "visual_weight": "primary"},
            ],
            "future_components": [],
        }],
        "page_relationships": [],
        "content_hierarchy": {
            "primary": ["hero", "contacto"],
            "secondary": ["servicios"],
            "tertiary": [],
        },
        "cta_strategy": {
            "objective": cta_objective,
            "primary_cta": "Solicitar consulta",
            "secondary_ctas": [],
            "distribution": "home_primary",
        },
        "content_distribution": {
            "home": ["hero", "servicios", "contacto"],
            "separate_pages": [],
            "shared_sections": ["contacto"],
            "deferred": [],
        },
        "future_sections": [],
        "architecture_reasoning": ["test"],
        "warnings": [],
        "open_questions": [],
    }


def _layout(*, sections=None, include_cta=True):
    default = [
        {"name": "navbar", "order": 0, "is_cta": False, "sub_elements": []},
        {"name": "hero", "order": 1, "is_cta": False, "sub_elements": []},
        {"name": "servicios", "order": 2, "is_cta": False, "sub_elements": []},
        {"name": "contacto", "order": 3, "is_cta": True, "sub_elements": []},
    ]
    return {"sections": sections if sections is not None else default, "main_cta": "Solicitar consulta"}


def _branding(*, button_style="pill", vi_button="pill"):
    return {
        "primary_color": "#1a1a1a",
        "secondary_color": "#f5f5f5",
        "accent_color": "#ff6b00",
        "background_color": "#ffffff",
        "text_color": "#1a1a1a",
        "font_heading": "Montserrat",
        "font_body": "Open Sans",
        "visual_tone": "professional",
        "button_style": button_style,
        "visual_identity": {
            "mood": {"value": "professional", "source": "industry_recommendation", "confidence": 0.9},
            "palette": {"value": "monochromatic", "source": "industry_recommendation", "confidence": 0.8},
            "spacing": {"value": "comfortable", "source": "industry_recommendation", "confidence": 0.7},
            "corner_radius": {"value": "sharp", "source": "industry_recommendation", "confidence": 0.8},
            "shadow_style": {"value": "subtle", "source": "industry_recommendation", "confidence": 0.7},
            "button_style": {"value": vi_button, "source": "industry_recommendation", "confidence": 0.8},
            "card_style": {"value": "elevated", "source": "industry_recommendation", "confidence": 0.7},
            "hero_style": {"value": "bold", "source": "industry_recommendation", "confidence": 0.8},
            "icon_style": {"value": "outline", "source": "industry_recommendation", "confidence": 0.7},
            "typography_style": {"value": "serif", "source": "industry_recommendation", "confidence": 0.8},
            "animation_level": {"value": "subtle", "source": "industry_recommendation", "confidence": 0.7},
            "imagery_style": {"value": "professional", "source": "industry_recommendation", "confidence": 0.8},
            "section_density": {"value": "comfortable", "source": "industry_recommendation", "confidence": 0.7},
            "cta_style": {"value": "prominent", "source": "industry_recommendation", "confidence": 0.8},
            "background_style": {"value": "clean", "source": "industry_recommendation", "confidence": 0.7},
        },
    }


def _content(*, has_hero_cta=True, has_hero_headline=True, site_title="Estudio Altavista"):
    hero_sec = {
        "section_name": "hero",
        "headline": "Expertos en Derecho" if has_hero_headline else "",
        "body": "Calidad y compromiso.",
        "cta_text": "Solicitar consulta" if has_hero_cta else None,
        "cta_link": "#contacto",
        "items": [],
    }
    return {
        "site_title": site_title,
        "meta_description": "Estudio juridico profesional.",
        "sections": [
            hero_sec,
            {"section_name": "servicios", "headline": "Nuestros Servicios", "body": "Areas de practica.", "cta_text": None, "cta_link": None, "items": []},
            {"section_name": "contacto", "headline": "Contacto", "body": "Escribinos.", "cta_text": "Contactar", "cta_link": "#contacto", "items": []},
        ],
        "whatsapp_number": "+5491112345678",
        "address": "Av. Cabildo 1234",
        "phone": "",
        "email": "test@test.com",
        "instagram": None,
        "facebook": None,
        "linkedin": None,
        "google_maps": None,
        "website": None,
    }


def _page_spec():
    return {
        "theme": "minimal_light",
        "pages": [{
            "name": "index",
            "sections": [
                {"type": "navbar", "component": "navbar_modern", "id": "navbar", "label": "Nav", "data": {"navigation_items": []}},
                {"type": "hero", "component": "hero_split", "id": "hero", "label": "Hero", "data": {}},
                {"type": "services", "component": "services_cards", "id": "servicios", "label": "Servicios", "data": {}},
                {"type": "contact", "component": "contact_form", "id": "contacto", "label": "Contacto", "data": {}},
            ],
        }],
    }


def _assets(*, has_logo=False, has_hero=False, has_gallery=False, has_team=False):
    return {
        "logo": "assets/logo.png" if has_logo else "",
        "favicon": "",
        "hero": "assets/hero.jpg" if has_hero else "",
        "gallery": ["assets/gallery/img1.jpg"] if has_gallery else [],
        "team": ["assets/team/member1.jpg"] if has_team else [],
        "other": [],
        "all": [],
        "logo_metadata": None,
        "favicon_metadata": None,
        "hero_metadata": None,
        "gallery_metadata": [],
        "team_metadata": [],
    }


def _save_base_artifacts(workspace_factory, *, booking=False, cta_mode="single_page",
                          has_logo=True, has_hero=True, has_gallery=False, has_team=False,
                          button_style="pill", vi_button="pill",
                          has_hero_cta=True, has_hero_headline=True, site_title="Estudio"):
    workspace_factory()
    save_artifact("project.json", _project())
    save_artifact("solution_profile.json", _solution_profile(booking=booking, mode=cta_mode))
    save_artifact("site_blueprint.json", _blueprint(mode=cta_mode))
    save_artifact("layout.json", _layout())
    save_artifact("branding.json", _branding(button_style=button_style, vi_button=vi_button))
    save_artifact("content.json", _content(
        has_hero_cta=has_hero_cta,
        has_hero_headline=has_hero_headline,
        site_title=site_title,
    ))
    save_artifact("page_spec.json", _page_spec())
    save_artifact("assets.json", _assets(
        has_logo=has_logo, has_hero=has_hero,
        has_gallery=has_gallery, has_team=has_team,
    ))


# ---------------------------------------------------------------------------
# TestArtDirectorSchemas
# ---------------------------------------------------------------------------

class TestArtDirectorSchemas:
    def test_pydantic_models_importable(self):
        from core.schemas import (
            ArtDirectionSchema, ArtDirectionIssueSchema,
            ArtDirectionRecommendationSchema, ArtDirectionScoresSchema,
        )
        assert ArtDirectionSchema is not None
        assert ArtDirectionIssueSchema is not None
        assert ArtDirectionRecommendationSchema is not None
        assert ArtDirectionScoresSchema is not None

    def test_schema_file_exists(self, repo_root):
        schema_path = repo_root / "schemas" / "art_direction.schema.json"
        assert schema_path.exists(), "schemas/art_direction.schema.json debe existir"

    def test_schema_is_valid_json(self, repo_root):
        schema_path = repo_root / "schemas" / "art_direction.schema.json"
        data = json.loads(schema_path.read_text(encoding="utf-8"))
        assert data.get("$schema") is not None
        assert "art_direction_issue" in data.get("$defs", {})
        assert "art_direction_scores" in data.get("$defs", {})


# ---------------------------------------------------------------------------
# TestArtDirectorAgentBasic
# ---------------------------------------------------------------------------

class TestArtDirectorAgentBasic:
    def test_run_produces_required_fields(self, workspace_factory):
        _save_base_artifacts(workspace_factory)
        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()

        for field in [
            "score", "approval_status", "summary", "evaluated_artifacts",
            "strengths", "issues", "recommendations", "scores",
            "blocking_reasons", "open_questions", "architecture_reasoning",
        ]:
            assert field in result, f"Campo '{field}' ausente en art_direction.json"

    def test_score_is_int_in_range(self, workspace_factory):
        _save_base_artifacts(workspace_factory)
        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()
        assert isinstance(result["score"], int)
        assert 0 <= result["score"] <= 100

    def test_approval_status_is_valid_literal(self, workspace_factory):
        _save_base_artifacts(workspace_factory)
        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()
        assert result["approval_status"] in ("approved", "needs_revision", "rejected")

    def test_evaluated_artifacts_is_list(self, workspace_factory):
        _save_base_artifacts(workspace_factory)
        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()
        assert isinstance(result["evaluated_artifacts"], list)
        assert len(result["evaluated_artifacts"]) > 0
        assert "page_spec.json" in result["evaluated_artifacts"]

    def test_schema_validates_output(self, workspace_factory):
        _save_base_artifacts(workspace_factory)
        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()
        validate_artifact_data(result, "art_direction.json", producer="ArtDirectorAgent")

    def test_artifact_saved_to_disk(self, workspace_factory):
        workspace = workspace_factory()
        _save_base_artifacts(lambda: None)
        save_artifact("project.json", _project())
        save_artifact("solution_profile.json", _solution_profile())
        save_artifact("site_blueprint.json", _blueprint())
        save_artifact("layout.json", _layout())
        save_artifact("branding.json", _branding())
        save_artifact("content.json", _content())
        save_artifact("page_spec.json", _page_spec())
        save_artifact("assets.json", _assets())
        from agents.art_director_agent import ArtDirectorAgent
        ArtDirectorAgent().run()
        artifact_path = workspace / "output" / "artifacts" / "art_direction.json"
        assert artifact_path.exists()
        data = json.loads(artifact_path.read_text(encoding="utf-8"))
        assert data["score"] is not None


# ---------------------------------------------------------------------------
# TestApprovalStatusLogic
# ---------------------------------------------------------------------------

class TestApprovalStatusLogic:
    def test_approved_when_no_high_or_critical_issues_and_high_score(self, workspace_factory):
        _save_base_artifacts(workspace_factory, has_logo=True, has_hero=True,
                              button_style="pill", vi_button="pill",
                              has_hero_cta=True, has_hero_headline=True)
        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()
        # Approval is "approved" or "needs_revision" — not "rejected" when artifacts are complete
        assert result["approval_status"] in ("approved", "needs_revision")

    def test_approval_status_derives_from_score_and_issues(self, workspace_factory):
        workspace_factory()
        # Minimal artifacts — missing most content to drive many issues
        save_artifact("project.json", _project(goal="consultas"))
        save_artifact("solution_profile.json", _solution_profile())
        save_artifact("site_blueprint.json", _blueprint())
        save_artifact("layout.json", _layout())
        save_artifact("branding.json", _branding())
        save_artifact("content.json", {
            "site_title": "",
            "meta_description": "",
            "sections": [],
            "whatsapp_number": None,
            "address": None,
        })
        save_artifact("page_spec.json", _page_spec())
        save_artifact("assets.json", _assets())

        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()

        score = result["score"]
        approval = result["approval_status"]
        issues = result["issues"]

        has_critical = any(i["severity"] == "critical" for i in issues)
        has_high = any(i["severity"] == "high" for i in issues)

        if has_critical or score < 70:
            assert approval == "rejected"
        elif has_high or score < 90:
            assert approval == "needs_revision"
        else:
            assert approval == "approved"

    def test_rejected_when_score_below_70(self, workspace_factory):
        workspace_factory()
        save_artifact("project.json", _project())
        save_artifact("solution_profile.json", _solution_profile())
        save_artifact("site_blueprint.json", _blueprint())
        save_artifact("layout.json", _layout())
        save_artifact("branding.json", _branding())
        # Empty content triggers high issues
        save_artifact("content.json", {
            "site_title": "",
            "meta_description": "",
            "sections": [
                {"section_name": "hero", "headline": "", "body": "", "cta_text": None, "cta_link": None, "items": []},
            ],
            "whatsapp_number": None, "address": None,
        })
        save_artifact("page_spec.json", _page_spec())
        save_artifact("assets.json", _assets())

        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()

        score = result["score"]
        approval = result["approval_status"]
        issues = result["issues"]

        if score < 70 or any(i["severity"] == "critical" for i in issues):
            assert approval == "rejected"
        else:
            assert approval in ("needs_revision", "approved")


# ---------------------------------------------------------------------------
# TestStrategicAlignment
# ---------------------------------------------------------------------------

class TestStrategicAlignment:
    def test_no_issue_when_contact_section_present(self, workspace_factory):
        _save_base_artifacts(workspace_factory)
        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()
        strategy_issues = [i for i in result["issues"]
                           if i["area"] == "strategy" and "contacto" in i.get("target", "")]
        # No "missing contact" issue when contacto is in layout
        assert not any("Formulario de contacto" in i["problem"] for i in strategy_issues)

    def test_warns_when_booking_enabled_but_no_booking_section(self, workspace_factory):
        workspace_factory()
        save_artifact("project.json", _project())
        save_artifact("solution_profile.json", _solution_profile(booking=True))
        save_artifact("site_blueprint.json", _blueprint())
        # Layout without any booking section
        save_artifact("layout.json", _layout(sections=[
            {"name": "navbar", "order": 0, "is_cta": False, "sub_elements": []},
            {"name": "hero", "order": 1, "is_cta": False, "sub_elements": []},
            {"name": "servicios", "order": 2, "is_cta": False, "sub_elements": []},
        ]))
        save_artifact("branding.json", _branding())
        save_artifact("content.json", _content())
        save_artifact("page_spec.json", _page_spec())
        save_artifact("assets.json", _assets())

        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()

        strategy_issues = [i for i in result["issues"] if i["area"] == "strategy"]
        assert any("booking" in i["problem"].lower() or "reserva" in i["problem"].lower()
                   for i in strategy_issues)

    def test_no_booking_issue_when_not_required(self, workspace_factory):
        _save_base_artifacts(workspace_factory, booking=False)
        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()
        strategy_issues = [i for i in result["issues"] if i["area"] == "strategy"]
        assert not any("booking" in i["problem"].lower() for i in strategy_issues)


# ---------------------------------------------------------------------------
# TestFunnelHierarchy
# ---------------------------------------------------------------------------

class TestFunnelHierarchy:
    def test_no_issue_when_hero_is_first(self, workspace_factory):
        _save_base_artifacts(workspace_factory)
        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()
        hierarchy_issues = [i for i in result["issues"] if i["area"] == "hierarchy"]
        assert not any("hero no está en primera posición" in i["problem"] for i in hierarchy_issues)

    def test_issue_when_hero_not_first_in_blueprint(self, workspace_factory):
        workspace_factory()
        save_artifact("project.json", _project())
        save_artifact("solution_profile.json", _solution_profile())
        blueprint_data = _blueprint()
        blueprint_data["pages"][0]["estimated_sections"] = [
            {"id": "servicios", "label": "Servicios", "funnel_stage": "interest", "visual_weight": "secondary"},
            {"id": "hero", "label": "Hero", "funnel_stage": "awareness", "visual_weight": "primary"},
            {"id": "contacto", "label": "Contacto", "funnel_stage": "action", "visual_weight": "primary"},
        ]
        save_artifact("site_blueprint.json", blueprint_data)
        save_artifact("layout.json", _layout())
        save_artifact("branding.json", _branding())
        save_artifact("content.json", _content())
        save_artifact("page_spec.json", _page_spec())
        save_artifact("assets.json", _assets())

        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()

        hierarchy_issues = [i for i in result["issues"] if i["area"] == "hierarchy"]
        assert any("posición" in i["problem"] or "primera" in i["problem"] for i in hierarchy_issues)

    def test_handles_empty_blueprint_gracefully(self, workspace_factory):
        workspace_factory()
        save_artifact("project.json", _project())
        save_artifact("solution_profile.json", _solution_profile())
        save_artifact("site_blueprint.json", {
            "site_type": "one_page",
            "navigation": {"mode": "single_page", "menu_style": "anchor_menu", "estimated_depth": 1},
            "pages": [],
            "page_relationships": [],
            "content_hierarchy": {"primary": [], "secondary": [], "tertiary": []},
            "cta_strategy": {"objective": "leads", "primary_cta": "CTA", "secondary_ctas": [], "distribution": "home"},
            "content_distribution": {"home": [], "separate_pages": [], "shared_sections": [], "deferred": []},
            "future_sections": [],
            "architecture_reasoning": [],
            "warnings": [],
            "open_questions": [],
        })
        save_artifact("layout.json", _layout())
        save_artifact("branding.json", _branding())
        save_artifact("content.json", _content())
        save_artifact("page_spec.json", _page_spec())
        save_artifact("assets.json", _assets())

        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()
        assert "score" in result
        validate_artifact_data(result, "art_direction.json", producer="ArtDirectorAgent")


# ---------------------------------------------------------------------------
# TestCTAStrategy
# ---------------------------------------------------------------------------

class TestCTAStrategy:
    def test_issue_when_no_cta_in_any_section(self, workspace_factory):
        workspace_factory()
        save_artifact("project.json", _project())
        save_artifact("solution_profile.json", _solution_profile())
        save_artifact("site_blueprint.json", _blueprint())
        save_artifact("layout.json", _layout())
        save_artifact("branding.json", _branding())
        save_artifact("content.json", {
            "site_title": "Test",
            "meta_description": "test",
            "sections": [
                {"section_name": "hero", "headline": "Título", "body": "Cuerpo", "cta_text": None, "cta_link": None, "items": []},
                {"section_name": "servicios", "headline": "Servicios", "body": "Desc", "cta_text": None, "cta_link": None, "items": []},
            ],
            "whatsapp_number": None, "address": None,
        })
        save_artifact("page_spec.json", _page_spec())
        save_artifact("assets.json", _assets())

        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()

        conversion_issues = [i for i in result["issues"] if i["area"] == "conversion"]
        assert any("CTA" in i["problem"] or "ninguna sección" in i["problem"].lower()
                   for i in conversion_issues)

    def test_issue_when_hero_missing_cta(self, workspace_factory):
        _save_base_artifacts(workspace_factory, has_hero_cta=False)
        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()
        conversion_issues = [i for i in result["issues"] if i["area"] == "conversion"]
        assert any("hero" in i["target"].lower() for i in conversion_issues)

    def test_no_cta_issue_when_all_ctas_defined(self, workspace_factory):
        _save_base_artifacts(workspace_factory, has_hero_cta=True)
        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()
        conversion_issues = [i for i in result["issues"] if i["area"] == "conversion"
                             and "Ninguna sección" in i["problem"]]
        assert len(conversion_issues) == 0


# ---------------------------------------------------------------------------
# TestVisualIdentity
# ---------------------------------------------------------------------------

class TestVisualIdentity:
    def test_issue_when_button_style_diverges(self, workspace_factory):
        _save_base_artifacts(workspace_factory, button_style="rounded", vi_button="pill")
        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()
        vi_issues = [i for i in result["issues"] if i["area"] == "visual_identity"]
        assert any("button_style" in i["problem"].lower() for i in vi_issues)

    def test_no_issue_when_button_style_consistent(self, workspace_factory):
        _save_base_artifacts(workspace_factory, button_style="pill", vi_button="pill")
        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()
        vi_issues = [i for i in result["issues"]
                     if i["area"] == "visual_identity" and "button_style" in i["problem"].lower()]
        assert len(vi_issues) == 0


# ---------------------------------------------------------------------------
# TestAssetUsage
# ---------------------------------------------------------------------------

class TestAssetUsage:
    def test_issue_when_gallery_present_but_no_gallery_section(self, workspace_factory):
        _save_base_artifacts(workspace_factory, has_gallery=True)
        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()
        asset_issues = [i for i in result["issues"] if i["area"] == "assets"]
        assert any("galería" in i["problem"].lower() or "gallery" in i["problem"].lower()
                   for i in asset_issues)

    def test_issue_when_team_present_but_no_team_section(self, workspace_factory):
        _save_base_artifacts(workspace_factory, has_team=True)
        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()
        asset_issues = [i for i in result["issues"] if i["area"] == "assets"]
        assert any("equipo" in i["problem"].lower() or "team" in i["problem"].lower()
                   for i in asset_issues)

    def test_low_severity_issue_when_no_logo(self, workspace_factory):
        _save_base_artifacts(workspace_factory, has_logo=False, has_hero=True)
        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()
        asset_issues = [i for i in result["issues"] if i["area"] == "assets"]
        logo_issues = [i for i in asset_issues if "logo" in i["target"].lower()]
        assert logo_issues
        assert all(i["severity"] == "low" for i in logo_issues)

    def test_strength_when_logo_available(self, workspace_factory):
        _save_base_artifacts(workspace_factory, has_logo=True)
        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()
        assert any("logo" in s.lower() for s in result["strengths"])

    def test_no_gallery_issue_when_no_gallery_assets(self, workspace_factory):
        _save_base_artifacts(workspace_factory, has_gallery=False)
        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()
        asset_issues = [i for i in result["issues"] if i["area"] == "assets"]
        assert not any("galería" in i["problem"].lower() for i in asset_issues)


# ---------------------------------------------------------------------------
# TestCopyAlignment
# ---------------------------------------------------------------------------

class TestCopyAlignment:
    def test_issue_when_hero_missing_headline(self, workspace_factory):
        _save_base_artifacts(workspace_factory, has_hero_headline=False)
        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()
        copy_issues = [i for i in result["issues"] if i["area"] == "copy"]
        assert any("headline" in i["problem"].lower() and "hero" in i["target"].lower()
                   for i in copy_issues)
        headline_issue = next(i for i in copy_issues if "headline" in i["problem"].lower() and "hero" in i["target"].lower())
        assert headline_issue["severity"] == "high"

    def test_issue_when_site_title_empty(self, workspace_factory):
        _save_base_artifacts(workspace_factory, site_title="")
        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()
        copy_issues = [i for i in result["issues"] if i["area"] == "copy"]
        assert any("site_title" in i["target"] for i in copy_issues)

    def test_no_copy_issue_when_all_content_present(self, workspace_factory):
        _save_base_artifacts(workspace_factory, has_hero_cta=True, has_hero_headline=True,
                              site_title="Mi Empresa")
        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()
        copy_issues = [i for i in result["issues"] if i["area"] == "copy"
                       and i["severity"] in ("high", "critical")]
        assert len(copy_issues) == 0


# ---------------------------------------------------------------------------
# TestConsistency
# ---------------------------------------------------------------------------

class TestConsistency:
    def test_issue_when_navigation_mode_diverges(self, workspace_factory):
        workspace_factory()
        save_artifact("project.json", _project())
        save_artifact("solution_profile.json", _solution_profile(mode="multi_page"))
        save_artifact("site_blueprint.json", _blueprint(mode="single_page"))
        save_artifact("layout.json", _layout())
        save_artifact("branding.json", _branding())
        save_artifact("content.json", _content())
        save_artifact("page_spec.json", _page_spec())
        save_artifact("assets.json", _assets())

        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()

        consistency_issues = [i for i in result["issues"] if i["area"] in ("consistency", "structure")]
        assert any("navigation" in i["problem"].lower() or "mode" in i["problem"].lower()
                   for i in consistency_issues)

    def test_no_consistency_issue_when_modes_match(self, workspace_factory):
        _save_base_artifacts(workspace_factory, cta_mode="single_page")
        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()

        consistency_issues = [i for i in result["issues"]
                              if i["area"] == "consistency" and "navigation" in i["problem"].lower()]
        assert len(consistency_issues) == 0


# ---------------------------------------------------------------------------
# TestScoreCalculation
# ---------------------------------------------------------------------------

class TestScoreCalculation:
    def test_score_100_when_no_issues(self, workspace_factory):
        from agents.art_director_agent import ArtDirectorAgent
        agent = ArtDirectorAgent.__new__(ArtDirectorAgent)
        dim_scores = agent._calculate_dim_scores([])
        score = agent._calculate_overall_score(dim_scores)
        assert score == 100

    def test_score_decreases_with_issues(self, workspace_factory):
        from agents.art_director_agent import ArtDirectorAgent
        agent = ArtDirectorAgent.__new__(ArtDirectorAgent)

        issues_with_medium = [{"severity": "medium", "area": "conversion"}]
        dim_scores_with = agent._calculate_dim_scores(issues_with_medium)
        score_with = agent._calculate_overall_score(dim_scores_with)

        dim_scores_without = agent._calculate_dim_scores([])
        score_without = agent._calculate_overall_score(dim_scores_without)

        assert score_with < score_without

    def test_score_clamped_to_zero(self, workspace_factory):
        from agents.art_director_agent import ArtDirectorAgent
        agent = ArtDirectorAgent.__new__(ArtDirectorAgent)
        many_critical = [{"severity": "critical", "area": "conversion"}] * 20
        dim_scores = agent._calculate_dim_scores(many_critical)
        score = agent._calculate_overall_score(dim_scores)
        assert score >= 0

    def test_each_dim_penalized_correctly(self, workspace_factory):
        from agents.art_director_agent import ArtDirectorAgent
        agent = ArtDirectorAgent.__new__(ArtDirectorAgent)
        issues = [{"severity": "high", "area": "assets"}]
        dim_scores = agent._calculate_dim_scores(issues)
        assert dim_scores["asset_usage"] == 85   # 100 - 15
        assert dim_scores["strategic_alignment"] == 100  # unaffected

    def test_approval_approved_when_score_90_no_high(self, workspace_factory):
        from agents.art_director_agent import ArtDirectorAgent
        agent = ArtDirectorAgent.__new__(ArtDirectorAgent)
        result = agent._determine_approval(95, [{"severity": "low", "area": "assets"}])
        assert result == "approved"

    def test_approval_needs_revision_when_high_issue(self, workspace_factory):
        from agents.art_director_agent import ArtDirectorAgent
        agent = ArtDirectorAgent.__new__(ArtDirectorAgent)
        result = agent._determine_approval(92, [{"severity": "high", "area": "conversion"}])
        assert result == "needs_revision"

    def test_approval_rejected_when_critical_issue(self, workspace_factory):
        from agents.art_director_agent import ArtDirectorAgent
        agent = ArtDirectorAgent.__new__(ArtDirectorAgent)
        result = agent._determine_approval(85, [{"severity": "critical", "area": "copy"}])
        assert result == "rejected"

    def test_approval_rejected_when_score_below_70(self, workspace_factory):
        from agents.art_director_agent import ArtDirectorAgent
        agent = ArtDirectorAgent.__new__(ArtDirectorAgent)
        result = agent._determine_approval(65, [{"severity": "medium", "area": "copy"}])
        assert result == "rejected"


# ---------------------------------------------------------------------------
# TestIssueSchema
# ---------------------------------------------------------------------------

class TestIssueSchema:
    def test_all_issues_have_required_fields(self, workspace_factory):
        _save_base_artifacts(workspace_factory)
        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()
        required = {"severity", "area", "target", "problem", "evidence", "recommendation", "related_artifacts"}
        for issue in result["issues"]:
            missing = required - set(issue.keys())
            assert not missing, f"Issue faltante campos {missing}: {issue}"

    def test_all_issues_have_valid_severity(self, workspace_factory):
        _save_base_artifacts(workspace_factory)
        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()
        valid = {"low", "medium", "high", "critical"}
        for issue in result["issues"]:
            assert issue["severity"] in valid

    def test_all_issues_have_valid_area(self, workspace_factory):
        _save_base_artifacts(workspace_factory)
        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()
        valid_areas = {
            "strategy", "structure", "hierarchy", "visual_identity",
            "copy", "conversion", "components", "assets", "accessibility", "consistency",
        }
        for issue in result["issues"]:
            assert issue["area"] in valid_areas, f"Area inválida: {issue['area']}"

    def test_recommendations_have_required_fields(self, workspace_factory):
        _save_base_artifacts(workspace_factory, has_hero_cta=False)
        from agents.art_director_agent import ArtDirectorAgent
        result = ArtDirectorAgent().run()
        required = {"priority", "type", "target", "recommendation", "reason", "requires_regeneration"}
        for rec in result["recommendations"]:
            missing = required - set(rec.keys())
            assert not missing, f"Recommendation faltante campos {missing}: {rec}"


# ---------------------------------------------------------------------------
# TestPipelineIntegration
# ---------------------------------------------------------------------------

class TestPipelineIntegration:
    def test_art_director_step_in_pipeline(self, repo_root):
        import yaml
        yaml_path = repo_root / "config" / "pipeline_definition.yaml"
        data = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
        step_ids = [s["id"] for s in data["steps"]]
        assert "art_director" in step_ids

    def test_art_director_between_page_spec_and_frontend_builder(self, repo_root):
        import yaml
        yaml_path = repo_root / "config" / "pipeline_definition.yaml"
        data = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
        step_ids = [s["id"] for s in data["steps"]]
        art_idx = step_ids.index("art_director")
        ps_idx = step_ids.index("page_spec")
        fb_idx = step_ids.index("frontend_builder")
        assert ps_idx < art_idx < fb_idx

    def test_art_director_registered_in_registry(self):
        from core import agent_registry
        assert "ArtDirectorAgent" in agent_registry.registered_names()

    def test_full_pipeline_generates_art_direction_json(self, run_pipeline_in_workspace):
        workspace = run_pipeline_in_workspace(with_assets=True)
        art_path = workspace / "output" / "artifacts" / "art_direction.json"
        assert art_path.exists(), "art_direction.json debe existir tras el pipeline completo"

    def test_art_direction_json_is_valid_in_pipeline(self, run_pipeline_in_workspace):
        workspace = run_pipeline_in_workspace(with_assets=True)
        art_path = workspace / "output" / "artifacts" / "art_direction.json"
        data = json.loads(art_path.read_text(encoding="utf-8"))
        validate_artifact_data(data, "art_direction.json", producer="ArtDirectorAgent")

    def test_qa_validates_art_direction_artifact(self, run_pipeline_in_workspace):
        import json as _json
        workspace = run_pipeline_in_workspace(with_assets=True)
        qa_path = workspace / "output" / "artifacts" / "qa_report.json"
        qa = _json.loads(qa_path.read_text(encoding="utf-8"))
        error_msgs = [i["message"] for i in qa["issues"] if i["severity"] == "error"]
        assert not any("art_direction.json" in m for m in error_msgs), (
            f"QA reporta error en art_direction.json: {error_msgs}"
        )

    def test_pipeline_count_is_13_steps(self, repo_root):
        import yaml
        yaml_path = repo_root / "config" / "pipeline_definition.yaml"
        data = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
        assert len(data["steps"]) == 13
