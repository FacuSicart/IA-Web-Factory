"""
Tests for agents/solution_architect_agent.py — Solution Architect Agent (Phase 4).

Covers:
- Schema files exist (solution_profile.schema.json, platform_capabilities.json)
- Pydantic model validation
- Platform/builder detection from client text
- Solution type inference
- Page strategy inference
- Required capabilities inference
- Technical recommendation
- Delivery recommendation and support_level
- decision_source
- architecture_reasoning and warnings
- Full agent run
- All 6 industry mocks validate against schema
"""
import json
import pytest
from pathlib import Path
from core.file_manager import save_artifact

# ── Shared project fixture helpers ─────────────────────────────────────────────

def _project(
    *,
    industry="fitness",
    site_type="one_page",
    desired_style="",
    main_goal="Captar clientes",
    features=None,
    missing_info=None,
):
    return {
        "business_name": "Test Business",
        "industry": industry,
        "location": "Buenos Aires",
        "site_type": site_type,
        "main_goal": main_goal,
        "desired_style": desired_style,
        "requested_sections": ["hero", "contacto"],
        "requested_features": features or [],
        "available_assets": {"logo": False, "texts": False, "images": False},
        "missing_info": missing_info or [],
        "contact": {},
    }


def _business_profile(*, whatsapp="", address=""):
    return {
        "company": {"name": "Test", "industry": "fitness", "location": "BA", "target_audience": "", "tone": "", "values": []},
        "branding": {"style": "", "preferred_colors": [], "logo_available": False},
        "contact": {
            "phone": "", "whatsapp": whatsapp, "email": "",
            "instagram": "", "facebook": "", "linkedin": "",
            "address": address, "google_maps": "", "website": "",
        },
        "assets": {"logo": False, "favicon": False, "images": []},
    }


def _assets():
    return {"logo": "", "favicon": "", "hero": "", "gallery": [], "team": [], "other": [], "all": []}


def _setup(workspace_factory, *, project=None, business_profile=None):
    workspace_factory()
    save_artifact("project.json", project or _project())
    save_artifact("business_profile.json", business_profile or _business_profile())
    save_artifact("assets.json", _assets())


# ── Schema and config files ────────────────────────────────────────────────────

class TestSchemaFiles:
    def test_solution_profile_schema_file_exists(self):
        assert Path("schemas/solution_profile.schema.json").exists()

    def test_platform_capabilities_file_exists(self):
        assert Path("config/platform_capabilities.json").exists()

    def test_platform_capabilities_has_html_onepage(self):
        caps = json.loads(Path("config/platform_capabilities.json").read_text(encoding="utf-8"))
        assert caps["builders"]["html_onepage"]["available"] is True
        assert caps["builders"]["html_onepage"]["support_level"] == "native"

    def test_platform_capabilities_unsupported_builders(self):
        caps = json.loads(Path("config/platform_capabilities.json").read_text(encoding="utf-8"))
        for builder in ("wordpress", "woocommerce", "shopify", "nextjs"):
            assert caps["builders"][builder]["available"] is False


# ── Pydantic schema validation ─────────────────────────────────────────────────

class TestSolutionProfileSchema:
    def _valid(self):
        return {
            "solution_type": "one_page",
            "requested_solution_type": None,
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
            "page_strategy": {"mode": "single_page", "estimated_pages": 1},
            "required_capabilities": {
                "cms": False, "authentication": False, "roles": False,
                "payments": False, "inventory": False, "products": False,
                "orders": False, "booking": False, "blog": False,
                "contact_form": True, "whatsapp": False, "maps": False, "analytics": False,
            },
            "architecture_reasoning": ["Test reasoning."],
            "warnings": [],
            "open_questions": [],
            "future_builders": [],
        }

    def test_valid_data_passes(self):
        from core.schemas import SolutionProfileSchema
        obj = SolutionProfileSchema(**self._valid())
        assert obj.solution_type == "one_page"

    def test_invalid_solution_type_rejected(self):
        from pydantic import ValidationError
        from core.schemas import SolutionProfileSchema
        data = {**self._valid(), "solution_type": "wordpress_site"}
        with pytest.raises(ValidationError):
            SolutionProfileSchema(**data)

    def test_invalid_support_level_rejected(self):
        from pydantic import ValidationError
        from core.schemas import SolutionProfileSchema
        data = {**self._valid(), "support_level": "experimental"}
        with pytest.raises(ValidationError):
            SolutionProfileSchema(**data)

    def test_invalid_decision_source_rejected(self):
        from pydantic import ValidationError
        from core.schemas import SolutionProfileSchema
        data = {**self._valid(), "decision_source": "unknown"}
        with pytest.raises(ValidationError):
            SolutionProfileSchema(**data)


