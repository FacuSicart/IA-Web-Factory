# Decisiones de Arquitectura

## 2026-06-30 - ArtDirectorAgent es evaluador de solo lectura antes del build

**Decision:** `ArtDirectorAgent` produce `art_direction.json` pero NO modifica ningun artifact existente (`page_spec.json`, `branding.json`, `site_blueprint.json`, etc.). Es un observador critico, no un corrector.

**Motivo:** Separar la responsabilidad de evaluacion de la de construccion. Si el Art Director modificara artifacts, romperia la cadena de confianza y la trazabilidad del pipeline. El feedback en `art_direction.json` queda disponible para iteraciones futuras.

**Consecuencia:**
- `art_direction.json` es generado siempre, incluso cuando el score es bajo.
- `QAAgent` valida que `art_direction.json` exista y sea schema-valid.
- El valor de `approval_status` (approved/needs_revision/rejected) no detiene el pipeline.
- Posibles sistemas futuros (Feedback Engine, Recommendation Resolver) pueden leer `art_direction.json` para iterar.

---

## 2026-06-30 - Scoring deterministico sin penalidad per-issue sobre el total

**Decision:** El score general del Art Director es el promedio simple de 7 dimensiones, cada una comenzando en 100 y reducida por las penalidades de los issues que le corresponden. No hay penalidad adicional sobre el promedio.

**Motivo:** Un sistema mas complejo (penalidades acumulativas, pesos por dimension) seria dificil de testear y razonar deterministicamente. El promedio de dimensiones garantiza que cada area contribuye equitativamente al score final.

**Consecuencia:**
- `_calculate_dim_scores(issues)` aplica penalidades por area.
- `_calculate_overall_score(dim_scores)` es `round(sum(dims) / len(dims))`.
- Los umbrales son: >= 90 sin high/critical = approved; >= 70 sin critical = needs_revision; < 70 o con critical = rejected.

---

## 2026-06-30 - visual_identity.button_style es la fuente canónica para button_style

**Decision:** El campo `button_style` top-level en `branding.json` se deriva siempre de `visual_identity.button_style.value` al finalizar `BrandingAgent.run()`. Valores de `visual_identity` sin equivalente directo en el enum (`"outlined"`) se mapean al valor más cercano (`"sharp"`).

**Motivo:** `branding.json` tenía dos representaciones del mismo dato: el campo `button_style` (enum `["rounded", "pill", "sharp"]`) y `visual_identity.button_style.value` (valores extendidos del resolver). Podían divergir silenciosamente (bug confirmado en 4 de 6 mocks: fitness, restaurant, startup, y valores semánticos en lawyer/corporate).

**Consecuencia:**
- `BrandingAgent` garantiza que `button_style == _vi_btn_map[visual_identity.button_style.value]` siempre.
- El mapeo `_vi_btn_map = {"rounded": "rounded", "pill": "pill", "sharp": "sharp", "outlined": "sharp"}` vive en `agents/branding_agent.py`.
- `QAAgent._validate_cross_artifact_consistency()` avisa (warning) si un artifact externo tiene divergencia.
- Los 6 mocks de branding se actualizaron para ser consistentes.
- `FrontendBuilderAgent` no necesita cambios: siempre leyó `button_style` top-level.

---

## 2026-06-30 - estimated_sections como objetos enriquecidos en site_blueprint.json

**Decision:** `site_blueprint.pages[*].estimated_sections` cambia de `list[str]` a `list[dict]` con campos `id`, `label`, `funnel_stage` y `visual_weight`. La inferencia es deterministica via tablas de lookup.

**Motivo:** El futur Art Director necesita razonar sobre la estructura del sitio sin inventar información. Con strings puros no podía inferir qué secciones van primero (visual_weight), qué etapa del funnel cubren (funnel_stage), ni cuál es el label legible para el usuario.

