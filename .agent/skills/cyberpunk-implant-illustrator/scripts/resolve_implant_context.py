#!/usr/bin/env python3
"""Résout le contexte d'illustration d'un implant cybernétique.

Lit les configurations dynamiques (`config/implant_types.json`, `config/styles.json`),
détecte les images de référence dans `references/<type>/` (y compris les dossiers
ajoutés dynamiquement par l'utilisateur) et extrait optionnellement les fiches depuis
`remplacements_cyber.csv`.
"""

from __future__ import annotations

import argparse
import csv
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
WORKSPACE_ROOT = SKILL_DIR.parent.parent.parent
CONFIG_DIR = SKILL_DIR / "config"
REFERENCES_DIR = SKILL_DIR / "references"
TYPES_CONFIG_PATH = CONFIG_DIR / "implant_types.json"
STYLES_CONFIG_PATH = CONFIG_DIR / "styles.json"
DEFAULT_CSV_PATH = WORKSPACE_ROOT / "remplacements_cyber.csv"

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


def normalize_text(value: str) -> str:
    """Normalise une chaîne en ASCII minuscule sans accents pour comparaison."""
    text = value.strip().lower()
    text = text.replace("œ", "oe").replace("æ", "ae")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"[^a-z0-9]+", " ", text).strip()
    return text


def slugify(value: str, separator: str = "_") -> str:
    """Convertit un libellé en identifiant de fichier sûr (ASCII)."""
    norm = normalize_text(value)
    slug = re.sub(r"\s+", separator, norm).strip(separator)
    return slug or "implant"


def load_json(path: Path) -> dict[str, Any]:
    """Charge un fichier JSON UTF-8."""
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def save_json(path: Path, data: dict[str, Any]) -> None:
    """Écrit un fichier JSON UTF-8 proprement formaté."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def list_reference_images(folder: Path) -> list[Path]:
    """Retourne la liste triée des images de référence valides dans un dossier."""
    if not folder.is_dir():
        return []
    images = [
        p
        for p in sorted(folder.iterdir(), key=lambda x: x.name.lower())
        if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
    ]
    return images


def load_all_types() -> tuple[dict[str, Any], bool]:
    """Charge les types configurés et fusionne les dossiers auto-découverts."""
    config = load_json(TYPES_CONFIG_PATH)
    auto_discover = bool(config.get("auto_discover_folders", True))
    types_map: dict[str, Any] = {}

    for type_id, meta in config.get("types", {}).items():
        entry = dict(meta)
        entry["id"] = type_id
        entry["discovered_dynamically"] = False
        types_map[type_id] = entry

    if auto_discover and REFERENCES_DIR.is_dir():
        for subdir in sorted(REFERENCES_DIR.iterdir(), key=lambda x: x.name.lower()):
            if not subdir.is_dir() or subdir.name.startswith("."):
                continue
            folder_id = subdir.name
            if folder_id not in types_map:
                human_label = folder_id.replace("_", " ").replace("-", " ").title()
                types_map[folder_id] = {
                    "id": folder_id,
                    "label": human_label,
                    "aliases": [folder_id, human_label.lower()],
                    "anatomy_zones": [
                        "structure principale",
                        "zone fonctionnelle primaire",
                        "connectique / intégration",
                    ],
                    "formalism_notes": (
                        "Conserver la silhouette, le cadrage et l'angle de vue de "
                        "l'image de référence déposée dans ce dossier."
                    ),
                    "discovered_dynamically": True,
                }

    return types_map, auto_discover


def resolve_type(raw_type: str, types_map: dict[str, Any]) -> dict[str, Any] | None:
    """Résout un type d'implant depuis son ID, libellé ou alias (tolérant pluriels)."""
    query_norm = normalize_text(raw_type)
    if not query_norm:
        return None

    candidates_norm = [query_norm]
    if len(query_norm) > 3 and query_norm.endswith(("s", "x")):
        candidates_norm.append(query_norm[:-1])

    # 1. Correspondance exacte sur ID, label ou aliases
    for cand in candidates_norm:
        for type_id, meta in types_map.items():
            tokens = [type_id, meta.get("label", ""), *meta.get("aliases", [])]
            norm_tokens = {normalize_text(tok) for tok in tokens if tok}
            if cand in norm_tokens:
                return meta

    # 2. Correspondance par token partiel si non ambiguë
    matched: list[dict[str, Any]] = []
    query_words = set(query_norm.split())
    for meta in types_map.values():
        tokens = [meta["id"], meta.get("label", ""), *meta.get("aliases", [])]
        norm_tokens = {normalize_text(tok) for tok in tokens if tok}
        if query_words & norm_tokens:
            matched.append(meta)

    if len(matched) == 1:
        return matched[0]
    return None


