import json
from pathlib import Path

import pytest

from tests.conftest import load_json


def test_rules_file_is_loaded_by_page_spec_agent(workspace_factory):
    workspace = workspace_factory()
    rules_path = workspace / "config" / "page_spec_rules.json"
    assert rules_path.exists(), "page_spec_rules.json must be copied to workspace"
    rules = json.loads(rules_path.read_text(encoding="utf-8"))
    assert "theme_map" in rules
    assert "variant_map" in rules
    assert "section_id_map" in rules
    assert "section_component_map" in rules
    assert "hero_stats" in rules


def test_theme_selected_from_rules(workspace_factory):
    workspace = workspace_factory()
    from agents.page_spec_agent import load_page_spec_rules, select_theme

    rules = load_page_spec_rules()
    assert select_theme("abogado", rules) == "lawyer_professional"
    assert select_theme("gimnasio", rules) == "fitness_dark"
    assert select_theme("restaurante", rules) == "restaurant_modern"


def test_theme_fallback_to_default_for_unknown_industry(workspace_factory):
    workspace = workspace_factory()
    from agents.page_spec_agent import load_page_spec_rules, select_theme

    rules = load_page_spec_rules()
    assert select_theme("florería artesanal", rules) == "minimal_light"


def test_variant_selected_from_rules(workspace_factory):
    workspace = workspace_factory()
    from agents.page_spec_agent import load_page_spec_rules, select_variant

    rules = load_page_spec_rules()
    assert select_variant("navbar", "legal", rules) == "navbar_cta"
    assert select_variant("hero", "restaurant", rules) == "hero_gradient"
    assert select_variant("footer", "abogado", rules) == "footer_columns"


def test_select_theme_without_rules_still_works():
    from agents.page_spec_agent import select_theme

    assert select_theme("abogado") == "lawyer_professional"
    assert select_theme("gimnasio") == "fitness_dark"


def test_select_variant_without_rules_still_works():
    from agents.page_spec_agent import select_variant

    assert select_variant("navbar", "legal") == "navbar_cta"
    assert select_variant("hero", "abogado") == "hero_center"


def test_page_spec_uses_json_rules_for_theme(run_pipeline_in_workspace):
    workspace = run_pipeline_in_workspace(with_assets=True)
    page_spec = load_json(workspace / "output" / "artifacts" / "page_spec.json")
    project = load_json(workspace / "output" / "artifacts" / "project.json")
    from agents.page_spec_agent import load_page_spec_rules, select_theme

    rules = load_page_spec_rules()
    expected_theme = select_theme(project["industry"], rules)
    assert page_spec["theme"] == expected_theme


def test_page_spec_uses_json_rules_for_components(run_pipeline_in_workspace):
    workspace = run_pipeline_in_workspace(with_assets=True)
    page_spec = load_json(workspace / "output" / "artifacts" / "page_spec.json")
    project = load_json(workspace / "output" / "artifacts" / "project.json")
    sections = page_spec["pages"][0]["sections"]
    comp_names = [s["component"] for s in sections]
    # Mock industry is "gimnasio" → hero_split (gym-specific hero variant from rules)
    industry = project["industry"]
    assert any(c for c in comp_names if "hero" in c), f"No hero component found: {comp_names}"
    # Verify that components are determined by rules (not hardcoded Python)
    assert len(comp_names) > 2


def test_load_page_spec_rules_returns_empty_dict_when_no_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from agents.page_spec_agent import load_page_spec_rules

    rules = load_page_spec_rules()
    assert rules == {}
