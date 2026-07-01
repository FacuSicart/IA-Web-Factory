# Arquitectura - AI Web Factory MVP

## Arquitectura general

AI Web Factory implementa una arquitectura multiagente con artefactos compartidos.

El pipeline actual es un 12-step pipeline definido en `config/pipeline_definition.yaml`.

**Desde Fase 3**, el Workspace es la unidad principal. Cada agente opera sobre un `WorkspaceContext` activo que centraliza todas las rutas. El patron de fallback hibrido garantiza backward compat con el modo legacy.

Cada agente es un modulo Python independiente que:

1. Lee sus inputs desde el workspace activo (o `input/` en modo legacy).
2. Procesa la informacion con IA o reglas deterministicas.
3. Valida y escribe su output como JSON en `{workspace}/artifacts/`, o genera archivos en `{workspace}/output/site/`.

Los agentes no se comunican directamente entre si. El contrato entre etapas son archivos JSON.

## Workspace Engine (Fase 3)

```text
WorkspaceContext
  workspace_name: str
  workspace_root: Path            workspaces/{name}/
  brief_path                      workspaces/{name}/brief.md
  assets_path                     workspaces/{name}/assets/
  artifacts_path                  workspaces/{name}/artifacts/
  site_output_path                workspaces/{name}/output/site/
  executions_path                 workspaces/{name}/executions/
  current_execution_path          workspaces/{name}/executions/run-XXXX/
  logs_path                       workspaces/{name}/executions/run-XXXX/logs/
  metadata_path                   workspaces/{name}/workspace.json
  references_path                 workspaces/{name}/references/
  notes_path                      workspaces/{name}/notes/
  brand_path                      workspaces/{name}/brand/
```

Flujo en modo workspace:
```
main.py --workspace NAME
  → WorkspaceManager.load_or_create(name)   # crea o abre directorio
  → WorkspaceManager.migrate_from_legacy()  # copia brief/assets si workspace nuevo
  → set_active_workspace(ctx)               # activa singleton modulo-nivel
  → WorkspaceManager.get_next_run_id(ctx)   # "run-XXXX"
  → ctx.start_execution(run_id)             # crea executions/run-XXXX/
  → WorkspaceManager.index_workspace(ctx)   # references/notes/brand → JSON
  → run_pipeline(workspace_name)            # ExecutionEngine corre los 12 steps
  [FINALLY]
  → WorkspaceManager.snapshot_execution()  # copia artifacts + site al run dir
  → WorkspaceManager.update_metadata()     # actualiza workspace.json
```

Desde Fase 2.7 esos contratos son formales: cada artifact obligatorio tiene un JSON Schema en `schemas/` y el orchestrator lo valida inmediatamente despues de que el agente productor lo escribe. Si un artifact no cumple su schema, el pipeline se detiene antes de ejecutar el siguiente agente.

## Flujo actual

```mermaid
flowchart TD
    A[input/brief.md or input/brief.txt] --> B[BriefTranslatorAgent]
    B --> C[(project.json)]
    C --> BP[BusinessProfileAgent]
    A2[input/assets/] --> AA[AssetsAgent]
    BP --> BPF[(business_profile.json)]
    AA --> AS[(assets.json)]
    C --> E[BrandingAgent]
    BPF --> E
    AS --> E
    BP --> SA[SolutionArchitectAgent]
    AA --> SA
    C --> SA
    SA --> SP[(solution_profile.json)]
    SP --> SB[SiteBlueprintAgent]
    C --> SB
    BPF --> SB
    AS --> SB
    SB --> SBF[(site_blueprint.json)]
    SBF --> D[FunctionalAnalystAgent]
    C --> D
    D --> F[(functional_spec.json)]
    F --> G[UXStructureAgent]
    G --> H[(layout.json)]
    H --> I[CopyAgent]
    F --> I
    C --> I
    BPF --> I
    I --> J[(content.json)]
    E --> K[(branding.json)]
    J --> L[PageSpecAgent]
    C --> L
    AS --> L
    BPF --> L
    L --> M[(page_spec.json)]
    M --> N[FrontendBuilderAgent]
    J --> N
    AS --> N
    N --> O[output/site/index.html]
    N --> P[output/site/styles.css]
    N --> Q[output/site/script.js]
    J --> R[QAAgent]
    H --> R
    M --> R
    O --> R
    AS --> R
    R --> S[(qa_report.json)]
```

## Agentes

