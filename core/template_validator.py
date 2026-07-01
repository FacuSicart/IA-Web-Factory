"""
Template Validator — pre-render validation for Jinja2 component templates.

Validates templates before FrontendBuilderAgent attempts to render them,
producing clear error messages instead of cryptic Jinja2 runtime errors.

Checks:
- Template file existence
- Jinja2 syntax (parse-time, not render-time)
- Basic schema.json ↔ template compatibility (required field names present)

Usage::

    from core.template_validator import validate_page_templates, TemplateIssue

    issues = validate_page_templates(page_spec)
    blocking = [i for i in issues if i.issue_type in ("missing_template", "syntax_error")]
    if blocking:
        from core.errors import TemplateBuildError
        raise TemplateBuildError(blocking)
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import NamedTuple

from jinja2 import Environment, TemplateSyntaxError

COMPONENTS_DIR = Path("components")


class TemplateIssue(NamedTuple):
    component: str
    issue_type: str  # "missing_template" | "syntax_error" | "schema_compat"
    message: str

    def is_blocking(self) -> bool:
        return self.issue_type in ("missing_template", "syntax_error")


def validate_template_syntax(comp_type: str, comp_name: str) -> list[TemplateIssue]:
    """Check template existence and Jinja2 parse-time syntax."""
    issues: list[TemplateIssue] = []
    template_path = COMPONENTS_DIR / comp_type / comp_name / "component.html.j2"
    key = f"{comp_type}/{comp_name}"

    if not template_path.exists():
        issues.append(TemplateIssue(
            component=key,
            issue_type="missing_template",
            message=f"Template not found: {template_path}",
        ))
        return issues

    source = template_path.read_text(encoding="utf-8")
    try:
        Environment().parse(source)
    except TemplateSyntaxError as exc:
        issues.append(TemplateIssue(
            component=key,
            issue_type="syntax_error",
            message=f"Jinja2 syntax error at line {exc.lineno}: {exc.message}",
        ))

    return issues


def validate_template_schema_compat(comp_type: str, comp_name: str) -> list[TemplateIssue]:
    """Check that required fields from schema.json appear in the template source."""
    issues: list[TemplateIssue] = []
    schema_path = COMPONENTS_DIR / comp_type / comp_name / "schema.json"
    template_path = COMPONENTS_DIR / comp_type / comp_name / "component.html.j2"
    key = f"{comp_type}/{comp_name}"

    if not schema_path.exists() or not template_path.exists():
        return issues

    try:
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        required_fields: list[str] = schema.get("required", [])
    except Exception:
        return issues

    template_source = template_path.read_text(encoding="utf-8")
    for field in required_fields:
        if field not in template_source:
            issues.append(TemplateIssue(
                component=key,
                issue_type="schema_compat",
                message=f"Required field '{field}' (from schema.json) not referenced in template",
            ))

    return issues


def validate_component(comp_type: str, comp_name: str) -> list[TemplateIssue]:
    """Run all checks for a single component."""
    issues = validate_template_syntax(comp_type, comp_name)
    issues += validate_template_schema_compat(comp_type, comp_name)
    return issues


def validate_page_templates(page_spec: dict) -> list[TemplateIssue]:
    """Validate every template referenced in *page_spec*.

    Only checks templates that will actually be rendered — avoids
    reporting issues for components not used in this build.
    """
    issues: list[TemplateIssue] = []
    seen: set[str] = set()
    for page in page_spec.get("pages", []):
        for section in page.get("sections", []):
            comp_type = section.get("type", "")
            comp_name = section.get("component", "")
            if not comp_type or not comp_name:
                continue
            key = f"{comp_type}/{comp_name}"
            if key in seen:
                continue
            seen.add(key)
            issues.extend(validate_component(comp_type, comp_name))
    return issues


def validate_all_templates() -> list[TemplateIssue]:
    """Validate every component in the components/ directory."""
    issues: list[TemplateIssue] = []
    if not COMPONENTS_DIR.exists():
        return issues
    for type_dir in sorted(COMPONENTS_DIR.iterdir()):
        if not type_dir.is_dir():
            continue
        for comp_dir in sorted(type_dir.iterdir()):
            if not comp_dir.is_dir():
                continue
            issues.extend(validate_component(type_dir.name, comp_dir.name))
    return issues