# ── Platform detection ─────────────────────────────────────────────────────────

class TestDetectRequestedPlatform:
    def _agent(self):
        from agents.solution_architect_agent import SolutionArchitectAgent
        return SolutionArchitectAgent()

    def test_detects_woocommerce(self):
        platform, builder = self._agent()._detect_requested_platform("quiero woocommerce")
        assert platform == "wordpress"
        assert builder == "woocommerce"

    def test_detects_wordpress(self):
        platform, builder = self._agent()._detect_requested_platform("sitio en wordpress")
        assert platform == "wordpress"
        assert builder == "wordpress"

    def test_detects_shopify(self):
        platform, builder = self._agent()._detect_requested_platform("usar shopify para la tienda")
        assert platform == "shopify"
        assert builder == "shopify"

    def test_detects_nextjs(self):
        platform, builder = self._agent()._detect_requested_platform("quiero next.js")
        assert platform == "nodejs"
        assert builder == "nextjs"

    def test_no_platform_returns_none(self):
        platform, builder = self._agent()._detect_requested_platform("sitio moderno para gimnasio")
        assert platform is None
        assert builder is None

    def test_woocommerce_takes_priority_over_wordpress(self):
        # woocommerce is checked before wordpress
        platform, builder = self._agent()._detect_requested_platform("tienda woocommerce en wordpress")
        assert builder == "woocommerce"


# ── Solution type inference ────────────────────────────────────────────────────

class TestInferSolutionType:
    def _agent(self):
        from agents.solution_architect_agent import SolutionArchitectAgent
        return SolutionArchitectAgent()

    def test_ecommerce_from_text(self):
        result = self._agent()._infer_solution_type("one_page", "quiero una tienda online con carrito", None, "retail")
        assert result == "ecommerce"

    def test_ecommerce_from_requested_builder(self):
        result = self._agent()._infer_solution_type("one_page", "", "woocommerce", "retail")
        assert result == "ecommerce"

    def test_booking_from_text(self):
        result = self._agent()._infer_solution_type("one_page", "los clientes pueden sacar turnos online", None, "medical")
        assert result == "booking"

    def test_one_page_default(self):
        result = self._agent()._infer_solution_type("one_page", "sitio moderno para mi gimnasio", None, "fitness")
        assert result == "one_page"

    def test_institutional_site_from_industry(self):
        result = self._agent()._infer_solution_type("", "", None, "lawyer")
        assert result == "institutional_site"

    def test_institutional_site_from_corporate(self):
        result = self._agent()._infer_solution_type("", "", None, "corporate")
        assert result == "institutional_site"

    def test_membership_from_text(self):
        result = self._agent()._infer_solution_type("one_page", "los usuarios pueden hacer login y gestionar su membresía", None, "fitness")
        assert result == "membership"

    def test_blog_from_text(self):
        result = self._agent()._infer_solution_type("one_page", "quiero publicar artículos y noticias", None, "corporate")
        assert result == "blog"


# ── Page strategy ──────────────────────────────────────────────────────────────

class TestPageStrategy:
    def _agent(self):
        from agents.solution_architect_agent import SolutionArchitectAgent
        return SolutionArchitectAgent()

    def test_single_page_for_one_page(self):
        result = self._agent()._infer_page_strategy("one_page")
        assert result["mode"] == "single_page"
        assert result["estimated_pages"] == 1

    def test_multi_page_for_ecommerce(self):
        result = self._agent()._infer_page_strategy("ecommerce")
        assert result["mode"] == "multi_page"
        assert result["estimated_pages"] > 1

    def test_multi_page_for_institutional(self):
        result = self._agent()._infer_page_strategy("institutional_site")
        assert result["mode"] == "multi_page"

    def test_single_page_for_portfolio(self):
        result = self._agent()._infer_page_strategy("portfolio")
        assert result["mode"] == "single_page"


# ── Required capabilities ──────────────────────────────────────────────────────

