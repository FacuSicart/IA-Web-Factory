# DEVELOPER GUIDE - Para IAs que trabajen en este proyecto

Este archivo esta dirigido a IAs y desarrolladores que trabajen sobre AI Web Factory MVP.

Lee `START_HERE.md`, `VISION.md`, `CONTEXT.md` y `docs/ARCHITECTURE.md` antes de modificar codigo.

---

## Reglas fundamentales

```text
NUNCA generar HTML completamente libre desde un agente.
NUNCA generar CSS aleatorio o inline desde un agente.
NUNCA inventar URLs externas o paths a archivos no generados.
NUNCA comunicar agentes directamente entre si.
NUNCA romper compatibilidad de schemas sin actualizar consumidores.
SIEMPRE usar componentes para elementos visuales.
SIEMPRE usar themes y variables CSS para valores visuales.
SIEMPRE usar artefactos JSON como contrato entre agentes.
SIEMPRE validar artifacts con JSON Schema antes de consumirlos.
SIEMPRE documentar cambios estructurales.
SIEMPRE actualizar CONTEXT.md y SESSION_LOG.md al finalizar una sesion.
```

---

## Estado tecnico vigente

- Pipeline: 13 pasos definidos en `config/pipeline_definition.yaml`.
- `BusinessProfileAgent` produce `business_profile.json` despues de `BriefTranslatorAgent`.
- `AssetsAgent` produce `assets.json` desde `input/assets/` sin IA.
- `SolutionArchitectAgent` (paso 4) produce `solution_profile.json` sin IA. Consulta `config/platform_capabilities.json`. Nunca bloquea el pipeline.
- `SiteBlueprintAgent` (paso 5) produce `site_blueprint.json` sin IA. Modela estructura logica del sitio; no genera HTML ni implementa multipagina.
- `FunctionalAnalystAgent`, `UXStructureAgent` y `PageSpecAgent` consumen `site_blueprint.json` opcionalmente via `_load_optional()` y agregan `blueprint_context` a sus artifacts. Si el blueprint no existe, funcionan identico al anterior.
- Componentes reales: 43.
- Themes reales: 10.
- CSS compartido vigente: `styles/design-system/*.css`.
- `styles/base.css`: legado, no cargado por `FrontendBuilderAgent`.
- Reglas de QA: `config/design_rules.json`.
- Reglas de assets: `config/assets.json`.
- Config del Orchestrator: `config/orchestrator.json` (ejecucion) + `config/pipeline.json` (pipeline).
- Contratos de artifacts: `schemas/*.schema.json`.
- Validador reutilizable: `core/schema_validator.py`.
- Excepciones tipadas: `core/errors.py` (incluye `TemplateBuildError` desde Fase 3.1).
- Registro de agentes: `core/agent_registry.py`.
- Pipeline loader: `core/pipeline_loader.py`.
- Execution engine: `core/execution_engine.py`.
- Pipeline result: en workspace → `workspaces/{name}/artifacts/pipeline_result.json`; en legacy → `output/artifacts/pipeline_result.json`.
- Logs por ejecucion: en workspace → `workspaces/{name}/executions/run-XXXX/logs/`; en legacy → `logs/run-YYYYMMDD-HHMMSS.log`.
- Workspace Engine: `core/workspace_context.py` + `core/workspace_manager.py`.
- Patron de fallback hibrido activo en `core/file_manager.py`, `core/execution_engine.py`, `agents/assets_agent.py`, `agents/qa_agent.py`, `agents/frontend_builder_agent.py`.
- Smart Mock System: `core/mock_registry.py`; mocks en `mocks/{industry}/{artifact}.json` (6 industrias × 6 artifacts = 36 mocks).
- Template Validator: `core/template_validator.py`; llamado desde `FrontendBuilderAgent` antes del render.
- DX Tools: `tools/verify_docs.py`, `tools/verify_workspace.py`, `tools/find_legacy_paths.py`.
- Visual Identity Engine: `core/visual_identity_resolver.py` + `config/visual_identity_rules.json`. `BrandingAgent` siempre llama al resolver.
- Design Tokens: `FrontendBuilderAgent._build_design_token_override()` genera `--vi-*` CSS variables desde `visual_identity`.
- Platform Capabilities: `config/platform_capabilities.json`. Fuente de verdad de que Builders estan disponibles.
- Assets placeholder: `assets/`.
- Assets reales del cliente: colocar en `input/assets/`; se copian a `output/site/assets/`.
- `ArtDirectorAgent` (paso 11) es deterministico. No llama a LLM. Lee artifacts via `_load_optional()`. Produce `art_direction.json`. No modifica ningun artifact existente. El approval_status no detiene el pipeline.
- Tests automatizados: 452 tests, `pytest` o `python run_tests.py`.

