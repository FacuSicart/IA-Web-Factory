"""
Tests for core/visual_identity_resolver.py — Visual Identity Engine.

Covers:
- Priority hierarchy: client_explicit > existing_brand > industry_recommendation > system_default
- Confidence and source correctness per level
- Explicit keyword detection from desired_style
- Existing brand detection from brand_style
- System default fallback for unknown industries
- All 15 properties always present in output
- Rules loading from file
"""
import json
import pytest
from core.visual_identity_resolver import VisualIdentityResolver, ALL_PROPERTIES


# ── Test fixtures ─────────────────────────────────────────────────────────────

MINIMAL_RULES = {
    "fitness": {
        "mood": "energetic",
        "palette": "dark_vibrant",
        "spacing": "compact",
        "corner_radius": "pill",
        "shadow_style": "dramatic",
        "button_style": "pill",
        "card_style": "elevated",
        "hero_style": "fullscreen",
        "icon_style": "bold",
        "typography_style": "strong",
        "animation_level": "high",
        "imagery_style": "action",
        "section_density": "dense",
        "cta_style": "prominent",
        "background_style": "dark",
    },
    "lawyer": {
        "mood": "formal",
        "corner_radius": "sharp",
        "animation_level": "low",
        "shadow_style": "minimal",
        "spacing": "airy",
        "palette": "navy_gold",
        "button_style": "outlined",
        "card_style": "flat",
        "hero_style": "editorial",
        "icon_style": "monochrome",
        "typography_style": "elegant",
        "imagery_style": "professional",
        "section_density": "comfortable",
        "cta_style": "discrete",
        "background_style": "clean",
    },
    "default": {
        "mood": "professional",
        "palette": "neutral",
        "spacing": "comfortable",
        "corner_radius": "rounded",
        "shadow_style": "subtle",
        "button_style": "rounded",
        "card_style": "clean",
        "hero_style": "professional",
        "icon_style": "clean",
        "typography_style": "modern",
        "animation_level": "medium",
        "imagery_style": "professional",
        "section_density": "comfortable",
        "cta_style": "prominent",
        "background_style": "white",
    },
}


# ── All 15 properties always present ─────────────────────────────────────────

class TestOutputStructure:
    def test_resolve_returns_all_15_properties(self):
        resolver = VisualIdentityResolver(rules=MINIMAL_RULES)
        result = resolver.resolve("", "fitness")
        assert all(prop in result for prop in ALL_PROPERTIES)

    def test_each_property_has_value_source_confidence(self):
        resolver = VisualIdentityResolver(rules=MINIMAL_RULES)
        result = resolver.resolve("", "fitness")
        for prop in ALL_PROPERTIES:
            assert "value" in result[prop], f"{prop} missing 'value'"
            assert "source" in result[prop], f"{prop} missing 'source'"
            assert "confidence" in result[prop], f"{prop} missing 'confidence'"

    def test_confidence_is_float(self):
        resolver = VisualIdentityResolver(rules=MINIMAL_RULES)
        result = resolver.resolve("", "fitness")
        for prop in ALL_PROPERTIES:
            assert isinstance(result[prop]["confidence"], float), prop

    def test_value_is_non_empty_string(self):
        resolver = VisualIdentityResolver(rules=MINIMAL_RULES)
        result = resolver.resolve("", "fitness")
        for prop in ALL_PROPERTIES:
            assert isinstance(result[prop]["value"], str), prop
            assert result[prop]["value"], f"{prop} value is empty"


# ── Priority hierarchy ────────────────────────────────────────────────────────

