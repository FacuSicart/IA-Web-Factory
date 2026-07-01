# AI Web Factory MVP — Project Overview

## Objetivo

Crear una fábrica local de sitios web con arquitectura multiagente. El sistema toma un texto libre escrito por el usuario, lo interpreta como brief de cliente y genera automáticamente una web estática HTML/CSS/JS lista para visualizar en el navegador.

## Problema que resuelve

Crear un sitio web profesional desde cero requiere múltiples roles: analista, UX designer, copywriter, desarrollador frontend y QA. Este MVP automatiza todo ese proceso mediante agentes especializados que colaboran a través de artefactos JSON, reduciendo el tiempo de entrega de días a segundos.

## Flujo general

```
input/brief.txt
     │
     ▼
[1] BriefTranslatorAgent  →  project.json
     │
     ▼
[2] FunctionalAnalystAgent  →  functional_spec.json
     │
     ▼
[3] UXStructureAgent  →  layout.json
     │
     ├──────────────────────────────┐
     ▼                              ▼
[4] BrandingAgent  →  branding.json
[5] CopyAgent  →  content.json
     │
     ▼
[6] FrontendBuilderAgent  →  output/site/index.html + styles.css + script.js
     │
     ▼
[7] QAAgent  →  qa_report.json
```

## Tecnologías utilizadas

| Tecnología | Uso |
|---|---|
| Python 3.11+ | Lenguaje principal del backend |
| Pydantic v2 | Validación de schemas JSON entre agentes |
| Jinja2 | Motor de templates para generar HTML/CSS/JS |
| OpenAI API | Llamadas a LLM para agentes con IA (opcional) |
| python-dotenv | Carga de variables de entorno |
| HTML5 / CSS3 / JS vanilla | Sitio generado |

## Cómo ejecutar el proyecto

### Prerequisitos
- Python 3.11 o superior
- pip

### Instalación
```bash
pip install -r requirements.txt
cp .env.example .env
```

### Configuración
Editar `.env`:
- `USE_MOCK_LLM=true` para correr sin gastar créditos de OpenAI (modo demo)
- `USE_MOCK_LLM=false` + `OPENAI_API_KEY=sk-...` para usar IA real

### Ejecución
```bash
python main.py
```

### Resultado esperado
```
output/
├── artifacts/
│   ├── project.json
│   ├── functional_spec.json
│   ├── layout.json
│   ├── branding.json
│   ├── content.json
│   └── qa_report.json
└── site/
    ├── index.html      ← Abrir en el navegador
    ├── styles.css
    └── script.js
```

Abrir `output/site/index.html` en cualquier navegador web moderno.
