# AGENTS.md — Contrato Obligatorio del Estudio de Video Local (`{{STUDIO_NAME}}`)

Este documento define las reglas estrictas que **cualquier agente de IA debe cumplir sin excepción** al trabajar en este estudio.

---

## REGLA #1 (INQUEBRANTABLE): Protección absoluta de `raw/`

- **NUNCA** modificar, sobrescribir, renombrar, mover, eliminar ni recodificar archivos dentro de `raw/`.
- La carpeta `raw/` es estrictamente de **solo lectura**.
- Todo archivo temporal, corte limpio, render, carrusel PNG o auditoría debe crearse en directorios temporales del sistema o en carpetas autorizadas (`campaigns/`, `transcript/`, `assets/`, `xml/`, `out/`), jamás dentro de `raw/`.

---

## Estructura del Estudio (`{{STUDIO_NAME}}` + Runtime Externo)

| Carpeta | Propósito |
| --- | --- |
| `raw/` | Videos originales (**solo lectura**, intocables). |
| `campaigns/` | Campañas completas gestionadas con la suite global `{{SKILL_PREFIX}}-*` (`campaign.json`, investigación, competencia, guiones, storyboards, packaging, QA). |
| `knowledge/` | Memoria evolutiva (`playbooks.md`, `metrics_log.jsonl`, `platform_specs.json`). |
| `transcript/` | Transcripciones con timestamps por palabra (`*_words.json`), cortes (`*_cuts.json`), timelines limpios y planes visuales. |
| `assets/` | Recursos visuales, capturas, renders cortos y gráficos en formato dual (`16:9` y `9:16`). |
| `audio/sfx/` | Efectos de sonido (aplicados siempre a volumen suave, `-18 dB` por defecto). |
| `audio/music/` | Música de fondo opcional para mezcla con *sidechain ducking* automático (`audio_master.py`). |
| `remotion_src/` | Código fuente liviano de composiciones **Remotion** (`SubtitledCut`, `MotionExplainer`, `Storyboard25D`, `CarouselSlide` en PNG, `ThumbnailCover` en PNG). |
| `scripts/` | Scripts locales 0-tokens ejecutables con `uv run`. |
| `style/` | Sistema de Diseño Visual 100% offline (`style.md`, `tokens.css`, `tokens.json`, `brands/` para múltiples cuentas/marcas, `fonts/`, `vendor/gsap/`, `vendor/icons/`, `templates/`). |
| `xml/` | Exportaciones FCPXML v1.10 para Final Cut Pro. |
| `out/` | Renders limpios (`*_clean.mp4`), entregas finales (`*_final.mp4`) y carruseles PNG. |
| `{{RUNTIME_DIR}}\` | Runtime pesado fuera del workspace (`remotion\node_modules` y modelos `tts\voices` de Piper en español). |

---

## Autodetección de Formato (`16:9` vs `9:16`) y Sistema de Diseño Visual (`style/`)

- **Detecta automáticamente** si el video es **horizontal (`16:9`)** o **vertical (`9:16`)** mediante `ffprobe` (contemplando metadatos de rotación). **NO preguntes al usuario** si el video es horizontal o vertical: aplica automáticamente las reglas de `style/style.md`, `style/tokens.css` y `style/tokens.json`.
- **Paleta dinámica multi-marca (OBLIGATORIO confirmar por proyecto)**:
  - **NO imponer automáticamente la misma paleta** en todos los videos (distintos proyectos pueden ser para distintas cuentas o marcas).
  - Revisar las marcas guardadas en `style/brands/` (incluida la marca base orgánica `default_organic.json`: Olive Branch `#435F3A`, Terracotta Clay `#A84F2A`, Sunlit Oat `#D7C3A1`) y **recomendar o confirmar siempre los colores con el usuario según la cuenta/marca y el tema** antes de producir.
  - Guardar perfiles reutilizables de nuevas cuentas en `style/brands/<cuenta>.json` y pasarlos a Remotion con `--brand` (o sobrescribiendo variables CSS en HyperFrames).
- **Colores a evitar por defecto (salvo que una marca los exija explícitamente)**: morados/magentas/cianes neón IA genéricos, blanco puro `#FFFFFF`, negro puro `#000000` y fosforitos saturados.
- **Recursos 100% locales (cero internet al renderizar)**: fuentes locales (`Plus Jakarta Sans`, `Fraunces` cursiva, `IBM Plex Mono` desde `style/fonts/`), GSAP local (`style/vendor/gsap/gsap.min.js`) e iconos Lucide locales (`style/vendor/icons/`). **Prohibido enlazar CDNs externos (`https://...`).**
- **Dos estilos de fondo**: Composición Bicolor Revista (gráficos conceptuales y carruseles PNG) y Escenario Oliva Profundo con ventana enmarcada en Sunlit Oat (capturas/demos).
- **Subtítulos y tarjetas**: Píldoras Sólidas de Alto Contraste (Oliva Profundo + borde Sunlit Oat + palabra activa/icono en Terracotta Clay).
- **Adaptación automática en Vertical (`9:16` — Reels / Shorts / TikTok)**:
  - Bloques apilados de **arriba hacia abajo**, menos texto (máx. 6–8 palabras por tarjeta y 2–3 palabras por golpe de subtítulo) y ritmo ágil (`4–7 s` por apoyo visual).
  - Márgenes seguros estrictos con respiro interno: `top >= 272px` (límite UI `240px`), `bottom >= 420px` (límite UI `390px`), `left >= 104px` (límite `72px`), `right >= 184px` (límite UI `156px`).
