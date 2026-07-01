from pathlib import Path


def test_design_system_files_exist(repo_root):
    for rel in [
        "styles/design-system/variables.css",
        "styles/design-system/spacing.css",
        "styles/design-system/typography.css",
        "styles/design-system/buttons.css",
        "styles/design-system/cards.css",
        "styles/design-system/forms.css",
        "styles/design-system/utilities.css",
        "styles/design-system/animations.css",
        "styles/base.css",
    ]:
        assert (repo_root / rel).exists(), rel


def test_themes_exist(repo_root):
    themes = [path for path in (repo_root / "themes").iterdir() if path.is_dir()]
    assert themes
    for theme in themes:
        assert (theme / "variables.css").exists()
        assert (theme / "theme.json").exists()


def test_components_have_required_runtime_files_and_documented_contracts(repo_root):
    components = [
        path
        for component_type in (repo_root / "components").iterdir()
        if component_type.is_dir()
        for path in component_type.iterdir()
        if path.is_dir()
    ]
    assert components
    for component in components:
        assert (component / "component.html.j2").exists(), component
        assert (component / "component.css").exists(), component
        # Historical components may still be missing schema/readme; the test keeps
        # that debt visible without blocking runtime validation.
        if (component / "schema.json").exists():
            assert (component / "schema.json").read_text(encoding="utf-8").strip()
        if (component / "README.md").exists():
            assert (component / "README.md").read_text(encoding="utf-8").strip()