class TestRequiredCapabilities:
    def _agent(self):
        from agents.solution_architect_agent import SolutionArchitectAgent
        return SolutionArchitectAgent()

    def test_ecommerce_sets_products_payments_inventory(self):
        caps = self._agent()._infer_capabilities({}, "", "ecommerce")
        assert caps["products"] is True
        assert caps["payments"] is True
        assert caps["inventory"] is True
        assert caps["orders"] is True

    def test_booking_capability_inferred_from_text(self):
        caps = self._agent()._infer_capabilities({}, "los clientes pueden sacar turnos", "one_page")
        assert caps["booking"] is True

    def test_whatsapp_from_contact(self):
        profile = {"contact": {"whatsapp": "+5491155555555", "address": ""}}
        caps = self._agent()._infer_capabilities(profile, "", "one_page")
        assert caps["whatsapp"] is True

    def test_maps_from_address(self):
        profile = {"contact": {"address": "Av. Corrientes 1234", "whatsapp": ""}}
        caps = self._agent()._infer_capabilities(profile, "", "one_page")
        assert caps["maps"] is True

    def test_contact_form_always_true(self):
        caps = self._agent()._infer_capabilities({}, "", "one_page")
        assert caps["contact_form"] is True

    def test_analytics_from_text(self):
        caps = self._agent()._infer_capabilities({}, "quiero analytics y métricas de visitas", "one_page")
        assert caps["analytics"] is True


# ── Technical recommendation ───────────────────────────────────────────────────

class TestTechnicalRecommendation:
    def _agent(self):
        from agents.solution_architect_agent import SolutionArchitectAgent
        return SolutionArchitectAgent()

    def test_html_onepage_for_simple_site(self):
        caps = {"cms": False, "authentication": False, "payments": False}
        rec = self._agent()._recommend_technical("one_page", caps, None)
        assert rec["builder"] == "html_onepage"
        assert rec["platform"] == "html"

    def test_woocommerce_for_ecommerce(self):
        caps = {"cms": True, "authentication": False, "payments": True}
        rec = self._agent()._recommend_technical("ecommerce", caps, None)
        assert rec["builder"] == "woocommerce"
        assert rec["platform"] == "wordpress"

    def test_wordpress_for_institutional_with_cms(self):
        caps = {"cms": True, "authentication": False, "payments": False}
        rec = self._agent()._recommend_technical("institutional_site", caps, None)
        assert rec["builder"] == "wordpress"

    def test_nextjs_for_auth_solution(self):
        caps = {"cms": False, "authentication": True, "payments": False}
        rec = self._agent()._recommend_technical("membership", caps, None)
        assert rec["builder"] == "nextjs"

    def test_client_builder_respected(self):
        rec = self._agent()._recommend_technical("one_page", {}, "woocommerce")
        assert rec["builder"] == "woocommerce"
        assert rec["platform"] == "wordpress"
        assert "explícitamente" in rec["reason"]


# ── Delivery recommendation ────────────────────────────────────────────────────

class TestDeliveryRecommendation:
    def _agent(self):
        from agents.solution_architect_agent import SolutionArchitectAgent
        return SolutionArchitectAgent()

    def _caps(self):
        return {"builders": {"html_onepage": {"available": True, "support_level": "native"}, "wordpress": {"available": False, "support_level": "unsupported"}}}

    def test_native_delivery_for_html_onepage(self):
        delivery, support_level, supported_now, can_preview = self._agent()._recommend_delivery("html_onepage", self._caps())
        assert delivery["builder"] == "html_onepage"
        assert support_level == "native"
        assert supported_now is True
        assert can_preview is True

    def test_fallback_for_unsupported_builder(self):
        delivery, support_level, supported_now, can_preview = self._agent()._recommend_delivery("wordpress", self._caps())
        assert delivery["builder"] == "html_onepage"
        assert support_level == "preview"
        assert supported_now is False
        assert can_preview is True

    def test_woocommerce_falls_back_to_html(self):
        delivery, support_level, supported_now, _ = self._agent()._recommend_delivery("woocommerce", self._caps())
        assert delivery["builder"] == "html_onepage"
        assert supported_now is False


# ── Decision source ────────────────────────────────────────────────────────────

