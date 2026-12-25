---
name: {{SKILL_PREFIX}}-investigacion
description: >-
  Investigación de temas, tendencias, preguntas reales de audiencia y ángulos
  diferenciados para videos en redes sociales usando búsqueda web y yt-dlp local.
  Activar cuando el usuario pida buscar un tema de video, validar ideas o
  descubrir ángulos con potencial viral antes de analizar la competencia.
---

# Skill `{{SKILL_PREFIX}}-investigacion` — Investigación de Temas y Ángulos

Transforma una idea vaga o nicho en **3 a 5 ángulos concretos de alto potencial**, respaldados por señales reales de búsqueda y demanda.

## Procedimiento

1. **Consultar memoria previa**: leer `{{STUDIO_DIR}}\knowledge\playbooks.md` para detectar temas o enfoques que ya funcionaron bien o mal.
2. **Búsqueda de señales de demanda**:
   - Usar `search_web` para detectar tendencias actuales, dolores frecuentes y preguntas reales de la audiencia sobre el tema.
   - Ejecutar búsqueda local de videos existentes (0 tokens) con `yt-dlp`:
     ```powershell
     cd "{{STUDIO_DIR}}"
     uv run scripts/competitor_fetch.py search "<tema>" --max-results 8 --out "campaigns/<slug>/01_yt_search.json"
     ```
3. **Detectar brechas de oportunidad**:
   - Identificar qué están repitiendo todos (saturado) frente a qué falta explicar mejor, más rápido o con un ángulo contraintuitivo.
4. **Redactar `campaigns/<slug>/01_research.md`** con:
   - Resumen de demanda y subtemas calientes.
   - Tabla comparativa de **3–5 ángulos propuestos** (Ángulo, Dolor/Deseo que ataca, Diferenciador, Potencial `9:16` vs `16:9`).
   - Top 5–8 URLs referentes detectadas listas para pasar a **`{{SKILL_PREFIX}}-competencia`**.
5. Actualizar `campaign.json` y proponer continuar con **`{{SKILL_PREFIX}}-competencia`**.