| Orden | Agente | Usa IA | Output principal |
|---|---|---|---|
| 1 | `BriefTranslatorAgent` | Si | `project.json` |
| 2 | `BusinessProfileAgent` | No | `business_profile.json` |
| 3 | `AssetsAgent` | No | `assets.json` |
| 4 | `SolutionArchitectAgent` | No | `solution_profile.json` |
| 5 | `SiteBlueprintAgent` | No | `site_blueprint.json` |
| 6 | `FunctionalAnalystAgent` | Si | `functional_spec.json` |
| 7 | `UXStructureAgent` | Si | `layout.json` |
| 8 | `BrandingAgent` | Si | `branding.json` |
| 9 | `CopyAgent` | Si | `content.json` |
| 10 | `PageSpecAgent` | No | `page_spec.json` |
| 11 | `FrontendBuilderAgent` | No | `output/site/*` |
| 12 | `QAAgent` | No | `qa_report.json` |

## Artefactos

| Archivo | Productor | Consumidores |
|---|---|---|
| `project.json` | `BriefTranslatorAgent` | `BusinessProfileAgent`, `FunctionalAnalystAgent`, `BrandingAgent`, `CopyAgent`, `PageSpecAgent` |
| `business_profile.json` | `BusinessProfileAgent` | `BrandingAgent`, `CopyAgent`, `PageSpecAgent`, `QAAgent` |
| `assets.json` | `AssetsAgent` | `SolutionArchitectAgent`, `BrandingAgent`, `PageSpecAgent`, `FrontendBuilderAgent`, `QAAgent` |
| `solution_profile.json` | `SolutionArchitectAgent` | `SiteBlueprintAgent`, `FunctionalAnalystAgent` (opcional), `PageSpecAgent` (opcional), futuros Builders |
| `site_blueprint.json` | `SiteBlueprintAgent` | `FunctionalAnalystAgent` (opcional, agrega `blueprint_context`), `UXStructureAgent` (opcional, agrega `blueprint_context`), `PageSpecAgent` (opcional, agrega `blueprint_context`), Art Director y Site Composition Engine futuros |
| `functional_spec.json` | `FunctionalAnalystAgent` | `UXStructureAgent`, `CopyAgent` |
| `layout.json` | `UXStructureAgent` | `CopyAgent`, `QAAgent` |
| `branding.json` | `BrandingAgent` | Referencia futura para themes custom |
| `content.json` | `CopyAgent` | `PageSpecAgent`, `FrontendBuilderAgent`, `QAAgent` |
| `page_spec.json` | `PageSpecAgent` | `FrontendBuilderAgent`, `QAAgent` |
| `qa_report.json` | `QAAgent` | Output final |

## Pipeline Engine (Fase 2.9)

### Flujo de ejecucion

```
orchestrator.run_pipeline()
  → _load_config()          # config/orchestrator.json + config/pipeline.json
  → PipelineLoader().load() # config/pipeline_definition.yaml → PipelineDefinition
  → ExecutionEngine().run() # itera steps habilitados via AgentRegistry
```

### `config/pipeline_definition.yaml`

Fuente de verdad del pipeline. Contiene los 12 steps con:
- `id`: identificador unico del step.
- `agent`: nombre exacto de la clase registrada en `AgentRegistry`.
- `enabled`: `true`|`false` — si es `false`, el step no se ejecuta ni cuenta en `steps_total`.
- `depends_on`: lista de IDs de steps que deben completarse antes (validacion, no ejecucion paralela).
- `requires`: artifacts de entrada que deben existir antes de correr el agente (pre-check).
- `produces`: artifacts producidos a validar con JSON Schema despues del agente (post-check).

### `core/agent_registry.py`

- `_REGISTRY`: dict modulo-nivel `{agent_name: agent_class}`.
- `register(name, cls)`: agrega un agente.
- `resolve(name)`: resuelve la clase; lanza `ConfigurationError` si no existe.
- El engine llama a `agent_registry.resolve(step.agent)` para obtener la clase.
- Para tests: `monkeypatch.setitem(agent_registry._REGISTRY, "AgentName", MockClass)` o fixture `patch_agent`.

### `core/pipeline_loader.py`

- `PipelineLoader().load(path)`: carga y valida un YAML.
- Valida: campos requeridos, IDs unicos, `depends_on` referencian IDs existentes, sin ciclos.
- Retorna `PipelineDefinition` con lista de `StepDefinition`.
- `PipelineDefinition.enabled_steps`: lista de steps con `enabled=True`.

### `core/execution_engine.py`

