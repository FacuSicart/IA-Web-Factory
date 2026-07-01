# AI Web Factory MVP

Una fabrica local de sitios web con arquitectura multiagente. Escribe un brief de cliente en texto libre y el sistema genera automaticamente una web completa HTML/CSS/JS.

> **Nuevo en el proyecto?** Empieza por [`START_HERE.md`](START_HERE.md).
> Para entender la filosofia y los principios, lee [`VISION.md`](VISION.md).
> Para ver el estado actual, lee [`CONTEXT.md`](CONTEXT.md).

**Version actual: v1.8.0**

---

## Que hace

1. Lee el brief del cliente (texto libre) desde `workspaces/{nombre}/brief.md`
2. Detecta la industria del brief y activa mocks especificos por rubro
3. Procesa el brief a traves de un pipeline de 13 agentes especializados
4. Valida templates Jinja2 antes de renderizar
5. Genera `workspaces/{nombre}/output/site/index.html` â€” web lista para abrir en el navegador

---

## Requisitos

- Python 3.11 o superior
- pip

---

## Instalacion

```bash
# 1. Clonar o descargar el proyecto
cd ai-web-factory-mvp

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Configurar entorno
cp .env.example .env
```

---

## Configuracion

Editar `.env`:

```env
# Para correr sin pagar API (modo demo):
USE_MOCK_LLM=true
OPENAI_API_KEY=

# Para usar IA real:
USE_MOCK_LLM=false
OPENAI_API_KEY=sk-tu-clave-aqui
```

---

## Como usar

### Con Workspace (recomendado)

```bash
python main.py --workspace fitzone-studio
```

El sistema crea `workspaces/fitzone-studio/` y migra el brief desde `input/brief.md` si existe.

Resultado:
- Artifacts en `workspaces/fitzone-studio/artifacts/`
- Sitio en `workspaces/fitzone-studio/output/site/index.html`
- Snapshot en `workspaces/fitzone-studio/executions/run-0001/`
- Log en `workspaces/fitzone-studio/executions/run-0001/logs/`

### Sin Workspace (modo legacy)

```bash
# Escribir brief en input/brief.md, luego:
python main.py
```

Resultado en `output/artifacts/` y `output/site/`.

---

## Resultado esperado (modo Workspace)

```
workspaces/fitzone-studio/
  brief.md                    <- Brief del cliente
  artifacts/
    project.json              <- Proyecto analizado
    business_profile.json     <- Perfil del negocio
    assets.json               <- Assets detectados
    solution_profile.json     <- Estrategia de solucion
    site_blueprint.json       <- Plano logico del sitio
    functional_spec.json      <- Especificacion funcional
    layout.json               <- Estructura UX
    branding.json             <- Paleta y tipografia
    content.json              <- Textos del sitio
    page_spec.json            <- Spec de componentes
    art_direction.json        <- Evaluacion de arte y composicion
    qa_report.json            <- Reporte de calidad
    pipeline_result.json      <- Resultado de la ejecucion
  output/site/
    index.html                <- Abrir en el navegador
    styles.css
    script.js
  executions/run-0001/
    execution.json
    logs/
```

---

## Estructura del proyecto

```
ai-web-factory-mvp/
  workspaces/                  # Unidad principal por cliente (Fase 3)
    {nombre}/
      brief.md
      artifacts/
      output/site/
      executions/
      assets/
      references/
      notes/
      brand/
      workspace.json
  agents/                      # 13 agentes especializados
  core/
    orchestrator.py            # Punto de entrada delgado
    execution_engine.py        # Motor de ejecucion de steps
    agent_registry.py          # Registro de agentes
    pipeline_loader.py         # Carga y valida YAML
    workspace_context.py       # WorkspaceContext + singleton activo
    workspace_manager.py       # CRUD de workspaces
    mock_registry.py           # Deteccion de industria, carga de mocks
    template_validator.py      # Validacion previa de templates Jinja2
    file_manager.py            # Fallback hibrido workspace/legacy
    schema_validator.py        # Validacion JSON Schema
    errors.py                  # Excepciones tipadas del pipeline
    schemas.py                 # Modelos Pydantic v2
    llm_client.py              # Cliente OpenAI + modo mock
  mocks/                       # 36 archivos de mock (6 industrias x 6 artifacts)
    fitness/
    restaurant/
    lawyer/
    medical/
    startup/
    corporate/
  tools/                       # Herramientas de Developer Experience
    verify_docs.py             # Documentation Health Check
    verify_workspace.py        # Workspace Health Check
    find_legacy_paths.py       # Detector de rutas legacy hardcodeadas
  schemas/                     # JSON Schema contracts para artifacts
  config/
    pipeline_definition.yaml   # Fuente de verdad del pipeline
    pipeline.json
    orchestrator.json
    page_spec_rules.json
    design_rules.json
    assets.json
  components/                  # Component Library (43 componentes)
  themes/                      # Theme System (10 themes)
  styles/design-system/        # Design System modular
  templates/                   # Templates Jinja2 base
  prompts/                     # System prompts de IA
  tests/                       # Suite automatizada (371 tests)
  docs/                        # Documentacion
  input/                       # Legacy â€” solo para modo sin --workspace
  output/                      # Legacy â€” solo para modo sin --workspace
  main.py
  run_tests.py
  requirements.txt
  .env.example
```

