from core.file_manager import save_artifact


def test_branding_prefers_explicit_client_colors(workspace_factory):
    workspace_factory()
    save_artifact("project.json", {
        "business_name": "Marca Cliente",
        "industry": "gimnasio",
        "location": "Buenos Aires",
        "site_type": "one_page",
        "main_goal": "Captar clientes",
        "desired_style": "moderno",
        "requested_sections": ["hero", "contacto"],
        "requested_features": ["whatsapp"],
        "available_assets": {"logo": False, "texts": False, "images": False},
        "missing_info": [],
        "contact": {},
    })
    save_artifact("business_profile.json", {
        "company": {"name": "Marca Cliente", "industry": "gimnasio", "location": "Buenos Aires", "target_audience": "", "tone": "", "values": []},
        "branding": {"style": "moderno", "preferred_colors": ["#000000", "#ffffff", "#f97316"], "logo_available": False},
        "contact": {"phone": "", "whatsapp": "", "email": "", "instagram": "", "facebook": "", "linkedin": "", "address": "", "google_maps": "", "website": ""},
        "assets": {"logo": False, "favicon": False, "images": []},
    })
    save_artifact("assets.json", {"logo": "", "favicon": "", "hero": "", "gallery": [], "team": [], "other": [], "all": []})

    from agents.branding_agent import BrandingAgent

    branding = BrandingAgent().run()
    assert branding["primary_color"] == "#000000"
    assert branding["secondary_color"] == "#ffffff"
    assert branding["accent_color"] == "#f97316"
    assert branding["primary_color_source"] == "client"
    assert branding["secondary_color_source"] == "client"
    assert branding["accent_color_source"] == "client"


def test_branding_falls_back_to_theme_or_defaults(workspace_factory):
    workspace_factory()
    save_artifact("project.json", {
        "business_name": "Sin Marca",
        "industry": "industria desconocida",
        "location": None,
        "site_type": "one_page",
        "main_goal": "Informar",
        "desired_style": None,
        "requested_sections": ["hero"],
        "requested_features": [],
        "available_assets": {"logo": False, "texts": False, "images": False},
        "missing_info": [],
        "contact": {},
    })
    save_artifact("business_profile.json", {
        "company": {"name": "Sin Marca", "industry": "", "location": None, "target_audience": "", "tone": "", "values": []},
        "branding": {"style": "", "preferred_colors": [], "logo_available": False},
        "contact": {"phone": "", "whatsapp": "", "email": "", "instagram": "", "facebook": "", "linkedin": "", "address": "", "google_maps": "", "website": ""},
        "assets": {"logo": False, "favicon": False, "images": []},
    })
    save_artifact("assets.json", {"logo": "", "favicon": "", "hero": "", "gallery": [], "team": [], "other": [], "all": []})

    from agents.branding_agent import BrandingAgent

    branding = BrandingAgent().run()
    assert branding["primary_color"]
    assert branding["secondary_color"]
    assert branding["accent_color"]
    assert branding["typography_source"] in {"theme", "ai"}


def test_branding_agent_outputs_visual_identity(workspace_factory):
    workspace_factory()
    save_artifact("project.json", {
        "business_name": "FitZone",
        "industry": "fitness",
        "location": "Buenos Aires",
        "site_type": "one_page",
        "main_goal": "Captar clientes",
        "desired_style": "Energético y dinámico",
        "requested_sections": ["hero"],
        "requested_features": [],
        "available_assets": {"logo": False, "texts": False, "images": False},
        "missing_info": [],
        "contact": {},
    })
    save_artifact("business_profile.json", {
        "company": {"name": "FitZone", "industry": "fitness", "location": "Buenos Aires", "target_audience": "", "tone": "", "values": []},
        "branding": {"style": "", "preferred_colors": [], "logo_available": False},
        "contact": {"phone": "", "whatsapp": "", "email": "", "instagram": "", "facebook": "", "linkedin": "", "address": "", "google_maps": "", "website": ""},
        "assets": {"logo": False, "favicon": False, "images": []},
    })
    save_artifact("assets.json", {"logo": "", "favicon": "", "hero": "", "gallery": [], "team": [], "other": [], "all": []})

    from agents.branding_agent import BrandingAgent
    from core.visual_identity_resolver import ALL_PROPERTIES

    branding = BrandingAgent().run()
    assert "visual_identity" in branding
    vi = branding["visual_identity"]
    assert vi is not None
    for prop in ALL_PROPERTIES:
        assert prop in vi, f"visual_identity missing '{prop}'"