**Consecuencia:**
- `SiteBlueprintSchema.estimated_sections: list[EstimatedSectionSchema]` en `core/schemas.py`.
- `schemas/site_blueprint.schema.json` actualizado con `$defs/estimated_section`.
- Tablas `_FUNNEL_STAGE_MAP`, `_VISUAL_WEIGHT_MAP`, `_SECTION_LABELS` en `agents/site_blueprint_agent.py`.
- Todos los consumidores de `estimated_sections` que esperaban strings deben actualizar su lógica.
- `test_blueprint_integration.py` actualizado para usar el nuevo formato en el factory `_site_blueprint()`.

---

## 2026-06-30 - site_blueprint.json pasa a ser contexto estructural para agentes downstream

**Decision:** `FunctionalAnalystAgent`, `UXStructureAgent` y `PageSpecAgent` consumen `site_blueprint.json` opcionalmente y agregan un campo `blueprint_context` a sus artifacts de salida. La estructura logica del sitio queda desacoplada de su implementacion tecnica.

**Motivo:** `site_blueprint.json` modelaba la estructura logica del sitio, pero ningun agente lo usaba. Los agentes de especificacion funcional, UX y composicion de pagina toman decisiones que se benefician de saber el site_type, navigation_mode, paginas y jerarquia de contenido definidos en el blueprint.

**Consecuencia:**
- El patron de integracion es `_load_optional()` (retorna `{}` en FileNotFoundError) + `if blueprint: raw["blueprint_context"] = ...` ANTES de la validacion Pydantic.
- `blueprint_context: Optional[dict] = None` en `FunctionalSpecSchema` y `LayoutSchema`; campo opcional en los tres schemas JSON.
- Si `site_blueprint.json` no existe, los tres agentes funcionan exactamente igual que antes (backward compatible).
- `blueprint_context` es metadato de contexto; no cambia el comportamiento visible del sitio generado ni el builder.
- YAML `pipeline_definition.yaml` no requiere modificacion: la opcionalidad se maneja en el codigo del agente, no en `requires`.

---

## 2026-06-30 - Site Blueprint como contrato logico del sitio

**Decision:** `site_blueprint.json` representa la estructura logica del sitio y constituye el contrato entre la estrategia de negocio y la implementacion tecnica. No depende del Builder ni de la tecnologia utilizada.

**Motivo:** `solution_profile.json` responde que solucion necesita el cliente, pero las siguientes fases necesitan una capa separada que responda como debe organizarse el sitio antes de seleccionar componentes, generar HTML o implementar multiples paginas.

**Consecuencia:** `SiteBlueprintAgent` puede modelar single-page y multi-page de forma conceptual sin cambiar `FrontendBuilderAgent`. Futuros motores como Site Composition Engine y Art Director deben consumir este contrato antes de tomar decisiones de implementacion.

## 2026-06-30 - Solution Architect usa assets como senales, no como fuente visual

**Decision:** `SolutionArchitectAgent` consume `assets.json` para enriquecer `solution_profile.json` usando solo metadata y estructura de paths. Puede inferir existencia de catalogo/productos, galeria, team/staff, marca existente y volumen aproximado de assets. No analiza imagenes ni inventa informacion.

**Motivo:** La estrategia de solucion debe usar toda la informacion estructurada disponible antes de pasar a composicion, pero sin introducir vision artificial ni acoplarse a detalles del Builder.

**Consecuencia:** `assets/products/` puede activar capacidad de productos y futuros builders ecommerce; `gallery/` y `team/` se registran como senales para secciones futuras; logo/favicon/manual/paleta registran marca existente. `requested_solution_type` y `requested_builder` quedan separados para evitar mezclar necesidades del cliente con tecnologia de entrega.
## 2026-06-29

### DecisiÃ³n 1: Los agentes no se comunican directamente

**DecisiÃ³n:**
NingÃºn agente llama a otro agente directamente. Toda comunicaciÃ³n ocurre a travÃ©s de artefactos JSON en `output/artifacts/`.

**Motivo:**
Reducir el acoplamiento entre agentes. Si un agente falla, el pipeline puede retomarse desde el Ãºltimo artefacto exitoso. AdemÃ¡s, facilita depurar cada etapa de forma aislada.

