# Roadmap - AI Web Factory MVP

## MVP v1 - Base multiagente (completado 2026-06-29)

- [x] Estructura de proyecto y directorios
- [x] Schemas Pydantic para artefactos
- [x] LLM Client con soporte mock y OpenAI
- [x] File Manager
- [x] Orchestrator
- [x] BriefTranslatorAgent
- [x] FunctionalAnalystAgent
- [x] UXStructureAgent
- [x] BrandingAgent
- [x] CopyAgent
- [x] FrontendBuilderAgent
- [x] QAAgent
- [x] Modo mock funcional
- [x] Modo real con OpenAI
- [x] Documentacion inicial

## MVP v1.1 - Component Library & Theme System (completado 2026-06-29)

- [x] Component Library inicial
- [x] Theme System inicial
- [x] PageSpecAgent deterministico
- [x] Builder Jinja2 basado en componentes
- [x] Navegacion one-page por anchors
- [x] Navbar dinamico desde `navigation_items`
- [x] QA de anchors y links basicos

## MVP v1.1.2 - Normalizacion documental posterior a Fase 2 (completado 2026-06-29)

- [x] Documentar estado real de 43 componentes
- [x] Documentar estado real de 10 themes
- [x] Documentar Design System modular
- [x] Marcar `styles/base.css` como legado
- [x] Documentar variantes por industria en `PageSpecAgent`
- [x] Documentar QA ampliado
- [x] Documentar assets placeholder
- [x] Documentar `config/design_rules.json`
- [x] Confirmar existencia de `.ai/DEVELOPER_GUIDE.md`
- [x] Preparar prioridades de v1.2

## v1.2.0 - Fase 2.5 Business Profile & Client Assets (completado 2026-06-29)

- [x] Nuevo artefacto `business_profile.json`
- [x] `BusinessProfileAgent` inmediatamente despues de `BriefTranslatorAgent`
- [x] Nuevo artefacto `assets.json`
- [x] `AssetsAgent` sin IA para detectar `input/assets/`
- [x] Configuracion de assets en `config/assets.json`
- [x] Soporte `input/brief.md` con fallback a `input/brief.txt`
- [x] Extraccion deterministica de telefono, WhatsApp, email, redes, direccion, Google Maps y website
- [x] Branding intelligence con fuentes de decision
- [x] Copia de assets reales a `output/site/assets/`
- [x] Uso de logo, favicon e imagen hero real cuando existen
- [x] Fallback seguro a placeholders cuando no existen assets
- [x] QA ampliado para assets, placeholders, WhatsApp, email y links sociales

## v1.2.1 - Fase 2.6 Automated Test Suite (completado 2026-06-29)

- [x] Agregar `pytest` a `requirements.txt`
- [x] Crear `pytest.ini`
- [x] Crear `run_tests.py`
- [x] Crear estructura `tests/`
- [x] Test de pipeline completo en modo mock
- [x] Tests de BriefTranslator, BusinessProfile, Assets, Branding, PageSpec, Builder y QA
- [x] Tests de Design System y documentacion
- [x] Workspaces temporales para no tocar archivos productivos
- [x] Fix de contaminacion de mocks en `core/llm_client.py`

## v1.2.2 - Fase 2.7 Artifact Contracts & Pipeline Validation (completado 2026-06-29)

- [x] Crear carpeta `schemas/`
- [x] Agregar JSON Schema para artifacts obligatorios
- [x] Agregar `workspace.schema.json` como preparacion futura
- [x] Crear `core/schema_validator.py`
- [x] Agregar dependencia `jsonschema`
- [x] Validar cada artifact desde `core/orchestrator.py` despues del agente productor
- [x] Detener pipeline inmediatamente ante artifact invalido
- [x] Mostrar error con productor, artifact, campo y motivo
- [x] Agregar validacion de schemas en `QAAgent`
- [x] Agregar `tests/test_schema_validation.py`
- [x] Documentar contratos por agente en `docs/AGENTS.md`
- [x] Registrar decision arquitectonica de artifacts como contratos formales

## v1.2.3 - Fase 2.8 Orchestrator Hardening (completado 2026-06-29)

- [x] `core/errors.py` con excepciones tipadas: `PipelineError`, `AgentExecutionError`, `ArtifactValidationError`, `MissingArtifactError`, `ConfigurationError`
- [x] Step wrapper `_run_step()` con pre-check, post-check, duracion y captura de excepciones
- [x] `output/artifacts/pipeline_result.json` generado siempre, incluso en failure
- [x] Logging estructurado en `logs/run-YYYYMMDD-HHMMSS.log` por ejecucion
- [x] `config/orchestrator.json` con `stop_on_error`, `max_retries`, `retry_agents`, `log_level`
- [x] Consola clara: `[N/12] Agent... OK (0.42s)` o `FAILED` con razon y path al log
- [x] `tests/test_orchestrator_hardening.py` con 12 tests nuevos
- [x] Suite en 33 tests pasando (acumulado v1.5.0: 240)

