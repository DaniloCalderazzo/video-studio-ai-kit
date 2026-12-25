# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = []
# ///
"""
Extractor local de competencia y referentes virales (0 tokens) usando yt-dlp + FFmpeg.

Capacidades:
- Buscar videos de un tema en YouTube/Shorts (`search "tema" --max-results 8`)
- Analizar una o varias URLs (YouTube, Shorts, Reels, TikTok) obteniendo:
  - Metadatos (vistas, likes, comentarios, duración, canal, ratio de engagement)
  - Subtítulos/transcripción (VTT/SRT limpio si existen)
  - Opcional (--extract-frames): descarga temporal de baja resolución para extraer
    tira de los primeros 5 segundos (gancho visual) y conteo de cortes de escena
    con FFmpeg, borrando el video temporal al finalizar.

Uso:
  uv run scripts/competitor_fetch.py search "edicion de video con ia" --max-results 5 --out campaigns/demo/02_competitors.json
  uv run scripts/competitor_fetch.py analyze "https://youtu.be/..." --out-dir campaigns/demo/refs --extract-frames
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


def ensure_not_inside_raw(path: Path) -> None:
    resolved = path.resolve()
    if resolved == RAW_DIR or RAW_DIR in resolved.parents:
        raise RuntimeError(f"BLOQUEADO POR REGLA #1: No se permite escribir dentro de raw/: {resolved}")


def check_binary(name: str) -> str:
    found = shutil.which(name)
    if not found:
        raise FileNotFoundError(f"No se encontró '{name}' en PATH.")
    return found


def run_ytdlp_json(target: str, extra_args: list[str] | None = None) -> list[dict[str, Any]]:
    ytdlp = check_binary("yt-dlp")
    cmd = [
        ytdlp,
        "--skip-download",
        "--dump-json",
        "--no-warnings",
        "--ignore-errors",
        *(extra_args or []),
        target,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    items: list[dict[str, Any]] = []
    for line in res.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            items.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return items


def summarize_entry(d: dict[str, Any]) -> dict[str, Any]:
    views = int(d.get("view_count") or 0)
    likes = int(d.get("like_count") or 0)
    comments = int(d.get("comment_count") or 0)
    subs = int(d.get("channel_follower_count") or 0)
    duration = float(d.get("duration") or 0.0)
    width = int(d.get("width") or 0)
    height = int(d.get("height") or 0)
    orientation = "9:16" if height > width and height > 0 else ("16:9" if width > 0 else "unknown")

    return {
        "id": d.get("id"),
        "title": d.get("title"),
        "url": d.get("webpage_url") or d.get("url"),
        "platform": d.get("extractor_key") or d.get("extractor"),
        "channel": d.get("channel") or d.get("uploader"),
        "upload_date": d.get("upload_date"),
        "duration_sec": round(duration, 2),
        "orientation": orientation,
        "views": views,
        "likes": likes,
        "comments": comments,
        "channel_subs": subs,
        "like_rate_pct": round((likes / views) * 100, 2) if views > 0 else None,
        "views_to_subs_ratio": round(views / subs, 2) if subs > 0 else None,
        "tags": (d.get("tags") or [])[:12],
        "description_snippet": (d.get("description") or "")[:360],
    }


def clean_vtt_text(vtt_path: Path) -> str:
    raw = vtt_path.read_text(encoding="utf-8", errors="ignore")
    lines: list[str] = []
    seen_last = ""
    for line in raw.splitlines():
        s = line.strip()
        if not s or s.startswith("WEBVTT") or s.startswith("Kind:") or s.startswith("Language:"):
            continue
        if "-->" in s or s.isdigit():
            continue
        s = re.sub(r"<[^>]+>", "", s).strip()
        if s and s != seen_last:
            lines.append(s)
            seen_last = s
    return " ".join(lines)


def cmd_search(args: argparse.Namespace) -> int:
    query = f"ytsearch{args.max_results}:{args.query}"
    print(f"Buscando hasta {args.max_results} referentes para: '{args.query}'...")
    raw_entries = run_ytdlp_json(query, ["--flat-playlist"] if args.fast else [])
    summaries = [summarize_entry(e) for e in raw_entries]
    summaries.sort(key=lambda x: x.get("views") or 0, reverse=True)

    payload = {
        "query": args.query,
        "count": len(summaries),
        "results": summaries,
    }

    if args.out:
        out_path = args.out.resolve()
        ensure_not_inside_raw(out_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Resultados guardados en: {out_path} ({len(summaries)} videos)")
    else:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def cmd_analyze(args: argparse.Namespace) -> int:
    ytdlp = check_binary("yt-dlp")
    ffmpeg = check_binary("ffmpeg")
    out_dir = args.out_dir.resolve()
    ensure_not_inside_raw(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    report: list[dict[str, Any]] = []
    for idx, url in enumerate(args.urls, start=1):
        print(f"[{idx}/{len(args.urls)}] Analizando referente: {url}")
        entries = run_ytdlp_json(url)
        if not entries:
            print(f"  AVISO: No se pudieron extraer metadatos de {url}", file=sys.stderr)
            continue

        info = summarize_entry(entries[0])
        vid_id = info.get("id") or f"ref_{idx:02d}"

        with tempfile.TemporaryDirectory(prefix="videoai_ref_") as tmp_dir:
            tmp_path = Path(tmp_dir)
            # 1) Intentar descargar subtítulos automáticos o manuales (0 tokens)
            sub_cmd = [
                ytdlp,
                "--skip-download",
                "--write-subs",
                "--write-auto-subs",
                "--sub-langs",
                args.sub_langs,
                "--sub-format",
                "vtt",
                "-o",
                str(tmp_path / "%(id)s.%(ext)s"),
                url,
            ]
            subprocess.run(sub_cmd, capture_output=True, text=True)
            vtts = list(tmp_path.glob("*.vtt"))
            if vtts:
                transcript_text = clean_vtt_text(vtts[0])
                t_file = out_dir / f"{vid_id}_transcript.txt"
                t_file.write_text(transcript_text + "\n", encoding="utf-8")
                info["transcript_file"] = str(t_file)
                info["transcript_preview"] = transcript_text[:400]
            else:
                info["transcript_file"] = None

            # 2) Opcional: bajar video ligero temporal para analizar gancho (0-5s) y cortes de escena
            if args.extract_frames:
                dl_file = tmp_path / f"{vid_id}.mp4"
                dl_cmd = [
                    ytdlp,
                    "-f",
                    "mp4[height<=480]/best[height<=480]/best",
                    "-o",
                    str(dl_file),
                    url,
                ]
                dl_res = subprocess.run(dl_cmd, capture_output=True, text=True)
                actual_files = [p for p in tmp_path.glob(f"{vid_id}.*") if p.suffix.lower() in {".mp4", ".webm", ".mkv"}]
                if dl_res.returncode == 0 and actual_files:
                    vfile = actual_files[0]
                    hook_sheet = out_dir / f"{vid_id}_hook_5s.jpg"
                    subprocess.run(
                        [
                            ffmpeg,
                            "-y",
                            "-hide_banner",
                            "-loglevel",
                            "error",
                            "-t",
                            "5",
                            "-i",
                            str(vfile),
                            "-vf",
                            "fps=1,scale=240:-1,tile=5x1",
                            str(hook_sheet),
                        ],
                        check=False,
                    )
                    if hook_sheet.exists():
                        info["hook_sheet"] = str(hook_sheet)

                    # Detectar cortes de escena para medir ritmo de edición
                    sc_res = subprocess.run(
                        [
                            ffmpeg,
                            "-hide_banner",
                            "-i",
                            str(vfile),
                            "-vf",
                            "select='gt(scene,0.32)',showinfo",
                            "-f",
                            "null",
                            "-",
                        ],
                        capture_output=True,
                        text=True,
                    )
                    cut_times = [
                        round(float(m), 2)
                        for m in re.findall(r"pts_time:([0-9.]+)", sc_res.stderr)
                    ]
                    dur = info["duration_sec"] or 1.0
                    info["detected_scene_cuts"] = len(cut_times)
                    info["avg_sec_per_cut"] = round(dur / max(1, len(cut_times) + 1), 2)
                    info["first_cut_times"] = cut_times[:15]

        report.append(info)

    summary_file = out_dir / "competitor_report.json"
    summary_file.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nReporte de competencia generado: {summary_file} ({len(report)} referentes)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Investigación local de videos referentes con yt-dlp + FFmpeg.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_search = sub.add_parser("search", help="Buscar referentes por tema en YouTube/Shorts")
    p_search.add_argument("query", help="Tema o palabras clave de búsqueda")
    p_search.add_argument("--max-results", type=int, default=6, help="Cantidad de resultados (default: 6)")
    p_search.add_argument("--fast", action="store_true", help="Búsqueda rápida solo con playlist plana")
    p_search.add_argument("--out", type=Path, default=None, help="Archivo JSON de salida")
    p_search.set_defaults(func=cmd_search)

    p_an = sub.add_parser("analyze", help="Analizar URLs de YouTube/Shorts/Reels/TikTok")
    p_an.add_argument("urls", nargs="+", help="Una o más URLs de referentes")
    p_an.add_argument("--out-dir", type=Path, required=True, help="Carpeta destino para reporte, transcripciones y frames")
    p_an.add_argument("--sub-langs", default="es,es-419,en", help="Idiomas de subtítulos a buscar (default: es,es-419,en)")
    p_an.add_argument("--extract-frames", action="store_true", help="Extraer tira del gancho (0-5s) y medir ritmo de cortes")
    p_an.set_defaults(func=cmd_analyze)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
