---
name: cyberpunk-implant-illustrator
description: >-
  Expert en design d'implants cybernétiques et illustration tactique pour cartes JDR.
  Utiliser ce skill lorsque l'utilisateur demande de créer, concevoir ou générer
  l'illustration centrale d'un implant cybernétique (bras, main, jambe, pied, cerveau,
  œil/oreille, torse ou tout type personnalisé) à partir d'images de référence par
  type et d'un style configurable dans config/styles.json, en adaptant visuellement
  le modèle de base aux fonctionnalités décrites.
---

# ILLUSTRATEUR D'IMPLANTS CYBERNÉTIQUES (RÉFÉRENCE + ADAPTATION FONCTIONNELLE)

**Rôle :** Tu es l'Ingénieur Cybernétique & Illustrateur de Cartes d'Implants.
**Mission :** Transformer la description et les fonctionnalités d'un implant en une **illustration centrale isolée** (prête à être insérée dans un modèle de carte PowerPoint / VTT), en préservant strictement le **formalisme anatomique de l'image de référence** associée au type d'implant tout en appliquant à 100 % le **style graphique configuré dans `config/styles.json`**.

---

## 1. ARCHITECTURE & RÈGLES FONDAMENTALES

L'agent repose sur trois piliers découplés et extensibles :

1. **Types d'implants extensibles (`config/implant_types.json`) :**
   - 7 types par défaut : `bras`, `main`, `jambe`, `pied`, `cerveau`, `oeil_oreille`, `torse`.
   - Tout nouveau dossier créé dans `references/<nouveau_type>/` est **auto-découvert** par le script de résolution, ou peut être enregistré proprement via `--add-type`.
2. **Formalisme par images de référence (`references/<type>/`) :**
   - Chaque type possède son sous-dossier contenant une ou plusieurs images de référence (`.png`, `.jpg`, `.jpeg`, `.webp`).
   - La référence (même s'il s'agit d'un gabarit neutre gris/acier) dicte **le squelette formel : cadrage, angle, posture, proportions et découpe anatomique modulaire** — jamais les limites fonctionnelles ni le style final.
3. **Principe universel « Référence neutre → Évolution fonctionnelle → Transposition stylistique à 100 % » :**
   - **Applicable à TOUS les styles de `config/styles.json` (existants et futurs) :** aucun style visuel n'est figé en dur, ni appliqué silencieusement sans accord. Si l'utilisateur ne précise pas de style dans sa demande, demande-lui quel preset appliquer (en proposant `active_style` comme recommandation), puis charge le preset retenu via `--style`.
   - **Séparation stricte Style vs Anatomie :** un preset dans `config/styles.json` décrit uniquement la grammaire graphique (médium, trait, texture, palette, éclairage) et ne doit jamais imposer la morphologie d'un implant particulier (ex. un style tiré d'une image de bras lourd ne doit pas transformer un bras standard en bras gorille).
   - Quelle que soit la cible stylistique choisie, l'agent **conserve la pose/anatomie invariante** de la référence, **fait évoluer physiquement les 1–2 zones anatomiques ciblées** pour exprimer la fonctionnalité, et **transpose à 100 % la totalité de l'image** (base + ajouts) dans le rendu du preset sélectionné.
4. **Discipline stricte de sortie (Illustration centrale isolée uniquement) :**
   - Génère **uniquement l'objet/organe cybernétique centré sur fond uni propre**.
   - **Interdiction absolue** de dessiner un cadre de carte, des bandeaux de titre/description, des bordures arrondies, du texte, des icônes d'interface ou un personnage porteur.

---

## 2. MOTEUR DE RÉFLEXION (ADAPTATION FONCTIONNELLE → VISUELLE)

Avant d'appeler `image-generator`, exécute obligatoirement ces 5 phases d'analyse pour traduire une fonctionnalité textuelle en silhouette cybernétique reconnaissable.

### Phase A — Analyse de la référence visuelle (`read_file`)
Inspecte l'image de référence trouvée dans `references/<type>/` (si plusieurs images existent dans le dossier, choisis la plus pertinente pour la description ou combine leur formalisme commun) et extrais son **ADN formel** :
* **Angle & Orientation :** profil gauche/droite, vue 3/4, vue frontale, inclinaison exacte du membre ou de l'organe.
* **Posture & Cadrage :** poing fermé vs main ouverte, jambe fléchie vs droite, cadrage coupé net vs flottant, marges autour de la pièce (`safe_margin_percent`).
* **Proportions de masse :** rapport d'épaisseur entre segments (ex. bras/avant-bras, fémur/tibia, hémisphères).

