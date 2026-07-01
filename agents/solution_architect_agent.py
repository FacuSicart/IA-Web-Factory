import json
from pathlib import Path

from core.file_manager import load_artifact, save_artifact
from core.schemas import SolutionProfileSchema

_CAPABILITIES_PATH = Path("config/platform_capabilities.json")

_PLATFORM_SIGNALS: list[tuple[list[str], str, str]] = [
    (["woocommerce"], "wordpress", "woocommerce"),
    (["wordpress"], "wordpress", "wordpress"),
    (["shopify"], "shopify", "shopify"),
    (["nextjs", "next.js", "next js"], "nodejs", "nextjs"),
    (["react app", "vue app", "angular app"], "nodejs", "nextjs"),
]

_REQUESTED_SOLUTION_TYPES = {
    "one_page", "multi_page", "institutional_site", "ecommerce", "booking",
    "membership", "portfolio", "blog", "dashboard", "api", "unknown",
}

_ECOMMERCE_SIGNALS = [
    "carrito", "cart", "tienda", "shop", "store", "ecommerce", "e-commerce",
    "vender", "sell", "comprar", "buy", "woocommerce", "shopify",
    "producto", "product", "pago", "payment",
]
_BOOKING_SIGNALS = ["reserva", "booking", "turno", "cita", "appointment", "agenda"]
_MEMBERSHIP_SIGNALS = ["membresia", "membership", "suscripcion", "login", "registro"]
_BLOG_SIGNALS = ["blog", "articulo", "noticias", "post"]
_PORTFOLIO_SIGNALS = ["portfolio", "portafolio", "galeria de proyectos", "galeria de trabajos"]
_MAP_SIGNALS = [
    "ubicacion", "ubicados", "donde estamos", "direccion", "mapa",
    "maps", "google maps", "location", "address", "find us",
]

_TECH_BUILDER_REASONS = {
    "woocommerce": (
        "E-commerce requiere catalogo de productos, pagos y gestion de inventario. "
        "WooCommerce sobre WordPress es el estandar para pequenas y medianas tiendas."
    ),
    "wordpress": (
        "Sitio que requiere gestion de contenido administrable. "
        "WordPress ofrece CMS robusto con bajo costo de mantenimiento."
    ),
    "nextjs": (
        "Solucion con autenticacion, roles o interfaces dinamicas. "
        "Next.js ofrece SSR, API routes y gestion de sesiones de forma eficiente."
    ),
    "html_onepage": (
        "Sitio de presentacion. "
        "HTML estatico con CSS/JS es la solucion mas eficiente y rapida de implementar."
    ),
    "shopify": (
        "E-commerce con alta escala o catalogo complejo. "
        "Shopify gestiona pagos, stock y logistica de forma nativa."
    ),
}

_PAGE_ESTIMATES: dict[str, int] = {
    "one_page": 1,
    "portfolio": 1,
    "blog": 10,
    "ecommerce": 20,
    "booking": 5,
    "membership": 6,
    "institutional_site": 5,
    "dashboard": 8,
    "api": 3,
    "unknown": 1,
}


