# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = [
#   "pillow>=10.0.0",
# ]
# ///
"""
Auditor de Control de Calidad (QA) Técnico y Visual en local (0 tokens) para videos sociales.

Revisa automáticamente:
1. Metadatos de video/audio (`ffprobe`): códec, yuv420p, fps, relación de aspecto, resolución, duración.
2. Niveles de audio (`ffmpeg ebur128`): Integrated LUFS y True Peak dBTP frente al perfil de la plataforma.
3. Silencios muertos prolongados (`ffmpeg silencedetect` > 1.5 s).
4. Hoja de contacto visual (`qa_safezone_sheet.jpg`) con **guías de zonas seguras superpuestas**
   (márgenes UI de Reels/Shorts/TikTok o YouTube) para inspección visual rápida con `read_file`.

Uso:
  uv run scripts/qa_audit.py out/Video1_Video2_final.mp4 --platform reels_9x16 --out-dir campaigns/demo/10_qa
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

from PIL import Image, ImageDraw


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


def probe_full(video_path: Path) -> dict[str, Any]:
    ffprobe = check_binary("ffprobe")
    res = subprocess.run(
        [ffprobe, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(video_path)],
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(res.stdout)
    v = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    a = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)
    if not v:
        raise ValueError("El archivo no tiene pista de video.")
    w, h = int(v.get("width", 0)), int(v.get("height", 0))
    fps_s = v.get("r_frame_rate") or "30/1"
    fn, fd = fps_s.split("/")
    fps = round(float(fn) / float(fd), 3) if float(fd) else 30.0
    dur = float(data.get("format", {}).get("duration") or v.get("duration") or 0.0)
    return {
        "width": w,
        "height": h,
        "orientation": "9:16" if h > w else "16:9",
        "fps": fps,
        "duration_sec": round(dur, 3),
        "video_codec": v.get("codec_name"),
        "pix_fmt": v.get("pix_fmt"),
        "has_audio": a is not None,
        "audio_codec": a.get("codec_name") if a else None,
        "audio_sample_rate": int(a.get("sample_rate", 0)) if a else None,
        "size_mb": round(video_path.stat().st_size / (1024 * 1024), 2),
    }


def measure_ebur128(video_path: Path) -> dict[str, float | None]:
    ffmpeg = check_binary("ffmpeg")
    res = subprocess.run(
        [ffmpeg, "-hide_banner", "-i", str(video_path), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True,
        text=True,
    )
    lufs = None
    tp = None
    m_i = re.findall(r"Integrated loudness:.*?I:\s*(-?[0-9.]+)\s*LUFS", res.stderr, flags=re.S)
    m_tp = re.findall(r"True peak:.*?Peak:\s*(-?[0-9.]+)\s*dBFS", res.stderr, flags=re.S)
    if m_i:
        lufs = float(m_i[-1])
    if m_tp:
        tp = float(m_tp[-1])
    return {"integrated_lufs": lufs, "true_peak_dbtp": tp}


def detect_long_silences(video_path: Path, min_sec: float = 1.5) -> list[dict[str, float]]:
    ffmpeg = check_binary("ffmpeg")
    res = subprocess.run(
        [ffmpeg, "-hide_banner", "-i", str(video_path), "-vn", "-af", f"silencedetect=noise=-38dB:d={min_sec}", "-f", "null", "-"],
        capture_output=True,
        text=True,
    )
    silences: list[dict[str, float]] = []
    cur_start: float | None = None
    for line in res.stderr.splitlines():
        ms = re.search(r"silence_start:\s*([0-9.]+)", line)
        me = re.search(r"silence_end:\s*([0-9.]+)\s*\|\s*silence_duration:\s*([0-9.]+)", line)
        if ms:
            cur_start = float(ms.group(1))
        elif me and cur_start is not None:
            silences.append(
                {
                    "start": round(cur_start, 2),
                    "end": round(float(me.group(1)), 2),
                    "duration": round(float(me.group(2)), 2),
                }
            )
            cur_start = None
    return silences


def build_safezone_sheet(
    video_path: Path,
    duration: float,
    orientation: str,
    safe_margins: dict[str, int],
    ref_w: int,
    ref_h: int,
    out_sheet: Path,
    num_frames: int = 8,
) -> None:
    ffmpeg = check_binary("ffmpeg")
    with tempfile.TemporaryDirectory(prefix="videoai_qa_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        frames: list[Image.Image] = []
        # Puntos clave incluyendo el gancho inicial (0.5s y 2.0s) y distribución equitativa
        step = max(0.2, duration / max(1, num_frames))
        timestamps = sorted(
            {
                round(min(max(0.15, duration - 0.15), t), 2)
                for t in ([0.5, min(2.0, duration * 0.25)] + [i * step + step * 0.4 for i in range(num_frames)])
            }
        )[:num_frames]

        for idx, ts in enumerate(timestamps, start=1):
            fp = tmp_path / f"f_{idx:02d}.jpg"
            subprocess.run(
                [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{ts:.2f}", "-i", str(video_path), "-frames:v", "1", str(fp)],
                check=False,
            )
            if not fp.exists():
                continue
            im = Image.open(fp).convert("RGBA")
            # Escalar a miniatura legible manteniendo relación de aspecto
            target_w = 270 if orientation == "9:16" else 420
            scale = target_w / im.width
            target_h = int(round(im.height * scale))
            im = im.resize((target_w, target_h), Image.Resampling.LANCZOS)

            # Dibujar zonas prohibidas (rojo terracota semitransparente) y borde seguro
            overlay = Image.new("RGBA", im.size, (0, 0, 0, 0))
            draw = ImageDraw.Draw(overlay)
            top_px = int(round((safe_margins["top"] / ref_h) * target_h))
            bot_px = int(round((safe_margins["bottom"] / ref_h) * target_h))
            left_px = int(round((safe_margins["left"] / ref_w) * target_w))
            right_px = int(round((safe_margins["right"] / ref_w) * target_w))

            mask_col = (168, 79, 42, 72)
            draw.rectangle([0, 0, target_w, top_px], fill=mask_col)
            draw.rectangle([0, target_h - bot_px, target_w, target_h], fill=mask_col)
            draw.rectangle([0, top_px, left_px, target_h - bot_px], fill=mask_col)
            draw.rectangle([target_w - right_px, top_px, target_w, target_h - bot_px], fill=mask_col)
            draw.rectangle(
                [left_px, top_px, target_w - right_px, target_h - bot_px],
                outline=(215, 195, 161, 220),
                width=2,
            )
            # Etiqueta de tiempo
            draw.rectangle([6, 6, 86, 28], fill=(30, 45, 26, 210))
            draw.text((12, 10), f"{ts:05.2f}s", fill=(244, 237, 225, 255))

            composed = Image.alpha_composite(im, overlay).convert("RGB")
            frames.append(composed)

        if not frames:
            return
        cols = 4 if len(frames) >= 4 else len(frames)
        rows = (len(frames) + cols - 1) // cols
        fw, fh = frames[0].size
        sheet = Image.new("RGB", (cols * fw, rows * fh), (30, 45, 26))
        for i, fr in enumerate(frames):
            r, c = divmod(i, cols)
            sheet.paste(fr, (c * fw, r * fh))
        sheet.save(out_sheet, quality=90)


def main() -> int:
    parser = argparse.ArgumentParser(description="Auditoría técnica y visual de QA local (0 tokens).")
    parser.add_argument("video", type=Path, help="Video a auditar (solo lectura)")
    parser.add_argument("--platform", default="auto", help="youtube_16x9, shorts_9x16, reels_9x16, tiktok_9x16 o auto")
    parser.add_argument("--out-dir", type=Path, required=True, help="Carpeta destino para qa_report y qa_safezone_sheet.jpg")
    args = parser.parse_args()

    vid = args.video.resolve()
    out_dir = args.out_dir.resolve()
    if not vid.exists():
        print(f"ERROR: No existe el video: {vid}", file=sys.stderr)
        return 1
    ensure_not_inside_raw(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    meta = probe_full(vid)
    platform = args.platform
    if platform == "auto":
        platform = "reels_9x16" if meta["orientation"] == "9:16" else "youtube_16x9"

    specs_all = json.loads(SPECS_PATH.read_text(encoding="utf-8-sig"))["platforms"]
    spec = specs_all.get(platform, specs_all["reels_9x16"])

    audio_stats = measure_ebur128(vid) if meta["has_audio"] else {"integrated_lufs": None, "true_peak_dbtp": None}
    silences = detect_long_silences(vid, min_sec=1.5) if meta["has_audio"] else []

    checks: list[dict[str, str]] = []

    def add_check(name: str, status: str, detail: str) -> None:
        checks.append({"check": name, "status": status, "detail": detail})

    add_check(
        "Códec y píxeles",
        "PASS" if meta["video_codec"] == "h264" and meta["pix_fmt"] == "yuv420p" else "WARN",
        f"{meta['video_codec']} / {meta['pix_fmt']}",
    )
    add_check(
        "Orientación",
        "PASS" if meta["orientation"] == spec["orientation"] else "FAIL",
        f"Detectado {meta['orientation']} ({meta['width']}x{meta['height']}), esperado {spec['orientation']}",
    )
    max_dur = spec.get("max_duration_sec")
    if max_dur and meta["duration_sec"] > max_dur:
        add_check("Duración plataforma", "WARN", f"{meta['duration_sec']}s supera límite sugerido de {max_dur}s")
    else:
        add_check("Duración plataforma", "PASS", f"{meta['duration_sec']}s")

    lufs = audio_stats["integrated_lufs"]
    tp = audio_stats["true_peak_dbtp"]
    target_lufs = float(spec.get("target_lufs", -16.0))
    if lufs is not None:
        diff = abs(lufs - target_lufs)
        add_check(
            "Sonoridad LUFS",
            "PASS" if diff <= 2.5 else "WARN",
            f"{lufs:.1f} LUFS (objetivo {target_lufs:.1f} LUFS para {platform})",
        )
    else:
        add_check("Sonoridad LUFS", "WARN", "No se detectó pista de audio o nivel medible")

    if tp is not None:
        add_check(
            "True Peak (clipping)",
            "PASS" if tp <= -0.5 else "FAIL",
            f"{tp:.2f} dBTP (recomendado <= -1.0 dBTP)",
        )

    add_check(
        "Silencios muertos (>1.5s)",
        "PASS" if not silences else "WARN",
        f"{len(silences)} detectado(s)" + (f": {silences}" if silences else ""),
    )

    sheet_path = out_dir / f"{vid.stem}_qa_safezone_sheet.jpg"
    build_safezone_sheet(
        video_path=vid,
        duration=meta["duration_sec"],
        orientation=meta["orientation"],
        safe_margins=spec["safe_margins_px"],
        ref_w=int(spec["width"]),
        ref_h=int(spec["height"]),
        out_sheet=sheet_path,
    )

    overall = "FAIL" if any(c["status"] == "FAIL" for c in checks) else ("WARN" if any(c["status"] == "WARN" for c in checks) else "PASS")
    report = {
        "video": str(vid),
        "platform": platform,
        "overall_status": overall,
        "metadata": meta,
        "audio_stats": audio_stats,
        "long_silences": silences,
        "safezone_sheet": str(sheet_path),
        "checks": checks,
    }

    json_out = out_dir / f"{vid.stem}_qa_report.json"
    md_out = out_dir / f"{vid.stem}_qa_report.md"
    json_out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    md_lines = [
        f"# Reporte QA — `{vid.name}` ({overall})",
        "",
        f"- **Plataforma evaluada:** `{platform}` (`{spec['label']}`)",
        f"- **Specs:** `{meta['width']}x{meta['height']}` @ `{meta['fps']} fps` | `{meta['duration_sec']} s` | `{meta['size_mb']} MB`",
        f"- **Hoja de zonas seguras:** `{sheet_path.name}` *(inspeccionar visualmente con `read_file`)*",
        "",
        "| Chequeo | Estado | Detalle |",
        "| --- | --- | --- |",
    ]
    for c in checks:
        md_lines.append(f"| {c['check']} | **{c['status']}** | {c['detail']} |")
    md_out.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(f"QA completado [{overall}]:")
    print(f"  - Reporte MD  : {md_out}")
    print(f"  - Reporte JSON: {json_out}")
    print(f"  - Zonas seguras: {sheet_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
