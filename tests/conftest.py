import importlib
import json
import os
import os
import shutil
import sys
import uuid
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


DEFAULT_BRIEF = """
Cliente: Estudio Juridico Altavista

Estudio juridico ubicado en Belgrano, Buenos Aires. Necesita una one page
profesional para conseguir consultas.

Rubro: legal
Objetivo principal: conseguir consultas iniciales.
Estilo deseado: profesional, limpio, elegante, con colores negro, blanco y naranja.

Debe incluir hero, servicios legales, preguntas frecuentes, ubicacion y contacto.
WhatsApp: +54 9 11 2345 6789
Email: contacto@altavista.test
Instagram: https://instagram.com/altavista.legal
Direccion: Av. Cabildo 1234, Belgrano, Buenos Aires
"""


@pytest.fixture(autouse=True)
def force_mock_llm(monkeypatch):
    monkeypatch.setenv("USE_MOCK_LLM", "true")
    monkeypatch.setenv("OPENAI_API_KEY", "")
    if "core.llm_client" in sys.modules:
        importlib.reload(sys.modules["core.llm_client"])


@pytest.fixture
def repo_root():
    return REPO_ROOT


@pytest.fixture
def workspace_factory(monkeypatch):
    created: list[Path] = []

    def _make(brief: str = DEFAULT_BRIEF, with_assets: bool = False) -> Path:
        root = REPO_ROOT / "output" / "test-workspaces"
        root.mkdir(parents=True, exist_ok=True)
        workspace = root / f"workspace-{uuid.uuid4().hex}"
        workspace.mkdir()
        created.append(workspace)

        for name in ["components", "themes", "styles", "templates", "prompts", "config", "assets", "schemas", "docs", ".ai", "mocks"]:
            src = REPO_ROOT / name
            if src.exists():
                shutil.copytree(src, workspace / name, ignore=shutil.ignore_patterns("__pycache__"))

        (workspace / "input" / "assets" / "gallery").mkdir(parents=True)
        (workspace / "input" / "assets" / "team").mkdir(parents=True)
        (workspace / "output" / "artifacts").mkdir(parents=True)
        (workspace / "output" / "site").mkdir(parents=True)
        (workspace / "input" / "brief.md").write_text(brief.strip(), encoding="utf-8")
        (workspace / "input" / "brief.txt").write_text(brief.strip(), encoding="utf-8")

        if with_assets:
            for rel in [
                "logo.png",
                "favicon.ico",
                "hero.jpg",
                "gallery/image1.jpg",
                "team/member1.jpg",
            ]:
                path = workspace / "input" / "assets" / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"test-asset")

        monkeypatch.chdir(workspace)
        return workspace

    yield _make

    os.chdir(REPO_ROOT)
    for workspace in created:
        if workspace.exists():
            shutil.rmtree(workspace, ignore_errors=True)


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def patch_agent(monkeypatch):
    """Replace an agent class in the registry for the duration of a test.

    Usage::

        def test_foo(workspace_factory, patch_agent):
            workspace = workspace_factory()
            patch_agent("BriefTranslatorAgent", MyMockAgent)
            from core.orchestrator import run_pipeline
            run_pipeline()
    """
    from core import agent_registry

    def _patch(agent_name: str, mock_class: type) -> None:
        monkeypatch.setitem(agent_registry._REGISTRY, agent_name, mock_class)

    return _patch


@pytest.fixture
def run_pipeline_in_workspace(workspace_factory):
    def _run(brief: str = DEFAULT_BRIEF, with_assets: bool = False) -> Path:
        workspace = workspace_factory(brief=brief, with_assets=with_assets)
        from core.orchestrator import run_pipeline

        run_pipeline()
        return workspace

    return _run