Cascada CSS vigente:

```text
themes/{theme}/variables.css
-> BRANDING OVERRIDE :root { --color-accent, --color-heading, --color-bg, ... }
-> DESIGN TOKENS :root { --vi-radius-button, --vi-shadow-card, --vi-section-padding, ... }
-> styles/design-system/*.css
-> components/{type}/{variant}/component.css
```

---

## Como crear un nuevo agente

1. Definir responsabilidad:

- Que problema resuelve.
- Cual es su input.
- Cual es su output.
- Si necesita LLM o puede ser una regla.

2. Agregar schema en `core/schemas.py` si produce un artefacto nuevo.

3. Agregar JSON Schema en `schemas/{artifact}.schema.json`.

4. Crear el archivo del agente en `agents/`.

5. Agregar prompt en `prompts/` solo si usa LLM.

6. Registrar en `core/agent_registry.py` con `register("NombreAgent", NombreAgent)`.

7. Agregar el step en `config/pipeline_definition.yaml` con `id`, `agent`, `depends_on`, `requires` y `produces`.

8. Documentar en:

- `docs/AGENTS.md`
- `docs/ARCHITECTURE.md`
- `docs/DECISIONS.md` si hay decision de arquitectura
- `docs/ROADMAP.md`
- `CONTEXT.md`
- `docs/SESSION_LOG.md`

No agregar agentes nuevos para resolver problemas que pueden ser reglas deterministicas simples.

## Errores tipados (`core/errors.py`)

Todas las excepciones del pipeline estan definidas en `core/errors.py`:

- `PipelineError(step_id, agent, reason)` — pipeline detenido en un step obligatorio.
- `AgentExecutionError(agent, original)` — excepcion inesperada en un agente.
- `ArtifactValidationError(artifact_name, producer, field_path, reason)` — artifact invalido segun schema.
- `MissingArtifactError(artifact_name, required_by)` — artifact requerido ausente antes de un agente.
- `ConfigurationError(message)` — configuracion invalida.
- `ComponentValidationError(component, field, reason)` — datos de componente invalidos segun `schema.json`.

`ArtifactValidationError` esta definida en `core/errors.py` pero sigue siendo importable desde `core/schema_validator` por compatibilidad con codigo existente.

Cuando el Orchestrator detecta un fallo en un step, lanza `PipelineError` (no la excepcion original). La excepcion original queda en `error` del step result y en los logs.

## Pipeline Engine

### Flujo de ejecucion

```
orchestrator.run_pipeline()
  → _load_config()          # config/orchestrator.json + config/pipeline.json
  → PipelineLoader().load() # config/pipeline_definition.yaml → PipelineDefinition
  → ExecutionEngine().run() # itera steps habilitados via AgentRegistry
```

### Agent Registry (`core/agent_registry.py`)

- `_REGISTRY: dict[str, type]` — dict modulo-nivel con todos los agentes registrados.
- `register(name, cls)` — registra un agente.
- `resolve(name)` — resuelve la clase por nombre; lanza `ConfigurationError` si no existe.
- Para tests: `monkeypatch.setitem(agent_registry._REGISTRY, "AgentName", MockClass)`.
- Fixture conveniente: `patch_agent("AgentName", MockClass)` (disponible en `conftest.py`).

### Pipeline Loader (`core/pipeline_loader.py`)

- `PipelineLoader().load(path)` — lee un archivo YAML y retorna `PipelineDefinition`.
- `PipelineLoader().load_from_string(yaml_text)` — para tests.
- Valida: campos requeridos, IDs unicos, `depends_on` validos, sin ciclos.
- No valida si el agente esta registrado — eso es responsabilidad del engine.

### Pipeline Definition (`config/pipeline_definition.yaml`)

Para agregar o modificar un step:

