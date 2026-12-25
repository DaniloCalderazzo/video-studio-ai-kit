---
name: {{SKILL_PREFIX}}-qa
description: >-
  Auditoría técnica y visual de control de calidad en local (0 tokens) para
  detectar fallas o mejoras en videos y carruseles PNG antes de publicar:
  verifica audio LUFS, True Peak, silencios muertos, especificaciones de red,
  zonas seguras 9:16/16:9, gancho inicial y legibilidad. Activar tras renderizar
  un video o cuando el usuario pida analizar un video hecho buscando fallas o mejoras.
---

# Skill `{{SKILL_PREFIX}}-qa` — Control de Calidad y Detección de Mejoras Pre-Publicación

Audita cualquier video terminado (propio o externo) con métricas objetivas locales e inspección visual real para atrapar errores **antes de publicar**.

## Procedimiento

1. **Ejecutar auditoría técnica y hoja de zonas seguras en local (0 tokens)**:
   ```powershell
   cd "{{STUDIO_DIR}}"
   uv run scripts/qa_audit.py "<ruta_al_video.mp4>" --platform auto --out-dir "campaigns/<slug>/10_qa"
   ```
   *(Especificar `--platform youtube_16x9`, `shorts_9x16`, `reels_9x16` o `tiktok_9x16` cuando se conozca la red destino.)*
2. **Inspección visual obligatoria**:
   - Leer `<nombre>_qa_report.json` y abrir `<nombre>_qa_safezone_sheet.jpg` con `read_file`.
   - Comprobar visualmente sobre la malla de zonas seguras:
     - ¿El gancho de los primeros 2–3 segundos es visualmente claro e inmediato?
     - ¿Algún texto, subtítulo o tarjeta invade las zonas sombreadas en terracota (UI de Reels/Shorts/TikTok o bordes)?
     - ¿Las fuentes locales, la paleta de `style/` y las transparencias se renderizaron sin cajas negras ni artefactos?
     - ¿El ritmo visual evita planos estáticos largos sin apoyo?
   - Si hay carruseles PNG (`slide_*.png`), abrirlos con `read_file` para comprobar contraste, ortografía, márgenes y ausencia de textos cortados.
3. **Emitir veredicto accionable (`PASS` / `FIX REQUERIDO`)**:
   - Listar **Fallas críticas** (ej. clipping > `-0.5 dBTP`, texto tapado por UI, desincronización de subtítulos, códec incompatible) con corrección exacta.
   - Listar **Mejoras de alto impacto** (ej. recortar 0.5 s de arranque lento, subir contraste de palabra clave, añadir SFX suave o zoom de énfasis).
4. Si hay fallas críticas, proponer corregirlas de inmediato con `audio_master.py` / `remotion_render.py` / `export_mp4.py` y re-auditar hasta lograr `PASS`.
