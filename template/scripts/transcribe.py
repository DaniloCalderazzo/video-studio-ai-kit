# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = [
#   "faster-whisper>=1.1.0",
#   "av<16",
#   "numpy",
# ]
# ///
"""
Transcripción local (0 tokens) con faster-whisper (modelo large-v3-turbo).

Regla #1: NUNCA modifica, mueve ni recodifica archivos dentro de raw/.
Extrae el audio a un directorio temporal del sistema (eliminado al terminar)
y guarda los resultados con timestamps por palabra en transcript/.

Uso:
    uv run scripts/transcribe.py raw/mi_video.mp4
    uv run scripts/transcribe.py raw/mi_video.mp4 --language es
    uv run scripts/transcribe.py raw/mi_video.mp4 --model large-v3-turbo --device auto
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Any

import ctranslate2
import numpy as np
from faster_whisper import WhisperModel


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = (PROJECT_ROOT / "raw").resolve()
DEFAULT_OUT_DIR = PROJECT_ROOT / "transcript"


def ensure_not_inside_raw(path: Path) -> None:
    """Bloquea cualquier intento de escritura dentro de raw/."""
    resolved = path.resolve()
    if resolved == RAW_DIR or RAW_DIR in resolved.parents:
        raise RuntimeError(
            f"BLOQUEADO POR REGLA #1: No se permite escribir dentro de raw/: {resolved}"
        )


def check_binary(name: str) -> str:
    found = shutil.which(name)
    if not found:
        raise FileNotFoundError(
            f"No se encontró '{name}' en PATH. Reinicia la terminal o verifica la instalación de FFmpeg."
        )
    return found


def probe_video(video_path: Path) -> dict[str, Any]:
    """Obtiene metadatos técnicos y orientación (16:9 vs 9:16) usando ffprobe."""
    ffprobe = check_binary("ffprobe")
    cmd = [
        ffprobe,
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(video_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(res.stdout)

    video_stream = next(
        (s for s in data.get("streams", []) if s.get("codec_type") == "video"),
        None,
    )
    audio_stream = next(
        (s for s in data.get("streams", []) if s.get("codec_type") == "audio"),
        None,
    )
    if not video_stream:
        raise ValueError(f"El archivo no contiene pista de video: {video_path}")

    width = int(video_stream.get("width", 0))
    height = int(video_stream.get("height", 0))

    # Detectar rotación en videos grabados en móvil (side_data_list o tags.rotate)
    rotation = 0
    tags = video_stream.get("tags") or {}
    if "rotate" in tags:
        try:
            rotation = int(float(tags["rotate"]))
        except ValueError:
            rotation = 0
    for side_data in video_stream.get("side_data_list", []):
        if "rotation" in side_data:
            try:
                rotation = int(float(side_data["rotation"]))
            except ValueError:
                pass

    if abs(rotation) % 180 == 90:
        display_width, display_height = height, width
    else:
        display_width, display_height = width, height

    orientation = "9:16" if display_height > display_width else "16:9"
    orientation_label = "vertical (9:16)" if orientation == "9:16" else "horizontal (16:9)"

    # Parse FPS
    fps_str = video_stream.get("r_frame_rate") or video_stream.get("avg_frame_rate") or "30/1"
    try:
        num, den = fps_str.split("/")
        fps = round(float(num) / float(den), 3) if float(den) != 0 else 30.0
    except Exception:
        fps = 30.0

    duration = float(data.get("format", {}).get("duration") or video_stream.get("duration") or 0.0)

    return {
        "width": width,
        "height": height,
        "display_width": display_width,
        "display_height": display_height,
        "rotation": rotation,
        "orientation": orientation,
        "orientation_label": orientation_label,
        "aspect_ratio": round(display_width / display_height, 4) if display_height else 0.0,
        "fps": fps,
        "duration": round(duration, 3),
        "has_audio": audio_stream is not None,
        "audio_sample_rate": int(audio_stream.get("sample_rate", 48000)) if audio_stream else None,
    }


def extract_temp_audio(video_path: Path, wav_out: Path) -> None:
    """Extrae audio mono 16kHz a un archivo temporal sin tocar el original."""
    ensure_not_inside_raw(wav_out)
    ffmpeg = check_binary("ffmpeg")
    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(video_path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-c:a",
        "pcm_s16le",
        str(wav_out),
    ]
    subprocess.run(cmd, check=True)


def load_wav_float32(wav_path: Path) -> np.ndarray:
    """Carga un WAV PCM 16-bit mono 16kHz como float32 [-1, 1] sin depender de PyAV."""
    with wave.open(str(wav_path), "rb") as wf:
        raw_frames = wf.readframes(wf.getnframes())
    audio_i16 = np.frombuffer(raw_frames, dtype=np.int16)
    return audio_i16.astype(np.float32) / 32768.0


def resolve_device(requested_device: str, requested_compute: str | None) -> tuple[str, str]:
    """Selecciona CUDA si existe o CPU int8 de forma automática."""
    cuda_count = 0
    try:
        cuda_count = ctranslate2.get_cuda_device_count()
    except Exception:
        cuda_count = 0

    if requested_device == "auto":
        if cuda_count > 0:
            device = "cuda"
            compute_type = requested_compute or "float16"
        else:
            device = "cpu"
            compute_type = requested_compute or "int8"
    elif requested_device == "cuda":
        device = "cuda"
        compute_type = requested_compute or "float16"
    else:
        device = "cpu"
        compute_type = requested_compute or "int8"

    return device, compute_type


def fmt_ts(seconds: float) -> str:
    mins = int(seconds // 60)
    secs = seconds % 60
    return f"{mins:02d}:{secs:05.2f}"


def fmt_srt_ts(seconds: float) -> str:
    total_ms = max(0, int(round(seconds * 1000)))
    hrs, rem = divmod(total_ms, 3_600_000)
    mins, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1_000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Transcribe localmente un video en raw/ con timestamps por palabra usando faster-whisper."
    )
    parser.add_argument("video", type=Path, help="Ruta al video original (ej. raw/mi_video.mp4)")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help="Carpeta destino de transcripciones (por defecto: transcript/)",
    )
    parser.add_argument(
        "--model",
        default="large-v3-turbo",
        help="Modelo Whisper de faster-whisper (por defecto: large-v3-turbo)",
    )
    parser.add_argument(
        "--language",
        default=None,
        help="Código de idioma ISO-639-1 (ej. es, en). Si se omite, autodetecta.",
    )
    parser.add_argument(
        "--device",
        choices=["auto", "cuda", "cpu"],
        default="auto",
        help="Dispositivo de inferencia (por defecto: auto -> CUDA si existe, si no CPU)",
    )
    parser.add_argument(
        "--compute-type",
        default=None,
        help="Tipo de precisión (por defecto: float16 en CUDA, int8 en CPU)",
    )
    parser.add_argument(
        "--beam-size",
        type=int,
        default=5,
        help="Tamaño de beam search (por defecto: 5)",
    )
    parser.add_argument(
        "--no-vad",
        action="store_true",
        help="Desactivar el filtro VAD integrado de faster-whisper",
    )
    args = parser.parse_args()

    video_path = args.video.resolve()
    if not video_path.exists():
        print(f"ERROR: No existe el archivo de video: {video_path}", file=sys.stderr)
        return 1

    out_dir = args.out_dir.resolve()
    ensure_not_inside_raw(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"[1/4] Analizando video (solo lectura): {video_path.name}")
    video_info = probe_video(video_path)
    if not video_info["has_audio"]:
        print("ERROR: El video no tiene pista de audio para transcribir.", file=sys.stderr)
        return 1

    print(
        f"      Formato detectado: {video_info['orientation_label']} "
        f"({video_info['display_width']}x{video_info['display_height']} @ {video_info['fps']} fps, "
        f"{video_info['duration']}s)"
    )

    device, compute_type = resolve_device(args.device, args.compute_type)
    print(f"[2/4] Cargando faster-whisper ({args.model}) en {device} ({compute_type})...")
    model = WhisperModel(args.model, device=device, compute_type=compute_type)

    with tempfile.TemporaryDirectory(prefix="videoai_audio_") as tmp_dir:
        tmp_wav = Path(tmp_dir) / f"{video_path.stem}.wav"
        print("[3/4] Extrayendo audio temporal (raw/ intacto)...")
        extract_temp_audio(video_path, tmp_wav)
        audio_array = load_wav_float32(tmp_wav)

        print("[4/4] Transcribiendo con timestamps por palabra...")
        segments_iter, info = model.transcribe(
            audio_array,
            language=args.language,
            beam_size=args.beam_size,
            word_timestamps=True,
            vad_filter=not args.no_vad,
        )

        segments_data: list[dict[str, Any]] = []
        flat_words: list[dict[str, Any]] = []
        word_idx = 0

        for seg_idx, seg in enumerate(segments_iter, start=1):
            seg_words: list[dict[str, Any]] = []
            if seg.words:
                for w in seg.words:
                    w_obj = {
                        "index": word_idx,
                        "word": w.word.strip(),
                        "start": round(float(w.start), 3),
                        "end": round(float(w.end), 3),
                        "probability": round(float(w.probability), 4),
                    }
                    if w_obj["word"]:
                        seg_words.append(w_obj)
                        flat_words.append(w_obj)
                        word_idx += 1

            seg_obj = {
                "id": seg_idx,
                "start": round(float(seg.start), 3),
                "end": round(float(seg.end), 3),
                "text": seg.text.strip(),
                "words": seg_words,
            }
            segments_data.append(seg_obj)
            print(f"      [{fmt_ts(seg_obj['start'])} -> {fmt_ts(seg_obj['end'])}] {seg_obj['text']}")

    stem = video_path.stem
    try:
        rel_video = str(video_path.relative_to(PROJECT_ROOT))
    except ValueError:
        rel_video = str(video_path)

    payload = {
        "source_video": rel_video,
        "source_video_abs": str(video_path),
        "video_info": video_info,
        "whisper_info": {
            "model": args.model,
            "device": device,
            "compute_type": compute_type,
            "language": info.language,
            "language_probability": round(float(info.language_probability), 4),
        },
        "word_count": len(flat_words),
        "segments": segments_data,
        "words": flat_words,
    }

    json_path = out_dir / f"{stem}_words.json"
    txt_path = out_dir / f"{stem}_transcript.txt"
    srt_path = out_dir / f"{stem}.srt"

    for p in (json_path, txt_path, srt_path):
        ensure_not_inside_raw(p)

    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    txt_lines = [
        f"# Transcripción: {video_path.name}",
        f"# Formato: {video_info['orientation_label']} ({video_info['display_width']}x{video_info['display_height']}, {video_info['duration']}s)",
        f"# Idioma: {info.language} ({info.language_probability:.1%}) | Modelo: {args.model} ({device}/{compute_type})",
        "",
    ]
    for s in segments_data:
        txt_lines.append(f"[{fmt_ts(s['start'])} - {fmt_ts(s['end'])}] {s['text']}")
    txt_path.write_text("\n".join(txt_lines) + "\n", encoding="utf-8")

    srt_lines: list[str] = []
    for i, s in enumerate(segments_data, start=1):
        srt_lines.append(str(i))
        srt_lines.append(f"{fmt_srt_ts(s['start'])} --> {fmt_srt_ts(s['end'])}")
        srt_lines.append(s["text"])
        srt_lines.append("")
    srt_path.write_text("\n".join(srt_lines), encoding="utf-8")

    print("\nTranscripción completada:")
    print(f"  - JSON por palabra : {json_path}")
    print(f"  - Texto legible    : {txt_path}")
    print(f"  - Subtítulos SRT   : {srt_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
