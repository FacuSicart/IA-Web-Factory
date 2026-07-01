from typing import Optional, Literal
from pydantic import BaseModel


class VisualIdentityProperty(BaseModel):
    value: str
    source: Literal["client_explicit", "existing_brand", "industry_recommendation", "system_default"]
    confidence: float


class VisualIdentitySchema(BaseModel):
    mood: VisualIdentityProperty
    palette: VisualIdentityProperty
    spacing: VisualIdentityProperty
    corner_radius: VisualIdentityProperty
    shadow_style: VisualIdentityProperty
    button_style: VisualIdentityProperty
    card_style: VisualIdentityProperty
    hero_style: VisualIdentityProperty
    icon_style: VisualIdentityProperty
    typography_style: VisualIdentityProperty
    animation_level: VisualIdentityProperty
    imagery_style: VisualIdentityProperty
    section_density: VisualIdentityProperty
    cta_style: VisualIdentityProperty
    background_style: VisualIdentityProperty


class TechnicalRecommendationSchema(BaseModel):
    platform: str
    builder: str
    reason: str


class DeliveryRecommendationSchema(BaseModel):
    builder: str
    reason: str


class PageStrategySchema(BaseModel):
    mode: Literal["single_page", "multi_page"]
    estimated_pages: int


class RequiredCapabilitiesSchema(BaseModel):
    cms: bool = False
    authentication: bool = False
    roles: bool = False
    payments: bool = False
    inventory: bool = False
    products: bool = False
    orders: bool = False
    booking: bool = False
    blog: bool = False
    contact_form: bool = True
    whatsapp: bool = False
    maps: bool = False
    analytics: bool = False


class SolutionProfileSchema(BaseModel):
    solution_type: Literal[
        "one_page", "multi_page", "ecommerce", "booking", "membership",
        "institutional_site", "portfolio", "blog", "dashboard", "api", "unknown"
    ]
    requested_solution_type: Optional[Literal[
        "one_page", "multi_page", "institutional_site", "ecommerce", "booking",
        "membership", "portfolio", "blog", "dashboard", "api", "unknown"
    ]] = None
    requested_platform: Optional[str] = None
    requested_builder: Optional[str] = None
    recommended_solution_type: str
    technical_recommendation: TechnicalRecommendationSchema
    delivery_recommendation: DeliveryRecommendationSchema
    fallback_builder: str = "html_onepage"
    decision_source: Literal["client_explicit", "system_recommendation", "hybrid"]
    support_level: Literal["native", "partial", "preview", "unsupported"]
    supported_now: bool
    can_generate_preview: bool
    complexity: Literal["low", "medium", "high", "enterprise"]
    page_strategy: PageStrategySchema
    required_capabilities: RequiredCapabilitiesSchema
    architecture_reasoning: list[str]
    warnings: list[str]
    open_questions: list[str]
    future_builders: list[str]


class EstimatedSectionSchema(BaseModel):
    id: str
    label: str
    funnel_stage: str
    visual_weight: str


class SiteBlueprintNavigationSchema(BaseModel):
    mode: Literal["single_page", "multi_page"]
    menu_style: str
    estimated_depth: int


class SiteBlueprintPageSchema(BaseModel):
    slug: str
    title: str
    purpose: str
    goal: str
    priority: int
    estimated_sections: list[EstimatedSectionSchema]
    future_components: list[str]


class SiteBlueprintPageRelationshipSchema(BaseModel):
    from_page: str
    to_page: str
    relationship: str
    reason: str


class SiteBlueprintContentHierarchySchema(BaseModel):
    primary: list[str]
    secondary: list[str]
    tertiary: list[str]


class SiteBlueprintCTAStrategySchema(BaseModel):
    objective: str
    primary_cta: str
    secondary_ctas: list[str]
    distribution: str


class SiteBlueprintContentDistributionSchema(BaseModel):
    home: list[str]
    separate_pages: list[str]
    shared_sections: list[str]
    deferred: list[str]


class SiteBlueprintSchema(BaseModel):
    site_type: str
    navigation: SiteBlueprintNavigationSchema
    pages: list[SiteBlueprintPageSchema]
    page_relationships: list[SiteBlueprintPageRelationshipSchema]
    content_hierarchy: SiteBlueprintContentHierarchySchema
    cta_strategy: SiteBlueprintCTAStrategySchema
    content_distribution: SiteBlueprintContentDistributionSchema
    future_sections: list[str]
    architecture_reasoning: list[str]
    warnings: list[str]
    open_questions: list[str]


class ProjectSchema(BaseModel):
    business_name: Optional[str] = None
    industry: str
    location: Optional[str] = None
    site_type: Literal["one_page", "landing", "institutional", "ecommerce", "unknown"]
    main_goal: str
    desired_style: Optional[str] = None
    requested_sections: list[str]
    requested_features: list[str]
    available_assets: dict[str, bool]
    missing_info: list[str]
    contact: dict[str, str] = {}


