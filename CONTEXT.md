# CONTEXT - AI Web Factory MVP

Estado actual del proyecto. Este archivo se actualiza al finalizar cada sesion de desarrollo.

---

## Version actual

**v1.8.0** - Fase 5.3: Art Director Agent.

`ArtDirectorAgent` evalua criticamente la propuesta generada por el pipeline desde una perspectiva de direccion de arte, composicion, jerarquia visual, estrategia de conversion y coherencia de negocio. El agente es completamente deterministico (sin LLM) y produce `art_direction.json` con score 0-100, `approval_status`, issues clasificados (low/medium/high/critical), recomendaciones y 7 puntuaciones por dimension. Se ubica entre `PageSpecAgent` y `FrontendBuilderAgent` (paso 11 de 13). Pipeline de 13 pasos. Suite total: 452 tests.

---

## Estado del MVP

| Area | Estado |
|---|---|
| Pipeline de agentes (13 pasos) | Funcional |
| Modo mock (sin API key) | Funcional |
| Modo real (OpenAI gpt-4o-mini) | Funcional |
| Artefactos JSON en `output/artifacts/` | Funcional |
| Sitio generado en `output/site/` | Funcional |
| Component Library | 43 componentes |
| Theme System | 10 themes |
| Design System modular | Funcional (`styles/design-system/*.css`) |
| Seleccion automatica de theme por industria | Funcional â€” reglas en `config/page_spec_rules.json` |
| Seleccion de variantes por industria | Funcional â€” reglas en `config/page_spec_rules.json` |
| Navegacion one-page por anchors | Funcional |
| QA de contenido, anchors, componentes y theme | Funcional |
| Assets placeholder | Disponibles en `assets/` |
| Business Profile | Funcional (`business_profile.json`) |
| Assets reales del cliente | Funcional via `input/assets/` y `assets.json` |
| Contact intelligence | Funcional por extraccion deterministica desde brief |
| Branding override CSS | Funcional â€” colores cliente sobrescriben variables del theme |
| Page Spec Rules externas | Funcional â€” `config/page_spec_rules.json` |
| Component data validation | Funcional â€” valida datos contra `schema.json` antes de render |
| Workspace Engine | Funcional â€” `core/workspace_context.py`, `core/workspace_manager.py` |
| Workspace CLI | Funcional â€” `python main.py --workspace <name>` |
| Execution snapshots | Funcional â€” `executions/run-XXXX/` por ejecucion |
| References/Notes/Brand indexing | Funcional â€” `references.json`, `notes_index.json`, `brand_assets.json` |
| Legacy backward compat | Funcional â€” `input/` y `output/` sin `--workspace` |
| Solution Architect | Funcional â€” `agents/solution_architect_agent.py`, `solution_profile.json`, `config/platform_capabilities.json` |
| Solution Architect Hardening | Funcional â€” consume metadata de assets, separa solution_type/builder y alinea QA |
| Site Blueprint Engine | Funcional â€” `agents/site_blueprint_agent.py`, `site_blueprint.json`, contrato logico del sitio |
| Blueprint Integration | Funcional â€” `FunctionalAnalystAgent`, `UXStructureAgent`, `PageSpecAgent` consumen `site_blueprint.json` opcionalmente; `blueprint_context` en `functional_spec.json`, `layout.json`, `page_spec.json` |
| Smart Mock System | Funcional â€” 6 industrias x 6 artifacts en `mocks/`, seleccion automatica por keyword |
| Template Validator | Funcional â€” `core/template_validator.py`, pre-render Jinja2 |
| DX Tools | Funcional â€” `tools/verify_docs.py`, `tools/verify_workspace.py`, `tools/find_legacy_paths.py` |
| Visual Identity Engine | Funcional â€” `core/visual_identity_resolver.py`, `config/visual_identity_rules.json`, 15 propiedades, 4 niveles de prioridad |
| Design Tokens CSS | Funcional â€” `--vi-radius-*`, `--vi-shadow-*`, `--vi-section-padding`, `--vi-transition-*` generados desde `visual_identity` |
| Visual Identity token adoption | Deuda documentada â€” 0/43 componentes consumen `--vi-*`; pendiente consolidacion del Design System |
| Art Director | Funcional — `agents/art_director_agent.py`, `art_direction.json`, 9 criterios de evaluacion, score 0-100, 7 dimensiones |
| Automated Test Suite | 452 tests pasando en modo mock |
| Artifact Contracts | Funcional con JSON Schema en `schemas/` |
| Pipeline Validation | Funcional en `core/orchestrator.py` |
| Pipeline Result | Funcional â€” `output/artifacts/pipeline_result.json` |
| Structured Logging | Funcional â€” `logs/run-YYYYMMDD-HHMMSS.log` |
| Typed Errors | Funcional â€” `core/errors.py` |
| Orchestrator Config | Funcional â€” `config/orchestrator.json` + `config/pipeline.json` |
| Pipeline Engine | Funcional â€” `core/execution_engine.py` |
| Agent Registry | Funcional â€” `core/agent_registry.py` |
| Pipeline Loader | Funcional â€” `core/pipeline_loader.py` |
| Pipeline Definition YAML | Funcional â€” `config/pipeline_definition.yaml` |
| Documentacion | Normalizada al estado real |

