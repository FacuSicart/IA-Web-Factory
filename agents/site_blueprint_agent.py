from core.file_manager import load_artifact, save_artifact
from core.schemas import SiteBlueprintSchema


_PRODUCT_PATH_SIGNALS = ("/products/", "/productos/", "product", "producto", "catalog")
_GALLERY_PATH_SIGNALS = ("/gallery/", "/galeria/", "gallery", "galeria")
_TEAM_PATH_SIGNALS = ("/team/", "/equipo/", "/staff/", "team", "equipo", "staff")
_BRAND_PATH_SIGNALS = ("manual", "brand", "marca", "guideline", "palette", "paleta")

_FUNNEL_STAGE_MAP: dict[str, str] = {
    "hero": "awareness",
    "intro": "awareness",
    "overview": "awareness",
    "servicios": "interest",
    "services": "interest",
    "beneficios": "interest",
    "benefits": "interest",
    "features": "interest",
    "caracteristicas": "interest",
    "galeria": "interest",
    "gallery": "interest",
    "horarios": "interest",
    "schedule": "interest",
    "faq": "interest",
    "preguntas-frecuentes": "interest",
    "preguntas_frecuentes": "interest",
    "planes": "desire",
    "plans": "desire",
    "pricing": "desire",
    "precios": "desire",
    "catalog": "desire",
    "catalogo": "desire",
    "products": "desire",
    "productos": "desire",
    "booking": "desire",
    "availability": "desire",
    "contacto": "action",
    "contact": "action",
    "cta": "action",
    "ubicacion": "action",
    "location": "action",
    "testimonios": "trust",
    "testimonials": "trust",
    "reviews": "trust",
    "equipo": "trust",
    "team": "trust",
    "staff": "trust",
    "nosotros": "trust",
    "about": "trust",
    "sobre-nosotros": "trust",
    "sobre_nosotros": "trust",
    "footer": "supporting",
}

_VISUAL_WEIGHT_MAP: dict[str, str] = {
    "hero": "primary",
    "intro": "supporting",
    "overview": "secondary",
    "servicios": "secondary",
    "services": "secondary",
    "beneficios": "secondary",
    "benefits": "secondary",
    "features": "secondary",
    "caracteristicas": "secondary",
    "galeria": "supporting",
    "gallery": "supporting",
    "horarios": "supporting",
    "schedule": "supporting",
    "faq": "supporting",
    "preguntas-frecuentes": "supporting",
    "preguntas_frecuentes": "supporting",
    "planes": "primary",
    "plans": "primary",
    "pricing": "primary",
    "precios": "primary",
    "catalog": "primary",
    "catalogo": "primary",
    "products": "primary",
    "productos": "primary",
    "booking": "primary",
    "availability": "secondary",
    "contacto": "primary",
    "contact": "primary",
    "cta": "primary",
    "ubicacion": "supporting",
    "location": "supporting",
    "testimonios": "secondary",
    "testimonials": "secondary",
    "reviews": "secondary",
    "equipo": "secondary",
    "team": "secondary",
    "staff": "secondary",
    "nosotros": "secondary",
    "about": "secondary",
    "sobre-nosotros": "secondary",
    "sobre_nosotros": "secondary",
    "footer": "supporting",
}

_SECTION_LABELS: dict[str, str] = {
    "hero": "Hero",
    "intro": "Introducción",
    "overview": "Introducción",
    "servicios": "Servicios",
    "services": "Servicios",
    "beneficios": "Beneficios",
    "benefits": "Beneficios",
    "features": "Características",
    "caracteristicas": "Características",
    "galeria": "Galería",
    "gallery": "Galería",
    "horarios": "Horarios",
    "schedule": "Horarios",
    "faq": "Preguntas Frecuentes",
    "preguntas-frecuentes": "Preguntas Frecuentes",
    "preguntas_frecuentes": "Preguntas Frecuentes",
    "planes": "Planes",
    "plans": "Planes",
    "pricing": "Precios",
    "precios": "Precios",
    "catalog": "Catálogo",
    "catalogo": "Catálogo",
    "products": "Productos",
    "productos": "Productos",
    "booking": "Reservas",
    "availability": "Disponibilidad",
    "contacto": "Contacto",
    "contact": "Contacto",
    "cta": "Llamada a la Acción",
    "ubicacion": "Ubicación",
    "location": "Ubicación",
    "testimonios": "Testimonios",
    "testimonials": "Testimonios",
    "reviews": "Reseñas",
    "equipo": "Equipo",
    "team": "Equipo",
    "staff": "Personal",
    "nosotros": "Nosotros",
    "about": "Sobre Nosotros",
    "sobre-nosotros": "Sobre Nosotros",
    "sobre_nosotros": "Sobre Nosotros",
    "footer": "Pie de Página",
}