---

## Modo Mock vs Modo Real

| | Mock (`USE_MOCK_LLM=true`) | Real (`USE_MOCK_LLM=false`) |
|---|---|---|
| API key | No necesaria | Requerida |
| Costo | Gratis | Consume tokens de OpenAI |
| Velocidad | Instantaneo | ~10-30 segundos |
| Industria | Detectada desde brief (fitness/restaurant/lawyer/medical/startup/corporate) | Analisis real del brief |
| Uso recomendado | Desarrollo, demos, testing | Produccion |

---

## Tests

La suite automatizada corre siempre en modo mock y no llama a OpenAI.

```bash
pytest
python run_tests.py
```

En Windows con el entorno local:

```powershell
$env:USE_MOCK_LLM='true'; .\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe run_tests.py
```

452 tests validan pipeline, agentes, artefactos, Builder, QA, Design System, branding overrides, visual identity resolver, design tokens, validacion de componentes, mock registry, template validator, workspace health, solution architect, site blueprint, blueprint integration, contract enrichment y art director.

---

## DX Tools

```powershell
# Verificar coherencia de documentacion
.\.venv\Scripts\python.exe tools/verify_docs.py

# Verificar salud de un workspace
.\.venv\Scripts\python.exe tools/verify_workspace.py fitzone-studio

# Detectar rutas legacy hardcodeadas
.\.venv\Scripts\python.exe tools/find_legacy_paths.py
```

---

## Agentes (pipeline de 13 pasos)

| # | Agente | Usa IA | Input principal | Output |
|---|---|---|---|---|
| 1 | BriefTranslatorAgent | Si | brief | project.json |
| 2 | BusinessProfileAgent | No | project + brief | business_profile.json |
| 3 | AssetsAgent | No | assets/ | assets.json |
| 4 | SolutionArchitectAgent | No | project + profile + assets | solution_profile.json |
| 5 | SiteBlueprintAgent | No | project + profile + assets + solution | site_blueprint.json |
| 6 | FunctionalAnalystAgent | Si | project.json + site_blueprint.json (opcional) | functional_spec.json |
| 7 | UXStructureAgent | Si | functional_spec.json + site_blueprint.json (opcional) | layout.json |
| 8 | BrandingAgent | Si | project + profile + assets | branding.json |
| 9 | CopyAgent | Si | project + spec + layout + profile | content.json |
| 10 | PageSpecAgent | No | content + project + assets | page_spec.json |
| 11 | ArtDirectorAgent | No | todos los artifacts | art_direction.json |
| 12 | FrontendBuilderAgent | No | page_spec + content | HTML/CSS/JS |
| 13 | QAAgent | No | artifacts + HTML | qa_report.json |

---

## Documentacion

| Archivo | Contenido |
|---|---|
| [`START_HERE.md`](START_HERE.md) | Punto de entrada â€” leer primero |
| [`VISION.md`](VISION.md) | Filosofia y principios permanentes |
| [`CONTEXT.md`](CONTEXT.md) | Estado actual del proyecto |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Arquitectura, diagrama, directorios |
| [`docs/AGENTS.md`](docs/AGENTS.md) | Documentacion de cada agente |
| [`docs/DECISIONS.md`](docs/DECISIONS.md) | Decisiones de arquitectura |
| [`docs/ROADMAP.md`](docs/ROADMAP.md) | Funcionalidades planeadas |
| [`docs/SESSION_LOG.md`](docs/SESSION_LOG.md) | Historial de sesiones |
| [`docs/TODO.md`](docs/TODO.md) | Tareas pendientes priorizadas |
| [`.ai/DEVELOPER_GUIDE.md`](.ai/DEVELOPER_GUIDE.md) | Guia tecnica para IAs |

