import json
from pathlib import Path
from core.llm_client import call_llm
from core.file_manager import load_artifact, save_artifact
from core.mock_registry import load_industry_mock
from core.schemas import ContentSchema

MOCK = {
    "site_title": "Gimnasio Caballito | Entrenamiento de alto rendimiento",
    "meta_description": "El gimnasio más completo de Caballito. Planes flexibles, profesores expertos y el ambiente ideal para alcanzar tus objetivos.",
    "whatsapp_number": "5491100000000",
    "address": "Caballito, Buenos Aires, Argentina",
    "sections": [
        {
            "section_name": "hero",
            "headline": "Tu mejor versión empieza acá",
            "body": "Entrenamiento de alta intensidad, profesores especializados y una comunidad que te impulsa. Únete a la familia del gimnasio más vibrante de Caballito.",
            "cta_text": "Empezá hoy",
            "cta_link": "#contacto",
            "items": []
        },
        {
            "section_name": "planes",
            "headline": "Elegí tu plan",
            "body": "Tenemos opciones para todos los objetivos y presupuestos. Sin contratos, sin excusas.",
            "cta_text": "Quiero este plan",
            "cta_link": "#contacto",
            "items": [
                "Plan Básico — Acceso en horarios libres, vestuarios, 1 clase grupal/semana",
                "Plan Premium — Acceso ilimitado, todas las clases grupales, evaluación física mensual",
                "Plan Elite — Todo Premium + entrenamiento personal 2 veces por semana + nutrición"
            ]
        },
        {
            "section_name": "horarios",
            "headline": "Horarios",
            "body": "Abrimos todos los días para que no tengas excusas.",
            "cta_text": None,
            "cta_link": None,
            "items": [
                "Lunes a Viernes: 6:00 - 23:00",
                "Sábados: 8:00 - 20:00",
                "Domingos y feriados: 9:00 - 14:00"
            ]
        },
        {
            "section_name": "profesores",
            "headline": "Nuestro equipo",
            "body": "Profesores certificados y apasionados por ayudarte a lograr tus metas.",
            "cta_text": None,
            "cta_link": None,
            "items": [
                "Martín García — Especialista en musculación y fuerza",
                "Laura Rodríguez — Instructora de funcional y cardio",
                "Diego Torres — Personal trainer y nutrición deportiva"
            ]
        },
        {
            "section_name": "ubicacion",
            "headline": "¿Dónde estamos?",
            "body": "Estamos en el corazón de Caballito, fácil acceso en subte y colectivo.",
            "cta_text": "Cómo llegar",
            "cta_link": "https://maps.google.com/?q=Caballito,Buenos+Aires",
            "items": [
                "Caballito, Buenos Aires",
                "Lunes a Viernes: 6:00 - 23:00",
                "Sábados: 8:00 - 20:00"
            ]
        },
        {
            "section_name": "contacto",
            "headline": "¿Listo para empezar?",
            "body": "Escribinos por WhatsApp y te asesoramos sin compromiso. ¡El primer día es gratis!",
            "cta_text": "Contactar por WhatsApp",
            "cta_link": "https://wa.me/5491100000000",
            "items": []
        }
    ]
}


class CopyAgent:
    def run(self) -> dict:
        project = load_artifact("project.json")
        spec = load_artifact("functional_spec.json")
        layout = load_artifact("layout.json")
        business_profile = self._load_optional("business_profile.json")
        system_prompt = Path("prompts/copy_prompt.txt").read_text(encoding="utf-8")
        user_message = json.dumps({
            "project": project,
            "functional_spec": spec,
            "layout": layout,
            "business_profile": business_profile,
        }, ensure_ascii=False)
        raw = call_llm(system_prompt, user_message, load_industry_mock("content", MOCK))
        raw = self._apply_contact(raw, business_profile)
        validated = ContentSchema(**raw)
        data = validated.model_dump()
        save_artifact("content.json", data)
        return data

    def _load_optional(self, artifact_name: str) -> dict:
        try:
            return load_artifact(artifact_name)
        except FileNotFoundError:
            return {}

    def _apply_contact(self, raw: dict, business_profile: dict) -> dict:
        contact = business_profile.get("contact", {})
        if not contact:
            return raw
        mappings = {
            "whatsapp_number": "whatsapp",
            "address": "address",
            "phone": "phone",
            "email": "email",
            "instagram": "instagram",
            "facebook": "facebook",
            "linkedin": "linkedin",
            "google_maps": "google_maps",
            "website": "website",
        }
        for output_key, contact_key in mappings.items():
            raw[output_key] = contact.get(contact_key) or None
        whatsapp = contact.get("whatsapp")
        for section in raw.get("sections", []):
            if section.get("section_name", "").lower() in ("contacto", "contact", "whatsapp"):
                section["cta_link"] = f"https://wa.me/{whatsapp}" if whatsapp else "#contacto"
        return raw
