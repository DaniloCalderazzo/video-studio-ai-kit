---
name: {{SKILL_PREFIX}}-produccion
description: >-
  Producción, edición por código y ensamblado local-first de videos y carruseles
  PNG usando FFmpeg, Remotion, HyperFrames y Piper TTS en CPU. Maneja Ruta A
  (grabado real/híbrido), Ruta B (motion graphics/faceless/carruseles PNG) y
  Ruta C (animación 2.5D en Remotion 0 créditos o video IA en nube bajo demanda),
  con mastering vocal LUFS y Puerta Humana 3 obligatoria antes de renderizar.
---

# Skill `{{SKILL_PREFIX}}-produccion` — Edición, Animación, Audio Mastering y Carruseles PNG

Ejecuta la producción técnica de cada pieza priorizando **0 tokens / 100% local**, respetando la **Regla #1 (`raw/` solo lectura)** y la **🛑 Puerta Humana 3** antes de cualquier render final.

## 🛑 PUERTA HUMANA 3 (OBLIGATORIA ANTES DE RENDERIZAR)

1. Revisar `campaigns/<slug>/05_style_spec.json` (paleta confirmada para esta cuenta/marca), `audio/sfx/`, `audio/music/` y `assets/`. Si no existe paleta confirmada para el proyecto, confirmarla primero con el usuario (`{{SKILL_PREFIX}}-estilo`).
2. Presentar una **tabla de Plan Visual y Audio** por pieza (tiempo, texto/frase, gráfico/escena/zoom, motor Remotion/HyperFrames/FFmpeg, SFX a `-18 dB`, música con ducking opcional y preset de red social).
3. Si alguna pieza usa **Ruta C en nube**, informar explícitamente el costo estimado en créditos antes de ejecutar nada.
4. **DETENERSE** hasta recibir **`Aprobado`** (y confirmar si desea MP4 final en `out/` y/o FCPXML en `xml/`). Al aprobar, marcar `gates.gate_3_visual_plan_prerender.status = "approved"` en `campaign.json`.

---

## Ejecución por Ruta (tras recibir `"Aprobado"`)

Todos los comandos se ejecutan desde `{{STUDIO_DIR}}\`:

### Ruta A — Grabado Real / Híbrido (`A_real_hybrid`, 0 créditos)
1. Aplicar cortes aprobados sin tocar `raw/`:
   ```powershell
   uv run scripts/clean_cuts.py apply "transcript/<nombre>_cuts.json"
   ```
2. Según complejidad visual:
   - **Edición compuesta en Remotion** (`SubtitledCut` con subtítulos palabra-por-palabra, tarjetas paso, zooms y paleta del proyecto `--brand`):
     ```powershell
     uv run scripts/remotion_render.py video --composition SubtitledCut --props "campaigns/<slug>/props_<piece>.json" --brand "campaigns/<slug>/05_style_spec.json" --out "campaigns/<slug>/out/<piece>_raw.mp4"
     ```
   - **Overlays cortos ligeros en HyperFrames + ensamblado FFmpeg**:
     ```powershell
     uv run scripts/export_mp4.py render --plan "transcript/<nombre>_visual_plan.json" --render-hyperframes --low-memory-hf
     ```
   - **Opción XML para Final Cut Pro**:
     ```powershell
     uv run scripts/export_fcpxml.py "transcript/<nombre>_cuts.json" --plan "transcript/<nombre>_visual_plan.json"
     ```

### Ruta B — Motion Graphics, Faceless y Carruseles PNG (`B_motion_local`, 0 créditos)
- **Voz en off local en CPU (si no hay voz grabada)**:
  ```powershell
  uv run scripts/tts_local.py --file "campaigns/<slug>/04_scripts/<piece>_voice.txt" --voice es_AR-daniela-high --out "campaigns/<slug>/audio/<piece>_voice.wav"
  uv run scripts/transcribe.py "campaigns/<slug>/audio/<piece>_voice.wav" --out-dir "campaigns/<slug>/transcript"
  ```
- **Video Motion Graphics en Remotion** (`MotionExplainer`, dual `16:9` o `9:16` con paleta `--brand`):
  ```powershell
  uv run scripts/remotion_render.py video --composition MotionExplainer --props "campaigns/<slug>/props_<piece>.json" --brand "campaigns/<slug>/05_style_spec.json" --out "campaigns/<slug>/out/<piece>_raw.mp4"
  ```
- **Carruseles exclusivamente en archivos PNG** (`1080×1350` 4:5 o `1080×1920` 9:16 — sin PDF):
  ```powershell
  uv run scripts/remotion_render.py carousel --slides "campaigns/<slug>/slides_<piece>.json" --brand "campaigns/<slug>/05_style_spec.json" --out-dir "campaigns/<slug>/out/<piece>_carousel_png"
  ```

### Ruta C — Storyboard Animado (`C_animated_25d` o `C_animated_cloud`)
- **Modo 0 créditos (por defecto)**: animar keyframes con cámara 2.5D / Ken Burns y subtítulos en Remotion:
  ```powershell
  uv run scripts/remotion_render.py video --composition Storyboard25D --props "campaigns/<slug>/props_<piece>.json" --brand "campaigns/<slug>/05_style_spec.json" --out "campaigns/<slug>/out/<piece>_raw.mp4"
  ```
- **Modo nube bajo demanda**: solo con aprobación explícita de créditos, generar clips en Google Flow / Kling / Seedance y ensamblarlos con FFmpeg.

---

## Mastering de Audio y Presets Finales por Red Social (Obligatorio en Videos)

1. Aplicar mastering vocal LUFS (`-14 LUFS` YouTube/Shorts, `-16 LUFS` Reels/TikTok) y ducking de música si aplica:
   ```powershell
   uv run scripts/audio_master.py "campaigns/<slug>/out/<piece>_raw.mp4" --platform reels_9x16 --out "campaigns/<slug>/out/<piece>_master.mp4"
   ```
2. Exportar con el preset técnico exacto de la plataforma (`youtube_16x9`, `shorts_9x16`, `reels_9x16`, `tiktok_9x16`):
   ```powershell
   uv run scripts/social_export.py preset "campaigns/<slug>/out/<piece>_master.mp4" --platform reels_9x16 --out "campaigns/<slug>/out/<piece>_final.mp4"
   ```
3. Pasar inmediatamente el archivo final a **`{{SKILL_PREFIX}}-qa`** antes de darlo por listo.