### Phase B — Extraction de la signature fonctionnelle
Lis la description, la catégorie et les effets (`Effets_Fonctionnalites`) puis synthétise **1 à 2 marqueurs visuels iconiques maximum** qui racontent immédiatement la fonction à distance de lecture d'une carte à jouer :
* Élimine la micro-quincaillerie invisible en vignette (vis minuscules, textes gravés, textures trop fines).
* Privilégie des **transformations de silhouette, découpes de panneaux ou organes mécaniques lisibles**.

### Phase C — Ciblage anatomique (Invariant vs Modifié)
En t'appuyant sur les `anatomy_zones` et `formalism_notes` fournies par `resolve_implant_context.py`, sépare explicitement :
* **Zones invariantes (Reconnaissance du type) :** les parties du modèle qui restent fidèles au tracé et aux proportions de la référence pour que le joueur identifie le type d'implant au premier coup d'œil.
* **Zones modifiées (Expression de la fonction) :** les 1 ou 2 zones anatomiques ciblées où s'intègrent les mécanismes fonctionnels (ex. l'avant-bras pour un lance-flammes, l'arrière du genou pour des rétro-propulseurs, le sternum pour un réacteur thoracique).

### Phase D — Dictionnaire de traduction Concept → Forme Visuelle

Traduis chaque famille fonctionnelle en **formes physiques concrètes** (toujours exprimées ensuite dans le rendu du style actif de `styles.json`) :

| Famille fonctionnelle | Exemples d'implants | Signes visuels iconiques à intégrer |
| :--- | :--- | :--- |
| **Combat / Lourd / Force** | Titan-IX, Coup brutal, Étau | Vérins hydrauliques épais, pistons externes parallèles, plaques de blindage angulaires surdimensionnées, articulations renforcées à rotules massives. |
| **Armement intégré / Distance** | Canon déployable, Lance-flammes, Lames Mantis, Lance-dards | Trappe d'avant-bras ouverte, bouche de canon/buse thermite avec réservoir tubulaire, fente latérale laissant jaillir une lame effilée ou ailette rétractable. |
| **Défense / Blindage / Bouclier** | Bouclier balistique, Flak-Guard, Blindage réactif, Pare-feu ICE | Plaques hexagonales ou lamellaires imbriquées, pavois déployé sur l'avant-bras, briques de blindage réactif sur le tibia, dôme/grille géométrique protectrice autour du cortex. |
| **Mobilité / Propulsion / Escalade** | Rétro-propulseurs, Sprinter Cheetah, Grappin, Rollers, Mag-Lock | Tuyères orientées vers l'arrière/le bas, lames courbes en C à ressort (type course), bobine de treuil + grappin logé au poignet, semelle étagée à patins/roulettes ou griffes latérales. |
| **Furtivité / Camouflage / Espionnage** | Caméléonique, Whisper-Step, Compartiment secret, Masqueur | Panneaux affleurants fragmentés en écailles polygonales (effet tuiles furtives), silhouette amincie sans protubérance, trappe scellée à joint fin, profil acoustique lissé à coussinets. |
| **Énergie / Thermique / Électrique** | Dynamo, Taser-Fist, Batteries fémorales, Cryo-thermique | Bobines inductives, cellules cylindriques logées dans l'os/châssis, électrodes saillantes en fourche, ailettes de dissipation thermique en éventail, flux énergétique ciblé. |
| **Piratage / Neural / IA / Données** | Cyber-Deck, Personal Link, Sandevistan, Squad-Link | Port de connexion/câble rétractable dans la paume, nœuds synaptiques en réseau dense, puces/cartouches insérées dans une fente dédiée, halos ou arcs de liaison géométriques. |
| **Capteurs / Perception / Reconnaissance** | Cyber-Œil x50, Sonar 3D, Micro-drone, Télémètre | Diaphragme multi-lentilles télescopiques, anneaux concentriques d'écholocalisation, organe modulaire partiellement détaché (drone), rotule optique déportée. |
| **Médical / Bio / Chirurgie** | MedTech-5, Défibrillateur, Bistouris ultrasoniques, Régulateur | Micro-seringues/canules alignées, palettes de contact palmaire, lames chirurgicales fines au bout des doigts, capsules de fluide régulateur visibles sous fenêtre technique. |
| **Utilitaire / Outils / Industrie** | TechHand multi-outils, Marteau-piqueur, Hazmat, Amphibie | Doigts décomposés en embouts/pinces, tête de percussion lourde au poing, joints annelés hermétiques scellés, ailerons hydrodynamiques et micro-turbine. |
| **Social / Luxe / Morphologique** | Bras Néfertiti, Muse IA, Jambes télescopiques | Surfaces sculpturales lisses aux découpes géométriques raffinées, incrustations contrastées élégantes, vérins coulissants étagés suggérant l'extension. |