---

## Funcionalidades implementadas

### Pipeline (13 agentes en orden)

1. **BriefTranslatorAgent** - interpreta brief libre y genera `project.json`
2. **BusinessProfileAgent** - construye `business_profile.json`
3. **AssetsAgent** - detecta recursos en `input/assets/` y genera `assets.json`
4. **SolutionArchitectAgent** - define estrategia de solucion y genera `solution_profile.json` sin IA
5. **SiteBlueprintAgent** - define plano logico del sitio y genera `site_blueprint.json` sin IA
6. **FunctionalAnalystAgent** - define alcance y genera `functional_spec.json`; agrega `blueprint_context` si `site_blueprint.json` existe
7. **UXStructureAgent** - define estructura de secciones y genera `layout.json`; agrega `blueprint_context` si `site_blueprint.json` existe
8. **BrandingAgent** - define identidad visual base y genera `branding.json`
9. **CopyAgent** - genera textos del sitio y genera `content.json`
10. **PageSpecAgent** - selecciona theme, componentes, variantes y genera `page_spec.json` sin IA; agrega `blueprint_context` si `site_blueprint.json` existe
11. **ArtDirectorAgent** - evalua la propuesta generada y produce `art_direction.json` (score, issues, recomendaciones) sin IA
12. **FrontendBuilderAgent** - renderiza HTML/CSS/JS desde componentes sin IA
13. **QAAgent** - valida contenido, page spec, anchors, theme, assets, componentes, art_direction y HTML generado

### Visual Core Cleanup (Fase 2.10)

**`FrontendBuilderAgent` consume `branding.json`:**
- Carga `branding.json` al inicio (opcional; silencia `FileNotFoundError`).
- Genera un bloque CSS `:root { ... }` con los colores y tipografias del cliente.
- El override se inyecta despues del theme CSS, antes del design system.
- Mapeado: `primary_color` â†’ `--color-heading`, `accent_color` â†’ `--color-accent` + derivados, `background_color` â†’ `--color-bg`, `text_color` â†’ `--color-text`, `font_heading` â†’ `--font-heading`, `font_body` â†’ `--font-body`.
- `theme_accent` del `<meta name="theme-color">` tambien usa `branding.accent_color`.

**Reglas de `PageSpecAgent` externalizadas a `config/page_spec_rules.json`:**
- Claves: `theme_map`, `variant_map` (array de `{industry, component, variant}`), `section_id_map`, `section_component_map` (array de `{keywords, type, default_variant}`), `hero_stats` (array de `{keywords, stats}`).
- `PageSpecAgent.run()` carga el archivo al inicio con `load_page_spec_rules()`.
- Las funciones `select_theme`, `select_variant`, `select_component` aceptan parametro opcional `rules`; sin el, usan los dicts Python como fallback (backward compat para `BrandingAgent`).
- Las reglas de hero_stats (estadisticas por industria) tambien estan externalizadas.

