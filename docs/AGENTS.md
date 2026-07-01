# Agentes - AI Web Factory MVP

## Principio comun

Los agentes no se llaman entre si. Cada agente lee artefactos desde disco, procesa su responsabilidad y escribe su propio output.

Los agentes con IA interpretan brief, alcance, estructura, branding y copy. Las etapas de seleccion visual, build y QA son deterministicas.

Desde Fase 2.7, cada artifact es un contrato formal. El artifact producido por un agente se valida contra su JSON Schema antes de que el siguiente agente pueda ejecutarse.

---

## Contratos por agente

Version compatible actual: v1.7.1 (v1.7.x).

| Agente | Consume | Produce | Schema |
|---|---|---|---|
| `BriefTranslatorAgent` | `input/brief.md` o `input/brief.txt` | `project.json` | `schemas/project.schema.json` |
| `BusinessProfileAgent` | `project.json`, brief, `input/assets/` | `business_profile.json` | `schemas/business_profile.schema.json` |
| `AssetsAgent` | `input/assets/`, `config/assets.json` | `assets.json` | `schemas/assets.schema.json` |
| `SolutionArchitectAgent` | `project.json`, `business_profile.json`, `assets.json`, `config/platform_capabilities.json` | `solution_profile.json` | `schemas/solution_profile.schema.json` |
| `SiteBlueprintAgent` | `project.json`, `business_profile.json`, `assets.json`, `solution_profile.json`, `branding.json` opcional | `site_blueprint.json` | `schemas/site_blueprint.schema.json` |
| `FunctionalAnalystAgent` | `project.json`, `site_blueprint.json` (opcional) | `functional_spec.json` | `schemas/functional_spec.schema.json` |
| `UXStructureAgent` | `functional_spec.json`, `site_blueprint.json` (opcional) | `layout.json` | `schemas/layout.schema.json` |
| `BrandingAgent` | `project.json`, `business_profile.json`, `assets.json` | `branding.json` | `schemas/branding.schema.json` |
| `CopyAgent` | `project.json`, `functional_spec.json`, `layout.json`, `business_profile.json` | `content.json` | `schemas/content.schema.json` |
| `PageSpecAgent` | `project.json`, `content.json`, `business_profile.json`, `assets.json`, `site_blueprint.json` (opcional) | `page_spec.json` | `schemas/page_spec.schema.json` |
| `FrontendBuilderAgent` | `page_spec.json`, `content.json`, assets en `output/site/assets/` | `output/site/*` | No produce artifact JSON |
| `QAAgent` | artifacts obligatorios, HTML generado | `qa_report.json` | `schemas/qa_report.schema.json` |

Regla de integracion:

- `core/orchestrator.py` valida cada artifact JSON inmediatamente despues del agente productor.
- Si la validacion falla, no se ejecutan los agentes restantes.
- `workspace.schema.json` queda preparado para una fase futura de Workspace Engine.

## 1. BriefTranslatorAgent

**Archivo:** `agents/brief_translator_agent.py`  
**Usa IA:** Si  
**Entrada:** `input/brief.txt`  
**Salida:** `output/artifacts/project.json`  
**Schema runtime:** `ProjectSchema` / `schemas/project.schema.json`  
**Prompt:** `prompts/brief_translator_prompt.txt`

Responsabilidad:

- Extraer datos estructurados del brief.
- Detectar nombre del negocio, industria, ubicacion, tipo de sitio, objetivo, estilo, secciones, funcionalidades, assets y datos faltantes.

Estado Fase 2.5:

- Extrae contacto con ayuda del LLM y refuerzo deterministico por regex.
- No inventa datos faltantes.
- La deteccion real de archivos queda en `AssetsAgent`.

---

## 2. BusinessProfileAgent

**Archivo:** `agents/business_profile_agent.py`  
**Usa IA:** No  
**Entradas:** `project.json`, brief original, inspeccion directa de `input/assets/`  
**Salida:** `business_profile.json`  
**Schema runtime:** `BusinessProfileSchema` / `schemas/business_profile.schema.json`

Responsabilidad:

- Construir la representacion estructurada del negocio del cliente.
- Centralizar company, branding, contact y assets.
- Extraer contacto real desde el brief con reglas deterministicas.
- No inventar telefono, WhatsApp, email, redes, direccion, Google Maps ni website.
- Marcar disponibilidad real de logo, favicon e imagenes.

---

## 3. AssetsAgent

**Archivo:** `agents/assets_agent.py`  
**Usa IA:** No  
**Entrada:** `input/assets/`  
**Salida:** `assets.json`  
**Schema runtime:** `AssetsSchema` / `schemas/assets.schema.json`  
**Config:** `config/assets.json`

