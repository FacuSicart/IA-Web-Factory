from tests.conftest import load_json


def test_business_profile_contains_company_contact_branding_and_assets(workspace_factory):
    workspace = workspace_factory(
        brief="""
        Cliente: Cafe Norte
        Restaurante en Colegiales, Buenos Aires.
        Estilo calido con colores negro, blanco y naranja.
        Instagram: https://instagram.com/cafenorte
        """
    )

    from agents.brief_translator_agent import BriefTranslatorAgent
    from agents.business_profile_agent import BusinessProfileAgent

    BriefTranslatorAgent().run()
    profile = BusinessProfileAgent().run()

    assert profile == load_json(workspace / "output" / "artifacts" / "business_profile.json")
    assert profile["company"]["name"]
    assert profile["company"]["industry"]
    assert profile["company"]["location"] is not None
    assert "target_audience" in profile["company"]
    assert profile["company"]["tone"] is not None
    assert profile["company"]["values"]
    assert "contact" in profile
    assert "branding" in profile
    assert "assets" in profile
    assert profile["contact"]["instagram"]
    assert profile["contact"]["whatsapp"] == ""
    assert profile["contact"]["email"] == ""


def test_business_profile_does_not_invent_missing_contact(workspace_factory):
    workspace_factory(brief="Cliente: Sin Contacto. Consultora en Mendoza. Sitio one page.")

    from agents.brief_translator_agent import BriefTranslatorAgent
    from agents.business_profile_agent import BusinessProfileAgent

    BriefTranslatorAgent().run()
    profile = BusinessProfileAgent().run()
    contact = profile["contact"]

    assert contact["phone"] == ""
    assert contact["whatsapp"] == ""
    assert contact["email"] == ""
    assert contact["facebook"] == ""
    assert contact["linkedin"] == ""