**Consecuencia:**
Cada agente es responsable de leer sus propios inputs del disco. El orchestrator ejecuta los agentes en secuencia. Los artefactos JSON son la Ãºnica fuente de verdad entre etapas.

---

### DecisiÃ³n 2: Modo mock para desarrollo sin API

**DecisiÃ³n:**
Cada agente con IA tiene un diccionario `MOCK` hardcodeado con una respuesta de ejemplo. La variable de entorno `USE_MOCK_LLM=true` activa el modo mock en `llm_client.py`.

**Motivo:**
Permitir desarrollo, testing y demos sin consumir crÃ©ditos de OpenAI. El MVP debe poder ejecutarse completamente sin API key.

**Consecuencia:**
Los mocks deben mantenerse actualizados si los schemas cambian. Para el caso de uso de gimnasio, el mock devuelve datos realistas que generan un sitio funcional.

---

### DecisiÃ³n 3: Pydantic v2 para validaciÃ³n de artefactos

**DecisiÃ³n:**
Todos los artefactos JSON se validan con modelos Pydantic v2 antes de ser guardados en disco.

**Motivo:**
Garantizar type safety entre agentes. Si un agente LLM devuelve un campo invÃ¡lido, el error se detecta inmediatamente con un mensaje claro.

**Consecuencia:**
Los schemas en `core/schemas.py` son el contrato entre agentes. Cualquier cambio en la estructura de un artefacto debe reflejarse en el schema correspondiente.

---

### DecisiÃ³n 4: Jinja2 para generaciÃ³n de HTML

**DecisiÃ³n:**
El `FrontendBuilderAgent` no usa IA. En su lugar, usa Jinja2 para renderizar templates `.j2` con los datos de los artefactos JSON.

**Motivo:**
La generaciÃ³n de HTML/CSS con IA produce resultados inconsistentes. Jinja2 garantiza estructura HTML vÃ¡lida y comportamiento predecible.

**Consecuencia:**
El diseÃ±o visual depende de la calidad de los componentes. Mejorar el diseÃ±o significa mejorar los componentes, no los prompts.

---

### DecisiÃ³n 5: CSS custom properties para inyecciÃ³n de branding

**DecisiÃ³n:**
Los temas definen variables CSS (custom properties) en `:root`. Todo el CSS de componentes y base referencia esas variables.

**Motivo:**
Permite cambiar completamente la paleta de colores modificando Ãºnicamente el archivo de tema, sin tocar el CSS de ningÃºn componente.

**Consecuencia:**
Los componentes son agnÃ³sticos al tema. El mismo componente se ve diferente con `fitness_dark` vs `minimal_light` sin cambiar su CSS.

---

### DecisiÃ³n 6: Component Library â€” la IA no escribe CSS ni HTML

**DecisiÃ³n:**
La IA (vÃ­a agentes con LLM) solo selecciona quÃ© componentes usar y con quÃ© contenido. Todo el HTML y CSS sale de componentes prearmados en `components/`. El `PageSpecAgent` actÃºa como intermediario: mapea `content.json` al formato de datos de cada componente.

**Motivo:**
La versiÃ³n anterior generaba HTML/CSS libre a travÃ©s de templates Jinja2 monolÃ­ticos que la IA no podÃ­a mejorar iterativamente. La calidad visual era inconsistente y difÃ­cil de mantener. Los componentes prearmados garantizan calidad visual predecible y permiten mejorar el diseÃ±o componente por componente sin tocar los agentes de IA.

**Consecuencia:**
- El diseÃ±o es determinÃ­stico: el mismo `page_spec.json` produce siempre el mismo HTML/CSS
- Agregar un nuevo tipo de componente (ej: `gallery_grid`) requiere crear los 4 archivos del componente y registrar el keyword en `PageSpecAgent`
- La IA no puede "inventar" diseÃ±os: solo puede elegir entre los componentes disponibles

---

### DecisiÃ³n 8: NavegaciÃ³n anchor-based para sitios one_page