class TestDecisionSource:
    def _agent(self):
        from agents.solution_architect_agent import SolutionArchitectAgent
        return SolutionArchitectAgent()

    def test_system_recommendation_when_no_request(self):
        source = self._agent()._determine_decision_source(None, "html_onepage")
        assert source == "system_recommendation"

    def test_client_explicit_when_requested_matches_tech(self):
        source = self._agent()._determine_decision_source("woocommerce", "woocommerce")
        assert source == "client_explicit"

    def test_hybrid_when_requested_differs_from_tech(self):
        source = self._agent()._determine_decision_source("shopify", "woocommerce")
        assert source == "hybrid"


# ── Full agent integration ─────────────────────────────────────────────────────

class TestSolutionArchitectAgentFull:
    def test_generates_solution_profile_json(self, workspace_factory):
        _setup(workspace_factory)
        from agents.solution_architect_agent import SolutionArchitectAgent
        result = SolutionArchitectAgent().run()
        assert isinstance(result, dict)
        assert result["solution_type"] == "one_page"

    def test_output_has_all_required_keys(self, workspace_factory):
        _setup(workspace_factory)
        from agents.solution_architect_agent import SolutionArchitectAgent
        result = SolutionArchitectAgent().run()
        for key in (
            "solution_type", "technical_recommendation", "delivery_recommendation",
            "support_level", "supported_now", "can_generate_preview",
            "complexity", "page_strategy", "required_capabilities",
            "architecture_reasoning", "warnings", "open_questions", "future_builders",
        ):
            assert key in result, f"Missing key: {key}"

    def test_architecture_reasoning_not_empty(self, workspace_factory):
        _setup(workspace_factory)
        from agents.solution_architect_agent import SolutionArchitectAgent
        result = SolutionArchitectAgent().run()
        assert len(result["architecture_reasoning"]) > 0

    def test_ecommerce_brief_produces_ecommerce_solution(self, workspace_factory):
        proj = _project(desired_style="quiero una tienda online con carrito de compras", features=["carrito", "pagos"])
        _setup(workspace_factory, project=proj)
        from agents.solution_architect_agent import SolutionArchitectAgent
        result = SolutionArchitectAgent().run()
        assert result["solution_type"] == "ecommerce"
        assert result["required_capabilities"]["products"] is True
        assert result["required_capabilities"]["payments"] is True

    def test_ecommerce_generates_warnings_unsupported(self, workspace_factory):
        proj = _project(desired_style="quiero woocommerce para la tienda")
        _setup(workspace_factory, project=proj)
        from agents.solution_architect_agent import SolutionArchitectAgent
        result = SolutionArchitectAgent().run()
        assert result["supported_now"] is False
        assert len(result["warnings"]) > 0

    def test_client_wordpress_request_sets_decision_source_client_explicit(self, workspace_factory):
        proj = _project(desired_style="quiero wordpress para el sitio")
        _setup(workspace_factory, project=proj)
        from agents.solution_architect_agent import SolutionArchitectAgent
        result = SolutionArchitectAgent().run()
        assert result["requested_builder"] == "wordpress"
        assert result["decision_source"] == "client_explicit"

    def test_open_questions_include_missing_brief_info(self, workspace_factory):
        proj = _project(missing_info=["número de WhatsApp", "precios de planes"])
        _setup(workspace_factory, project=proj)
        from agents.solution_architect_agent import SolutionArchitectAgent
        result = SolutionArchitectAgent().run()
        assert any("número de WhatsApp" in q for q in result["open_questions"])

    def test_lawyer_industry_infers_institutional_site(self, workspace_factory):
        proj = _project(industry="lawyer")
        _setup(workspace_factory, project=proj)
        from agents.solution_architect_agent import SolutionArchitectAgent
        result = SolutionArchitectAgent().run()
        assert result["solution_type"] == "institutional_site"
        assert result["page_strategy"]["mode"] == "multi_page"

    def test_whatsapp_in_contact_sets_capability(self, workspace_factory):
        workspace_factory()
        save_artifact("project.json", _project())
        save_artifact("business_profile.json", _business_profile(whatsapp="+5491155555555"))
        save_artifact("assets.json", _assets())
        from agents.solution_architect_agent import SolutionArchitectAgent
        result = SolutionArchitectAgent().run()
        assert result["required_capabilities"]["whatsapp"] is True

    def test_fallback_capabilities_loaded_when_file_missing(self, workspace_factory, tmp_path, monkeypatch):
        _setup(workspace_factory)
        import agents.solution_architect_agent as mod
        monkeypatch.setattr(mod, "_CAPABILITIES_PATH", tmp_path / "nonexistent.json")
        from agents.solution_architect_agent import SolutionArchitectAgent
        result = SolutionArchitectAgent().run()
        assert result["supported_now"] is True  # html_onepage always available


