# Sistema de Diseño Visual — {{STUDIO_NAME}} (`style/`)

Esta es la identidad visual oficial y obligatoria de todos los videos del proyecto. Todos los recursos (fuentes, GSAP e iconos SVG) viven **100% en local dentro de `style/`** para garantizar renders deterministas sin depender de internet.

---

## 1. Paleta de Colores (Orgánica Editorial)

| Rol | Nombre | Hex | Uso principal |
| --- | --- | --- | --- |
| **Fondo principal** | Olive Branch | `#435F3A` | Base narrativa, bloque principal de composiciones conceptuales, resplandor ambiental |
| **Acento fuerte** | Terracotta Clay | `#A84F2A` | Palabra activa en subtítulos, etiquetas/badges, icono destacado, énfasis visual |
| **Secundario** | Sunlit Oat | `#D7C3A1` | Bordes finos, énfasis secundario, detalles gráficos y conectores |
| **Fondo profundo / cápsulas** | Oliva Profundo | `#1E2D1A` | Escenario de capturas de pantalla, píldoras de subtítulos y tarjetas lower-third |
| **Panel claro revista** | Avena Clara | `#EFE5D3` | Panel complementario en gráficos conceptuales bicolor |
| **Texto claro** | Pergamino Cálido | `#F4EDE1` | Texto principal sobre fondos oliva/terracotta (**reemplaza `#FFFFFF`**) |
| **Sombra orgánica** | Sombra Oliva | `#141F11` | Sombras suaves y profundidad (**reemplaza `#000000`**) |

### Colores ESTRICTAMENTE PROHIBIDOS
- **NO** usar morados, magentas, cianes ni degradados neón de IA genérica (`#8B5CF6`, `#00FFFF`, `#FF00FF`, etc.).
- **NO** usar blanco puro (`#FFFFFF`) ni negro puro (`#000000`) — usar siempre Pergamino Cálido (`#F4EDE1`) y Oliva Profundo/Sombra (`#1E2D1A` / `#141F11`).
- **NO** usar azules corporativos fríos (`#0066FF`, `#2563EB`, etc.).
- **NO** usar amarillos/verdes fosforito ni rojos saturados tipo semáforo (`#FF0000`, `#00FF00`, `#FFFF00`).

---

## 2. Tipografía Local (`style/fonts/`)

Instalada en local (WOFF2 para HyperFrames en `style/fonts/` y TrueType `.ttf` instalados en Windows en `style/fonts/ttf/`). **Nunca cargar fuentes desde Google Fonts CDN.**

| Rol | Fuente | Pesos / Estilo | Uso |
| --- | --- | --- | --- |
| **Principal** | `Plus Jakarta Sans` | `400, 500, 600, 700, 800` | Titulares, cuerpo de tarjetas, subtítulos |
| **Palabra clave** | `Fraunces` | `600, 700` (*Italic*) | 1–2 palabras clave por titular en cursiva editorial cálida |
| **Etiquetas** | `IBM Plex Mono` | `400, 500, 600` (Uppercase) | Badges, números de paso (`PASO 01`), categorías, marcas de tiempo |

---

## 3. Los Dos Estilos de Fondo

### Fondo #1 — Gráficos Conceptuales y Diagramas (*Composición Bicolor Revista*)
- Lienzo dividido entre **Olive Branch (`#435F3A`)** y un **panel claro Avena/Sunlit Oat (`#EFE5D3` / `#D7C3A1`)**, con detalles, conectores y etiquetas en **Terracotta Clay (`#A84F2A`)**.
- **En `16:9` (Horizontal)**: división izquierda/derecha (`44%` columna narrativa en Olive Branch + `56%` panel visual/diagrama en Avena Clara).
- **En `9:16` (Vertical)**: **apilado de arriba abajo** (bloque superior compacto en Olive Branch con titular breve + bloque inferior en Avena Clara con máximo 2–3 puntos clave cortos).

### Fondo #2 — Capturas de Pantalla y Demos (*Escenario Oliva Profundo*)
- Fondo en **Oliva Profundo (`#1E2D1A`)** con resplandor ambiental sutil en **Olive Branch (`#435F3A`)**.
- Captura flotante dentro de una ventana limpia de esquinas redondeadas (`22px`), borde fino **Sunlit Oat (`#D7C3A1`)**, sombra orgánica profunda (`#141F11`) y etiqueta/badge superior en **Terracotta Clay (`#A84F2A`)**.
- **En `16:9`**: ventana apaisada protagonista con cabecera contextual arriba.
- **En `9:16`**: cabecera ultra-compacta arriba + captura/recorte vertical centrado debajo dentro de la zona segura.

