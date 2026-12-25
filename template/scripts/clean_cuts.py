# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = []
# ///
"""
Limpieza de cortes local con FFmpeg (sin morder inicio ni final de palabras).

- Detecta automáticamente si el video es horizontal (16:9) o vertical (9:16).
- Propone eliminación de silencios largos y tomas repetidas a partir del JSON de
  timestamps por palabra generado por scripts/transcribe.py (o fallback de silencio FFmpeg).
- Aplica márgenes de seguridad antes y después de cada palabra para evitar cortes bruscos.
- Regla #1: NUNCA modifica, mueve ni recodifica archivos dentro de raw/.

Flujo recomendado (2 pasos para respetar PAUSA 1):
  1) Proponer cortes y guion limpio (para revisión humana en PAUSA 1):
     uv run scripts/clean_cuts.py propose raw/mi_video.mp4

  2) Tras recibir "Aprobado", aplicar los cortes aprobados y generar out/<nombre>_clean.mp4:
     uv run scripts/clean_cuts.py apply transcript/mi_video_cuts.json
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = (PROJECT_ROOT / "raw").resolve()
TRANSCRIPT_DIR = PROJECT_ROOT / "transcript"
OUT_DIR = PROJECT_ROOT / "out"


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
            f"No se encontró '{name}' en PATH. Reinicia la terminal o verifica la instalación de FFmpeg."
        )
    return found


def probe_video(video_path: Path) -> dict[str, Any]:
    """Detecta resolución, fps, duración y orientación horizontal (16:9) o vertical (9:16)."""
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
    if not video_stream:
        raise ValueError(f"El archivo no contiene pista de video: {video_path}")

    width = int(video_stream.get("width", 0))
    height = int(video_stream.get("height", 0))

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
        "fps": fps,
        "duration": round(duration, 3),
    }


def normalize_text(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text.lower())
    no_accents = "".join(c for c in nfkd if not unicodedata.combining(c))
    cleaned = re.sub(r"[^a-z0-9\s]", " ", no_accents)
    return re.sub(r"\s+", " ", cleaned).strip()


def fmt_ts(seconds: float) -> str:
    mins = int(seconds // 60)
    secs = seconds % 60
    return f"{mins:02d}:{secs:05.2f}"


def detect_speech_blocks_from_words(
    words: list[dict[str, Any]],
    duration: float,
    min_silence: float,
    pad_start: float,
    pad_end: float,
    merge_gap: float,
) -> list[dict[str, Any]]:
    """Agrupa palabras en bloques separados por silencios largos con padding protector."""
    if not words:
        return []

    raw_blocks: list[list[dict[str, Any]]] = [[words[0]]]
    for w in words[1:]:
        prev = raw_blocks[-1][-1]
        gap = float(w["start"]) - float(prev["end"])
        if gap >= min_silence:
            raw_blocks.append([w])
        else:
            raw_blocks[-1].append(w)

    blocks: list[dict[str, Any]] = []
    for idx, grp in enumerate(raw_blocks, start=1):
        first_w = float(grp[0]["start"])
        last_w = float(grp[-1]["end"])
        start = max(0.0, round(first_w - pad_start, 3))
        end = min(duration, round(last_w + pad_end, 3))
        text = " ".join(w["word"] for w in grp).strip()
        blocks.append(
            {
                "id": idx,
                "start": start,
                "end": end,
                "first_word_start": round(first_w, 3),
                "last_word_end": round(last_w, 3),
                "text": text,
                "keep": True,
                "reason": "speech",
            }
        )

    # Fusionar bloques muy cercanos para evitar saltos bruscos o solapamientos por padding
    merged: list[dict[str, Any]] = []
    for b in blocks:
        if not merged:
            merged.append(b)
            continue
        prev = merged[-1]
        if b["start"] <= prev["end"] + merge_gap:
            prev["end"] = max(prev["end"], b["end"])
            prev["last_word_end"] = b["last_word_end"]
            prev["text"] = f"{prev['text']} {b['text']}".strip()
        else:
            merged.append(b)

    for i, b in enumerate(merged, start=1):
        b["id"] = i
    return merged


def detect_speech_blocks_ffmpeg_fallback(
    video_path: Path,
    duration: float,
    min_silence: float,
    noise_db: float,
    pad_start: float,
    pad_end: float,
) -> list[dict[str, Any]]:
    """Fallback si no existe transcript/<stem>_words.json: usa silencedetect de FFmpeg."""
    ffmpeg = check_binary("ffmpeg")
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-i",
        str(video_path),
        "-af",
        f"silencedetect=noise={noise_db}dB:d={min_silence}",
        "-f",
        "null",
        "-",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    silences: list[tuple[float, float]] = []
    cur_start: float | None = None
    for line in res.stderr.splitlines():
        m_start = re.search(r"silence_start:\s*([0-9.]+)", line)
        m_end = re.search(r"silence_end:\s*([0-9.]+)", line)
        if m_start:
            cur_start = float(m_start.group(1))
        elif m_end and cur_start is not None:
            silences.append((cur_start, float(m_end.group(1))))
            cur_start = None
    if cur_start is not None:
        silences.append((cur_start, duration))

    blocks: list[dict[str, Any]] = []
    cursor = 0.0
    idx = 1
    for s_start, s_end in silences:
        if s_start - cursor > 0.15:
            b_start = max(0.0, round(cursor - pad_start, 3))
            b_end = min(duration, round(s_start + pad_end, 3))
            blocks.append(
                {
                    "id": idx,
                    "start": b_start,
                    "end": b_end,
                    "text": f"[Bloque de audio {idx}]",
                    "keep": True,
                    "reason": "speech_audio_fallback",
                }
            )
            idx += 1
        cursor = s_end

    if duration - cursor > 0.15:
        blocks.append(
            {
                "id": idx,
                "start": max(0.0, round(cursor - pad_start, 3)),
                "end": round(duration, 3),
                "text": f"[Bloque de audio {idx}]",
                "keep": True,
                "reason": "speech_audio_fallback",
            }
        )
    return blocks


def mark_repeated_takes(
    blocks: list[dict[str, Any]],
    similarity_threshold: float = 0.65,
    prefix_words: int = 3,
    lookahead: int = 2,
) -> None:
    """
    Detecta tomas repetidas (reinicios de frase o frases muy similares cercanas).
    Conserva la toma posterior y marca la anterior con keep=False para revisión en PAUSA 1.
    """
    norm_texts = [normalize_text(b["text"]) for b in blocks]
    token_lists = [t.split() for t in norm_texts]

    for i in range(len(blocks)):
        if not blocks[i]["keep"] or len(token_lists[i]) < 2:
            continue

        cur_norm = norm_texts[i]
        cur_tokens = token_lists[i]

        for j in range(i + 1, min(len(blocks), i + 1 + lookahead)):
            nxt_norm = norm_texts[j]
            nxt_tokens = token_lists[j]
            if len(nxt_tokens) < 2:
                continue

            # 1) Reinicio de frase: comparten al menos `prefix_words` palabras iniciales
            shared_prefix = 0
            for a, b in zip(cur_tokens, nxt_tokens):
                if a == b:
                    shared_prefix += 1
                else:
                    break

            # 2) Similitud global alta (toma repetida completa o casi completa)
            ratio = SequenceMatcher(None, cur_norm, nxt_norm).ratio()

            # 3) Toma abortada: el bloque actual es un prefijo corto de la siguiente toma más larga
            is_aborted_start = (
                len(cur_tokens) >= 2
                and len(nxt_tokens) > len(cur_tokens)
                and cur_tokens == nxt_tokens[: len(cur_tokens)]
            )

            if shared_prefix >= prefix_words or ratio >= similarity_threshold or is_aborted_start:
                blocks[i]["keep"] = False
                blocks[i]["reason"] = (
                    f"posible_toma_repetida_de_bloque_{blocks[j]['id']} "
                    f"(similitud={ratio:.2f}, prefijo={shared_prefix})"
                )
                break


def cmd_propose(args: argparse.Namespace) -> int:
    video_path = args.video.resolve()
    if not video_path.exists():
        print(f"ERROR: No existe el video: {video_path}", file=sys.stderr)
        return 1

    video_info = probe_video(video_path)
    stem = video_path.stem
    transcript_json = args.transcript or (TRANSCRIPT_DIR / f"{stem}_words.json")
    out_cuts = (args.out or (TRANSCRIPT_DIR / f"{stem}_cuts.json")).resolve()
    out_script = out_cuts.with_name(f"{stem}_clean_script.md")

    ensure_not_inside_raw(out_cuts)
    ensure_not_inside_raw(out_script)
    out_cuts.parent.mkdir(parents=True, exist_ok=True)

    print(f"Video analizado: {video_path.name}")
    print(
        f"Orientación    : {video_info['orientation_label']} "
        f"({video_info['display_width']}x{video_info['display_height']} @ {video_info['fps']} fps)"
    )

    if transcript_json.exists():
        t_data = json.loads(transcript_json.read_text(encoding="utf-8-sig"))
        words = t_data.get("words", [])
        blocks = detect_speech_blocks_from_words(
            words=words,
            duration=video_info["duration"],
            min_silence=args.min_silence,
            pad_start=args.pad_start,
            pad_end=args.pad_end,
            merge_gap=args.merge_gap,
        )
        source_mode = "word_timestamps"
        mark_repeated_takes(
            blocks,
            similarity_threshold=args.repeat_similarity,
            prefix_words=args.prefix_words,
        )
    else:
        print(
            f"AVISO: No se encontró {transcript_json}. Usando detección de silencios de FFmpeg (sin detección de tomas repetidas)."
        )
        blocks = detect_speech_blocks_ffmpeg_fallback(
            video_path=video_path,
            duration=video_info["duration"],
            min_silence=args.min_silence,
            noise_db=args.noise_db,
            pad_start=args.pad_start,
            pad_end=args.pad_end,
        )
        source_mode = "ffmpeg_silencedetect"

    kept = [b for b in blocks if b["keep"]]
    removed = [b for b in blocks if not b["keep"]]
    kept_dur = round(sum(b["end"] - b["start"] for b in kept), 3)
    saved_dur = round(max(0.0, video_info["duration"] - kept_dur), 3)

    try:
        rel_video = str(video_path.relative_to(PROJECT_ROOT))
    except ValueError:
        rel_video = str(video_path)

    cuts_payload = {
        "source_video": rel_video,
        "source_video_abs": str(video_path),
        "video_info": video_info,
        "settings": {
            "source_mode": source_mode,
            "min_silence": args.min_silence,
            "pad_start": args.pad_start,
            "pad_end": args.pad_end,
            "merge_gap": args.merge_gap,
            "repeat_similarity": args.repeat_similarity,
        },
        "summary": {
            "original_duration": video_info["duration"],
            "estimated_clean_duration": kept_dur,
            "removed_duration": saved_dur,
            "kept_blocks": len(kept),
            "removed_repeat_blocks": len(removed),
        },
        "segments": blocks,
    }

    out_cuts.write_text(json.dumps(cuts_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    # Generar guion limpio en Markdown para PAUSA 1
    md_lines = [
        f"# Propuesta de Corte Limpio — {video_path.name}",
        "",
        f"- **Orientación detectada:** {video_info['orientation_label']} (`{video_info['display_width']}x{video_info['display_height']}` @ `{video_info['fps']} fps`)",
        f"- **Duración original:** `{fmt_ts(video_info['duration'])}` ({video_info['duration']}s)",
        f"- **Duración limpia estimada:** `{fmt_ts(kept_dur)}` ({kept_dur}s) — ahorro de `{saved_dur}s`",
        f"- **Márgenes de protección de palabras:** `-{args.pad_start}s` inicio / `+{args.pad_end}s` final",
        f"- **Archivo de cortes editable:** `{out_cuts.name}`",
        "",
        "## Guion limpio propuesto (bloques conservados)",
        "",
    ]
    clean_cursor = 0.0
    for b in kept:
        seg_len = b["end"] - b["start"]
        md_lines.append(
            f"- **#{b['id']}** `[Orig {fmt_ts(b['start'])}–{fmt_ts(b['end'])} | Limpio {fmt_ts(clean_cursor)}–{fmt_ts(clean_cursor + seg_len)}]` {b['text']}"
        )
        clean_cursor += seg_len

    if removed:
        md_lines.extend(["", "## Tomas repetidas propuestas para eliminar", ""])
        for b in removed:
            md_lines.append(
                f"- ~~**#{b['id']}** `[{fmt_ts(b['start'])}–{fmt_ts(b['end'])}]` {b['text']}~~ *(motivo: {b['reason']})*"
            )

    out_script.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print("\nPropuesta generada (lista para PAUSA 1):")
    print(f"  - Cortes JSON  : {out_cuts}")
    print(f"  - Guion limpio : {out_script}")
    print(
        f"  - Resumen      : {len(kept)} bloques conservados, {len(removed)} tomas repetidas descartadas, "
        f"{video_info['duration']}s -> {kept_dur}s (-{saved_dur}s)"
    )
    return 0


def resolve_segment_source(seg: dict[str, Any], top_data: dict[str, Any]) -> Path:
    """Resuelve la ruta de video de solo lectura para un segmento (single o multi-clip)."""
    cand_abs = seg.get("source_video_abs") or top_data.get("source_video_abs")
    if cand_abs:
        p = Path(cand_abs)
        if p.exists():
            return p
    cand_rel = seg.get("source_video") or top_data.get("source_video")
    if cand_rel:
        p = (PROJECT_ROOT / cand_rel).resolve()
        if p.exists():
            return p
    raise FileNotFoundError(f"No se encontró el video original para el segmento {seg.get('id')}.")


def cmd_apply(args: argparse.Namespace) -> int:
    cuts_path = args.cuts.resolve()
    if not cuts_path.exists():
        print(f"ERROR: No existe el archivo de cortes: {cuts_path}", file=sys.stderr)
        return 1

    data = json.loads(cuts_path.read_text(encoding="utf-8-sig"))
    kept_segments = [s for s in data.get("segments", []) if s.get("keep", True)]
    if not kept_segments:
        print("ERROR: No hay segmentos marcados con keep=true en el archivo de cortes.", file=sys.stderr)
        return 1

    first_video = resolve_segment_source(kept_segments[0], data)
    video_info = data.get("video_info") or probe_video(first_video)

    stem = data.get("project_name") or first_video.stem
    out_video = (args.out or (OUT_DIR / f"{stem}_clean.mp4")).resolve()
    timeline_json = (TRANSCRIPT_DIR / f"{stem}_clean_timeline.json").resolve()
    ensure_not_inside_raw(out_video)
    ensure_not_inside_raw(timeline_json)
    out_video.parent.mkdir(parents=True, exist_ok=True)
    timeline_json.parent.mkdir(parents=True, exist_ok=True)

    ffmpeg = check_binary("ffmpeg")
    fade = max(0.0, float(args.audio_fade))

    print(f"Aplicando {len(kept_segments)} segmentos aprobados para '{stem}' (raw/ intacto)...")
    print(f"Orientación: {video_info['orientation_label']}")

    timeline_map: list[dict[str, Any]] = []
    clean_cursor = 0.0

    with tempfile.TemporaryDirectory(prefix="videoai_cuts_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        concat_entries: list[str] = []

        for idx, seg in enumerate(kept_segments, start=1):
            seg_video = resolve_segment_source(seg, data)
            start = max(0.0, float(seg["start"]))
            end = float(seg["end"])
            dur = round(end - start, 3)
            if dur <= 0.03:
                continue

            part_file = tmp_path / f"part_{idx:04d}.mp4"
            actual_fade = min(fade, dur / 4.0)
            af_filters: list[str] = []
            if actual_fade > 0.002:
                fade_out_start = max(0.0, dur - actual_fade)
                af_filters.append(f"afade=t=in:st=0:d={actual_fade:.4f}")
                af_filters.append(f"afade=t=out:st={fade_out_start:.4f}:d={actual_fade:.4f}")

            cmd = [
                ffmpeg,
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-ss",
                f"{start:.3f}",
                "-to",
                f"{end:.3f}",
                "-i",
                str(seg_video),
                "-c:v",
                "libx264",
                "-preset",
                args.preset,
                "-crf",
                str(args.crf),
                "-pix_fmt",
                "yuv420p",
                "-r",
                str(video_info.get("fps", 24)),
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-ar",
                "48000",
                "-ac",
                "2",
            ]
            if af_filters:
                cmd.extend(["-af", ",".join(af_filters)])
            cmd.extend(["-movflags", "+faststart", str(part_file)])

            subprocess.run(cmd, check=True)
            safe_path = str(part_file).replace("\\", "/").replace("'", "'\\''")
            concat_entries.append(f"file '{safe_path}'")

            try:
                rel_seg_src = str(seg_video.relative_to(PROJECT_ROOT)).replace("\\", "/")
            except ValueError:
                rel_seg_src = str(seg_video)

            timeline_map.append(
                {
                    "id": seg.get("id", idx),
                    "source_video": rel_seg_src,
                    "orig_start": round(start, 3),
                    "orig_end": round(end, 3),
                    "clean_start": round(clean_cursor, 3),
                    "clean_end": round(clean_cursor + dur, 3),
                    "duration": dur,
                    "text": seg.get("text", ""),
                }
            )
            clean_cursor += dur

        concat_list = tmp_path / "concat.txt"
        concat_list.write_text("\n".join(concat_entries) + "\n", encoding="utf-8")

        concat_cmd = [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_list),
            "-c",
            "copy",
            "-movflags",
            "+faststart",
            str(out_video),
        ]
        subprocess.run(concat_cmd, check=True)

    clean_info = probe_video(out_video)
    timeline_payload = {
        "source_video": data.get("source_video") or [s["source_video"] for s in timeline_map],
        "clean_video": str(out_video.relative_to(PROJECT_ROOT)).replace("\\", "/")
        if PROJECT_ROOT in out_video.parents
        else str(out_video),
        "clean_video_abs": str(out_video),
        "video_info": clean_info,
        "markers": data.get("markers", []),
        "segments": timeline_map,
    }
    timeline_json.write_text(json.dumps(timeline_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\nCorte limpio generado:")
    print(f"  - Video limpio   : {out_video} ({clean_info['duration']}s, {clean_info['orientation_label']})")
    print(f"  - Timeline JSON  : {timeline_json}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Propone y aplica limpieza de silencios y tomas repetidas con FFmpeg sin morder palabras."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_prop = sub.add_parser("propose", help="Genera propuesta de cortes y guion limpio (para PAUSA 1)")
    p_prop.add_argument("video", type=Path, help="Ruta al video en raw/")
    p_prop.add_argument("--transcript", type=Path, default=None, help="JSON de palabras en transcript/")
    p_prop.add_argument("--out", type=Path, default=None, help="Ruta de salida para cuts.json")
    p_prop.add_argument("--min-silence", type=float, default=0.65, help="Silencio mínimo a recortar en segundos (default: 0.65)")
    p_prop.add_argument("--pad-start", type=float, default=0.12, help="Margen antes del inicio de palabra en segundos (default: 0.12)")
    p_prop.add_argument("--pad-end", type=float, default=0.15, help="Margen después del final de palabra en segundos (default: 0.15)")
    p_prop.add_argument("--merge-gap", type=float, default=0.15, help="Fusionar bloques separados por menos de N segundos (default: 0.15)")
    p_prop.add_argument("--repeat-similarity", type=float, default=0.65, help="Umbral de similitud para detectar tomas repetidas (default: 0.65)")
    p_prop.add_argument("--prefix-words", type=int, default=3, help="Palabras iniciales compartidas para marcar reinicio de toma (default: 3)")
    p_prop.add_argument("--noise-db", type=float, default=-32.0, help="Umbral de ruido dB para fallback sin transcripción (default: -32)")
    p_prop.set_defaults(func=cmd_propose)

    p_app = sub.add_parser("apply", help="Aplica el cuts.json aprobado y genera out/<nombre>_clean.mp4")
    p_app.add_argument("cuts", type=Path, help="Archivo transcript/<nombre>_cuts.json aprobado")
    p_app.add_argument("--out", type=Path, default=None, help="Video limpio de salida (default: out/<nombre>_clean.mp4)")
    p_app.add_argument("--audio-fade", type=float, default=0.015, help="Micro-fade de audio en cada corte en segundos (default: 0.015)")
    p_app.add_argument("--crf", type=int, default=18, help="Calidad x264 CRF (default: 18)")
    p_app.add_argument("--preset", default="fast", help="Preset x264 (default: fast)")
    p_app.set_defaults(func=cmd_apply)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