class TestPriorityHierarchy:
    def test_client_explicit_beats_industry_recommendation(self):
        resolver = VisualIdentityResolver(rules=MINIMAL_RULES)
        # fitness rules say corner_radius="pill", explicit override says "sharp"
        result = resolver.resolve("diseño cuadrado sin redondeo", "fitness")
        assert result["corner_radius"]["value"] == "sharp"

    def test_client_explicit_source(self):
        resolver = VisualIdentityResolver(rules=MINIMAL_RULES)
        result = resolver.resolve("diseño cuadrado sin redondeo", "fitness")
        assert result["corner_radius"]["source"] == "client_explicit"

    def test_client_explicit_confidence_is_1(self):
        resolver = VisualIdentityResolver(rules=MINIMAL_RULES)
        result = resolver.resolve("diseño cuadrado sin redondeo", "fitness")
        assert result["corner_radius"]["confidence"] == 1.0

    def test_industry_recommendation_used_when_no_explicit(self):
        resolver = VisualIdentityResolver(rules=MINIMAL_RULES)
        result = resolver.resolve("", "fitness")
        assert result["corner_radius"]["value"] == "pill"
        assert result["corner_radius"]["source"] == "industry_recommendation"

    def test_industry_recommendation_confidence_is_0_75(self):
        resolver = VisualIdentityResolver(rules=MINIMAL_RULES)
        result = resolver.resolve("", "fitness")
        assert result["corner_radius"]["confidence"] == 0.75

    def test_system_default_when_unknown_industry_and_no_default_rules(self):
        # Use empty rules (no "default" key) so system_default is the true fallback
        resolver = VisualIdentityResolver(rules={})
        result = resolver.resolve("", "alien_industry_xyz")
        assert result["corner_radius"]["value"] == "rounded"
        assert result["corner_radius"]["source"] == "system_default"

    def test_system_default_confidence_is_0_5(self):
        resolver = VisualIdentityResolver(rules={})
        result = resolver.resolve("", "alien_industry_xyz")
        assert result["corner_radius"]["confidence"] == 0.5

    def test_system_default_when_empty_industry_and_no_rules(self):
        resolver = VisualIdentityResolver(rules={})
        result = resolver.resolve("", "")
        for prop in ALL_PROPERTIES:
            assert result[prop]["source"] == "system_default", prop


# ── Explicit keyword detection ────────────────────────────────────────────────

class TestExplicitDetection:
    def test_cuadrado_maps_corner_radius_sharp(self):
        resolver = VisualIdentityResolver(rules=MINIMAL_RULES)
        result = resolver.resolve("estilo cuadrado y recto", "fitness")
        assert result["corner_radius"]["value"] == "sharp"
        assert result["corner_radius"]["source"] == "client_explicit"

    def test_anguloso_maps_corner_radius_sharp(self):
        resolver = VisualIdentityResolver(rules=MINIMAL_RULES)
        result = resolver.resolve("bordes angulados", "fitness")
        assert result["corner_radius"]["value"] == "sharp"

    def test_pill_maps_corner_radius_pill(self):
        resolver = VisualIdentityResolver(rules=MINIMAL_RULES)
        result = resolver.resolve("botones pill y ovalados", "lawyer")
        assert result["corner_radius"]["value"] == "pill"

    def test_estatico_maps_animation_none(self):
        resolver = VisualIdentityResolver(rules=MINIMAL_RULES)
        result = resolver.resolve("sitio estático sin movimiento", "fitness")
        assert result["animation_level"]["value"] == "none"
        assert result["animation_level"]["source"] == "client_explicit"

    def test_oscuro_maps_background_dark(self):
        resolver = VisualIdentityResolver(rules=MINIMAL_RULES)
        result = resolver.resolve("tema oscuro con fondo oscuro", "default")
        assert result["background_style"]["value"] == "dark"
        assert result["background_style"]["source"] == "client_explicit"

    def test_energetico_maps_mood_energetic(self):
        resolver = VisualIdentityResolver(rules=MINIMAL_RULES)
        result = resolver.resolve("estilo energético y vibrante", "default")
        assert result["mood"]["value"] == "energetic"
        assert result["mood"]["source"] == "client_explicit"

    def test_formal_maps_mood_formal(self):
        resolver = VisualIdentityResolver(rules=MINIMAL_RULES)
        result = resolver.resolve("estilo serio y sobrio", "fitness")
        assert result["mood"]["value"] == "formal"
        assert result["mood"]["source"] == "client_explicit"

    def test_empty_text_no_explicit_detections(self):
        resolver = VisualIdentityResolver(rules=MINIMAL_RULES)
        result = resolver.resolve("", "fitness")
        for prop in ALL_PROPERTIES:
            assert result[prop]["source"] != "client_explicit", prop


