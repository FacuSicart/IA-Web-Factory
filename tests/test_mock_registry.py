"""Tests for core/mock_registry.py — industry detection and mock loading."""
import json
from pathlib import Path

import pytest

import core.mock_registry as registry_module
from core.mock_registry import (
    INDUSTRY_KEYWORDS,
    available_industries,
    available_mock_artifacts,
    clear_mock_industry,
    detect_industry,
    get_mock_industry,
    load_industry_mock,
    set_mock_industry,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
MOCKS_DIR = REPO_ROOT / "mocks"


@pytest.fixture(autouse=True)
def reset_industry(monkeypatch):
    monkeypatch.setattr(registry_module, "_active_industry", None)
    yield
    monkeypatch.setattr(registry_module, "_active_industry", None)


# ── detect_industry ───────────────────────────────────────────────────────────

def test_detect_fitness_from_gimnasio():
    assert detect_industry("necesito un gimnasio en palermo") == "fitness"


def test_detect_fitness_from_gym():
    assert detect_industry("My gym needs a website") == "fitness"


def test_detect_restaurant_from_restaurante():
    assert detect_industry("tengo un restaurante de cocina italiana") == "restaurant"


def test_detect_restaurant_from_chef():
    assert detect_industry("chef con bistro en palermo") == "restaurant"


def test_detect_lawyer_from_abogado():
    assert detect_industry("soy abogado en el microcentro") == "lawyer"


def test_detect_lawyer_from_estudio_juridico():
    assert detect_industry("Estudio juridico Altavista") == "lawyer"


def test_detect_medical_from_clinica():
    assert detect_industry("clinica de odontología en recoleta") == "medical"


def test_detect_medical_from_medico():
    assert detect_industry("soy médico pediatra") == "medical"


def test_detect_startup_from_saas():
    assert detect_industry("plataforma SaaS para empresas") == "startup"


def test_detect_startup_from_tech():
    assert detect_industry("empresa tech de desarrollo web") == "startup"


def test_detect_corporate_from_empresa():
    assert detect_industry("empresa de consultoría B2B") == "corporate"


def test_detect_corporate_from_consultoria():
    assert detect_industry("consultoría de auditoría empresarial") == "corporate"


def test_detect_returns_none_for_unrecognized():
    assert detect_industry("necesito una página web para mis fotos") is None


def test_detect_is_case_insensitive():
    assert detect_industry("GIMNASIO crossfit") == "fitness"


def test_detect_returns_first_match():
    result = detect_industry("gimnasio con restaurante")
    assert result in INDUSTRY_KEYWORDS


# ── set / get / clear ─────────────────────────────────────────────────────────

def test_set_and_get_industry():
    set_mock_industry("fitness")
    assert get_mock_industry() == "fitness"


def test_clear_industry():
    set_mock_industry("medical")
    clear_mock_industry()
    assert get_mock_industry() is None


def test_set_none_clears():
    set_mock_industry("startup")
    set_mock_industry(None)
    assert get_mock_industry() is None


# ── load_industry_mock ────────────────────────────────────────────────────────

FALLBACK = {"source": "fallback"}


def test_load_returns_fallback_when_no_industry():
    result = load_industry_mock("project", FALLBACK)
    assert result == FALLBACK


def test_load_returns_fallback_for_unknown_artifact():
    set_mock_industry("fitness")
    result = load_industry_mock("nonexistent_artifact", FALLBACK)
    assert result == FALLBACK


def test_load_fitness_project_from_file(monkeypatch):
    monkeypatch.setattr(registry_module, "_active_industry", "fitness")
    monkeypatch.setattr(registry_module, "MOCKS_DIR", MOCKS_DIR)
    result = load_industry_mock("project", FALLBACK)
    assert result != FALLBACK
    assert isinstance(result, dict)
    assert "business_name" in result or "industry" in result or len(result) > 1


def test_load_returns_deepcopy_of_fallback():
    result = load_industry_mock("project", FALLBACK)
    result["source"] = "modified"
    assert FALLBACK["source"] == "fallback"


def test_load_all_industries_all_artifacts(monkeypatch):
    """All 30 mock files must be loadable as valid JSON."""
    monkeypatch.setattr(registry_module, "MOCKS_DIR", MOCKS_DIR)
    industries = ["fitness", "restaurant", "lawyer", "medical", "startup", "corporate"]
    artifacts = ["project", "functional_spec", "layout", "branding", "content"]
    for industry in industries:
        monkeypatch.setattr(registry_module, "_active_industry", industry)
        for artifact in artifacts:
            result = load_industry_mock(artifact, FALLBACK)
            assert result != FALLBACK, f"mocks/{industry}/{artifact}.json not loaded"
            assert isinstance(result, dict), f"mocks/{industry}/{artifact}.json is not a dict"


# ── available_industries / available_mock_artifacts ───────────────────────────

def test_available_industries_contains_six(monkeypatch):
    monkeypatch.setattr(registry_module, "MOCKS_DIR", MOCKS_DIR)
    industries = available_industries()
    assert len(industries) == 6
    for name in ["fitness", "restaurant", "lawyer", "medical", "startup", "corporate"]:
        assert name in industries


def test_available_mock_artifacts_fitness(monkeypatch):
    monkeypatch.setattr(registry_module, "MOCKS_DIR", MOCKS_DIR)
    artifacts = available_mock_artifacts("fitness")
    assert len(artifacts) == 6
    assert "project.json" in artifacts
    assert "content.json" in artifacts


def test_available_mock_artifacts_nonexistent_industry(monkeypatch):
    monkeypatch.setattr(registry_module, "MOCKS_DIR", MOCKS_DIR)
    assert available_mock_artifacts("fantasy") == []


def test_available_industries_empty_when_no_mocks_dir(monkeypatch, tmp_path):
    monkeypatch.setattr(registry_module, "MOCKS_DIR", tmp_path / "nonexistent")
    assert available_industries() == []


# ── Mock JSON content validity ────────────────────────────────────────────────

def test_all_mock_files_are_valid_json():
    """All 30 mock files must parse without errors."""
    for path in MOCKS_DIR.rglob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        assert isinstance(data, dict), f"{path} is not a JSON object"


def test_project_mocks_have_required_fields():
    required_keys = {"business_name", "industry", "location"}
    for industry_dir in MOCKS_DIR.iterdir():
        if not industry_dir.is_dir():
            continue
        project_file = industry_dir / "project.json"
        if not project_file.exists():
            continue
        data = json.loads(project_file.read_text(encoding="utf-8"))
        for key in required_keys:
            assert key in data, f"mocks/{industry_dir.name}/project.json missing '{key}'"


def test_content_mocks_have_sections():
    for industry_dir in MOCKS_DIR.iterdir():
        if not industry_dir.is_dir():
            continue
        content_file = industry_dir / "content.json"
        if not content_file.exists():
            continue
        data = json.loads(content_file.read_text(encoding="utf-8"))
        assert "sections" in data, f"mocks/{industry_dir.name}/content.json missing 'sections'"
        assert isinstance(data["sections"], list), f"mocks/{industry_dir.name}/content.json sections is not a list"


def test_branding_mocks_have_colors():
    for industry_dir in MOCKS_DIR.iterdir():
        if not industry_dir.is_dir():
            continue
        branding_file = industry_dir / "branding.json"
        if not branding_file.exists():
            continue
        data = json.loads(branding_file.read_text(encoding="utf-8"))
        assert "primary_color" in data, f"mocks/{industry_dir.name}/branding.json missing 'primary_color'"
