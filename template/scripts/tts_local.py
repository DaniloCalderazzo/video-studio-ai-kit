# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = [
#   "piper-tts>=1.2.0",
# ]
# ///
"""
Generador de voz en off 100% local en CPU (0 tokens) usando Piper TTS.
Usa los modelos de voz descargados fuera del workspace en:
  {{RUNTIME_DIR_ESCAPED}}\\tts\\voices\\

Uso:
  uv run scripts/tts_local.py --text "Hola, este es tu estudio local." --out out/voz_prueba.wav
  uv run scripts/tts_local.py --file guion.txt --voice es_AR-daniela-high --speed 1.05 --out out/voz.wav
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

from piper import PiperVoice
from piper.config import SynthesisConfig


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = (PROJECT_ROOT / "raw").resolve()
VOICES_DIR = Path.home() / ".videoai-runtime" / "tts" / "voices"


def ensure_not_inside_raw(path: Path) -> None:
    resolved = path.resolve()
    if resolved == RAW_DIR or RAW_DIR in resolved.parents:
        raise RuntimeError(f"BLOQUEADO POR REGLA #1: No se permite escribir dentro de raw/: {resolved}")


def find_voice_model(voice_name: str | None) -> Path:
    if not VOICES_DIR.exists():
        raise FileNotFoundError(f"No existe la carpeta de voces locales: {VOICES_DIR}")
    if voice_name:
        cand = VOICES_DIR / (voice_name if voice_name.endswith(".onnx") else f"{voice_name}.onnx")
        if cand.exists():
            return cand
        raise FileNotFoundError(f"Voz no encontrada: {cand}")

    # Prioridad: español rioplatense -> español latino -> cualquier .onnx instalado
    for preferred in ("es_AR-daniela-high.onnx", "es_MX-claude-high.onnx"):
        cand = VOICES_DIR / preferred
        if cand.exists():
            return cand
    all_onnx = sorted(VOICES_DIR.glob("*.onnx"))
    if not all_onnx:
        raise FileNotFoundError(f"No hay modelos .onnx en {VOICES_DIR}")
    return all_onnx[0]


def main() -> int:
    parser = argparse.ArgumentParser(description="Sintetiza voz en español 100% local en CPU con Piper TTS.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--text", help="Texto directo a locutar")
    group.add_argument("--file", type=Path, help="Archivo de texto/guion a locutar")
    parser.add_argument("--voice", default=None, help="Nombre del modelo .onnx (default: es_AR-daniela-high)")
    parser.add_argument("--speed", type=float, default=1.0, help="Velocidad de habla (ej. 1.05 un poco más ágil)")
    parser.add_argument("--out", type=Path, required=True, help="Archivo WAV de salida (48 kHz estéreo)")
    args = parser.parse_args()

    out_path = args.out.resolve()
    ensure_not_inside_raw(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    text = args.text if args.text is not None else args.file.read_text(encoding="utf-8-sig").strip()
    if not text:
        print("ERROR: El texto a sintetizar está vacío.", file=sys.stderr)
        return 1

    model_path = find_voice_model(args.voice)
    print(f"Cargando voz local Piper: {model_path.stem} (CPU, 0 tokens)...")
    voice = PiperVoice.load(str(model_path))

    # length_scale < 1.0 habla más rápido; > 1.0 más pausado
    length_scale = round(1.0 / max(0.5, min(2.0, args.speed)), 3)
    syn_cfg = SynthesisConfig(length_scale=length_scale)

    with tempfile.TemporaryDirectory(prefix="videoai_tts_") as tmp_dir:
        raw_wav = Path(tmp_dir) / "raw_piper.wav"
        with wave.open(str(raw_wav), "wb") as wf:
            voice.synthesize_wav(text, wf, syn_config=syn_cfg)

        ffmpeg = shutil.which("ffmpeg")
        if ffmpeg:
            # Convertir limpiamente a 48 kHz estéreo estándar de video
            subprocess.run(
                [
                    ffmpeg,
                    "-y",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-i",
                    str(raw_wav),
                    "-ar",
                    "48000",
                    "-ac",
                    "2",
                    "-c:a",
                    "pcm_s16le",
                    str(out_path),
                ],
                check=True,
            )
        else:
            shutil.copy2(raw_wav, out_path)

    print(f"Voz en off generada localmente: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
