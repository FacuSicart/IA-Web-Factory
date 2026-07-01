"""
ArtDirectorAgent — evaluates the generated proposal from an art direction,
composition, visual communication, hierarchy, conversion, and business coherence
perspective.

This agent is read-only: it produces art_direction.json but does NOT modify
any existing artifact. It is fully deterministic (no LLM required).
"""

from core.file_manager import load_artifact, save_artifact
from core.schemas import ArtDirectionSchema


EVALUATED_ARTIFACTS = [
    "solution_profile.json",
    "site_blueprint.json",
    "functional_spec.json",
    "layout.json",
    "branding.json",
    "content.json",
    "page_spec.json",
]

_AREA_TO_DIMS: dict[str, list[str]] = {
    "strategy":        ["strategic_alignment"],
    "conversion":      ["conversion_clarity", "strategic_alignment"],
    "hierarchy":       ["content_hierarchy"],
    "structure":       ["content_hierarchy"],
    "visual_identity": ["visual_identity_fit"],
    "components":      ["component_fit"],
    "assets":          ["asset_usage"],
    "copy":            ["conversion_clarity"],
    "accessibility":   ["consistency"],
    "consistency":     ["consistency"],
}

_SEVERITY_PENALTY: dict[str, int] = {
    "critical": 25,
    "high":     15,
    "medium":    8,
    "low":       3,
}

_ISSUE_TO_REC_TYPE: dict[str, str] = {
    "strategy":        "content_distribution",
    "conversion":      "cta",
    "hierarchy":       "layout",
    "structure":       "layout",
    "visual_identity": "visual_identity",
    "components":      "component_selection",
    "assets":          "asset_usage",
    "copy":            "copy",
    "accessibility":   "accessibility",
    "consistency":     "visual_identity",
}


def _issue(severity: str, area: str, target: str, problem: str,
           evidence: str, recommendation: str, related: list[str]) -> dict:
    return {
        "severity": severity,
        "area": area,
        "target": target,
        "problem": problem,
        "evidence": evidence,
        "recommendation": recommendation,
        "related_artifacts": related,
    }


