---
name: {{SKILL_PREFIX}}-studio
description: >-
  Orquestador maestro del sistema profesional de creación de videos y carruseles
  con IA para redes sociales (corto vertical 9:16, largo horizontal 16:9 y
  carruseles en PNG). Activar cuando el usuario quiera iniciar o gestionar una
  campaña completa de contenido de principio a fin, coordinar varias skills {{SKILL_PREFIX}}-*
  o retomar una campaña en {{STUDIO_DIR}}\campaigns\.
---

# Skill `{{SKILL_PREFIX}}-studio` — Orquestador Maestro de Campañas de Video

Esta skill coordina toda la cadena de producción profesional sobre el estudio local `{{STUDIO_DIR}}\`, manteniendo trazabilidad en `campaigns/<slug>/campaign.json` y priorizando siempre herramientas locales (0 tokens).

## Reglas Inquebrantables

1. **REGLA #1 (`raw/` solo lectura)**: nunca modificar, mover, renombrar ni recodificar archivos dentro de `{{STUDIO_NAME}}/raw/`.
2. **Local-First (0 tokens)**: delegar búsqueda de metadatos, transcripción, cortes, audio mastering, Remotion/HyperFrames, carruseles PNG y QA a los scripts en `{{STUDIO_NAME}}/scripts/` ejecutados con `uv run`.
3. **Identidad multi-marca por proyecto**: nunca imponer los mismos colores por defecto entre distintas cuentas o marcas; siempre confirmar o recomendar la paleta adecuada mediante **`{{SKILL_PREFIX}}-estilo`** (consultando `{{STUDIO_NAME}}/style/brands/` y pasando `--brand campaigns/<slug>/05_style_spec.json` a Remotion).
4. **3 Puertas Humanas Obligatorias** (no avanzar a la siguiente fase sin recibir `"Aprobado"`):
   - **🛑 Puerta 1**: Estrategia, formatos ganadores y escala (`{{SKILL_PREFIX}}-estrategia`).
   - **🛑 Puerta 2**: Guiones, identidad/paleta confirmada y Storyboard (`{{SKILL_PREFIX}}-guion` + `{{SKILL_PREFIX}}-estilo` + `{{SKILL_PREFIX}}-storyboard`).
   - **🛑 Puerta 3**: Plan Visual y costos antes de renderizar (`{{SKILL_PREFIX}}-produccion`).
5. **Carruseles solo en PNG**: entregar siempre archivos `slide_01.png`, `slide_02.png`, ... listos para subir a redes sociales (nunca PDF).

## Mapa de Skills de la Suite (`{{SKILL_PREFIX}}-*`)

| Fase | Skill | Propósito |
| --- | --- | --- |
| 1 | `{{SKILL_PREFIX}}-investigacion` | Tema, tendencias, preguntas de audiencia y ángulos |
| 2 | `{{SKILL_PREFIX}}-competencia` | Análisis local de videos virales (`competitor_fetch.py`) |
| 3 | `{{SKILL_PREFIX}}-estrategia` | Formatos ganadores, escala y rutas A/B/C → **🛑 Puerta 1** |
| 4 | `{{SKILL_PREFIX}}-guion` | Guiones orientados a retención (`9:16`, `16:9`, carrusel) |
| 5 | `{{SKILL_PREFIX}}-estilo` | Dirección visual (`{{STUDIO_NAME}}/style/` o variante offline) |
| 6 | `{{SKILL_PREFIX}}-storyboard` | Escaleta plano a plano / keyframes / Plan Visual → **🛑 Puerta 2** |
| 7 | `{{SKILL_PREFIX}}-produccion` | **🛑 Puerta 3** → Remotion / FFmpeg / HyperFrames / TTS local |
| 8 | `{{SKILL_PREFIX}}-qa` | Auditoría LUFS, silencios y zonas seguras (`qa_audit.py`) |
| 9 | `{{SKILL_PREFIX}}-packaging` | Títulos CTR, miniaturas PNG (`Remotion still`), SEO y copy |
| 10 | `{{SKILL_PREFIX}}-repurpose` | Derivación de largo `16:9` → cortos `9:16` + carrusel PNG |
| 11 | `{{SKILL_PREFIX}}-aprendizaje` | Métricas post-publicación → actualiza `knowledge/playbooks.md` |

## Procedimiento de Arranque

1. Leer `{{STUDIO_DIR}}\knowledge\playbooks.md` para traer los patrones ganadores acumulados de campañas previas.
2. Crear la carpeta `{{STUDIO_DIR}}\campaigns\<slug>\` copiando el esquema de `campaigns\_template\campaign.json`.
3. Verificar el punto de entrada del usuario:
   - Si viene con **un tema desde cero** → iniciar en `{{SKILL_PREFIX}}-investigacion` → `{{SKILL_PREFIX}}-competencia` → `{{SKILL_PREFIX}}-estrategia`.
   - Si viene con **un video ya grabado en `raw/`** → registrar la pieza como `A_real_hybrid`, autodetectar `16:9` o `9:16` y seguir el flujo de cortes limpios + Plan Visual + producción + QA.
4. Actualizar `campaign.json` tras cada fase y tras cada aprobación en las Puertas 1, 2 y 3.
