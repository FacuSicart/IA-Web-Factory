import json
import re
from pathlib import Path
from core.file_manager import load_artifact, save_artifact
from core.schemas import QAIssue, QAReportSchema
from core.schema_validator import ArtifactValidationError, validate_artifact_file


def _get_site_dir() -> Path:
    try:
        from core.workspace_context import get_active_workspace
        return get_active_workspace().site_output_path
    except Exception:
        return Path("output/site")


def _get_artifacts_dir() -> Path:
    try:
        from core.workspace_context import get_active_workspace
        return get_active_workspace().artifacts_path
    except Exception:
        return Path("output/artifacts")


REQUIRED_ARTIFACTS = [
    "project.json",
    "business_profile.json",
    "assets.json",
    "solution_profile.json",
    "site_blueprint.json",
    "functional_spec.json",
    "layout.json",
    "branding.json",
    "content.json",
    "page_spec.json",
    "art_direction.json",
]


class QAAgent:
    def run(self) -> dict:
        content = load_artifact("content.json")
        layout = load_artifact("layout.json")

        issues: list[QAIssue] = []
        sections_map = {s["section_name"]: s for s in content["sections"]}

        # Load design rules
        rules_path = Path("config/design_rules.json")
        design_rules = json.loads(rules_path.read_text(encoding="utf-8")) if rules_path.exists() else {}
        placeholder_patterns = design_rules.get("components", {}).get("placeholder_patterns", [
            "lorem ipsum", "[texto]", "[nombre]", "placeholder"
        ])

        # --- Content checks ---
        for section in layout["sections"]:
            name = section["name"]
            sec = sections_map.get(name)
            if not sec:
                issues.append(QAIssue(severity="error", section=name, message=f"Sección '{name}' está en el layout pero no tiene contenido."))
                continue
            if not sec.get("headline") and not sec.get("body"):
                issues.append(QAIssue(severity="warning", section=name, message=f"Sección '{name}' no tiene headline ni body."))

        has_cta = any(s.get("cta_text") for s in content["sections"])
        if not has_cta:
            issues.append(QAIssue(severity="error", section=None, message="Ninguna sección tiene CTA definido."))

        for sec in content["sections"]:
            for field in ["headline", "body", "cta_text"]:
                val = sec.get(field) or ""
                if any(token in val.lower() for token in placeholder_patterns):
                    issues.append(QAIssue(severity="error", section=sec["section_name"], message=f"Texto placeholder detectado en campo '{field}'."))

        wa = content.get("whatsapp_number")
        if wa is not None:
            if not wa or wa == "0":
                issues.append(QAIssue(severity="warning", section=None, message="Número de WhatsApp vacío o inválido."))

        if not content.get("address"):
            issues.append(QAIssue(severity="warning", section=None, message="Dirección no definida en el contenido."))

        # --- Page spec checks ---
        try:
            page_spec = load_artifact("page_spec.json")
            project = load_artifact("project.json")
            site_type = project.get("site_type", "unknown")
            pages = page_spec.get("pages", [])
            spec_sections = pages[0]["sections"] if pages else []
            valid_ids = {s["id"] for s in spec_sections if s.get("id")}

            # Check theme exists
            theme_name = page_spec.get("theme", "")
            theme_path = Path(f"themes/{theme_name}/variables.css")
            if not theme_path.exists():
                issues.append(QAIssue(severity="error", section=None, message=f"Theme '{theme_name}' no encontrado en themes/{theme_name}/variables.css."))

            # Check component files exist
            for sec in spec_sections:
                comp_type = sec.get("type")
                comp_name = sec.get("component")
                if comp_type and comp_name:
                    comp_path = Path(f"components/{comp_type}/{comp_name}/component.html.j2")
                    if not comp_path.exists():
                        issues.append(QAIssue(severity="error", section=comp_type, message=f"Componente '{comp_type}/{comp_name}' no encontrado."))

            # Duplicate section IDs
            section_ids = [s["id"] for s in spec_sections if s.get("id")]
            seen_ids: set = set()
            for sid in section_ids:
                if sid in seen_ids:
                    issues.append(QAIssue(severity="error", section=sid, message=f"ID de sección duplicado: #{sid}"))
                seen_ids.add(sid)

        except Exception:
            valid_ids = set()
            site_type = "unknown"

        # --- HTML validation ---
        html_path = _get_site_dir() / "index.html"
        if html_path.exists():
            html = html_path.read_text(encoding="utf-8")
            hrefs = re.findall(r'href=["\']([^"\']*)["\']', html)
            srcs = re.findall(r'src=["\']([^"\']*)["\']', html)

            for href in hrefs:
                if href == "":
                    issues.append(QAIssue(severity="error", section=None, message='href="" vacío encontrado en el HTML generado.'))
                elif href == "#":
                    issues.append(QAIssue(severity="warning", section=None, message='href="#" sin destino definido encontrado en el HTML generado.'))
                elif href.startswith("#"):
                    anchor_id = href[1:]
                    if anchor_id and valid_ids and anchor_id not in valid_ids:
                        issues.append(QAIssue(severity="error", section=None, message=f'Anchor #{anchor_id} no existe (válidos: {", ".join(sorted(valid_ids))}).'))
                elif not href.startswith("http") and not href.startswith("mailto") and not href.startswith("tel"):
                    if href.endswith(".html") or href.startswith("/"):
                        if site_type == "one_page":
                            issues.append(QAIssue(severity="error", section=None, message=f'Link interno "{href}" en sitio one_page — usar anchor #id.'))

            for src in srcs:
                if not src.startswith(("http://", "https://", "data:")):
                    asset_path = _get_site_dir() / src
                    if not asset_path.exists():
                        issues.append(QAIssue(severity="warning", section=None, message=f'Recurso referenciado no existe: "{src}".'))

            if "assets/placeholder.svg" in html:
                issues.append(QAIssue(severity="warning", section=None, message="Se estan usando placeholders visuales en el HTML generado."))

        # WhatsApp check
        whatsapp_number = content.get("whatsapp_number")
        if not whatsapp_number or whatsapp_number in ("0", "", "null") or not re.fullmatch(r"\d{8,15}", str(whatsapp_number)):
            issues.append(QAIssue(severity="warning", section="contacto", message="Número de WhatsApp no definido — el botón usa #contacto como fallback."))

        email = content.get("email")
        if email and not re.fullmatch(r"[\w.\-+]+@[\w.\-]+\.[A-Za-z]{2,}", email):
            issues.append(QAIssue(severity="warning", section="contacto", message=f"Email inválido: {email}"))

        for key, expected in {
            "instagram": "instagram.com",
            "facebook": "facebook.com",
            "linkedin": "linkedin.com",
        }.items():
            value = content.get(key)
            if value and expected not in value.lower() and not (key == "instagram" and value.startswith("@")):
                issues.append(QAIssue(severity="warning", section="contacto", message=f"Link social posiblemente inválido en {key}: {value}"))

        try:
            assets = load_artifact("assets.json")
            if not assets.get("logo"):
                issues.append(QAIssue(severity="warning", section="assets", message="Logo no encontrado en input/assets/."))
            if not assets.get("favicon"):
                issues.append(QAIssue(severity="warning", section="assets", message="Favicon no encontrado en input/assets/."))
            for key in ["logo", "favicon", "hero"]:
                value = assets.get(key)
                if value and not (_get_site_dir() / value).exists():
                    issues.append(QAIssue(severity="warning", section="assets", message=f"Asset {key} no existe en output/site: {value}"))
            for key in ["gallery", "team", "other"]:
                for value in assets.get(key, []):
                    if not (_get_site_dir() / value).exists():
                        issues.append(QAIssue(severity="warning", section="assets", message=f"Asset listado no existe en output/site: {value}"))
        except FileNotFoundError:
            issues.append(QAIssue(severity="warning", section="assets", message="assets.json no fue generado."))

        # --- Artifact contract checks ---
        artifacts_dir = _get_artifacts_dir()
        for artifact_name in REQUIRED_ARTIFACTS:
            artifact_path = artifacts_dir / artifact_name
            if not artifact_path.exists():
                issues.append(QAIssue(
                    severity="error",
                    section="artifacts",
                    message=f"Artifact obligatorio faltante: {artifact_name}",
                ))
                continue
            try:
                validate_artifact_file(artifact_path, producer="QAAgent")
            except ArtifactValidationError as exc:
                issues.append(QAIssue(
                    severity="error",
                    section="artifacts",
                    message=f"Artifact invalido {artifact_name} en {exc.field_path}: {exc.reason}",
                ))

        issues.extend(self._validate_cross_artifact_consistency())

        passed = not any(i.severity == "error" for i in issues)
        total = len(issues)
        summary = f"QA completado. {total} issue(s) encontrado(s). {'Aprobado.' if passed else 'Hay errores que corregir.'}"

        report = QAReportSchema(passed=passed, issues=issues, summary=summary)
        data = report.model_dump()
        save_artifact("qa_report.json", data)
        return data

    def _validate_cross_artifact_consistency(self) -> list[QAIssue]:
        """Emit warnings (not errors) when cross-artifact contracts diverge."""
        issues: list[QAIssue] = []

        # button_style consistency: visual_identity is the canonical source
        try:
            branding = load_artifact("branding.json")
            vi = branding.get("visual_identity") or {}
            vi_btn = (vi.get("button_style") or {}).get("value")
            top_btn = branding.get("button_style")
            if vi_btn and top_btn:
                _mapping = {"outlined": "sharp"}
                canonical = _mapping.get(vi_btn, vi_btn)
                if canonical != top_btn:
                    issues.append(QAIssue(
                        severity="warning",
                        section="branding",
                        message=(
                            f"button_style inconsistente: branding.button_style='{top_btn}' "
                            f"vs visual_identity.button_style='{vi_btn}'. "
                            f"visual_identity es la fuente canónica."
                        ),
                    ))
        except FileNotFoundError:
            pass

        # navigation mode: site_blueprint is the canonical source
        try:
            solution = load_artifact("solution_profile.json")
            blueprint = load_artifact("site_blueprint.json")
            sol_mode = (solution.get("page_strategy") or {}).get("mode")
            bp_mode = (blueprint.get("navigation") or {}).get("mode")
            if sol_mode and bp_mode and sol_mode != bp_mode:
                issues.append(QAIssue(
                    severity="warning",
                    section="architecture",
                    message=(
                        f"navigation.mode diverge: solution_profile='{sol_mode}' "
                        f"vs site_blueprint='{bp_mode}'. "
                        f"site_blueprint es la fuente de verdad."
                    ),
                ))
        except FileNotFoundError:
            pass

        return issues
