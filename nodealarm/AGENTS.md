<!-- GSD:project-start source:PROJECT.md -->
## Project

**NodeAlert**

Sistema IoT distribuido para detección temprana de incendios, fugas de gas y monitoreo ambiental. Cada nodo ESP32 con sensores DHT11, KY-022 (llama) y MQ-xx (gas) publica telemetría cada 5 segundos vía MQTT a un broker Mosquitto local. Un backend Django procesa y persiste los datos, y un dashboard en Streamlit visualiza todo en tiempo real. Orientado a viviendas y entornos industriales pequeñios, funciona exclusivamente en red local sin acceso a Internet.

**Core Value:** Detección temprana de incendios y fugas de gas mediante sensores IoT con alertas acústicas locales y visualización en tiempo real, funcionando 100% en red local.

### Constraints

- **Red**: Solo red local, sin exposición a Internet
- **Stack**: Python 3.12+, Django 5, DRF, Paho MQTT, Streamlit, Mosquitto, Docker Compose
- **Hardware**: ESP32 DevKit V1, DHT11, KY-022, MQ genérico, buzzer
- **Framework**: Arduino IDE con Arduino Framework (no PlatformIO)
- **DB**: SQLite con retención de 30 días
- **Tiempo**: 2-4 semanas para completar
- **MQTT**: Autenticación usuario/contraseña en Mosquitto
- **Dashboard**: No accede directamente a SQLite, solo vía API REST
<!-- GSD:project-end -->

<!-- GSD:stack-start source:STACK.md -->
## Technology Stack

Technology stack not yet documented. Will populate after codebase mapping or first phase.
<!-- GSD:stack-end -->

<!-- GSD:conventions-start source:CONVENTIONS.md -->
## Conventions

Conventions not yet established. Will populate as patterns emerge during development.
<!-- GSD:conventions-end -->

<!-- GSD:architecture-start source:ARCHITECTURE.md -->
## Architecture

Architecture not yet mapped. Follow existing patterns found in the codebase.
<!-- GSD:architecture-end -->

<!-- GSD:skills-start source:skills/ -->
## Project Skills

No project skills found. Add skills to any of: `.claude/skills/`, `.agents/skills/`, `.cursor/skills/`, `.github/skills/`, or `.codex/skills/` with a `SKILL.md` index file.
<!-- GSD:skills-end -->

<!-- GSD:workflow-start source:GSD defaults -->
## GSD Workflow Enforcement

Before using Edit, Write, or other file-changing tools, start work through a GSD command so planning artifacts and execution context stay in sync.

Use these entry points:
- `/gsd-quick` for small fixes, doc updates, and ad-hoc tasks
- `/gsd-debug` for investigation and bug fixing
- `/gsd-execute-phase` for planned phase work

Do not make direct repo edits outside a GSD workflow unless the user explicitly asks to bypass it.
<!-- GSD:workflow-end -->



<!-- GSD:profile-start -->
## Developer Profile

> Profile not yet configured. Run `/gsd-profile-user` to generate your developer profile.
> This section is managed by `generate-claude-profile` -- do not edit manually.
<!-- GSD:profile-end -->
