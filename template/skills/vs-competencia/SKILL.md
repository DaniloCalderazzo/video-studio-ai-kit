---
name: {{SKILL_PREFIX}}-competencia
description: >-
  Análisis profundo y local-first de videos virales de la competencia en
  YouTube, YouTube Shorts, Instagram Reels y TikTok usando yt-dlp, FFmpeg y
  faster-whisper. Activar cuando el usuario pida revisar videos de un tema,
  analizar la competencia o extraer patrones de ganchos y retención de videos virales.
---

# Skill `{{SKILL_PREFIX}}-competencia` — Ingeniería Inversa de Videos Virales

Disecciona los videos con mejor rendimiento de un tema para extraer **patrones replicables** (ganchos 0–3 s, ritmo de cortes, estructura narrativa y recursos visuales) sin gastar tokens innecesarios.

## Procedimiento

1. **Recolectar referentes** (desde `01_yt_search.json` o URLs entregadas por el usuario de YouTube, Shorts, Reels o TikTok):
   ```powershell
   cd "{{STUDIO_DIR}}"
   uv run scripts/competitor_fetch.py analyze "<url1>" "<url2>" "<url3>" --out-dir "campaigns/<slug>/02_refs" --extract-frames
   ```
   - Si una plataforma bloquea la extracción automática por login/anti-bot, usar el subagente `browser` solo para explorar el feed o pedir al usuario el enlace/archivo descargado (nunca eludir CAPTCHAs ni login).
   - Si un referente no tiene subtítulos descargables y es clave, transcribir su audio localmente con `uv run scripts/transcribe.py` (guardando fuera de `raw/`).
2. **Inspección visual de los primeros 5 segundos**:
   - Abrir los `*_hook_5s.jpg` generados con `read_file` para analizar encuadre, texto en pantalla, movimiento inicial y claridad visual del gancho.
3. **Disección estructurada por referente** en `campaigns/<slug>/02_competitor_analysis.md`:
   - **Métricas de señal**: vistas, ratio vistas/suscriptores (`outlier score`), `like_rate_pct`, duración y orientación (`16:9` / `9:16`).
   - **Gancho (0–3 s)**: verbal + visual + promesa implícita.
   - **Ritmo de edición**: `avg_sec_per_cut`, cambios de plano, zooms, gráficos o B-roll.
   - **Estructura narrativa**: cómo mantiene la tensión hasta el cierre y qué CTA usa.
   - **Síntesis accionable**: 3–5 patrones que SÍ conviene adoptar (adaptados a tu estilo `{{STUDIO_NAME}}/style/`) y 3 errores/clichés de la competencia que debemos evitar.
4. Actualizar `campaign.json` y entregar el pase a **`{{SKILL_PREFIX}}-estrategia`**.
