# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = []
# ///
"""
Mastering vocal profesional en FFmpeg (0 tokens) por plataforma social:
- Limpieza ligera de voz: paso-alto 80 Hz + denoise sutil + compresor vocal suave.
- Normalización EBU R128 de 2 pasadas (`loudnorm`) exacta según plataforma:
  * YouTube / Shorts -> -14.0 LUFS / -1.0 dBTP
  * Reels / TikTok   -> -16.0 LUFS / -1.0 dBTP
- Mezcla opcional de música de fondo (`audio/music/`) con sidechain ducking automático
  (baja la música cuando entra la voz) + efectos de sonido (`audio/sfx/`) a volumen suave (-18 dB).
- Regla #1: NUNCA modifica archivos dentro de raw/.

Uso:
  uv run scripts/audio_master.py out/mi_video.mp4 --platform reels_9x16 --out out/mi_video_master.mp4
  uv run scripts/audio_master.py voz.wav --platform youtube_16x9 --music audio/music/bg.mp3 --out voz_master.wav
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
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


def load_platform_lufs(platform: str) -> tuple[float, float, float]:
    if SPECS_PATH.exists():
        specs = json.loads(SPECS_PATH.read_text(encoding="utf-8-sig"))
        p = specs.get("platforms", {}).get(platform)
        if p:
            return (
                float(p.get("target_lufs", -16.0)),
                float(p.get("true_peak_dbtp", -1.0)),
                float(p.get("lra", 9.0)),
            )
    if "youtube" in platform or "shorts" in platform:
        return (-14.0, -1.0, 11.0)
    return (-16.0, -1.0, 9.0)


def has_video_stream(path: Path) -> bool:
    ffprobe = check_binary("ffprobe")
    res = subprocess.run(
        [ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(path)],
        capture_output=True,
        text=True,
    )
    return "video" in res.stdout


def measure_loudness(ffmpeg: str, audio_in: Path, pre_chain: str, target_i: float, target_tp: float, target_lra: float) -> dict[str, Any]:
    af = f"{pre_chain},loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}:print_format=json"
    res = subprocess.run(
        [ffmpeg, "-hide_banner", "-i", str(audio_in), "-vn", "-af", af, "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=True,
    )
    matches = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", res.stderr, flags=re.S)
    if not matches:
        raise RuntimeError("No se pudieron leer las mediciones de loudnorm en la pasada 1.")
    return json.loads(matches[-1])


def main() -> int:
    parser = argparse.ArgumentParser(description="Mastering vocal FFmpeg (LUFS 2 pasadas + ducking de música).")
    parser.add_argument("input", type=Path, help="Video o audio de entrada (solo lectura)")
    parser.add_argument("--platform", default="reels_9x16", help="Perfil: youtube_16x9, shorts_9x16, reels_9x16, tiktok_9x16")
    parser.add_argument("--target-lufs", type=float, default=None, help="Sobrescribir LUFS objetivo")
    parser.add_argument("--true-peak", type=float, default=None, help="Sobrescribir True Peak dBTP (default: -1.0)")
    parser.add_argument("--no-denoise", action="store_true", help="Omitir reducción de ruido ligera afftdn")
    parser.add_argument("--music", type=Path, default=None, help="Opcional: pista de música de fondo con ducking automático")
    parser.add_argument("--music-volume-db", type=float, default=-18.0, help="Volumen base de música de fondo en dB (default: -18)")
    parser.add_argument("--out", type=Path, required=True, help="Archivo de salida (video MP4 o audio WAV/AAC)")
    args = parser.parse_args()

    in_path = args.input.resolve()
    out_path = args.out.resolve()
    if not in_path.exists():
        print(f"ERROR: No existe el archivo de entrada: {in_path}", file=sys.stderr)
        return 1
    ensure_not_inside_raw(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    ffmpeg = check_binary("ffmpeg")
    target_i, target_tp, target_lra = load_platform_lufs(args.platform)
    if args.target_lufs is not None:
        target_i = args.target_lufs
    if args.true_peak is not None:
        target_tp = args.true_peak

    pre_filters = ["highpass=f=80"]
    if not args.no_denoise:
        pre_filters.append("afftdn=nf=-25")
    pre_filters.append("acompressor=threshold=-20dB:ratio=2.5:attack=15:release=180:makeup=2")
    pre_chain = ",".join(pre_filters)

    print(f"[1/3] Midiendo sonoridad vocal ({args.platform}: {target_i} LUFS / {target_tp} dBTP)...")
    stats = measure_loudness(ffmpeg, in_path, pre_chain, target_i, target_tp, target_lra)
    print(f"      Medición inicial: {stats.get('input_i')} LUFS | True Peak: {stats.get('input_tp')} dBTP")

    loudnorm_pass2 = (
        f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}:"
        f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
        f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}:linear=true"
    )
    voice_chain = f"{pre_chain},{loudnorm_pass2},aresample=48000,aformat=channel_layouts=stereo"

    is_video = has_video_stream(in_path) and out_path.suffix.lower() in {".mp4", ".mov", ".mkv"}

    with tempfile.TemporaryDirectory(prefix="videoai_master_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        voice_wav = tmp_path / "voice_master.wav"

        print("[2/3] Aplicando cadena vocal y normalización LUFS (pasada 2)...")
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                str(in_path),
                "-vn",
                "-af",
                voice_chain,
                "-c:a",
                "pcm_s16le",
                str(voice_wav),
            ],
            check=True,
        )

        final_audio = voice_wav
        if args.music:
            music_path = args.music.resolve()
            if not music_path.exists():
                print(f"ERROR: No existe la pista de música: {music_path}", file=sys.stderr)
                return 1
            mixed_wav = tmp_path / "voice_music_ducked.wav"
            fc = tmp_path / "duck.txt"
            fc.write_text(
                "\n".join(
                    [
                        "[0:a]asplit=2[v_main][v_sc];",
                        f"[1:a]aresample=48000,aformat=channel_layouts=stereo,volume={args.music_volume_db:.1f}dB[m_lvl];",
                        "[m_lvl][v_sc]sidechaincompress=threshold=0.03:ratio=5:attack=25:release=320[m_duck];",
                        f"[v_main][m_duck]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95[aout]",
                    ]
                ),
                encoding="utf-8",
            )
            print("[2b/3] Mezclando música de fondo con sidechain ducking automático...")
            subprocess.run(
                [
                    ffmpeg,
                    "-y",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-i",
                    str(voice_wav),
                    "-stream_loop",
                    "-1",
                    "-i",
                    str(music_path),
                    "-/filter_complex",
                    str(fc),
                    "-map",
                    "[aout]",
                    "-c:a",
                    "pcm_s16le",
                    str(mixed_wav),
                ],
                check=True,
            )
            final_audio = mixed_wav

        print(f"[3/3] Escribiendo salida masterizada en {out_path.name}...")
        if is_video:
            subprocess.run(
                [
                    ffmpeg,
                    "-y",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-i",
                    str(in_path),
                    "-i",
                    str(final_audio),
                    "-map",
                    "0:v:0",
                    "-map",
                    "1:a:0",
                    "-c:v",
                    "copy",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "192k",
                    "-ar",
                    "48000",
                    "-movflags",
                    "+faststart",
                    "-shortest",
                    str(out_path),
                ],
                check=True,
            )
        else:
            codec = ["-c:a", "pcm_s16le"] if out_path.suffix.lower() == ".wav" else ["-c:a", "aac", "-b:a", "192k"]
            subprocess.run(
                [
                    ffmpeg,
                    "-y",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-i",
                    str(final_audio),
                    *codec,
                    "-ar",
                    "48000",
                    str(out_path),
                ],
                check=True,
            )

    print(f"Mastering completado: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