- Recibe `PipelineDefinition` y config.
- Para cada step habilitado: pre-check → resolucion via registry → ejecucion → post-validacion.
- Escribe `pipeline_result.json` siempre via `try/finally`.
- Registra logs via `_setup_logger()`.
- Lanza `PipelineError` si un step falla y `stop_on_error=True`.

### `core/orchestrator.py`

Punto de entrada delgado. Solo:
1. Carga config de `config/orchestrator.json` y `config/pipeline.json`.
2. Carga `config/pipeline_definition.yaml` via `PipelineLoader`.
3. Crea `ExecutionEngine` y ejecuta el pipeline.
4. En exito: imprime resumen.

## Orchestrator Hardening (Fase 2.8)

### Pipeline Result

Cada ejecucion genera `output/artifacts/pipeline_result.json` con estado global, duracion, paso fallido y resultado de QA. Se escribe siempre, incluso si el pipeline falla.

Estructura:

```json
{
  "pipeline_name": "html_onepage_pipeline",
  "pipeline_version": "1.0",
  "status": "success|failed",
  "started_at": "...", "finished_at": "...", "duration_seconds": 0,
  "steps_total": 12, "steps_executed": 0, "steps_failed": 0,
  "failed_step": null, "failure_reason": null,
  "qa_passed": true, "warnings": [],
  "steps": [{ "id": "...", "agent": "...", "status": "...", ... }]
}
```

### Logging estructurado

Cada ejecucion genera `logs/run-YYYYMMDD-HHMMSS.log`. El logger usa el modulo estandar `logging` con un `FileHandler` por ejecucion. Registra inicio, cada step, artifacts validados, errores y stacktrace.

### Typed Errors (`core/errors.py`)

Todas las excepciones del pipeline estan centralizadas en `core/errors.py`:

- `PipelineError` — pipeline detenido por step obligatorio fallido.
- `AgentExecutionError` — excepcion inesperada dentro de un agente.
- `ArtifactValidationError` — artifact no cumple su JSON Schema (movido de `schema_validator.py`; sigue importable desde ahi por compatibilidad).
- `MissingArtifactError` — artifact requerido no existe antes de que corra el agente.
- `ConfigurationError` — configuracion invalida o faltante.

### Config del Orchestrator (`config/orchestrator.json`)

```json
{
  "stop_on_error": true,
  "max_retries": 0,
  "retry_agents": [],
  "log_level": "INFO",
  "write_pipeline_result_on_failure": true
}
```

### Step Wrapper

Cada agente se ejecuta a traves de `_run_step()`:

1. Pre-check: artifacts de entrada existen en `output/artifacts/`.
2. Ejecuta `agent_class().run()`.
3. Post-check: valida artifacts producidos con JSON Schema.
4. Registra duracion, estado, artifacts validados, warnings y error.

Si el step falla y `stop_on_error=true`, el orchestrator detiene el pipeline y escribe `pipeline_result.json` antes de lanzar `PipelineError`.

### Consola

```text
[1/12] BriefTranslatorAgent... OK (0.42s)
[2/12] BusinessProfileAgent... OK (0.03s)
...
Pipeline completed successfully.
QA passed: True
```

En caso de error:

```text
[6/12] BrandingAgent... FAILED (0.12s)

Reason:
Missing artifact: assets.json

Full details:
logs/run-20260629-153000.log
```

---

## Contratos de artifacts

Los contratos viven en `schemas/` y son validados por `core/schema_validator.py`.

```text
schemas/
  project.schema.json
  business_profile.schema.json
  assets.schema.json
  solution_profile.schema.json
  site_blueprint.schema.json
  functional_spec.schema.json
  layout.schema.json
  branding.schema.json
  content.schema.json
  page_spec.schema.json
  qa_report.schema.json
  workspace.schema.json
```

Reglas vigentes:

- Cada agente productor debe tener un schema para su artifact principal.
- `core/execution_engine.py` valida el artifact despues de cada agente productor.
- Un artifact invalido detiene el pipeline inmediatamente.
- El error debe indicar agente productor, artifact, campo invalido y motivo.
- `QAAgent` tambien valida existencia y schema de los artifacts obligatorios.
- `workspace.schema.json` existe como preparacion futura; no forma parte del pipeline actual.

## Component Library

Los componentes viven en `components/{type}/{variant}/`.

Estructura esperada:

```text
components/{type}/{variant}/
  component.html.j2
  component.css
  schema.json      # recomendado; no todos los componentes historicos lo tienen
  README.md        # recomendado; no todos los componentes historicos lo tienen
```