class ArtDirectorAgent:
    def run(self) -> dict:
        project         = self._load_optional("project.json")
        assets          = self._load_optional("assets.json")
        solution        = self._load_optional("solution_profile.json")
        blueprint       = self._load_optional("site_blueprint.json")
        layout          = self._load_optional("layout.json")
        branding        = self._load_optional("branding.json")
        content         = self._load_optional("content.json")
        page_spec       = self._load_optional("page_spec.json")

        issues: list[dict] = []
        issues.extend(self._eval_strategic_alignment(project, solution, blueprint, layout))
        issues.extend(self._eval_site_structure(blueprint, solution, layout))
        issues.extend(self._eval_funnel_hierarchy(blueprint, layout))
        issues.extend(self._eval_cta_strategy(blueprint, content, layout))
        issues.extend(self._eval_visual_identity(branding, page_spec))
        issues.extend(self._eval_component_fit(page_spec))
        issues.extend(self._eval_asset_usage(assets, layout))
        issues.extend(self._eval_copy_alignment(content, layout))
        issues.extend(self._eval_consistency(blueprint, solution, branding))

        strengths = self._build_strengths(assets, branding, content, layout, issues)
        recommendations = self._build_recommendations(issues)
        dim_scores = self._calculate_dim_scores(issues)
        overall = self._calculate_overall_score(dim_scores)
        approval = self._determine_approval(overall, issues)
        blocking = [i["problem"] for i in issues if i["severity"] == "critical"]
        summary = self._build_summary(overall, approval, issues, strengths)
        reasoning = self._build_reasoning(project, blueprint, approval)

        result = {
            "score": overall,
            "approval_status": approval,
            "summary": summary,
            "evaluated_artifacts": EVALUATED_ARTIFACTS,
            "strengths": strengths,
            "issues": issues,
            "recommendations": recommendations,
            "scores": dim_scores,
            "blocking_reasons": blocking,
            "open_questions": (blueprint.get("open_questions") or [])[:3],
            "architecture_reasoning": reasoning,
        }

        validated = ArtDirectionSchema(**result)
        data = validated.model_dump()
        save_artifact("art_direction.json", data)
        return data

    # ------------------------------------------------------------------
    # Loaders
    # ------------------------------------------------------------------

    def _load_optional(self, name: str) -> dict:
        try:
            return load_artifact(name)
        except FileNotFoundError:
            return {}

    # ------------------------------------------------------------------
    # Evaluation criteria
    # ------------------------------------------------------------------

    def _eval_strategic_alignment(self, project: dict, solution: dict,
                                   blueprint: dict, layout: dict) -> list[dict]:
        issues: list[dict] = []
        if not project and not solution:
            return issues

        goal = (project.get("main_goal") or "").lower()
        caps = (solution.get("required_capabilities") or {})
        cta_strategy = (blueprint.get("cta_strategy") or {})
        cta_objective = (cta_strategy.get("objective") or "")
        layout_sections = layout.get("sections") or []
        section_names = {(s.get("name") or "").lower() for s in layout_sections}

        # contact_form capability → must have contact section
        if caps.get("contact_form"):
            has_contact = any(k in section_names for k in ("contacto", "contact", "consulta"))
            if not has_contact and layout_sections:
                issues.append(_issue(
                    "medium", "strategy", "page_spec",
                    "Formulario de contacto habilitado pero no se detecta sección de contacto en el layout.",
                    f"required_capabilities.contact_form=true; secciones: {sorted(section_names)}",
                    "Agregar sección de contacto al layout.",
                    ["solution_profile.json", "layout.json"],
                ))

        # Lead-generation goal → must have CTA or contact
        is_lead_goal = ("consulta" in goal or "lead" in goal or cta_objective == "lead_generation")
        if is_lead_goal and layout_sections:
            has_cta = any(s.get("is_cta") for s in layout_sections)
            has_contact = any(k in section_names for k in ("contacto", "contact", "cta"))
            if not has_cta and not has_contact:
                issues.append(_issue(
                    "high", "conversion", "layout",
                    f"Objetivo '{cta_objective or goal}' requiere CTA pero no hay sección CTA ni contacto.",
                    f"main_goal='{project.get('main_goal')}'; cta_objective='{cta_objective}'",
                    "Agregar sección de contacto o marcar is_cta=true en una sección del layout.",
                    ["layout.json", "site_blueprint.json"],
                ))

        # Booking capability → must hint at booking section
        if caps.get("booking") and layout_sections:
            has_booking = any(k in n for n in section_names for k in ("booking", "reserva", "turno", "cita", "agenda"))
            if not has_booking:
                issues.append(_issue(
                    "medium", "strategy", "layout",
                    "Capacidad de reservas habilitada pero no se detecta sección de reservas en el layout.",
                    "required_capabilities.booking=true",
                    "Agregar sección de reservas al layout para exponer la funcionalidad.",
                    ["solution_profile.json", "layout.json"],
                ))

        return issues

    def _eval_site_structure(self, blueprint: dict, solution: dict,
                              layout: dict) -> list[dict]:
        issues: list[dict] = []
        if not blueprint:
            return issues

        bp_nav = (blueprint.get("navigation") or {})
        bp_mode = bp_nav.get("mode")
        sol_mode = (solution.get("page_strategy") or {}).get("mode")

        if bp_mode and sol_mode and bp_mode != sol_mode:
            issues.append(_issue(
                "low", "consistency", "navigation",
                f"navigation.mode diverge: site_blueprint='{bp_mode}' vs solution_profile='{sol_mode}'.",
                f"blueprint.navigation.mode='{bp_mode}'; solution_profile.page_strategy.mode='{sol_mode}'",
                "site_blueprint es la fuente de verdad para navigation.mode.",
                ["site_blueprint.json", "solution_profile.json"],
            ))

        bp_pages = blueprint.get("pages") or []
        if bp_pages and layout:
            bp_ids = {s["id"] for s in (bp_pages[0].get("estimated_sections") or [])}
            layout_names = {(s.get("name") or "").lower() for s in layout.get("sections") or []}
            primary_bp = {"hero", "contacto", "contact", "servicios", "services"}
            missing_primary = [sid for sid in bp_ids if sid in primary_bp and sid not in layout_names]
            if missing_primary:
                issues.append(_issue(
                    "medium", "structure", "layout",
                    f"Secciones primarias del blueprint ausentes en layout: {missing_primary}.",
                    f"blueprint.estimated_sections ids={sorted(bp_ids)}; layout.sections={sorted(layout_names)}",
                    "Revisar que UXStructureAgent incluya las secciones clave del blueprint.",
                    ["site_blueprint.json", "layout.json"],
                ))

        return issues

    def _eval_funnel_hierarchy(self, blueprint: dict, layout: dict) -> list[dict]:
        issues: list[dict] = []
        bp_pages = blueprint.get("pages") or []
        if not bp_pages:
            return issues

        estimated = bp_pages[0].get("estimated_sections") or []
        if not estimated:
            return issues

        # estimated_sections must be objects (Phase 5.2 format)
        if not isinstance(estimated[0], dict):
            return issues

        first = estimated[0]
        if first.get("id") != "hero":
            hero_entries = [s for s in estimated if s.get("id") == "hero"]
            if hero_entries:
                idx = estimated.index(hero_entries[0])
                issues.append(_issue(
                    "medium", "hierarchy", "hero",
                    f"Sección hero no está en primera posición (posición actual: {idx + 1}).",
                    f"blueprint.estimated_sections[0].id='{first.get('id')}'",
                    "Colocar hero en primer lugar para maximizar impacto de awareness.",
                    ["site_blueprint.json"],
                ))

        # Primary sections must come before supporting ones
        seen_supporting = False
        out_of_order: list[str] = []
        for sec in estimated:
            w = sec.get("visual_weight")
            if w == "supporting":
                seen_supporting = True
            elif w == "primary" and seen_supporting:
                out_of_order.append(sec.get("id") or "")
        if out_of_order:
            issues.append(_issue(
                "low", "hierarchy", ", ".join(out_of_order),
                f"Secciones primarias aparecen después de secciones de soporte: {out_of_order}.",
                f"Orden de visual_weight: {[(s.get('id'), s.get('visual_weight')) for s in estimated]}",
                "Reorganizar el blueprint para que las secciones primarias precedan a las de soporte.",
                ["site_blueprint.json"],
            ))

        # Layout: hero should be the first non-navbar section
        layout_sections = layout.get("sections") or []
        if layout_sections:
            non_nav = [s for s in layout_sections if s.get("name") not in ("navbar", "nav")]
            if non_nav and non_nav[0].get("name") != "hero":
                issues.append(_issue(
                    "medium", "hierarchy", "layout",
                    f"Primera sección del layout no es 'hero': '{non_nav[0].get('name')}'.",
                    f"layout.sections primer elemento no-navbar='{non_nav[0].get('name')}'",
                    "Colocar hero como primera sección del layout para maximizar el impacto inicial.",
                    ["layout.json"],
                ))

        return issues

    def _eval_cta_strategy(self, blueprint: dict, content: dict,
                            layout: dict) -> list[dict]:
        issues: list[dict] = []
        cta_strategy = (blueprint.get("cta_strategy") or {})
        primary_cta = cta_strategy.get("primary_cta") or ""
        content_sections = content.get("sections") or []

        if not content_sections:
            return issues

        cta_texts = [s.get("cta_text") for s in content_sections if s.get("cta_text")]

        if not cta_texts:
            issues.append(_issue(
                "high", "conversion", "content",
                "Ninguna sección tiene texto de CTA definido.",
                f"content.sections tiene {len(content_sections)} secciones sin cta_text.",
                f"Agregar CTA en al menos la sección hero. CTA esperado: '{primary_cta}'.",
                ["content.json", "site_blueprint.json"],
            ))
        else:
            hero_content = next(
                (s for s in content_sections if s.get("section_name") == "hero"), None
            )
            if hero_content and not hero_content.get("cta_text"):
                issues.append(_issue(
                    "medium", "conversion", "hero",
                    "La sección hero no tiene CTA definido.",
                    "content.sections[hero].cta_text está vacío.",
                    f"Definir CTA en sección hero: '{primary_cta}' o similar.",
                    ["content.json"],
                ))

        layout_sections = layout.get("sections") or []
        if layout_sections and len(content_sections) > 2:
            if not any(s.get("is_cta") for s in layout_sections):
                issues.append(_issue(
                    "low", "conversion", "layout",
                    "Ninguna sección del layout tiene is_cta=true.",
                    "layout.sections: ninguna con is_cta=true.",
                    "Marcar la sección CTA principal con is_cta=true.",
                    ["layout.json"],
                ))

        if len(cta_texts) > 5:
            issues.append(_issue(
                "low", "conversion", "content",
                f"Demasiados CTAs ({len(cta_texts)}) pueden diluir la conversión.",
                f"CTAs encontrados: {cta_texts[:5]}...",
                "Reducir a 2-3 CTAs principales con propósito claro.",
                ["content.json"],
            ))

        return issues

    def _eval_visual_identity(self, branding: dict, page_spec: dict) -> list[dict]:
        issues: list[dict] = []
        if not branding:
            return issues

        vi = branding.get("visual_identity") or {}
        if not vi:
            return issues

        top_btn = branding.get("button_style") or ""
        vi_btn = (vi.get("button_style") or {}).get("value") or ""
        _vi_map = {"outlined": "sharp"}
        if vi_btn and top_btn:
            canonical = _vi_map.get(vi_btn, vi_btn)
            if canonical != top_btn:
                issues.append(_issue(
                    "low", "visual_identity", "branding",
                    f"button_style inconsistente: branding='{top_btn}' vs visual_identity='{vi_btn}'.",
                    f"branding.button_style='{top_btn}'; visual_identity.button_style.value='{vi_btn}'",
                    "visual_identity.button_style es la fuente canónica; derivar button_style de ella.",
                    ["branding.json"],
                ))

        section_density = (vi.get("section_density") or {}).get("value") or ""
        pages = page_spec.get("pages") or []
        spec_sections = pages[0]["sections"] if pages else []
        total = len(spec_sections)

        if section_density == "spacious" and total > 8:
            issues.append(_issue(
                "low", "visual_identity", "layout",
                f"section_density='{section_density}' pero hay {total} secciones — puede resultar abrumador.",
                f"total sections={total}; section_density='{section_density}'",
                "Reducir secciones o ajustar section_density a 'comfortable'.",
                ["branding.json", "page_spec.json"],
            ))
        elif section_density == "dense" and total > 0 and total < 3:
            issues.append(_issue(
                "low", "visual_identity", "layout",
                f"section_density='{section_density}' pero solo hay {total} secciones.",
                f"total sections={total}; section_density='{section_density}'",
                "Agregar más secciones de contenido o ajustar section_density.",
                ["branding.json", "page_spec.json"],
            ))

        return issues

    def _eval_component_fit(self, page_spec: dict) -> list[dict]:
        issues: list[dict] = []
        pages = page_spec.get("pages") or []
        if not pages:
            return issues

        spec_sections = pages[0].get("sections") or []
        for section in spec_sections:
            if not section.get("component"):
                sid = section.get("id") or section.get("type") or "unknown"
                issues.append(_issue(
                    "low", "components", sid,
                    f"Sección '{sid}' no tiene componente asignado.",
                    f"page_spec.pages[0].sections: sección '{sid}' con component=''.",
                    "Asignar un componente válido a esta sección.",
                    ["page_spec.json"],
                ))

        return issues

    def _eval_asset_usage(self, assets: dict, layout: dict) -> list[dict]:
        issues: list[dict] = []
        if not assets:
            return issues

        has_gallery = bool(assets.get("gallery")) or bool(assets.get("gallery_metadata"))
        has_team = bool(assets.get("team")) or bool(assets.get("team_metadata"))
        has_logo = bool(assets.get("logo"))
        has_hero = bool(assets.get("hero"))

        layout_names = {(s.get("name") or "").lower() for s in layout.get("sections") or []}

        if has_gallery and not any(k in layout_names for k in ("gallery", "galeria", "galería")):
            issues.append(_issue(
                "medium", "assets", "gallery",
                "Assets de galería disponibles pero no hay sección de galería en el layout.",
                f"assets.gallery presente; layout.sections={sorted(layout_names)}",
                "Agregar sección de galería al layout para aprovechar los assets.",
                ["assets.json", "layout.json"],
            ))

        if has_team and not any(k in layout_names for k in ("team", "equipo", "staff")):
            issues.append(_issue(
                "medium", "assets", "team",
                "Assets de equipo disponibles pero no hay sección de equipo en el layout.",
                f"assets.team presente; layout.sections={sorted(layout_names)}",
                "Agregar sección de equipo al layout para humanizar el negocio.",
                ["assets.json", "layout.json"],
            ))

        if not has_hero:
            issues.append(_issue(
                "low", "assets", "hero",
                "No hay imagen hero disponible. Se usará placeholder visual.",
                "assets.hero=''",
                "Proporcionar imagen hero para reforzar el impacto visual.",
                ["assets.json"],
            ))

        if not has_logo:
            issues.append(_issue(
                "low", "assets", "logo",
                "No hay logo disponible. Se mostrará el nombre del negocio como texto.",
                "assets.logo=''",
                "Proporcionar logo en SVG o PNG para reforzar la identidad de marca.",
                ["assets.json"],
            ))

        return issues

    def _eval_copy_alignment(self, content: dict, layout: dict) -> list[dict]:
        issues: list[dict] = []
        sections = content.get("sections") or []

        if not content:
            return issues

        if not content.get("site_title"):
            issues.append(_issue(
                "medium", "copy", "site_title",
                "site_title está vacío en content.json.",
                "content.site_title=''",
                "Definir un título de sitio que refleje el negocio y el objetivo principal.",
                ["content.json"],
            ))

        if sections:
            hero_content = next((s for s in sections if s.get("section_name") == "hero"), None)
            if hero_content and not hero_content.get("headline"):
                issues.append(_issue(
                    "high", "copy", "hero",
                    "La sección hero no tiene headline definido.",
                    "content.sections[hero].headline=''",
                    "Definir un headline impactante para el hero que comunique el valor principal.",
                    ["content.json"],
                ))

        layout_names = {
            (s.get("name") or "").lower()
            for s in layout.get("sections") or []
            if s.get("name") not in ("navbar", "nav")
        }
        content_names = {(s.get("section_name") or "").lower() for s in sections}
        missing = layout_names - content_names
        if missing and layout_names:
            issues.append(_issue(
                "medium", "copy", ", ".join(sorted(missing)),
                f"Secciones del layout sin contenido en content.json: {sorted(missing)}.",
                f"layout.sections={sorted(layout_names)}; content.sections={sorted(content_names)}",
                "Generar contenido para todas las secciones del layout.",
                ["layout.json", "content.json"],
            ))

        placeholder_tokens = ["lorem ipsum", "[texto]", "[nombre]", "placeholder"]
        for sec in sections:
            text = (sec.get("headline") or "") + " " + (sec.get("body") or "")
            text = text.lower()
            for token in placeholder_tokens:
                if token in text:
                    issues.append(_issue(
                        "high", "copy", sec.get("section_name") or "unknown",
                        f"Contenido placeholder detectado en sección '{sec.get('section_name')}'.",
                        f"Texto contiene: '{token}'",
                        "Reemplazar con contenido real del cliente.",
                        ["content.json"],
                    ))
                    break

        return issues

    def _eval_consistency(self, blueprint: dict, solution: dict,
                           branding: dict) -> list[dict]:
        issues: list[dict] = []

        vi = branding.get("visual_identity") or {}
        vi_btn = (vi.get("button_style") or {}).get("value") or ""
        top_btn = branding.get("button_style") or ""
        _vi_map = {"outlined": "sharp"}
        if vi_btn and top_btn:
            canonical = _vi_map.get(vi_btn, vi_btn)
            if canonical != top_btn:
                issues.append(_issue(
                    "low", "consistency", "branding",
                    f"button_style inconsistente: branding='{top_btn}' vs visual_identity='{vi_btn}'.",
                    f"branding.button_style='{top_btn}'; visual_identity.button_style.value='{vi_btn}'",
                    "Derivar button_style de visual_identity para garantizar coherencia.",
                    ["branding.json"],
                ))

        bp_mode = (blueprint.get("navigation") or {}).get("mode") or ""
        sol_mode = (solution.get("page_strategy") or {}).get("mode") or ""
        if bp_mode and sol_mode and bp_mode != sol_mode:
            issues.append(_issue(
                "low", "consistency", "navigation",
                f"navigation.mode diverge: blueprint='{bp_mode}' vs solution_profile='{sol_mode}'.",
                f"blueprint.navigation.mode='{bp_mode}'; solution_profile.page_strategy.mode='{sol_mode}'",
                "site_blueprint es la fuente de verdad para navigation.mode.",
                ["site_blueprint.json", "solution_profile.json"],
            ))

        return issues

    # ------------------------------------------------------------------
    # Scoring & approval
    # ------------------------------------------------------------------

    def _calculate_dim_scores(self, issues: list[dict]) -> dict:
        scores = {
            "strategic_alignment": 100,
            "visual_identity_fit": 100,
            "content_hierarchy":   100,
            "conversion_clarity":  100,
            "component_fit":       100,
            "asset_usage":         100,
            "consistency":         100,
        }
        for issue in issues:
            penalty = _SEVERITY_PENALTY.get(issue["severity"], 5)
            for dim in _AREA_TO_DIMS.get(issue["area"], ["strategic_alignment"]):
                scores[dim] = max(0, scores[dim] - penalty)
        return scores

    def _calculate_overall_score(self, dim_scores: dict) -> int:
        avg = sum(dim_scores.values()) / len(dim_scores)
        return max(0, min(100, round(avg)))

    def _determine_approval(self, score: int, issues: list[dict]) -> str:
        has_critical = any(i["severity"] == "critical" for i in issues)
        has_high = any(i["severity"] == "high" for i in issues)
        if has_critical or score < 70:
            return "rejected"
        if has_high or score < 90:
            return "needs_revision"
        return "approved"

    # ------------------------------------------------------------------
    # Strengths & recommendations
    # ------------------------------------------------------------------

    def _build_strengths(self, assets: dict, branding: dict, content: dict,
                          layout: dict, issues: list[dict]) -> list[str]:
        strengths: list[str] = []

        vi = branding.get("visual_identity") or {}
        if vi:
            strengths.append("Identidad visual completa definida.")

        if assets.get("logo"):
            strengths.append("Logo del cliente disponible — favorece identidad de marca.")

        if assets.get("hero"):
            strengths.append("Imagen hero disponible — impacto visual elevado en la primera sección.")

        content_sections = content.get("sections") or []
        if content_sections:
            with_headline = sum(1 for s in content_sections if s.get("headline"))
            if with_headline == len(content_sections):
                strengths.append(f"Todas las {len(content_sections)} secciones tienen headline definido.")

        cta_sections = [s for s in content_sections if s.get("cta_text")]
        if cta_sections:
            strengths.append(f"{len(cta_sections)} sección(es) con CTA definido.")

        layout_count = len(layout.get("sections") or [])
        if layout_count >= 3:
            strengths.append(f"Layout con {layout_count} secciones estructuradas.")

        if not any(i["severity"] in ("high", "critical") for i in issues):
            strengths.append("Sin issues de alta severidad detectados.")

        if content.get("site_title"):
            strengths.append(f"Título de sitio definido: '{content['site_title']}'.")

        return strengths[:8]

    def _build_recommendations(self, issues: list[dict]) -> list[dict]:
        recs: list[dict] = []
        seen: set[str] = set()
        _priority_map = {"critical": "high", "high": "high", "medium": "medium", "low": "low"}

        for issue in issues:
            if issue["severity"] not in ("critical", "high", "medium"):
                continue
            key = f"{issue['area']}-{issue['target']}"
            if key in seen:
                continue
            seen.add(key)
            recs.append({
                "priority": _priority_map.get(issue["severity"], "medium"),
                "type": _ISSUE_TO_REC_TYPE.get(issue["area"], "layout"),
                "target": issue["target"],
                "recommendation": issue["recommendation"],
                "reason": issue["problem"],
                "requires_regeneration": issue["severity"] in ("critical", "high"),
            })

        return recs[:10]

    # ------------------------------------------------------------------
    # Summaries
    # ------------------------------------------------------------------

    def _build_summary(self, score: int, approval: str, issues: list[dict],
                        strengths: list[str]) -> str:
        critical = sum(1 for i in issues if i["severity"] == "critical")
        high = sum(1 for i in issues if i["severity"] == "high")
        total = len(issues)

        if approval == "approved":
            return (
                f"Propuesta aprobada (score {score}/100). "
                f"{len(strengths)} fortalezas detectadas. {total} issues menores."
            )
        elif approval == "needs_revision":
            return (
                f"Propuesta requiere revisión (score {score}/100). "
                f"{total} issues encontrados ({high} altos)."
            )
        else:
            return (
                f"Propuesta rechazada (score {score}/100). "
                f"{critical} issues críticos, {high} issues altos requieren atención."
            )

    def _build_reasoning(self, project: dict, blueprint: dict,
                          approval: str) -> list[str]:
        goal = project.get("main_goal") or "sin definir"
        cta_obj = (blueprint.get("cta_strategy") or {}).get("objective") or "no definido"
        return [
            "ArtDirectorAgent evalúa la propuesta antes del build final.",
            f"Evaluación basada en {len(EVALUATED_ARTIFACTS)} artifacts.",
            f"Objetivo del negocio: '{goal}'.",
            f"Estrategia CTA del blueprint: '{cta_obj}'.",
            f"Estado de aprobación: {approval}.",
        ]
