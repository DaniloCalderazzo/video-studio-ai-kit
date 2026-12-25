---
name: {{SKILL_PREFIX}}-estilo
description: >-
  Definición y selección de identidad visual y paleta de colores por cuenta,
  marca o proyecto en modo 100% offline. Revisa marcas guardadas en
  {{STUDIO_NAME}}/style/brands/, recomienda o confirma siempre los colores según el
  proyecto/cuenta (sin imponer una paleta fija), guarda perfiles reutilizables
  y aplica reglas duales 16:9, 9:16 y 4:5 con respiro dentro de zonas seguras.
  Activar cuando haya que definir, elegir, adaptar o validar la identidad visual
  y paleta de colores de una campaña o cuenta.
---

# Skill `{{SKILL_PREFIX}}-estilo` — Identidad Visual y Paleta Multi-Marca (100% Offline)

No todos los videos pertenecen a la misma cuenta o marca. Esta skill **nunca asume automáticamente los mismos colores**: siempre revisa las marcas existentes, **recomienda o confirma la paleta adecuada según el proyecto/cuenta**, y deja los tokens listos para Remotion e HyperFrames sin dependencias de internet.

## Catálogo de Marcas Locales (`{{STUDIO_NAME}}/style/brands/`)

- Perfil base existente: `{{STUDIO_DIR}}\style\brands\default_organic.json` (*Olive Branch `#435F3A` + Terracotta Clay `#A84F2A` + Sunlit Oat `#D7C3A1`*).
- Plantilla para nuevas cuentas/marcas: `{{STUDIO_DIR}}\style\brands\_template_brand.json`.
- Recursos tipográficos y visuales 100% locales: `style/fonts/` (`Plus Jakarta Sans`, `Fraunces` cursiva, `IBM Plex Mono`), `style/vendor/gsap/` y `style/vendor/icons/`.

## Procedimiento Obligatorio por Proyecto

1. **Inspeccionar marcas guardadas**:
   - Listar los archivos JSON en `{{STUDIO_DIR}}\style\brands\` (excluyendo `_template_brand.json`).
2. **Recomendar y confirmar la paleta con el usuario (OBLIGATORIO)**:
   - Si el usuario ya nombró una cuenta guardada en `style/brands/<cuenta>.json`, confirmar si desea usar esa paleta o ajustar algún acento para esta campaña.
   - Si es un proyecto/cuenta nueva o sin marca especificada, **recomendar 2–3 opciones de paleta concretas** adaptadas al nicho, emoción y audiencia del proyecto (incluyendo `default_organic` como opción si encaja, más 1–2 paletas nuevas a medida con hexes de fondo principal, fondo profundo, acento fuerte, secundario, panel claro, texto claro y colores prohibidos) y **pedir confirmación antes de continuar**.
3. **Guardar perfil de marca y especificación de campaña**:
   - Si el usuario aprueba una paleta para una cuenta/marca nueva, ofrecer guardarla en `{{STUDIO_DIR}}\style\brands\<brand_id>.json` para reutilizarla en futuros videos de esa cuenta.
   - Guardar `campaigns/<slug>/05_style_spec.json` con la paleta confirmada (`palette` compatible con `remotion_render.py --brand` y `theme.tsx`), `handle`, tipografías locales, estilo de fondos y colores a evitar.
4. **Reglas técnicas fijas de calidad (aplican a cualquier marca)**:
   - **Cero URLs externas (`https://...`)** en composiciones Remotion o HyperFrames.
   - **Respiro dentro de zonas seguras**: dejar espacio interno cómodo respecto al borde de la zona segura (`9:16`: `top >= 272px`, `bottom >= 420px`, `left >= 104px`, `right >= 184px`; `16:9`: `top >= 92px`, `bottom >= 112px`, lados `>= 116px`; `4:5`: `>= 84px`).
   - **Soporte dual obligatorio**: cualquier gráfico o plantilla nueva debe funcionar en `16:9` y `9:16`.
5. Actualizar `campaign.json` (`style.brand_id` y `style.override_path = "05_style_spec.json"`) y pasar a **`{{SKILL_PREFIX}}-storyboard`**.
