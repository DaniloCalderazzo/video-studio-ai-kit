#!/usr/bin/env python3
"""
Instalador interactivo multiplataforma (Windows / macOS / Linux)
para personalizar e instalar tu estudio local de edición de video con IA.
Sin dependencias externas (solo librería estándar de Python 3).
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

PRESETS = {
    "1": {
        "name": "Organic Editorial (Olive + Terracotta + Oat)",
        "primary": "#435F3A",
        "primaryDeep": "#2F4329",
        "accent": "#A84F2A",
        "accentWarm": "#C96A42",
        "panel": "#F5F1EA",
        "ink": "#1E241C",
    },
    "2": {
        "name": "Editorial Oscuro & Ámbar",
        "primary": "#1F2937",
        "primaryDeep": "#0F172A",
        "accent": "#D97706",
        "accentWarm": "#F59E0B",
        "panel": "#F5F1EA",
        "ink": "#111827",
    },
    "3": {
        "name": "Tech Cobalto",
        "primary": "#0F172A",
        "primaryDeep": "#020617",
        "accent": "#2563EB",
        "accentWarm": "#3B82F6",
        "panel": "#F1F5F9",
        "ink": "#0F172A",
    },
    "4": {
        "name": "Minimal Mono",
        "primary": "#18181B",
        "primaryDeep": "#09090B",
        "accent": "#52525B",
        "accentWarm": "#71717A",
        "panel": "#F4F4F5",
        "ink": "#18181B",
    },
    "5": {
        "name": "Personalizada",
        "primary": "#1F2937",
        "primaryDeep": "#0F172A",
        "accent": "#D97706",
        "accentWarm": "#F59E0B",
        "panel": "#F5F1EA",
        "ink": "#111827",
    },
}


def ask(prompt: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    val = input(f"{prompt}{suffix}: ").strip()
    return val if val else default


def ask_yes_no(prompt: str, default: bool = True) -> bool:
    hint = "S/n" if default else "s/N"
    val = input(f"{prompt} [{hint}]: ").strip().lower()
    if not val:
        return default
    return val in {"s", "si", "sí", "y", "yes"}


def to_slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def interactive_config(script_dir: Path) -> dict:
    print()
    print("=" * 62)
    print("   INSTALADOR INTERACTIVO — VIDEO STUDIO AI KIT")
    print("   Tu sistema local-first de edición de video y carruseles IA")
    print("=" * 62)
    print()

    print("1) Identidad de tu estudio / canal")
    studio_name = ask("Nombre del estudio", "MiVideoStudio")
    raw_prefix = ask("Prefijo para las skills (ej. vs, vd, vid)", "vs")
    skill_prefix = re.sub(r"[^a-z0-9]", "", raw_prefix.lower()) or "vs"
    brand_name = ask("Nombre visible de tu marca/cuenta principal", studio_name)
    brand_id = to_slug(brand_name) or "default_brand"
    handle = ask(
        "Handle principal de redes (ej. @mi_canal)",
        f"@{brand_id.replace('-', '_')}",
    )
    niche = ask("Nicho o tono visual del canal", "Educativo / Divulgación editorial")

    print("\n2) Paleta visual inicial (multi-marca — editable por campaña)")
    for k, p in PRESETS.items():
        print(f"   {k}) {p['name']}  (Base: {p['primary']}, Acento: {p['accent']})")
    choice = ask("Elige un preset de color (1-5)", "1")
    preset = PRESETS.get(choice, PRESETS["1"])
    primary = preset["primary"]
    primary_deep = preset["primaryDeep"]
    accent = preset["accent"]
    accent_warm = preset["accentWarm"]
    panel = preset["panel"]
    ink = preset["ink"]

    if choice == "5":
        primary = ask("Color base/fondo principal (hex)", primary)
        primary_deep = ask("Color fondo profundo (hex)", primary_deep)
        accent = ask("Color acento principal (hex)", accent)
        accent_warm = ask("Color acento secundario/cálido (hex)", accent_warm)
        panel = ask("Color panel claro (hex)", panel)
        ink = ask("Color texto oscuro (hex)", ink)

    forbidden_raw = ask(
        "Colores a evitar (separados por coma)", "neón estridente, degradados genéricos"
    )
    forbidden = [x.strip() for x in forbidden_raw.split(",") if x.strip()]

    print("\n3) Carpetas destino")
    default_studio_dir = str(script_dir.parent / studio_name)
    studio_dir = ask("Ruta donde instalar tu estudio de video", default_studio_dir)
    default_runtime_dir = str(Path.home() / ".videoai-runtime")
    runtime_dir = ask(
        "Ruta para runtime pesado (Remotion / voces TTS, fuera de nube)",
        default_runtime_dir,
    )
    init_git = ask_yes_no(
        "¿Inicializar repositorio git y .gitignore seguro en esa carpeta?", True
    )

    cfg = {
        "studioName": studio_name,
        "skillPrefix": skill_prefix,
        "brand": {
            "brand_id": brand_id,
            "name": brand_name,
            "handle": handle,
            "niche": niche,
            "palette": {
                "primary": primary,
                "primaryDeep": primary_deep,
                "accent": accent,
                "accentWarm": accent_warm,
                "panel": panel,
                "ink": ink,
            },
            "forbidden_colors": forbidden,
        },
        "studioDir": studio_dir,
        "runtimeDir": runtime_dir,
        "initGit": init_git,
    }

    print("\n-------------------- RESUMEN --------------------")
    print(f"Estudio:      {cfg['studioName']}")
    print(f"Skills:       {cfg['skillPrefix']}-studio, {cfg['skillPrefix']}-investigacion, ... (12 skills)")
    print(f"Marca base:   {cfg['brand']['name']} ({cfg['brand']['handle']})")
    print(
        f"Paleta:       Base {cfg['brand']['palette']['primary']} | Acento {cfg['brand']['palette']['accent']}"
    )
    print(f"Destino:      {cfg['studioDir']}")
    print(f"Runtime:      {cfg['runtimeDir']}")
    print("-------------------------------------------------")
    if not ask_yes_no("¿Confirmas la instalación con estos datos?", True):
        print("Instalación cancelada.")
        sys.exit(0)
    return cfg


def install(cfg: dict, script_dir: Path) -> None:
    tpl_dir = script_dir / "template"
    if not tpl_dir.is_dir():
        raise FileNotFoundError(f"No se encontró {tpl_dir}")

    studio_dir = Path(cfg["studioDir"]).expanduser().resolve()
    runtime_dir = Path(cfg["runtimeDir"]).expanduser().resolve()
    runtime_escaped = str(runtime_dir).replace("\\", "\\\\")
    skills_dest = studio_dir / ".agents" / "skills"

    for sub in [
        "raw",
        "audio",
        "out",
        "transcript",
        "xml",
        "assets",
        "campaigns/_template",
        "knowledge",
        "scripts",
        "style/brands",
        ".agents/skills",
    ]:
        (studio_dir / sub).mkdir(parents=True, exist_ok=True)

    replacements = {
        "{{STUDIO_DIR}}": str(studio_dir),
        "{{RUNTIME_DIR_ESCAPED}}": runtime_escaped,
        "{{RUNTIME_DIR}}": str(runtime_dir),
        "{{DEFAULT_HANDLE}}": cfg["brand"]["handle"],
        "{{STUDIO_NAME}}": cfg["studioName"],
        "{{DEFAULT_BRAND_ID}}": cfg["brand"]["brand_id"],
        "{{SKILL_PREFIX}}": cfg["skillPrefix"],
    }

    # Copy & personalize non-skill files
    for src in tpl_dir.rglob("*"):
        if not src.is_file():
            continue
        rel = src.relative_to(tpl_dir)
        if rel.parts[0] == "skills":
            continue
        out = studio_dir / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        content = src.read_text(encoding="utf-8")
        for k, v in replacements.items():
            content = content.replace(k, str(v))
        out.write_text(content, encoding="utf-8")

    # Copy & personalize skills with chosen prefix
    tpl_skills = tpl_dir / "skills"
    for skill_dir in sorted(p for p in tpl_skills.iterdir() if p.is_dir()):
        new_name = re.sub(r"^vs-", f"{cfg['skillPrefix']}-", skill_dir.name)
        target_dir = skills_dest / new_name
        if target_dir.exists():
            shutil.rmtree(target_dir)
        target_dir.mkdir(parents=True, exist_ok=True)
        for src in skill_dir.rglob("*"):
            if not src.is_file():
                continue
            out = target_dir / src.relative_to(skill_dir)
            out.parent.mkdir(parents=True, exist_ok=True)
            content = src.read_text(encoding="utf-8")
            for k, v in replacements.items():
                content = content.replace(k, str(v))
            out.write_text(content, encoding="utf-8")

    # Generate personalized brand profile
    pal = cfg["brand"]["palette"]
    brand_profile = {
        "brand_id": cfg["brand"]["brand_id"],
        "name": cfg["brand"]["name"],
        "handle": cfg["brand"]["handle"],
        "niche": cfg["brand"]["niche"],
        "palette": {
            "olive": pal["primary"],
            "oliveMid": pal["primaryDeep"],
            "oliveDeep": pal["primaryDeep"],
            "oliveShadow": "#090D16",
            "terracotta": pal["accent"],
            "terracottaWarm": pal["accentWarm"],
            "terracottaDeep": pal["accent"],
            "oat": "#E5D5B7",
            "oatPanel": pal["panel"],
            "parchment": "#F8F6F2",
            "ink": pal["ink"],
            "inkMuted": "#4B5563",
            "borderOat": "rgba(229, 213, 183, 0.42)",
            "borderOatStrong": "rgba(229, 213, 183, 0.75)",
            "borderOlive": "rgba(31, 41, 55, 0.24)",
        },
        "forbidden_colors": cfg["brand"]["forbidden_colors"],
    }
    brand_path = studio_dir / "style" / "brands" / f"{cfg['brand']['brand_id']}.json"
    brand_path.write_text(
        json.dumps(brand_profile, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (studio_dir / "studio.config.json").write_text(
        json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    gitignore_src = script_dir / ".gitignore"
    if gitignore_src.is_file():
        shutil.copy2(gitignore_src, studio_dir / ".gitignore")

    if cfg.get("initGit") and shutil.which("git"):
        if not (studio_dir / ".git").exists():
            subprocess.run(["git", "init"], cwd=studio_dir, check=False)

    print(f"\nInstalación completada con éxito en: {studio_dir}")
    print(f"Skills instaladas (12): {skills_dest}")
    print(f"Marca guardada en: {brand_path}")
    print(
        f"Siguiente paso: abre esa carpeta en tu agente de IA y usa '{cfg['skillPrefix']}-studio' para iniciar tu primera campaña."
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Instalador interactivo para Video Studio AI Kit."
    )
    parser.add_argument(
        "--config",
        help="Ruta a un archivo JSON de configuración para instalar sin preguntas.",
    )
    args = parser.parse_args()
    script_dir = Path(__file__).resolve().parent

    if args.config:
        cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    else:
        cfg = interactive_config(script_dir)

    install(cfg, script_dir)


if __name__ == "__main__":
    main()
