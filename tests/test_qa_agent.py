from core.file_manager import save_artifact, save_site_file


def _base_artifacts(include_solution_profile=True, include_site_blueprint=True):
    save_artifact("content.json", {
        "site_title": "QA Test",
        "meta_description": "QA",
        "sections": [{"section_name": "hero", "headline": "Hola", "body": "Body", "cta_text": "Ir", "cta_link": "#missing", "items": []}],
        "whatsapp_number": None,
        "address": None,
        "email": "email-invalido",
        "instagram": "not-instagram",
    })
    save_artifact("layout.json", {"sections": [{"name": "hero", "order": 1, "is_cta": True, "sub_elements": []}], "main_cta": "Ir"})
    save_artifact("project.json", {
        "business_name": "QA",
        "industry": "test",
        "location": None,
        "site_type": "one_page",
        "main_goal": "QA",
        "desired_style": None,
        "requested_sections": ["hero"],
        "requested_features": [],
        "available_assets": {"logo": False, "texts": False, "images": False},
        "missing_info": [],
        "contact": {},
    })
    save_artifact("page_spec.json", {
        "theme": "minimal_light",
        "pages": [{"name": "index", "sections": [
            {"type": "hero", "component": "hero_split", "id": "hero", "label": "Inicio", "data": {}},
            {"type": "contact", "component": "contact_form", "id": "hero", "label": "Duplicado", "data": {}},
        ]}],
    })
    save_artifact("assets.json", {"logo": "", "favicon": "", "hero": "assets/missing.jpg", "gallery": [], "team": [], "other": [], "all": ["assets/missing.jpg"]})
    if include_solution_profile:
        save_artifact("solution_profile.json", {
            "solution_type": "one_page",
            "requested_solution_type": "one_page",
            "requested_platform": None,
            "requested_builder": None,
            "recommended_solution_type": "one_page",
            "technical_recommendation": {"platform": "html", "builder": "html_onepage", "reason": "test"},
            "delivery_recommendation": {"builder": "html_onepage", "reason": "test"},
            "fallback_builder": "html_onepage",
            "decision_source": "system_recommendation",
            "support_level": "native",
            "supported_now": True,
            "can_generate_preview": True,
            "complexity": "low",
            "page_strategy": {"mode": "single_page", "estimated_pages": 1},
            "required_capabilities": {
                "cms": False, "authentication": False, "roles": False,
                "payments": False, "inventory": False, "products": False,
                "orders": False, "booking": False, "blog": False,
                "contact_form": True, "whatsapp": False, "maps": False, "analytics": False,
            },
            "architecture_reasoning": ["test"],
            "warnings": [],
            "open_questions": [],
            "future_builders": [],
        })
    if include_site_blueprint:
        save_artifact("site_blueprint.json", {
            "site_type": "one_page",
            "navigation": {"mode": "single_page", "menu_style": "anchor_menu", "estimated_depth": 1},
            "pages": [{
                "slug": "/",
                "title": "Inicio",
                "purpose": "landing",
                "goal": "lead_generation",
                "priority": 1,
                "estimated_sections": ["hero", "contact"],
                "future_components": [],
            }],
            "page_relationships": [],
            "content_hierarchy": {
                "primary": ["hero", "services", "cta"],
                "secondary": [],
                "tertiary": ["contact"],
            },
            "cta_strategy": {
                "objective": "lead_generation",
                "primary_cta": "Solicitar consulta",
                "secondary_ctas": ["Ver servicios"],
                "distribution": "home_primary",
            },
            "content_distribution": {
                "home": ["hero", "services", "cta", "contact"],
                "separate_pages": [],
                "shared_sections": ["cta", "contact"],
                "deferred": [],
            },
            "future_sections": [],
            "architecture_reasoning": ["test"],
            "warnings": [],
            "open_questions": [],
        })
    save_site_file("index.html", '<a href="">x</a><a href="#missing">bad</a><img src="assets/missing.jpg">')


def test_qa_agent_detects_links_assets_contact_and_duplicate_ids(workspace_factory):
    workspace_factory()
    _base_artifacts()

    from agents.qa_agent import QAAgent

    report = QAAgent().run()
    messages = [issue["message"] for issue in report["issues"]]

    assert report["passed"] is False
    assert any('href=""' in message for message in messages)
    assert any("Anchor #missing" in message for message in messages)
    assert any("WhatsApp" in message for message in messages)
    assert any("Email" in message for message in messages)
    assert any("Link social" in message for message in messages)
    assert any("Recurso referenciado no existe" in message for message in messages)
    assert any("ID" in message and "duplicado" in message for message in messages)


def test_qa_agent_requires_solution_profile(workspace_factory):
    workspace_factory()
    _base_artifacts(include_solution_profile=False)

    from agents.qa_agent import QAAgent

    report = QAAgent().run()
    messages = [issue["message"] for issue in report["issues"]]

    assert report["passed"] is False
    assert any("solution_profile.json" in message for message in messages)


def test_qa_agent_requires_site_blueprint(workspace_factory):
    workspace_factory()
    _base_artifacts(include_site_blueprint=False)

    from agents.qa_agent import QAAgent

    report = QAAgent().run()
    messages = [issue["message"] for issue in report["issues"]]

    assert report["passed"] is False
    assert any("site_blueprint.json" in message for message in messages)
