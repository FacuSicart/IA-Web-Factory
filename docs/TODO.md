# TODO - AI Web Factory MVP

## Alta prioridad - post Fase 5.3

- [ ] Consolidar adopcion de Design Tokens en componentes: hoy 0/43 componentes referencian directamente `--vi-*`; los tokens se generan correctamente pero queda pendiente migrar CSS de componentes a `var(--vi-radius-button)`, `var(--vi-shadow-card)`, `var(--vi-section-padding)`, etc.
- [ ] Completar `schema.json` en los 32 componentes que aun no tienen uno (solo 11 de 43 tienen).
- [ ] Crear fixture local de assets reales para probar logo, favicon, hero, gallery y team.
- [ ] Extender mas componentes para consumir `gallery` y `team` desde `assets.json`.

## Media prioridad

- [ ] QA del HTML generado con mas profundidad:
  - estructura basica
  - landmarks
  - atributos requeridos
  - imagenes con `alt`
  - links rotos
- [ ] Mejorar prompts de `CopyAgent` para copy mas variado, especifico y persuasivo.
- [ ] Mejor parsing de planes/precios.
- [ ] Logging estructurado con `logging` estandar de Python.
- [ ] Completar `schema.json` y `README.md` faltantes en componentes existentes.
- [ ] Revisar si `styles/base.css` puede eliminarse en una sesion futura o conservarse como referencia historica.
- [ ] Migrar referencias legacy en `agents/assets_agent.py` (`input_dir`/`output_dir`) al Workspace Engine.

## Baja prioridad

- [ ] Nuevas variantes visuales de hero con imagen/video.
- [ ] Componente `gallery_grid`.
- [ ] Favicon generado dinamicamente con inicial del negocio.
- [ ] Toggle modo oscuro/claro.
- [ ] PageSpecAgent con IA opcional.
- [ ] Templates por tipo de sitio:
  - landing
  - institucional
  - ecommerce basico
- [ ] Deploy automatico.
- [ ] Panel web.
- [ ] Multi-proyecto.
- [ ] SEO Agent.
- [ ] Multiidioma.

## Completado

