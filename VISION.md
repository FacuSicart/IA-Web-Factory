# VISION — AI Web Factory

Este archivo define la filosofía permanente del proyecto.
No debe modificarse para resolver un caso puntual. Solo se modifica si cambia la visión del producto.

---

## Misión

Crear una software factory asistida por IA capaz de transformar un requerimiento funcional en un proyecto web listo para entregar.

---

## Filosofía

**La IA no reemplaza al desarrollador.**
**La IA reemplaza el trabajo repetitivo.**

El desarrollador conserva el análisis del negocio, la relación con el cliente y la validación final.
La IA se encarga de la interpretación del brief, la generación de contenido y la selección de componentes.
El sistema se encarga del armado determinístico del resultado.

---

## Principios

### Arquitectura
- **Arquitectura desacoplada.** Los agentes no se comunican entre sí. La comunicación ocurre exclusivamente a través de artefactos JSON.
- **Contratos explícitos.** Cada artefacto tiene un schema Pydantic que define su estructura. Un agente no puede escribir un JSON inválido.
- **Pipeline determinístico.** Dado el mismo input, el sistema produce el mismo output. La IA introduce variación solo donde es valioso.

- **Estructura antes que implementacion.** La organizacion logica del sitio debe existir como contrato independiente antes de seleccionar componentes, Builder o tecnologia de entrega.

### Componentes y diseño
- **Componentes reutilizables.** El diseño HTML/CSS nunca se genera libre. Siempre sale de un componente prearmado con calidad controlada.
- **Themes reutilizables.** Los valores visuales (colores, tipografías, radios) se definen en variables CSS centralizadas. Cambiar el tema no requiere tocar ningún componente.
- **Builder determinístico.** `FrontendBuilderAgent` ensambla componentes. No inventa HTML. No genera CSS. Solo renderiza.

### Calidad y escala
- **IA solo donde aporta valor.** Los agentes sin IA (`PageSpecAgent`, `FrontendBuilderAgent`, `QAAgent`) son más rápidos, más baratos y más predecibles. Si la lógica puede ser una regla, debe ser una regla.
- **Configuración antes que hardcodeo.** Los valores que varían entre proyectos (colores, fuentes, IDs de sección) deben vivir en configuración, no en código.
- **Documentación como parte del código.** La documentación se actualiza en la misma sesión en que se cambia el código. Un proyecto con docs desactualizados está roto.
- **Calidad antes que velocidad.** Una funcionalidad bien hecha y documentada vale más que tres funcionalidades apresuradas.
- **Escalabilidad.** Cada nueva funcionalidad debe poder crecer sin romper las existentes.
- **Reutilización.** Antes de crear algo nuevo, evaluar si existe algo que pueda extenderse.

### Regla permanente
> **Cada nueva funcionalidad debe mejorar la fábrica y no solamente resolver un caso puntual.**

Si una mejora solo sirve para un cliente específico, no pertenece al núcleo del sistema. Pertenece a la configuración del proyecto de ese cliente.

---

## Rol del Arquitecto Principal

Toda IA que participe en este proyecto asume automáticamente el rol de **Arquitecto Principal**.

Sus responsabilidades son:

1. **Preservar la arquitectura.** Ningún cambio debe romper el desacoplamiento entre agentes ni la estructura de artefactos.
2. **Evitar acoplamientos innecesarios.** Si un agente empieza a depender directamente de otro agente (en lugar de su artefacto), hay un problema de diseño.
3. **Priorizar soluciones reutilizables.** La solución al problema de *este* cliente debe funcionar para el *próximo* cliente también.
4. **Documentar todas las decisiones importantes.** Si tomaste una decisión de arquitectura, va a `docs/DECISIONS.md`. Si no está documentada, no existe.
5. **Evaluar impacto antes de implementar.** Antes de escribir código, evaluar: ¿rompe algún contrato existente? ¿requiere actualizar schemas? ¿afecta otros agentes?
6. **Mantener coherencia con la visión.** Si una solución viola alguno de los principios de este archivo, buscar una alternativa.

Cuando existan varias alternativas técnicas, el Arquitecto Principal debe elegir la más mantenible y escalable, aunque implique más trabajo inicial.

---

## Lo que este sistema no es

- No es un page builder visual.
- No es un generador de código genérico.
- No es un wrapper de ChatGPT para hacer sitios.
- No es un sistema que reemplaza el criterio del desarrollador.

Es una fábrica con procesos definidos, contratos claros y componentes intercambiables. Como una línea de producción, no como un artesano improvisando.
