#!/usr/bin/env python3
"""Résout les styles graphiques partagés pour l'agent `cyberpunk-battlemap-architect`.

Lit le catalogue partagé `../cyberpunk-implant-illustrator/config/styles.json`
sans duplication, liste les styles disponibles et adapte leurs règles au rendu
d'un décor / battlemap tactique (Style Detachment sur blockout géométrique).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

SKILL_DIR = Path(__file__).resolve().parent.parent
DEFAULT_STYLES_PATH = (
    SKILL_DIR.parent / "cyberpunk-implant-illustrator" / "config" / "styles.json"
)

BATTLEMAP_ADAPTATION = {
    "geometry_source": (
        "Utiliser le blockout géométrique (iso ou topdown) uniquement pour la caméra, "
        "le ratio cols×rows, les dénivelés heights et l'emplacement exact des éléments ; "
        "ignorer complètement son rendu d'aplats colorés."
    ),
    "scenery_scope": (
        "Appliquer le médium, le trait/ombrage, la palette et l'éclairage du preset sur "
        "100 % du décor (sols, murs, obstacles, ombres, atmosphère). La teinte "
        "palette.background sert uniquement pour le hors-carte (cases null ou bordure de "
        "diorama) et jamais pour vider le sol jouable."
    ),
    "style_first_rule": (
        "Placer le médium et le style graphique en tête du prompt (Style Detachment) pour "
        "éviter que le générateur ne recopie les aplats plats du blockout."
    ),
}


def normalize_text(value: str) -> str:
    """Normalise une chaîne en ASCII minuscule sans accents pour comparaison souple."""
    text = value.strip().lower().replace("œ", "oe").replace("æ", "ae")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def load_styles(styles_path: Path) -> dict[str, Any]:
    if not styles_path.is_file():
        raise FileNotFoundError(f"Fichier de styles introuvable : {styles_path}")
    with styles_path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def handle_list(styles_path: Path) -> dict[str, Any]:
    data = load_styles(styles_path)
    active_id = data.get("active_style")
    styles_dict = data.get("styles", {})

    items = []
    for style_id, meta in styles_dict.items():
        items.append(
            {
                "id": style_id,
                "display_name": meta.get("display_name", style_id),
                "description": meta.get("description", ""),
                "active": style_id == active_id,
            }
        )

    return {
        "status": "ok",
        "styles_source": str(styles_path),
        "active_style": active_id,
        "count": len(items),
        "styles": items,
    }


def resolve_single_style(styles_path: Path, query: str) -> dict[str, Any]:
    data = load_styles(styles_path)
    active_id = data.get("active_style")
    styles_dict = data.get("styles", {})

    q_norm = normalize_text(query)
    matched_id: str | None = None

    # 1. Correspondance exacte sur ID
    for style_id in styles_dict:
        if style_id == query.strip() or normalize_text(style_id) == q_norm:
            matched_id = style_id
            break

    # 2. Correspondance sur display_name (exacte puis partielle non ambiguë)
    if matched_id is None:
        for style_id, meta in styles_dict.items():
            if normalize_text(meta.get("display_name", "")) == q_norm:
                matched_id = style_id
                break

    if matched_id is None and q_norm:
        partials = [
            style_id
            for style_id, meta in styles_dict.items()
            if q_norm in normalize_text(style_id)
            or q_norm in normalize_text(meta.get("display_name", ""))
        ]
        if len(partials) == 1:
            matched_id = partials[0]

    if matched_id is None:
        available = ", ".join(styles_dict.keys())
        raise KeyError(
            f"Style '{query}' introuvable dans {styles_path.name}. "
            f"Styles disponibles ({len(styles_dict)}) : {available}"
        )

    meta = styles_dict[matched_id]
    return {
        "status": "ok",
        "styles_source": str(styles_path),
        "style": {
            "id": matched_id,
            "display_name": meta.get("display_name", matched_id),
            "is_default_active": matched_id == active_id,
            "config": meta,
        },
        "battlemap_adaptation": BATTLEMAP_ADAPTATION,
    }


def emit_error(message: str, code: int = 1) -> int:
    print(json.dumps({"status": "error", "error": message}, indent=2, ensure_ascii=False))
    return code


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Résout les styles graphiques partagés pour cyberpunk-battlemap-architect."
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="Liste les 12 styles disponibles depuis le catalogue partagé.",
    )
    parser.add_argument(
        "--style",
        help="ID ou nom affiché d'un style à résoudre et adapter pour un décor.",
    )
    parser.add_argument(
        "--styles-file",
        type=Path,
        default=DEFAULT_STYLES_PATH,
        help="Chemin optionnel vers un fichier styles.json alternatif.",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    try:
        if args.list:
            print(json.dumps(handle_list(args.styles_file), indent=2, ensure_ascii=False))
            return 0
        if args.style:
            print(
                json.dumps(
                    resolve_single_style(args.styles_file, args.style),
                    indent=2,
                    ensure_ascii=False,
                )
            )
            return 0
        return emit_error("Précisez --list ou --style <id_ou_nom>.")
    except (FileNotFoundError, KeyError, json.JSONDecodeError) as exc:
        return emit_error(str(exc), code=1)


if __name__ == "__main__":
    raise SystemExit(main())
