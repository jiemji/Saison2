# 📋 Rapport d'Analyse — Cyberpunk Saison 2 : Néo-New-York 2077

> Généré le 25/09/2026 — Version Saison 2 (Megadungeon Ryker)  
> Workspace : `e:\JDR\Cyberpunk\Saison2`

---

## 1. Fiche d'Identité

| Propriété | Valeur |
|-----------|--------|
| **Type** | Suite documentaire de campagne JDR, outillage éditorial & Level Design |
| **Stack** | Markdown (Mermaid), Python 3 (stdlib: `json`, `zipfile`, `os`), CSV, XMind, Suite bureautique (DOCX, PPTX, PDF) |
| **Version** | Saison 2 — Arc d'Ouverture *"Évasion de Ryker"* |
| **Taille estimée** | 38 fichiers (14 Markdown / ~2 200 lignes, 1 script Python 359 lignes, 1 CSV 121 lignes, 14 images, 7 docs bureautiques) |
| **Build system** | Script Python autonome ([`build_xmind.py`](file:///e:/JDR/Cyberpunk/Saison2/build_xmind.py)) générant l'archive XMind |
| **Tests** | Aucun framework de test automatisé (validation de syntaxe Python et contrôle intégrité manuels) |
| **Persistance** | Fichiers Markdown, archive zip/mindmap ([`Ryker_Megadungeon_Mindmap.xmind`](file:///e:/JDR/Cyberpunk/Saison2/Ryker_Megadungeon_Mindmap.xmind)), CSV tabulaire, assets graphiques |
| **Point d'entrée** | **Narratif** : [`SAISON_2_CANEVAS.md`](file:///e:/JDR/Cyberpunk/Saison2/SAISON_2_CANEVAS.md) & [`SCENARIO_EVASION_RYKER.md`](file:///e:/JDR/Cyberpunk/Saison2/SCENARIO_EVASION_RYKER.md)<br>**Level Design** : [`RYKER_FLOOR_PLANS.md`](file:///e:/JDR/Cyberpunk/Saison2/RYKER_FLOOR_PLANS.md)<br>**Compilation Mindmap** : [`build_xmind.py`](file:///e:/JDR/Cyberpunk/Saison2/build_xmind.py) |

---

## 2. Architecture

Le projet est conçu comme un écosystème de jeu de rôle sur table (JDR) "tactique et systémique", structuré en couches complémentaires : du lore global jusqu'aux fiches de salles tactiques prêtes à jouer et à la compilation automatisée.

### Diagramme d'Architecture Globale

```mermaid
graph TD
    subgraph Univers ["🌐 Couche Univers & Factions"]
        CANEVAS["SAISON_2_CANEVAS.md<br><i>(Prémices, Lore NNY 2077, P.S.S., MelanIA)</i>"]
        WORLD["World/ Atlas.md & Documents Factions<br><i>(Gangs, Corps, Personnages politiques)</i>"]
        MYST["RYKER_PLOT_AND_MYSTERIES.md<br><i>(Secrets, Sarah.Exe, PNJ clés)</i>"]
    end

    subgraph Systemes ["⚙️ Couche Règles & Systémique"]
        CSV["remplacements_cyber.csv<br><i>(Table de 120 implants)</i>"]
        FAILURES["SYSTEM_FAILURES_IMPACT.md<br><i>(Matrice d'impacts et effets domino)</i>"]
        RULE["Rule/ Player_sheet.pptx<br><i>(Fiche de perso & mécaniques PJ)</i>"]
    end

    subgraph LevelDesign ["🏰 Couche Megadungeon & Cartographie"]
        FLOOR["RYKER_FLOOR_PLANS.md<br><i>(Plans 7 niveaux, voies verticales A-D)</i>"]
        MEGA["RYKER_MEGADUNGEON.md<br><i>(Structure globale 30+ salles)</i>"]
        MAPS["Maps/ *.jpg<br><i>(Rendus 3D isométriques par étage)</i>"]
        SKILL[".agent/skills/cyberpunk-battlemap-architect<br><i>(Génération d'environnements VTT)</i>"]
    end

    subgraph Scenarios ["🎬 Couche Scénarisation Active"]
        SCEN["SCENARIO_EVASION_RYKER.md<br><i>(Scénario Épisodes 1 & 2 prêt à jouer)</i>"]
        EP1["RYKER_EPISODE1_LEVELS.md<br><i>(Fiches salles SS-3 à E-0)</i>"]
        EP2["RYKER_EPISODE2_LEVELS.md<br><i>(Fiches salles E-1 à Toit)</i>"]
        TPL["SCENARIO_TEMPLATE.md<br><i>(Patron de conception de scénarios)</i>"]
    end

    subgraph Tooling ["🛠️ Couche Outillage & Compilation"]
        BUILD["build_xmind.py<br><i>(Générateur Python d'archive XMind)</i>"]
        XMIND["Ryker_Megadungeon_Mindmap.xmind<br><i>(Visualisation arborescente XMind)</i>"]
        MIND_MD["RYKER_MINDMAP.md<br><i>(Miroir Mermaid & documentation)</i>"]
    end

    CANEVAS --> SCEN
    MYST --> SCEN
    FAILURES --> EP1
    FAILURES --> EP2
    FLOOR --> EP1
    FLOOR --> EP2
    FLOOR --> BUILD
    BUILD --> XMIND
    EP1 --> SCEN
    EP2 --> SCEN
    SKILL -.-> MAPS
    CSV -.-> SCEN
```

### Description des Couches

1. **Couche Univers & Factions (`World/`, `SAISON_2_CANEVAS.md`, `RYKER_PLOT_AND_MYSTERIES.md`)** :
   - Définit le cadre dystopique de Néo-New-York 2077 (l'Empereur-Dieu Trump sous le projet Lazare, l'IA MelanIA, le système de MAGA Score).
   - Documente les 5 méga-corporations (T.O.O.R., Truth.Net, P.S.S., K.S.S., Goldfinger Bio-Labs) et les 10 gangs majeurs.
   - Détaille l'intrigue spécifique de la prison de Ryker (le massacre d'Harlem, le Programme Chimère de Sarah.Exe).

2. **Couche Donjon & Level Design (`RYKER_FLOOR_PLANS.md`, `RYKER_MEGADUNGEON.md`, `Maps/`)** :
   - Modélise les 7 niveaux de la prison : SS-3 (Cryo), SS-2 (Morgue/Fret), SS-1 (Technique), E0 (Administration), E1 (Blocs cellulaires), E2 (Max-Sec) et Toit (Héliport/DCA).
   - Fournit 4 voies de transit vertical interconnectées (Voie 1/A : Escaliers de service, Voie 2/B : Voie discrète/ascenseur, Voie 3/C : Conduits & cheminée technique, Voie 4/D : Monte-charge lourd).
   - Intègre les rendus 3D isométriques associés à chaque niveau dans `Maps/`.

3. **Couche Scénarisation & Narration (`SCENARIO_EVASION_RYKER.md`, `RYKER_EPISODE1_LEVELS.md`, `RYKER_EPISODE2_LEVELS.md`)** :
   - Découpage en 2 épisodes (Épisode 1 : Niveaux -3 à 0, ambiance horreur de survie ; Épisode 2 : Niveaux 0 à Toit, ambiance émeute et affrontement hi-tech).
   - Chaque pièce contient : description sensorielle à lire aux joueurs (`🎬 Read-Aloud`), équipements/machines, rôle, état du personnel P.S.S., dangers et sorties.

4. **Couche Systémique & Simulation (`SYSTEM_FAILURES_IMPACT.md`, `remplacements_cyber.csv`)** :
   - Fournit un modèle de causalité réaliste : chaque machine ou disjoncteur saboté ou surchargé produit des conséquences en chaîne (ex. sabotage du TGBT en SS1-02 provoquant le blackout d'Étage 0 et l'arrêt des tourelles).
   - Catalogue de 120 implants cybernétiques répartis par membre corporel, type et niveau de rareté.

5. **Couche Outillage & Intégration IA (`build_xmind.py`, `.agent/skills/`)** :
   - `build_xmind.py` : Script Python générant directement le format XMind natif zippé (`content.json`, `manifest.json`, `metadata.json`) pour restitution visuelle hiérarchique.
   - Skill `cyberpunk-battlemap-architect` : Configuration complète pour l'analyse de plans 2D Draw.io et la génération de battlemaps VTT en vue 2.5D.

---

## 3. Flux de Données

Dans un projet de JDR tactique, le flux de données correspond à la cascade logique allant de la conception à la résolution systémique sur table :

```mermaid
sequenceDiagram
    autonumber
    actor Joueur as Joueurs (PJ)
    participant MJ as Meneur de Jeu
    participant Failures as SYSTEM_FAILURES_IMPACT
    participant Donjon as RYKER_FLOOR_PLANS / Niveaux
    participant XMind as Mindmap / XMind Generator

    Note over MJ, Donjon: Préparation de Séance
    MJ->>XMind: Consultation de l'arborescence (build_xmind.py)
    MJ->>Donjon: Sélection de la salle active (ex: SS1-02 Centrale Électrique)
    MJ->>Joueur: Lecture du texte d'ambiance sensoriel (Read-Aloud)

    Note over Joueur, MJ: Action & Résolution
    Joueur->>MJ: Action déclarée (ex: Sabotage du TGBT / Tech DD 13)
    MJ->>Failures: Évaluation de l'impact systémique
    Failures-->>MJ: Blackout Étage 0 + Arrêt tourelles + Portes magnétiques ouvertes
    MJ->>Donjon: Mise à jour de l'état des pièces adjacentes et voies d'accès
    MJ->>Joueur: Description des conséquences immédiates et opportunités tactiques
```

---

## 4. Conventions du Projet

> [!IMPORTANT]
> Respecter scrupuleusement ces conventions pour toute création de scénario ou mise à jour technique.

| Aspect | Convention Observée | Exemple |
|--------|---------------------|---------|
| **Nommage fichiers doc** | `SCREAMING_SNAKE_CASE.md` | [`RYKER_EPISODE1_LEVELS.md`](file:///e:/JDR/Cyberpunk/Saison2/RYKER_EPISODE1_LEVELS.md) |
| **Nommage scripts** | `snake_case.py` | [`build_xmind.py`](file:///e:/JDR/Cyberpunk/Saison2/build_xmind.py) |
| **Nommage skills** | `kebab-case` | `cyberpunk-battlemap-architect` |
| **Identifiants de pièces** | `[ÉTAGE]-[NUMÉRO]` sur 2 chiffres | `SS3-01`, `SS2-04`, `E0-05`, `E1-01`, `E2-03`, `T-01` |
| **Voies verticales** | Voie A / B / C / D (ou Voie 1 / 2 / 3 / 4) | `Voie A (Escalier A)`, `Voie D (Monte-charge)` |
| **Badges Emojis (Salles)** | Structure normalisée à 5 sections obligatoires | `🎬 Description Cinématographique`<br>`⚙️ Équipements & Machines`<br>`🏛️ Rôle dans la prison`<br>`⚠️ État du Personnel P.S.S.`<br>`🚪 Sorties / Voies` |
| **Textes d'ambiance** | Blockquote italique entre guillemets | `> *"La lumière rouge du girophare..."*` |
| **Tests de règles** | Statistique + Degré de Difficulté (DD) | `(Tech DD 11)`, `(Hack DD 13)`, `(3d6 DG)` |
| **Graphes** | Mermaid standard (`graph TD`, `graph LR`, `mindmap`) | Utilisés dans presque tous les `.md` |

### Patterns de Conception Identifiés

1. **Node-Based Adventure Design** : Documenté dans [`SCENARIO_TEMPLATE.md`](file:///e:/JDR/Cyberpunk/Saison2/SCENARIO_TEMPLATE.md), l'intrigue évite le goulot d'étranglement linéaire et offre systématiquement 3 à 4 alternatives pour progresser (sociale, technique/infiltration, force brute).
2. **Systemic Domino Causality** : Modélisé dans [`SYSTEM_FAILURES_IMPACT.md`](file:///e:/JDR/Cyberpunk/Saison2/SYSTEM_FAILURES_IMPACT.md). Aucun mécanisme n'est isolé ; toute altération d'un sous-système (vapeur, énergie, eau, ventilation) impacte les salles adjacentes.
3. **Double-Deck Mindmapping** : Duplication synchronisée entre un graphe textuel Mermaid visible en Markdown ([`RYKER_MINDMAP.md`](file:///e:/JDR/Cyberpunk/Saison2/RYKER_MINDMAP.md)) et une arborescence binaire interactive riche générée par script ([`build_xmind.py`](file:///e:/JDR/Cyberpunk/Saison2/build_xmind.py)).

---

## 5. Dépendances Clés

| Dépendance | Rôle | Type |
|-----------|------|------|
| **Python 3 stdlib** (`json`, `zipfile`, `os`) | Assemblage du conteneur XMind (génération des fichiers `content.json`, `manifest.json`, `metadata.json`) | Interne / Python |
| **Moteur Mermaid** | Rendu des schémas d'architecture et des plans logiques de circulation | Outil de rendu Markdown |
| **Format XMind ZEN / 8** | Format de destination pour la carte heuristique interactive des 7 étages | Spécification de fichier ouverte (Zip/JSON) |
| **Draw.io (PNG exports)** | Spécification de plans schématiques d'entrée pour le skill battlemap | Outil externe |

---

## 6. Points d'Attention & Risques

> [!WARNING]
> Trois points d'attention majeurs ont été découverts lors de l'analyse.

### 1. Chemins Absolus Hardcodés vers le Disque `D:` (Portabilité rompue)
- **Localisation** : 28 occurrences réparties dans [`build_xmind.py`](file:///e:/JDR/Cyberpunk/Saison2/build_xmind.py#L349) (`xmind_filename = r"d:\Cyberpunk\Saison2\Ryker_Megadungeon_Mindmap.xmind"`), ainsi que dans tous les liens Markdown et balises images de [`RYKER_EPISODE1_LEVELS.md`](file:///e:/JDR/Cyberpunk/Saison2/RYKER_EPISODE1_LEVELS.md), [`RYKER_FLOOR_PLANS.md`](file:///e:/JDR/Cyberpunk/Saison2/RYKER_FLOOR_PLANS.md), [`SAISON_2_CANEVAS.md`](file:///e:/JDR/Cyberpunk/Saison2/SAISON_2_CANEVAS.md), etc.
- **Impact** : L'environnement actuel est situé sur `e:\JDR\Cyberpunk\Saison2`. L'exécution du script Python échoue ou tente d'écrire sur `D:`, et les liens d'images cliquables renvoient vers un lecteur inexistant ou non synchronisé.
- **Remède recommandé** : Utiliser des chemins relatifs ou calculer dynamiquement `os.path.dirname(__file__)` en Python, et employer des chemins relatifs Markdown (`./Maps/...`).

### 2. Délimiteurs de Colonnes Invalides dans `remplacements_cyber.csv` *(✅ Résolu)*
- **Localisation** : Lignes 23, 43, 46, 48, 50 et 65 de [`remplacements_cyber.csv`](file:///e:/JDR/Cyberpunk/Saison2/remplacements_cyber.csv).
- **Problème initial** : Un point-virgule supplémentaire séparait la colonne de description/effets en deux sous-chaînes, générant 8 colonnes au lieu de 7.
- **Statut** : **Corrigé le 25/09/2026**. Les 121 lignes sont désormais strictement conformes au schéma de 7 colonnes et validées par le module Python standard `csv`.

### 3. Absence de Gestionnaire de Version (Git)
- Le workspace n'est pas initialisé comme dépôt Git (`fatal: not a git repository`). Tout refactoring direct expose le travail à une perte irrémédiable sans historique de commits.

---

## 7. Score de Maintenabilité

| Critère | Score | Justification |
|---------|-------|---------------|
| **Lisibilité** | ⭐⭐⭐⭐⭐ (5/5) | Mise en page exemplaire : balises claires, emojis signifiants, citations de jeu bien démarquées et Mermaid lisible. |
| **Séparation des responsabilités** | ⭐⭐⭐⭐☆ (4/5) | Découpage fonctionnel net (Lore / Donjon / Scénario / Systémique / Compilation). |
| **Cohérence des conventions** | ⭐⭐⭐⭐⭐ (5/5) | Nomenclature rigoureuse des pièces (`SS3-01` à `T-03`), des voies et structure CSV désormais 100% normalisée. |
| **Documentation** | ⭐⭐⭐⭐☆ (4/5) | Richesse documentaire exceptionnelle sur l'univers et le scénario. Manquait seulement un guide d'onboarding global. |
| **Testabilité** | ⭐⭐☆☆☆ (2/5) | Aucun test unitaire ni linter automatisé pour valider l'intégrité du CSV ou le schéma du mindmap Python. |
| **Extensibilité** | ⭐⭐⭐⭐⭐ (5/5) | Modèle orienté patron hautement réutilisable grâce à [`SCENARIO_TEMPLATE.md`](file:///e:/JDR/Cyberpunk/Saison2/SCENARIO_TEMPLATE.md) et aux fiches modulaires. |

---

## 8. Guide d'Intervention Rapide

### Pour ajouter une nouvelle salle dans Ryker
1. Définir son identifiant selon l'étage (ex: `SS1-05`) et son rattachement aux voies verticales (A, B, C, D).
2. Ajouter sa fiche dans [`RYKER_EPISODE1_LEVELS.md`](file:///e:/JDR/Cyberpunk/Saison2/RYKER_EPISODE1_LEVELS.md) ou [`RYKER_EPISODE2_LEVELS.md`](file:///e:/JDR/Cyberpunk/Saison2/RYKER_EPISODE2_LEVELS.md) en respectant le patron à 5 sections (`🎬 Read-Aloud`, `⚙️ Équipements`, `🏛️ Rôle`, `⚠️ État Personnel`, `🚪 Sorties`).
3. Ajouter sa ligne dans la matrice des défaillances de [`SYSTEM_FAILURES_IMPACT.md`](file:///e:/JDR/Cyberpunk/Saison2/SYSTEM_FAILURES_IMPACT.md).
4. Ajouter le nœud dans [`build_xmind.py`](file:///e:/JDR/Cyberpunk/Saison2/build_xmind.py) et regénérer la Mindmap.

### Pour ajouter un nouvel implant cybernétique
1. Ouvrir [`remplacements_cyber.csv`](file:///e:/JDR/Cyberpunk/Saison2/remplacements_cyber.csv).
2. Ajouter une ligne en respectant scrupuleusement la structure de 7 colonnes :  
   `"ID";"Partie_Corporelle";"Nom_Cyberware";"Type";"Description";"Effets_Fonctionnalites";"Niveau_Rarete"`
3. Veiller à ne pas insérer de point-virgule non échappé dans les champs textuels.

### Pour régénérer l'archive XMind
1. Vérifier la variable `xmind_filename` dans [`build_xmind.py`](file:///e:/JDR/Cyberpunk/Saison2/build_xmind.py#L349) pour qu'elle pointe sur le répertoire courant.
2. Exécuter : `python build_xmind.py`
3. Vérifier la mise à jour de [`Ryker_Megadungeon_Mindmap.xmind`](file:///e:/JDR/Cyberpunk/Saison2/Ryker_Megadungeon_Mindmap.xmind).

---

## 9. Checklist Pré-Intervention

- [ ] J'ai vérifié que je ne casse pas la portabilité des chemins (utiliser des chemins relatifs, pas de lettre de lecteur en dur).
- [ ] J'ai validé la cohérence des identifiants de salles (`SS3-xx`, `SS2-xx`, `SS1-xx`, `E0-xx`, `E1-xx`, `E2-xx`, `T-xx`).
- [ ] J'ai répercuté les pannes d'une salle ajoutée dans [`SYSTEM_FAILURES_IMPACT.md`](file:///e:/JDR/Cyberpunk/Saison2/SYSTEM_FAILURES_IMPACT.md).
- [ ] Si je modifie [`remplacements_cyber.csv`](file:///e:/JDR/Cyberpunk/Saison2/remplacements_cyber.csv), j'ai vérifié que chaque ligne compte exactement 7 champs séparés par des points-virgules.
- [ ] Si je mets à jour les salles, j'ai synchronisé le fichier [`build_xmind.py`](file:///e:/JDR/Cyberpunk/Saison2/build_xmind.py) et relancé la génération.