```yaml
steps:
  - id: mi_step            # unico, snake_case
    agent: MiAgente        # nombre exacto de la clase registrada
    enabled: true          # false para desactivar sin borrar
    depends_on:            # IDs de steps que deben completarse antes
      - step_anterior
    requires:              # artifacts que deben existir (pre-check)
      - artifact.json
    produces:              # artifacts a validar con JSON Schema (post-check)
      - mi_output.json
```

### Execution Engine (`core/execution_engine.py`)

No necesita modificarse para agregar agentes o cambiar el orden del pipeline.
Solo se modifica si cambia la logica de ejecucion de steps (wrapper, logging, pre/post check).

## Orchestrator Config (`config/orchestrator.json`)

```json
{
  "stop_on_error": true,
  "max_retries": 0,
  "retry_agents": [],
  "log_level": "INFO",
  "write_pipeline_result_on_failure": true
}
```

Campos:
- `stop_on_error`: si `true`, el pipeline se detiene en el primer step fallido.
- `max_retries`: reservado para reintentos futuros; actualmente debe ser 0.
- `retry_agents`: lista de step IDs que se pueden reintentar; actualmente vacia.
- `log_level`: nivel de logging para el archivo de log.
- `write_pipeline_result_on_failure`: siempre debe ser `true`.

## Pipeline Result (`output/artifacts/pipeline_result.json`)

`run_pipeline()` escribe `pipeline_result.json` en todos los casos (exito o fallo).

No intentar inferir el estado del pipeline leyendo otros artifacts: usar `pipeline_result.json["status"]`.

Si un step falla, `pipeline_result["failed_step"]` contiene el step ID y `pipeline_result["failure_reason"]` la razon. El detalle completo esta en `logs/`.

## Artifact Contracts

Cada artifact obligatorio tiene dos capas de contrato:

- Modelo runtime en `core/schemas.py` cuando el agente lo usa antes de guardar.
- JSON Schema en `schemas/` para validacion entre etapas.

Artifacts actuales:

```text
project.json -> schemas/project.schema.json
business_profile.json -> schemas/business_profile.schema.json
assets.json -> schemas/assets.schema.json
solution_profile.json -> schemas/solution_profile.schema.json
site_blueprint.json -> schemas/site_blueprint.schema.json
functional_spec.json -> schemas/functional_spec.schema.json
layout.json -> schemas/layout.schema.json
branding.json -> schemas/branding.schema.json
content.json -> schemas/content.schema.json
page_spec.json -> schemas/page_spec.schema.json
art_direction.json -> schemas/art_direction.schema.json
qa_report.json -> schemas/qa_report.schema.json
```

Reglas:

- Si cambia la estructura de un artifact, actualizar su JSON Schema.
- Si un agente nuevo produce artifact, agregar schema y validacion en orchestrator.
- No hacer schemas demasiado permisivos: declarar required, tipos, enums y minimos razonables.
- Mantener `tests/test_schema_validation.py` actualizado.
- `workspace.schema.json` existe solo como preparacion futura.

---

## Business Profile y contacto

`business_profile.json` es la representacion estructurada del negocio del cliente.

Reglas:

- No inventar telefono, WhatsApp, email, redes, direccion, Google Maps ni website.
- Si el dato no aparece en el brief, queda vacio.
- Los agentes posteriores deben leer `business_profile.json` en vez de volver a inferir contacto desde texto libre.
- QA registra faltantes como warnings, no errores.

---

## Assets del cliente

Los recursos reales se colocan en:

```text
input/assets/
  logo.png
  favicon.ico
  hero.jpg
  gallery/
  team/
```

`AssetsAgent`:

- No usa IA.
- Lee `config/assets.json`.
- Detecta archivos por extension, carpeta y keywords.
- Copia archivos validos a `output/site/assets/`.
- Genera `assets.json`.

No depender de nombres exactos: preferir reglas configurables.

---

## Como crear un nuevo componente

Estructura esperada:

```text
components/{tipo}/{nombre}/
  component.html.j2
  component.css
  schema.json
  README.md
```

Convenciones del template:

- El elemento raiz debe ser una `<section>` cuando represente una seccion visible.
- Recibe `data`, `section_id` y opcionalmente `data_bg`.
- Usar `id="{{ section_id | default('fallback-id') }}"`.
- Acceder a listas con `data['items']`, no con `data.items`.
- No usar estilos inline salvo excepciones justificadas.
- No hardcodear colores ni fuentes; usar variables CSS.
- No inventar URLs; usar datos recibidos o anchors internos existentes.

