# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = []
# ///
"""
Registro estructurado de métricas post-publicación y resumen de aprendizajes (`knowledge/`).

Permite:
- `log`: registrar resultados de una pieza publicada (JSON o CLI) en `knowledge/metrics_log.jsonl`.
- `import-csv`: importar exportaciones CSV de YouTube Studio / TikTok / Instagram.
- `summary`: calcular promedios y rankings por formato, tipo de gancho y ruta de producción
  para actualizar `knowledge/playbooks.md`.

Uso:
  uv run scripts/learn_metrics.py log --campaign mi-camp --piece p01 --platform reels_9x16 --hook pregunta_visual --views 14500 --retention-3s 78 --avg-retention 64 --saves 420 --shares 180
  uv run scripts/learn_metrics.py summary
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LOG = PROJECT_ROOT / "knowledge" / "metrics_log.jsonl"


def enrich_entry(entry: dict[str, Any]) -> dict[str, Any]:
    views = max(0, int(entry.get("views") or 0))
    likes = max(0, int(entry.get("likes") or 0))
    saves = max(0, int(entry.get("saves") or 0))
    shares = max(0, int(entry.get("shares") or 0))
    comments = max(0, int(entry.get("comments") or 0))

    entry["views"] = views
    entry["likes"] = likes
    entry["saves"] = saves
    entry["shares"] = shares
    entry["comments"] = comments
    entry["save_rate_pct"] = round((saves / views) * 100, 2) if views > 0 else 0.0
    entry["share_rate_pct"] = round((shares / views) * 100, 2) if views > 0 else 0.0
    entry["engagement_rate_pct"] = round(((likes + saves + shares + comments) / views) * 100, 2) if views > 0 else 0.0
    entry.setdefault("logged_at", str(date.today()))
    return entry


def cmd_log(args: argparse.Namespace) -> int:
    log_path = args.log_file.resolve()
    log_path.parent.mkdir(parents=True, exist_ok=True)

    entry = enrich_entry(
        {
            "campaign": args.campaign,
            "piece_id": args.piece,
            "title": args.title or f"{args.campaign}/{args.piece}",
            "platform": args.platform,
            "orientation": args.orientation,
            "production_route": args.route,
            "hook_type": args.hook,
            "duration_sec": args.duration,
            "views": args.views,
            "retention_3s_pct": args.retention_3s,
            "avg_retention_pct": args.avg_retention,
            "ctr_pct": args.ctr,
            "likes": args.likes,
            "saves": args.saves,
            "shares": args.shares,
            "comments": args.comments,
            "notes": args.notes or "",
        }
    )

    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")

    print(
        f"Métrica registrada en {log_path.name}: {entry['title']} | "
        f"views={entry['views']} | save_rate={entry['save_rate_pct']}% | share_rate={entry['share_rate_pct']}%"
    )
    return 0


def cmd_import_csv(args: argparse.Namespace) -> int:
    csv_path = args.csv_file.resolve()
    log_path = args.log_file.resolve()
    if not csv_path.exists():
        print(f"ERROR: No existe el CSV: {csv_path}", file=sys.stderr)
        return 1
    log_path.parent.mkdir(parents=True, exist_ok=True)

    imported = 0
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        with log_path.open("a", encoding="utf-8") as out:
            for row in reader:
                norm = {k.strip().lower(): (v or "").strip() for k, v in row.items() if k}

                def pick_num(keys: list[str], cast=float, default=0):
                    for k in keys:
                        if k in norm and norm[k] != "":
                            val = norm[k].replace("%", "").replace(",", "")
                            try:
                                return cast(float(val))
                            except ValueError:
                                continue
                    return default

                entry = enrich_entry(
                    {
                        "campaign": args.campaign or "csv_import",
                        "piece_id": norm.get("id") or norm.get("video id") or f"row_{imported + 1}",
                        "title": norm.get("title") or norm.get("video title") or norm.get("título") or "Sin título",
                        "platform": args.platform,
                        "orientation": args.orientation,
                        "production_route": args.route,
                        "hook_type": norm.get("hook_type") or "desconocido",
                        "duration_sec": pick_num(["duration", "duration_sec", "duración"], float, 0.0),
                        "views": pick_num(["views", "vistas", "visualizaciones"], int, 0),
                        "retention_3s_pct": pick_num(["retention_3s", "retention_3s_pct", "3s_retention"], float, None),
                        "avg_retention_pct": pick_num(["avg_retention", "average percentage viewed (%)", "retención media"], float, None),
                        "ctr_pct": pick_num(["ctr", "impressions click-through rate (%)", "ctr_pct"], float, None),
                        "likes": pick_num(["likes", "me gusta"], int, 0),
                        "saves": pick_num(["saves", "guardados"], int, 0),
                        "shares": pick_num(["shares", "veces compartido"], int, 0),
                        "comments": pick_num(["comments", "comentarios"], int, 0),
                        "notes": "Importado desde CSV",
                    }
                )
                out.write(json.dumps(entry, ensure_ascii=False) + "\n")
                imported += 1

    print(f"Importadas {imported} filas desde {csv_path.name} -> {log_path}")
    return 0


def cmd_summary(args: argparse.Namespace) -> int:
    log_path = args.log_file.resolve()
    if not log_path.exists():
        print("Aún no existen métricas registradas.")
        return 0

    rows = [json.loads(line) for line in log_path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    if not rows:
        print("El archivo metrics_log.jsonl está vacío.")
        return 0

    def group_stats(key: str) -> dict[str, dict[str, Any]]:
        buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for r in rows:
            buckets[str(r.get(key) or "sin_definir")].append(r)
        summary: dict[str, dict[str, Any]] = {}
        for k, items in buckets.items():
            ret3 = [x["retention_3s_pct"] for x in items if x.get("retention_3s_pct") is not None]
            avg_r = [x["avg_retention_pct"] for x in items if x.get("avg_retention_pct") is not None]
            summary[k] = {
                "count": len(items),
                "avg_views": round(sum(x["views"] for x in items) / len(items), 1),
                "avg_retention_3s_pct": round(sum(ret3) / len(ret3), 1) if ret3 else None,
                "avg_retention_pct": round(sum(avg_r) / len(avg_r), 1) if avg_r else None,
                "avg_save_rate_pct": round(sum(x["save_rate_pct"] for x in items) / len(items), 2),
                "avg_share_rate_pct": round(sum(x["share_rate_pct"] for x in items) / len(items), 2),
            }
        return summary

    top_pieces = sorted(rows, key=lambda r: (r["views"], r["save_rate_pct"]), reverse=True)[:5]
    out_obj = {
        "total_logged_pieces": len(rows),
        "by_platform": group_stats("platform"),
        "by_hook_type": group_stats("hook_type"),
        "by_production_route": group_stats("production_route"),
        "top_5_pieces": [
            {
                "title": p["title"],
                "platform": p["platform"],
                "hook_type": p["hook_type"],
                "views": p["views"],
                "retention_3s_pct": p.get("retention_3s_pct"),
                "save_rate_pct": p["save_rate_pct"],
            }
            for p in top_pieces
        ],
    }
    print(json.dumps(out_obj, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Gestor de métricas y aprendizaje evolutivo en knowledge/.")
    parser.add_argument("--log-file", type=Path, default=DEFAULT_LOG, help="Ruta a metrics_log.jsonl")
    sub = parser.add_subparsers(dest="command", required=True)

    p_log = sub.add_parser("log", help="Registrar resultados de una pieza publicada")
    p_log.add_argument("--campaign", required=True)
    p_log.add_argument("--piece", required=True)
    p_log.add_argument("--title", default=None)
    p_log.add_argument("--platform", default="reels_9x16")
    p_log.add_argument("--orientation", default="9:16")
    p_log.add_argument("--route", default="A_real_hybrid")
    p_log.add_argument("--hook", default="pregunta_visual")
    p_log.add_argument("--duration", type=float, default=0.0)
    p_log.add_argument("--views", type=int, default=0)
    p_log.add_argument("--retention-3s", type=float, default=None)
    p_log.add_argument("--avg-retention", type=float, default=None)
    p_log.add_argument("--ctr", type=float, default=None)
    p_log.add_argument("--likes", type=int, default=0)
    p_log.add_argument("--saves", type=int, default=0)
    p_log.add_argument("--shares", type=int, default=0)
    p_log.add_argument("--comments", type=int, default=0)
    p_log.add_argument("--notes", default="")
    p_log.set_defaults(func=cmd_log)

    p_csv = sub.add_parser("import-csv", help="Importar métricas desde CSV (YouTube Studio / TikTok / IG)")
    p_csv.add_argument("csv_file", type=Path)
    p_csv.add_argument("--campaign", default="csv_import")
    p_csv.add_argument("--platform", default="youtube_16x9")
    p_csv.add_argument("--orientation", default="16:9")
    p_csv.add_argument("--route", default="A_real_hybrid")
    p_csv.set_defaults(func=cmd_import_csv)

    p_sum = sub.add_parser("summary", help="Generar resumen estadístico para actualizar knowledge/playbooks.md")
    p_sum.set_defaults(func=cmd_summary)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
