---
name: {{SKILL_PREFIX}}-aprendizaje
description: >-
  Análisis de resultados post-publicación y aprendizaje continuo: registra
  métricas manuales o CSV de YouTube Studio, Reels y TikTok en
  knowledge/metrics_log.jsonl, evalúa qué ganchos, formatos y ritmos ganaron
  y actualiza knowledge/playbooks.md para mejorar automáticamente futuras
  campañas. Activar cuando el usuario comparta métricas o resultados de videos publicados.
---

# Skill `{{SKILL_PREFIX}}-aprendizaje` — Analítica Post-Publicación y Memoria Evolutiva

Cierra el ciclo del sistema convirtiendo las métricas reales de cada video o carrusel en **reglas concretas** que mejoran automáticamente las próximas campañas.

## Procedimiento

1. **Ingestar resultados reales** (pegados por el usuario o mediante CSV de YouTube Studio / TikTok / Instagram):
   - Registro individual:
     ```powershell
     cd "{{STUDIO_DIR}}"
     uv run scripts/learn_metrics.py log --campaign "<slug>" --piece "<p01>" --title "<título>" --platform reels_9x16 --orientation 9:16 --route A_real_hybrid --hook "<tipo_gancho>" --duration 25 --views 12000 --retention-3s 76 --avg-retention 62 --likes 840 --saves 310 --shares 145 --comments 38 --notes "<observación>"
     ```
   - O importación masiva desde CSV:
     ```powershell
     uv run scripts/learn_metrics.py import-csv "<archivo.csv>" --campaign "<slug>" --platform youtube_16x9 --orientation 16:9
     ```
2. **Calcular estadísticas acumuladas**:
   ```powershell
   uv run scripts/learn_metrics.py summary
   ```
3. **Diagnóstico comparado contra hipótesis**:
   - Contrastar las métricas contra la hipótesis guardada en `campaigns/<slug>/campaign.json`:
     - **Retención 0–3 s baja (< 65% en cortos) o CTR bajo (< 4% en YouTube)**: falla de gancho / miniatura / título → ajustar en `{{SKILL_PREFIX}}-guion` y `{{SKILL_PREFIX}}-packaging`.
     - **Caída brusca en la mitad del video**: falla de ritmo o falta de reenganche visual → ajustar cadencia en `{{SKILL_PREFIX}}-storyboard` y `{{SKILL_PREFIX}}-produccion`.
     - **Alta retención pero pocos guardados/compartidos**: contenido entretenido pero poco accionable → reforzar estructura guardable / carruseles PNG complementarios.
4. **Actualizar `{{STUDIO_DIR}}\knowledge\playbooks.md`**:
   - Promover los patrones ganadores confirmados con evidencia numérica (gancho, formato, duración, estilo).
   - Registrar patrones descartados para no repetir errores en campañas futuras.
5. Presentar al usuario un resumen breve con **3 decisiones concretas** para aplicar en la próxima campaña.
