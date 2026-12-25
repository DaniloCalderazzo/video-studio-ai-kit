---
name: {{SKILL_PREFIX}}-packaging
description: >-
  Empaquetado profesional para publicación en redes sociales: variantes de
  título optimizadas para CTR, miniaturas y portadas PNG locales renderizadas
  con Remotion still (1280x720 YouTube y 1080x1920 Reels/Shorts), descripciones
  SEO, capítulos con timestamps y copy por plataforma. Activar tras superar QA
  o cuando el usuario pida títulos, miniaturas o textos de publicación.
---

# Skill `{{SKILL_PREFIX}}-packaging` — Títulos, Miniaturas PNG y Copy de Publicación

Prepara todo lo necesario para maximizar clics (CTR), guardados y descubrimiento en cada plataforma usando recursos 100% locales.

## Procedimiento

1. Leer `campaign.json`, los guiones finales, las transcripciones (`*_words.json`) y `knowledge/playbooks.md`.
2. **Títulos y ganchos de portada**:
   - Proponer **3–5 variantes de título** (curiosidad, beneficio directo, contraintuitivo, paso a paso) destacando 1 recomendación principal.
   - Redactar textos ultra-cortos para miniatura (`2–5 palabras` máximo, sin repetir literalmente el título).
3. **Generar miniaturas / portadas en PNG** localmente con Remotion (`ThumbnailCover`, `1280×720` para YouTube `16:9` y/o `1080×1920` para Reels/Shorts `9:16`) aplicando siempre la paleta confirmada del proyecto (`--brand`):
   ```powershell
   cd "{{STUDIO_DIR}}"
   uv run scripts/remotion_render.py still --composition ThumbnailCover --props "campaigns/<slug>/08_packaging/<piece>_thumb.json" --brand "campaigns/<slug>/05_style_spec.json" --out "campaigns/<slug>/08_packaging/<piece>_thumb.png"
   ```
   Inspeccionar cada PNG generado con `read_file` para verificar legibilidad en tamaño pequeño y fidelidad a la marca/paleta aprobada del proyecto.
4. **Redactar `campaigns/<slug>/08_packaging/<piece>_publish.md`** con:
   - Títulos propuestos + texto de portada.
   - Descripción optimizada (primeras 2 líneas con gancho + palabras clave naturales).
   - Capítulos con timestamps reales (`00:00 ...`) para YouTube `16:9`.
   - Copy corto para Reels/TikTok/Carrusel PNG + 5–8 hashtags curados (sin spam).
5. Actualizar `campaign.json` y entregar enlaces clicables a todas las miniaturas PNG y textos listos para copiar y pegar.