Convenciones del CSS:

- Prefijar clases con el nombre del componente.
- Usar variables `var(--*)` para valores visuales compartidos.
- Mantener estilos especificos dentro del componente.
- CSS global compartido va en `styles/design-system/`, no en `styles/base.css`.

Registro:

- Agregar keywords en `config/page_spec_rules.json` → `section_component_map`.
- Agregar ID/label en `config/page_spec_rules.json` → `section_id_map` si aparece en navegacion.
- Agregar variante en `config/page_spec_rules.json` → `variant_map` solo si hay razon por industria.
- Los dicts Python en `page_spec_agent.py` son fallback; las reglas canonicas estan en el JSON.

---

## Como crear un nuevo theme

Estructura esperada:

```text
themes/{nombre}/
  variables.css
  theme.json
```

`variables.css` debe definir custom properties usadas por el Design System y componentes.

`theme.json` debe incluir:

```json
{
  "name": "nombre_theme",
  "display_name": "Nombre legible",
  "description": "Descripcion breve",
  "google_fonts": "FontName:wght@400;600;700",
  "recommended_for": ["industria1", "industria2"]
}
```

Registrar el theme en `config/page_spec_rules.json` → `theme_map` si debe seleccionarse automaticamente. Los dicts Python en `page_spec_agent.py` son fallback.

---

## Como modificar el Design System

El Design System vigente esta en `styles/design-system/`.

Usar estos archivos para reglas globales compartidas:

- `variables.css`
- `typography.css`
- `spacing.css`
- `buttons.css`
- `cards.css`
- `forms.css`
- `utilities.css`
- `animations.css`

No agregar nuevas reglas globales a `styles/base.css`; ese archivo es legado.

---

## Workspace Engine (Fase 3)

### Principio central

El Workspace es la unidad principal. Todo codigo nuevo debe operar sobre el `WorkspaceContext` activo, con fallback al comportamiento legacy si no hay workspace activo.

### Patron de fallback hibrido

Para cualquier ruta de archivo en un agente o modulo core:

```python
def _get_my_dir() -> Path:
    try:
        from core.workspace_context import get_active_workspace
        return get_active_workspace().some_path
    except Exception:
        return Path("output/legacy-path")
```

Nunca hardcodear `Path("output/artifacts")` o `Path("input/assets")` en codigo nuevo. Siempre usar este patron.

### Singleton de workspace activo

```python
from core.workspace_context import set_active_workspace, get_active_workspace, clear_active_workspace

# Activar (normalmente lo hace orchestrator.py)
set_active_workspace(ctx)

# Consultar (en agentes, file_manager, execution_engine)
ctx = get_active_workspace()  # lanza RuntimeError si no hay activo

# En tests: usar monkeypatch para aislar
monkeypatch.setattr(wsc_module, "_active", None)
```

### Como crear/abrir un workspace en tests

```python
import core.workspace_context as wsc_module
from core.workspace_context import WorkspaceContext, set_active_workspace

@pytest.fixture(autouse=True)
def _clear_workspace(monkeypatch):
    monkeypatch.setattr(wsc_module, "_active", None)
    yield
    monkeypatch.setattr(wsc_module, "_active", None)

def test_my_feature(tmp_path):
    ctx = WorkspaceContext(
        workspace_name="test",
        workspace_root=tmp_path / "workspaces" / "test",
    )
    ctx.ensure_dirs()
    set_active_workspace(ctx)
    # tu codigo aqui
```

### Como agregar un nuevo agente workspace-aware

Si el agente lee o escribe rutas, agregar fallback hibrido:

```python
# Leer input
try:
    from core.workspace_context import get_active_workspace
    input_path = get_active_workspace().assets_path
except Exception:
    input_path = Path("input/assets")

# Escribir output → usar save_artifact() / load_artifact() de file_manager
# (ya son workspace-aware automaticamente)
```

No modificar `core/orchestrator.py` solo para soportar workspace — ya esta preparado.

---

## Mock Registry (Fase 3.1)

### Como funciona el sistema de mocks por industria

