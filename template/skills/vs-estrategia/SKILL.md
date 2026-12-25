---
name: {{SKILL_PREFIX}}-estrategia
description: >-
  Definición de formatos ganadores, escala de campaña (1 video, serie de 3,
  pack multiformato largo + shorts + carruseles PNG) y asignación de rutas de
  producción (Real, Motion local o Animado). Activar tras analizar la competencia
  o cuando el usuario quiera definir la escala y formatos de un proyecto de video.
---

# Skill `{{SKILL_PREFIX}}-estrategia` — Formatos Ganadores y Escala de Campaña

Convierte la investigación y el análisis de competencia en un plan ejecutable de piezas concretas, formatos y rutas de producción (**🛑 Puerta Humana 1**).

## Escalas de Proyecto Soportadas

- **`single_short`**: 1 video corto vertical (`9:16`, 20–60 s) de alto impacto.
- **`single_long`**: 1 video largo horizontal YouTube (`16:9`, 5–15 min).
- **`series_3`**: serie temática de 3 videos cortos conectados (parte 1, 2 y 3) con gancho de continuidad.
- **`multi_format_pack`**: 1 tema multiplicado en **1 video largo `16:9`** + **2–3 cortos `9:16`** (Reels/Shorts/TikTok) + **1 carrusel en PNG (`4:5`)**.
- **`carousel_plus_reel`**: 1 Reel/Short `9:16` + 1 carrusel resumen en archivos PNG (`slide_01.png`..`slide_NN.png`).

## Asignación de Ruta de Producción por Pieza (Local-First)

- **`A_real_hybrid`** *(0 créditos)*: grabado real en `raw/` + limpieza FFmpeg + gráficos/subtítulos en Remotion o HyperFrames.
- **`B_motion_local`** *(0 créditos)*: motion graphics, tutoriales con capturas, videos faceless con TTS local (`tts_local.py`) y carruseles PNG en Remotion.
- **`C_animated_25d`** *(0 créditos)*: keyframes consistentes + animación cinemática 2.5D/Ken Burns/parallax en Remotion (`Storyboard25D`).
- **`C_animated_cloud`** *(bajo demanda con aprobación de créditos)*: solo si la pieza exige movimiento físico realista de personajes con video IA en la nube.

## Procedimiento

1. Leer `knowledge/playbooks.md`, `01_research.md` y `02_competitor_analysis.md`.
2. Redactar `campaigns/<slug>/03_strategy_scale.md` con:
   - Formatos ganadores recomendados y justificación basada en datos.
   - Tabla de piezas de la campaña (`id`, título provisional, plataforma, orientación `16:9`/`9:16`/`4:5`, duración objetivo, ruta A/B/C, motor Remotion/FFmpeg/HyperFrames, tipo de gancho e **hipótesis medible** para `{{SKILL_PREFIX}}-aprendizaje`).
3. Actualizar la sección `scale.pieces` en `campaigns/<slug>/campaign.json`.
4. **🛑 PUERTA HUMANA 1 (OBLIGATORIA — DETENERSE)**:
   - Mostrar la propuesta de formatos ganadores y escala al usuario.
   - **NO escribir guiones ni generar assets todavía.** Esperar explícitamente **`Aprobado`** (o ajustes de escala/ruta).
   - Al aprobar, marcar `gates.gate_1_strategy_scale.status = "approved"` en `campaign.json` y pasar a **`{{SKILL_PREFIX}}-guion`**.