# ── Existing brand (brand_style) priority ─────────────────────────────────────

class TestBrandStylePriority:
    def test_brand_style_used_as_existing_brand(self):
        resolver = VisualIdentityResolver(rules=MINIMAL_RULES)
        # brand_style contains "cuadrado" → corner_radius=sharp at existing_brand level
        # fitness rules say corner_radius=pill, but existing_brand (0.9) > industry (0.75)
        result = resolver.resolve("", "fitness", brand_style="estilo cuadrado angulado")
        assert result["corner_radius"]["value"] == "sharp"
        assert result["corner_radius"]["source"] == "existing_brand"

    def test_brand_style_confidence_is_0_9(self):
        resolver = VisualIdentityResolver(rules=MINIMAL_RULES)
        result = resolver.resolve("", "fitness", brand_style="bordes cuadrados")
        assert result["corner_radius"]["confidence"] == 0.9

    def test_explicit_beats_brand_style(self):
        resolver = VisualIdentityResolver(rules=MINIMAL_RULES)
        # desired_style says "redondeado" (explicit), brand_style says "cuadrado" (existing_brand)
        result = resolver.resolve("esquinas redondeadas y curvas", "fitness", brand_style="cuadrado")
        assert result["corner_radius"]["value"] == "rounded"
        assert result["corner_radius"]["source"] == "client_explicit"
        assert result["corner_radius"]["confidence"] == 1.0

    def test_brand_style_falls_through_to_industry_for_undetected_props(self):
        resolver = VisualIdentityResolver(rules=MINIMAL_RULES)
        # brand_style only affects corner_radius, so spacing comes from industry
        result = resolver.resolve("", "fitness", brand_style="cuadrado")
        assert result["spacing"]["source"] == "industry_recommendation"


# ── Rules loading from file ───────────────────────────────────────────────────

class TestRulesFile:
    def test_resolver_loads_rules_from_config_file(self, tmp_path, monkeypatch):
        rules_file = tmp_path / "visual_identity_rules.json"
        rules_file.write_text(json.dumps({
            "custom_industry": {"mood": "calm", "corner_radius": "sharp"},
            "default": {"mood": "neutral", "corner_radius": "rounded"},
        }), encoding="utf-8")
        import core.visual_identity_resolver as m
        monkeypatch.setattr(m, "RULES_PATH", rules_file)
        resolver = VisualIdentityResolver()
        result = resolver.resolve("", "custom_industry")
        assert result["mood"]["value"] == "calm"
        assert result["mood"]["source"] == "industry_recommendation"

    def test_resolver_falls_back_to_empty_when_file_missing(self, tmp_path, monkeypatch):
        import core.visual_identity_resolver as m
        monkeypatch.setattr(m, "RULES_PATH", tmp_path / "nonexistent.json")
        resolver = VisualIdentityResolver()
        result = resolver.resolve("", "fitness")
        # No rules file and no explicit → system defaults
        assert result["mood"]["source"] == "system_default"


# ── Real rules file sanity check ─────────────────────────────────────────────

class TestRealRulesFile:
    def test_real_rules_file_loads_fitness_mood(self):
        resolver = VisualIdentityResolver()
        result = resolver.resolve("", "fitness")
        assert result["mood"]["value"] == "energetic"
        assert result["mood"]["source"] == "industry_recommendation"

    def test_real_rules_file_loads_lawyer_corner_radius(self):
        resolver = VisualIdentityResolver()
        result = resolver.resolve("", "lawyer")
        assert result["corner_radius"]["value"] == "sharp"

    def test_real_rules_file_loads_startup_animation(self):
        resolver = VisualIdentityResolver()
        result = resolver.resolve("", "startup")
        assert result["animation_level"]["value"] == "high"

    def test_real_rules_file_all_industries_have_15_properties(self):
        resolver = VisualIdentityResolver()
        for industry in ["fitness", "restaurant", "lawyer", "medical", "startup", "corporate"]:
            result = resolver.resolve("", industry)
            missing = [p for p in ALL_PROPERTIES if p not in result]
            assert not missing, f"{industry} missing props: {missing}"