## v1.2.4 - Fase 2.9 Pipeline Engine (completado 2026-06-29)

- [x] `config/pipeline_definition.yaml` — definicion declarativa del pipeline de 12 pasos
- [x] `core/pipeline_loader.py` — carga y valida YAML: campos, IDs unicos, depends_on, ciclos
- [x] `core/agent_registry.py` — registro de los 12 agentes; engine resuelve solo via registro
- [x] `core/execution_engine.py` — motor de ejecucion: pre-check, resolucion via registry, post-validacion, logging, pipeline_result
- [x] `config/pipeline.json` — config del pipeline: default_pipeline, validate_dependencies, validate_schemas, stop_on_error
- [x] `pipeline_result.json` extendido con `pipeline_name` y `pipeline_version`
- [x] `core/orchestrator.py` simplificado: carga config → carga YAML → ejecuta engine
- [x] `tests/test_agent_registry.py`, `tests/test_pipeline_loader.py`, `tests/test_execution_engine.py` — 31 tests nuevos
- [x] Suite en 64 tests pasando
- [x] `python main.py` produce exactamente el mismo resultado que la version anterior

## v1.3.0 - Fase 2.10 Visual Core Cleanup (completado 2026-06-29)

- [x] `config/page_spec_rules.json` — `theme_map`, `variant_map`, `section_id_map`, `section_component_map`, `hero_stats` externalizados
- [x] `PageSpecAgent` carga reglas en runtime con fallback a dicts Python
- [x] `select_theme`, `select_variant`, `select_component` aceptan parametro opcional `rules`
- [x] `FrontendBuilderAgent` carga `branding.json` e inyecta bloque CSS override con colores del cliente
- [x] `FrontendBuilderAgent._validate_component_data()` — valida component data contra `schema.json` antes de render
- [x] `ComponentValidationError` en `core/errors.py`
- [x] `navbar_modern/schema.json` corregido (campo `nav_links` → `navigation_items`)
- [x] Cascada CSS final: `theme/variables.css` → `BRANDING OVERRIDE` → `design-system/*.css` → `component.css`
- [x] 21 tests nuevos; suite total: 85 tests pasando

## v1.4.0 - Fase 3: Project Workspace Engine (completado 2026-06-29)

- [x] `core/workspace_context.py` — `WorkspaceContext` con todas las propiedades de path y `start_execution()`
- [x] `core/workspace_manager.py` — CRUD workspaces, migracion legacy, indexacion refs/notas/brand, snapshots, metadata
- [x] `core/file_manager.py` — patron fallback hibrido: workspace paths si activo, legacy `output/` si no
- [x] `core/execution_engine.py` — logs y artifacts dirs workspace-aware
- [x] `core/orchestrator.py` — acepta `workspace_name`, gestiona ciclo de vida completo
- [x] `main.py` — `argparse --workspace NAME` (default: "default")
- [x] `agents/assets_agent.py`, `qa_agent.py`, `frontend_builder_agent.py` — workspace-aware
- [x] `tests/test_workspace_context.py`, `test_workspace_manager.py`, `test_workspace_pipeline.py` — 42 tests nuevos
- [x] Suite total: 127 tests pasando
- [x] `python main.py --workspace fitzone-studio` funciona end-to-end
- [x] Modo legacy `python main.py` sin `--workspace` sigue funcionando (backward compat)
- [x] Cada ejecucion genera `executions/run-XXXX/` con snapshot de artifacts + output + execution.json

## v1.5.0 - Fase 3.1: Developer Experience & Project Health (completado 2026-06-30)