**Pre-validacion de component data contra `schema.json`:**
- Antes de cada render Jinja2, `FrontendBuilderAgent._validate_component_data()` busca `components/{type}/{name}/schema.json`.
- Si existe: valida campos requeridos y tipos; lanza `ComponentValidationError` si falla.
- Si no existe: imprime WARNING (no detiene el pipeline).
- `ComponentValidationError` agregado a `core/errors.py`.

### Pipeline Engine (Fase 2.9)

El pipeline ya no esta definido en codigo. La nueva arquitectura separa tres responsabilidades:

**`config/pipeline_definition.yaml`** â€” fuente de verdad del pipeline:
- Campos por step: `id`, `agent`, `enabled`, `depends_on`, `requires`, `produces`.
- Desactivar un step: `enabled: false` sin borrar la definicion.
- Deshabilitar dependencias futuras o paralelas via `depends_on`.

**`core/pipeline_loader.py`** â€” lee y valida el YAML:
- Valida campos requeridos, IDs unicos, referencias de `depends_on`, ciclos.
- Produce `PipelineDefinition` con `StepDefinition` por step.

**`core/agent_registry.py`** â€” registro de agentes:
- Mapea nombre de clase â†’ clase Python.
- El engine nunca importa agentes directamente; siempre resuelve via registro.
- Para tests: `monkeypatch.setitem(agent_registry._REGISTRY, "AgentName", MockClass)`.

**`core/execution_engine.py`** â€” motor de ejecucion:
- Recibe `PipelineDefinition` y config, ejecuta steps habilitados.
- Pre-check, ejecucion del agente via registro, post-validacion de artifacts.
- Logging estructurado, `pipeline_result.json` via try/finally.
- `pipeline_result.json` incluye ahora `pipeline_name` y `pipeline_version`.

**`core/orchestrator.py`** â€” punto de entrada delgado:
- Carga config de `config/orchestrator.json` y `config/pipeline.json`.
- Carga `config/pipeline_definition.yaml` via `PipelineLoader`.
- Crea `ExecutionEngine` y ejecuta el pipeline.
- Imprime el resumen final en exito.

### Orchestrator Hardening (Fase 2.8)

Funcionalidades heredadas, ahora en `core/execution_engine.py`:

- **Step wrapper**: cada agente se ejecuta registrando inicio, fin, duracion, artifacts producidos, warnings y error si ocurre.
- **Pre-check**: antes de ejecutar un agente, verifica que sus artifacts de entrada existan.
- **Post-check**: despues de ejecutar un agente, valida cada artifact producido con su JSON Schema.
- **Pipeline result**: `output/artifacts/pipeline_result.json` se genera siempre, incluso si el pipeline falla.
- **Structured logging**: cada ejecucion genera `logs/run-YYYYMMDD-HHMMSS.log`.
- **Typed errors**: `core/errors.py` centraliza `PipelineError`, `AgentExecutionError`, `ArtifactValidationError`, `MissingArtifactError` y `ConfigurationError`.
- **Consola clara**: salida de formato `[N/12] AgentName... OK (0.42s)` o `FAILED (0.12s)`.

### `pipeline_result.json`

```json
{
  "pipeline_name": "html_onepage_pipeline",
  "pipeline_version": "1.0",
  "status": "success|failed",
  "started_at": "...",
  "finished_at": "...",
  "duration_seconds": 0,
  "steps_total": 12,
  "steps_executed": 0,
  "steps_failed": 0,
  "failed_step": null,
  "failure_reason": null,
  "qa_passed": true,
  "warnings": [],
  "steps": [
    {
      "id": "brief_translator",
      "agent": "BriefTranslatorAgent",
      "status": "success|failed|running",
      "started_at": "...",
      "finished_at": "...",
      "duration_seconds": 0,
      "produced_artifacts": [],
      "validated_artifacts": [],
      "warnings": [],
      "error": null
    }
  ]
}
```

### Business Profile (`business_profile.json`)

`BusinessProfileAgent` toma `project.json`, el brief original y una inspeccion directa de `input/assets/` para construir la representacion estructurada del negocio.

### Component Library (`components/`)

Estado real: **43 componentes** en 12 categorias.

### Theme System (`themes/`)

Estado real: **10 themes**.

### Fase 3.2: Visual Identity Engine

