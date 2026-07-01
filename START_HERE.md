# START HERE - AI Web Factory MVP

Este es el punto de entrada obligatorio para cualquier desarrollador o IA que trabaje sobre este proyecto.

No implementes nada antes de leer este archivo completo.

---

## Que es AI Web Factory

AI Web Factory es una fabrica local de sitios web con arquitectura multiagente.

El sistema toma un brief textual, lo procesa a traves de una cadena de agentes especializados y produce un sitio web estatico completo en HTML/CSS/JS.

Principio central:

- La IA interpreta brief, alcance, estructura, branding y copy.
- Las reglas deterministicas seleccionan componentes, themes, variantes y hacen QA.
- El builder no genera HTML/CSS libre; renderiza componentes Jinja2 existentes.

---

## Lectura obligatoria antes de tocar codigo

| Paso | Archivo | Que encontraras |
|---|---|---|
| 1 | `VISION.md` | Filosofia, principios y rol del Arquitecto Principal |
| 2 | `CONTEXT.md` | Estado real actual del proyecto |
| 3 | `docs/ARCHITECTURE.md` | Arquitectura, artefactos, CSS vigente y estructura |
| 4 | `docs/TODO.md` | Pendientes priorizados |
| 5 | `docs/SESSION_LOG.md` | Historial de sesiones |
| 6 | `.ai/DEVELOPER_GUIDE.md` | Guia tecnica para crear/agregar piezas sin romper arquitectura |

Recien despues de leer estos archivos se puede implementar.

---

## Estado actual resumido

- Version actual: v1.7.1 / Fase 5.1: Blueprint Integration.
- **El Workspace es la unidad principal.** `python main.py --workspace fitzone-studio` crea/usa el Workspace.
- `core/workspace_context.py` — `WorkspaceContext` con propiedades de path; singleton `set_active_workspace` / `get_active_workspace`.
- `core/workspace_manager.py` — CRUD de workspaces; migracion legacy; indexacion refs/notas/brand; snapshots.
- Patron de fallback hibrido: `file_manager`, `execution_engine` y agentes comprueban workspace activo primero; usan legacy si no hay ninguno.
- pipeline de 12 pasos definido en `config/pipeline_definition.yaml` (no en codigo).
- `core/orchestrator.py` es un punto de entrada delgado: configura workspace → carga config → carga YAML → ejecuta engine → snapshot.
- `core/execution_engine.py` contiene toda la logica de ejecucion de steps.
- `core/agent_registry.py` registra los 12 agentes; el engine resuelve agentes solo via registro.
- `core/pipeline_loader.py` lee y valida el YAML con deteccion de ciclos y dependencias.
- En modo Workspace: artifacts en `workspaces/{name}/artifacts/`, sitio en `workspaces/{name}/output/site/`, log en `executions/run-XXXX/logs/`.
- Los artifacts son contratos formales y se validan con JSON Schema antes de continuar el pipeline.
- Los errores del pipeline son claros: step fallido, agente, artifact esperado, razon y stacktrace en log.
- `BusinessProfileAgent` genera `business_profile.json` inmediatamente despues de `BriefTranslatorAgent`.
- `AssetsAgent` genera `assets.json` desde el workspace `assets/` (o `input/assets/` en modo legacy).
- `SolutionArchitectAgent` genera `solution_profile.json` despues de business_profile y assets. Infiere solution_type, page_strategy, required_capabilities, technical_recommendation y delivery_recommendation. Consulta `config/platform_capabilities.json`.
- `SiteBlueprintAgent` genera `site_blueprint.json` despues de Solution Architect. Modela la estructura logica del sitio sin generar HTML, navegacion real ni multipagina.
- `FunctionalAnalystAgent`, `UXStructureAgent` y `PageSpecAgent` consumen `site_blueprint.json` opcionalmente y agregan `blueprint_context` a sus artifacts. Si el blueprint no existe, funcionan exactamente igual que antes.
- Component Library real: 43 componentes.
- Theme System real: 10 themes.
- Design System modular activo en `styles/design-system/`.
- `styles/base.css` existe como legado y no es cargado por `FrontendBuilderAgent`.
- `PageSpecAgent` selecciona componentes, themes, variantes, IDs y navegacion por reglas en `config/page_spec_rules.json`.
- `FrontendBuilderAgent` consume `branding.json` e inyecta override CSS con colores, y Design Tokens desde `visual_identity`.
- `FrontendBuilderAgent` valida datos de cada componente contra `schema.json` antes del render.
- `QAAgent` valida contenido, placeholders, WhatsApp, email, redes, direccion, theme, componentes, assets, IDs, anchors y links basicos.
- `config/design_rules.json` contiene reglas usadas por QA.
- Smart Mock System: `core/mock_registry.py` detecta industria del brief y carga `mocks/{industry}/{artifact}.json`. 6 industrias x 6 artifacts = 36 mocks.
- `core/template_validator.py` valida existencia y sintaxis Jinja2 de templates antes del render.
- DX Tools: `tools/verify_docs.py`, `tools/verify_workspace.py`, `tools/find_legacy_paths.py`.
- `config/orchestrator.json` contiene configuracion de ejecucion del Orchestrator.
- `config/pipeline.json` contiene configuracion del pipeline (pipeline por defecto, validaciones).
- `config/page_spec_rules.json` contiene reglas visuales externalizadas (themes, variantes, IDs, componentes, hero stats).
- `config/platform_capabilities.json` — registro de Builders disponibles (html_onepage nativo; wordpress/woocommerce/shopify/nextjs no disponibles aun).
- `config/visual_identity_rules.json` — perfiles de identidad visual para 6 industrias (15 propiedades cada una).
- `core/visual_identity_resolver.py` — `VisualIdentityResolver` con jerarquia de 4 niveles (client_explicit > existing_brand > industry_recommendation > system_default).
- `schemas/` contiene los contratos JSON Schema de artifacts (incluyendo `solution_profile.schema.json` y `site_blueprint.schema.json`).
- `core/schema_validator.py` valida artifacts y reporta agente productor, artifact, campo y motivo.
- `core/errors.py` centraliza las excepciones tipadas del pipeline.
- Assets placeholder existen en `assets/`; assets reales del cliente en `workspaces/{name}/assets/` (o `input/assets/` en legacy).