**DecisiÃ³n:**
Los sitios de tipo `one_page` usan exclusivamente anchors internos (`#id`) para navegaciÃ³n. NingÃºn link puede apuntar a archivos `.html` externos o rutas inexistentes.

**Motivo:**
Los links a pÃ¡ginas inexistentes rompen la experiencia del usuario y generan errores 404 en sitios estÃ¡ticos.

**Consecuencia:**
- `PageSpecAgent` asigna IDs canÃ³nicos a cada secciÃ³n mediante `SECTION_ID_MAP` (hero, beneficios, planes, horarios, profesores, testimonios, ubicacion, contacto).
- Cada secciÃ³n en `page_spec.json` incluye `id` y `label`.
- El navbar se genera a partir de `navigation_items` (derivado de las secciones presentes), no de links inventados.
- `section_id` se pasa como variable de contexto al render de cada componente Jinja2.
- `QAAgent` valida que todos los anchors `#id` del HTML correspondan a secciones existentes.
- Los CTAs de hero apuntan a `#contacto`; los de pricing apuntan a `#contacto`; los de WhatsApp usan `https://wa.me/<numero>`.

---

### DecisiÃ³n 7: `data.items` â†’ `data['items']` en templates Jinja2

**DecisiÃ³n:**
En templates de componentes con campo `items`, usar `data['items']` en lugar de `data.items`.

**Motivo:**
En Jinja2, `data.items` en un dict Python resuelve primero a `getattr(data, 'items')`, que devuelve el mÃ©todo `.items()` del dict, no el valor de la key `'items'`. Esto causa un error de iteraciÃ³n.

**Consecuencia:**
Todos los templates de componentes que accedan a un campo llamado `items` deben usar la sintaxis de corchetes `data['items']`.

---

## 2026-06-29 - Design System modular como cascada CSS vigente

**Decision:** El CSS final del sitio generado se compone con la cascada `themes/{theme}/variables.css` -> `styles/design-system/*.css` -> `components/{type}/{variant}/component.css`.

**Motivo:** El codigo real de `FrontendBuilderAgent` ya cargo un Design System modular y dejo de usar `styles/base.css` como centro del sistema visual. La documentacion debe reflejar la fuente de verdad actual para evitar que futuras sesiones editen el archivo equivocado.

**Consecuencia:** `styles/base.css` queda marcado como legado mientras no sea referenciado por codigo. Nuevas reglas visuales compartidas deben agregarse en `styles/design-system/` y los estilos especificos deben permanecer en cada componente.

---

## 2026-06-29 - Business Profile como artefacto de negocio

**Decision:** Agregar `output/artifacts/business_profile.json` producido por `BusinessProfileAgent` inmediatamente despues de `BriefTranslatorAgent`.

**Motivo:** El sistema necesita una representacion estable del negocio del cliente que centralice identidad, contacto y disponibilidad real de recursos sin acoplar agentes entre si.

**Consecuencia:** Los agentes posteriores pueden leer `business_profile.json` como contrato. No deben volver a inferir datos de contacto desde texto libre salvo que su responsabilidad lo requiera explicitamente.

---

## 2026-06-29 - Assets reales detectados sin IA

**Decision:** Agregar `AssetsAgent` para inspeccionar `input/assets/`, clasificar recursos mediante reglas/configuracion y generar `output/artifacts/assets.json`.

**Motivo:** La deteccion de archivos, logos, favicons e imagenes es deterministica y no requiere LLM. Usar reglas evita costo, variabilidad y errores por alucinacion.

**Consecuencia:** `config/assets.json` gobierna extensiones, tamanos, carpetas y keywords. Los recursos usados por el sitio se copian a `output/site/assets/` para evitar rutas rotas.

---

## 2026-06-29 - No inventar datos de contacto

**Decision:** Telefono, WhatsApp, email, redes, direccion, Google Maps y website solo se usan si aparecen explicitamente en el brief o en artefactos derivados. Si faltan, quedan vacios/null y QA emite warnings.