**`core/visual_identity_resolver.py` â€” Motor de identidad visual:**
- `VisualIdentityResolver(rules=None).resolve(desired_style, industry, brand_style="")` devuelve 15 propiedades.
- Jerarquia: client_explicit (1.0) > existing_brand (0.9) > industry_recommendation (0.75) > system_default (0.5).
- Detecta preferencias explicitas del cliente en `desired_style` por keywords ("cuadrado" â†’ corner_radius=sharp, "estÃ¡tico" â†’ animation_level=none, etc.).
- Detecta preferencias del negocio en `business_profile.branding.style` con fuente `existing_brand`.
- Consulta `config/visual_identity_rules.json` para recomendaciones por industria.
- Fallback a `SYSTEM_DEFAULTS` para cualquier propiedad no resuelta.
- Inyectable en tests via `VisualIdentityResolver(rules={...})`.

**`config/visual_identity_rules.json` â€” Perfiles por industria:**
- 6 industrias: fitness, restaurant, lawyer, medical, startup, corporate + default.
- 15 propiedades por industria: mood, palette, spacing, corner_radius, shadow_style, button_style, card_style, hero_style, icon_style, typography_style, animation_level, imagery_style, section_density, cta_style, background_style.

**`BrandingAgent` â€” enriquecido con visual_identity:**
- Despues de `_apply_branding_intelligence`, llama a `VisualIdentityResolver().resolve(...)`.
- Agrega el bloque `visual_identity` al raw antes de validar con `BrandingSchema`.

**`FrontendBuilderAgent` â€” Design Tokens CSS:**
- `_build_design_token_override(visual_identity)` genera un bloque `:root` con variables `--vi-*`.
- Se inyecta despues del BRANDING OVERRIDE en la cascada CSS.
- Variables: `--vi-radius-card`, `--vi-radius-button`, `--vi-radius-input`, `--vi-shadow-card`, `--vi-shadow-button`, `--vi-section-padding`, `--vi-space-unit`, `--vi-transition-fast`, `--vi-transition-base`, `--vi-animation-on`.

**Schemas actualizados:**
- `core/schemas.py` â€” `VisualIdentityProperty` y `VisualIdentitySchema` nuevos; `BrandingSchema.visual_identity: Optional[VisualIdentitySchema] = None`.
- `schemas/branding.schema.json` â€” `visual_identity` como propiedad opcional; `$defs.vi_property` con `value`, `source`, `confidence`.

### Design System modular (`styles/design-system/`)

Cascada CSS vigente:

```text
themes/{theme}/variables.css
-> BRANDING OVERRIDE (:root con colores cliente desde branding.json)
-> DESIGN TOKENS (:root con --vi-* desde visual_identity)
-> styles/design-system/*.css
-> components/{type}/{variant}/component.css
```

Archivos actuales: `variables.css`, `typography.css`, `spacing.css`, `buttons.css`, `cards.css`, `forms.css`, `utilities.css`, `animations.css`.

`styles/base.css` existe pero es legado no referenciado por `FrontendBuilderAgent`.

### Fase 3.1: Developer Experience & Project Health

**Mock inteligente por industria (`core/mock_registry.py`):**
- `detect_industry(text)` â€” deteccion por keywords en brief (6 industrias: fitness, restaurant, lawyer, medical, startup, corporate).
- `set_mock_industry(industry)` / `get_mock_industry()` / `clear_mock_industry()` â€” singleton de industria activa.
- `load_industry_mock(artifact_name, fallback)` â€” carga `mocks/{industry}/{artifact}.json` o retorna fallback.
- 36 archivos de mock (6 industrias x 6 artifacts): `project.json`, `functional_spec.json`, `layout.json`, `branding.json`, `content.json`.
- `BriefTranslatorAgent` detecta la industria y activa el contexto. Los 4 agentes LLM siguientes cargan mocks especificos.

**Validacion previa de templates (`core/template_validator.py`):**
- `TemplateIssue(component, issue_type, message)` â€” con `is_blocking()` para tipos `missing_template` y `syntax_error`.
- `validate_template_syntax(comp_type, comp_name)` â€” existencia y parseo Jinja2.
- `validate_template_schema_compat(comp_type, comp_name)` â€” campos requeridos del schema en template.
- `validate_page_templates(page_spec)` â€” solo templates usados en el build actual.
- `validate_all_templates()` â€” todos los componentes del directorio.
- `TemplateBuildError` en `core/errors.py` con lista de issues bloqueantes.
- `FrontendBuilderAgent` llama a `validate_page_templates` antes del render loop.

