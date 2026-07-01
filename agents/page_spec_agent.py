import json
from pathlib import Path
from typing import Optional
from core.file_manager import load_artifact, save_artifact

PAGE_SPEC_RULES_PATH = Path("config/page_spec_rules.json")


def load_page_spec_rules(path: Optional[Path] = None) -> dict:
    """Load visual mapping rules from JSON; returns {} if file not found."""
    rules_path = path if path is not None else PAGE_SPEC_RULES_PATH
    if rules_path.exists():
        try:
            return json.loads(rules_path.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}

SECTION_COMPONENT_MAP = [
    # FAQ (check before benefits — faq/pregunta overlap)
    (["faq", "pregunta frecuente", "preguntas frecuentes", "dudas frecuentes", "ayuda"], "faq", "faq_accordion"),
    # Hero / opening
    (["hero", "principal", "bienvenid", "inicio", "llamada a la accion", "llamada a la acción"], "hero", "hero_split"),
    # Services (for professional/legal/consulting — check before benefits)
    (["servicio", "service", "área de práctica", "area de practica", "práctica", "practica",
      "especialidad", "qué hacemos", "que hacemos", "área legal", "area legal",
      "prestacion", "prestación"], "services", "services_cards"),
    # Benefits / features / about
    (["beneficio", "ventaja", "por qué", "por que", "ofrecemos",
      "sobre", "nosotros", "estudio", "empresa", "quiénes", "quienes",
      "oferta", "solución", "solucion", "area", "área", "lo que hacemos"], "benefits", "benefits_cards"),
    # Pricing / plans / packages
    (["plan", "precio", "tarifa", "membresía", "membresia", "suscripción",
      "paquete", "propuesta", "honorario", "costo", "arancel"], "pricing", "pricing_cards"),
    # Schedule / timetable
    (["horario", "schedule", "días", "dias", "clases", "agenda", "turno"], "schedule", "schedule_table"),
    # Team / staff
    (["profesor", "equipo", "staff", "instructor", "docente",
      "team", "abogado", "profesional", "socio", "integrante",
      "miembro", "colaborador", "quién es", "quien es"], "team", "team_cards"),
    # Testimonials / reviews
    (["testimonio", "opinión", "opinion", "reseña", "resena",
      "cliente", "caso", "resultado", "logro", "review"], "testimonials", "testimonials_cards"),
    # Location / map
    (["ubicación", "ubicacion", "mapa", "dirección", "direccion",
      "donde", "encontrar", "llegar", "oficina", "sede", "local"], "location", "location_map"),
    # Contact
    (["contacto", "contact", "whatsapp", "mensaje", "escribi",
      "consulta", "formulario", "cita", "asesor", "reserva"], "contact", "contact_form"),
]

THEME_MAP = {
    # Fitness
    "gimnasio":    "fitness_dark",
    "fitness":     "fitness_dark",
    "deporte":     "fitness_dark",
    "crossfit":    "fitness_dark",
    "box":         "fitness_dark",
    "pilates":     "fitness_light",
    "yoga":        "fitness_light",
    # Legal
    "abogado":     "lawyer_professional",
    "abogada":     "lawyer_professional",
    "juridico":    "lawyer_professional",
    "jurídico":    "lawyer_professional",
    "legal":       "lawyer_professional",
    "notario":     "lawyer_professional",
    "escribano":   "lawyer_professional",
    # Medical
    "medico":      "medical_clean",
    "médico":      "medical_clean",
    "salud":       "medical_clean",
    "clinica":     "medical_clean",
    "clínica":     "medical_clean",
    "dental":      "medical_clean",
    "odontologia": "medical_clean",
    "psicologia":  "medical_clean",
    "nutricion":   "medical_clean",
    "veterinaria": "medical_clean",
    # Food & Hospitality
    "restaurant":  "restaurant_modern",
    "restaurante": "restaurant_modern",
    "bar":         "restaurant_modern",
    "cafe":        "restaurant_modern",
    "gastronomia": "restaurant_modern",
    "bodega":      "restaurant_modern",
    "parrilla":    "restaurant_modern",
    # Tech / Startup
    "startup":     "startup_gradient",
    "saas":        "startup_gradient",
    "tecnologia":  "startup_gradient",
    "software":    "startup_gradient",
    "tech":        "startup_gradient",
    "plataforma":  "startup_gradient",
    # Corporate
    "empresa":     "corporate_blue",
    "consultora":  "corporate_blue",
    "finanzas":    "corporate_blue",
    "contabilidad": "corporate_blue",
    "seguros":     "corporate_blue",
    "inmobiliaria": "corporate_blue",
}