- [x] Fase 5.3 - Art Director Agent. `ArtDirectorAgent` deterministico (paso 11/13) produce `art_direction.json` con score, issues, recomendaciones y 7 dimensiones. 52 tests nuevos. 452 tests total.
- [x] Fase 5.2 - Contract Enrichment.
- [x] `estimated_sections` en `site_blueprint.json` son ahora objetos `{id, label, funnel_stage, visual_weight}` inferidos deterministicamente.
- [x] `branding.json.button_style` derivado siempre de `visual_identity.button_style` (fuente canonica).
- [x] `assets.json` incluye `*_metadata` con `subject`, `style`, `mood`, `confidence` inferidos del nombre de archivo.
- [x] `QAAgent._validate_cross_artifact_consistency()` detecta divergencias cross-artifact como warnings.
- [x] 3 mocks de branding corregidos (fitness, restaurant, startup).
- [x] Suite total: 400 tests pasando.
- [x] Fase 5.1 - Blueprint Integration.
- [x] `FunctionalAnalystAgent`, `UXStructureAgent` y `PageSpecAgent` consumen `site_blueprint.json` opcionalmente y agregan `blueprint_context` a sus artifacts.
- [x] Backward compatible: si blueprint no existe, el pipeline funciona identico al anterior.
- [x] `tests/test_blueprint_integration.py` — 23 tests: con/sin blueprint, pipeline completo, HTML generado normalmente.
- [x] Suite total: 371 tests pasando.
- [x] Fase 5.0 - Site Blueprint Engine.
- [x] `SiteBlueprintAgent` genera `site_blueprint.json` como plano logico del sitio.
- [x] `schemas/site_blueprint.schema.json` valida el nuevo artifact.
- [x] `QAAgent` valida `site_blueprint.json` como artifact obligatorio.
- [x] Pipeline multiagente de 12 pasos con `site_blueprint` entre `solution_architect` y `functional_analyst`.
- [x] Phase 4.0.1 - Solution Architect Hardening.
- [x] `SolutionArchitectAgent` consume metadata de `assets.json` para detectar productos/catalogo, galeria, team/staff, branding existente y cantidad aproximada de assets.
- [x] `requested_solution_type` queda desacoplado de `requested_builder`.
- [x] Deteccion de maps/location ampliada en espanol e ingles.
- [x] WhatsApp ya no genera capability explicita si no existe numero real.
- [x] `QAAgent` valida `solution_profile.json` como artifact obligatorio.
- [x] `tools/find_legacy_paths.py` corregido para consolas Windows.
- [x] Pipeline multiagente de 12 pasos.
- [x] Modo mock y modo real con OpenAI.
- [x] Component Library inicial.
- [x] Theme System inicial.
- [x] Design System modular.
- [x] Seleccion automatica de theme por industria.
- [x] Seleccion de variantes por industria.
- [x] Navegacion one-page por anchors.
- [x] Navbar dinamico.
- [x] QA basico de contenido, anchors, theme y componentes.
- [x] Normalizacion documental posterior a Fase 2.
- [x] `BusinessProfileAgent` y `business_profile.json`.
- [x] `AssetsAgent` y `assets.json`.
- [x] `config/assets.json`.
- [x] Soporte `input/brief.md`.
- [x] Extraccion deterministica de contacto desde brief.
- [x] Soporte de logo, favicon e imagen hero real cuando existen.
- [x] Fallback seguro a placeholders.
- [x] QA ampliado de assets/contacto/placeholders.
- [x] Fase 2.6 Automated Test Suite con `pytest`.
- [x] `run_tests.py`.
- [x] Tests para pipeline, agentes, artefactos, Builder, QA, Design System y documentacion.
- [x] Fase 2.7 Artifact Contracts & Pipeline Validation.
- [x] JSON Schemas en `schemas/` para artifacts obligatorios.
- [x] `core/schema_validator.py`.
- [x] Validacion automatica de artifacts en `core/orchestrator.py`.
- [x] QA valida existencia y schema de artifacts obligatorios.
- [x] Tests de schema validation y detencion temprana del pipeline.
- [x] Fase 2.8 Orchestrator Hardening.
- [x] `core/errors.py` con excepciones tipadas del pipeline.
- [x] Step wrapper con pre-check, post-check, duracion y captura de excepciones.
- [x] `output/artifacts/pipeline_result.json` generado siempre.
- [x] Logging estructurado en `logs/run-YYYYMMDD-HHMMSS.log`.
- [x] `config/orchestrator.json`.
- [x] Consola clara con duracion por step y path al log en caso de error.
- [x] `tests/test_orchestrator_hardening.py` con 12 tests.
- [x] Fase 2.9 Pipeline Engine.
- [x] `config/pipeline_definition.yaml` — pipeline declarativo de 12 pasos.
- [x] `core/pipeline_loader.py` — carga y valida YAML.
- [x] `core/agent_registry.py` — registro de agentes.
- [x] `core/execution_engine.py` — motor de ejecucion.
- [x] `config/pipeline.json` — configuracion del pipeline.
- [x] `pipeline_result.json` extendido con `pipeline_name` y `pipeline_version`.
- [x] `core/orchestrator.py` simplificado a punto de entrada delgado.
- [x] 31 tests nuevos en `test_agent_registry.py`, `test_pipeline_loader.py`, `test_execution_engine.py`.
- [x] Suite total: 64 tests pasando.
- [x] Fase 2.10 Visual Core Cleanup.
- [x] `config/page_spec_rules.json` — reglas visuales externalizadas.
- [x] `PageSpecAgent` carga reglas en runtime via `load_page_spec_rules()`.
- [x] `FrontendBuilderAgent` consume `branding.json` e inyecta override CSS.
- [x] `FrontendBuilderAgent._validate_component_data()` valida datos contra `schema.json`.
- [x] `ComponentValidationError` en `core/errors.py`.
- [x] `navbar_modern/schema.json` corregido (`nav_links` → `navigation_items`).
- [x] 21 tests nuevos en `test_branding_override.py`, `test_page_spec_rules.py`, `test_component_validation.py`.
- [x] Suite total: 85 tests pasando.
- [x] Fase 3: Project Workspace Engine.
- [x] `core/workspace_context.py` — `WorkspaceContext` dataclass con todas las propiedades de path.
- [x] `core/workspace_manager.py` — `WorkspaceManager` con CRUD, migracion, indexacion y snapshots.
- [x] `core/file_manager.py` — patron de fallback hibrido (workspace si activo, legacy si no).
- [x] `core/execution_engine.py` — logs y artifacts dirs workspace-aware.
- [x] `core/orchestrator.py` — acepta `workspace_name`, gestiona ciclo de vida de workspace.
- [x] `main.py` — `argparse --workspace NAME`.
- [x] `agents/assets_agent.py`, `agents/qa_agent.py`, `agents/frontend_builder_agent.py` — workspace-aware.
- [x] 42 tests nuevos en `test_workspace_context.py`, `test_workspace_manager.py`, `test_workspace_pipeline.py`.
- [x] Suite total: 127 tests pasando.
- [x] Fase 3.1: Developer Experience & Project Health.
- [x] `core/mock_registry.py` — deteccion de industria, carga de mocks por industria.
- [x] `mocks/` — 36 archivos JSON (6 industrias x 6 artifacts).
- [x] Agentes LLM actualizados para usar `load_industry_mock`.
- [x] `core/template_validator.py` — validacion previa de templates Jinja2.
- [x] `TemplateBuildError` en `core/errors.py`.
- [x] `FrontendBuilderAgent` valida templates antes del render loop.
- [x] `tools/verify_docs.py`, `tools/verify_workspace.py`, `tools/find_legacy_paths.py`.
- [x] 5 archivos de tests nuevos: `test_mock_registry.py`, `test_template_validator.py`, `test_verify_docs.py`, `test_verify_workspace.py`, `test_find_legacy_paths.py`.
- [x] Suite total: 240 tests pasando.

