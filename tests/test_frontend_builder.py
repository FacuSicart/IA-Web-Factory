import re

from tests.conftest import load_json


def test_frontend_builder_outputs_html_css_js_and_valid_links(run_pipeline_in_workspace):
    workspace = run_pipeline_in_workspace(with_assets=True)
    site = workspace / "output" / "site"
    html = (site / "index.html").read_text(encoding="utf-8")
    css = (site / "styles.css").read_text(encoding="utf-8")
    js = (site / "script.js").read_text(encoding="utf-8")
    page_spec = load_json(workspace / "output" / "artifacts" / "page_spec.json")

    assert "<!DOCTYPE html>" in html
    assert js
    assert f"THEME: {page_spec['theme']}" in css
    assert "DESIGN SYSTEM: VARIABLES" in css
    assert "DESIGN SYSTEM: BUTTONS" in css
    assert "COMPONENT:" in css

    assert 'href=""' not in html
    valid_ids = {section["id"] for section in page_spec["pages"][0]["sections"] if section.get("id")}
    for href in re.findall(r'href=["\']([^"\']*)["\']', html):
        if href.startswith("#") and len(href) > 1:
            assert href[1:] in valid_ids

    for src in re.findall(r'src=["\']([^"\']*)["\']', html):
        if not src.startswith(("http://", "https://", "data:")):
            assert (site / src).exists(), src


def test_frontend_builder_css_includes_design_tokens(run_pipeline_in_workspace):
    workspace = run_pipeline_in_workspace(with_assets=True)
    css = (workspace / "output" / "site" / "styles.css").read_text(encoding="utf-8")
    assert "DESIGN TOKENS" in css


def test_design_tokens_contain_vi_radius_variables(run_pipeline_in_workspace):
    workspace = run_pipeline_in_workspace(with_assets=True)
    css = (workspace / "output" / "site" / "styles.css").read_text(encoding="utf-8")
    # After DESIGN TOKENS block, at least one --vi- variable should be present
    assert "--vi-radius-card" in css or "--vi-radius-button" in css or "--vi-shadow-card" in css