VARIANT_MAP = {
    # Navbar variants
    ("restaurant",  "navbar"): "navbar_transparent",
    ("restaurante", "navbar"): "navbar_transparent",
    ("bar",         "navbar"): "navbar_transparent",
    ("cafe",        "navbar"): "navbar_transparent",
    ("gastronomia", "navbar"): "navbar_transparent",
    ("abogado",     "navbar"): "navbar_cta",
    ("juridico",    "navbar"): "navbar_cta",
    ("legal",       "navbar"): "navbar_cta",
    ("startup",     "navbar"): "navbar_cta",
    ("saas",        "navbar"): "navbar_cta",
    # Hero variants
    ("gimnasio",    "hero"): "hero_split",
    ("fitness",     "hero"): "hero_fullscreen",
    ("crossfit",    "hero"): "hero_fullscreen",
    ("abogado",     "hero"): "hero_center",
    ("juridico",    "hero"): "hero_center",
    ("legal",       "hero"): "hero_center",
    ("notario",     "hero"): "hero_center",
    ("restaurant",  "hero"): "hero_gradient",
    ("restaurante", "hero"): "hero_gradient",
    ("startup",     "hero"): "hero_gradient",
    ("saas",        "hero"): "hero_gradient",
    ("tech",        "hero"): "hero_gradient",
    # Benefits variants
    ("gimnasio",    "benefits"): "benefits_icons",
    ("fitness",     "benefits"): "benefits_icons",
    ("abogado",     "benefits"): "benefits_grid",
    ("juridico",    "benefits"): "benefits_grid",
    ("legal",       "benefits"): "benefits_grid",
    # Services variants
    ("abogado",     "services"): "services_alternating",
    ("juridico",    "services"): "services_alternating",
    ("legal",       "services"): "services_alternating",
    ("restaurant",  "services"): "services_icons",
    ("restaurante", "services"): "services_icons",
    # Pricing variants
    ("gimnasio",    "pricing"): "pricing_featured",
    ("fitness",     "pricing"): "pricing_featured",
    # Testimonials variants
    ("abogado",     "testimonials"): "testimonials_quotes",
    ("juridico",    "testimonials"): "testimonials_quotes",
    ("restaurant",  "testimonials"): "testimonials_quotes",
    # FAQ variants
    ("startup",     "faq"): "faq_accordion",
    # Footer variants
    ("abogado",     "footer"): "footer_columns",
    ("juridico",    "footer"): "footer_columns",
    ("legal",       "footer"): "footer_columns",
    ("restaurant",  "footer"): "footer_center",
    ("restaurante", "footer"): "footer_center",
    ("startup",     "footer"): "footer_corporate",
    ("saas",        "footer"): "footer_corporate",
}

SECTION_ID_MAP = {
    "navbar":       {"id": None,          "label": None},
    "hero":         {"id": "hero",        "label": "Inicio"},
    "benefits":     {"id": "beneficios",  "label": "Beneficios"},
    "services":     {"id": "servicios",   "label": "Servicios"},
    "pricing":      {"id": "planes",      "label": "Planes"},
    "schedule":     {"id": "horarios",    "label": "Horarios"},
    "team":         {"id": "equipo",      "label": "Equipo"},
    "testimonials": {"id": "testimonios", "label": "Testimonios"},
    "faq":          {"id": "faq",         "label": "FAQ"},
    "location":     {"id": "ubicacion",   "label": "Ubicación"},
    "contact":      {"id": "contacto",    "label": "Contacto"},
    "footer":       {"id": None,          "label": None},
}