- [x] `core/mock_registry.py` — deteccion de industria por keywords, carga de mocks por industria
- [x] `mocks/{fitness,restaurant,lawyer,medical,startup,corporate}/` — 36 archivos JSON (6 industrias x 6 artifacts)
- [x] `BriefTranslatorAgent` detecta industria y activa mock correspondiente
- [x] Agentes LLM (BriefTranslator, FunctionalAnalyst, UXStructure, Branding, Copy) usan `load_industry_mock`
- [x] `core/template_validator.py` — `TemplateIssue`, `validate_template_syntax`, `validate_template_schema_compat`, `validate_page_templates`, `validate_all_templates`
- [x] `TemplateBuildError` en `core/errors.py`
- [x] `FrontendBuilderAgent` llama a `validate_page_templates` antes del render loop
- [x] `tools/verify_docs.py` — Documentation Health Check con exit code != 0 en errores
- [x] `tools/verify_workspace.py` — Workspace Health Check con exit code != 0 en errores criticos
- [x] `tools/find_legacy_paths.py` — detector de rutas legacy hardcodeadas
- [x] `tests/test_mock_registry.py` — 40+ tests para mock registry
- [x] `tests/test_template_validator.py` — 24 tests para template validator
- [x] `tests/test_verify_docs.py` — 12 tests para verify_docs
- [x] `tests/test_verify_workspace.py` — 20 tests para verify_workspace
- [x] `tests/test_find_legacy_paths.py` — 17 tests para find_legacy_paths
- [x] `tests/conftest.py` actualizado: copia `mocks/` al workspace de test
- [x] Suite total: 240 tests pasando

## v1.6.0 - Fase 3.2: Visual Identity Engine (completado 2026-06-30)

- [x] `config/visual_identity_rules.json` — perfiles de 15 propiedades para 6 industrias + default
- [x] `core/visual_identity_resolver.py` — jerarquia client_explicit (1.0) > existing_brand (0.9) > industry_recommendation (0.75) > system_default (0.5)
- [x] Deteccion de preferencias explicitas del cliente desde `desired_style` por keywords
- [x] Deteccion de preferencias del negocio desde `business_profile.branding.style` (existing_brand)
- [x] `core/schemas.py` — `VisualIdentityProperty`, `VisualIdentitySchema`, `BrandingSchema.visual_identity`
- [x] `schemas/branding.schema.json` — `visual_identity` como propiedad opcional con `$defs/vi_property`
- [x] `BrandingAgent` llama a `VisualIdentityResolver` y agrega `visual_identity` a `branding.json`
- [x] `FrontendBuilderAgent._build_design_token_override()` — genera Design Tokens CSS (`--vi-radius-*`, `--vi-shadow-*`, `--vi-section-padding`, `--vi-transition-*`)
- [x] Cascada CSS actualizada: theme → BRANDING OVERRIDE → DESIGN TOKENS → design-system → components
- [x] Los 6 mocks de branding (`mocks/*/branding.json`) tienen `visual_identity` representativa por industria
- [x] `tests/test_visual_identity_resolver.py` — 30 tests: estructura, jerarquia, confianza, deteccion, brand_style, file loading
- [x] 5 tests nuevos en `test_branding_agent.py` y `test_frontend_builder.py`
- [x] Suite total: 275 tests pasando
- [x] Decision arquitectonica: "La identidad visual es un contrato independiente del Theme"

## v1.7.0 - Fase 4: Solution Architect Agent (completado 2026-06-30)

- [x] `agents/solution_architect_agent.py` — agente deterministico de estrategia de solucion
- [x] `config/platform_capabilities.json` — registro de Builders disponibles (html_onepage nativo; resto unsupported)
- [x] `schemas/solution_profile.schema.json` — contrato del artifact `solution_profile.json`
- [x] `core/schemas.py` — `SolutionProfileSchema`, `TechnicalRecommendationSchema`, `DeliveryRecommendationSchema`, `PageStrategySchema`, `RequiredCapabilitiesSchema`
- [x] `core/agent_registry.py` — registra `SolutionArchitectAgent`
- [x] `config/pipeline_definition.yaml` — `solution_architect` entre `assets` y `site_blueprint`
- [x] Deteccion de builder/plataforma explicita del cliente ("quiero woocommerce" → requested_builder)
- [x] Inferencia de `solution_type` desde keywords (ecommerce, booking, membership, blog, portfolio, institutional_site, one_page)
- [x] `page_strategy` (single_page/multi_page, estimated_pages) segun solution_type
- [x] `required_capabilities` (13 capacidades) inferidas desde texto, tipo y business_profile
- [x] `technical_recommendation` — builder tecnico ideal (woocommerce, wordpress, nextjs, html_onepage)
- [x] `delivery_recommendation` — lo que AI Web Factory puede entregar hoy
- [x] `support_level` y `supported_now` basados en `platform_capabilities.json`
- [x] `can_generate_preview` siempre true; pipeline nunca se bloquea por builder faltante
- [x] `decision_source` = client_explicit | system_recommendation | hybrid
- [x] `architecture_reasoning` — lista de strings explicando cada decision
- [x] `warnings` — cuando el requested_builder no esta disponible
- [x] `open_questions` — preguntas generadas cuando falta informacion
- [x] `future_builders` — lista de builders necesarios para la solucion ideal
- [x] `mocks/*/solution_profile.json` — 6 mocks representativos por industria
- [x] `tests/test_solution_architect_agent.py` — 54 tests cubriendo todos los aspectos del agente
- [x] Suite total: 348 tests pasando
- [x] Decision arquitectonica: "La estrategia de la solucion se desacopla de la implementacion tecnica"

