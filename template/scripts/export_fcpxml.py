# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = []
# ///
"""
Exportador básico de FCPXML (Final Cut Pro v1.10) en xml/<nombre>.fcpxml.

- Regla #1: Referencia el video original en raw/ en modo solo lectura (sin moverlo ni recodificarlo).
- Convierte los cortes aprobados (transcript/<nombre>_cuts.json) en una línea de tiempo FCPXML.
- Si se pasa opcionalmente el Plan Visual (transcript/<nombre>_visual_plan.json), inserta
  marcadores en la línea de tiempo indicando dónde entran gráficos, zooms y SFX.

Uso:
    uv run scripts/export_fcpxml.py transcript/mi_video_cuts.json
    uv run scripts/export_fcpxml.py transcript/mi_video_cuts.json --plan transcript/mi_video_visual_plan.json
"""

from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = (PROJECT_ROOT / "raw").resolve()
XML_DIR = PROJECT_ROOT / "xml"


def ensure_not_inside_raw(path: Path) -> None:
    resolved = path.resolve()
    if resolved == RAW_DIR or RAW_DIR in resolved.parents:
        raise RuntimeError(
            f"BLOQUEADO POR REGLA #1: No se permite escribir dentro de raw/: {resolved}"
        )


def sec_to_fcp_time(seconds: float, fps: float) -> str:
    """Convierte segundos a tiempo racional alineado a frame (ej. 1001/30000s o 30/30s)."""
    fps_int = max(1, int(round(fps)))
    frames = max(0, int(round(seconds * fps_int)))
    frac = Fraction(frames, fps_int)
    if frac.denominator == 1:
        return f"{frac.numerator}s"
    return f"{frac.numerator}/{frac.denominator}s"


def frame_duration_str(fps: float) -> str:
    fps_int = max(1, int(round(fps)))
    return f"1/{fps_int}s"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Genera un archivo FCPXML básico para Final Cut Pro en xml/<nombre>.fcpxml."
    )
    parser.add_argument("cuts", type=Path, help="Archivo transcript/<nombre>_cuts.json aprobado")
    parser.add_argument("--plan", type=Path, default=None, help="Opcional: transcript/<nombre>_visual_plan.json para añadir marcadores")
    parser.add_argument("--out", type=Path, default=None, help="Salida FCPXML (default: xml/<nombre>.fcpxml)")
    args = parser.parse_args()

    cuts_path = args.cuts.resolve()
    if not cuts_path.exists():
        print(f"ERROR: No existe el archivo de cortes: {cuts_path}", file=sys.stderr)
        return 1

    data = json.loads(cuts_path.read_text(encoding="utf-8-sig"))
    video_path = Path(data["source_video_abs"])
    if not video_path.exists():
        video_path = (PROJECT_ROOT / data["source_video"]).resolve()

    vinfo = data["video_info"]
    fps = float(vinfo.get("fps", 30.0))
    width = int(vinfo.get("display_width", vinfo.get("width", 1920)))
    height = int(vinfo.get("display_height", vinfo.get("height", 1080)))
    orig_dur = float(vinfo.get("duration", 0.0))

    kept = [s for s in data.get("segments", []) if s.get("keep", True)]
    if not kept:
        print("ERROR: No hay segmentos aprobados (keep=true) para exportar.", file=sys.stderr)
        return 1

    stem = video_path.stem
    out_xml = (args.out or (XML_DIR / f"{stem}.fcpxml")).resolve()
    ensure_not_inside_raw(out_xml)
    out_xml.parent.mkdir(parents=True, exist_ok=True)

    visual_markers: list[tuple[float, str, str]] = []
    if args.plan and args.plan.exists():
        plan = json.loads(args.plan.read_text(encoding="utf-8-sig"))
        for g in plan.get("graphics", []):
            visual_markers.append(
                (float(g.get("start", 0.0)), f"Gráfico: {g.get('note') or g.get('source', 'overlay')}", "graphic")
            )
        for z in plan.get("zooms", []):
            visual_markers.append(
                (float(z.get("start", 0.0)), f"Zoom {z.get('scale', 1.12)}x: {z.get('note', '')}".strip(), "zoom")
            )
        for s in plan.get("sfx", []):
            visual_markers.append(
                (float(s.get("at", 0.0)), f"SFX: {s.get('file', '')} ({s.get('volume_db', -18)}dB)", "sfx")
            )

    fcpxml = ET.Element("fcpxml", version="1.10")
    resources = ET.SubElement(fcpxml, "resources")

    fmt_name = f"FFVideoFormat{height}p{int(round(fps))}"
    ET.SubElement(
        resources,
        "format",
        id="r1",
        name=fmt_name,
        frameDuration=frame_duration_str(fps),
        width=str(width),
        height=str(height),
    )

    asset_el = ET.SubElement(
        resources,
        "asset",
        id="r2",
        name=video_path.name,
        start="0s",
        duration=sec_to_fcp_time(orig_dur, fps),
        hasVideo="1",
        hasAudio="1",
        format="r1",
    )
    ET.SubElement(asset_el, "media-rep", kind="original-media", src=video_path.as_uri())

    library = ET.SubElement(fcpxml, "library")
    event = ET.SubElement(library, "event", name="{{STUDIO_NAME}}")
    project = ET.SubElement(event, "project", name=f"{stem}_edit")

    total_clean = sum(max(0.0, float(s["end"]) - float(s["start"])) for s in kept)
    sequence = ET.SubElement(
        project,
        "sequence",
        format="r1",
        duration=sec_to_fcp_time(total_clean, fps),
        tcStart="0s",
        tcFormat="NDF",
        audioLayout="stereo",
        audioRate="48k",
    )
    spine = ET.SubElement(sequence, "spine")

    timeline_cursor = 0.0
    for idx, seg in enumerate(kept, start=1):
        start = max(0.0, float(seg["start"]))
        dur = max(0.0, float(seg["end"]) - start)
        if dur <= 0.03:
            continue

        clip_el = ET.SubElement(
            spine,
            "asset-clip",
            name=f"{stem}_seg_{idx:03d}",
            ref="r2",
            offset=sec_to_fcp_time(timeline_cursor, fps),
            start=sec_to_fcp_time(start, fps),
            duration=sec_to_fcp_time(dur, fps),
            format="r1",
            tcFormat="NDF",
        )

        # Insertar marcadores del Plan Visual que caen dentro de este clip
        seg_clean_start = timeline_cursor
        seg_clean_end = timeline_cursor + dur
        for m_time, m_label, _ in visual_markers:
            if seg_clean_start <= m_time < seg_clean_end:
                rel_in_source = start + (m_time - seg_clean_start)
                ET.SubElement(
                    clip_el,
                    "marker",
                    start=sec_to_fcp_time(rel_in_source, fps),
                    duration=frame_duration_str(fps),
                    value=m_label,
                )

        timeline_cursor += dur

    ET.indent(fcpxml, space="  ")
    xml_bytes = ET.tostring(fcpxml, encoding="utf-8", xml_declaration=True)
    header = b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE fcpxml>\n'
    body = xml_bytes.split(b"?>", 1)[1].lstrip()
    out_xml.write_bytes(header + body + b"\n")

    print(f"FCPXML generado correctamente: {out_xml}")
    print(f"  - Clips en timeline : {len(kept)} ({round(timeline_cursor, 2)}s)")
    print(f"  - Marcadores Visual : {len(visual_markers)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