def select_variant(comp_type: str, industry: str, rules: Optional[dict] = None) -> Optional[str]:
    industry_lower = industry.lower()
    variant_map_list = (rules or {}).get("variant_map")
    if variant_map_list is not None:
        for entry in variant_map_list:
            if entry["component"] == comp_type and entry["industry"] in industry_lower:
                return entry["variant"]
        return None
    for (ind_kw, c_type), variant in VARIANT_MAP.items():
        if c_type == comp_type and ind_kw in industry_lower:
            return variant
    return None


def select_component(section_name: str, industry: str = "", site_type: str = "one_page", rules: Optional[dict] = None):
    name_lower = section_name.lower()
    section_map = (rules or {}).get("section_component_map")
    if section_map is not None:
        for entry in section_map:
            if any(kw in name_lower for kw in entry.get("keywords", [])):
                comp_type = entry["type"]
                variant = select_variant(comp_type, industry, rules)
                comp_name = variant or entry["default_variant"]
                return comp_type, comp_name
        return None, None
    for keywords, comp_type, default_comp in SECTION_COMPONENT_MAP:
        if any(kw in name_lower for kw in keywords):
            variant = select_variant(comp_type, industry)
            comp_name = variant if variant else default_comp
            return comp_type, comp_name
    return None, None


def select_theme(industry: str, rules: Optional[dict] = None) -> str:
    industry_lower = industry.lower()
    theme_map = (rules or {}).get("theme_map") or THEME_MAP
    for kw, theme in theme_map.items():
        if kw in industry_lower:
            return theme
    return "minimal_light"


