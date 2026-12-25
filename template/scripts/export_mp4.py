# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = []
# ///
"""
Exportación final MP4 con FFmpeg: ensambla corte limpio + gráficos cortos (HyperFrames / assets)
+ zooms suaves + efectos de sonido (audio/sfx/ a volumen suave) en out/<nombre>_final.mp4.

Reglas clave:
- Regla #1: NUNCA modifica, mueve ni recodifica archivos dentro de raw/.
- HyperFrames se reserva únicamente para gráficos cortos (overlays) o Shorts (<= 60s por defecto).
  El ensamblado completo del video final siempre se hace en FFmpeg (0 tokens).

Uso:
  1) Crear plantilla de Plan Visual JSON con detección automática de SFX y orientación:
     uv run scripts/export_mp4.py init-plan out/mi_video_clean.mp4

  2) Ensamblar video final tras PAUSA 2 ("Aprobado"):
     uv run scripts/export_mp4.py render --video out/mi_video_clean.mp4 --plan transcript/mi_video_visual_plan.json
     uv run scripts/export_mp4.py render --video out/mi_video_clean.mp4 --sfx audio/sfx/pop.wav:2.5:-18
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
OUT_DIR = PROJECT_ROOT / "out"
SFX_DIR = PROJECT_ROOT / "audio" / "sfx"
ASSETS_DIR = PROJECT_ROOT / "assets"
TRANSCRIPT_DIR = PROJECT_ROOT / "transcript"

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
AUDIO_EXTS = {".wav", ".mp3", ".m4a", ".aac", ".ogg", ".flac"}


def ensure_not_inside_raw(path: Path) -> None:
    resolved = path.resolve()
    if resolved == RAW_DIR or RAW_DIR in resolved.parents:
        raise RuntimeError(
            f"BLOQUEADO POR REGLA #1: No se permite escribir dentro de raw/: {resolved}"
        )


def check_binary(name: str) -> str:
    found = shutil.which(name)
    if not found:
        raise FileNotFoundError(
            f"No se encontró '{name}' en PATH. Reinicia la terminal o verifica la instalación."
        )
    return found


def probe_media(path: Path) -> dict[str, Any]:
    ffprobe = check_binary("ffprobe")
    cmd = [
        ffprobe,
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(res.stdout)
    v_stream = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)

    width = int(v_stream.get("width", 0)) if v_stream else 0
    height = int(v_stream.get("height", 0)) if v_stream else 0
    v_codec = v_stream.get("codec_name") if v_stream else None
    fps_str = (v_stream or {}).get("r_frame_rate") or (v_stream or {}).get("avg_frame_rate") or "30/1"
    try:
        fn, fd = fps_str.split("/")
        fps = round(float(fn) / float(fd), 3) if float(fd) != 0 else 30.0
    except Exception:
        fps = 30.0
    duration = float(data.get("format", {}).get("duration") or (v_stream or {}).get("duration") or 0.0)
    orientation = "9:16" if height > width else "16:9"
    return {
        "width": width,
        "height": height,
        "fps": fps,
        "video_codec": v_codec,
        "has_audio": a_stream is not None,
        "duration": round(duration, 3),
        "orientation": orientation,
        "orientation_label": "vertical (9:16)" if orientation == "9:16" else "horizontal (16:9)",
    }


def resolve_project_path(raw_str: str, fallback_dir: Path | None = None) -> Path:
    p = Path(raw_str)
    if p.is_absolute() and p.exists():
        return p
    cand = (PROJECT_ROOT / p).resolve()
    if cand.exists():
        return cand
    if fallback_dir is not None:
        cand2 = (fallback_dir / p.name).resolve()
        if cand2.exists():
            return cand2
    return cand


def render_hyperframes_graphic(
    composition_path: Path,
    output_path: Path,
    fmt: str = "webm",
    max_seconds: float = 60.0,
    duration_hint: float | None = None,
    low_memory: bool = False,
    fps: float | None = None,
) -> Path:
    """
    Invoca HyperFrames CLI únicamente para gráficos cortos o Shorts.
    Por defecto renderiza en WebM transparente para superponerlo con FFmpeg.
    """
    ensure_not_inside_raw(output_path)
    if duration_hint is not None and duration_hint > max_seconds:
        raise ValueError(
            f"Gráfico HyperFrames ({duration_hint}s) supera el límite de {max_seconds}s. "
            "Usa HyperFrames solo para gráficos cortos o Shorts."
        )

    hf_bin = check_binary("hyperframes")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        hf_bin,
        "render",
        "-c",
        str(composition_path),
        "--format",
        fmt,
        "-o",
        str(output_path),
    ]
    if fps:
        cmd.extend(["--fps", str(int(round(fps)))])
    if low_memory:
        cmd.append("--low-memory-mode")

    print(f"  [HyperFrames] Renderizando gráfico corto: {composition_path.name} -> {output_path.name}")
    subprocess.run(cmd, check=True, cwd=str(PROJECT_ROOT))
    return output_path


def cmd_init_plan(args: argparse.Namespace) -> int:
    video_path = args.video.resolve()
    if not video_path.exists():
        print(f"ERROR: No existe el video base: {video_path}", file=sys.stderr)
        return 1

    info = probe_media(video_path)
    base_stem = video_path.stem.removesuffix("_clean")
    out_plan = (args.out or (TRANSCRIPT_DIR / f"{base_stem}_visual_plan.json")).resolve()
    ensure_not_inside_raw(out_plan)
    out_plan.parent.mkdir(parents=True, exist_ok=True)

    available_sfx = (
        sorted(p.name for p in SFX_DIR.iterdir() if p.is_file() and p.suffix.lower() in AUDIO_EXTS)
        if SFX_DIR.exists()
        else []
    )
    available_assets = (
        sorted(
            str(p.relative_to(PROJECT_ROOT)).replace("\\", "/")
            for p in ASSETS_DIR.rglob("*")
            if p.is_file()
        )
        if ASSETS_DIR.exists()
        else []
    )

    try:
        rel_video = str(video_path.relative_to(PROJECT_ROOT)).replace("\\", "/")
    except ValueError:
        rel_video = str(video_path)

    plan = {
        "base_video": rel_video,
        "output": f"out/{base_stem}_final.mp4",
        "orientation": info["orientation"],
        "resolution": f"{info['width']}x{info['height']}",
        "duration": info["duration"],
        "default_sfx_volume_db": -18.0,
        "available_sfx": available_sfx,
        "available_assets": available_assets,
        "zooms": [
            # Ejemplo:
            # {"start": 3.0, "end": 6.5, "scale": 1.12, "note": "Énfasis en punto clave"}
        ],
        "graphics": [
            # Ejemplo gráfico corto transparente renderizado en HyperFrames:
            # {
            #   "source": "assets/renders/lower_third.webm",
            #   "hyperframes_composition": "assets/hf/lower_third/index.html",
            #   "start": 1.0,
            #   "end": 5.0,
            #   "mode": "overlay",
            #   "x": "0",
            #   "y": "0",
            #   "note": "Lower third inicial"
            # }
        ],
        "sfx": [
            # Ejemplo efecto de sonido suave desde audio/sfx/:
            # {"file": "whoosh.wav", "at": 1.0, "volume_db": -18.0, "note": "Entrada de título"}
        ],
    }

    out_plan.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Plantilla de Plan Visual creada: {out_plan}")
    print(f"  - Orientación : {info['orientation_label']} ({info['width']}x{info['height']})")
    print(f"  - SFX en audio/sfx/ : {len(available_sfx)}")
    print(f"  - Assets en assets/ : {len(available_assets)}")
    return 0


def parse_cli_sfx(items: list[str], default_db: float) -> list[dict[str, Any]]:
    parsed: list[dict[str, Any]] = []
    for raw in items:
        # Formato: archivo:tiempo_seg[:volumen_db]
        # Nota: cuidamos rutas Windows con unidad C:\...
        parts = raw.rsplit(":", 2)
        if len(parts) == 3:
            try:
                vol = float(parts[2])
                at = float(parts[1])
                file_part = parts[0]
            except ValueError:
                file_part, at_s = raw.rsplit(":", 1)
                at = float(at_s)
                vol = default_db
        elif len(parts) == 2:
            file_part, at_s = parts
            at = float(at_s)
            vol = default_db
        else:
            raise ValueError(f"Formato --sfx inválido '{raw}'. Usa archivo:segundos[:volumen_db]")
        parsed.append({"file": file_part, "at": at, "volume_db": vol})
    return parsed


def cmd_render(args: argparse.Namespace) -> int:
    plan: dict[str, Any] = {}
    if args.plan:
        plan_path = args.plan.resolve()
        if not plan_path.exists():
            print(f"ERROR: No existe el plan visual: {plan_path}", file=sys.stderr)
            return 1
        plan = json.loads(plan_path.read_text(encoding="utf-8-sig"))

    video_ref = str(args.video) if args.video else plan.get("base_video")
    if not video_ref:
        print("ERROR: Indica --video o define 'base_video' en el plan visual.", file=sys.stderr)
        return 1

    video_path = resolve_project_path(video_ref)
    if not video_path.exists():
        print(f"ERROR: No existe el video base: {video_path}", file=sys.stderr)
        return 1

    base_stem = video_path.stem.removesuffix("_clean")
    out_ref = str(args.out) if args.out else plan.get("output") or f"out/{base_stem}_final.mp4"
    out_path = resolve_project_path(out_ref)
    if not out_path.is_absolute():
        out_path = (PROJECT_ROOT / out_ref).resolve()
    ensure_not_inside_raw(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    base_info = probe_media(video_path)
    width, height = base_info["width"], base_info["height"]
    default_sfx_db = float(
        args.sfx_volume_db if args.sfx_volume_db is not None else plan.get("default_sfx_volume_db", -18.0)
    )

    zooms: list[dict[str, Any]] = list(plan.get("zooms", []))
    graphics: list[dict[str, Any]] = list(plan.get("graphics", []))
    sfx_events: list[dict[str, Any]] = list(plan.get("sfx", []))
    if args.sfx:
        sfx_events.extend(parse_cli_sfx(args.sfx, default_sfx_db))

    ffmpeg = check_binary("ffmpeg")
    print(f"Ensamblando video final: {out_path.name}")
    print(
        f"  - Video base : {video_path.name} ({base_info['orientation_label']}, "
        f"{width}x{height}, {base_info['duration']}s)"
    )
    print(f"  - Zooms      : {len(zooms)} | Gráficos/Assets: {len(graphics)} | SFX: {len(sfx_events)}")

    # Preparar gráficos HyperFrames si corresponde
    prepared_graphics: list[dict[str, Any]] = []
    for idx, g in enumerate(graphics, start=1):
        src_str = g.get("source")
        hf_comp = g.get("hyperframes_composition")
        src_path = resolve_project_path(src_str, ASSETS_DIR) if src_str else None

        if hf_comp and (args.render_hyperframes or not src_path or not src_path.exists()):
            comp_path = resolve_project_path(hf_comp, ASSETS_DIR)
            if not comp_path.exists():
                print(f"ERROR: Composición HyperFrames no encontrada: {comp_path}", file=sys.stderr)
                return 1
            fmt = g.get("hyperframes_format", "webm")
            target = src_path or (ASSETS_DIR / "renders" / f"{base_stem}_hf_{idx}.{fmt}")
            dur_hint = (
                (float(g["end"]) - float(g["start"]))
                if ("end" in g and "start" in g and g["end"] is not None)
                else None
            )
            src_path = render_hyperframes_graphic(
                composition_path=comp_path,
                output_path=target,
                fmt=fmt,
                max_seconds=args.max_hf_seconds,
                duration_hint=dur_hint,
                low_memory=args.low_memory_hf,
                fps=base_info.get("fps"),
            )

        if not src_path or not src_path.exists():
            print(f"AVISO: Se omite gráfico #{idx} porque no existe: {src_str}", file=sys.stderr)
            continue

        g_copy = dict(g)
        g_copy["_resolved_path"] = src_path
        prepared_graphics.append(g_copy)

    # Preparar SFX válidos
    prepared_sfx: list[dict[str, Any]] = []
    for idx, s in enumerate(sfx_events, start=1):
        s_path = resolve_project_path(str(s["file"]), SFX_DIR)
        if not s_path.exists():
            print(f"AVISO: Se omite SFX #{idx} porque no existe en audio/sfx/: {s['file']}", file=sys.stderr)
            continue
        s_copy = dict(s)
        s_copy["_resolved_path"] = s_path
        prepared_sfx.append(s_copy)

    # Construir comando FFmpeg y filter_complex
    inputs: list[str] = ["-i", str(video_path)]
    filter_steps: list[str] = []
    cur_v = "0:v"
    v_step = 0

    # 1) Aplicar zooms puntuales (punch-in limpio sin jitter)
    for z in zooms:
        z_start = float(z["start"])
        z_end = float(z["end"])
        z_scale = float(z.get("scale", 1.12))
        if z_end <= z_start or z_scale <= 1.001:
            continue
        v_step += 1
        base_lbl = f"zb{v_step}"
        zoom_lbl = f"zz{v_step}"
        out_lbl = f"zv{v_step}"
        filter_steps.append(f"[{cur_v}]split=2[{base_lbl}][{zoom_lbl}_in]")
        filter_steps.append(
            f"[{zoom_lbl}_in]scale=trunc(iw*{z_scale:.4f}/2)*2:trunc(ih*{z_scale:.4f}/2)*2,"
            f"crop={width}:{height}:(iw-{width})/2:(ih-{height})/2[{zoom_lbl}]"
        )
        filter_steps.append(
            f"[{base_lbl}][{zoom_lbl}]overlay=0:0:enable='between(t,{z_start:.3f},{z_end:.3f})'[{out_lbl}]"
        )
        cur_v = out_lbl

    # 2) Añadir gráficos / overlays / assets
    next_input_idx = 1
    for g in prepared_graphics:
        g_path: Path = g["_resolved_path"]
        is_image = g_path.suffix.lower() in IMAGE_EXTS
        g_start = max(0.0, float(g.get("start", 0.0)))
        g_end = g.get("end")
        mode = g.get("mode", "overlay").lower()
        x_expr = str(g.get("x", "0"))
        y_expr = str(g.get("y", "0"))
        opacity = g.get("opacity")

        if is_image:
            inputs.extend(["-loop", "1", "-i", str(g_path)])
            if g_end is None:
                g_end = g_start + 3.0
            else:
                g_end = float(g_end)
        else:
            g_info = probe_media(g_path)
            # Asegurar decodificación de canal alfa en WebM VP8/VP9
            if g_path.suffix.lower() == ".webm":
                if g_info["video_codec"] == "vp9":
                    inputs.extend(["-c:v", "libvpx-vp9"])
                elif g_info["video_codec"] == "vp8":
                    inputs.extend(["-c:v", "libvpx"])
            inputs.extend(["-i", str(g_path)])
            if g_end is None:
                g_end = g_start + max(0.1, g_info["duration"])
            else:
                g_end = float(g_end)

        in_idx = next_input_idx
        next_input_idx += 1
        v_step += 1
        prep_lbl = f"gp{v_step}"
        out_lbl = f"gv{v_step}"

        g_filters: list[str] = ["format=rgba"]
        if mode in ("fullscreen", "broll"):
            g_filters.append(
                f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}"
            )
            x_expr, y_expr = "0", "0"
        elif g.get("scale_width") or g.get("scale_height"):
            sw = g.get("scale_width", -2)
            sh = g.get("scale_height", -2)
            g_filters.append(f"scale={sw}:{sh}")

        if opacity is not None and 0.0 <= float(opacity) < 1.0:
            g_filters.append(f"colorchannelmixer=aa={float(opacity):.3f}")

        if not is_image:
            g_filters.append(f"setpts=PTS-STARTPTS+{g_start:.3f}/TB")

        filter_steps.append(f"[{in_idx}:v]{','.join(g_filters)}[{prep_lbl}]")
        filter_steps.append(
            f"[{cur_v}][{prep_lbl}]overlay=x={x_expr}:y={y_expr}:"
            f"enable='between(t,{g_start:.3f},{g_end:.3f})':eof_action=pass:shortest=0[{out_lbl}]"
        )
        cur_v = out_lbl

    # 3) Mezclar SFX a volumen suave sobre el audio base
    audio_map = "0:a?"
    if prepared_sfx:
        sfx_labels: list[str] = []
        if base_info["has_audio"]:
            filter_steps.append("[0:a]aresample=48000,aformat=channel_layouts=stereo[abase]")
            sfx_labels.append("[abase]")

        for idx, s in enumerate(prepared_sfx, start=1):
            s_path: Path = s["_resolved_path"]
            at_ms = max(0, int(round(float(s.get("at", 0.0)) * 1000)))
            vol_db = float(s.get("volume_db", default_sfx_db))
            inputs.extend(["-i", str(s_path)])
            in_idx = next_input_idx
            next_input_idx += 1
            lbl = f"sfx{idx}"
            filter_steps.append(
                f"[{in_idx}:a]aresample=48000,aformat=channel_layouts=stereo,"
                f"volume={vol_db:.2f}dB,adelay={at_ms}|{at_ms}[{lbl}]"
            )
            sfx_labels.append(f"[{lbl}]")

        if len(sfx_labels) == 1:
            filter_steps.append(f"{sfx_labels[0]}alimiter=limit=0.95[amixed]")
        else:
            duration_mode = "first" if base_info["has_audio"] else "longest"
            filter_steps.append(
                f"{''.join(sfx_labels)}amix=inputs={len(sfx_labels)}:"
                f"duration={duration_mode}:dropout_transition=0:normalize=0,"
                f"alimiter=limit=0.95[amixed]"
            )
        audio_map = "[amixed]"

    # Ejecutar FFmpeg
    with tempfile.TemporaryDirectory(prefix="videoai_export_") as tmp_dir:
        cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "warning", *inputs]
        if filter_steps:
            fc_script = Path(tmp_dir) / "filter_complex.txt"
            fc_script.write_text(";\n".join(filter_steps), encoding="utf-8")
            cmd.extend(["-/filter_complex", str(fc_script)])
            v_map = f"[{cur_v}]" if cur_v != "0:v" else "0:v"
        else:
            v_map = "0:v"

        cmd.extend(
            [
                "-map",
                v_map,
                "-map",
                audio_map,
                "-c:v",
                "libx264",
                "-preset",
                args.preset,
                "-crf",
                str(args.crf),
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-ar",
                "48000",
                "-movflags",
                "+faststart",
                str(out_path),
            ]
        )

        print("Ejecutando ensamblado en FFmpeg...")
        subprocess.run(cmd, check=True)

    final_info = probe_media(out_path)
    print("\nExportación final completada:")
    print(
        f"  - Archivo final : {out_path} "
        f"({final_info['orientation_label']}, {final_info['width']}x{final_info['height']}, {final_info['duration']}s)"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Ensambla corte limpio + gráficos HyperFrames/assets + SFX suaves en out/<nombre>_final.mp4."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-plan", help="Genera plantilla de Plan Visual JSON para Etapa 2")
    p_init.add_argument("video", type=Path, help="Video limpio base (ej. out/mi_video_clean.mp4)")
    p_init.add_argument("--out", type=Path, default=None, help="Ruta del JSON de plan visual")
    p_init.set_defaults(func=cmd_init_plan)

    p_ren = sub.add_parser("render", help="Ensambla y exporta out/<nombre>_final.mp4 con FFmpeg")
    p_ren.add_argument("--video", type=Path, default=None, help="Video limpio base (ej. out/mi_video_clean.mp4)")
    p_ren.add_argument("--plan", type=Path, default=None, help="Archivo JSON del Plan Visual aprobado")
    p_ren.add_argument("--out", type=Path, default=None, help="Ruta de salida (default: out/<nombre>_final.mp4)")
    p_ren.add_argument("--sfx", action="append", default=[], help="SFX puntual formato archivo:segundos[:volumen_db]")
    p_ren.add_argument("--sfx-volume-db", type=float, default=None, help="Volumen suave por defecto para SFX en dB (default: -18)")
    p_ren.add_argument("--render-hyperframes", action="store_true", help="Renderizar primero gráficos cortos en HyperFrames si el plan los incluye")
    p_ren.add_argument("--max-hf-seconds", type=float, default=60.0, help="Duración máxima permitida para render directo en HyperFrames (default: 60s)")
    p_ren.add_argument("--low-memory-hf", action="store_true", help="Activar --low-memory-mode al invocar HyperFrames")
    p_ren.add_argument("--crf", type=int, default=18, help="Calidad x264 CRF (default: 18)")
    p_ren.add_argument("--preset", default="medium", help="Preset x264 (default: medium)")
    p_ren.set_defaults(func=cmd_render)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