def test_visual_identity_property_has_correct_structure(workspace_factory):
    workspace_factory()
    save_artifact("project.json", {
        "business_name": "Test Co",
        "industry": "startup",
        "location": None,
        "site_type": "one_page",
        "main_goal": "Demo",
        "desired_style": None,
        "requested_sections": ["hero"],
        "requested_features": [],
        "available_assets": {"logo": False, "texts": False, "images": False},
        "missing_info": [],
        "contact": {},
    })
    save_artifact("business_profile.json", {
        "company": {"name": "Test Co", "industry": "startup", "location": None, "target_audience": "", "tone": "", "values": []},
        "branding": {"style": "", "preferred_colors": [], "logo_available": False},
        "contact": {"phone": "", "whatsapp": "", "email": "", "instagram": "", "facebook": "", "linkedin": "", "address": "", "google_maps": "", "website": ""},
        "assets": {"logo": False, "favicon": False, "images": []},
    })
    save_artifact("assets.json", {"logo": "", "favicon": "", "hero": "", "gallery": [], "team": [], "other": [], "all": []})

    from agents.branding_agent import BrandingAgent

    branding = BrandingAgent().run()
    vi = branding["visual_identity"]
    for prop, entry in vi.items():
        assert "value" in entry, f"{prop} missing 'value'"
        assert "source" in entry, f"{prop} missing 'source'"
        assert "confidence" in entry, f"{prop} missing 'confidence'"
        assert isinstance(entry["value"], str), f"{prop}.value not a string"
        assert isinstance(entry["confidence"], float), f"{prop}.confidence not a float"
        assert entry["source"] in {
            "client_explicit", "existing_brand", "industry_recommendation", "system_default"
        }, f"{prop} invalid source: {entry['source']}"


def test_visual_identity_client_explicit_from_desired_style(workspace_factory):
    workspace_factory()
    save_artifact("project.json", {
        "business_name": "La Cantina",
        "industry": "restaurant",
        "location": "Buenos Aires",
        "site_type": "one_page",
        "main_goal": "Reservas",
        "desired_style": "diseño cuadrado sin redondeo, sitio estático",
        "requested_sections": ["hero"],
        "requested_features": [],
        "available_assets": {"logo": False, "texts": False, "images": False},
        "missing_info": [],
        "contact": {},
    })
    save_artifact("business_profile.json", {
        "company": {"name": "La Cantina", "industry": "restaurant", "location": "Buenos Aires", "target_audience": "", "tone": "", "values": []},
        "branding": {"style": "", "preferred_colors": [], "logo_available": False},
        "contact": {"phone": "", "whatsapp": "", "email": "", "instagram": "", "facebook": "", "linkedin": "", "address": "", "google_maps": "", "website": ""},
        "assets": {"logo": False, "favicon": False, "images": []},
    })
    save_artifact("assets.json", {"logo": "", "favicon": "", "hero": "", "gallery": [], "team": [], "other": [], "all": []})

    from agents.branding_agent import BrandingAgent

    branding = BrandingAgent().run()
    vi = branding["visual_identity"]
    assert vi["corner_radius"]["value"] == "sharp"
    assert vi["corner_radius"]["source"] == "client_explicit"
    assert vi["animation_level"]["value"] == "none"
    assert vi["animation_level"]["source"] == "client_explicit"