def build_component_data(comp_type: str, section: dict, content: dict) -> dict:
    base = {
        "headline": section.get("headline"),
        "subtitle": section.get("body"),
        "body": section.get("body"),
        "cta_primary": section.get("cta_text"),
        "cta_text": section.get("cta_text"),
        "cta_link": section.get("cta_link") or "#contacto",
    }
    items_raw = section.get("items", [])

    if comp_type == "hero":
        return {
            **base,
            "cta_link": "#contacto",
            "badge": None,
            "cta_secondary": "Ver más",
            "cta_secondary_link": None,
            "secondary_cta_text": "Ver más",
            "secondary_cta_link": None,
            "stats": [],
        }

    if comp_type == "benefits":
        icons = ["💪", "🏋️", "🔥", "⚡", "🎯", "🏆", "✅", "⭐"]
        parsed = []
        for i, item in enumerate(items_raw):
            parts = item.split("—") if "—" in item else item.split("-", 1)
            if len(parts) == 2:
                parsed.append({"icon": icons[i % len(icons)], "title": parts[0].strip(), "description": parts[1].strip()})
            else:
                parsed.append({"icon": icons[i % len(icons)], "title": item, "description": ""})
        return {**base, "items": parsed}

    if comp_type == "services":
        service_icons = ["⚖️", "📋", "🔍", "🤝", "📜", "🏢", "💼", "🛡️"]
        parsed = []
        for i, item in enumerate(items_raw):
            parts = item.split("—") if "—" in item else item.split("-", 1)
            if len(parts) == 2:
                parsed.append({"icon": service_icons[i % len(service_icons)], "title": parts[0].strip(), "description": parts[1].strip()})
            else:
                parsed.append({"icon": service_icons[i % len(service_icons)], "title": item, "description": ""})
        return {**base, "items": parsed}

    if comp_type == "faq":
        parsed = []
        for item in items_raw:
            if "—" in item:
                parts = item.split("—", 1)
                parsed.append({"question": parts[0].strip(), "answer": parts[1].strip()})
            elif "?" in item:
                idx = item.index("?")
                question = item[:idx + 1].strip()
                answer = item[idx + 1:].strip().lstrip(":").strip()
                parsed.append({"question": question, "answer": answer or "Consulte con nosotros para más información."})
            else:
                parsed.append({"question": item, "answer": "Consulte con nosotros para más información."})
        return {**base, "items": parsed}

    if comp_type == "pricing":
        parsed = []
        for i, item in enumerate(items_raw):
            parts = item.split("—") if "—" in item else item.split("-", 1)
            name = parts[0].strip() if parts else f"Plan {i+1}"
            rest = parts[1].strip() if len(parts) > 1 else ""
            price_part = ""
            features = []
            if "$" in rest or "Consultar" in rest:
                segments = rest.split(",")
                for seg in segments:
                    seg = seg.strip()
                    if "$" in seg or "Consultar" in seg:
                        price_part = seg
                    else:
                        features.append(seg)
            else:
                features = [f.strip() for f in rest.split(",") if f.strip()]
            parsed.append({
                "name": name,
                "price": price_part,
                "period": "mes",
                "features": features if features else [rest],
                "featured": i == 1,
                "cta_label": "Elegir plan",
            })
        return {
            **base,
            "items": parsed,
            "plans": parsed,  # backward compat for pricing_cards
        }

    if comp_type == "schedule":
        rows = []
        for item in items_raw:
            if ":" in item:
                parts = item.split(":", 1)
                rows.append({"day": parts[0].strip(), "hours": parts[1].strip()})
            else:
                rows.append({"day": item, "hours": ""})
        return {**base, "rows": rows}

    if comp_type == "team":
        members = []
        for item in items_raw:
            parts = item.split("—") if "—" in item else item.split("-", 1)
            name = parts[0].strip()
            role = parts[1].strip() if len(parts) > 1 else ""
            members.append({"name": name, "role": role, "bio": ""})
        return {**base, "items": members, "members": members}

    if comp_type == "testimonials":
        testimonials = []
        for item in items_raw:
            if " - " in item:
                parts = item.rsplit(" - ", 1)
                testimonials.append({"text": parts[0].strip().strip('"'), "author": parts[1].strip(), "role": ""})
            elif " — " in item:
                parts = item.rsplit(" — ", 1)
                testimonials.append({"text": parts[0].strip().strip('"'), "author": parts[1].strip(), "role": ""})
            else:
                testimonials.append({"text": item.strip().strip('"'), "author": "Cliente", "role": ""})
        return {**base, "items": testimonials, "testimonials": testimonials}

    if comp_type == "location":
        return {
            **base,
            "address": content.get("address", ""),
            "map_query": content.get("address", "Buenos Aires, Argentina"),
            "hours": items_raw if items_raw else [],
            "cta_text": base.get("cta_text") or "Ver en Google Maps",
            "cta_link": base.get("cta_link") or f"https://maps.google.com/?q={content.get('address', 'Buenos Aires')}",
        }

    if comp_type == "contact":
        whatsapp = content.get("whatsapp_number")
        wa_link = f"https://wa.me/{whatsapp}" if whatsapp else "#contacto"
        return {
            **base,
            "whatsapp": whatsapp or "",
            "whatsapp_number": whatsapp or "",
            "email": content.get("email", ""),
            "phone": content.get("phone", ""),
            "address": content.get("address", ""),
            "whatsapp_message": "Hola, quiero más información",
            "cta_label": base.get("cta_text") or "Contactar por WhatsApp",
            "cta_text": base.get("cta_text") or "Contactar por WhatsApp",
            "cta_link": wa_link,
        }

    return base