---

## 4. Ritmo Visual, Subtítulos y Tarjetas

### Ritmo: *Equilibrado Editorial*
- **Horizontal `16:9` (YouTube / tutoriales)**:
  - Apoyo visual o zoom suave (`1.08x–1.12x`) cada **`12–20` segundos**.
  - Duración de gráficos cortos: **`4–7` segundos**.
  - Animaciones GSAP fluidas y orgánicas: `0.45–0.65 s` con `ease: "power3.out"`.
- **Vertical `9:16` (Reels / Shorts / TikTok)**:
  - Apoyo visual o zoom suave (`1.08x–1.14x`) cada **`4–7` segundos**.
  - Duración de gráficos cortos: **`2.5–4.5` segundos**.
  - Menos texto: máximo **6–8 palabras** en titulares/tarjetas y **2–3 palabras** por golpe de subtítulo.
  - Animaciones GSAP: `0.35–0.50 s` con `ease: "power3.out"`.
- **SFX (`audio/sfx/`)**: siempre a volumen suave (`-18 dB` por defecto, rango `-22 dB` a `-14 dB`), sincronizados con entradas de tarjetas o cambios de concepto.

### Subtítulos y Tarjetas: *Píldoras Sólidas de Alto Contraste*
- **Subtítulos**: cápsula sólida en **Oliva Profundo (`#1E2D1A`)** con borde fino **Sunlit Oat (`#D7C3A1`)**, texto en **Pergamino Cálido (`#F4EDE1`)** (`Plus Jakarta Sans` Bold) y **palabra activa destacada en bloque Terracotta Clay (`#A84F2A`)**.
- **Tarjetas / Lower thirds**: formato **píldora redondeada** (`border-radius: 999px` o cápsula generosa) en Oliva Profundo con borde Sunlit Oat, círculo de icono destacado en **Terracotta Clay** (`style/vendor/icons/`), etiqueta `IBM Plex Mono` y texto breve.

---

## 5. Márgenes Seguros Obligatorios (`16:9` vs `9:16`)

Ningún texto, tarjeta, subtítulo ni elemento clave puede invadir los márgenes prohibidos por la interfaz de YouTube, Reels, Shorts o TikTok:

| Formato | Resolución | Margen Superior | Margen Inferior | Margen Izquierdo | Margen Derecho |
| --- | --- | --- | --- | --- | --- |
| **Horizontal `16:9`** | `1920 × 1080` | `72 px` | `96 px` | `96 px` | `96 px` |
| **Vertical `9:16`** | `1080 × 1920` | **`240 px`** *(barra estado / top UI)* | **`390 px`** *(descripción, audio, barra progreso)* | `72 px` | **`156 px`** *(botones like/comentar/compartir)* |

---

## 6. Recursos Locales y Plantillas Base (`style/`)

- **Tokens compartidos**: `style/tokens.css` y `style/tokens.json`
- **GSAP local**: `style/vendor/gsap/gsap.min.js`
- **Iconos Lucide locales (40 SVG + bundle offline)**: `style/vendor/icons/` y `style/vendor/icons/icons.js`
- **Plantillas HyperFrames (siempre en par dual `16:9` + `9:16`)**:
  - Gráfico conceptual bicolor: `style/templates/conceptual_16x9.html` y `style/templates/conceptual_9x16.html`
  - Captura de pantalla enmarcada: `style/templates/screenshot_16x9.html` y `style/templates/screenshot_9x16.html`
  - Tarjeta / Lower third píldora (fondo transparente): `style/templates/pill_card_16x9.html` y `style/templates/pill_card_9x16.html`
  - Subtítulos píldora alto contraste (fondo transparente): `style/templates/subtitles_16x9.html` y `style/templates/subtitles_9x16.html`

> **Regla de creación de nuevos gráficos:** cualquier gráfico o plantilla nueva creada para un video debe generarse **siempre en ambos formatos** (`<nombre>_16x9.html` y `<nombre>_9x16.html`), enlazando exclusivamente `../tokens.css`, `../vendor/gsap/gsap.min.js` y `../vendor/icons/icons.js` (cero URLs externas).
