---
name: {{SKILL_PREFIX}}-repurpose
description: >-
  Multiplicador de contenido: a partir de un video largo horizontal (16:9) ya
  producido y su transcripción con timestamps, detecta los 3-5 mejores momentos
  virales, los recorta y reencuadra localmente a vertical (9:16) con subtítulos
  píldora, y deriva un carrusel resumen en archivos PNG. Activar cuando el
  usuario pida sacar Shorts/Reels o un carrusel de un video largo.
---

# Skill `{{SKILL_PREFIX}}-repurpose` — Multiplicador de Video Largo a Cortos y Carrusel PNG

Maximiza el retorno de cada video horizontal `16:9` transformándolo en múltiples piezas nativas para redes verticales con **0 tokens en procesamiento**.

## Procedimiento

1. **Analizar la transcripción del video largo (`*_words.json`)**:
   - Identificar **3 a 5 fragmentos autocontenidos** de `20–55 segundos` que tengan: gancho natural al inicio, 1 idea completa o revelación fuerte y cierre limpio (sin depender de contexto previo).
   - Presentar la tabla de clips propuestos y la estructura del carrusel resumen para confirmación rápida del usuario.
2. **Recortar y reencuadrar a vertical `9:16` (`1080×1920`)** usando `social_export.py` (sin tocar `raw/`):
   ```powershell
   cd "{{STUDIO_DIR}}"
   uv run scripts/social_export.py reframe "<video_largo_16x9.mp4>" --start <seg_inicio> --end <seg_fin> --x-bias 0.5 --out "campaigns/<slug>/09_repurpose/clip_01_base.mp4"
   ```
3. **Añadir subtítulos píldora y tarjetas `9:16`** (con Remotion `SubtitledCut` o HyperFrames) respetando estrictamente los márgenes seguros de Reels/Shorts/TikTok (`top 240px / bottom 390px / right 156px`), luego masterizar a `-16 LUFS` (`audio_master.py`) y auditar con `{{SKILL_PREFIX}}-qa`.
4. **Derivar 1 carrusel resumen en archivos PNG (`1080×1350`)** con los aprendizajes clave del video largo:
   ```powershell
   uv run scripts/remotion_render.py carousel --slides "campaigns/<slug>/09_repurpose/carousel_slides.json" --out-dir "campaigns/<slug>/09_repurpose/carousel_png"
   ```
5. Inspeccionar visualmente los PNG del carrusel y la hoja de zonas seguras de cada clip con `read_file` antes de entregar.
