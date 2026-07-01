import json
from pathlib import Path

import pytest

from tests.conftest import load_json


def test_branding_override_block_appears_in_css(run_pipeline_in_workspace):
    workspace = run_pipeline_in_workspace(with_assets=True)
    css = (workspace / "output" / "site" / "styles.css").read_text(encoding="utf-8")
    assert "BRANDING OVERRIDE" in css


def test_branding_accent_color_in_css(run_pipeline_in_workspace):
    workspace = run_pipeline_in_workspace(with_assets=True)
    css = (workspace / "output" / "site" / "styles.css").read_text(encoding="utf-8")
    branding = load_json(workspace / "output" / "artifacts" / "branding.json")
    assert branding["accent_color"] in css


def test_branding_colors_all_appear_in_css(run_pipeline_in_workspace):
    workspace = run_pipeline_in_workspace(with_assets=True)
    css = (workspace / "output" / "site" / "styles.css").read_text(encoding="utf-8")
    branding = load_json(workspace / "output" / "artifacts" / "branding.json")
    for field in ("primary_color", "accent_color", "background_color", "text_color"):
        value = branding.get(field, "")
        if value:
            assert value in css, f"Expected branding.{field}={value!r} in styles.css"


def test_branding_theme_color_meta_tag_uses_accent(run_pipeline_in_workspace):
    workspace = run_pipeline_in_workspace(with_assets=True)
    html = (workspace / "output" / "site" / "index.html").read_text(encoding="utf-8")
    branding = load_json(workspace / "output" / "artifacts" / "branding.json")
    accent = branding.get("accent_color", "")
    if accent:
        assert f'content="{accent}"' in html


def test_missing_branding_json_does_not_crash(workspace_factory):
    workspace = workspace_factory(with_assets=True)
    from core.orchestrator import run_pipeline

    artifacts = workspace / "output" / "artifacts"
    branding_path = artifacts / "branding.json"

    run_pipeline()

    branding_path.unlink(missing_ok=True)

    # Re-run only the FrontendBuilderAgent with branding.json absent
    import os
    os.chdir(workspace)
    from agents.frontend_builder_agent import FrontendBuilderAgent

    # page_spec.json and content.json exist from the full run; branding.json was deleted
    agent = FrontendBuilderAgent()
    agent.run()  # must not raise

    css = (workspace / "output" / "site" / "styles.css").read_text(encoding="utf-8")
    assert "THEME:" in css


def test_branding_override_css_variables_format(run_pipeline_in_workspace):
    workspace = run_pipeline_in_workspace(with_assets=True)
    css = (workspace / "output" / "site" / "styles.css").read_text(encoding="utf-8")
    branding = load_json(workspace / "output" / "artifacts" / "branding.json")

    override_start = css.find("BRANDING OVERRIDE")
    assert override_start != -1

    override_block = css[override_start:]
    assert "--color-heading:" in override_block
    assert "--color-accent:" in override_block
    assert "--color-bg:" in override_block
    assert "--color-text:" in override_block
