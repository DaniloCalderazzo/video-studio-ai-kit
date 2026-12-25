# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = []
# ///
"""
Exportador de presets exactos por red social en FFmpeg (0 tokens) + reencuadre 16:9 -> 9:16.

Lee perfiles técnicos desde `knowledge/platform_specs.json`:
  - youtube_16x9  (1920x1080, H.264 High, yuv420p, +faststart, -14 LUFS)
  - shorts_9x16   (1080x1920, H.264 High, yuv420p, +faststart, -14 LUFS, alerta > 60s)
  - reels_9x16    (1080x1920, H.264 High, yuv420p, +faststart, -16 LUFS)
  - tiktok_9x16   (1080x1920, H.264 High, yuv420p, +faststart, -16 LUFS)

Uso:
  uv run scripts/social_export.py preset out/video.mp4 --platform reels_9x16 --out out/video_reels.mp4
  uv run scripts/social_export.py reframe out/largo_16x9.mp4 --start 42.0 --end 78.5 --out out/clip_9x16.mp4
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = (PROJECT_ROOT / "raw").resolve()
SPECS_PATH = PROJECT_ROOT / "knowledge" / "platform_specs.json"


def ensure_not_inside_raw(path: Path) -> None:
    resolved = path.resolve()
    if resolved == RAW_DIR or RAW_DIR in resolved.parents:
        raise RuntimeError(f"BLOQUEADO POR REGLA #1: No se permite escribir dentro de raw/: {resolved}")


def check_binary(name: str) -> str:
    found = shutil.which(name)
    if not found:
        raise FileNotFoundError(f"No se encontró '{name}' en PATH.")
    return found


def load_spec(platform: str) -> dict[str, Any]:
    specs = json.loads(SPECS_PATH.read_text(encoding="utf-8-sig"))
    p = specs.get("platforms", {}).get(platform)
    if not p:
        available = ", ".join(specs.get("platforms", {}).keys())
        raise ValueError(f"Plataforma '{platform}' desconocida. Disponibles: {available}")
    return p


def cmd_preset(args: argparse.Namespace) -> int:
    in_path = args.input.resolve()
    out_path = args.out.resolve()
    if not in_path.exists():
        print(f"ERROR: No existe el video de entrada: {in_path}", file=sys.stderr)
        return 1
    ensure_not_inside_raw(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    spec = load_spec(args.platform)
    ffmpeg = check_binary("ffmpeg")
    w = int(spec["width"])
    h = int(spec["height"])

    vf_parts: list[str] = []
    if not args.keep_resolution:
        vf_parts.append(
            f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h}"
        )

    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "warning",
        "-i",
        str(in_path),
    ]
    if vf_parts:
        cmd.extend(["-vf", ",".join(vf_parts)])

    cmd.extend(
        [
            "-c:v",
            spec.get("video_codec", "libx264"),
            "-profile:v",
            spec.get("profile", "high"),
            "-pix_fmt",
            spec.get("pix_fmt", "yuv420p"),
            "-crf",
            str(args.crf if args.crf is not None else spec.get("crf", 18)),
            "-maxrate",
            spec.get("maxrate", "12M"),
            "-bufsize",
            spec.get("bufsize", "18M"),
            "-c:a",
            spec.get("audio_codec", "aac"),
            "-b:a",
            spec.get("audio_bitrate", "192k"),
            "-ar",
            str(spec.get("audio_sample_rate", 48000)),
            "-movflags",
            "+faststart",
            str(out_path),
        ]
    )

    print(f"Exportando preset '{args.platform}' ({spec['label']}) -> {out_path.name}...")
    subprocess.run(cmd, check=True)
    print(f"Exportación social lista: {out_path}")
    return 0


def cmd_reframe(args: argparse.Namespace) -> int:
    """Recorta un fragmento de un video largo 16:9 y lo reencuadra a vertical 9:16."""
    in_path = args.input.resolve()
    out_path = args.out.resolve()
    if not in_path.exists():
        print(f"ERROR: No existe el video de entrada: {in_path}", file=sys.stderr)
        return 1
    ensure_not_inside_raw(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    ffmpeg = check_binary("ffmpeg")
    # x_bias: 0.5 = centro; 0.0 = izquierda; 1.0 = derecha
    bias = max(0.0, min(1.0, float(args.x_bias)))
    vf = (
        f"scale=-2:1920:flags=lanczos,"
        f"crop=1080:1920:trunc((iw-1080)*{bias:.3f}):0"
    )

    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "warning",
        "-ss",
        f"{args.start:.3f}",
        "-to",
        f"{args.end:.3f}",
        "-i",
        str(in_path),
        "-vf",
        vf,
        "-c:v",
        "libx264",
        "-profile:v",
        "high",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "18",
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
    print(f"Reencuadrando 16:9 -> 9:16 [{args.start}s - {args.end}s] -> {out_path.name}...")
    subprocess.run(cmd, check=True)
    print(f"Clip vertical generado: {out_path}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Exportador de presets sociales y reencuadre 16:9 -> 9:16.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_pre = sub.add_parser("preset", help="Exportar video con perfil técnico exacto de red social")
    p_pre.add_argument("input", type=Path, help="Video de entrada")
    p_pre.add_argument("--platform", default="reels_9x16", help="youtube_16x9, shorts_9x16, reels_9x16, tiktok_9x16")
    p_pre.add_argument("--keep-resolution", action="store_true", help="No reescalar si ya tiene resolución válida")
    p_pre.add_argument("--crf", type=int, default=None, help="Sobrescribir CRF")
    p_pre.add_argument("--out", type=Path, required=True, help="Video de salida")
    p_pre.set_defaults(func=cmd_preset)

    p_ref = sub.add_parser("reframe", help="Extraer y reencuadrar fragmento 16:9 a vertical 9:16 (1080x1920)")
    p_ref.add_argument("input", type=Path, help="Video horizontal 16:9 fuente")
    p_ref.add_argument("--start", type=float, required=True, help="Segundo de inicio")
    p_ref.add_argument("--end", type=float, required=True, help="Segundo de fin")
    p_ref.add_argument("--x-bias", type=float, default=0.5, help="Posición horizontal del recorte (0.0 izq, 0.5 centro, 1.0 der)")
    p_ref.add_argument("--out", type=Path, required=True, help="Clip vertical 9:16 de salida")
    p_ref.set_defaults(func=cmd_reframe)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
