import json
from pathlib import Path
from core.llm_client import call_llm
from core.file_manager import load_artifact, save_artifact
from core.mock_registry import load_industry_mock
from core.schemas import FunctionalSpecSchema

MOCK = {
    "scope": "One page website para gimnasio con secciones de presentación, planes, horarios, equipo docente, ubicación y contacto por WhatsApp.",
    "pages": ["index.html"],
    "sections": ["hero", "planes", "horarios", "profesores", "ubicacion", "contacto"],
    "features": ["botón flotante de WhatsApp", "mapa de Google Maps embebido", "tabla de horarios", "cards de planes", "cards de profesores"],
    "constraints": ["Sin textos ni imágenes del cliente", "Solo logo disponible", "Número de WhatsApp desconocido"],
    "pending_questions": ["¿Cuál es el número de WhatsApp?", "¿Cuáles son los planes y precios?", "¿Cuál es la dirección exacta?"],
    "deliverables": ["output/site/index.html", "output/site/styles.css", "output/site/script.js"]
}


class FunctionalAnalystAgent:
    def run(self) -> dict:
        project = load_artifact("project.json")
        blueprint = self._load_optional("site_blueprint.json")
        system_prompt = Path("prompts/functional_analyst_prompt.txt").read_text(encoding="utf-8")
        user_message = json.dumps(project, ensure_ascii=False)
        raw = call_llm(system_prompt, user_message, load_industry_mock("functional_spec", MOCK))
        if blueprint:
            raw["blueprint_context"] = self._build_blueprint_context(blueprint)
        validated = FunctionalSpecSchema(**raw)
        data = validated.model_dump()
        save_artifact("functional_spec.json", data)
        return data

    def _build_blueprint_context(self, blueprint: dict) -> dict:
        nav = blueprint.get("navigation") or {}
        pages = blueprint.get("pages") or []
        return {
            "site_type": blueprint.get("site_type"),
            "navigation_mode": nav.get("mode"),
            "page_strategy": nav.get("mode"),
            "pages": [
                {
                    "slug": p.get("slug"),
                    "title": p.get("title"),
                    "purpose": p.get("purpose"),
                    "goal": p.get("goal"),
                }
                for p in pages
            ],
            "page_goals": list(dict.fromkeys(p.get("goal") for p in pages if p.get("goal"))),
            "content_distribution": blueprint.get("content_distribution"),
            "required_features_by_page": {
                p.get("slug", "/"): p.get("estimated_sections", [])
                for p in pages
            },
            "open_questions": blueprint.get("open_questions") or [],
        }

    def _load_optional(self, name: str) -> dict:
        try:
            return load_artifact(name)
        except FileNotFoundError:
            return {}