# ── Mock validation ────────────────────────────────────────────────────────────

class TestMocksValid:
    def test_all_industry_mocks_valid(self):
        from core.schemas import SolutionProfileSchema
        industries = ["fitness", "restaurant", "lawyer", "medical", "startup", "corporate"]
        for industry in industries:
            path = Path(f"mocks/{industry}/solution_profile.json")
            assert path.exists(), f"Missing mock: {path}"
            data = json.loads(path.read_text(encoding="utf-8"))
            obj = SolutionProfileSchema(**data)
            assert obj.solution_type in (
                "one_page", "multi_page", "ecommerce", "booking", "membership",
                "institutional_site", "portfolio", "blog", "dashboard", "api", "unknown"
            ), f"Invalid solution_type in {industry} mock"


class TestPhase401Hardening:
    def _agent(self):
        from agents.solution_architect_agent import SolutionArchitectAgent
        return SolutionArchitectAgent()

    def test_requested_solution_type_and_builder_are_separate(self, workspace_factory):
        workspace_factory()
        save_artifact("project.json", _project(desired_style="Quiero un ecommerce con WooCommerce"))
        save_artifact("business_profile.json", _business_profile())
        save_artifact("assets.json", _assets())

        result = self._agent().run()

        assert result["requested_solution_type"] == "ecommerce"
        assert result["requested_builder"] == "woocommerce"
        assert result["requested_platform"] == "wordpress"

    def test_requested_solution_type_never_contains_builder_name(self):
        requested = self._agent()._detect_requested_solution_type(
            "one_page", "quiero woocommerce", "woocommerce"
        )
        assert requested == "ecommerce"
        assert requested != "woocommerce"

    def test_assets_products_modify_solution_profile(self, workspace_factory):
        workspace_factory()
        save_artifact("project.json", _project())
        save_artifact("business_profile.json", _business_profile())
        save_artifact("assets.json", {
            "logo": "",
            "favicon": "",
            "hero": "",
            "gallery": [],
            "team": [],
            "other": ["assets/products/product-1.jpg"],
            "all": ["assets/products/product-1.jpg"],
        })

        result = self._agent().run()

        assert result["solution_type"] == "ecommerce"
        assert result["required_capabilities"]["products"] is True
        assert "woocommerce" in result["future_builders"]

    def test_assets_gallery_team_and_existing_brand_enrich_profile(self, workspace_factory):
        workspace_factory()
        save_artifact("project.json", _project())
        save_artifact("business_profile.json", _business_profile())
        save_artifact("assets.json", {
            "logo": "assets/logo.png",
            "favicon": "assets/favicon.ico",
            "hero": "",
            "gallery": ["assets/gallery/local.jpg"],
            "team": ["assets/team/persona.jpg"],
            "other": [],
            "all": [
                "assets/logo.png",
                "assets/favicon.ico",
                "assets/gallery/local.jpg",
                "assets/team/persona.jpg",
            ],
        })

        result = self._agent().run()
        reasoning = " ".join(result["architecture_reasoning"]).lower()
        questions = " ".join(result["open_questions"]).lower()

        assert "marca existente" in reasoning
        assert "galeria" in reasoning
        assert "team" in reasoning
        assert "galeria" in questions
        assert "equipo" in questions

    def test_maps_detects_spanish_and_english_location_intent(self):
        for text in ("donde estamos", "google maps", "find us", "address"):
            caps = self._agent()._infer_capabilities({}, text, "one_page")
            assert caps["maps"] is True

    def test_whatsapp_keyword_without_real_contact_is_not_explicit_capability(self, workspace_factory):
        workspace_factory()
        save_artifact("project.json", _project(features=["whatsapp", "boton_whatsapp"]))
        save_artifact("business_profile.json", _business_profile(whatsapp=""))
        save_artifact("assets.json", _assets())

        result = self._agent().run()

        assert result["required_capabilities"]["whatsapp"] is False
