"""Tests for core/template_validator.py — pre-render Jinja2 validation."""
from pathlib import Path

import pytest

import core.template_validator as tv_module
from core.template_validator import (
    TemplateIssue,
    validate_all_templates,
    validate_component,
    validate_page_templates,
    validate_template_schema_compat,
    validate_template_syntax,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def set_components_dir(monkeypatch):
    monkeypatch.setattr(tv_module, "COMPONENTS_DIR", REPO_ROOT / "components")


# ── TemplateIssue ─────────────────────────────────────────────────────────────

def test_issue_missing_template_is_blocking():
    issue = TemplateIssue("hero/hero_bold", "missing_template", "Template not found")
    assert issue.is_blocking() is True


def test_issue_syntax_error_is_blocking():
    issue = TemplateIssue("hero/hero_bold", "syntax_error", "Unclosed block")
    assert issue.is_blocking() is True


def test_issue_schema_compat_is_not_blocking():
    issue = TemplateIssue("hero/hero_bold", "schema_compat", "Missing field reference")
    assert issue.is_blocking() is False


# ── validate_template_syntax ──────────────────────────────────────────────────

def test_syntax_valid_for_existing_component():
    components_dir = REPO_ROOT / "components"
    if not components_dir.exists():
        pytest.skip("components/ not available")
    # Find any component
    templates = list(components_dir.rglob("component.html.j2"))
    if not templates:
        pytest.skip("No templates found")
    tmpl = templates[0]
    comp_type = tmpl.parent.parent.name
    comp_name = tmpl.parent.name
    issues = validate_template_syntax(comp_type, comp_name)
    assert all(i.issue_type != "syntax_error" for i in issues), f"Unexpected syntax error in {comp_type}/{comp_name}"


def test_syntax_missing_template_returns_issue(tmp_path, monkeypatch):
    monkeypatch.setattr(tv_module, "COMPONENTS_DIR", tmp_path)
    (tmp_path / "hero" / "nonexistent").mkdir(parents=True)
    issues = validate_template_syntax("hero", "nonexistent")
    assert len(issues) == 1
    assert issues[0].issue_type == "missing_template"
    assert issues[0].is_blocking()


def test_syntax_error_detected(tmp_path, monkeypatch):
    monkeypatch.setattr(tv_module, "COMPONENTS_DIR", tmp_path)
    comp_dir = tmp_path / "hero" / "broken"
    comp_dir.mkdir(parents=True)
    (comp_dir / "component.html.j2").write_text("{% if %}broken{% endif %}", encoding="utf-8")
    issues = validate_template_syntax("hero", "broken")
    assert any(i.issue_type == "syntax_error" for i in issues)
    assert issues[0].is_blocking()


def test_valid_template_no_issues(tmp_path, monkeypatch):
    monkeypatch.setattr(tv_module, "COMPONENTS_DIR", tmp_path)
    comp_dir = tmp_path / "hero" / "valid"
    comp_dir.mkdir(parents=True)
    (comp_dir / "component.html.j2").write_text(
        "<section>{{ data.headline }}</section>", encoding="utf-8"
    )
    issues = validate_template_syntax("hero", "valid")
    assert issues == []


# ── validate_template_schema_compat ──────────────────────────────────────────

def test_schema_compat_no_schema_returns_empty(tmp_path, monkeypatch):
    monkeypatch.setattr(tv_module, "COMPONENTS_DIR", tmp_path)
    comp_dir = tmp_path / "hero" / "minimal"
    comp_dir.mkdir(parents=True)
    (comp_dir / "component.html.j2").write_text("<div>{{ data.title }}</div>", encoding="utf-8")
    # No schema.json → no issues
    issues = validate_template_schema_compat("hero", "minimal")
    assert issues == []


def test_schema_compat_field_present_no_issue(tmp_path, monkeypatch):
    import json
    monkeypatch.setattr(tv_module, "COMPONENTS_DIR", tmp_path)
    comp_dir = tmp_path / "hero" / "with_schema"
    comp_dir.mkdir(parents=True)
    (comp_dir / "component.html.j2").write_text("<h1>{{ data.headline }}</h1>", encoding="utf-8")
    (comp_dir / "schema.json").write_text(
        json.dumps({"required": ["headline"]}), encoding="utf-8"
    )
    issues = validate_template_schema_compat("hero", "with_schema")
    assert issues == []


def test_schema_compat_missing_field_returns_issue(tmp_path, monkeypatch):
    import json
    monkeypatch.setattr(tv_module, "COMPONENTS_DIR", tmp_path)
    comp_dir = tmp_path / "hero" / "mismatch"
    comp_dir.mkdir(parents=True)
    (comp_dir / "component.html.j2").write_text("<h1>{{ data.title }}</h1>", encoding="utf-8")
    (comp_dir / "schema.json").write_text(
        json.dumps({"required": ["headline", "subheadline"]}), encoding="utf-8"
    )
    issues = validate_template_schema_compat("hero", "mismatch")
    assert len(issues) == 2
    assert all(i.issue_type == "schema_compat" for i in issues)
    assert all(not i.is_blocking() for i in issues)


# ── validate_component ────────────────────────────────────────────────────────

def test_validate_component_missing_returns_one_issue(tmp_path, monkeypatch):
    monkeypatch.setattr(tv_module, "COMPONENTS_DIR", tmp_path)
    (tmp_path / "hero").mkdir()
    issues = validate_component("hero", "ghost")
    assert len(issues) == 1
    assert issues[0].issue_type == "missing_template"


def test_validate_component_valid_template_no_schema(tmp_path, monkeypatch):
    monkeypatch.setattr(tv_module, "COMPONENTS_DIR", tmp_path)
    comp_dir = tmp_path / "section" / "plain"
    comp_dir.mkdir(parents=True)
    (comp_dir / "component.html.j2").write_text("{{ data.body }}", encoding="utf-8")
    issues = validate_component("section", "plain")
    assert issues == []


# ── validate_page_templates ────────────────────────────────────────────────────

def test_validate_page_templates_empty_spec():
    issues = validate_page_templates({})
    assert issues == []


def test_validate_page_templates_empty_pages():
    issues = validate_page_templates({"pages": []})
    assert issues == []


def test_validate_page_templates_with_valid_components():
    components_dir = REPO_ROOT / "components"
    if not components_dir.exists():
        pytest.skip("components/ not available")
    templates = list(components_dir.rglob("component.html.j2"))
    if len(templates) < 2:
        pytest.skip("Not enough templates")
    t = templates[0]
    comp_name = t.parent.name
    comp_type = t.parent.parent.name
    page_spec = {
        "pages": [{
            "sections": [
                {"type": comp_type, "component": comp_name}
            ]
        }]
    }
    issues = validate_page_templates(page_spec)
    assert all(i.issue_type != "missing_template" for i in issues)


def test_validate_page_templates_deduplicates_components():
    components_dir = REPO_ROOT / "components"
    if not components_dir.exists():
        pytest.skip("components/ not available")
    templates = list(components_dir.rglob("component.html.j2"))
    if not templates:
        pytest.skip("No templates")
    t = templates[0]
    comp_name = t.parent.name
    comp_type = t.parent.parent.name
    page_spec = {
        "pages": [{
            "sections": [
                {"type": comp_type, "component": comp_name},
                {"type": comp_type, "component": comp_name},  # duplicate
            ]
        }]
    }
    issues_deduped = validate_page_templates(page_spec)
    # Validate once — same as calling validate_component once
    issues_once = validate_component(comp_type, comp_name)
    assert len(issues_deduped) == len(issues_once)


def test_validate_page_templates_missing_component(tmp_path, monkeypatch):
    monkeypatch.setattr(tv_module, "COMPONENTS_DIR", tmp_path)
    (tmp_path / "hero").mkdir()
    page_spec = {
        "pages": [{
            "sections": [{"type": "hero", "component": "ghost_hero"}]
        }]
    }
    issues = validate_page_templates(page_spec)
    assert any(i.issue_type == "missing_template" for i in issues)


def test_validate_page_templates_skips_empty_type():
    page_spec = {
        "pages": [{
            "sections": [{"type": "", "component": "hero_bold"}]
        }]
    }
    issues = validate_page_templates(page_spec)
    assert issues == []


# ── validate_all_templates ────────────────────────────────────────────────────

def test_validate_all_templates_no_missing_templates():
    """All installed component templates must be parseable."""
    components_dir = REPO_ROOT / "components"
    if not components_dir.exists():
        pytest.skip("components/ not available")
    issues = validate_all_templates()
    blocking = [i for i in issues if i.issue_type == "missing_template"]
    assert blocking == [], f"Missing templates: {blocking}"


def test_validate_all_templates_no_syntax_errors():
    components_dir = REPO_ROOT / "components"
    if not components_dir.exists():
        pytest.skip("components/ not available")
    issues = validate_all_templates()
    syntax_errors = [i for i in issues if i.issue_type == "syntax_error"]
    assert syntax_errors == [], f"Syntax errors: {syntax_errors}"


def test_validate_all_templates_empty_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(tv_module, "COMPONENTS_DIR", tmp_path)
    issues = validate_all_templates()
    assert issues == []


def test_validate_all_templates_nonexistent_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(tv_module, "COMPONENTS_DIR", tmp_path / "nope")
    issues = validate_all_templates()
    assert issues == []
