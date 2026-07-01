import json
import re
from pathlib import Path
from core.llm_client import call_llm
from core.file_manager import load_artifact, save_artifact
from core.mock_registry import load_industry_mock
from core.schemas import BrandingSchema
from core.visual_identity_resolver import VisualIdentityResolver
from agents.page_spec_agent import select_theme

MOCK = {
    "primary_color": "#1a1a2e",
    "secondary_color": "#16213e",
    "accent_color": "#e94560",
    "background_color": "#0f0f1a",
    "text_color": "#eaeaea",
    "font_heading": "Montserrat",
    "font_body": "Open Sans",
    "visual_tone": "Energético, moderno y profesional",
    "button_style": "rounded",
    "primary_color_source": "theme",
    "secondary_color_source": "theme",
    "accent_color_source": "theme",
    "typography_source": "theme",
    "logo_palette": []
}


class BrandingAgent:
    def run(self) -> dict:
        project = load_artifact("project.json")
        business_profile = self._load_optional("business_profile.json")
        assets = self._load_optional("assets.json")
        theme_data = self._load_theme(project.get("industry", ""))

        system_prompt = Path("prompts/branding_prompt.txt").read_text(encoding="utf-8")
        user_message = json.dumps({
            "project": project,
            "business_profile": business_profile,
            "assets": assets,
            "theme": theme_data,
        }, ensure_ascii=False)
        raw = call_llm(system_prompt, user_message, load_industry_mock("branding", MOCK))
        raw = self._apply_branding_intelligence(raw, business_profile, assets, theme_data)
        raw["visual_identity"] = VisualIdentityResolver().resolve(
            desired_style=project.get("desired_style") or "",
            industry=project.get("industry") or "",
            brand_style=business_profile.get("branding", {}).get("style") or "",
        )
        # Derive button_style from visual_identity — single source of truth
        _vi_btn_map = {"rounded": "rounded", "pill": "pill", "sharp": "sharp", "outlined": "sharp"}
        vi_btn = raw["visual_identity"].get("button_style", {}).get("value", "")
        if vi_btn in _vi_btn_map:
            raw["button_style"] = _vi_btn_map[vi_btn]
        validated = BrandingSchema(**raw)
        data = validated.model_dump()
        save_artifact("branding.json", data)
        return data

    def _load_optional(self, artifact_name: str) -> dict:
        try:
            return load_artifact(artifact_name)
        except FileNotFoundError:
            return {}

    def _load_theme(self, industry: str) -> dict:
        theme_name = select_theme(industry)
        theme_dir = Path("themes") / theme_name
        theme_json = theme_dir / "theme.json"
        variables_css = theme_dir / "variables.css"
        data = {"name": theme_name, "variables": {}}
        if theme_json.exists():
            data.update(json.loads(theme_json.read_text(encoding="utf-8")))
        if variables_css.exists():
            data["variables"] = self._parse_css_variables(variables_css.read_text(encoding="utf-8"))
        return data

    def _apply_branding_intelligence(self, raw: dict, business_profile: dict, assets: dict, theme_data: dict) -> dict:
        client_colors = business_profile.get("branding", {}).get("preferred_colors", [])
        logo_palette = self._extract_logo_palette(assets.get("logo", ""))
        theme_vars = theme_data.get("variables", {})

        if client_colors:
            raw["primary_color"] = client_colors[0]
            raw["primary_color_source"] = "client"
            if len(client_colors) > 1:
                raw["secondary_color"] = client_colors[1]
                raw["secondary_color_source"] = "client"
            if len(client_colors) > 2:
                raw["accent_color"] = client_colors[2]
                raw["accent_color_source"] = "client"
        elif logo_palette:
            raw["primary_color"] = logo_palette[0]
            raw["primary_color_source"] = "logo"
            if len(logo_palette) > 1:
                raw["secondary_color"] = logo_palette[1]
                raw["secondary_color_source"] = "logo"
            if len(logo_palette) > 2:
                raw["accent_color"] = logo_palette[2]
                raw["accent_color_source"] = "logo"
        else:
            raw["primary_color"] = raw.get("primary_color") or theme_vars.get("--color-heading") or "#111827"
            raw["secondary_color"] = raw.get("secondary_color") or theme_vars.get("--color-surface") or "#f8fafc"
            raw["accent_color"] = raw.get("accent_color") or theme_vars.get("--color-accent") or "#2563eb"
            raw["primary_color_source"] = raw.get("primary_color_source") or "theme"
            raw["secondary_color_source"] = raw.get("secondary_color_source") or "theme"
            raw["accent_color_source"] = raw.get("accent_color_source") or "theme"

        raw["logo_palette"] = logo_palette
        raw["typography_source"] = raw.get("typography_source") or "theme"
        return raw

    def _parse_css_variables(self, css: str) -> dict[str, str]:
        return dict(re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", css))

    def _extract_logo_palette(self, logo_path: str) -> list[str]:
        if not logo_path:
            return []
        if logo_path.startswith("assets/"):
            source = Path("output/site") / logo_path
        else:
            source = Path(logo_path)
        if not source.exists() or source.suffix.lower() == ".svg":
            return []

        try:
            from PIL import Image
        except ImportError:
            return []

        try:
            image = Image.open(source).convert("RGBA")
            image.thumbnail((120, 120))
            colors = image.getcolors(maxcolors=120 * 120) or []
            ranked = []
            for count, rgba in colors:
                r, g, b, a = rgba
                if a < 128:
                    continue
                if max(r, g, b) > 245 or min(r, g, b) < 10:
                    continue
                ranked.append((count, (r, g, b)))
            ranked.sort(reverse=True)
            palette = []
            for _, (r, g, b) in ranked:
                color = f"#{r:02x}{g:02x}{b:02x}"
                if color not in palette:
                    palette.append(color)
                if len(palette) == 3:
                    break
            return palette
        except Exception:
            return []