def resolve_references(type_id: str) -> dict[str, Any]:
    """Inspecte `references/<type_id>/` et retourne les fichiers trouvés."""
    folder = REFERENCES_DIR / type_id
    images = list_reference_images(folder)
    rel_folder = folder.relative_to(WORKSPACE_ROOT).as_posix()
    rel_files = [img.relative_to(WORKSPACE_ROOT).as_posix() for img in images]

    count = len(rel_files)
    result: dict[str, Any] = {
        "folder": rel_folder,
        "folder_abs": str(folder),
        "files": rel_files,
        "files_abs": [str(img) for img in images],
        "count": count,
        "missing_warning": count == 0,
    }
    if count == 0:
        result["missing_message"] = (
            f"Aucune image de référence trouvée dans '{rel_folder}/'. "
            "Déposez une ou plusieurs images (.png/.jpg/.webp) dans ce dossier "
            "pour verrouiller le formalisme de ce type d'implant, ou confirmez "
            "une génération sans référence visuelle."
        )
    return result


def resolve_style(
    styles_config: dict[str, Any],
    requested_style: str | None,
    rarity: str | None,
    explicit_rarity: bool = False,
) -> dict[str, Any]:
    """Résout le preset de style actif (ou surchargé) et l'accent de rareté éventuel."""
    styles_dict = styles_config.get("styles", {})
    active_style_id = styles_config.get("active_style")
    chosen_id = requested_style or active_style_id

    if not chosen_id or chosen_id not in styles_dict:
        available = ", ".join(sorted(styles_dict.keys()))
        raise KeyError(
            f"Style '{chosen_id}' introuvable dans config/styles.json. "
            f"Styles disponibles : {available}"
        )

    output_defaults = dict(styles_config.get("output_defaults", {}))
    use_rarity = bool(output_defaults.get("use_rarity_accents", False))
    rarity_accents = styles_config.get("rarity_accents", {})

    resolved_rarity_accent: str | None = None
    should_apply_rarity = bool(rarity and (use_rarity or explicit_rarity))
    if should_apply_rarity and rarity:
        rarity_norm = normalize_text(rarity)
        for key, desc in rarity_accents.items():
            if normalize_text(key) == rarity_norm:
                resolved_rarity_accent = desc
                break

    return {
        "id": chosen_id,
        "is_default_active": chosen_id == active_style_id,
        "style_explicitly_requested": bool(requested_style),
        "evolution_principles": styles_config.get("evolution_principles", {}),
        "config": styles_dict[chosen_id],
        "output_defaults": output_defaults,
        "rarity_accent_applied": bool(resolved_rarity_accent),
        "rarity_accent": resolved_rarity_accent,
    }


def read_csv_rows(csv_path: Path) -> list[dict[str, str]]:
    """Lit le catalogue CSV des implants (UTF-8 BOM avec fallback CP1252)."""
    if not csv_path.is_file():
        raise FileNotFoundError(f"Fichier CSV introuvable : {csv_path}")

    for encoding in ("utf-8-sig", "utf-8", "cp1252"):
        try:
            with csv_path.open("r", encoding=encoding, newline="") as fh:
                reader = csv.DictReader(fh, delimiter=";")
                return [dict(row) for row in reader]
        except UnicodeDecodeError:
            continue

    raise UnicodeDecodeError("utf-8", b"", 0, 1, f"Impossible de décoder {csv_path}")


def find_csv_implant(csv_path: Path, query: str) -> dict[str, str]:
    """Recherche un implant par ID exact ou nom dans le CSV."""
    rows = read_csv_rows(csv_path)
    q_strip = query.strip()

    if q_strip.isdigit():
        for row in rows:
            if (row.get("ID") or "").strip() == q_strip:
                return row
        raise LookupError(f"Aucun implant avec ID={q_strip} dans {csv_path.name}")

    q_norm = normalize_text(q_strip)
    exact_matches = [
        row for row in rows if normalize_text(row.get("Nom_Cyberware") or "") == q_norm
    ]
    if len(exact_matches) == 1:
        return exact_matches[0]

    partial_matches = [
        row for row in rows if q_norm in normalize_text(row.get("Nom_Cyberware") or "")
    ]
    if len(partial_matches) == 1:
        return partial_matches[0]
    if len(partial_matches) > 1:
        names = [
            f"#{r.get('ID')}: {r.get('Nom_Cyberware')}" for r in partial_matches[:8]
        ]
        raise LookupError(
            f"Plusieurs implants correspondent à '{query}' : " + " | ".join(names)
        )

    raise LookupError(f"Aucun implant trouvé pour '{query}' dans {csv_path.name}")


