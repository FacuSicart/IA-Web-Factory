"""
Mock Registry — industry-aware mock selection for offline development.

Provides deterministic industry detection from brief text and loads
per-industry mock JSON files from the mocks/ directory.

Usage in agents::

    from core.mock_registry import detect_industry, set_mock_industry, load_industry_mock

    # In BriefTranslatorAgent.run() — detect and activate industry context:
    set_mock_industry(detect_industry(brief))

    # In any LLM agent — load from file or fall back to hardcoded dict:
    raw = call_llm(system_prompt, user_message, load_industry_mock("content", MOCK))

The singleton _active_industry is reset by clear_mock_industry() or set to None.
Tests should call clear_mock_industry() in teardown to avoid cross-test contamination.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Optional

_active_industry: Optional[str] = None

MOCKS_DIR = Path("mocks")

INDUSTRY_KEYWORDS: dict[str, list[str]] = {
    "fitness": [
        "gimnasio", "gym", "fitness", "crossfit", "yoga", "pilates",
        "entrenamiento", "musculacion", "musculación", "deporte", "atletismo",
        "boxeo", "natacion", "natación", "spinning",
    ],
    "restaurant": [
        "restaurante", "restaurant", "comida", "gastronomia", "gastronomía",
        "bar ", "cafe ", "café ", "cocina", "chef", "menú", "menu",
        "bistro", "parrilla", "pizzeria", "pizzería", "cantina", "bodega",
    ],
    "lawyer": [
        "abogado", "abogada", "estudio juridico", "jurídico", "juridico",
        "legal", "derecho", "bufete", "notaria", "notaría",
        "litigio", "contrato", "corporativo juridico",
    ],
    "medical": [
        "médico", "medico", "clínica", "clinica", "salud", "doctor",
        "odontología", "odontologia", "psicología", "psicologia",
        "fisioterapia", "veterinaria", "farmacia", "hospital", "consultorio",
        "nutricion", "nutrición",
    ],
    "startup": [
        "startup", "tech", "saas", "software", "tecnologia",
        "tecnología", "plataforma", "inteligencia artificial",
        "desarrollo web", "producto digital", "aplicacion", "aplicación",
    ],
    "corporate": [
        "empresa", "corporativo", "corporativa", "consultoría", "consultoria",
        "servicios profesionales", "holding", "grupo empresarial",
        "logística", "logistica", "manufactura", "industria", "b2b",
        "contabilidad", "auditoria", "auditoría",
    ],
}


def detect_industry(text: str) -> Optional[str]:
    """Return the best-matching industry key for *text*, or None if no match."""
    lower = text.lower()
    for industry, keywords in INDUSTRY_KEYWORDS.items():
        for kw in keywords:
            if kw in lower:
                return industry
    return None


def set_mock_industry(industry: Optional[str]) -> None:
    global _active_industry
    _active_industry = industry


def get_mock_industry() -> Optional[str]:
    return _active_industry


def clear_mock_industry() -> None:
    global _active_industry
    _active_industry = None


def load_industry_mock(artifact_name: str, fallback: dict) -> dict:
    """Return mock data from mocks/{industry}/{artifact_name}.json.

    Falls back to *fallback* when:
    - no industry is active
    - the mock directory or file does not exist
    - the file cannot be parsed
    """
    if _active_industry:
        mock_path = MOCKS_DIR / _active_industry / f"{artifact_name}.json"
        if mock_path.exists():
            try:
                return json.loads(mock_path.read_text(encoding="utf-8"))
            except Exception:
                pass
    return copy.deepcopy(fallback)


def available_industries() -> list[str]:
    """Return sorted list of industries that have a mocks/ subdirectory."""
    if not MOCKS_DIR.exists():
        return []
    return sorted(
        d.name
        for d in MOCKS_DIR.iterdir()
        if d.is_dir() and not d.name.startswith(".")
    )


def available_mock_artifacts(industry: str) -> list[str]:
    """Return sorted list of artifact JSON filenames for *industry*."""
    industry_dir = MOCKS_DIR / industry
    if not industry_dir.exists():
        return []
    return sorted(f.name for f in industry_dir.iterdir() if f.suffix == ".json")