`BriefTranslatorAgent` detecta la industria del brief antes de llamar al LLM:

```python
from core.mock_registry import detect_industry, load_industry_mock, set_mock_industry

set_mock_industry(detect_industry(brief))  # activa contexto
raw = call_llm(system_prompt, brief, load_industry_mock("project", MOCK))
```

Los agentes LLM posteriores cargan mocks especificos:

```python
from core.mock_registry import load_industry_mock

raw = call_llm(system_prompt, user_message, load_industry_mock("content", MOCK))
```

`load_industry_mock(artifact_name, fallback)` carga `mocks/{industry}/{artifact_name}.json` si hay industria activa y el archivo existe; retorna `fallback` de lo contrario.

### Reglas para archivos `mocks/{industry}/project.json`

Los archivos `project.json` de mock NO deben incluir el campo `contact`. El motivo: `BriefTranslatorAgent._merge_contact(existing, detected)` le da prioridad al valor de `existing` (el mock) sobre `detected` (extraccion deterministica del brief). Si el mock tiene un email, ese email sobreescribira cualquier email que el usuario ponga en el brief.

### Para agregar una nueva industria

1. Crear `mocks/{industry}/` con 5 archivos JSON: `project.json`, `functional_spec.json`, `layout.json`, `branding.json`, `content.json`.
2. Agregar keywords en `INDUSTRY_KEYWORDS` en `core/mock_registry.py`.
3. Agregar tests en `tests/test_mock_registry.py`.

### Para tests que usan mock_registry

Limpiar el singleton en teardown para evitar contaminacion entre tests:

```python
import core.mock_registry as registry_module

@pytest.fixture(autouse=True)
def reset_industry(monkeypatch):
    monkeypatch.setattr(registry_module, "_active_industry", None)
    yield
    monkeypatch.setattr(registry_module, "_active_industry", None)
```

---

## Template Validator (Fase 3.1)

`core/template_validator.py` detecta errores de template antes del render loop de `FrontendBuilderAgent`.

### Tipos de issue

- `missing_template` (bloqueante) — el archivo `component.html.j2` no existe.
- `syntax_error` (bloqueante) — el template tiene un error de sintaxis Jinja2.
- `schema_compat` (no bloqueante) — un campo requerido del `schema.json` no esta referenciado en el template.

`TemplateBuildError` (en `core/errors.py`) se lanza si hay issues bloqueantes.

### Uso en codigo nuevo

Validar templates antes de iterar secciones:

```python
from core.template_validator import validate_page_templates
from core.errors import TemplateBuildError

issues = validate_page_templates(page_spec)
blocking = [i for i in issues if i.is_blocking()]
if blocking:
    raise TemplateBuildError(blocking)
```

Para validar todos los templates del directorio:

```python
from core.template_validator import validate_all_templates
issues = validate_all_templates()
```

---

## DX Tools (`tools/`)

Las tres herramientas son de solo lectura. No modifican archivos.

- `python tools/verify_docs.py` — verifica coherencia entre docs y estado real. Exit 0 si todo ok, exit 1 en errores.
- `python tools/verify_workspace.py <nombre>` — verifica salud de un workspace. Exit 0 si sano, exit 1 en errores criticos.
- `python tools/find_legacy_paths.py [--strict]` — detecta rutas legacy hardcodeadas. En modo strict, exit 1 si hay hits.

Ejecutar `verify_docs.py` al inicio de cada sesion para detectar divergencias antes de implementar.

---

## Solution Architect Engine (Fase 4)

### Como funciona la resolucion de la estrategia de solucion

`SolutionArchitectAgent` es deterministico: no llama a ningun LLM. Lee `project.json`, `business_profile.json`, `assets.json` y `config/platform_capabilities.json`. Su output `solution_profile.json` es siempre generado y validado por JSON Schema.

```python
from agents.solution_architect_agent import SolutionArchitectAgent

result = SolutionArchitectAgent().run()
# result["solution_type"] — tipo de solucion inferido
# result["technical_recommendation"]["builder"] — mejor builder posible
# result["delivery_recommendation"]["builder"] — lo que AI Web Factory puede entregar hoy
# result["supported_now"] — False si el builder tecnico no esta disponible
# result["can_generate_preview"] — siempre True
```

### Como agregar un nuevo Builder

