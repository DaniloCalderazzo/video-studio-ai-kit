# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = []
# ///
"""
Puente local entre {{STUDIO_NAME}} y el runtime de Remotion fuera del workspace
({{RUNTIME_DIR_ESCAPED}}\\remotion\\).

Funciones:
- Sincroniza automáticamente `remotion_src/` y `style/fonts/` al runtime local (0 internet).
- Renderiza videos (`SubtitledCut`, `MotionExplainer`, `Storyboard25D`) en `16:9` o `9:16`.
- Renderiza carruseles en archivos PNG numerados (`slide_01.png`, `slide_02.png`, ...) listos
  para subir a redes sociales (`4:5` 1080x1350 o `9:16` 1080x1920) — SIN PDF.
- Renderiza miniaturas y portadas PNG (`1280x720` o `1080x1920`).

Uso:
  uv run scripts/remotion_render.py video --composition MotionExplainer --props props.json --out out/video.mp4
  uv run scripts/remotion_render.py carousel --slides slides.json --out-dir campaigns/demo/carousel_png
  uv run scripts/remotion_render.py still --composition ThumbnailCover --props thumb.json --out campaigns/demo/thumb.png
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = (PROJECT_ROOT / "raw").resolve()
REMOTION_SRC = PROJECT_ROOT / "remotion_src"
STYLE_FONTS = PROJECT_ROOT / "style" / "fonts"
RUNTIME_DIR = Path.home() / ".videoai-runtime" / "remotion"


def ensure_not_inside_raw(path: Path) -> None:
    resolved = path.resolve()
    if resolved == RAW_DIR or RAW_DIR in resolved.parents:
        raise RuntimeError(f"BLOQUEADO POR REGLA #1: No se permite escribir dentro de raw/: {resolved}")


def check_npx() -> str:
    npx = shutil.which("npx.cmd") or shutil.which("npx")
    if not npx:
        raise FileNotFoundError("No se encontró npx en PATH (requiere Node.js >= 22).")
    return npx


def sync_runtime(extra_media: list[Path] | None = None) -> dict[str, str]:
    """Sincroniza remotion_src/ y fuentes locales al runtime fuera del workspace."""
    if not RUNTIME_DIR.exists():
        raise FileNotFoundError(f"No existe el runtime de Remotion en {RUNTIME_DIR}")

    # 1) Copiar src/, tsconfig.json y remotion.config.ts
    dst_src = RUNTIME_DIR / "src"
    if dst_src.exists():
        shutil.rmtree(dst_src)
    shutil.copytree(REMOTION_SRC / "src", dst_src)
    for cfg in ("tsconfig.json", "remotion.config.ts"):
        src_cfg = REMOTION_SRC / cfg
        if src_cfg.exists():
            shutil.copy2(src_cfg, RUNTIME_DIR / cfg)

    # 2) Copiar fuentes .woff2 locales a public/fonts/
    pub_fonts = RUNTIME_DIR / "public" / "fonts"
    pub_fonts.mkdir(parents=True, exist_ok=True)
    for wf in STYLE_FONTS.glob("*.woff2"):
        dst_wf = pub_fonts / wf.name
        if not dst_wf.exists() or wf.stat().st_size != dst_wf.stat().st_size:
            shutil.copy2(wf, dst_wf)

    # 3) Copiar archivos multimedia locales referenciados a public/_media/
    media_map: dict[str, str] = {}
    pub_media = RUNTIME_DIR / "public" / "_media"
    if pub_media.exists():
        shutil.rmtree(pub_media)
    if extra_media:
        pub_media.mkdir(parents=True, exist_ok=True)
        for idx, mpath in enumerate(extra_media, start=1):
            if mpath.exists():
                safe_name = f"m{idx:02d}_{mpath.name}"
                shutil.copy2(mpath, pub_media / safe_name)
                media_map[str(mpath)] = f"_media/{safe_name}"
    return media_map


def rewrite_local_media_in_props(obj: Any, collected: list[Path], base_dir: Path) -> Any:
    """Detecta claves *File en props y prepara su copia a public/_media/ para Remotion."""
    if isinstance(obj, dict):
        out: dict[str, Any] = {}
        for k, v in obj.items():
            if k.endswith("File") and isinstance(v, str) and v and not v.startswith(("http://", "https://", "_media/")):
                cand = Path(v)
                if not cand.is_absolute():
                    cand_proj = (PROJECT_ROOT / v).resolve()
                    cand_rel = (base_dir / v).resolve()
                    cand = cand_proj if cand_proj.exists() else cand_rel
                if cand.exists():
                    collected.append(cand)
                    out[k] = f"__LOCAL_MEDIA__::{cand}"
                else:
                    out[k] = v
            else:
                out[k] = rewrite_local_media_in_props(v, collected, base_dir)
        return out
    if isinstance(obj, list):
        return [rewrite_local_media_in_props(x, collected, base_dir) for x in obj]
    return obj


def apply_media_map(obj: Any, media_map: dict[str, str]) -> Any:
    if isinstance(obj, dict):
        return {k: apply_media_map(v, media_map) for k, v in obj.items()}
    if isinstance(obj, list):
        return [apply_media_map(x, media_map) for x in obj]
    if isinstance(obj, str) and obj.startswith("__LOCAL_MEDIA__::"):
        key = obj.split("__LOCAL_MEDIA__::", 1)[1]
        return media_map.get(key, obj)
    return obj


def load_brand_palette(brand_path: Path | None) -> tuple[dict[str, Any] | None, str | None]:
    """Lee `palette` y `handle` desde un archivo de marca (`style/brands/*.json`) o `05_style_spec.json`."""
    if not brand_path:
        return None, None
    p = brand_path.resolve()
    if not p.exists():
        cand = (PROJECT_ROOT / "style" / "brands" / f"{brand_path.stem}.json").resolve()
        if cand.exists():
            p = cand
        else:
            raise FileNotFoundError(f"No se encontró el archivo de marca/estilo: {brand_path}")
    data = json.loads(p.read_text(encoding="utf-8-sig"))
    pal = data.get("remotion_palette") or data.get("palette")
    handle = data.get("handle")
    return (pal if isinstance(pal, dict) else None), handle


def cmd_video(args: argparse.Namespace) -> int:
    out_path = args.out.resolve()
    ensure_not_inside_raw(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    props_data: dict[str, Any] = {}
    base_dir = PROJECT_ROOT
    if args.props:
        pfile = args.props.resolve()
        props_data = json.loads(pfile.read_text(encoding="utf-8-sig"))
        base_dir = pfile.parent

    brand_pal, _ = load_brand_palette(args.brand)
    if brand_pal and "palette" not in props_data:
        props_data["palette"] = brand_pal

    collected: list[Path] = []
    staged = rewrite_local_media_in_props(props_data, collected, base_dir)
    media_map = sync_runtime(collected)
    final_props = apply_media_map(staged, media_map)

    npx = check_npx()
    with tempfile.TemporaryDirectory(prefix="videoai_rem_") as tmp_dir:
        props_tmp = Path(tmp_dir) / "props.json"
        props_tmp.write_text(json.dumps(final_props, ensure_ascii=False), encoding="utf-8")

        cmd = [
            npx,
            "remotion",
            "render",
            "src/index.ts",
            args.composition,
            str(out_path),
            f"--props={props_tmp}",
            f"--codec={args.codec}",
            f"--crf={args.crf}",
            f"--concurrency={args.concurrency}",
        ]
        if args.codec in ("vp8", "vp9", "prores") and args.transparent:
            cmd.append("--image-format=png")
        print(f"[Remotion] Renderizando {args.composition} -> {out_path.name}...")
        subprocess.run(cmd, cwd=str(RUNTIME_DIR), check=True)

    print(f"Render Remotion completado: {out_path}")
    return 0


def cmd_still(args: argparse.Namespace) -> int:
    out_path = args.out.resolve()
    ensure_not_inside_raw(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    props_data: dict[str, Any] = {}
    base_dir = PROJECT_ROOT
    if args.props:
        pfile = args.props.resolve()
        props_data = json.loads(pfile.read_text(encoding="utf-8-sig"))
        base_dir = pfile.parent

    brand_pal, brand_handle = load_brand_palette(args.brand)
    if brand_pal and "palette" not in props_data:
        props_data["palette"] = brand_pal
    if brand_handle and "handle" not in props_data and args.composition == "CarouselSlide":
        props_data["handle"] = brand_handle

    collected: list[Path] = []
    staged = rewrite_local_media_in_props(props_data, collected, base_dir)
    media_map = sync_runtime(collected)
    final_props = apply_media_map(staged, media_map)

    npx = check_npx()
    with tempfile.TemporaryDirectory(prefix="videoai_still_") as tmp_dir:
        props_tmp = Path(tmp_dir) / "props.json"
        props_tmp.write_text(json.dumps(final_props, ensure_ascii=False), encoding="utf-8")

        cmd = [
            npx,
            "remotion",
            "still",
            "src/index.ts",
            args.composition,
            str(out_path),
            f"--props={props_tmp}",
            "--image-format=png",
        ]
        print(f"[Remotion Still PNG] Renderizando {args.composition} -> {out_path.name}...")
        subprocess.run(cmd, cwd=str(RUNTIME_DIR), check=True)

    print(f"Imagen PNG generada: {out_path}")
    return 0


def cmd_carousel(args: argparse.Namespace) -> int:
    slides_file = args.slides.resolve()
    if not slides_file.exists():
        print(f"ERROR: No existe el archivo de slides: {slides_file}", file=sys.stderr)
        return 1

    out_dir = args.out_dir.resolve()
    ensure_not_inside_raw(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    spec = json.loads(slides_file.read_text(encoding="utf-8-sig"))
    slides = spec.get("slides", spec if isinstance(spec, list) else [])
    if not slides:
        print("ERROR: El archivo de carrusel no contiene slides.", file=sys.stderr)
        return 1

    fmt = spec.get("format", "4:5") if isinstance(spec, dict) else "4:5"
    brand_pal, brand_handle = load_brand_palette(args.brand)
    handle = (spec.get("handle") if isinstance(spec, dict) else None) or brand_handle or "{{DEFAULT_HANDLE}}"
    top_palette = (spec.get("palette") if isinstance(spec, dict) else None) or brand_pal
    total = len(slides)

    collected: list[Path] = []
    staged_slides = rewrite_local_media_in_props(slides, collected, slides_file.parent)
    media_map = sync_runtime(collected)
    final_slides = apply_media_map(staged_slides, media_map)

    npx = check_npx()
    generated: list[Path] = []
    with tempfile.TemporaryDirectory(prefix="videoai_car_") as tmp_dir:
        for idx, s in enumerate(final_slides, start=1):
            slide_props = {
                "format": s.get("format", fmt),
                "kind": s.get("kind", "cover" if idx == 1 else ("cta" if idx == total else "point")),
                "slideNumber": idx,
                "totalSlides": total,
                "badge": s.get("badge", f"PUNTO 0{idx}"),
                "headline": s.get("headline", ""),
                "body": s.get("body", ""),
                "bullets": s.get("bullets", []),
                "imageFile": s.get("imageFile"),
                "handle": s.get("handle", handle),
                "ctaLabel": s.get("ctaLabel", "Guardá este carrusel"),
                "palette": s.get("palette", top_palette),
            }
            props_tmp = Path(tmp_dir) / f"slide_{idx:02d}.json"
            props_tmp.write_text(json.dumps(slide_props, ensure_ascii=False), encoding="utf-8")
            png_out = out_dir / f"slide_{idx:02d}.png"
            print(f"[Carrusel PNG {idx}/{total}] Renderizando {png_out.name}...")
            subprocess.run(
                [
                    npx,
                    "remotion",
                    "still",
                    "src/index.ts",
                    "CarouselSlide",
                    str(png_out),
                    f"--props={props_tmp}",
                    "--image-format=png",
                ],
                cwd=str(RUNTIME_DIR),
                check=True,
            )
            generated.append(png_out)

    print(f"\nCarrusel PNG listo ({len(generated)} archivos en {out_dir}):")
    for p in generated:
        print(f"  - {p.name}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Renderizador local de Remotion (videos, carruseles PNG y miniaturas PNG).")
    sub = parser.add_subparsers(dest="command", required=True)

    p_vid = sub.add_parser("video", help="Renderizar composición de video en Remotion")
    p_vid.add_argument("--composition", required=True, help="SubtitledCut, MotionExplainer o Storyboard25D")
    p_vid.add_argument("--props", type=Path, default=None, help="JSON de propiedades de entrada")
    p_vid.add_argument("--brand", type=Path, default=None, help="JSON de marca/estilo (style/brands/*.json o 05_style_spec.json)")
    p_vid.add_argument("--out", type=Path, required=True, help="Video de salida (.mp4 o .webm)")
    p_vid.add_argument("--codec", default="h264", help="Codec Remotion (h264, vp9, prores)")
    p_vid.add_argument("--crf", type=int, default=18, help="Calidad CRF (default: 18)")
    p_vid.add_argument("--concurrency", type=int, default=2, help="Workers paralelos (default: 2 para cuidar RAM)")
    p_vid.add_argument("--transparent", action="store_true", help="Activar PNG frames para overlays transparentes")
    p_vid.set_defaults(func=cmd_video)

    p_st = sub.add_parser("still", help="Renderizar imagen PNG única (miniatura o portada)")
    p_st.add_argument("--composition", default="ThumbnailCover", help="ThumbnailCover o CarouselSlide")
    p_st.add_argument("--props", type=Path, default=None, help="JSON de propiedades")
    p_st.add_argument("--brand", type=Path, default=None, help="JSON de marca/estilo (style/brands/*.json o 05_style_spec.json)")
    p_st.add_argument("--out", type=Path, required=True, help="Archivo PNG de salida")
    p_st.set_defaults(func=cmd_still)

    p_car = sub.add_parser("carousel", help="Renderizar carrusel completo en archivos PNG numerados")
    p_car.add_argument("--slides", type=Path, required=True, help="JSON con la lista de slides")
    p_car.add_argument("--brand", type=Path, default=None, help="JSON de marca/estilo (style/brands/*.json o 05_style_spec.json)")
    p_car.add_argument("--out-dir", type=Path, required=True, help="Carpeta destino para slide_01.png, slide_02.png...")
    p_car.set_defaults(func=cmd_carousel)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