Estado real actual: **43 componentes**.

```text
benefits/benefits_cards
benefits/benefits_grid
benefits/benefits_horizontal
benefits/benefits_icons
contact/contact_form
contact/contact_map
contact/contact_simple
contact/contact_split
faq/faq_accordion
faq/faq_cards
footer/footer_center
footer/footer_columns
footer/footer_corporate
footer/footer_simple
hero/hero_center
hero/hero_centered
hero/hero_fullscreen
hero/hero_gradient
hero/hero_image_left
hero/hero_image_right
hero/hero_split
location/location_map
navbar/navbar_center
navbar/navbar_cta
navbar/navbar_modern
navbar/navbar_simple
navbar/navbar_sticky
navbar/navbar_transparent
pricing/pricing_cards
pricing/pricing_comparison
pricing/pricing_featured
pricing/pricing_three_columns
schedule/schedule_table
services/services_alternating
services/services_cards
services/services_grid
services/services_icons
team/team_cards
team/team_circle
team/team_grid
testimonials/testimonials_cards
testimonials/testimonials_quotes
testimonials/testimonials_slider
```

## Theme System

Los themes viven en `themes/{theme}/` y definen variables CSS y metadata.

Estado real actual: **10 themes**.

```text
corporate_blue
corporate_clean
fitness_dark
fitness_light
lawyer_professional
medical_clean
minimal_light
minimal_white
restaurant_modern
startup_gradient
```

Cada theme debe contener:

- `variables.css`
- `theme.json`

`PageSpecAgent` selecciona el theme con `THEME_MAP` segun keywords de industria.

## Design System modular

El builder actual no usa `styles/base.css` como centro del sistema visual.

La cascada CSS real es:

```text
styles.css final =
  themes/{theme}/variables.css
  + BRANDING OVERRIDE: :root { --color-heading, --color-accent, --color-accent-hover, --color-accent-rgb,
                                --color-accent-shadow, --color-bg, --color-text, --font-heading, --font-body }
  + styles/design-system/variables.css
  + styles/design-system/typography.css
  + styles/design-system/spacing.css
  + styles/design-system/buttons.css
  + styles/design-system/cards.css
  + styles/design-system/forms.css
  + styles/design-system/utilities.css
  + styles/design-system/animations.css
  + components/{type}/{variant}/component.css
```

El bloque BRANDING OVERRIDE se genera desde `branding.json`. Si `branding.json` esta ausente, se omite el bloque. Los colores del cliente siempre sobreescriben los del theme.

`styles/base.css` existe como archivo legado de sesiones anteriores. No esta referenciado por `FrontendBuilderAgent` y no debe asumirse como fuente principal del sistema visual.

## PageSpecAgent

`PageSpecAgent` es una etapa deterministica. Sus responsabilidades actuales son:

- Seleccionar theme por industria.
- Mapear secciones de `content.json` a componentes.
- Seleccionar variantes por industria con `VARIANT_MAP`.
- Asignar IDs canonicos para navegacion one-page.
- Construir `navigation_items` para navbars y footers.
- Adaptar datos genericos de copy al contrato esperado por cada componente.
- Incorporar assets reales (`logo`, `favicon`, `hero`) al `page_spec.json` cuando existen.

Estructuras relevantes:

- `SECTION_COMPONENT_MAP`
- `THEME_MAP`
- `VARIANT_MAP`
- `SECTION_ID_MAP`

## FrontendBuilderAgent

`FrontendBuilderAgent`:

- Lee `page_spec.json` y `content.json`.
- Carga el theme indicado.
- Concatena Design System y CSS de componentes usados.
- Renderiza cada componente con Jinja2.
- Ensambla `index.html` con `templates/base.html.j2`.
- Genera `script.js` con navegacion, menu mobile, active links, scroll reveal y boton flotante de WhatsApp si hay numero.
- Copia/asegura assets usados en `output/site/assets/`.
- Usa favicon y logo real si estan presentes.
- Usa imagen hero real si esta presente; si no, usa `assets/placeholder.svg`.

No usa IA. No inventa HTML ni CSS.

## QAAgent

QA actual por reglas:

