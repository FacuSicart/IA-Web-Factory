from pathlib import Path
import re
from core.llm_client import call_llm
from core.file_manager import read_brief, save_artifact
from core.mock_registry import detect_industry, load_industry_mock, set_mock_industry
from core.schemas import ProjectSchema


EMAIL_RE = re.compile(r"[\w.\-+]+@[\w.\-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?<!\w)(?:\+?\d[\d\s().-]{7,}\d)(?!\w)")
URL_RE = re.compile(r"https?://[^\s)>\"]+|www\.[^\s)>\"]+")
INSTAGRAM_RE = re.compile(r"(?:https?://)?(?:www\.)?instagram\.com/[A-Za-z0-9_.]+/?|@[A-Za-z0-9_.]+")
FACEBOOK_RE = re.compile(r"(?:https?://)?(?:www\.)?facebook\.com/[A-Za-z0-9_.-]+/?")
LINKEDIN_RE = re.compile(r"(?:https?://)?(?:www\.)?linkedin\.com/[^\s)>\"]+")
MAPS_RE = re.compile(r"https?://(?:www\.)?(?:google\.[^\s/]+/maps|maps\.app\.goo\.gl|goo\.gl/maps)[^\s)>\"]*")

MOCK = {
    "business_name": "Gimnasio Caballito",
    "industry": "gimnasio",
    "location": "Caballito, Buenos Aires",
    "site_type": "one_page",
    "main_goal": "Captar nuevos socios mostrando planes, horarios y profesores",
    "desired_style": "Energético, moderno y profesional",
    "requested_sections": ["hero", "planes", "horarios", "profesores", "ubicacion", "contacto"],
    "requested_features": ["boton_whatsapp", "mapa_google", "formulario_contacto"],
    "available_assets": {"logo": True, "texts": False, "images": False},
    "missing_info": [
        "Número de WhatsApp",
        "Dirección exacta",
        "Lista de planes con precios",
        "Nombres y especialidades de los profesores",
        "Horarios de apertura"
    ]
}


class BriefTranslatorAgent:
    def run(self) -> dict:
        brief = read_brief()
        # Activate industry-specific mocks based on brief keywords
        set_mock_industry(detect_industry(brief))
        system_prompt = Path("prompts/brief_translator_prompt.txt").read_text(encoding="utf-8")
        raw = call_llm(system_prompt, brief, load_industry_mock("project", MOCK))
        raw["contact"] = self._merge_contact(raw.get("contact", {}), self._extract_contact(brief))
        validated = ProjectSchema(**raw)
        data = validated.model_dump()
        save_artifact("project.json", data)
        return data

    def _extract_contact(self, brief: str) -> dict[str, str]:
        urls = URL_RE.findall(brief)
        phones = [re.sub(r"\D", "", phone) for phone in PHONE_RE.findall(brief)]
        phones = [phone for phone in phones if len(phone) >= 8]
        whatsapp = self._extract_whatsapp(brief, phones)
        google_maps = self._first(MAPS_RE.findall(brief))
        website = self._first([
            url for url in urls
            if not any(domain in url.lower() for domain in ["instagram.com", "facebook.com", "linkedin.com", "google.", "maps.app.goo.gl", "wa.me"])
        ])
        return {
            "phone": self._first(phones),
            "whatsapp": whatsapp,
            "email": self._first(EMAIL_RE.findall(brief)),
            "instagram": self._first(INSTAGRAM_RE.findall(brief)),
            "facebook": self._first(FACEBOOK_RE.findall(brief)),
            "linkedin": self._first(LINKEDIN_RE.findall(brief)),
            "address": self._extract_address(brief),
            "google_maps": google_maps,
            "website": website,
        }

    def _merge_contact(self, existing: dict, detected: dict) -> dict[str, str]:
        keys = ["phone", "whatsapp", "email", "instagram", "facebook", "linkedin", "address", "google_maps", "website"]
        return {key: existing.get(key) or detected.get(key, "") for key in keys}

    def _extract_whatsapp(self, brief: str, phones: list[str]) -> str:
        for url in re.findall(r"(?:https?://)?(?:wa\.me|api\.whatsapp\.com)/[^\s)>\"]+", brief, flags=re.I):
            digits = re.sub(r"\D", "", url)
            if digits:
                return digits
        for line in brief.splitlines():
            if "whatsapp" in line.lower() or "wsp" in line.lower():
                phone = self._first(PHONE_RE.findall(line))
                if phone:
                    return re.sub(r"\D", "", phone)
        return self._first(phones)

    def _extract_address(self, brief: str) -> str:
        for line in brief.splitlines():
            lower = line.lower()
            if any(token in lower for token in ["direccion", "dirección", "ubicacion", "ubicación", "domicilio"]):
                _, _, value = line.partition(":")
                value = value.strip()
                if value:
                    return value
                candidate = line.strip().lstrip("-").strip()
                if any(char.isdigit() for char in candidate):
                    return candidate
        return ""

    def _first(self, values: list[str]) -> str:
        return values[0].strip() if values else ""
