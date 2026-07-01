from tests.conftest import load_json


def test_page_spec_has_theme_sections_unique_ids_and_internal_nav(run_pipeline_in_workspace):
    workspace = run_pipeline_in_workspace(with_assets=True)
    page_spec = load_json(workspace / "output" / "artifacts" / "page_spec.json")

    assert page_spec["theme"]
    sections = page_spec["pages"][0]["sections"]
    assert sections

    ids = [section["id"] for section in sections if section.get("id")]
    assert len(ids) == len(set(ids))

    for section in sections:
        assert "type" in section
        assert "component" in section
        assert "data" in section

    navbar = sections[0]
    for item in navbar["data"]["navigation_items"]:
        assert item["url"].startswith("#")
        assert item["id"] in ids

    assert not any(
        item["url"].endswith(".html")
        for item in navbar["data"]["navigation_items"]
    )