**Motivo:** En proyectos reales, inventar contacto produce entregables incorrectos y puede exponer datos falsos al cliente.

**Consecuencia:** `CopyAgent` limpia datos mock de contacto cuando `business_profile.json` no trae valores reales. QA no falla por datos faltantes, pero registra warnings para completar antes de entrega.

---

## 2026-06-29 - Test suite obligatoria en modo mock

**Decision:** La suite automatizada se ejecuta con `pytest` o `python run_tests.py`, fuerza `USE_MOCK_LLM=true` y usa workspaces temporales controlados en `output/test-workspaces/`.

**Motivo:** Los tests deben ser deterministas, no llamar a OpenAI, no depender de internet y no modificar archivos productivos del usuario.

**Consecuencia:** Cualquier cambio estructural futuro debe mantener la suite en verde o actualizar tests y documentacion en la misma sesion. Los tests validan contratos de agentes, artefactos, Builder, QA, Design System y documentacion.

---

## 2026-06-29 - Pipeline Engine desacopla la definicion del pipeline del codigo

**Decision:** La definicion del pipeline (que agentes corren, en que orden, con que dependencias de artifacts) pasa a `config/pipeline_definition.yaml`. El orchestrator deja de conocer el pipeline. Solo carga la config, carga el YAML y llama al Execution Engine.

**Motivo:** Con el pipeline definido en codigo era imposible cambiar el orden, desactivar un step o probar configuraciones alternativas sin modificar Python. El YAML permite hacer todo eso sin tocar el codigo. Ademas prepara la arquitectura para un futuro Plugin System donde agentes externos puedan registrarse sin modificar el core.

**Consecuencia:**
- `core/orchestrator.py` es un punto de entrada de ~30 lineas.
- `core/execution_engine.py` contiene toda la logica de ejecucion de steps (fue extraida del orchestrator).
- `core/agent_registry.py` registra los 12 agentes built-in; el engine nunca importa agentes directamente.
- `core/pipeline_loader.py` valida el YAML: IDs unicos, depends_on validos, sin ciclos.
- Para agregar un nuevo agente: registrarlo en `agent_registry.py` y declararlo en `pipeline_definition.yaml`.
- Para tests: usar `monkeypatch.setitem(agent_registry._REGISTRY, "AgentName", MockClass)` o el fixture `patch_agent`.
- El pipeline_result.json incluye ahora `pipeline_name` y `pipeline_version` del YAML.

---

## 2026-06-29 - El nucleo visual se configura mediante reglas externas; el Builder aplica branding del cliente como override

**Decision:** Los mapas de seleccion visual (`THEME_MAP`, `VARIANT_MAP`, `SECTION_ID_MAP`, `SECTION_COMPONENT_MAP`, hero_stats) se externalizan a `config/page_spec_rules.json`. `FrontendBuilderAgent` aplica los colores y tipografias de `branding.json` como un bloque CSS override sobre el theme. El Builder valida los datos de cada componente contra `schema.json` antes del render.

**Motivo:**
1. **Reglas externalizadas**: cambiar el mapeo industryâ†’theme o componentâ†’variant sin tocar codigo es critico para iterar rapidamente sobre el sistema visual.
2. **Branding override**: el `BrandingAgent` ya calculo la prioridad correcta (client > logo > preferences > theme). El Builder solo necesita aplicar lo que `branding.json` dice, sin duplicar logica de prioridad.
3. **Validacion previa**: capturar datos invalidos antes del render Jinja2 produce errores con context claro (componente + campo) en lugar de errores de template crÃ­pticos.

**Consecuencia:**
- Las funciones `select_theme`, `select_variant`, `select_component` aceptan parametro opcional `rules`; sin el, usan dicts Python (backward compat para `BrandingAgent`).
- Para cambiar rules visuales: editar `config/page_spec_rules.json` sin tocar Python.
- Para agregar industria nueva: agregar entradas en `theme_map`, `variant_map`, etc.
- `ComponentValidationError` en `core/errors.py` tiene `component`, `field` y `reason`.
- Componentes sin `schema.json` generan WARNING, no error (32 de 43 no tienen schema aun).
- La cascada CSS final es: `theme/variables.css` â†’ `BRANDING OVERRIDE (:root)` â†’ `design-system/*.css` â†’ `component.css`.