1. Agregar la entrada en `config/platform_capabilities.json`:
```json
{
  "builders": {
    "mi_builder": { "available": true, "support_level": "native" }
  }
}
```
2. Crear el agente builder (e.g. `agents/mi_builder_agent.py`).
3. Registrar en `core/agent_registry.py`.
4. Agregar el step en `config/pipeline_definition.yaml`.
5. No es necesario modificar `SolutionArchitectAgent`.

### Como extender la inferencia de solution_type

Para agregar deteccion de una nueva señal en `agents/solution_architect_agent.py`:
```python
_NUEVA_SEÑAL_SIGNALS = ["keyword1", "keyword2"]
# En _infer_solution_type:
if any(s in text for s in _NUEVA_SEÑAL_SIGNALS):
    return "nuevo_tipo"
```

Agregar `"nuevo_tipo"` al enum `solution_type` en:
- `core/schemas.py` — `SolutionProfileSchema.solution_type`
- `schemas/solution_profile.schema.json` — el array `enum`

### Para tests del SolutionArchitectAgent

El agente es completamente deterministico. Para inyectar capabilities personalizadas:

```python
import agents.solution_architect_agent as mod
monkeypatch.setattr(mod, "_CAPABILITIES_PATH", Path("test_caps.json"))
```

Para probar detection directo sin correr el pipeline completo:
```python
from agents.solution_architect_agent import SolutionArchitectAgent
agent = SolutionArchitectAgent()
platform, builder = agent._detect_requested_platform("quiero woocommerce")
assert builder == "woocommerce"
```

---

## Site Blueprint Engine

`SiteBlueprintAgent` es deterministico: no llama a ningun LLM. Lee `project.json`, `business_profile.json`, `assets.json`, `solution_profile.json` y `branding.json` si existe. Su output `site_blueprint.json` es el contrato conceptual de estructura del sitio.

Reglas:

- No generar HTML, CSS, componentes ni archivos multipagina desde este agente.
- No modificar `FrontendBuilderAgent` para interpretar multipagina en esta fase.
- `navigation.mode` puede ser `single_page` o `multi_page`, pero hoy solo describe organizacion futura.
- `pages` describe proposito, goal y prioridad; no describe componentes.
- `content_hierarchy`, `cta_strategy` y `content_distribution` alimentan futuras fases como Site Composition Engine y Art Director.

## Contract Enrichment (Fase 5.2)

Tres artifacts existentes se enriquecen con metadata semantica para que el futuro Art Director pueda razonar sin inventar informacion.

### `site_blueprint.json` — estimated_sections enriquecidos

`SiteBlueprintAgent` ahora produce objetos en lugar de strings en `estimated_sections`:

```python
# Antes (Phase 5.1)
"estimated_sections": ["hero", "planes", "contacto"]

# Ahora (Phase 5.2)
"estimated_sections": [
    {"id": "hero", "label": "Hero", "funnel_stage": "awareness", "visual_weight": "primary"},
    {"id": "planes", "label": "Planes", "funnel_stage": "desire", "visual_weight": "primary"},
    {"id": "contacto", "label": "Contacto", "funnel_stage": "action", "visual_weight": "primary"},
]
```

Los modulos `_FUNNEL_STAGE_MAP`, `_VISUAL_WEIGHT_MAP` y `_SECTION_LABELS` en `agents/site_blueprint_agent.py` son las tablas de lookup deterministicas. Sin LLM, sin invencion.

### `branding.json` — button_style canonico

`visual_identity.button_style` es la fuente de verdad. El campo top-level `button_style` se deriva siempre de ella:

```python
_vi_btn_map = {"rounded": "rounded", "pill": "pill", "sharp": "sharp", "outlined": "sharp"}
vi_btn = raw["visual_identity"].get("button_style", {}).get("value", "")
if vi_btn in _vi_btn_map:
    raw["button_style"] = _vi_btn_map[vi_btn]
```

El mapping `"outlined" → "sharp"` cubre el caso de industrias con botones outlined (lawyer, corporate).

### `assets.json` — metadata por filename

`AssetsAgent` infiere metadata de cada asset usando solo el nombre de archivo y la categoria:

```python
meta = agent._infer_asset_metadata("assets/hero-gym.jpg", "hero")
# {"source": "filename_inference", "subject": "people_action", "style": "photography",
#  "mood": "energetic", "confidence": 0.80}
```