## Proximo paso recomendado

Consolidar adopcion de Design Tokens en componentes (migrar CSS de componentes a `var(--vi-*)`) y completar `schema.json` en los 32 componentes que aun no tienen uno. Alternativa: Feedback Engine que actue sobre las recomendaciones de `art_direction.json` para reiterar los agentes con issues.

- [x] Fase 3.2: Visual Identity Engine.
- [x] `config/visual_identity_rules.json` — perfiles por industria (6 industrias + default, 15 propiedades).
- [x] `core/visual_identity_resolver.py` — jerarquia client_explicit > existing_brand > industry_recommendation > system_default.
- [x] `core/schemas.py` — `VisualIdentityProperty`, `VisualIdentitySchema`, `BrandingSchema.visual_identity`.
- [x] `schemas/branding.schema.json` — `visual_identity` como propiedad opcional con `$defs/vi_property`.
- [x] `BrandingAgent` — llama a `VisualIdentityResolver`, agrega `visual_identity` a `branding.json`.
- [x] `FrontendBuilderAgent` — `_build_design_token_override()` genera Design Tokens CSS (`--vi-*`).
- [x] Cascada CSS actualizada: theme → BRANDING OVERRIDE → DESIGN TOKENS → design-system → components.
- [x] Los 6 mocks de branding tienen `visual_identity` representativa por industria.
- [x] `tests/test_visual_identity_resolver.py` con 30 tests.
- [x] 5 tests nuevos en `test_branding_agent.py` y `test_frontend_builder.py`.
- [x] Suite total: 275 tests pasando.
- [x] Fase 4: Solution Architect Agent.
- [x] `agents/solution_architect_agent.py` — nuevo agente deterministico (paso 4 del pipeline).
- [x] `config/platform_capabilities.json` — registro de Builders disponibles.
- [x] `schemas/solution_profile.schema.json` — contrato del artifact.
- [x] `SolutionArchitectAgent` en `core/agent_registry.py`.
- [x] `config/pipeline_definition.yaml` — 12 pasos, site_blueprint entre solution_architect y functional_analyst.
- [x] `mocks/*/solution_profile.json` — 6 mocks por industria.
- [x] `tests/test_solution_architect_agent.py` — 54 tests.
- [x] Suite total: 348 tests pasando.

