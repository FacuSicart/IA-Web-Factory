import json
from pathlib import Path
from core.llm_client import call_llm
from core.file_manager import load_artifact, save_artifact
from core.mock_registry import load_industry_mock
from core.schemas import LayoutSchema

MOCK = {
    "sections": [
        {"name": "hero", "order": 1, "is_cta": False, "sub_elements": ["headline", "subheadline", "cta_button"]},
        {"name": "planes", "order": 2, "is_cta": False, "sub_elements": ["plan_card_basico", "plan_card_premium", "plan_card_elite"]},
        {"name": "horarios", "order": 3, "is_cta": False, "sub_elements": ["tabla_horarios"]},
        {"name": "profesores", "order": 4, "is_cta": False, "sub_elements": ["card_profesor_1", "card_profesor_2", "card_profesor_3"]},
        {"name": "ubicacion", "order": 5, "is_cta": False, "sub_elements": ["mapa", "direccion", "horario_apertura"]},
        {"name": "contacto", "order": 6, "is_cta": True, "sub_elements": ["boton_whatsapp", "texto_contacto"]}
    ],
    "main_cta": "Contactar por WhatsApp"
}


class UXStructureAgent:
    def run(self) -> dict:
        spec = load_artifact("functional_spec.json")
        blueprint = self._load_optional("site_blueprint.json")
        system_prompt = Path("prompts/ux_structure_prompt.txt").read_text(encoding="utf-8")
        user_message = json.dumps(spec, ensure_ascii=False)
        raw = call_llm(system_prompt, user_message, load_industry_mock("layout", MOCK))
        if blueprint:
            raw["blueprint_context"] = self._build_blueprint_context(blueprint)
        validated = LayoutSchema(**raw)
        data = validated.model_dump()
        save_artifact("layout.json", data)
        return data

    def _build_blueprint_context(self, blueprint: dict) -> dict:
        nav = blueprint.get("navigation") or {}
        hierarchy = blueprint.get("content_hierarchy") or {}
        cta = blueprint.get("cta_strategy") or {}
        return {
            "navigation_mode": nav.get("mode"),
            "primary_flow": hierarchy.get("primary") or [],
            "secondary_flow": hierarchy.get("secondary") or [],
            "cta_placement": cta.get("distribution"),
            "content_priority": hierarchy.get("primary") or [],
        }

    def _load_optional(self, name: str) -> dict:
        try:
            return load_artifact(name)
        except FileNotFoundError:
            return {}