class SiteBlueprintAgent:
    def run(self) -> dict:
        project = load_artifact("project.json")
        business_profile = self._load_optional("business_profile.json")
        assets = self._load_optional("assets.json")
        solution_profile = self._load_optional("solution_profile.json")
        branding = self._load_optional("branding.json")

        blueprint = self._build(project, business_profile, assets, solution_profile, branding)
        validated = SiteBlueprintSchema(**blueprint)
        data = validated.model_dump()
        save_artifact("site_blueprint.json", data)
        return data

    def _build(
        self,
        project: dict,
        business_profile: dict,
        assets: dict,
        solution_profile: dict,
        branding: dict,
    ) -> dict:
        asset_signals = self._analyze_assets(assets)
        site_type = solution_profile.get("solution_type") or project.get("site_type") or "unknown"
        page_strategy = solution_profile.get("page_strategy") or {}
        mode = page_strategy.get("mode") or self._infer_mode(site_type, project)
        sections = self._requested_sections(project)
        capabilities = solution_profile.get("required_capabilities") or {}

        cta_strategy = self._infer_cta_strategy(site_type, project, business_profile, capabilities)
        hierarchy = self._infer_content_hierarchy(site_type, sections, capabilities, asset_signals)
        future_sections = self._infer_future_sections(site_type, sections, capabilities, asset_signals)
        pages = self._infer_pages(site_type, mode, sections, capabilities, asset_signals, cta_strategy)

        return {
            "site_type": site_type,
            "navigation": {
                "mode": mode,
                "menu_style": "anchor_menu" if mode == "single_page" else "hierarchical_menu",
                "estimated_depth": 1 if mode == "single_page" else min(3, max(2, len(pages))),
            },
            "pages": pages,
            "page_relationships": self._infer_page_relationships(pages),
            "content_hierarchy": hierarchy,
            "cta_strategy": cta_strategy,
            "content_distribution": self._infer_content_distribution(mode, hierarchy, pages),
            "future_sections": future_sections,
            "architecture_reasoning": self._build_reasoning(
                site_type, mode, asset_signals, solution_profile, branding
            ),
            "warnings": self._build_warnings(mode, site_type, solution_profile),
            "open_questions": self._build_open_questions(solution_profile, asset_signals),
        }

    def _infer_mode(self, site_type: str, project: dict) -> str:
        if site_type in ("one_page", "portfolio"):
            return "single_page"
        if project.get("site_type") in ("one_page", "landing"):
            return "single_page"
        return "multi_page"

    def _requested_sections(self, project: dict) -> list[str]:
        sections = [self._slugify(section) for section in project.get("requested_sections") or []]
        return self._unique(sections or ["hero", "services", "contact"])

    def _infer_cta_strategy(
        self,
        site_type: str,
        project: dict,
        business_profile: dict,
        capabilities: dict,
    ) -> dict:
        goal_text = self._normalize(project.get("main_goal") or "")
        contact = business_profile.get("contact") or {}

        if site_type == "ecommerce" or capabilities.get("payments") or capabilities.get("products"):
            objective = "purchase"
            primary_cta = "Ver catalogo"
        elif site_type == "booking" or capabilities.get("booking"):
            objective = "booking"
            primary_cta = "Reservar turno"
        elif "newsletter" in goal_text:
            objective = "newsletter"
            primary_cta = "Suscribirme"
        elif "consulta" in goal_text or "lead" in goal_text or capabilities.get("contact_form"):
            objective = "lead_generation"
            primary_cta = "Solicitar consulta"
        else:
            objective = "contact"
            primary_cta = "Contactar"

        secondary_ctas = ["Ver servicios"]
        if contact.get("whatsapp") or capabilities.get("whatsapp"):
            secondary_ctas.append("Contactar por WhatsApp")
        if capabilities.get("maps") or contact.get("address") or contact.get("google_maps"):
            secondary_ctas.append("Ver ubicacion")

        return {
            "objective": objective,
            "primary_cta": primary_cta,
            "secondary_ctas": self._unique(secondary_ctas),
            "distribution": "home_primary" if site_type in ("one_page", "portfolio") else "home_and_conversion_pages",
        }

    def _infer_content_hierarchy(
        self,
        site_type: str,
        sections: list[str],
        capabilities: dict,
        asset_signals: dict,
    ) -> dict:
        primary = ["hero"]
        if site_type == "ecommerce" or capabilities.get("products") or asset_signals["has_products"]:
            primary.append("products")
        elif capabilities.get("booking"):
            primary.append("booking")
        else:
            primary.append("services")
        primary.append("cta")

        secondary = []
        for section in sections:
            if section not in primary and section not in ("contact", "privacy", "cookies", "legal"):
                secondary.append(section)
        if asset_signals["has_gallery"]:
            secondary.append("gallery")
        if asset_signals["has_team"]:
            secondary.append("team")
        if capabilities.get("maps"):
            secondary.append("location")
        if "faq" in sections or "preguntas-frecuentes" in sections:
            secondary.append("faq")

        tertiary = ["contact"]
        if capabilities.get("blog"):
            tertiary.append("blog")
        tertiary += ["privacy", "cookies"]

        return {
            "primary": self._unique(primary),
            "secondary": self._unique(secondary),
            "tertiary": self._unique(tertiary),
        }

    def _infer_future_sections(
        self,
        site_type: str,
        sections: list[str],
        capabilities: dict,
        asset_signals: dict,
    ) -> list[str]:
        future = []
        if site_type == "ecommerce" or capabilities.get("products") or asset_signals["has_products"]:
            future.append("catalog")
        if asset_signals["has_gallery"]:
            future.append("gallery")
        if asset_signals["has_team"]:
            future.append("team")
        if capabilities.get("blog") or site_type == "blog":
            future.append("blog")
        if capabilities.get("booking"):
            future.append("booking")
        for section in sections:
            if section not in ("hero", "services", "contact", "cta"):
                future.append(section)
        return self._unique(future)

    def _build_section_enrichment(self, section_id: str) -> dict:
        """Enrich a section ID with funnel stage, visual weight, and display label."""
        return {
            "id": section_id,
            "label": _SECTION_LABELS.get(section_id) or section_id.replace("-", " ").replace("_", " ").title(),
            "funnel_stage": _FUNNEL_STAGE_MAP.get(section_id, "interest"),
            "visual_weight": _VISUAL_WEIGHT_MAP.get(section_id, "secondary"),
        }

    def _infer_pages(
        self,
        site_type: str,
        mode: str,
        sections: list[str],
        capabilities: dict,
        asset_signals: dict,
        cta_strategy: dict,
    ) -> list[dict]:
        home_section_ids = self._unique(["hero", *sections, "cta"])
        pages = [{
            "slug": "/",
            "title": "Inicio",
            "purpose": "landing" if mode == "single_page" else "hub",
            "goal": cta_strategy["objective"],
            "priority": 1,
            "estimated_sections": [self._build_section_enrichment(s) for s in home_section_ids],
            "future_components": [],
        }]

        if mode == "single_page":
            return pages

        candidates: list[tuple[str, str, str, str, list[str]]] = []
        if site_type == "ecommerce" or capabilities.get("products") or asset_signals["has_products"]:
            candidates.append(("/catalogo", "Catalogo", "catalog", "purchase", ["products", "filters", "cta"]))
        if capabilities.get("booking") or site_type == "booking":
            candidates.append(("/reservas", "Reservas", "booking", "booking", ["services", "availability", "cta"]))
        if site_type in ("institutional_site", "multi_page", "booking") or len(sections) > 4:
            candidates.append(("/servicios", "Servicios", "services", "lead_generation", ["services", "cta"]))
        if asset_signals["has_team"] or "team" in sections or "equipo" in sections:
            candidates.append(("/equipo", "Equipo", "trust", "lead_generation", ["team", "cta"]))
        if asset_signals["has_gallery"] or "gallery" in sections or "galeria" in sections:
            candidates.append(("/galeria", "Galeria", "proof", "lead_generation", ["gallery", "cta"]))
        if capabilities.get("blog") or site_type == "blog":
            candidates.append(("/blog", "Blog", "content", "newsletter", ["posts", "newsletter"]))
        candidates.append(("/contacto", "Contacto", "contact", "contact", ["contact", "location", "cta"]))

        for index, (slug, title, purpose, goal, section_ids) in enumerate(candidates, start=2):
            pages.append({
                "slug": slug,
                "title": title,
                "purpose": purpose,
                "goal": goal,
                "priority": index,
                "estimated_sections": [self._build_section_enrichment(s) for s in section_ids],
                "future_components": [],
            })
        return pages

    def _infer_page_relationships(self, pages: list[dict]) -> list[dict]:
        relationships = []
        for page in pages:
            if page["slug"] == "/":
                continue
            relationships.append({
                "from_page": "/",
                "to_page": page["slug"],
                "relationship": "primary_navigation",
                "reason": f"{page['title']} extiende el objetivo conceptual de Home.",
            })
        return relationships

    def _infer_content_distribution(self, mode: str, hierarchy: dict, pages: list[dict]) -> dict:
        if mode == "single_page":
            return {
                "home": self._unique(hierarchy["primary"] + hierarchy["secondary"] + hierarchy["tertiary"]),
                "separate_pages": [],
                "shared_sections": ["cta", "contact"],
                "deferred": [],
            }

        separate_pages = [page["slug"] for page in pages if page["slug"] != "/"]
        return {
            "home": self._unique(["hero", "overview", "cta"]),
            "separate_pages": separate_pages,
            "shared_sections": ["cta", "contact"],
            "deferred": ["privacy", "cookies"],
        }

    def _build_reasoning(
        self,
        site_type: str,
        mode: str,
        asset_signals: dict,
        solution_profile: dict,
        branding: dict,
    ) -> list[str]:
        reasoning = [
            f"Blueprint derivado de solution_profile: site_type={site_type}, mode={mode}.",
            "El blueprint modela estructura logica del sitio, no HTML ni componentes.",
        ]
        if asset_signals["asset_count"]:
            reasoning.append(f"Assets disponibles considerados como metadata: {asset_signals['asset_count']}.")
        if asset_signals["has_products"]:
            reasoning.append("La estructura de assets sugiere catalogo/productos.")
        if asset_signals["has_gallery"]:
            reasoning.append("La estructura de assets sugiere una galeria futura.")
        if asset_signals["has_team"]:
            reasoning.append("La estructura de assets sugiere una seccion o pagina de equipo.")
        if asset_signals["has_existing_brand"] or branding:
            reasoning.append("Hay senales de identidad de marca para preservar en fases visuales.")
        for item in solution_profile.get("architecture_reasoning") or []:
            reasoning.append(f"SolutionArchitect: {item}")
        return self._unique(reasoning)

    def _build_warnings(self, mode: str, site_type: str, solution_profile: dict) -> list[str]:
        warnings = list(solution_profile.get("warnings") or [])
        delivery = solution_profile.get("delivery_recommendation") or {}
        if mode == "multi_page":
            warnings.append("El blueprint puede modelar multipagina, pero el builder actual sigue generando la salida vigente.")
        if site_type == "ecommerce" and delivery.get("builder") == "html_onepage":
            warnings.append("Catalogo/ecommerce queda modelado conceptualmente; no se implementa compra ni catalogo real en esta fase.")
        return self._unique(warnings)

    def _build_open_questions(self, solution_profile: dict, asset_signals: dict) -> list[str]:
        questions = list(solution_profile.get("open_questions") or [])
        if asset_signals["has_products"]:
            questions.append("Que categorias y atributos debe tener el catalogo?")
        if asset_signals["has_gallery"]:
            questions.append("Que criterio de orden debe usar la galeria?")
        if asset_signals["has_team"]:
            questions.append("Que integrantes del equipo deben mostrarse y con que rol?")
        if asset_signals["has_existing_brand"]:
            questions.append("La identidad visual existente debe prevalecer sobre recomendaciones del sistema?")
        return self._unique(questions)

    def _analyze_assets(self, assets: dict) -> dict:
        gallery = list(assets.get("gallery") or [])
        team = list(assets.get("team") or [])
        other = list(assets.get("other") or [])
        all_assets = list(assets.get("all") or [])
        paths = [self._normalize_path(path) for path in [*gallery, *team, *other, *all_assets]]

        return {
            "asset_count": len(set(paths)),
            "has_products": any(self._path_has(path, _PRODUCT_PATH_SIGNALS) for path in paths),
            "has_gallery": bool(gallery) or any(self._path_has(path, _GALLERY_PATH_SIGNALS) for path in paths),
            "has_team": bool(team) or any(self._path_has(path, _TEAM_PATH_SIGNALS) for path in paths),
            "has_existing_brand": bool(assets.get("logo") or assets.get("favicon")) or any(
                self._path_has(path, _BRAND_PATH_SIGNALS) for path in paths
            ),
        }

    def _load_optional(self, name: str) -> dict:
        try:
            return load_artifact(name)
        except FileNotFoundError:
            return {}

    def _path_has(self, path: str, signals: tuple[str, ...]) -> bool:
        return any(signal in path for signal in signals)

    def _normalize_path(self, value: object) -> str:
        return self._normalize(str(value).replace("\\", "/"))

    def _normalize(self, text: str) -> str:
        replacements = {
            "á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u",
            "Á": "a", "É": "e", "Í": "i", "Ó": "o", "Ú": "u",
            "ñ": "n", "Ñ": "n",
        }
        normalized = str(text)
        for src, dest in replacements.items():
            normalized = normalized.replace(src, dest)
        return normalized.lower()

    def _slugify(self, value: str) -> str:
        normalized = self._normalize(value).strip()
        return "-".join(part for part in normalized.replace("_", " ").split() if part)

    def _unique(self, values: list[str]) -> list[str]:
        seen: set[str] = set()
        output: list[str] = []
        for value in values:
            if value and value not in seen:
                output.append(value)
                seen.add(value)
        return output