## v1.7.0 - Phase 4.0.1: Solution Architect Hardening (completado 2026-06-30)

- [x] `SolutionArchitectAgent` consume metadata de `assets.json` sin vision artificial.
- [x] Deteccion de productos/catalogo, galeria, team/staff, branding existente y cantidad aproximada de assets.
- [x] Separacion estricta entre `requested_solution_type` y `requested_builder`.
- [x] `requested_solution_type` restringido a tipos de solucion; Builders quedan solo en `requested_builder`.
- [x] Deteccion de maps/location ampliada en espanol e ingles.
- [x] WhatsApp no se marca como capability explicita si no hay numero real.
- [x] `QAAgent` valida `solution_profile.json` como artifact obligatorio.
- [x] `tools/find_legacy_paths.py` compatible con Windows CP1252.
- [x] Deuda Visual Identity documentada: 0/43 componentes consumen `--vi-*` directamente.
- [x] Suite total: 348 tests pasando

## v1.7.0 - Fase 5.0: Site Blueprint Engine (completado 2026-06-30)

- [x] `agents/site_blueprint_agent.py` - nuevo agente deterministico.
- [x] `schemas/site_blueprint.schema.json` - contrato del artifact `site_blueprint.json`.
- [x] `core/schemas.py` - modelos `SiteBlueprint*`.
- [x] `core/agent_registry.py` - registra `SiteBlueprintAgent`.
- [x] `config/pipeline_definition.yaml` - 12 pasos; `site_blueprint` entre `solution_architect` y `functional_analyst`.
- [x] `QAAgent` valida `site_blueprint.json` como artifact obligatorio.
- [x] Blueprint modela `single_page` y `multi_page` sin cambiar `FrontendBuilderAgent`.
- [x] Blueprint modela pages, navigation, content hierarchy, CTA strategy, content distribution, reasoning, warnings y open questions.
- [x] Tests de generacion, schema, modos de navegacion conceptual, assets y QA.
- [x] Suite total: 348 tests pasando.
- [x] Decision arquitectonica: "`site_blueprint.json` representa la estructura logica del sitio y constituye el contrato entre la estrategia de negocio y la implementacion tecnica."

## v1.8.0 - Fase 5.3: Art Director Agent (completado 2026-06-30)

- [x] `agents/art_director_agent.py` — agente deterministico, 9 criterios de evaluacion, sin LLM.
- [x] `schemas/art_direction.schema.json` — contrato del artifact `art_direction.json`.
- [x] `core/schemas.py` — `ArtDirectionIssueSchema`, `ArtDirectionRecommendationSchema`, `ArtDirectionScoresSchema`, `ArtDirectionSchema`.
- [x] `core/agent_registry.py` — registra `ArtDirectorAgent`.
- [x] `config/pipeline_definition.yaml` — 13 pasos; `art_director` entre `page_spec` y `frontend_builder`.
- [x] `agents/qa_agent.py` — `art_direction.json` agregado a `REQUIRED_ARTIFACTS`.
- [x] 9 dimensiones de evaluacion: strategic_alignment, site_structure, funnel_hierarchy, cta_strategy, visual_identity, component_fit, asset_usage, copy_alignment, consistency.
- [x] 7 puntuaciones por dimension: strategic_alignment, visual_identity_fit, content_hierarchy, conversion_clarity, component_fit, asset_usage, consistency.
- [x] Approval status: approved (>= 90 sin high/critical), needs_revision (>= 70 sin critical), rejected (< 70 o con critical).
- [x] `tests/test_art_director_agent.py` — 52 tests: schemas, basico, approval logic, strategic alignment, funnel, CTA, visual identity, assets, copy, consistency, scoring, issues schema, pipeline integration.
- [x] `tests/test_orchestrator_hardening.py`, `tests/test_execution_engine.py` — actualizados de 12 → 13 pasos.
- [x] `tests/test_blueprint_integration.py` — art_direction.json agregado al chequeo de artifacts.
- [x] Suite total: 452 tests pasando.
- [x] Decisiones arquitectonicas: ArtDirectorAgent es evaluador de solo lectura; scoring deterministico por promedio de dimensiones.

## v1.7.2 - Fase 5.2: Contract Enrichment (completado 2026-06-30)