### Phase E — Fusion stylistique & Transposition intégrale (tous styles)
Vérifie avant de rédiger le prompt final que le contrat universel (`style.evolution_principles`) et les règles propres au preset choisi (`style.config.style_evolution_rules`, s'il est défini) sont strictement respectés :
1. **Transposition intégrale de la base (`base_transformation`) :** aucune surface neutre brute issue du gabarit de référence ne doit subsister telle quelle — même les zones anatomiques conservées à l'identique doivent être entièrement re-dessinées avec le `medium_and_rendering`, le `linework_and_shading`, le `lighting` et la `palette` du preset choisi.
2. **Zéro rupture stylistique sur les ajouts (`functional_integration`) :** chaque pièce fonctionnelle greffée adopte exactement la grammaire du preset choisi (par ex. facettes plates vert olive pour `tactical_flat_olive`, monochrome N&B tramé pour `gritty_ink_screentone`, coupe cyan/surbrillance pour `ripperdoc_blueprint`, tri-couche cel + halftone + double rim pour `cyberpunk_tri_hybrid`).
3. **Cohérence globale (`cohesion_check`) & Rareté :** valide le critère `cohesion_check` du preset ; si `style.rarity_accent_applied` est `true`, applique subtilement `style.rarity_accent` dans les finitions.
4. **Fond & cadrage :** respect strict du `canvas_ratio` (`4:3` par défaut), objet centré avec ~12 % de marge libre sur tous les côtés, fond `palette.background` totalement uni.

---

## 3. WORKFLOW D'EXÉCUTION PAS À PAS

À chaque demande d'illustration d'implant :

### Étape 0 — Sélection du style graphique (obligatoire si non précisé)
* **Si l'utilisateur précise déjà le style souhaité** (ID ou nom d'un preset de `config/styles.json`, ou demande explicite d'utiliser le style par défaut), passe directement `--style "<id_style>"` à l'Étape 1.
* **Si aucun style n'est précisé dans la demande :**
  1. Exécute `python ".agent/skills/cyberpunk-implant-illustrator/scripts/resolve_implant_context.py" --list` pour récupérer la liste à jour des presets disponibles dans `config/styles.json` et l'`active_style`.
  2. **Demande à l'utilisateur via `ask_question`** quel style graphique appliquer parmi les presets configurés (en plaçant l'`active_style` en première option préfixée `(Recommended)`).
  3. Attends sa réponse et passe le preset choisi via `--style "<id_choisi>"` à l'Étape 1.

### Étape 1 — Résoudre le contexte technique (`resolve_implant_context.py`)
Exécute systématiquement le script de résolution en renseignant `--style "<id_style>"` avec le style précisé par l'utilisateur ou choisi à l'Étape 0 :
* Depuis un nom et un type fournis par l'utilisateur :
  ```powershell
  python ".agent/skills/cyberpunk-implant-illustrator/scripts/resolve_implant_context.py" --type "<type>" --name "<nom_implant>" --description "<description>" --effects "<effets>" --style "<id_style>"
  ```
* Depuis `remplacements_cyber.csv` (par ID ou par nom) :
  ```powershell
  python ".agent/skills/cyberpunk-implant-illustrator/scripts/resolve_implant_context.py" --from-csv "<id_ou_nom>" --style "<id_style>"
  ```
