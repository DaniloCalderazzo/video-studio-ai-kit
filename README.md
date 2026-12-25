# Video Studio AI Kit

> **Plantilla + instalador interactivo para montar tu propio sistema local-first de edición de video y carruseles PNG con IA** (suite de 12 skills modulares + 11 scripts Python).

Cualquiera puede clonar este repositorio, correr el instalador y responder unas preguntas para generar su propio estudio **100% personalizado** con nombre, prefijo de skills, marca/cuenta inicial, paleta de colores, handle de redes y rutas locales (sin dependencias externas para instalar).

---

## ¿Qué incluye?

### 1. Suite de 12 skills modulares (`<prefijo>-*`)
| Fase | Skill | Propósito |
| --- | --- | --- |
| 0 | `<prefijo>-studio` | Orquestador maestro de campañas y trazabilidad en `campaign.json` |
| 1 | `<prefijo>-investigacion` | Investigación de temas, tendencias y ángulos diferenciados |
| 2 | `<prefijo>-competencia` | Análisis local de videos virales (`competitor_fetch.py`) |
| 3 | `<prefijo>-estrategia` | Formatos ganadores, escala y rutas A/B/C → **🛑 Puerta 1** |
| 4 | `<prefijo>-guion` | Guiones orientados a retención (`9:16`, `16:9`, carrusel PNG) |
| 5 | `<prefijo>-estilo` | Identidad visual y paleta multi-marca (100% offline) |
| 6 | `<prefijo>-storyboard` | Escaleta plano a plano / keyframes / Plan Visual → **🛑 Puerta 2** |
| 7 | `<prefijo>-produccion` | **🛑 Puerta 3** → Remotion / FFmpeg / HyperFrames / TTS local |
| 8 | `<prefijo>-qa` | Auditoría LUFS, silencios y zonas seguras (`qa_audit.py`) |
| 9 | `<prefijo>-packaging` | Títulos CTR, miniaturas PNG, SEO y copy por plataforma |
| 10 | `<prefijo>-repurpose` | Derivación de largo `16:9` → cortos `9:16` + carrusel PNG |
| 11 | `<prefijo>-aprendizaje` | Métricas post-publicación → actualiza `knowledge/playbooks.md` |

### 2. Scripts locales en `template/scripts/` (0 tokens)
- `audio_master.py` — Mastering vocal (LUFS / True Peak).
- `clean_cuts.py` — Limpieza automática de silencios/cortes.
- `competitor_fetch.py` — Descarga/análisis de referencias con `yt-dlp`.
- `export_fcpxml.py` — Exportación de timeline FCPXML.
- `export_mp4.py` — Ensamblado y render MP4 con FFmpeg.
- `learn_metrics.py` — Registro de métricas post-publicación.
- `qa_audit.py` — Control de calidad técnico y zonas seguras.
- `remotion_render.py` — Puente hacia el runtime de Remotion.
- `social_export.py` — Exportación optimizada por plataforma.
- `transcribe.py` — Transcripción local con timestamps (`faster-whisper`).
- `tts_local.py` — Voz en off local en CPU (Piper TTS).

### 3. Instaladores interactivos (cero dependencias)
- `setup.ps1` / `setup.bat` — Windows (PowerShell nativo).
- `setup.py` — Multiplataforma (Windows, macOS y Linux con Python 3).
- `studio.config.example.json` — Ejemplo para instalación no interactiva.

---

## Qué personaliza el instalador

1. **Identidad del estudio:** nombre del estudio, prefijo de skills (`vs`, `vd`, etc.), nombre de tu marca/cuenta principal, handle (`@tu_cuenta`) y nicho/tono visual.
2. **Paleta visual inicial (multi-marca):** 4 presets (*Organic Editorial*, *Editorial Oscuro & Ámbar*, *Tech Cobalto*, *Minimal Mono*) o **colores hex personalizados**, además de colores prohibidos.
3. **Carpetas y seguridad:** ruta destino del estudio, ruta de runtime pesado (fuera de nube/OneDrive si deseas), creación automática de `raw/`, `audio/`, `out/`, `transcript/`, `xml/`, `assets/`, `campaigns/_template/`, `.gitignore` seguro y `git init` opcional.

---

## Cómo usarlo

### Opción A — Windows (doble clic o PowerShell)
```powershell
git clone https://github.com/DaniloCalderazzo/video-studio-ai-kit.git
cd video-studio-ai-kit
.\setup.ps1
```
También puedes hacer doble clic en **`setup.bat`**.

### Opción B — Windows / macOS / Linux (Python 3)
```bash
git clone https://github.com/DaniloCalderazzo/video-studio-ai-kit.git
cd video-studio-ai-kit
python3 setup.py
```

### Opción C — Modo automático con archivo de configuración
Copia `studio.config.example.json` a `mi-estudio.json`, edítalo y corre:
```bash
# Python
python3 setup.py --config mi-estudio.json

# PowerShell
.\setup.ps1 -ConfigPath .\mi-estudio.json
```

---

## Requisitos recomendados para ejecutar el pipeline de video
- **Python 3.10+** y `uv` (para correr los scripts con `uv run`).
- **FFmpeg** y **yt-dlp** en el `PATH`.
- *(Opcional)* **Node.js** + runtime de **Remotion** y modelos de voz **Piper TTS** en la carpeta de runtime que elijas.

---

## Primeros pasos después de instalar

1. Abre la carpeta destino generada en tu agente de IA (por ejemplo, **Antigravity**).
2. Activa `<prefijo>-studio` y cuéntale tu tema o coloca un video grabado en `raw/` (solo lectura).
3. El flujo respeta **3 Puertas Humanas obligatorias** (estrategia, guion/estilo/storyboard y plan visual/costos antes de renderizar).

---

## Seguridad

Este repositorio **no incluye** videos, audios, transcripciones, campañas personales ni credenciales. El `.gitignore` protege `raw/`, `out/`, `audio/`, `transcript/`, `campaigns/`, `.env`, `node_modules/` y archivos de medios pesados.

---

## Licencia

Distribuido bajo licencia [MIT](LICENSE).