---

## 2026-06-29 - Orchestrator genera resultado formal y logs en toda ejecucion

**Decision:** El Orchestrator debe generar siempre un resultado formal de ejecucion (`output/artifacts/pipeline_result.json`) y logs estructurados (`logs/run-YYYYMMDD-HHMMSS.log`), incluso cuando el pipeline falla.

**Motivo:** Sin un resultado formal, un pipeline que falla en el paso 4 no deja evidencia de que el paso 1 fue exitoso ni de que el paso 4 fallo por una razon especifica. El debugging requiere tiempo buscando prints dispersos. Los logs estructurados con `logging` permiten separar informacion operativa de salida de producto.

**Consecuencia:**
- `core/errors.py` centraliza todas las excepciones tipadas del pipeline.
- `run_pipeline()` devuelve el `pipeline_result` dict en exito y lanza `PipelineError` en fallo.
- Cualquier excepcion no manejada dentro de `_run_step()` se convierte en `PipelineError` con step_id, agent y razon.
- Los tests que esperaban `ArtifactValidationError` directamente desde `run_pipeline()` deben actualizarse para capturar `PipelineError`.
- `_build_steps()` resuelve las clases de agentes en runtime (no en import time) para que el monkeypatching de tests funcione correctamente.

---

## 2026-06-29 - Artifacts como contratos formales

**Decision:** Los artifacts son contratos formales entre agentes y siempre deben validarse antes de continuar el pipeline.

**Motivo:** Un agente no debe consumir datos invalidos de una etapa anterior. Fallar temprano con productor, artifact, campo y motivo evita errores tardios dificiles de diagnosticar en Builder, QA o agentes posteriores.

**Consecuencia:** Cada artifact obligatorio tiene un JSON Schema en `schemas/`. `core/schema_validator.py` centraliza la validacion. `core/orchestrator.py` valida cada artifact despues de su agente productor y detiene el pipeline si el contrato falla. Cualquier cambio futuro de estructura debe actualizar schema, productor, consumidores, tests y documentacion en la misma sesion.

---

## 2026-06-30 - La calidad del proyecto se valida automaticamente mediante herramientas DX

**Decision:** La salud del proyecto se mide automaticamente con tres herramientas de Developer Experience: `tools/verify_docs.py` (coherencia entre documentacion y estado real), `tools/verify_workspace.py` (integridad estructural de un workspace) y `tools/find_legacy_paths.py` (deteccion de rutas hardcodeadas a migrar). Estas herramientas tienen exit code != 0 en errores para integrarse en CI/CD.

**Motivo:**
1. La documentacion tiene tendencia a quedar desactualizada respecto al codigo. Una herramienta automatizada detecta divergencias (conteos, versiones) antes de que contaminen nuevas sesiones de desarrollo.
2. Los workspaces pueden quedar en estado parcialmente corrupto si una ejecucion falla o si se crean manualmente. Un health check formal permite diagnosticar sin modificar nada.
3. El patron de fallback hibrido (workspace vs legacy) no es permanente. Es necesario poder detectar referencias legacy en el codigo para planificar su eliminacion.

**Consecuencia:**
- Las herramientas en `tools/` son de solo lectura: no modifican ningun archivo.
- `verify_docs.py` usa conteos reales del filesystem, no de documentacion, como fuente de verdad.
- `verify_workspace.py` acepta nombre de workspace como argumento y localiza el directorio en `workspaces/`.
- `find_legacy_paths.py` tiene ALLOWLIST_PATTERNS para excluir los archivos de fallback legitimos (`file_manager.py`, `execution_engine.py`, `workspace_manager.py`, `workspace_context.py`) y SKIP_FILES para no contaminarse a si mismo.
- Los tests en `tests/test_verify_*.py` y `tests/test_find_legacy_paths.py` cubren las funciones clave y los escenarios de error/exito.

