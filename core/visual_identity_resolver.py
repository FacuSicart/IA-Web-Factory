"""
core/visual_identity_resolver.py — Visual Identity Engine.

Resolves the 15 visual identity properties for a site by combining
four information sources in strict priority order:

  1. client_explicit  (confidence 1.0) — detected from desired_style / brief
  2. existing_brand   (confidence 0.9) — detected from business_profile.branding.style
  3. industry_recommendation (confidence 0.75) — from config/visual_identity_rules.json
  4. system_default   (confidence 0.5) — always available as last fallback

The resolved object is stored in branding.json as the ``visual_identity`` block.
Each property carries ``value``, ``source``, and ``confidence`` so downstream
consumers know how confident the decision is and where it came from.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

RULES_PATH = Path("config/visual_identity_rules.json")

ALL_PROPERTIES = [
    "mood",
    "palette",
    "spacing",
    "corner_radius",
    "shadow_style",
    "button_style",
    "card_style",
    "hero_style",
    "icon_style",
    "typography_style",
    "animation_level",
    "imagery_style",
    "section_density",
    "cta_style",
    "background_style",
]

SYSTEM_DEFAULTS: dict[str, str] = {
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
}

# Each entry: (list_of_trigger_substrings, mapped_value)
# Substrings are matched case-insensitively against the input text.
EXPLICIT_SIGNALS: dict[str, list[tuple[list[str], str]]] = {
    "corner_radius": [
        (["cuadrad", "square", "angul", "recto", "sin redondeo", "bordes rectos"], "sharp"),
        (["pill", "oval", "capsul"], "pill"),
        (["redondeado", "rounded", "curva", "curvas"], "rounded"),
        (["suave", "soft"], "soft"),
    ],
    "shadow_style": [
        (["sin sombra", "no shadow", "flat ", "plano", "sin relieve"], "minimal"),
        (["dramát", "dramatic"], "dramatic"),
        (["elevado", "elevated", "flotante"], "elevated"),
    ],
    "animation_level": [
        (["sin animac", "no animac", "estátic", "static", "sin movimiento"], "none"),
        (["muy animado", "mucha animación", "muy dinámico"], "high"),
        (["poco animado", "poca animación", "animación sutil"], "low"),
    ],
    "background_style": [
        (["oscuro", "dark", "negro", "fondo oscuro"], "dark"),
        (["claro", "light", "blanco", "white", "fondo claro", "fondo blanco"], "white"),
        (["gradiente", "gradient"], "gradient"),
    ],
    "typography_style": [
        (["elegante", "elegant", "serif", "tipografía elegante"], "elegant"),
        (["fuerte", "bold", "strong", "tipografía fuerte"], "strong"),
        (["limpio", "clean", "simple", "claro y simple"], "clear"),
        (["moderno", "modern", "sans-serif"], "modern"),
    ],
    "mood": [
        (["energético", "energetico", "energetic", "vibrante", "dinámico", "dinamico"], "energetic"),
        (["formal", "serio", "sobrio", "institucional"], "formal"),
        (["cálido", "calido", "warm", "acogedor", "cercano"], "warm"),
        (["innovador", "tech", "tecnológico", "futurista"], "innovative"),
        (["minimalista", "minimal", "minimalismo"], "minimal"),
        (["confiable", "trustworthy", "seguro", "profesional", "professional"], "professional"),
        (["confiable", "trustworthy"], "trustworthy"),
    ],
    "spacing": [
        (["muy espaciado", "muy amplio", "mucho espacio", "spacious", "generous"], "generous"),
        (["espacioso", "amplio", "airy", "aireado"], "airy"),
        (["compacto", "compact", "denso", "dense", "apretado"], "compact"),
    ],
    "button_style": [
        (["botón cuadrado", "botones cuadrados", "square button"], "sharp"),
        (["botón oval", "botones oval", "pill button", "cápsula"], "pill"),
        (["outlined", "con borde", "outline"], "outlined"),
    ],
    "animation_level": [
        (["sin animac", "no animac", "estátic", "static", "sin movimiento"], "none"),
        (["muy animado", "mucha animación", "muy dinámico"], "high"),
        (["poco animado", "poca animación", "animación sutil"], "low"),
    ],
}


class VisualIdentityResolver:
    """
    Resolves the visual_identity block for a branding artifact.

    Accepts optional *rules* for dependency injection in tests. In production
    the rules are loaded from ``config/visual_identity_rules.json``.
    """

    def __init__(self, rules: Optional[dict] = None) -> None:
        self._rules: dict = rules if rules is not None else self._load_rules()

    def resolve(
        self,
        desired_style: str,
        industry: str,
        brand_style: str = "",
    ) -> dict:
        """
        Return a dict of 15 visual identity properties.

        Each property is:
            {"value": str, "source": str, "confidence": float}

        Args:
            desired_style: Free-text style description from project.json.
            industry: Normalized industry key (e.g. "fitness", "lawyer").
            brand_style: Optional style description from business_profile.branding.style.
        """
        explicit = self._detect_explicit(desired_style)
        brand = self._detect_explicit(brand_style)
        industry_rec = self._rules.get(industry, self._rules.get("default", {}))

        result: dict = {}
        for prop in ALL_PROPERTIES:
            if prop in explicit:
                result[prop] = {
                    "value": explicit[prop],
                    "source": "client_explicit",
                    "confidence": 1.0,
                }
            elif prop in brand:
                result[prop] = {
                    "value": brand[prop],
                    "source": "existing_brand",
                    "confidence": 0.9,
                }
            elif prop in industry_rec:
                result[prop] = {
                    "value": industry_rec[prop],
                    "source": "industry_recommendation",
                    "confidence": 0.75,
                }
            else:
                result[prop] = {
                    "value": SYSTEM_DEFAULTS[prop],
                    "source": "system_default",
                    "confidence": 0.5,
                }

        return result

    def _detect_explicit(self, text: str) -> dict[str, str]:
        if not text:
            return {}
        lower = text.lower()
        result: dict[str, str] = {}
        for prop, patterns in EXPLICIT_SIGNALS.items():
            if prop in result:
                continue
            for keywords, value in patterns:
                if any(kw in lower for kw in keywords):
                    result[prop] = value
                    break
        return result

    @staticmethod
    def _load_rules() -> dict:
        if RULES_PATH.exists():
            return json.loads(RULES_PATH.read_text(encoding="utf-8"))
        return {}