**DX Tools (`tools/`):**
- `tools/verify_docs.py` â€” compara conteos reales (componentes, themes, agentes, tests) contra lo declarado en la documentacion. Exit code != 0 en errores.
- `tools/verify_workspace.py` â€” valida estructura, `workspace.json`, artifacts, output, executions, assets, referencias, notas y brand de un workspace. Exit code != 0 en errores criticos.
- `tools/find_legacy_paths.py` â€” escanea archivos Python en busca de referencias hardcodeadas a `input/`, `output/`, `logs/` fuera de los archivos de fallback esperados.

### Tests automatizados

Suite en `tests/` con **348 tests** pasando en modo mock.

```powershell
$env:USE_MOCK_LLM='true'; .\.venv\Scripts\python.exe run_tests.py
```

### Artifact Contracts

Cada artifact obligatorio tiene JSON Schema en `schemas/`. `core/schema_validator.py` centraliza la validacion. El orchestrator valida cada artifact despues de su agente productor.

---

### Fase 4: Solution Architect Agent

**`agents/solution_architect_agent.py` â€” Nuevo agente deterministico:**
- Lee `project.json`, `business_profile.json`, `assets.json` y `config/platform_capabilities.json`.
- Infiere `solution_type` (one_page, ecommerce, booking, membership, institutional_site, blog, portfolio, etc.) desde keywords del brief.
- Detecta plataforma/builder explicito solicitado por el cliente ("quiero woocommerce" â†’ requested_builder=woocommerce).
- Define `page_strategy` (single_page/multi_page, estimated_pages).
- Infiere `required_capabilities` (cms, payments, booking, whatsapp, maps, etc.) desde texto y tipo de solucion.
- `technical_recommendation` = mejor solucion posible independiente del estado de AI Web Factory.
- `delivery_recommendation` = lo que AI Web Factory puede construir hoy.
- `support_level` = native | partial | preview | unsupported (consulta `platform_capabilities.json`).
- `supported_now` = false cuando el builder tecnico no esta disponible.
- `can_generate_preview` = siempre true (siempre se puede generar HTML preview).
- `decision_source` = client_explicit | system_recommendation | hybrid.
- `architecture_reasoning` = lista de strings explicando cada decision.
- `warnings` = lista cuando requested_builder no esta disponible.
- `open_questions` = preguntas generadas cuando falta informacion relevante.
- `future_builders` = builders que se necesitaran cuando el pipeline evolucione.
- El pipeline NUNCA se detiene porque un Builder no exista.

**`config/platform_capabilities.json`** â€” Registro de Builders:
- `html_onepage`: available=true, support_level=native.
- `wordpress`, `woocommerce`, `shopify`, `nextjs`: available=false, support_level=unsupported.
- Nunca hardcodear Builders en el codigo del agente.

**`schemas/solution_profile.schema.json`** â€” Contrato del artifact.

**Pipeline actualizado: `solution_architect` se ejecuta despues de `business_profile` y `assets`; `site_blueprint` se ejecuta antes de `functional_analyst`.

**6 mocks de `solution_profile.json`** â€” uno por industria con valores representativos.

### Phase 4.0.1: Solution Architect Hardening

- `SolutionArchitectAgent` consume realmente `assets.json` usando solo metadata/path structure: detecta productos/catalogo, galeria, team/staff, marca existente (logo/favicon/manual/paleta) y cantidad aproximada de assets.
- `requested_solution_type` queda separado de `requested_builder`; WooCommerce/WordPress/Shopify/Next.js nunca se guardan como tipo de solucion.
- `required_capabilities.maps` detecta intencion de ubicacion en espanol e ingles (`ubicacion`, `donde estamos`, `google maps`, `location`, `address`, `find us`, etc.).
- WhatsApp solo queda como capability explicita si existe numero real en `business_profile.contact.whatsapp`; menciones de mock o features sin numero generan preguntas/recomendaciones, no dato explicito.
- `QAAgent.REQUIRED_ARTIFACTS` incluye `solution_profile.json`, alineando QA con la validacion del Execution Engine.
- `tools/find_legacy_paths.py` ya no imprime caracteres incompatibles con consolas Windows CP1252.
- Deuda Visual Identity registrada: los tokens `--vi-*` se generan, pero los 43 componentes actuales aun no los consumen directamente.