class PageSpecAgent:
    def run(self) -> dict:
        rules = load_page_spec_rules()
        section_id_map = rules.get("section_id_map") or SECTION_ID_MAP

        project = load_artifact("project.json")
        content = load_artifact("content.json")
        assets = self._load_optional("assets.json")
        business_profile = self._load_optional("business_profile.json")
        blueprint = self._load_optional("site_blueprint.json")

        industry = project.get("industry", "")
        site_type = project.get("site_type", "one_page")
        theme = select_theme(industry, rules)
        site_title = content.get("site_title", "Mi Sitio").split("|")[0].strip()
        whatsapp = content.get("whatsapp_number")
        logo_url = assets.get("logo", "")
        favicon_url = assets.get("favicon", "")
        hero_image_url = assets.get("hero", "") or "assets/placeholder.svg"

        # Build body sections first
        body_sections = []
        used_types = set()
        for sec in content.get("sections", []):
            name = sec.get("section_name", "")
            comp_type, comp_name = select_component(name, industry, site_type, rules)
            if not comp_type or comp_type in used_types:
                continue
            used_types.add(comp_type)
            meta = section_id_map.get(comp_type, {"id": comp_type, "label": comp_type.capitalize()})
            data = build_component_data(comp_type, sec, content)
            body_sections.append({
                "type": comp_type,
                "component": comp_name,
                "id": meta["id"],
                "label": meta["label"],
                "data": data,
            })

        # Wire hero secondary CTA and stats
        hero_sec = next((s for s in body_sections if s["type"] == "hero"), None)
        pricing_sec = next((s for s in body_sections if s["type"] == "pricing"), None)
        services_sec = next((s for s in body_sections if s["type"] == "services"), None)
        benefits_sec = next((s for s in body_sections if s["type"] == "benefits"), None)
        team_sec = next((s for s in body_sections if s["type"] == "team"), None)

        if hero_sec:
            hero_sec["data"]["hero_image_url"] = hero_image_url
            hero_sec["data"]["image_url"] = hero_image_url
            hero_sec["data"]["image_alt"] = site_title
            hero_sec["data"]["subheadline"] = hero_sec["data"].get("subtitle") or hero_sec["data"].get("body") or ""
            if pricing_sec:
                hero_sec["data"]["cta_secondary"] = "Ver planes"
                hero_sec["data"]["cta_secondary_link"] = "#" + section_id_map["pricing"]["id"]
                hero_sec["data"]["secondary_cta_text"] = "Ver planes"
                hero_sec["data"]["secondary_cta_link"] = "#" + section_id_map["pricing"]["id"]
            elif services_sec:
                hero_sec["data"]["cta_secondary"] = "Ver servicios"
                hero_sec["data"]["cta_secondary_link"] = "#" + section_id_map["services"]["id"]
                hero_sec["data"]["secondary_cta_text"] = "Ver servicios"
                hero_sec["data"]["secondary_cta_link"] = "#" + section_id_map["services"]["id"]
            elif benefits_sec:
                hero_sec["data"]["cta_secondary"] = "Saber más"
                hero_sec["data"]["cta_secondary_link"] = "#" + section_id_map["benefits"]["id"]
                hero_sec["data"]["secondary_cta_text"] = "Saber más"
                hero_sec["data"]["secondary_cta_link"] = "#" + section_id_map["benefits"]["id"]

            industry_lower = industry.lower()
            hero_stats_rules = rules.get("hero_stats") if rules else None
            if hero_stats_rules:
                matched = False
                for entry in hero_stats_rules:
                    if any(kw in industry_lower for kw in entry.get("keywords", [])):
                        hero_sec["data"]["stats"] = entry["stats"]
                        matched = True
                        break
                if not matched:
                    if team_sec:
                        members = team_sec["data"].get("items", team_sec["data"].get("members", []))
                        hero_sec["data"]["stats"] = [{"value": f"{len(members)}+", "label": "Profesionales"}, {"value": "5+", "label": "Años de experiencia"}]
                    else:
                        hero_sec["data"]["stats"] = []
            elif any(kw in industry_lower for kw in ["gimnasio", "fitness", "crossfit", "deporte", "box"]):
                hero_sec["data"]["stats"] = [
                    {"value": "500+", "label": "Socios activos"},
                    {"value": "10+", "label": "Años de experiencia"},
                    {"value": "20+", "label": "Clases semanales"},
                ]
            elif any(kw in industry_lower for kw in ["abogado", "juridico", "jurídico", "legal", "notario", "escribano"]):
                hero_sec["data"]["stats"] = [
                    {"value": "15+", "label": "Años de experiencia"},
                    {"value": "500+", "label": "Casos resueltos"},
                    {"value": "100%", "label": "Compromiso"},
                ]
            elif any(kw in industry_lower for kw in ["medico", "médico", "clinica", "clínica", "salud"]):
                hero_sec["data"]["stats"] = [
                    {"value": "1000+", "label": "Pacientes atendidos"},
                    {"value": "10+", "label": "Años de trayectoria"},
                    {"value": "5★", "label": "Calificación promedio"},
                ]
            elif team_sec:
                members = team_sec["data"].get("items", team_sec["data"].get("members", []))
                hero_sec["data"]["stats"] = [{"value": f"{len(members)}+", "label": "Profesionales"}, {"value": "5+", "label": "Años de experiencia"}]
            else:
                hero_sec["data"]["stats"] = []

        # Derive navigation_items with both id (for navbar_modern) and url (for new navbars)
        navigation_items = [
            {"id": s["id"], "label": s["label"], "url": "#" + s["id"]}
            for s in body_sections
            if s.get("id")
        ]

        # Select navbar and footer variants
        navbar_variant = select_variant("navbar", industry, rules) or "navbar_modern"
        footer_variant = select_variant("footer", industry, rules) or "footer_simple"

        # Alternate data-bg between sections (skip hero and navbar)
        for i, sec in enumerate(body_sections):
            if sec["type"] not in ("hero",):
                sec["data-bg"] = "alt" if i % 2 == 0 else "base"

        navbar_data = {
            "site_title": site_title,
            "brand": site_title,
            "logo_url": logo_url,
            "navigation_items": navigation_items,
            "whatsapp_number": whatsapp,
            "cta_label": "Contactar",
            "cta_link": "#contacto",
        }

        footer_data = {
            "site_title": site_title,
            "brand": site_title,
            "logo_url": logo_url,
            "tagline": content.get("meta_description", ""),
            "navigation_items": navigation_items,
            "email": content.get("email", ""),
            "phone": content.get("phone", ""),
            "address": content.get("address", ""),
            "whatsapp": whatsapp or "",
            "instagram": content.get("instagram", ""),
            "facebook": content.get("facebook", ""),
            "linkedin": content.get("linkedin", ""),
            "website": content.get("website", ""),
        }

        sections = [
            {
                "type": "navbar",
                "component": navbar_variant,
                "id": None,
                "label": None,
                "data": navbar_data,
            },
            *body_sections,
            {
                "type": "footer",
                "component": footer_variant,
                "id": None,
                "label": None,
                "data": footer_data,
            },
        ]

        page_spec = {
            "theme": theme,
            "assets": {
                "logo": logo_url,
                "favicon": favicon_url,
                "hero": hero_image_url,
                "gallery": assets.get("gallery", []),
                "team": assets.get("team", []),
            },
            "business_profile": business_profile,
            "pages": [{"name": "index", "sections": sections}],
            "blueprint_context": self._build_blueprint_context(blueprint) if blueprint else None,
        }

        save_artifact("page_spec.json", page_spec)
        return page_spec

    def _build_blueprint_context(self, blueprint: dict) -> dict:
        nav = blueprint.get("navigation") or {}
        return {
            "site_type": blueprint.get("site_type"),
            "navigation_mode": nav.get("mode"),
            "page_strategy": nav.get("mode"),
            "content_hierarchy": blueprint.get("content_hierarchy"),
            "cta_strategy": blueprint.get("cta_strategy"),
        }

    def _load_optional(self, artifact_name: str) -> dict:
        try:
            return load_artifact(artifact_name)
        except FileNotFoundError:
            return {}
