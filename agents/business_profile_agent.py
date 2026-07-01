import re
from pathlib import Path

from core.file_manager import load_artifact, read_brief, save_artifact
from core.schemas import BusinessProfileSchema


EMAIL_RE = re.compile(r"[\w.\-+]+@[\w.\-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?<!\w)(?:\+?\d[\d\s().-]{7,}\d)(?!\w)")
URL_RE = re.compile(r"https?://[^\s)>\"]+|www\.[^\s)>\"]+")
HEX_RE = re.compile(r"#[0-9a-fA-F]{6}\b")
INSTAGRAM_RE = re.compile(r"(?:https?://)?(?:www\.)?instagram\.com/[A-Za-z0-9_.]+/?|@[A-Za-z0-9_.]+")
FACEBOOK_RE = re.compile(r"(?:https?://)?(?:www\.)?facebook\.com/[A-Za-z0-9_.-]+/?")
LINKEDIN_RE = re.compile(r"(?:https?://)?(?:www\.)?linkedin\.com/[^\s)>\"]+")
MAPS_RE = re.compile(r"https?://(?:www\.)?(?:google\.[^\s/]+/maps|maps\.app\.goo\.gl|goo\.gl/maps)[^\s)>\"]*")

COLOR_WORDS = {
    "negro": "#000000",
    "blanco": "#ffffff",
    "naranja": "#f97316",
    "azul oscuro": "#0f172a",
    "azul": "#2563eb",
    "dorado": "#d4af37",
    "rojo": "#dc2626",
    "verde": "#16a34a",
    "gris": "#64748b",
    "violeta": "#7c3aed",
}


class BusinessProfileAgent:
    def run(self) -> dict:
        project = load_artifact("project.json")
        brief = read_brief()
        assets = self._detect_assets_presence()

        contact = self._extract_contact(brief, project.get("contact", {}))
        values = self._derive_values(project)
        preferred_colors = self._extract_preferred_colors(brief)

        profile = {
            "company": {
                "name": project.get("business_name"),
                "industry": project.get("industry", ""),
                "location": project.get("location"),
                "target_audience": self._derive_target_audience(project),
                "tone": project.get("desired_style") or "",
                "values": values,
            },
            "branding": {
                "style": project.get("desired_style") or "",
                "preferred_colors": preferred_colors,
                "logo_available": bool(assets.get("logo")),
            },
            "contact": contact,
            "assets": {
                "logo": bool(assets.get("logo")),
                "favicon": bool(assets.get("favicon")),
                "images": [path for path in [assets.get("hero"), *assets.get("gallery", []), *assets.get("team", [])] if path],
            },
        }

        data = BusinessProfileSchema(**profile).model_dump()
        save_artifact("business_profile.json", data)
        return data

    def _extract_contact(self, brief: str, existing: dict) -> dict:
        urls = URL_RE.findall(brief)
        email = self._first(EMAIL_RE.findall(brief))
        phones = [self._normalize_phone(phone) for phone in PHONE_RE.findall(brief)]
        phones = [phone for phone in phones if len(phone) >= 8]
        whatsapp = self._extract_whatsapp(brief, phones)
        instagram = self._first(INSTAGRAM_RE.findall(brief))
        facebook = self._first(FACEBOOK_RE.findall(brief))
        linkedin = self._first(LINKEDIN_RE.findall(brief))
        google_maps = self._first(MAPS_RE.findall(brief))
        website = self._first([
            url for url in urls
            if not any(domain in url.lower() for domain in ["instagram.com", "facebook.com", "linkedin.com", "google.", "maps.app.goo.gl", "wa.me"])
        ])

        return {
            "phone": existing.get("phone") or self._first(phones),
            "whatsapp": existing.get("whatsapp") or whatsapp,
            "email": existing.get("email") or email,
            "instagram": existing.get("instagram") or instagram,
            "facebook": existing.get("facebook") or facebook,
            "linkedin": existing.get("linkedin") or linkedin,
            "address": existing.get("address") or self._extract_address(brief),
            "google_maps": existing.get("google_maps") or google_maps,
            "website": existing.get("website") or website,
        }

    def _extract_preferred_colors(self, brief: str) -> list[str]:
        colors = HEX_RE.findall(brief)
        lower = brief.lower()
        for name, value in COLOR_WORDS.items():
            if name in lower and value not in colors:
                colors.append(value)
        return colors

    def _extract_whatsapp(self, brief: str, phones: list[str]) -> str:
        for url in re.findall(r"(?:https?://)?(?:wa\.me|api\.whatsapp\.com)/[^\s)>\"]+", brief, flags=re.I):
            digits = re.sub(r"\D", "", url)
            if digits:
                return digits

        for line in brief.splitlines():
            if "whatsapp" in line.lower() or "wsp" in line.lower():
                phone = self._first(PHONE_RE.findall(line))
                if phone:
                    return self._normalize_phone(phone)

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

    def _derive_target_audience(self, project: dict) -> str:
        industry = project.get("industry", "")
        goal = project.get("main_goal", "")
        if industry and goal:
            return f"Personas interesadas en {industry} que necesitan {goal.lower()}"
        if industry:
            return f"Personas interesadas en {industry}"
        return ""

    def _derive_values(self, project: dict) -> list[str]:
        text = " ".join([
            project.get("industry", ""),
            project.get("main_goal", ""),
            project.get("desired_style") or "",
        ]).lower()
        candidates = {
            "fitness": ["salud", "disciplina", "confianza"],
            "gimnasio": ["salud", "disciplina", "energia"],
            "legal": ["confianza", "claridad", "profesionalismo"],
            "abogado": ["confianza", "claridad", "profesionalismo"],
            "salud": ["cuidado", "confianza", "calidez"],
            "restaurant": ["calidad", "experiencia", "cercania"],
            "restaurante": ["calidad", "experiencia", "cercania"],
        }
        for keyword, values in candidates.items():
            if keyword in text:
                return values
        return ["confianza", "calidad", "profesionalismo"]

    def _detect_assets_presence(self) -> dict:
        input_dir = Path("input/assets")
        if not input_dir.exists():
            return {}
        files = [path for path in input_dir.rglob("*") if path.is_file()]
        image_exts = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"}
        logo = next((path for path in files if path.suffix.lower() in image_exts and any(token in path.name.lower() for token in ["logo", "brand", "marca"])), None)
        favicon = next((path for path in files if path.suffix.lower() in {".ico", ".png", ".svg"} and "favicon" in path.name.lower()), None)
        images = [str(path) for path in files if path.suffix.lower() in image_exts]
        return {
            "logo": str(logo) if logo else "",
            "favicon": str(favicon) if favicon else "",
            "hero": images[0] if images else "",
            "gallery": images[1:],
            "team": [],
        }

    def _normalize_phone(self, value: str) -> str:
        return re.sub(r"\D", "", value)

    def _first(self, values: list[str]) -> str:
        return values[0].strip() if values else ""