Responsabilidad:

- Detectar recursos reales del cliente por filesystem.
- Clasificar logo, favicon, hero, gallery, team y otros archivos.
- Copiar recursos validos a `output/site/assets/`.
- No depender de nombres exactos; usa extensiones, carpetas y keywords configurables.

---

## 4. SolutionArchitectAgent

**Archivo:** `agents/solution_architect_agent.py`
**Usa IA:** No
**Entradas:** `project.json`, `business_profile.json`, `assets.json`, `config/platform_capabilities.json`
**Salida:** `solution_profile.json`
**Schema runtime:** `SolutionProfileSchema` / `schemas/solution_profile.schema.json`

Responsabilidad:

- Definir que solucion necesita el cliente, independientemente de como se va a implementar.
- Usar metadata de `assets.json` para detectar senales de catalogo/productos, galeria, team/staff, branding existente y cantidad aproximada de assets.
- Detectar plataforma/builder explicito solicitado por el cliente en `desired_style` o `main_goal`.
- Inferir `solution_type` (one_page, ecommerce, booking, membership, institutional_site, blog, portfolio, etc.) desde keywords.
- Definir `page_strategy` (single_page/multi_page, estimated_pages) segun tipo de solucion.
- Inferir `required_capabilities` (13 capacidades: cms, authentication, payments, booking, etc.).
- Determinar `technical_recommendation` — mejor builder posible (woocommerce, wordpress, nextjs, html_onepage).
- Determinar `delivery_recommendation` — lo que AI Web Factory puede entregar hoy consultando `platform_capabilities.json`.
- Calcular `support_level` (native/partial/preview/unsupported) y `supported_now` (bool).
- Siempre setear `can_generate_preview=true` — el pipeline nunca se bloquea por un Builder faltante.
- Determinar `decision_source` (client_explicit/system_recommendation/hybrid).
- Generar `architecture_reasoning` (lista de strings explicando decisiones).
- Generar `warnings` cuando el builder solicitado no esta disponible.
- Generar `open_questions` cuando falta informacion relevante.
- Inferir `future_builders` que se necesitaran para la solucion ideal.
- Mantener separados `requested_solution_type` y `requested_builder`.

Logica de inferencia:

- **Ecommerce**: keywords "tienda", "carrito", "productos", "pagos", "woocommerce", "shopify" o requested_builder en [woocommerce, shopify].
- **Booking**: keywords "reserva", "turno", "cita", "agenda", "appointment".
- **Membership**: keywords "membresía", "login", "registro", "suscripción".
- **Institutional site**: industry in [lawyer, corporate, medical] o site_type=institutional.
- **Blog**: keywords "blog", "artículo", "noticias", "post".
- **One page**: default para sitios simples.

Recomendacion tecnica (sin cliente explicito):

- Ecommerce → woocommerce/wordpress
- Membership/Dashboard → nextjs/nodejs
- Institutional con CMS → wordpress/wordpress
- Resto → html_onepage/html

Delivery recommendation:

- Consulta `platform_capabilities.json` para saber si el builder tecnico esta disponible.
- Si no esta disponible: `delivery_recommendation.builder = html_onepage`, `supported_now = false`, `support_level = preview`.

---

## 5. SiteBlueprintAgent

**Archivo:** `agents/site_blueprint_agent.py`
**Usa IA:** No
**Entradas:** `project.json`, `business_profile.json`, `assets.json`, `solution_profile.json`, `branding.json` opcional
**Salida:** `site_blueprint.json`
**Schema runtime:** `SiteBlueprintSchema` / `schemas/site_blueprint.schema.json`

Responsabilidad:

- Definir la estructura conceptual del sitio, independiente del Builder.
- Modelar `site_type`, `navigation`, `pages`, `page_relationships`, `content_hierarchy`, `cta_strategy`, `content_distribution`, `future_sections`, `architecture_reasoning`, `warnings` y `open_questions`.
- Representar sitios `single_page` y `multi_page` sin implementar multipagina.
- Usar metadata y estructura de `assets.json` para detectar senales de catalogo, galeria, equipo y branding existente.
- No generar HTML, CSS, componentes, navegacion real ni multiples archivos.

---

## 6. FunctionalAnalystAgent

**Archivo:** `agents/functional_analyst_agent.py`  
**Usa IA:** Si  
**Entradas:** `project.json`, `site_blueprint.json` (opcional)  
**Salida:** `functional_spec.json`  
**Schema runtime:** `FunctionalSpecSchema` / `schemas/functional_spec.schema.json`  
**Prompt:** `prompts/functional_analyst_prompt.txt`

Responsabilidad:

- Definir alcance funcional.
- Derivar paginas, secciones, funcionalidades y restricciones.
- Si `site_blueprint.json` existe, enriquecer `functional_spec.json` con `blueprint_context` (site_type, navigation_mode, pages, page_goals, content_distribution, required_features_by_page, open_questions).
- Si `site_blueprint.json` no existe, funciona exactamente igual que antes (backward compatible).

---

## 7. UXStructureAgent

**Archivo:** `agents/ux_structure_agent.py`  
**Usa IA:** Si  
**Entradas:** `functional_spec.json`, `site_blueprint.json` (opcional)  
**Salida:** `layout.json`  
**Schema runtime:** `LayoutSchema` / `schemas/layout.schema.json`  
**Prompt:** `prompts/ux_structure_prompt.txt`

Responsabilidad:

- Definir orden y estructura de secciones.
- Producir un layout consumible por `CopyAgent` y `QAAgent`.
- Si `site_blueprint.json` existe, enriquecer `layout.json` con `blueprint_context` (navigation_mode, primary_flow, secondary_flow, cta_placement, content_priority).
- Si `site_blueprint.json` no existe, funciona exactamente igual que antes (backward compatible).

---

## 8. BrandingAgent

**Archivo:** `agents/branding_agent.py`  
**Usa IA:** Si  
**Entradas:** `project.json`, `business_profile.json`, `assets.json`  
**Salida:** `branding.json`  
**Schema runtime:** `BrandingSchema` / `schemas/branding.schema.json`  
**Prompt:** `prompts/branding_prompt.txt`

Responsabilidad:

- Definir direccion visual base: paleta, tipografia y tono.
- Respetar prioridad de branding: colores del cliente, paleta derivada de logo si es posible, luego theme.
- Registrar fuente de decision: `primary_color_source`, `secondary_color_source`, `accent_color_source`, `typography_source`.

Estado actual:

- `branding.json` se genera con fuentes de decision. El build visual se apoya principalmente en themes seleccionados por `PageSpecAgent`, pero el branding ya queda preparado para evolucionar hacia themes custom.
- En una version futura, `branding.json` puede alimentar generacion o ajuste de themes custom.

---

## 9. CopyAgent

**Archivo:** `agents/copy_agent.py`  
**Usa IA:** Si  
**Entradas:** `project.json`, `functional_spec.json`, `layout.json`, `business_profile.json`  
**Salida:** `content.json`  
**Schema runtime:** `ContentSchema` / `schemas/content.schema.json`  
**Prompt:** `prompts/copy_prompt.txt`

Responsabilidad:

- Generar textos del sitio: title, meta description, secciones, headlines, bodies, CTAs, items, contacto.
- Sincronizar datos de contacto desde `business_profile.json`.
- Limpiar datos mock de contacto cuando el brief no trae datos reales.

Pendiente v1.2:

- Mejorar prompts para copy mas persuasivo y menos generico.
- Mejor parsing de planes/precios desde contenido.
- Mejorar mensajes cuando no hay datos de contacto reales.

---

## 10. PageSpecAgent

**Archivo:** `agents/page_spec_agent.py`  
**Usa IA:** No  
**Entradas:** `project.json`, `content.json`, `business_profile.json`, `assets.json`, `site_blueprint.json` (opcional)  
**Salida:** `page_spec.json`
**Schema runtime:** `schemas/page_spec.schema.json`

Responsabilidad:

- Seleccionar theme.
- Seleccionar componentes.
- Seleccionar variantes por industria.
- Asignar IDs canonicos.
- Construir `navigation_items`.
- Adaptar datos de `content.json` al formato que espera cada componente.
- Inyectar logo, favicon e imagen hero real cuando existen.
- Si `site_blueprint.json` existe, enriquecer `page_spec.json` con `blueprint_context` (site_type, navigation_mode, page_strategy, content_hierarchy, cta_strategy) como metadato; no cambia el comportamiento visible del sitio.
- Si `site_blueprint.json` no existe, funciona exactamente igual que antes (backward compatible).

Reglas externalizadas en `config/page_spec_rules.json`:

- `section_component_map`: keywords de seccion -> tipo/componente base (array de objects).
- `theme_map`: keywords de industria -> theme (dict).
- `variant_map`: industria + tipo -> variante visual (array de objects `{industry, component, variant}`).
- `section_id_map`: tipo -> id/label de navegacion (dict).
- `hero_stats`: keywords de industria -> estadisticas del hero (array de objects).

Los dicts Python en `page_spec_agent.py` son fallback si el archivo JSON no existe.

Categorias soportadas:

- `navbar`
- `hero`
- `benefits`
- `services`
- `pricing`
- `schedule`
- `team`
- `testimonials`
- `faq`
- `location`
- `contact`
- `footer`

Themes seleccionables por reglas:

- `fitness_dark`
- `fitness_light`
- `lawyer_professional`
- `medical_clean`
- `restaurant_modern`
- `startup_gradient`
- `corporate_blue`
- fallback: `minimal_light`

Hay mas themes disponibles en `themes/` que pueden ser usados o registrados en reglas futuras.

Pendiente:

- Mejorar parsing de precios/features.
- Eventual modo IA opcional para seleccion mas contextual, sin romper determinismo por defecto.

---

## 11. FrontendBuilderAgent

**Archivo:** `agents/frontend_builder_agent.py`  
**Usa IA:** No  
**Entradas:** `page_spec.json`, `content.json`, `branding.json` (opcional), assets copiados en `output/site/assets/`  
**Salidas:** `output/site/index.html`, `output/site/styles.css`, `output/site/script.js`

Responsabilidad:

- Cargar `branding.json` e inyectar bloque CSS override con colores del cliente.
- Validar datos de cada componente contra `schema.json` antes del render.
- Renderizar componentes Jinja2.
- Ensamblar HTML final.
- Construir CSS final.
- Generar JS base del sitio.
- Pasar favicon y `theme_accent` (de branding) al template base.
- Asegurar `assets/placeholder.svg` para evitar imagenes rotas.
- Renderizar logo e imagen hero real cuando el componente lo soporta.

Cascada CSS real:

```text
themes/{theme}/variables.css
-> BRANDING OVERRIDE: :root { --color-heading, --color-accent, --color-bg, --color-text, --font-heading, --font-body }
-> styles/design-system/*.css
-> components/{type}/{variant}/component.css
```

Validacion de component data:

- Antes de cada render, busca `components/{type}/{name}/schema.json`.
- Si existe: valida campos requeridos y tipos; lanza `ComponentValidationError` si falla.
- Si no existe: imprime WARNING (11 de 43 componentes tienen schema, los 32 restantes producen WARNING).
- `ComponentValidationError` incluye `component`, `field` y `reason`.

Archivos del Design System cargados:

- `styles/design-system/variables.css`
- `styles/design-system/typography.css`
- `styles/design-system/spacing.css`
- `styles/design-system/buttons.css`
- `styles/design-system/cards.css`
- `styles/design-system/forms.css`
- `styles/design-system/utilities.css`
- `styles/design-system/animations.css`

Nota:

- `styles/base.css` existe como legado, pero no esta referenciado por el builder actual.
- El builder no debe generar HTML/CSS libre; solo renderiza templates existentes.

JS generado:

- Anio dinamico de footer.
- Efecto de scroll en navbar.
- Toggle de menu mobile para variantes conocidas.
- Smooth scroll para anchors.
- Active nav link con `IntersectionObserver`.
- Scroll reveal.
- Boton flotante de WhatsApp si existe numero.

Pendiente v1.2:

- Validacion previa de templates.
- Mejor manejo de errores por componente.
- Mas componentes consumiendo gallery/team reales.

---

## 12. QAAgent

**Archivo:** `agents/qa_agent.py`  
**Usa IA:** No  
**Entradas:** artifacts obligatorios incluyendo `solution_profile.json` y `site_blueprint.json`, HTML generado  
**Salida:** `qa_report.json`  
**Schema runtime:** `QAReportSchema` / `schemas/qa_report.schema.json`

Responsabilidad:

- Validar calidad minima del resultado generado.

Reglas actuales:

1. Cada seccion del layout debe tener contenido.
2. Cada seccion debe tener headline o body.
3. Debe existir al menos un CTA.
4. No deben aparecer placeholders definidos en `config/design_rules.json`.
5. WhatsApp no debe estar vacio ni ser `"0"` cuando exista.
6. Direccion faltante genera warning.
7. El theme seleccionado debe existir.
8. Cada componente usado debe tener `component.html.j2`.
9. No debe haber IDs duplicados.
10. Los anchors `#id` del HTML deben existir.
11. `href=""` es error.
12. `href="#"` es warning.
13. Links internos `.html` o absolutos internos en `one_page` son error.
14. WhatsApp faltante genera warning de fallback.
15. Logo y favicon faltantes generan warning.
16. Recursos referenciados inexistentes generan warning.
17. Uso de placeholder visual genera warning.
18. Email y links sociales invalidos generan warning.
19. Artifacts obligatorios faltantes o invalidos generan error.

Pendiente v1.2:

- Validacion HTML mas profunda.
- Accesibilidad basica.
- Validacion de `data['items']` en templates.
- Reporte mas estructurado por etapa.