---

## Regla permanente

Ninguna modificacion estructural del proyecto debe realizarse sin actualizar la documentacion correspondiente.

Al finalizar cualquier sesion de desarrollo, actualizar segun aplique:

- `CONTEXT.md`
- `docs/SESSION_LOG.md`
- `docs/TODO.md`
- `docs/DECISIONS.md`
- `docs/ROADMAP.md`
- `.ai/DEVELOPER_GUIDE.md` si cambia el flujo tecnico

---

## Como ejecutar el proyecto

```bash
pip install -r requirements.txt
python main.py --workspace mi-cliente
```

Configuracion:

- `USE_MOCK_LLM=true`: ejecuta sin API.
- `USE_MOCK_LLM=false` + `OPENAI_API_KEY`: usa OpenAI.

Resultado en modo Workspace:

- Brief migrado desde `input/brief.md` → `workspaces/mi-cliente/brief.md`
- Artefactos en `workspaces/mi-cliente/artifacts/`
- Sitio en `workspaces/mi-cliente/output/site/index.html`
- Snapshot en `workspaces/mi-cliente/executions/run-0001/`
- Metadata en `workspaces/mi-cliente/workspace.json`

---

## Estructura principal

```text
ai-web-factory-mvp/
  START_HERE.md
  VISION.md
  CONTEXT.md
  main.py                     # python main.py --workspace <name>
  workspaces/                 # unidad principal por cliente (Fase 3)
    {nombre}/
      brief.md                # brief del cliente
      assets/                 # assets del cliente (logo, hero, gallery, team)
      artifacts/              # artifacts JSON del pipeline
      output/
        site/                 # sitio generado (index.html, styles.css, script.js)
      executions/
        run-0001/             # snapshot por ejecucion
          artifacts/
          output/site/
          logs/
          execution.json
      references/             # documentos de referencia del cliente
      notes/                  # notas internas del proyecto
      brand/                  # archivos de marca (logo ai, paletas, fuentes)
      workspace.json          # metadata del workspace
  input/                      # legacy — solo para modo sin --workspace
    brief.md
    brief.txt
    assets/
  agents/
  core/
    workspace_context.py      # WorkspaceContext dataclass + singleton activo
    workspace_manager.py      # WorkspaceManager CRUD, migracion, snapshots
    file_manager.py           # fallback hibrido workspace/legacy
    execution_engine.py
    orchestrator.py
    schema_validator.py
  components/
  schemas/
    project.schema.json
    business_profile.schema.json
    assets.schema.json
    functional_spec.schema.json
    layout.schema.json
    branding.schema.json
    content.schema.json
    page_spec.schema.json
    qa_report.schema.json
    solution_profile.schema.json
    site_blueprint.schema.json
    workspace.schema.json
  themes/
  styles/
    base.css                  # legado
    design-system/            # CSS compartido vigente
  templates/
  assets/
  config/
    design_rules.json
    assets.json
    orchestrator.json
    pipeline.json
    pipeline_definition.yaml
    page_spec_rules.json
    platform_capabilities.json
  output/                     # legacy — solo para modo sin --workspace
    artifacts/
    site/
  logs/                       # legacy — en workspace va dentro de executions/
  prompts/
  docs/
  .ai/
    DEVELOPER_GUIDE.md
```