Las tablas `_SUBJECT_KEYWORDS`, `_VECTOR_SUFFIXES` y `_MOOD_KEYWORDS` son el unico mecanismo. Sin CV, sin IA.

### QA cross-artifact consistency

`QAAgent._validate_cross_artifact_consistency()` emite warnings (no errors) cuando:
- `branding.button_style` diverge de `visual_identity.button_style`
- `solution_profile.page_strategy.mode` diverge de `site_blueprint.navigation.mode`

---

## Blueprint Integration (Fase 5.1)

`FunctionalAnalystAgent`, `UXStructureAgent` y `PageSpecAgent` consumen `site_blueprint.json` opcionalmente.

### Patron de integracion

```python
def _load_optional(self, name: str) -> dict:
    try:
        return load_artifact(name)
    except FileNotFoundError:
        return {}

def run(self):
    # ... cargar inputs primarios ...
    blueprint = self._load_optional("site_blueprint.json")
    # ... llamar LLM / construir datos ...
    if blueprint:
        raw["blueprint_context"] = self._build_blueprint_context(blueprint)
    # ... validar con Pydantic y guardar ...
```

Reglas:

- `_load_optional()` retorna `{}` cuando el artifact no existe. Un dict vacio es falsy → `if blueprint:` no ejecuta el enriquecimiento.
- `blueprint_context` se agrega al `raw` dict ANTES de la validacion Pydantic, no despues.
- `FunctionalSpecSchema` y `LayoutSchema` tienen `blueprint_context: Optional[dict] = None`.
- `PageSpecAgent` no usa Pydantic para `page_spec`; agrega `blueprint_context` directamente al dict.
- Los tres JSON Schemas (functional_spec, layout, page_spec) declaran `blueprint_context` como propiedad opcional fuera de `required`.
- La opcionalidad NO esta en el YAML (`requires`); esta solo en el codigo del agente para no romper el pre-check del pipeline.
- El campo `blueprint_context` es metadato de contexto; no cambia el HTML generado ni el comportamiento visible del sitio.

---

## Visual Identity Engine (Fase 3.2)

### Como funciona la resolucion de identidad visual

`BrandingAgent` siempre llama a `VisualIdentityResolver` y agrega el resultado a `branding.json` como `visual_identity`:

```python
from core.visual_identity_resolver import VisualIdentityResolver

vi = VisualIdentityResolver().resolve(
    desired_style=project.get("desired_style") or "",
    industry=project.get("industry") or "",
    brand_style=business_profile.get("branding", {}).get("style") or "",
)
raw["visual_identity"] = vi
```

El resultado tiene 15 propiedades, cada una con `value`, `source` y `confidence`. Jerarquia de fuentes:

1. `client_explicit` (1.0) — keywords en `desired_style` ("cuadrado", "estático", "oscuro", etc.)
2. `existing_brand` (0.9) — keywords en `business_profile.branding.style`
3. `industry_recommendation` (0.75) — de `config/visual_identity_rules.json`
4. `system_default` (0.5) — SYSTEM_DEFAULTS hardcodeado en el resolver

### Como extender las reglas de identidad visual

Para agregar una nueva industria a `config/visual_identity_rules.json`:

```json
{
  "nueva_industria": {
    "mood": "creative",
    "corner_radius": "rounded",
    ...
  }
}
```

Para agregar una nueva propiedad visual:
1. Agregar a `SYSTEM_DEFAULTS` en `core/visual_identity_resolver.py`.
2. Agregar a cada entrada en `config/visual_identity_rules.json`.
3. Agregar `nueva_propiedad: VisualIdentityProperty` en `VisualIdentitySchema` en `core/schemas.py`.
4. No es necesario modificar el JSON Schema de branding (acepta additionalProperties en el objeto visual_identity).

### Como usar Design Tokens en componentes

Los tokens `--vi-*` estan disponibles en el CSS generado. Para usarlos en un componente nuevo:

```css
/* En component.css */
.mi-card {
  border-radius: var(--vi-radius-card, 12px);  /* fallback si no hay token */
  box-shadow: var(--vi-shadow-card, 0 2px 8px rgba(0,0,0,0.1));
}

.mi-boton {
  border-radius: var(--vi-radius-button, 8px);
  transition: all var(--vi-transition-base, 250ms);
}
```