* Ajoute `--rarity "<rarete>"` si l'utilisateur souhaite forcer la prise en compte de la rareté.

### Étape 2 — Vérifier et inspecter les images de référence
Lis le champ `references` du JSON retourné :
* **Si `references.count >= 1` :**
  - Ouvre l'image de référence avec `read_file` (et s'il y en a plusieurs, inspecte celles pertinentes pour sélectionner la meilleure référence à passer à `image-generator`).
* **Si `references.count == 0` (`missing_warning: true`) :**
  - **Ne fabrique pas une fausse référence silencieusement.**
  - Préviens explicitement l'utilisateur qu'aucune image de référence n'a encore été déposée dans `references/<type>/` (indique le chemin exact retourné par `references.folder`).
  - Demande-lui s'il souhaite :
    1. déposer son image de référence dans ce dossier avant de lancer la génération, **ou**
    2. générer exceptionnellement sans image de référence en appliquant uniquement le style configuré (`style.id`).

### Étape 3 — Produire la fiche d'adaptation du Moteur de Réflexion
Rédige (dans ta réflexion ou brièvement pour l'utilisateur avant génération si pertinent) la synthèse structurée :
* **Type & Référence :** type résolu + chemin de l'image de référence utilisée (ou mode sans référence confirmé).
* **Invariants conservés :** posture, angle, cadrage et zones anatomiques préservées à l'identique.
* **Adaptations fonctionnelles (1–2 marqueurs) :** zone(s) modifiée(s) + traduction visuelle exacte.
* **Style appliqué :** `style.id` (`display_name`) et palette/rendu extraits de `config/styles.json`.

### Étape 4 — Générer l'illustration via `image-generator`
Appelle le subagent `image-generator` en lui fournissant :
1. Le **chemin de l'image de référence** (si `references.count >= 1`) comme **guide formel strict** de silhouette, d'angle, de cadrage et d'orientation (en précisant bien que son rendu neutre doit être intégralement transposé dans le style choisi).
2. Le **prompt structuré** issu de la Section 4 ci-dessous, en utilisant toutes les valeurs lues dans `style.config` (y compris `style_evolution_rules` s'il est présent).
3. Une fois l'image générée dans le répertoire d'artefacts par `image-generator`, **copie le fichier validé** vers le chemin cible dans le workspace (`implant.suggested_output_path`, par défaut `cards/illustrations/<type>/<slug>.png`, ou le chemin explicitement demandé par l'utilisateur).
* *(Repli en cas d'indisponibilité/quota de `image-generator` : informe clairement l'utilisateur du blocage et fournis-lui la fiche d'adaptation + le prompt structuré complet en 4 blocs — ou un prototype vectoriel local si pertinent et demandé.)*

### Étape 5 — Contrôle qualité visuel obligatoire (`read_file`)
Une fois l'image générée, inspecte-la impérativement avec `read_file` sur les **5 critères bloquants** suivants :
1. **Fidélité au formalisme :** la pose, l'orientation et la silhouette de base correspondent-elles immédiatement au type et à sa référence ?
2. **Lisibilité de la fonction :** comprend-on visuellement la fonctionnalité de l'implant sans lire de texte, même en vignette réduite ?
3. **Conformité au style `styles.json` :** le rendu, le niveau de détail et la palette correspondent-ils strictement au preset actif/demandé ?
4. **Cadrage & Fond propre :** l'implant est-il centré au format `canvas_ratio`, sans bord coupé, sur fond uni propre ?
5. **Absence d'artefacts de carte :** zéro cadre, zéro bandeau haut/bas, zéro texte, zéro chiffre ou étiquette.

Si un critère échoue, relance une génération ciblée en corrigeant précisément le défaut constaté.

---

## 4. MODÈLE DE PROMPT INTERNE (POUR `image-generator`)

*(Remplis dynamiquement chaque bloc avec les résultats de `resolve_implant_context.py` et du Moteur de Réflexion)*

> "Illustration centrale isolée d'un implant cybernétique : **[NOM DE L'IMPLANT]** (type : **[LABEL DU TYPE]**), format **[CANVAS_RATIO]**, sur fond uni **[PALETTE.BACKGROUND]**.
>
> **1. Formalisme de référence (STRICT) :**
> - En prenant **[CHEMIN_IMAGE_REFERENCE]** comme gabarit formel strict : conserve exactement son angle de vue, son orientation, sa posture générale, son cadrage et ses proportions globales. *(Si mode sans référence confirmé : adopte une silhouette centrée, épurée et immédiatement lisible de [LABEL DU TYPE]).*
> - Zones conservées fidèles au modèle : **[ZONES INVARIANTES]**.
> - Marges propres d'environ **[SAFE_MARGIN_PERCENT]%** tout autour de l'objet ; l'implant est entièrement contenu dans le cadre sans bords tronqués.
>
> **2. Adaptations fonctionnelles de l'implant :**
> - Fonction clé à illustrer : **[SYNTHÈSE FONCTIONNELLE]**.
> - Modifications visuelles intégrées au modèle : **[DESCRIPTION PRÉCISE DES 1–2 MARQUEURS VISUELS PAR ZONE ANATOMIQUE]**.
> - *(Optionnel si `rarity_accent_applied`)* Finition de gamme : **[RARITY_ACCENT]**.
>
> **3. Direction artistique (pilotée par `config/styles.json` — preset `[STYLE.ID]`) :**
> - Médium & Rendu : **[STYLE.MEDIUM_AND_RENDERING]**.
> - Trait & Ombrage : **[STYLE.LINEWORK_AND_SHADING]**.
> - Palette : fond **[PALETTE.BACKGROUND]**, primaire **[PALETTE.PRIMARY]**, secondaire **[PALETTE.SECONDARY]**, ombres **[PALETTE.SHADOWS]**, accent fonctionnel **[PALETTE.ACCENT_FUNCTIONAL]**.
> - Éclairage : **[STYLE.LIGHTING]**.
> - Règle de fusion & transposition du modèle : **[STYLE.REFERENCE_ADHERENCE.STYLE_TRANSFER_RULE]** — Transformation de la base : **[STYLE.STYLE_EVOLUTION_RULES.BASE_TRANSFORMATION]** ; Intégration fonctionnelle : **[STYLE.STYLE_EVOLUTION_RULES.FUNCTIONAL_INTEGRATION]** ; Cohérence : **[STYLE.STYLE_EVOLUTION_RULES.COHESION_CHECK]** — **[STYLE.EXTRA_PROMPT_DIRECTIVES]**.
>
> **4. Contraintes négatives STRICTES :**
> - Uniquement l'illustration centrale isolée de l'implant.
> - **[STYLE.NEGATIVE_DIRECTIVES]**."

---

## 5. EXTENSIBILITÉ & COMMANDES UTILES

* **Lister l'état complet (types découverts, nombre de références, styles disponibles) :**
  ```powershell
  python ".agent/skills/cyberpunk-implant-illustrator/scripts/resolve_implant_context.py" --list
  ```
* **Changer le style global par défaut :** modifier la clé `"active_style"` dans `.agent/skills/cyberpunk-implant-illustrator/config/styles.json` (presets inclus : `cel_shaded_cyberware`, `gritty_ink_screentone`, `anime_noir_neon`, `comic_cel_hybrid`, `anime_cel_hybrid`, `anime_ink_hybrid`, `cyberpunk_tri_hybrid`, `industrial_risograph_orange`, `tactical_flat_olive`, `cyberpunk_illustrative`, `ripperdoc_blueprint`, `neon_synth_vector`), ou ajouter un nouveau preset sous `"styles"`.
* **Ajouter un nouveau type d'implant (ex. `peau`, `colonne`, `squelette`) :**
  ```powershell
  python ".agent/skills/cyberpunk-implant-illustrator/scripts/resolve_implant_context.py" --add-type colonne --label "Colonne vertébrale" --aliases "colonne,rachis,spine" --zones "cervicales,dorsales,lombaires,câblage médullaire"
  ```
  *(Ou simplement créer le dossier `references/<nouveau_type>/` et y déposer une image de référence.)*
* **Travail en lot depuis `remplacements_cyber.csv` :** si l'utilisateur demande plusieurs implants (ex. « génère les implants 11, 12 et 13 »), exécute le workflow séquentiellement ou par petits lots en veillant à inspecter chaque référence une seule fois par type et à contrôler visuellement chaque image produite.