---

### Fase 5.1: Blueprint Integration

**`FunctionalAnalystAgent`, `UXStructureAgent`, `PageSpecAgent` — enriquecidos con `blueprint_context`:**
- Cada agente carga `site_blueprint.json` opcionalmente via `_load_optional("site_blueprint.json")`.
- Si el blueprint existe, agrega un campo `blueprint_context` al artifact producido antes de la validacion Pydantic.
- Si el blueprint no existe (FileNotFoundError), el agente funciona exactamente igual que antes.
- `blueprint_context` en `functional_spec.json`: site_type, navigation_mode, page_strategy, pages, page_goals, content_distribution, required_features_by_page, open_questions.
- `blueprint_context` en `layout.json`: navigation_mode, primary_flow, secondary_flow, cta_placement, content_priority.
- `blueprint_context` en `page_spec.json`: site_type, navigation_mode, page_strategy, content_hierarchy, cta_strategy.
- `core/schemas.py`: `FunctionalSpecSchema.blueprint_context: Optional[dict] = None` y `LayoutSchema.blueprint_context: Optional[dict] = None`.
- `schemas/functional_spec.schema.json`, `schemas/layout.schema.json`, `schemas/page_spec.schema.json` actualizados con `blueprint_context` como propiedad opcional.
- `tests/test_blueprint_integration.py`: 23 tests cubriendo consumo con y sin blueprint, validacion de schema, pipeline completo y ausencia de multipagina.
- La salida HTML sigue siendo identica. No se genera multipagina. No se modifica `FrontendBuilderAgent`.

---

### Fase 5.0: Site Blueprint Engine

**`agents/site_blueprint_agent.py` - Nuevo agente deterministico:**
- Lee `project.json`, `business_profile.json`, `assets.json`, `solution_profile.json` y `branding.json` si existe.
- Genera `site_blueprint.json` como contrato logico del sitio.
- Modela `site_type`, `navigation`, `pages`, `page_relationships`, `content_hierarchy`, `cta_strategy`, `content_distribution`, `future_sections`, `architecture_reasoning`, `warnings` y `open_questions`.
- Puede representar `single_page` y `multi_page`, pero no cambia la salida HTML actual.
- Usa metadata y estructura de assets para proponer catalogo, galeria, equipo o marca existente.
- No genera HTML, CSS, componentes, navegacion real ni multiples archivos.

**Pipeline actualizado de 11 a 12 pasos** - `site_blueprint` se ejecuta despues de `solution_architect`, antes de `functional_analyst`.

**QA actualizado** - `QAAgent.REQUIRED_ARTIFACTS` incluye `site_blueprint.json`.

---

## Ultimo cambio importante

**Sesion 18 - 2026-06-30:** Fase 5.1 - Blueprint Integration.

`FunctionalAnalystAgent`, `UXStructureAgent` y `PageSpecAgent` consumen `site_blueprint.json` opcionalmente. Cada uno agrega un campo `blueprint_context` a su artifact. Pydantic schemas y JSON schemas actualizados. `tests/test_blueprint_integration.py` cubre 23 tests. Suite total: 371 tests.

**Sesion 17 - 2026-06-30:** Fase 5.0 - Site Blueprint Engine.

`agents/site_blueprint_agent.py` (nuevo agente deterministico, paso 5 del pipeline). `schemas/site_blueprint.schema.json`. `core/schemas.py` con modelos `SiteBlueprint*`. `core/agent_registry.py` registra `SiteBlueprintAgent`. `config/pipeline_definition.yaml` actualizado de 11 a 12 pasos. `QAAgent.REQUIRED_ARTIFACTS` valida `site_blueprint.json`. `tests/test_site_blueprint_agent.py` cubre generacion, schema, single_page, multi_page, pages, navigation, hierarchy, distribution, CTA, reasoning, warnings y open_questions. Suite total: 348 tests pasando.