class BusinessCompanySchema(BaseModel):
    name: Optional[str] = None
    industry: str = ""
    location: Optional[str] = None
    target_audience: str = ""
    tone: str = ""
    values: list[str] = []


class BusinessBrandingSchema(BaseModel):
    style: str = ""
    preferred_colors: list[str] = []
    logo_available: bool = False


class BusinessContactSchema(BaseModel):
    phone: str = ""
    whatsapp: str = ""
    email: str = ""
    instagram: str = ""
    facebook: str = ""
    linkedin: str = ""
    address: str = ""
    google_maps: str = ""
    website: str = ""


class BusinessAssetsSchema(BaseModel):
    logo: bool = False
    favicon: bool = False
    images: list[str] = []


class BusinessProfileSchema(BaseModel):
    company: BusinessCompanySchema
    branding: BusinessBrandingSchema
    contact: BusinessContactSchema
    assets: BusinessAssetsSchema


class AssetMetadataSchema(BaseModel):
    source: Literal["filename_inference"]
    subject: str
    style: str
    mood: Optional[str] = None
    confidence: float


class AssetsSchema(BaseModel):
    logo: str = ""
    favicon: str = ""
    hero: str = ""
    gallery: list[str] = []
    team: list[str] = []
    other: list[str] = []
    all: list[str] = []
    logo_metadata: Optional[AssetMetadataSchema] = None
    favicon_metadata: Optional[AssetMetadataSchema] = None
    hero_metadata: Optional[AssetMetadataSchema] = None
    gallery_metadata: list[AssetMetadataSchema] = []
    team_metadata: list[AssetMetadataSchema] = []


class FunctionalSpecSchema(BaseModel):
    scope: str
    pages: list[str]
    sections: list[str]
    features: list[str]
    constraints: list[str]
    pending_questions: list[str]
    deliverables: list[str]
    blueprint_context: Optional[dict] = None


class SectionLayout(BaseModel):
    name: str
    order: int
    is_cta: bool = False
    sub_elements: list[str] = []


class LayoutSchema(BaseModel):
    sections: list[SectionLayout]
    main_cta: str
    blueprint_context: Optional[dict] = None


class BrandingSchema(BaseModel):
    primary_color: str
    secondary_color: str
    accent_color: str
    background_color: str
    text_color: str
    font_heading: str
    font_body: str
    visual_tone: str
    button_style: str
    primary_color_source: str = "theme"
    secondary_color_source: str = "theme"
    accent_color_source: str = "theme"
    typography_source: str = "theme"
    logo_palette: list[str] = []
    visual_identity: Optional[VisualIdentitySchema] = None


class SectionContent(BaseModel):
    section_name: str
    headline: Optional[str] = None
    body: Optional[str] = None
    cta_text: Optional[str] = None
    cta_link: Optional[str] = None
    items: list[str] = []


class ContentSchema(BaseModel):
    site_title: str
    meta_description: str
    sections: list[SectionContent]
    whatsapp_number: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    instagram: Optional[str] = None
    facebook: Optional[str] = None
    linkedin: Optional[str] = None
    google_maps: Optional[str] = None
    website: Optional[str] = None


class QAIssue(BaseModel):
    severity: Literal["error", "warning", "info"]
    section: Optional[str] = None
    message: str


class QAReportSchema(BaseModel):
    passed: bool
    issues: list[QAIssue]
    summary: str


class ArtDirectionIssueSchema(BaseModel):
    severity: Literal["low", "medium", "high", "critical"]
    area: Literal[
        "strategy", "structure", "hierarchy", "visual_identity",
        "copy", "conversion", "components", "assets", "accessibility", "consistency"
    ]
    target: str
    problem: str
    evidence: str
    recommendation: str
    related_artifacts: list[str]


class ArtDirectionRecommendationSchema(BaseModel):
    priority: Literal["low", "medium", "high"]
    type: Literal[
        "layout", "visual_identity", "copy", "component_selection",
        "cta", "content_distribution", "asset_usage", "accessibility"
    ]
    target: str
    recommendation: str
    reason: str
    requires_regeneration: bool


class ArtDirectionScoresSchema(BaseModel):
    strategic_alignment: int
    visual_identity_fit: int
    content_hierarchy: int
    conversion_clarity: int
    component_fit: int
    asset_usage: int
    consistency: int


class ArtDirectionSchema(BaseModel):
    score: int
    approval_status: Literal["approved", "needs_revision", "rejected"]
    summary: str
    evaluated_artifacts: list[str]
    strengths: list[str]
    issues: list[ArtDirectionIssueSchema]
    recommendations: list[ArtDirectionRecommendationSchema]
    scores: ArtDirectionScoresSchema
    blocking_reasons: list[str]
    open_questions: list[str]
    architecture_reasoning: list[str]