- **Carruseles exclusivamente en PNG**: siempre generar archivos numerados `slide_01.png`, `slide_02.png`, ... (`1080×1350` 4:5 o `1080×1920` 9:16) listos para subir a redes (**nunca PDF**).
- **Regla de Creación en Formato Dual (OBLIGATORIA)**: cualquier gráfico, tarjeta o composición nueva creada para un video debe generarse siempre en **ambos formatos** (`16:9` y `9:16`), y luego renderizar la variante que corresponda al video actual.

---

## Dos Modos de Operación con Pausas Humanas Obligatorias

### Modo 1 — Campaña Profesional Completa (Suite de 12 Skills `{{SKILL_PREFIX}}-*`)
Cuando el usuario inicie una campaña desde un tema o idea (`{{SKILL_PREFIX}}-studio`), seguir la cadena modular con **3 Puertas Humanas obligatorias**:
1. `{{SKILL_PREFIX}}-investigacion` → `{{SKILL_PREFIX}}-competencia` (`competitor_fetch.py`) → `{{SKILL_PREFIX}}-estrategia` → **🛑 PUERTA 1 (Estrategia y Escala)** — esperar `"Aprobado"`.
2. `{{SKILL_PREFIX}}-guion` → `{{SKILL_PREFIX}}-estilo` → `{{SKILL_PREFIX}}-storyboard` → **🛑 PUERTA 2 (Guion y Storyboard)** — esperar `"Aprobado"`.
3. `{{SKILL_PREFIX}}-produccion` (Plan Visual + Rutas A/B/C) → **🛑 PUERTA 3 (Plan Visual antes de renderizar)** — esperar `"Aprobado"` y confirmar entrega (`out/*.mp4`, `xml/*.fcpxml`, `carousel_png/slide_*.png`).
4. `{{SKILL_PREFIX}}-qa` (`qa_audit.py` + inspección visual de zonas seguras) → `{{SKILL_PREFIX}}-packaging` (títulos + miniaturas PNG con Remotion `still`) → `{{SKILL_PREFIX}}-repurpose` (largo `16:9` → cortos `9:16` + carrusel PNG) → `{{SKILL_PREFIX}}-aprendizaje` (`learn_metrics.py` → actualiza `knowledge/playbooks.md`).

### Modo 2 — Edición Directa de Video en `raw/` (Flujo Rápido de 2 Etapas)
Cuando el usuario pida directamente `"Edita raw/<video>"`:
1. **Etapa 1 (Corte limpio)**:
   - Ejecutar `uv run scripts/transcribe.py "raw/<video>"` y `uv run scripts/clean_cuts.py propose "raw/<video>"`.
   - Proponer limpieza de silencios, muletillas, tomas repetidas y marcadores.
   - **🛑 PAUSA 1 (OBLIGATORIA)**: detenerse mostrando el guion limpio hasta recibir **`Aprobado`**.
   - Tras `"Aprobado"`, aplicar con `uv run scripts/clean_cuts.py apply "transcript/<nombre>_cuts.json"`.
2. **Etapa 2 (`"Agrega la edición"`)**:
   - Revisar corte limpio, `style/`, `audio/sfx/`, `audio/music/` y `assets/`.
   - Presentar la tabla de **Plan Visual** (tiempo, gráfico/texto/zoom, motor Remotion o HyperFrames, assets opcionales, SFX).
   - **🛑 PAUSA 2 (OBLIGATORIA)**: detenerse hasta recibir **`Aprobado`** antes de renderizar.
   - Tras `"Aprobado"`, preguntar (o seguir indicación) si prefiere entrega en `out/` (`export_mp4.py` o `remotion_render.py` + `audio_master.py` + `social_export.py`) o XML básico en `xml/` (`export_fcpxml.py`), y pasar siempre `qa_audit.py` antes de cerrar.

---

## Reglas Técnicas de Herramientas Locales (0 Tokens)

- **Stack Híbrido Especializado**:
  - **FFmpeg (`scripts/clean_cuts.py`, `export_mp4.py`, `audio_master.py`, `social_export.py`, `qa_audit.py`)**: cortes limpios, mastering vocal LUFS (`-14 LUFS` YouTube/Shorts, `-16 LUFS` Reels/TikTok, True Peak `<= -1 dBTP`), ducking de música, SFX suaves (`-18 dB`), presets sociales y auditoría QA.
  - **Remotion (`scripts/remotion_render.py`)**: motor principal de edición por código (subtítulos sincronizados, motion graphics, animación 2.5D de storyboards a 0 créditos, carruseles en PNG y miniaturas PNG).
  - **HyperFrames CLI**: reservado únicamente para overlays HTML/GSAP cortos ligeros o Shorts breves.
  - **Piper TTS (`scripts/tts_local.py`)**: voz en off en español 100% local en CPU (`es_AR-daniela-high`, `es_MX-claude-high`) para videos faceless o maquetas.
  - **Video IA generativo en nube**: solo bajo demanda explícita en Ruta C cuando se necesite movimiento físico realista de personajes y previa aprobación del gasto de créditos.
