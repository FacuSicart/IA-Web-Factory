from tests.conftest import load_json


def test_assets_agent_detects_and_copies_assets(workspace_factory):
    workspace = workspace_factory(with_assets=True)

    from agents.assets_agent import AssetsAgent

    assets = AssetsAgent().run()
    assert assets == load_json(workspace / "output" / "artifacts" / "assets.json")
    assert assets["logo"] == "assets/logo.png"
    assert assets["favicon"] == "assets/favicon.ico"
    assert assets["hero"] == "assets/hero.jpg"
    assert assets["gallery"] == ["assets/gallery/image1.jpg"]
    assert assets["team"] == ["assets/team/member1.jpg"]

    for rel in [assets["logo"], assets["favicon"], assets["hero"], *assets["gallery"], *assets["team"]]:
        assert (workspace / "output" / "site" / rel).exists()


def test_assets_agent_empty_assets_allows_placeholder(workspace_factory):
    workspace = workspace_factory(with_assets=False)

    from agents.assets_agent import AssetsAgent

    assets = AssetsAgent().run()
    assert assets["logo"] == ""
    assert assets["favicon"] == ""
    assert assets["hero"] == ""
    assert assets["gallery"] == []
    assert assets["team"] == []
