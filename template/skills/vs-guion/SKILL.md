---
name: {{SKILL_PREFIX}}-guion
description: >-
  Redacción de guiones orientados a retención para videos cortos verticales
  (9:16), videos largos horizontales (16:9) y textos de carruseles en PNG.
  Activar cuando la estrategia/escala esté aprobada o el usuario pida generar
  guiones con ganchos fuertes, ritmo editorial y CTA claro.
---

# Skill `{{SKILL_PREFIX}}-guion` — Guionización Orientada a Retención

Escribe guiones listos para grabar, locutar con TTS local o animar en Remotion, optimizados para retener atención sin sonar robóticos ni genéricos.

## Principios Obligatorios por Formato

### Corto Vertical (`9:16` — Reels / Shorts / TikTok)
- **0–3 s (Gancho)**: impacto visual + frase directa (nunca saludos ni introducciones largas).
- **Ritmo**: 1 idea o giro cada `4–7 s`; frases cortas, naturales y hablables en voz alta (~135–155 palabras/minuto).
- **Cierre (últimos 3–5 s)**: remate claro + 1 solo CTA concreto (seguir, guardar o comentar).

### Largo Horizontal (`16:9` — YouTube)
- **0–15 s**: confirmar la promesa de la miniatura/título + prueba/resultado rápido + hoja de ruta breve.
- **Desarrollo por bloques**: micro-reenganche o apoyo visual cada `12–20 s`; capítulos claros con transiciones limpias entre ideas.
- **Cierre**: síntesis práctica + invitación al siguiente video/acción.

### Carrusel PNG (`4:5` o `9:16`)
- **Slide 1 (Portada)**: titular máx. 6–8 palabras con 1–2 `*palabras clave*` para `Fraunces` cursiva.
- **Slides 2..(N-1)**: 1 sola idea por slide, máx. 3 puntos breves escaneables en móvil.
- **Último slide**: resumen + CTA de guardado/compartido.

## Procedimiento

1. Leer `campaign.json`, `03_strategy_scale.md`, `02_competitor_analysis.md` y `knowledge/playbooks.md`.
2. Generar un archivo por pieza en `campaigns/<slug>/04_scripts/<piece_id>_script.md` que incluya:
   - **3 variantes de gancho** (recomendando 1 ganadora).
   - **Guion completo** con tiempos estimados, notas de intención visual (`[VISUAL]`, `[ZOOM]`, `[CAPTURA]`, `[GRÁFICO]`) y `*palabras clave*` marcadas para énfasis tipográfico.
   - Para piezas de carrusel: estructura lista para mapear a `slides.json` de Remotion.
3. Pasar a **`{{SKILL_PREFIX}}-estilo`** y **`{{SKILL_PREFIX}}-storyboard`** (que culminan juntos en la **🛑 Puerta Humana 2**).