def handle_list() -> dict[str, Any]:
    """Construit la vue complète des types, références et styles disponibles."""
    types_map, auto_discover = load_all_types()
    styles_config = load_json(STYLES_CONFIG_PATH)

    types_summary = []
    for type_id, meta in types_map.items():
        refs = resolve_references(type_id)
        types_summary.append(
            {
                "id": type_id,
                "label": meta.get("label", type_id),
                "aliases": meta.get("aliases", []),
                "anatomy_zones": meta.get("anatomy_zones", []),
                "discovered_dynamically": meta.get("discovered_dynamically", False),
                "references_folder": refs["folder"],
                "references_count": refs["count"],
                "references_files": refs["files"],
            }
        )

    styles_summary = []
    active_id = styles_config.get("active_style")
    for style_id, style_meta in styles_config.get("styles", {}).items():
        styles_summary.append(
            {
                "id": style_id,
                "active": style_id == active_id,
                "display_name": style_meta.get("display_name", style_id),
                "description": style_meta.get("description", ""),
                "canvas_ratio": style_meta.get("canvas_ratio"),
            }
        )

    return {
        "status": "ok",
        "auto_discover_folders": auto_discover,
        "types": types_summary,
        "active_style": active_id,
        "output_defaults": styles_config.get("output_defaults", {}),
        "styles": styles_summary,
    }


def handle_add_type(args: argparse.Namespace) -> dict[str, Any]:
    """Ajoute un nouveau type d'implant dans config/implant_types.json et crée son dossier."""
    type_id = slugify(args.add_type, separator="_")
    config = load_json(TYPES_CONFIG_PATH)
    types_dict = config.setdefault("types", {})

    label = args.label.strip() if args.label else type_id.replace("_", " ").title()
    aliases = (
        [a.strip() for a in args.aliases.split(",") if a.strip()]
        if args.aliases
        else [type_id, label.lower()]
    )
    if type_id not in [normalize_text(a) for a in aliases]:
        aliases.insert(0, type_id)

    zones = (
        [z.strip() for z in args.zones.split(",") if z.strip()]
        if args.zones
        else [
            "structure principale",
            "module fonctionnel actif",
            "point d'ancrage / connectique",
        ]
    )
    formalism_notes = (
        args.formalism_notes.strip()
        if args.formalism_notes
        else f"Conserver la silhouette et l'angle du modèle de référence '{label}' ; intégrer la fonction sur la zone anatomique ciblée."
    )

    existed = type_id in types_dict
    types_dict[type_id] = {
        "label": label,
        "aliases": aliases,
        "anatomy_zones": zones,
        "formalism_notes": formalism_notes,
    }
    save_json(TYPES_CONFIG_PATH, config)

    ref_folder = REFERENCES_DIR / type_id
    ref_folder.mkdir(parents=True, exist_ok=True)
    gitkeep = ref_folder / ".gitkeep"
    if not gitkeep.exists():
        gitkeep.write_text("", encoding="utf-8")

    return {
        "status": "ok",
        "action": "updated" if existed else "created",
        "type_id": type_id,
        "entry": types_dict[type_id],
        "references_folder": ref_folder.relative_to(WORKSPACE_ROOT).as_posix(),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Résout le type, les références et le style pour illustrer un implant."
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="Liste tous les types d'implants, références présentes et styles configurés.",
    )
    parser.add_argument(
        "--type",
        dest="implant_type",
        help="Type d'implant (ex: bras, jambes, cerveau, torse, ou dossier personnalisé).",
    )
    parser.add_argument(
        "--name",
        dest="implant_name",
        help="Nom de l'implant pour générer le slug et le chemin de sortie.",
    )
    parser.add_argument(
        "--description",
        help="Description visuelle/technique optionnelle de l'implant.",
    )
    parser.add_argument(
        "--effects",
        help="Fonctionnalités / effets optionnels de l'implant.",
    )
    parser.add_argument(
        "--style",
        help="ID du style à utiliser (surcharge `active_style` dans config/styles.json).",
    )
    parser.add_argument(
        "--rarity",
        help="Niveau de rareté optionnel pour récupérer l'indice associé dans styles.json.",
    )
    parser.add_argument(
        "--from-csv",
        dest="from_csv",
        help="ID numérique ou nom exact/partiel d'un implant dans remplacements_cyber.csv.",
    )
    parser.add_argument(
        "--csv-path",
        type=Path,
        default=DEFAULT_CSV_PATH,
        help="Chemin alternatif vers un fichier CSV d'implants.",
    )
    parser.add_argument(
        "--add-type",
        dest="add_type",
        help="Ajoute un nouveau type d'implant extensible (ex: colonne, peau).",
    )
    parser.add_argument("--label", help="Libellé affiché pour --add-type.")
    parser.add_argument(
        "--aliases",
        help="Alias séparés par des virgules pour --add-type.",
    )
    parser.add_argument(
        "--zones",
        help="Zones anatomiques séparées par des virgules pour --add-type.",
    )
    parser.add_argument(
        "--formalism-notes",
        dest="formalism_notes",
        help="Consignes de formalisme anatomique pour --add-type.",
    )
    return parser


