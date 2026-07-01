from pathlib import Path

from tests.conftest import load_json


def test_pipeline_completes_in_mock_mode(run_pipeline_in_workspace):
    workspace = run_pipeline_in_workspace(with_assets=True)

    artifacts = workspace / "output" / "artifacts"
    for name in [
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
        "qa_report.json",
    ]:
        assert (artifacts / name).exists(), name

    site = workspace / "output" / "site"
    for name in ["index.html", "styles.css", "script.js"]:
        assert (site / name).exists(), name

    assert load_json(artifacts / "qa_report.json")["passed"] is True