---

## 2026-06-30 - Mocks por industria en archivos JSON externos; el singleton de industria activa el contexto

**Decision:** Los datos de mock para los 5 agentes LLM pasan de dicts Python hardcodeados en el agente a archivos JSON en `mocks/{industry}/{artifact}.json`. `BriefTranslatorAgent` detecta la industria del brief con `detect_industry()` y activa el contexto via `set_mock_industry()`. Cada agente llama a `load_industry_mock(artifact_name, fallback)` que carga el archivo o retorna el dict MOCK original como fallback.

**Motivo:**
1. Con mocks hardcodeados siempre producia un "Gimnasio de Caballito" independientemente del brief. Esto ocultaba errores de schema y hacia imposible probar industrias distintas en modo mock.
2. Los archivos JSON son mas faciles de editar, inspeccionar y versionar que dicts Python en el codigo de agentes.
3. El patron de fallback garantiza que si no existe `mocks/lawyer/project.json`, el agente retorna el dict MOCK original â€” backward compatible.

**Consecuencia:**
- Los mocks `project.json` NO deben incluir campo `contact` porque `BriefTranslatorAgent._merge_contact` le da prioridad al mock sobre la extraccion deterministica del brief.
- `set_mock_industry(None)` desactiva el contexto y restablece el comportamiento original.
- En tests: `monkeypatch.setattr(registry_module, "_active_industry", None)` en teardown para evitar contaminacion entre tests.
- `available_industries()` y `available_mock_artifacts(industry)` permiten introspection en tools y tests.
- Para agregar una nueva industria: crear `mocks/{industry}/` con los 5 archivos JSON y agregar keywords a `INDUSTRY_KEYWORDS` en `core/mock_registry.py`.

---

## 2026-06-29 - El Workspace es la unidad principal; patron de fallback hibrido garantiza backward compat

**Decision:** Toda ejecucion del pipeline deberia operar sobre un Workspace (`workspaces/{name}/`). El Workspace encapsula brief, assets, artifacts, output, executions y metadata. El patron de fallback hibrido garantiza que el codigo legacy (tests existentes, `run_pipeline()` sin argumentos) siga funcionando sin modificacion.

**Motivo:**
1. Los proyectos de clientes no deben mezclarse en carpetas globales `input/` y `output/`. Cada cliente necesita su propio espacio aislado.
2. Agregar trazabilidad por ejecucion (`run-XXXX`) es imposible sin una carpeta raiz por proyecto.
3. El cambio a workspaces no debe romper los 85 tests existentes ni el modo de uso actual; de lo contrario introduce friction en el desarrollo.

**Consecuencia:**
- `core/workspace_context.py` contiene el `WorkspaceContext` dataclass y el singleton `_active`.
- `core/workspace_manager.py` contiene el `WorkspaceManager` con CRUD y operaciones sobre workspaces.
- Todas las funciones que antes usaban `Path("output/artifacts")` o `Path("output/site")` ahora llaman a `_get_artifacts_dir()` o `_get_site_dir()` que comprueban `get_active_workspace()` y hacen fallback si no hay workspace activo.
- Los tests existentes no setean workspace â†’ usan legacy paths â†’ pasan sin modificacion.
- Los tests nuevos setean workspace via `monkeypatch.setattr(wsc_module, "_active", ctx)` y lo limpian en teardown.
- `python main.py --workspace NAME` es el modo de uso canonico. `python main.py` sin `--workspace` usa workspace "default" por defecto (CLI); `run_pipeline()` sin argumento es solo para tests/legacy.
- La migracion desde `input/` es automatica en el primer run: si `workspace/brief.md` no existe y `input/brief.md` existe, se copia.
- Cada ejecucion genera `executions/run-XXXX/` con snapshot de artifacts + output + `execution.json`.
- `workspace.json` se actualiza con `last_execution` y `executions_count` tras cada run.

---

## 2026-06-30 - La identidad visual es un contrato independiente del Theme