def emit_error(message: str, code: int = 1) -> int:
    print(json.dumps({"status": "error", "error": message}, indent=2, ensure_ascii=False))
    return code


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    try:
        if args.list:
            print(json.dumps(handle_list(), indent=2, ensure_ascii=False))
            return 0

        if args.add_type:
            print(json.dumps(handle_add_type(args), indent=2, ensure_ascii=False))
            return 0

        types_map, _ = load_all_types()
        styles_config = load_json(STYLES_CONFIG_PATH)

        csv_row: dict[str, str] | None = None
        if args.from_csv:
            csv_row = find_csv_implant(args.csv_path, args.from_csv)

        raw_type = args.implant_type or (
            csv_row.get("Partie_Corporelle") if csv_row else None
        )
        if not raw_type:
            return emit_error(
                "Précisez --type <type> ou --from-csv <id_ou_nom> (ou utilisez --list)."
            )

        resolved_type = resolve_type(raw_type, types_map)
        if not resolved_type:
            known = ", ".join(sorted(types_map.keys()))
            return emit_error(
                f"Type d'implant inconnu : '{raw_type}'. Types disponibles : {known}. "
                "Ajoutez-le avec --add-type ou créez un dossier dans references/."
            )

        implant_name = args.implant_name or (
            csv_row.get("Nom_Cyberware") if csv_row else f"implant_{resolved_type['id']}"
        )
        rarity = args.rarity or (csv_row.get("Niveau_Rarete") if csv_row else None)
        style_info = resolve_style(
            styles_config,
            args.style,
            rarity,
            explicit_rarity=bool(args.rarity),
        )
        refs_info = resolve_references(resolved_type["id"])

        slug = slugify(implant_name, separator="_")
        out_dir = style_info["output_defaults"].get("directory", "cards/illustrations")
        suggested_output = f"{out_dir.rstrip('/')}/{resolved_type['id']}/{slug}.png"

        implant_payload: dict[str, Any] = {
            "name": implant_name,
            "slug": slug,
            "rarity": rarity,
            "suggested_output_path": suggested_output,
        }
        if csv_row:
            implant_payload.update(
                {
                    "csv_id": csv_row.get("ID"),
                    "partie_corporelle_raw": csv_row.get("Partie_Corporelle"),
                    "category": csv_row.get("Type"),
                    "description": csv_row.get("Description"),
                    "effects": csv_row.get("Effets_Fonctionnalites"),
                }
            )
        if args.description:
            implant_payload["description"] = args.description
        if args.effects:
            implant_payload["effects"] = args.effects

        output = {
            "status": "ok",
            "implant": implant_payload,
            "implant_type": {
                "id": resolved_type["id"],
                "label": resolved_type.get("label", resolved_type["id"]),
                "anatomy_zones": resolved_type.get("anatomy_zones", []),
                "formalism_notes": resolved_type.get("formalism_notes", ""),
                "discovered_dynamically": resolved_type.get(
                    "discovered_dynamically", False
                ),
            },
            "references": refs_info,
            "style": style_info,
        }
        print(json.dumps(output, indent=2, ensure_ascii=False))
        return 0

    except (FileNotFoundError, KeyError, LookupError, ValueError, UnicodeDecodeError) as exc:
        return emit_error(str(exc), code=1)


if __name__ == "__main__":
    raise SystemExit(main())
