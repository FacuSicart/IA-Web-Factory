def test_required_documentation_exists(repo_root):
    for rel in [
        "START_HERE.md",
        "CONTEXT.md",
        "VISION.md",
        ".ai/DEVELOPER_GUIDE.md",
        "docs/ARCHITECTURE.md",
        "docs/AGENTS.md",
        "docs/ROADMAP.md",
        "docs/TODO.md",
        "docs/SESSION_LOG.md",
        "docs/DECISIONS.md",
    ]:
        assert (repo_root / rel).exists(), rel


def test_context_mentions_pipeline_12_steps(repo_root):
    context = (repo_root / "CONTEXT.md").read_text(encoding="utf-8")
    assert "12 pasos" in context
    assert "BusinessProfileAgent" in context
    assert "AssetsAgent" in context
    assert "SolutionArchitectAgent" in context
    assert "SiteBlueprintAgent" in context
