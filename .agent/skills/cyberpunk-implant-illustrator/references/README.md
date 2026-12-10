# Images de référence par type d'implant

Dépose ici tes propres images de référence (`.png`, `.jpg`, `.jpeg`, `.webp`) dans le sous-dossier correspondant à chaque partie corporelle.

## Dossiers par défaut

- `bras/` — Bras complets, avant-bras, épaules
- `main/` — Mains, paumes, doigts
- `jambe/` — Jambes complètes (cuisse, genou, tibia, pied)
- `pied/` — Pieds, chevilles, bas de jambe
- `cerveau/` — Cerveau, cortex, modules neuraux
- `oeil_oreille/` — Œil, oreille, capteurs sensoriels
- `torse/` — Torse, cage thoracique, cœur/poumons, buste

## Bonnes pratiques pour tes images de référence

1. **Formalisme homogène :** place idéalement une image propre et centrée par dossier (l'agent s'en servira pour conserver exactement la posture, l'orientation, la proportion et le cadrage).
2. **Plusieurs références dans un même dossier :** tu peux déposer plusieurs vues ou variantes dans un même dossier (ex. `oeil.png` et `oreille.png` dans `oeil_oreille/`). L'agent sélectionnera la plus adaptée au nom et à la description de l'implant, ou combinera leur formalisme commun.
3. **Sans cadre ni texte :** privilégie des images montrant uniquement l'illustration centrale isolée (ou un modèle de base épuré), afin d'éviter que l'agent ne recopie des bordures ou du texte.

## Ajouter un nouveau type d'implant (ex. `peau`, `colonne`, `squelette`)

Tu as deux possibilités :

1. **Méthode ultra-rapide (détection automatique) :** crée simplement un nouveau sous-dossier ici (par ex. `references/colonne/`) et déposes-y au moins une image. Le script de résolution reconnaîtra automatiquement ce dossier comme un type valide.
2. **Méthode complète (avec alias et zones anatomiques pour le moteur de réflexion) :** exécute la commande suivante depuis la racine du projet :

```powershell
python ".agent/skills/cyberpunk-implant-illustrator/scripts/resolve_implant_context.py" --add-type colonne --label "Colonne vertébrale" --aliases "colonne,rachis,spine,sandevistan" --zones "cervicales,dorsales,lombaires,câblage médullaire"
```

## Changer ou personnaliser le style graphique

Tout le style graphique est piloté par `../config/styles.json` :
- Modifie `"active_style"` pour basculer entre les presets existants (`cel_shaded_cyberware`, `gritty_ink_screentone`, `anime_noir_neon`, `comic_cel_hybrid`, `anime_cel_hybrid`, `anime_ink_hybrid`, `cyberpunk_tri_hybrid`, `industrial_risograph_orange`, `tactical_flat_olive`, `cyberpunk_illustrative`, `ripperdoc_blueprint`, `neon_synth_vector`).
- Ou édite / ajoute un nouveau bloc sous `"styles"` avec ta propre palette, ton rendu et tes règles de fidélité à la référence.