class SolutionArchitectAgent:
    def run(self) -> dict:
        project = load_artifact("project.json")
        business_profile = self._load_optional("business_profile.json")
        assets = self._load_optional("assets.json")
        capabilities = self._load_capabilities()

        profile = self._resolve(project, business_profile, assets, capabilities)
        validated = SolutionProfileSchema(**profile)
        data = validated.model_dump()
        save_artifact("solution_profile.json", data)
        return data

    def _resolve(self, project: dict, business_profile: dict, assets: dict, capabilities: dict) -> dict:
        desired = self._normalize(project.get("desired_style") or "")
        goal = self._normalize(project.get("main_goal") or "")
        features = [self._normalize(f) for f in (project.get("requested_features") or [])]
        industry = project.get("industry") or ""
        site_type = project.get("site_type") or ""
        full_text = f"{desired} {goal} {' '.join(features)}"

        asset_signals = self._analyze_assets(assets)
        requested_platform, requested_builder = self._detect_requested_platform(full_text)
        requested_solution_type = self._detect_requested_solution_type(site_type, full_text, requested_builder)
        solution_type = self._infer_solution_type(site_type, full_text, requested_builder, industry, asset_signals)
        page_strategy = self._infer_page_strategy(solution_type)
        required_caps = self._infer_capabilities(business_profile, full_text, solution_type, asset_signals)
        complexity = self._infer_complexity(solution_type, required_caps, page_strategy)
        tech_rec = self._recommend_technical(solution_type, required_caps, requested_builder)
        delivery_rec, support_level, supported_now, can_preview = self._recommend_delivery(
            tech_rec["builder"], capabilities
        )
        decision_source = self._determine_decision_source(requested_builder, tech_rec["builder"])
        reasoning = self._build_reasoning(
            requested_builder, tech_rec, delivery_rec, support_level, solution_type, asset_signals
        )
        warnings = self._build_warnings(requested_builder, delivery_rec["builder"], support_level, asset_signals)
        questions = self._build_questions(project, business_profile, solution_type, required_caps, asset_signals)
        future_builders = self._infer_future_builders(solution_type, required_caps, asset_signals)

        return {
            "solution_type": solution_type,
            "requested_solution_type": requested_solution_type,
            "requested_platform": requested_platform,
            "requested_builder": requested_builder,
            "recommended_solution_type": solution_type,
            "technical_recommendation": tech_rec,
            "delivery_recommendation": delivery_rec,
            "fallback_builder": "html_onepage",
            "decision_source": decision_source,
            "support_level": support_level,
            "supported_now": supported_now,
            "can_generate_preview": can_preview,
            "complexity": complexity,
            "page_strategy": page_strategy,
            "required_capabilities": required_caps,
            "architecture_reasoning": reasoning,
            "warnings": warnings,
            "open_questions": questions,
            "future_builders": future_builders,
        }

    def _normalize(self, text: str) -> str:
        replacements = {
            "á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u",
            "Á": "a", "É": "e", "Í": "i", "Ó": "o", "Ú": "u",
            "ñ": "n", "Ñ": "n",
        }
        normalized = text
        for src, dest in replacements.items():
            normalized = normalized.replace(src, dest)
        return normalized.lower()

    def _detect_requested_platform(self, text: str) -> tuple[str | None, str | None]:
        text = self._normalize(text)
        for keywords, platform, builder in _PLATFORM_SIGNALS:
            if any(kw in text for kw in keywords):
                return platform, builder
        return None, None

    def _detect_requested_solution_type(
        self, site_type: str, text: str, requested_builder: str | None = None
    ) -> str | None:
        text = self._normalize(text)
        if requested_builder in ("woocommerce", "shopify") or any(s in text for s in _ECOMMERCE_SIGNALS):
            return "ecommerce"
        if any(s in text for s in _BOOKING_SIGNALS):
            return "booking"
        if any(s in text for s in _MEMBERSHIP_SIGNALS):
            return "membership"
        if any(s in text for s in _BLOG_SIGNALS):
            return "blog"
        if any(s in text for s in _PORTFOLIO_SIGNALS):
            return "portfolio"
        site_type_map = {
            "one_page": "one_page",
            "landing": "one_page",
            "institutional": "institutional_site",
            "ecommerce": "ecommerce",
            "multi_page": "multi_page",
        }
        value = site_type_map.get(site_type)
        return value if value in _REQUESTED_SOLUTION_TYPES else None

    def _analyze_assets(self, assets: dict) -> dict:
        all_assets = list(assets.get("all") or [])
        gallery = list(assets.get("gallery") or [])
        team = list(assets.get("team") or [])
        other = list(assets.get("other") or [])
        paths = [self._normalize(str(p).replace("\\", "/")) for p in [*all_assets, *gallery, *team, *other]]

        has_products = any("/products/" in p or "/productos/" in p or "product" in p or "producto" in p for p in paths)
        has_gallery = bool(gallery) or any("/gallery/" in p or "/galeria/" in p for p in paths)
        has_team = bool(team) or any("/team/" in p or "/equipo/" in p or "/staff/" in p for p in paths)
        has_logo = bool(assets.get("logo"))
        has_favicon = bool(assets.get("favicon"))
        has_brand_manual = any(
            any(token in p for token in ("manual", "brand", "marca", "guideline", "palette", "paleta"))
            for p in paths
        )

        return {
            "asset_count": len(set(paths)),
            "has_products": has_products,
            "has_gallery": has_gallery,
            "has_team": has_team,
            "has_existing_brand": bool(has_logo or has_favicon or has_brand_manual),
            "has_logo": has_logo,
            "has_favicon": has_favicon,
            "has_brand_manual": has_brand_manual,
        }

    def _infer_solution_type(
        self,
        site_type: str,
        text: str,
        requested_builder: str | None,
        industry: str,
        asset_signals: dict | None = None,
    ) -> str:
        text = self._normalize(text)
        asset_signals = asset_signals or {}
        if requested_builder in ("woocommerce", "shopify") or any(s in text for s in _ECOMMERCE_SIGNALS):
            return "ecommerce"
        if asset_signals.get("has_products"):
            return "ecommerce"
        if any(s in text for s in _BOOKING_SIGNALS):
            return "booking"
        if any(s in text for s in _MEMBERSHIP_SIGNALS):
            return "membership"
        if any(s in text for s in _BLOG_SIGNALS):
            return "blog"
        if any(s in text for s in _PORTFOLIO_SIGNALS):
            return "portfolio"
        if site_type == "institutional" or industry in ("lawyer", "corporate", "medical"):
            return "institutional_site"
        if site_type in ("one_page", "landing"):
            return "one_page"
        return "one_page"

    def _infer_page_strategy(self, solution_type: str) -> dict:
        single_page_types = {"one_page", "portfolio"}
        mode = "single_page" if solution_type in single_page_types else "multi_page"
        return {"mode": mode, "estimated_pages": _PAGE_ESTIMATES.get(solution_type, 1)}

    def _infer_capabilities(
        self,
        business_profile: dict,
        text: str,
        solution_type: str,
        asset_signals: dict | None = None,
    ) -> dict:
        text = self._normalize(text)
        asset_signals = asset_signals or {}
        contact = business_profile.get("contact", {})
        caps = {
            "cms": False,
            "authentication": False,
            "roles": False,
            "payments": False,
            "inventory": False,
            "products": bool(asset_signals.get("has_products")),
            "orders": False,
            "booking": False,
            "blog": False,
            "contact_form": True,
            "whatsapp": bool(contact.get("whatsapp")),
            "maps": bool(contact.get("address") or contact.get("google_maps") or any(s in text for s in _MAP_SIGNALS)),
            "analytics": any(s in text for s in ["analytics", "estadisticas", "metricas"]),
        }

        if solution_type == "ecommerce":
            caps.update({"products": True, "payments": True, "inventory": True, "orders": True, "cms": True})
        if solution_type == "booking" or any(s in text for s in _BOOKING_SIGNALS):
            caps["booking"] = True
        if solution_type == "blog":
            caps.update({"blog": True, "cms": True})
        if solution_type in ("membership", "dashboard") or any(s in text for s in ["login", "registro"]):
            caps["authentication"] = True
        if any(s in text for s in ["roles", "moderador", "permisos"]):
            caps["roles"] = True
        if any(s in text for s in ["cms", "administrar contenido", "panel de contenido"]):
            caps["cms"] = True
        if any(s in text for s in ["mercadopago", "pago online", "cobrar online"]):
            caps["payments"] = True

        return caps

    def _infer_complexity(self, solution_type: str, caps: dict, page_strategy: dict) -> str:
        active_caps = sum(1 for v in caps.values() if v)
        if solution_type in ("ecommerce", "membership", "dashboard"):
            return "enterprise" if active_caps > 7 else "high"
        if page_strategy["mode"] == "multi_page" or active_caps > 4:
            return "medium"
        return "low"

    def _recommend_technical(
        self, solution_type: str, caps: dict, requested_builder: str | None
    ) -> dict:
        if requested_builder:
            platform_map = {
                "woocommerce": "wordpress",
                "wordpress": "wordpress",
                "shopify": "shopify",
                "nextjs": "nodejs",
            }
            platform = platform_map.get(requested_builder, "unknown")
            reason = f"Cliente especifico expl\u00edcitamente el uso de {requested_builder}."
            return {"platform": platform, "builder": requested_builder, "reason": reason}

        if solution_type == "ecommerce":
            builder = "woocommerce"
            platform = "wordpress"
        elif solution_type in ("membership", "dashboard") or caps.get("authentication"):
            builder = "nextjs"
            platform = "nodejs"
        elif solution_type in ("institutional_site", "blog") or caps.get("cms"):
            builder = "wordpress"
            platform = "wordpress"
        else:
            builder = "html_onepage"
            platform = "html"

        return {
            "platform": platform,
            "builder": builder,
            "reason": _TECH_BUILDER_REASONS.get(builder, f"Solucion recomendada para {solution_type}."),
        }

    def _recommend_delivery(
        self, technical_builder: str, capabilities: dict
    ) -> tuple[dict, str, bool, bool]:
        builders = capabilities.get("builders", {})
        info = builders.get(technical_builder, {})

        if info.get("available", False):
            return (
                {"builder": technical_builder, "reason": f"{technical_builder} esta disponible en AI Web Factory."},
                info.get("support_level", "native"),
                True,
                True,
            )

        reason = (
            f"{technical_builder} no esta disponible en AI Web Factory. "
            "Se genera una preview HTML estatica hasta que el Builder este listo."
        )
        return (
            {"builder": "html_onepage", "reason": reason},
            "preview",
            False,
            True,
        )

    def _determine_decision_source(
        self, requested_builder: str | None, tech_builder: str
    ) -> str:
        if not requested_builder:
            return "system_recommendation"
        if requested_builder == tech_builder:
            return "client_explicit"
        return "hybrid"

    def _build_reasoning(
        self,
        requested_builder: str | None,
        tech_rec: dict,
        delivery_rec: dict,
        support_level: str,
        solution_type: str,
        asset_signals: dict,
    ) -> list[str]:
        lines = []
        if requested_builder:
            lines.append(f"El cliente especifico explicitamente el uso de {requested_builder}.")
        lines.append(f"El tipo de solucion requerida es: {solution_type}.")
        if asset_signals.get("asset_count"):
            lines.append(f"Se detectaron {asset_signals['asset_count']} asset(s) del cliente para enriquecer la arquitectura.")
        if asset_signals.get("has_existing_brand"):
            lines.append("Los assets incluyen senales de marca existente (logo, favicon o manual/paleta).")
        if asset_signals.get("has_products"):
            lines.append("La estructura de assets incluye productos/catalogo, por eso se considera capacidad de productos.")
        if asset_signals.get("has_gallery"):
            lines.append("La estructura de assets incluye galeria; conviene contemplar una seccion visual dedicada.")
        if asset_signals.get("has_team"):
            lines.append("La estructura de assets incluye equipo/staff; conviene contemplar una seccion Team.")

        if tech_rec["builder"] != delivery_rec["builder"]:
            lines.append(
                f"La solucion tecnica ideal es {tech_rec['builder']} ({tech_rec['reason']})"
            )
            lines.append(
                f"AI Web Factory entrega actualmente usando {delivery_rec['builder']}. "
                f"Nivel de soporte actual: {support_level}."
            )
        else:
            lines.append(
                f"AI Web Factory puede entregar la solucion recomendada ({tech_rec['builder']}) de forma nativa."
            )
        return lines

    def _build_warnings(
        self, requested_builder: str | None, delivery_builder: str, support_level: str, asset_signals: dict
    ) -> list[str]:
        warnings = []
        if requested_builder and requested_builder != delivery_builder:
            warnings.append(
                f"El Builder '{requested_builder}' no esta disponible actualmente. "
                "Se generara una preview HTML estatica."
            )
        if support_level in ("preview", "unsupported"):
            warnings.append(
                "La solucion entregada es una aproximacion visual. "
                "No incluye las funcionalidades del Builder solicitado."
            )
        if asset_signals.get("has_products") and delivery_builder == "html_onepage":
            warnings.append("Hay assets de productos/catalogo, pero el builder actual solo genera una preview estatica.")
        return warnings

    def _build_questions(
        self,
        project: dict,
        business_profile: dict,
        solution_type: str,
        caps: dict,
        asset_signals: dict,
    ) -> list[str]:
        questions = []
        contact = business_profile.get("contact", {})

        if solution_type == "ecommerce":
            questions += [
                "Cuantos productos tiene el catalogo?",
                "Se requiere integracion con sistema de pagos? Cual?",
                "Los productos son fisicos o digitales?",
            ]
        if caps.get("booking"):
            questions += [
                "Cuantos tipos de servicio existen para reservar?",
                "Se requiere confirmacion manual o automatica?",
            ]
        if asset_signals.get("has_gallery"):
            questions.append("Que imagenes de la galeria deben destacarse primero?")
        if asset_signals.get("has_team"):
            questions.append("Que nombres, roles y bios corresponden a los assets del equipo?")
        if asset_signals.get("has_existing_brand"):
            questions.append("Existe una guia de marca formal que debamos respetar?")
        if not contact.get("whatsapp"):
            questions.append("Cual es el numero de WhatsApp del negocio?")
        if not contact.get("address"):
            questions.append("Cual es la direccion fisica del negocio?")

        for item in project.get("missing_info") or []:
            candidate = f"Informacion faltante del brief: {item}"
            if candidate not in questions:
                questions.append(candidate)

        return questions

    def _infer_future_builders(self, solution_type: str, caps: dict, asset_signals: dict | None = None) -> list[str]:
        asset_signals = asset_signals or {}
        builders: list[str] = []
        if solution_type == "ecommerce" or asset_signals.get("has_products"):
            builders += ["woocommerce", "shopify"]
        if solution_type in ("institutional_site", "blog") or (caps.get("cms") and solution_type != "ecommerce"):
            builders.append("wordpress")
        if solution_type in ("membership", "dashboard") or caps.get("authentication"):
            builders.append("nextjs")
        seen: set[str] = set()
        return [b for b in builders if not (b in seen or seen.add(b))]

    def _load_optional(self, name: str) -> dict:
        try:
            return load_artifact(name)
        except FileNotFoundError:
            return {}

    def _load_capabilities(self) -> dict:
        if _CAPABILITIES_PATH.exists():
            try:
                return json.loads(_CAPABILITIES_PATH.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {"builders": {"html_onepage": {"available": True, "support_level": "native"}}}