- Valida contenido por seccion.
- Valida presencia de CTA.
- Detecta placeholders usando `config/design_rules.json`.
- Valida WhatsApp y direccion.
- Valida existencia del theme.
- Valida existencia de templates de componentes usados.
- Detecta IDs duplicados.
- Valida anchors del HTML generado.
- Reporta links vacios, `href="#"` y links internos invalidos para `one_page`.
- Valida logo, favicon, imagenes y recursos referenciados como warnings.
- Valida WhatsApp, email y links sociales como warnings.
- Reporta uso de placeholders visuales.
- Valida que los artifacts obligatorios cumplan sus JSON Schemas.

Pendiente v1.2:

- Validacion previa de templates Jinja2.
- Validacion sistematica de `data['items']`.
- Accesibilidad basica.
- Validacion HTML mas profunda.

## Assets

Assets actuales:

- `assets/placeholder.svg`
- `assets/icons/*.svg`
- `input/assets/` para recursos reales del cliente.
- `output/site/assets/` para recursos copiados que usa el sitio generado.

`AssetsAgent` no usa IA. Lee `config/assets.json`, inspecciona `input/assets/`, copia recursos validos a `output/site/assets/` y genera `output/artifacts/assets.json`.

Estructura esperada:

```text
input/
  brief.md                 # preferido
  brief.txt                # compatibilidad
  assets/
    logo.png
    favicon.ico
    hero.jpg
    gallery/
    team/
```

`config/assets.json` define extensiones permitidas, tamanio maximo, formatos soportados, carpetas monitoreadas y keywords para clasificar logo, favicon, hero, galeria y equipo.

## Business Profile

`BusinessProfileAgent` genera `output/artifacts/business_profile.json` inmediatamente despues de `BriefTranslatorAgent`.

Estructura:

```json
{
  "company": {},
  "branding": {},
  "contact": {},
  "assets": {}
}
```

Este artefacto representa al negocio del cliente. Centraliza identidad, contacto y disponibilidad real de recursos. No inventa telefono, WhatsApp, email, redes, direccion ni Google Maps; si el brief no trae un dato, queda vacio.

## Estructura de directorios

```text
ai-web-factory-mvp/
  START_HERE.md
  VISION.md
  CONTEXT.md
  input/
    brief.md
    assets/
  agents/
  core/
    errors.py             # excepciones tipadas del pipeline
    agent_registry.py     # registro de agentes
    pipeline_loader.py    # carga y valida pipeline_definition.yaml
    execution_engine.py   # motor de ejecucion de steps
    orchestrator.py       # punto de entrada delgado
    schema_validator.py
    schemas.py
    llm_client.py
    file_manager.py
  components/
  schemas/
  themes/
  styles/
    base.css                  # legado, no cargado por el builder actual
    design-system/
  templates/
  assets/
  config/
    design_rules.json
    assets.json
    orchestrator.json         # configuracion de ejecucion
    pipeline.json             # configuracion del pipeline
    pipeline_definition.yaml  # definicion declarativa del pipeline
  logs/                       # generado en runtime
    run-YYYYMMDD-HHMMSS.log
  output/
    artifacts/
      pipeline_result.json    # generado en cada ejecucion
    site/
  prompts/
  docs/
  .ai/
    DEVELOPER_GUIDE.md
```

## Modo Mock vs Modo Real

- `USE_MOCK_LLM=true`: `core/llm_client.py` devuelve respuestas mock hardcodeadas por agente.
- `USE_MOCK_LLM=false` + `OPENAI_API_KEY`: se usa OpenAI con `gpt-4o-mini` y JSON como formato de respuesta.
- `BusinessProfileAgent`, `AssetsAgent`, `PageSpecAgent`, `FrontendBuilderAgent` y `QAAgent` no usan LLM.

## Test Suite

La suite automatizada vive en `tests/` y se ejecuta con `pytest` o `python run_tests.py`.

Principios:

- Siempre fuerza `USE_MOCK_LLM=true`.
- No llama a OpenAI.
- No requiere internet.
- No depende de archivos reales del usuario.
- Usa workspaces temporales en `output/test-workspaces/`.
- Valida pipeline, agentes, artefactos, Builder, QA, Design System y documentacion.

Archivos principales:

```text
tests/
  conftest.py
  test_pipeline_mock.py
  test_brief_translator.py
  test_business_profile.py
  test_assets_agent.py
  test_branding_agent.py
  test_page_spec_agent.py
  test_frontend_builder.py
  test_qa_agent.py
  test_design_system.py
  test_documentation.py
  test_schema_validation.py
  test_orchestrator_hardening.py
  test_agent_registry.py
  test_pipeline_loader.py
  test_execution_engine.py
run_tests.py
pytest.ini
```


