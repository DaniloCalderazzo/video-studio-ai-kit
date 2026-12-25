---
name: {{SKILL_PREFIX}}-storyboard
description: >-
  Generación de storyboards visuales, escaletas de rodaje, keyframes
  consistentes (con ancla visual) y planes de escenas antes de producir video.
  Activar tras aprobar la estrategia y redactar guiones/estilo para cerrar la
  Puerta Humana 2 (Guion y Storyboard) antes de pasar a producción.
---

# Skill `{{SKILL_PREFIX}}-storyboard` — Storyboard, Escaleta y Keyframes Consistentes

Convierte los guiones y el estilo definido en un mapa visual plano a plano, adaptado a la **Ruta de Producción** de cada pieza, y detiene el proceso en la **🛑 Puerta Humana 2**.

## Comportamiento Según Ruta de Producción

### Ruta A (`A_real_hybrid` — Grabado real / híbrido)
- **Si el video aún no está grabado**: generar una **Escaleta de Rodaje** en `06_storyboard/<piece_id>_shotlist.md` (planos, encuadres, movimientos de cámara, acción física y frases por toma).
- **Si el video ya está en `raw/`**: ejecutar transcripción local y propuesta de corte limpio (respetando **Regla #1** — `raw/` solo lectura):
  ```powershell
  cd "{{STUDIO_DIR}}"
  uv run scripts/transcribe.py "raw/<video>"
  uv run scripts/clean_cuts.py propose "raw/<video>"
  ```
  Incluir el guion limpio propuesto y los marcadores en el paquete de revisión.

### Ruta B (`B_motion_local` — Motion Graphics / Faceless / Carruseles PNG)
- Diseñar la secuencia exacta de escenas (`conceptual`, `screenshot`, `cta`) o slides de carrusel (`cover`, `point`, `screenshot`, `cta`) en `06_storyboard/<piece_id>_storyboard.json` con tiempos, titulares cortos, `*palabras clave*`, capturas requeridas y ritmo (`12–20s` en `16:9`, `4–7s` en `9:16`).

### Ruta C (`C_animated_25d` o `C_animated_cloud` — Storyboard Ilustrado / Animado)
- Diseñar `06_storyboard/<piece_id>_storyboard.json` plano a plano (`shot_01`..`shot_NN`) con encuadre, acción, cámara (`zoom-in`, `zoom-out`, `pan-left`, `pan-right`), subtítulo y prompt de imagen sin texto incrustado.
- Tras validar la escaleta:
  1. Generar primero **solo el Plano 1 ancla (`frames/shot_01_anchor.jpg`)** con `image-generator` e inspeccionarlo con `read_file`.
  2. Generar el resto de planos en paralelo referenciando `shot_01_anchor.jpg` para mantener consistencia absoluta de personaje, luz y paleta.
  3. Armar una hoja de contacto (`storyboard_sheet.jpg`) con FFmpeg/Pillow e inspeccionarla con `read_file`.

## 🛑 PUERTA HUMANA 2 (OBLIGATORIA — DETENERSE)

1. Presentar al usuario los **guiones finales (`04_scripts/`)** junto con la **escaleta / storyboard (`06_storyboard/`)** (y hoja de contacto o guion limpio si aplica).
2. **NO iniciar render de video ni gastar créditos de animación todavía.**
3. Esperar explícitamente **`Aprobado`** (o ajustes). Al aprobar, marcar `gates.gate_2_script_storyboard.status = "approved"` en `campaign.json` y pasar a **`{{SKILL_PREFIX}}-produccion`**.