- [x] `agents/site_blueprint_agent.py` — `estimated_sections` pasa de `list[str]` a `list[dict]` con `id`, `label`, `funnel_stage`, `visual_weight`. Tablas `_FUNNEL_STAGE_MAP`, `_VISUAL_WEIGHT_MAP`, `_SECTION_LABELS` deterministicas.
- [x] `core/schemas.py` — `EstimatedSectionSchema`, `AssetMetadataSchema`. `SiteBlueprintPageSchema.estimated_sections: list[EstimatedSectionSchema]`. `AssetsSchema` con `logo_metadata`, `favicon_metadata`, `hero_metadata`, `gallery_metadata`, `team_metadata`.
- [x] `schemas/site_blueprint.schema.json` — `estimated_sections` actualizado a array de objetos con `$defs/estimated_section`.
- [x] `schemas/assets.schema.json` — campos opcionales `*_metadata` con `$defs/asset_metadata`.
- [x] `agents/assets_agent.py` — `_infer_asset_metadata()` infiere `subject`, `style`, `mood`, `confidence` desde nombre de archivo sin CV ni IA. `_classify()` agrega campos `*_metadata`.
- [x] `agents/branding_agent.py` — `button_style` derivado siempre de `visual_identity.button_style.value`. Mapping `outlined → sharp`.
- [x] `agents/qa_agent.py` — `_validate_cross_artifact_consistency()` emite warnings en divergencia de `button_style` o `navigation.mode`.
- [x] `mocks/fitness/branding.json`, `mocks/restaurant/branding.json`, `mocks/startup/branding.json` — `button_style` corregido para coincidir con `visual_identity.button_style.value`.
- [x] `tests/test_blueprint_integration.py` — factory `_site_blueprint()` actualizada al nuevo formato de `estimated_sections`.
- [x] `tests/test_contract_enrichment.py` — 29 tests nuevos: enriched sections (11), button_style (3), asset metadata (10), QA consistency (5).
- [x] Suite total: 400 tests pasando.
- [x] Decisiones arquitectonicas: `visual_identity.button_style` es fuente canonica; `estimated_sections` como objetos enriquecidos.

## v1.7.1 - Fase 5.1: Blueprint Integration (completado 2026-06-30)

- [x] `FunctionalAnalystAgent` consume `site_blueprint.json` opcionalmente → agrega `blueprint_context` a `functional_spec.json`
- [x] `UXStructureAgent` consume `site_blueprint.json` opcionalmente → agrega `blueprint_context` a `layout.json`
- [x] `PageSpecAgent` consume `site_blueprint.json` opcionalmente → agrega `blueprint_context` a `page_spec.json`
- [x] `core/schemas.py` — `blueprint_context: Optional[dict] = None` en `FunctionalSpecSchema` y `LayoutSchema`
- [x] `schemas/functional_spec.schema.json`, `schemas/layout.schema.json`, `schemas/page_spec.schema.json` — `blueprint_context` como propiedad opcional
- [x] Patron `_load_optional` / `_build_blueprint_context` en los tres agentes
- [x] Backward compatible: si `site_blueprint.json` no existe, el comportamiento es identico al anterior
- [x] `tests/test_blueprint_integration.py` — 23 tests: con/sin blueprint en cada agente, pipeline completo, HTML generado normalmente, QA pasa
- [x] Suite total: 371 tests pasando
- [x] Decision arquitectonica: "`site_blueprint.json` pasa a ser contexto estructural para agentes downstream"

## v1.7.x - Estabilizacion restante

Prioridad alta:

- [ ] Completar `schema.json` en los 32 componentes sin schema aun
- [ ] Migrar componentes para consumir `--vi-*` directamente (deuda registrada: 0/43 componentes)

Prioridad media:

- [ ] QA HTML mas profundo
- [ ] Accesibilidad basica en HTML generado
- [ ] Mejor parsing de planes/precios
- [ ] Mejores prompts de `CopyAgent`

## v1.8 - Nuevos tipos de sitio

- [ ] Template landing page
- [ ] Template institucional
- [ ] Template ecommerce basico
- [ ] PageSpecAgent con IA opcional
- [ ] Site Composition Engine (consume `site_blueprint.json`)
- [ ] MultiPage Builder

## v1.9 - Direccion visual avanzada

- [ ] Art Director Agent
- [ ] Reglas de composicion visual mas profundas
- [ ] Evaluacion visual automatizada

## v2.0 - Futuro

- [ ] WordPress Builder
- [ ] Next.js Builder
- [ ] Deploy automatico
- [ ] Panel web
- [ ] Gestion multi-proyecto
- [ ] SEO Agent
- [ ] Multiidioma


