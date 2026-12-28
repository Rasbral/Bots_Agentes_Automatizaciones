# Bots, agentes de IA y automatizaciones

Mis proyectos de bots, agentes de IA y automatización de procesos. Cada carpeta es independiente e incluye su README, sus pruebas y sus límites.

## Bots

| Proyecto | Qué hace | Lenguaje |
|---|---|---|
| [bot-clientes](Bots/bot-clientes) | Responde consultas inmobiliarias con un catálogo; una persona aprueba cada respuesta | Python |
| [bot-manuales](Bots/bot-manuales) | Responde preguntas del equipo usando solo los manuales internos y cita la fuente | Python |

## Automatizaciones

| Proyecto | Qué hace | Lenguaje |
|---|---|---|
| [generador-sop](Automatizaciones/generador-sop) | Convierte notas informales en un manual de procedimiento (SOP) en borrador | Python |

## Agentes

| Proyecto | Qué hace | Lenguaje |
|---|---|---|
| [agente-seguridad-web](Agentes/agente-seguridad-web) | Revisa las cabeceras de seguridad y el certificado de un sitio y redacta un reporte | Python |

## Estructura

```text
├── Bots/
│   ├── bot-clientes/
│   └── bot-manuales/
├── Automatizaciones/
│   └── generador-sop/
├── Agentes/
│   └── agente-seguridad-web/
└── README.md
```

La idea común: **el modelo propone, el código verifica y las decisiones importantes quedan en manos de una persona.** Los proyectos actuales usan modelos locales con [Ollama](https://ollama.com), sin claves de API. Los datos de ejemplo son ficticios.