**Decision:** El bloque `visual_identity` en `branding.json` es el contrato de identidad visual del sitio. Los Themes implementan una identidad visual, pero nunca la definen. La fuente de verdad de la apariencia estructural (corner_radius, shadow_style, spacing, animation_level, etc.) es `branding.json`, no el Theme. Los Themes son una implementacion tecnica base que puede ser sobreescrita por los Design Tokens derivados de `visual_identity`.

**Motivo:**
1. Los Themes son de proposito general; no pueden capturar las preferencias especificas de cada cliente o industria.
2. La identidad visual debe ser un artefacto de datos (JSON) que pueda ser inspeccionado, versionado y probado, no un estado implicito del CSS.
3. La jerarquia de prioridad (client_explicit > existing_brand > industry_recommendation > system_default) permite que el sistema sea progresivamente mas informado segun la informacion disponible, sin bloquear el pipeline cuando faltan datos.

**Consecuencia:**
- `core/visual_identity_resolver.py` resuelve las 15 propiedades de identidad visual con source y confidence tracking.
- `config/visual_identity_rules.json` define las recomendaciones por industria (no en codigo Python).
- `BrandingAgent` siempre llama al resolver; el bloque `visual_identity` en `branding.json` es siempre generado.
- `FrontendBuilderAgent` genera Design Tokens CSS (`--vi-radius-*`, `--vi-shadow-*`, `--vi-section-padding`, `--vi-transition-*`) desde `visual_identity`.
- Los Design Tokens se inyectan DESPUES del BRANDING OVERRIDE, de modo que sobreescriben el Theme sin interferir con los colores del cliente.
- Componentes futuros deben referenciar `var(--vi-radius-button)` en lugar de valores hardcodeados para materializar la identidad visual.
- Para agregar una propiedad visual nueva: agregarla a `SYSTEM_DEFAULTS` en el resolver, a `visual_identity_rules.json`, a `VisualIdentitySchema` en `schemas.py` y a `branding.schema.json`.

---

## 2026-06-30 - La estrategia de la solucion se desacopla de la implementacion tecnica

**Decision:** `SolutionArchitectAgent` define que solucion necesita el cliente (solution_type, page_strategy, required_capabilities) de forma independiente de como se va a implementar (builder, plataforma). Los Builders implementan soluciones; el Solution Architect las define. Esta separacion permite agregar nuevos Builders sin modificar el nucleo de AI Web Factory.

**Motivo:**
1. Sin este desacoplamiento, agregar un Builder de WordPress obligaria a modificar cada agente que toma decisiones de estructura del sitio.
2. El cliente puede pedir explicitamente una plataforma ("quiero WooCommerce") y el sistema debe poder registrar ese pedido, analizarlo contra sus capacidades actuales, y continuar sin bloquear el pipeline.
3. La recomendacion tecnica ideal (woocommerce, nextjs, etc.) debe existir como dato aunque AI Web Factory no pueda implementarla todavia â€” esto permite planificar la evolucion del sistema.

**Consecuencia:**
- `config/platform_capabilities.json` es la fuente de verdad de que Builders estan disponibles. Nunca hardcodear availability en codigo Python.
- `supported_now=false` + `can_generate_preview=true` significa: el cliente quiso X, AI Web Factory no puede hacer X hoy, pero entrega un HTML preview que puede reemplazarse cuando el Builder este disponible.
- El pipeline nunca se bloquea porque un Builder no exista. `delivery_recommendation.builder` siempre tiene un valor valido y ejecutable.
- Para agregar un nuevo Builder: 1) agregarlo a `platform_capabilities.json` con `available: true`, 2) registrar el agente Builder en `agent_registry.py`, 3) agregar el step en `pipeline_definition.yaml`. No requiere modificar `SolutionArchitectAgent`.
- `decision_source=hybrid` ocurre cuando el cliente pide un builder especifico pero la recomendacion tecnica lleva al mismo resultado por razones distintas.
- `future_builders` en el artifact es informacion para el Art Director y el Feedback Loop sobre que capacidades se necesitaran.