**Sesion 15 - 2026-06-30:** Fase 4 - Solution Architect Agent.

`agents/solution_architect_agent.py` (agente deterministico de estrategia de solucion). `config/platform_capabilities.json` registro de Builders. `schemas/solution_profile.schema.json`. `core/schemas.py` con `SolutionProfileSchema`, `TechnicalRecommendationSchema`, `DeliveryRecommendationSchema`, `PageStrategySchema`, `RequiredCapabilitiesSchema`. `core/agent_registry.py` registra `SolutionArchitectAgent`. 6 mocks de `solution_profile.json`. `tests/test_solution_architect_agent.py` (54 tests).

**Sesion 14 - 2026-06-30:** Fase 3.2 - Visual Identity Engine.

`config/visual_identity_rules.json` con perfiles de 15 propiedades para 6 industrias + default. `core/visual_identity_resolver.py` con jerarquia client_explicit > existing_brand > industry_recommendation > system_default. `core/schemas.py` y `schemas/branding.schema.json` actualizados con `VisualIdentityProperty` y `VisualIdentitySchema`. `BrandingAgent` llama al resolver; `FrontendBuilderAgent` genera Design Tokens CSS (`--vi-*`). Los 6 mocks de branding actualizados con `visual_identity` por industria. `tests/test_visual_identity_resolver.py` (30 tests), 5 tests en branding/frontend. Suite: 275 tests pasando.

**Sesion 13 - 2026-06-30:** Fase 3.1 - Developer Experience & Project Health.

`core/workspace_context.py` â€” `WorkspaceContext` con todas las propiedades de path + singleton `set_active_workspace` / `get_active_workspace` / `clear_active_workspace`. `core/workspace_manager.py` â€” `WorkspaceManager` con CRUD (`create`, `open`, `load_or_create`, `list_workspaces`, `validate`), migracion desde `input/`, indexacion de referencias/notas/brand, snapshots de ejecucion y actualizacion de `workspace.json`. `core/file_manager.py`, `core/execution_engine.py`, `agents/assets_agent.py`, `agents/qa_agent.py`, `agents/frontend_builder_agent.py` actualizados con patron de fallback hibrido (workspace si activo, legacy si no). `core/orchestrator.py` acepta `workspace_name=None`; cuando se provee, configura workspace, migra, indexa, ejecuta y hace snapshot. `main.py` con `argparse --workspace`. 42 tests nuevos (test_workspace_context.py, test_workspace_manager.py, test_workspace_pipeline.py). Suite total: 127 tests pasando.

---

## Proximo objetivo recomendado

**Estabilizacion y calidad (v1.7.x):**

1. Completar `schema.json` en los 32 componentes sin schema aun.
2. Usar `--vi-radius-button`, `--vi-shadow-card` etc. en componentes para materializar los Design Tokens.
3. QA HTML mas profundo (estructura, landmarks, alt en imagenes, links rotos).

**Siguiente fase (v1.8):**

4. Art Director Agent — consume `site_blueprint.json` y `branding.json` para proponer layout visual avanzado.
5. Site Composition Engine — consume `site_blueprint.json` para componer sitios multi-pagina reales.
6. WordPress Builder nativo.

---

## Como ejecutar

Con Workspace (recomendado):
```bash
python main.py --workspace fitzone-studio
```

Resultado en modo Workspace:
- Brief migrado desde `input/brief.md` â†’ `workspaces/fitzone-studio/brief.md`
- Artefactos en `workspaces/fitzone-studio/artifacts/`
- Sitio en `workspaces/fitzone-studio/output/site/index.html`
- Snapshot en `workspaces/fitzone-studio/executions/run-0001/`
- Log en `workspaces/fitzone-studio/executions/run-0001/logs/`

Sin Workspace (modo legacy):
```bash
python main.py  # DEPRECATED â€” usa --workspace
```

Resultado legacy:
- Artefactos en `output/artifacts/`
- Sitio en `output/site/index.html`
- Log en `logs/run-YYYYMMDD-HHMMSS.log`

Requisitos: Python 3.11+, dependencias en `requirements.txt`, `.env` configurado.