Los tokens disponibles actualmente son:
- `--vi-radius-card`, `--vi-radius-button`, `--vi-radius-input` (de `corner_radius`)
- `--vi-shadow-card`, `--vi-shadow-button` (de `shadow_style`)
- `--vi-section-padding`, `--vi-space-unit` (de `spacing`)
- `--vi-transition-fast`, `--vi-transition-base`, `--vi-animation-on` (de `animation_level`)

### Para tests del resolver

Usar inyeccion de reglas para aislar el test:

```python
from core.visual_identity_resolver import VisualIdentityResolver

resolver = VisualIdentityResolver(rules={
    "test_industry": {"mood": "calm", "corner_radius": "sharp"},
    "default": {"mood": "neutral", "corner_radius": "rounded"},
})
result = resolver.resolve("", "test_industry")
assert result["mood"]["value"] == "calm"
assert result["mood"]["source"] == "industry_recommendation"
```

---

## Errores comunes

| Error | Causa | Solucion |
|---|---|---|
| `data.items` en Jinja2 | Resuelve al metodo `.items()` del dict | Usar `data['items']` |
| Anchor inexistente | El componente no usa `section_id` o el ID no esta en `section_id_map` | Pasar y renderizar `section_id`; agregar al JSON de reglas |
| Theme no aplica | Theme no registrado o variables incompletas | Revisar `config/page_spec_rules.json → theme_map`, `theme.json`, `variables.css` |
| CSS global editado en lugar equivocado | Uso de `styles/base.css` legado | Editar `styles/design-system/` |
| Agente falla sin contexto | Excepcion no capturada | Ver `logs/run-*.log` y `pipeline_result.json["failure_reason"]` |
| Pipeline se detiene tras un agente | Artifact invalido segun JSON Schema | Ver `pipeline_result.json["failed_step"]` y el log |
| Pipeline falla en FrontendBuilder con ComponentValidationError | Campo requerido ausente o tipo incorrecto en datos del componente | Verificar que `build_component_data()` produce el campo requerido segun `schema.json` |
| FrontendBuilder imprime "WARNING: No schema.json" | El componente no tiene `schema.json` | Crear `schema.json` para el componente o ignorar el warning si es intencional |
| Contacto falso en modo mock | Mock historico con datos inventados | Limpiar usando `business_profile.json` |
| Asset roto en HTML | Archivo no copiado a `output/site/assets/` | Usar `AssetsAgent` y fallback placeholder |
| Mock ignora email del brief | `project.json` mock tiene campo `contact.email` | Eliminar campo `contact` del archivo `mocks/{industry}/project.json` |
| `TemplateBuildError` en FrontendBuilder | Template faltante o con error de sintaxis | Crear/corregir `component.html.j2` en el componente indicado |
| Tests de industria contaminan otros tests | `_active_industry` singleton no limpiado | Agregar `monkeypatch.setattr(registry_module, "_active_industry", None)` en autouse fixture |

---

## Cierre obligatorio de sesion

Antes de terminar una sesion con cambios:

1. Ejecutar `python main.py` si el cambio puede afectar pipeline o salida.
2. Ejecutar `pytest` o `python run_tests.py` si el cambio puede afectar agentes, artefactos, Builder, QA o documentacion.
3. Actualizar `CONTEXT.md`.
4. Agregar entrada en `docs/SESSION_LOG.md`.
5. Actualizar `docs/TODO.md`.
6. Actualizar `docs/ROADMAP.md` si cambia alcance/version.
7. Actualizar `docs/DECISIONS.md` si hubo decision de arquitectura.

---

## Tests automatizados

Comandos:

```bash
pytest
python run_tests.py
```

En Windows con el entorno local:

```powershell
$env:USE_MOCK_LLM='true'; .\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe run_tests.py
```

Reglas:

- Los tests deben correr en modo mock.
- No deben llamar a OpenAI.
- No deben requerir internet.
- No deben depender de archivos reales del usuario.
- Usar workspaces temporales controlados, actualmente `output/test-workspaces/` (via fixture `workspace_factory`).
- Los tests de workspace deben limpiar el singleton `_active` en autouse fixture para evitar contaminacion entre tests.


