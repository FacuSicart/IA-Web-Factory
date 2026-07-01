from tests.conftest import load_json


def test_brief_translator_generates_project_with_contact_and_sections(workspace_factory):
    workspace = workspace_factory(
        brief="""
        Cliente: Club Naranja
        Gimnasio boutique en Palermo, Buenos Aires.
        Necesita una one_page para vender membresias.
        Colores: negro, blanco y naranja.
        Debe incluir hero, planes, horarios, equipo, ubicacion y contacto.
        Funcionalidades: WhatsApp, Google Maps, formulario.
        WhatsApp: +54 9 11 2345 6789
        Email: hola@clubnaranja.test
        """
    )

    from agents.brief_translator_agent import BriefTranslatorAgent

    data = BriefTranslatorAgent().run()
    project = load_json(workspace / "output" / "artifacts" / "project.json")

    assert data == project
    assert project["business_name"]
    assert project["industry"]
    assert project["location"] is not None
    assert project["site_type"] == "one_page"
    assert project["main_goal"]
    assert project["requested_sections"]
    assert project["requested_features"]
    assert isinstance(project["available_assets"], dict)
    assert "missing_info" in project
    assert project["contact"]["whatsapp"] == "5491123456789"
    assert project["contact"]["email"] == "hola@clubnaranja.test"
