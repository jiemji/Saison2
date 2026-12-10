import json
import zipfile
import os

# Create content.json structure for XMind
xmind_content = [
    {
        "id": "root_node_ryker",
        "title": "Prison de Ryker - Néo-New-York 2077",
        "structureClass": "org.xmind.ui.map.unbalanced",
        "rootTopic": {
            "id": "topic_root",
            "title": "🏰 PRISON DE RYKER (Megadungeon 7 Niveaux)",
            "children": {
                "attached": [
                    {
                        "id": "ss3_branch",
                        "title": "❄️ SOUS-SOL -3 : CRYOSTASE & BIOTECH",
                        "children": {
                            "attached": [
                                {
                                    "id": "ss3_01",
                                    "title": "📌 SS3-01 : Bloc de Cryostase (Départ PJ)",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Girophare rouge, vapeur d'azote cryogénique au sol, cadavres de gardes disloqués.\n⚙️ Équipements: 12 fauteuils Netrunner, tubulures d'azote/sédatifs, carte biométrique du garde mort.\n🏛️ Rôle: Zone de départ des PJ.\n⚠️ 1ère Épreuve: Sanglers (DD11), 4 PNJ zombies baveux, 4 brutes hypertrophiées (3d6 DG).\n🚪 Sorties: Vers SS3-05 (Voie 1), SS3-04 (Voie 2), Conduit Vapeur (Voie 3), Monte-Charge (Voie 4)."
                                        }
                                    }
                                },
                                {
                                    "id": "ss3_02",
                                    "title": "📌 SS3-02 : Bloc Opératoire & Stérilisation",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Table hydraulique inox, lueur clinique, 2 infirmiers P.S.S. acculés.\n⚙️ Équipements: Table inox, 2 bras chirurgicaux, 2 drones de stérilisation décalibrés (lasers rouge).\n🏛️ Rôle: Pose/extraction de cyberware.\n⚠️ Panne: Drones détraqués tirant au laser sur tout être vivant.\n🚪 Sortie: Vers le couloir central SS3-CORR ou Monte-charge (Voie 4)."
                                        }
                                    }
                                },
                                {
                                    "id": "ss3_03",
                                    "title": "📌 SS3-03 : Labo Neuro-Reconditionnement",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Serveurs Goldfinger clignotants, casques d'induction suspendus, chaises abandonnées.\n⚙️ Équipements: Serveur maître CYBER-OVERRIDE (Clé biométrique d'activation des implants PJ).\n🏛️ Rôle: Réécriture mémorielle et bridage d'implants.\n⚠️ Indice: Reveliait du protocole de débridage (signal 120Hz requis).\n🚪 Sortie: Vers couloir central SS3-CORR ou Monte-charge (Voie 4)."
                                        }
                                    }
                                },
                                {
                                    "id": "ss3_04",
                                    "title": "📌 SS3-04 : Bureau du Médecin-Chef",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Miroir sans tain, pénombre bleutée, porte de secours arrière ouverte.\n⚙️ Équipements: Terminal P.S.S. ouvert (e-mails Sarah.Exe), coffre de stimulants/neuroleptiques.\n🏛️ Rôle: Direction médicale du SS-3.\n⚠️ État: Médecin-Chef en fuite par l'accès privé.\n🚪 Sortie: Voie 2 (Escalier de secours du docteur vers SS2-02)."
                                        }
                                    }
                                },
                                {
                                    "id": "ss3_05",
                                    "title": "📌 SS3-05 : Sas de Décontamination",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Sifflement continu, pulvérisateurs de brume chimique amère.\n⚙️ Équipements: Double porte asservie, douches Hazmat, broyeur bio.\n🏛️ Rôle: Étanchéité biologique.\n⚠️ Panne: Verrouillé en confinement d'urgence (ouvrable avec pass Miller/hack).\n🚪 Sortie: Voie 1 (Escalier A vers SS2-01 Morgue)."
                                        }
                                    }
                                }
                            ]
                        }
                    },
                    {
                        "id": "ss2_branch",
                        "title": "☣️ SOUS-SOL -2 : MORGUE & FRET",
                        "children": {
                            "attached": [
                                {
                                    "id": "ss2_01",
                                    "title": "📌 SS2-01 : Morgue & Tiroirs Froids",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Brouillard givrant à -15°C, néon blafard, odeur de formol.\n⚙️ Équipements: 24 tiroirs froids, 2 tables d'autopsie granite.\n🏛️ Rôle: Stockage des dépouilles.\n⚠️ Rencontre: Sergent Miller (P.S.S. corrompu) + 2 Scavs Bratva (Trafic d'organes Bio-Fresh).\n Butin: Pistolet Lourd 9mm, Fusil à azote, Carte biométrique Miller (ouvre SS2/SS1).\n🚪 Sortie: Vers Escalier A (Voie A)."
                                        }
                                    }
                                },
                                {
                                    "id": "ss2_02",
                                    "title": "📌 SS2-02 : Salle d'Incinération Plasma",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Chaleur étouffante, gueule rougeoyante à 1500°C, broyeur d'os.\n⚙️ Équipements: Four plasma double chambre, conduits de fumée.\n🏛️ Rôle: Élimination des déchets biologiques.\n⚠️ Épreuve: Coupure manuelle vanne gaz plasma (Vigueur DD11) & escalade conduit chaud (Endurance DD12).\n🚪 Sortie: Voie C (Cheminée plasma vers SS1-02 Centrale)."
                                        }
                                    }
                                },
                                {
                                    "id": "ss2_03",
                                    "title": "📌 SS2-03 : Armurerie Secondaire P.S.S.",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Racks d'acier mât sous LED rouges, odeur d'huile d'arme.\n⚙️ Équipements: Gilets pare-balles (SP9), 2 fusils à pompe (3d6 DG), 4 grenades flash.\n🏛️ Rôle: Réserve tactique du sous-sol.\n⚠️ Épreuve: Tourelle automatique 5.56mm au plafond (Gel par azote, carte Miller ou Agilité DD12).\n🚪 Sortie: Vers Couloir SS2-CORR."
                                        }
                                    }
                                },
                                {
                                    "id": "ss2_04",
                                    "title": "📌 SS2-04 : Monte-Charge Lourd & Dépôt de Fret",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Gouffre vertical de béton brut, plateforme de 10 tonnes, barge Scav amarrée.\n⚙️ Équipements: Plateforme hydraulique, treuil mécanique, accès quai marin.\n🏛️ Rôle: Transit lourd de marchandises et barge Scav.\n⚠️ Sortie Voie B: Câble de treuil barge -> SS1-01. Voie D: Monte-charge bloqué mi-chemin (Vigueur DD12)."
                                        }
                                    }
                                }
                            ]
                        }
                    },
                    {
                        "id": "ss1_branch",
                        "title": "⚙️ SOUS-SOL -1 : CENTRALE TECHNIQUE & EAU",
                        "children": {
                            "attached": [
                                {
                                    "id": "ss1_01",
                                    "title": "📌 SS1-01 : Station Traitement Eau & Pompes",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Eau noire salée aux genoux, tuyaux de couleur, câble 220V pendoyant mortel.\n⚙️ Équipements: 4 pompes de refoulement, unité de dessalement, câble haute tension.\n🏛️ Rôle: Pompage et potabilisation eau.\n⚠️ Épreuve: Court-circuit câble (Tech DD11) ou gilet isolant.\n🚪 Sortie: Voie C (Puits de drainage vers E0-05)."
                                        }
                                    }
                                },
                                {
                                    "id": "ss1_02",
                                    "title": "📌 SS1-02 : Centrale Électrique / TGBT",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Air saturé d'ozone et statique, 2 techniciens P.S.S. s'affairant.\n⚙️ Équipements: 2 générateurs Diesel, Tableau Général TGBT.\n🏛️ Rôle: Alimentation électrique d'urgence.\n⚠️ Sabotage: Abattre le TGBT plonge l'Étage 0 dans le Blackout total et éteint les caméras E0-01.\n🚪 Sortie: Voie B (Escalier B vers Réfectoire Garde E0-02)."
                                        }
                                    }
                                },
                                {
                                    "id": "ss1_03",
                                    "title": "📌 SS1-03 : Blanchisserie Industrielle",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Vapeur chaude 120°C, tambours rotatifs, détergent glissant.\n⚙️ Équipements: Machines à laver, convoyeur à vêtements, fûts de savon.\n🏛️ Trésor: Uniformes neufs de la milice P.S.S. (permet l'infiltration déguisée à l'Étage 0).\n⚠️ Épreuve: Fermeture vanne vapeur (Agilité DD11).\n🚪 Sortie: Voie A (Escalier A) ou Voie D (Monte-charge vers Armurerie E0-03)."
                                        }
                                    }
                                },
                                {
                                    "id": "ss1_04",
                                    "title": "📌 SS1-04 : Station de Ventilation",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Souffle d'air furieux, turbine géante de 4m de diamètre.\n⚙️ Équipements: Turbine titane 4m, régulateur barométrique mural.\n🏛️ Rôle: Purificateur d'air et renouvellement.\n⚠️ Épreuve: Inversion/arrêt pales turbine (Tech DD11).\n🚪 Sortie: Voie C (Gaine d'aération principale vers E0-05 ou E0-04)."
                                        }
                                    }
                                }
                            ]
                        }
                    },
                    {
                        "id": "e0_branch",
                        "title": "🏛️ ÉTAGE 0 : REZ-DE-CHAUSSÉE & ADMINISTRATION",
                        "children": {
                            "attached": [
                                {
                                    "id": "e0_01",
                                    "title": "📌 E0-01 : Poste de Contrôle & Salle des Écrans",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Mur de 32 écrans, gyrophares, agents P.S.S. en panique.\n⚙️ Équipements: Consoles d'asservissement des portes et tourelles, scanner X-Ray.\n🏛️ Rôle: Cœur de la sécurité de Ryker.\n⚠️ Épreuve: Piratage console pour déclencher la mutinerie à l'Étage 1.\n🚪 Sorties: Vers E0-HALL, Cour E0-04, Sas Pont E0-05."
                                        }
                                    }
                                },
                                {
                                    "id": "e0_02",
                                    "title": "📌 E0-02 : Réfectoire du Personnel & Cuisine",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Odeur de café synthétique, repas abandonnés, gardes s'armant.\n⚙️ Équipements: Distributeurs, cuisine industrielle, armoire à stimulants.\n🏛️ Rôle: Restauration de la garde P.S.S.\n🚪 Sortie: Voie B (Escalier B de service vers E1-03 Réfectoire Détenus)."
                                        }
                                    }
                                },
                                {
                                    "id": "e0_03",
                                    "title": "📌 E0-03 : Armurerie Principale de la Garnison",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Sanctuaire d'acier noir, racks motorisés, néoprène neuf.\n⚙️ Équipements: Fusils d'assaut (3d6 DG), armures lourdes (SP12), boucliers balistiques.\n🏛️ Rôle: Armement lourd de la milice.\n⚠️ Épreuve: Scanner rétinien officier ou carte Miller.\n🚪 Sortie: Voie D (Conduit monte-charge vers Fosse E1-01)."
                                        }
                                    }
                                },
                                {
                                    "id": "e0_04",
                                    "title": "📌 E0-04 : Cour de Promenade Fortifiée",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Pluie acide cinglante, projecteurs xénon, murs de 8m avec ronces (10 000V).\n⚙️ Équipements: 4 miradors avec tourelles jumelées 20mm.\n🏛️ Rôle: Zone d'exercice et tampon extérieur.\n🚪 Sortie: Voie C (Échelle d'incendie vers Balcon E1)."
                                        }
                                    }
                                },
                                {
                                    "id": "e0_05",
                                    "title": "📌 E0-05 : Sas du Pont Suspendu",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Porte marine monstrueuse, sifflement du vent marin.\n⚙️ Équipements: Double porte blindée anti-explosion, herses hydrauliques.\n🏛️ Rôle: Accès terrestre vers le continent.\n🚪 Sortie: Évasion directe par la route du pont."
                                        }
                                    }
                                }
                            ]
                        }
                    },
                    {
                        "id": "e1_branch",
                        "title": "🏢 ÉTAGE 1 : BLOC CELLULAIRE PRINCIPAL",
                        "children": {
                            "attached": [
                                {
                                    "id": "e1_01",
                                    "title": "📌 E1-01 : Blocs Cellulaires A & B",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Cathédrale de tôle, 60 cellules, rumeur d'émeute et sirènes.\n⚙️ Équipements: Serrures électromagnétiques pneumatiques centralisées.\n🏛️ Rôle: Hébergement des détenus.\n⚠️ Épreuve: Déclenchement de la mutinerie générale des 60 cellules.\n🚪 Sorties: Voie D (Monte-charge vers E2-04 Commandement)."
                                        }
                                    }
                                },
                                {
                                    "id": "e1_02",
                                    "title": "📌 E1-02 : Passerelles de Garde Suspendues",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Couloirs métalliques à 4m de haut, balustrades polycarbonate (4cm).\n⚙️ Équipements: Tourelles murales non-létales (gaz CS / tazers).\n🏛️ Rôle: Surveillance surélevée des gardes.\n🚪 Sortie: Voie A (Escalier B vers E2-CORR Max-Sec)."
                                        }
                                    }
                                },
                                {
                                    "id": "e1_03",
                                    "title": "📌 E1-03 : Réfectoire des Détenus",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Tables plastique gris boulonnées, jus de Nutri-Sludge verdâtre.\n⚙️ Équipements: Distributeurs de pâte nutritive, comptoir blindé.\n⚠️ Piège: Explosion conduite de Nutri-Sludge pour paraser les gardes."
                                        }
                                    }
                                },
                                {
                                    "id": "e1_04",
                                    "title": "📌 E1-04 : Infirmerie Générale Détenus",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Odeur d'éther, 6 lits à sangles, mur vert hôpital.\n⚙️ Trésor: 4 Max-Stims de soin lourd (soignent 2d6 PV).\n🚪 Sortie: Voie C (Gaine fluides médicaux vers E2-03 Cyborgs)."
                                        }
                                    }
                                },
                                {
                                    "id": "e1_05",
                                    "title": "📌 E1-05 : Parloirs Visiteurs",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: 8 cabines à vitrage blindé 8cm, interphones en fonte.\n⚙️ Équipements: Portiques de détection d'implants.\n🚪 Sortie: Voie B (Ascenseur service visiteurs vers E2-02 Interrogatoire)."
                                        }
                                    }
                                }
                            ]
                        }
                    },
                    {
                        "id": "e2_branch",
                        "title": "🔒 ÉTAGE 2 : MAX-SEC & COMMANDEMENT",
                        "children": {
                            "attached": [
                                {
                                    "id": "e2_01",
                                    "title": "📌 E2-01 : Bloc Max-Sec (Isolement)",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Couloir d'acier 15cm, silence oppressant des brouilleurs.\n⚙️ Équipements: 10 cellules blindées, brouilleurs électromagnétiques.\n⚠️ Épreuve: Couper brouilleurs pour libérer des PNJ Netrunners/Solos d'élite.\n🚪 Sortie: Voie C (Gaine évacuation fumées vers T-03 DCA)."
                                        }
                                    }
                                },
                                {
                                    "id": "e2_02",
                                    "title": "📌 E2-02 : Salle d'Interrogatoire Neuro-Somatique",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Projecteur impitoyable, fauteuil titane, Brain-Scanner à aiguilles.\n⚙️ Révélation: Braindance du procès falsifié des PJ par Sarah.Exe et Rex Cannon.\n🚪 Sortie: Voie D (Échelle secours extérieure vers T-01 Héliport)."
                                        }
                                    }
                                },
                                {
                                    "id": "e2_03",
                                    "title": "📌 E2-03 : Secteur Maintenance Cyborgs P.S.S.",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Caverne d'acier, portiques hydrauliques, odeur d'huile chaude.\n⚙️ Équipements: 2 Cyborgs Heavy-MkII (Boss de l'Épisode 2).\n💥 CLIMAX: Morceau Lil' Z-RO -> Emergency Override -> ACTIVATION DES IMPLANTS DES PJ !\n🚪 Sortie: Voie B (Ascenseur ravitaillement vers T-02 Antenne)."
                                        }
                                    }
                                },
                                {
                                    "id": "e2_04",
                                    "title": "📌 E2-04 : Commandement Principal & Serveurs MelanIA",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Console holographique 3D, baies givrées d'azote liquide.\n⚙️ Équipements: Serveurs MelanIA, commutateur Lockdown Absolute.\n⚠️ Hack: Ouverture définitive porte du pont E0-05 ou portes Toit.\n🚪 Sortie: Voie A (Escalier VIP blindé vers T-01 Héliport)."
                                        }
                                    }
                                }
                            ]
                        }
                    },
                    {
                        "id": "toit_branch",
                        "title": "🚁 LE TOIT : HÉLIPORT & TOURELLES DCA",
                        "children": {
                            "attached": [
                                {
                                    "id": "t_01",
                                    "title": "📌 T-01 : Héliport VIP & Piste AV",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Vent marin, pluie acide, balisage ambré dans le brouillard.\n⚙️ Équipements: Piste titane, AV Aerodyne du Directeur en chauffe.\n💥 OPTION FUITE 1: Voler l'AV du Directeur et s'enfuir par les airs !"
                                        }
                                    }
                                },
                                {
                                    "id": "t_02",
                                    "title": "📌 T-02 : Antenne Truth.Net (25 mètres)",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Pylône colossal vibrant sous les mégawatts, paraboles orientables.\n⚙️ Équipements: Émetteurs MAGA-Net et relais P.S.S.\n💥 OPTION FUITE 2: Explosion pylône -> Tyrolienne sur câble satellite vers le pont !"
                                        }
                                    }
                                },
                                {
                                    "id": "t_03",
                                    "title": "📌 T-03 : Batteries Tourelles DCA & Miradors",
                                    "notes": {
                                        "plain": {
                                            "content": "🎬 Ambiance: Canons rotatifs 20mm balayant le ciel, barbelés rasoirs.\n⚙️ Équipements: 4 tourelles automatiques DCA, radar thermique 360°.\n💥 OPTION FUITE 3: Hacker matrice IFF -> Les tourelles abattent les hélicos P.S.S. !"
                                        }
                                    }
                                }
                            ]
                        }
                    }
                ]
            }
        }
    }
]

# Chemins portables
base_dir = os.path.dirname(os.path.abspath(__file__))
xmind_filename = os.path.join(base_dir, "Ryker_Megadungeon_Mindmap.xmind")
csv_path = os.path.join(base_dir, "remplacements_cyber.csv")
guide_path = os.path.join(base_dir, "RYKER_CYBERWARE_INTERACTIONS.md")

# Injection automatique des sous-éléments Cyberware si le guide et le CSV existent
if os.path.exists(csv_path) and os.path.exists(guide_path):
    import csv
    import re
    
    cyber_catalog = {}
    with open(csv_path, encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter=";"):
            cyber_catalog[int(row["ID"])] = row

    part_emojis = {
        "Bras": "🦾", "Main": "✋", "Jambe": "🦿",
        "Pieds": "🥾", "Oeil et Oreille": "👁️", "Cerveau": "🧠"
    }

    with open(guide_path, encoding="utf-8") as f:
        guide_text = f.read()

    parsed_interactions = {}
    for sec in guide_text.split("### 📌 ")[1:]:
        lines = sec.strip().split("\n")
        room_code = lines[0].strip().split(":")[0].strip()
        interactions = []
        for line in lines:
            m = re.match(r"^\s*-\s*\*\*ID\s+(\d+)\s*\((.*?)\)\*\*(?:\s*ou\s*\*\*ID\s+(\d+)\s*\((.*?)\)\*\*)?\s*:\s*(.*)", line)
            if m:
                id1, name1, id2, name2, desc = int(m.group(1)), m.group(2).strip(), int(m.group(3)) if m.group(3) else None, m.group(4).strip() if m.group(4) else None, m.group(5).strip()
                interactions.append({"id": id1, "name": name1, "desc": desc})
                if id2 and name2:
                    interactions.append({"id": id2, "name": name2, "desc": desc})
        parsed_interactions[room_code] = interactions

    canonical_cats = [
        ("Bras", "🦾 Bras", "bras"),
        ("Main", "✋ Mains", "mains"),
        ("Jambe", "🦿 Jambes", "jambes"),
        ("Pieds", "🥾 Pieds", "pieds"),
        ("Oeil et Oreille", "👁️ Yeux & Oreilles", "yeux_oreilles"),
        ("Cerveau", "🧠 Cerveau", "cerveau")
    ]

    for sheet in xmind_content:
        root = sheet.get("rootTopic", {})
        for branch in root.get("children", {}).get("attached", []):
            for room in branch.get("children", {}).get("attached", []):
                code = room.get("title", "").split(":")[0].replace("📌", "").strip()
                room_id = room.get("id", "room")
                if code in parsed_interactions:
                    by_category = {}
                    seen = set()
                    for item in parsed_interactions[code]:
                        cid = item["id"]
                        if cid in seen:
                            continue
                        seen.add(cid)
                        info = cyber_catalog.get(cid, {})
                        part = info.get("Partie_Corporelle", "Autre")
                        by_category.setdefault(part, []).append((item, info))

                    category_nodes = []
                    for raw_part, cat_title, cat_slug in canonical_cats:
                        if raw_part in by_category:
                            implant_nodes = []
                            for it, info in by_category[raw_part]:
                                cid = it["id"]
                                emoji = part_emojis.get(raw_part, "⚙️")
                                nom = info.get("Nom_Cyberware", it["name"])
                                type_ = info.get("Type", "")
                                rarete = info.get("Niveau_Rarete", "")
                                desc_std = info.get("Description", "")
                                effets_std = info.get("Effets_Fonctionnalites", "")
                                implant_nodes.append({
                                    "id": f"{room_id}_cyber_{cid}",
                                    "title": f"{emoji} ID {cid} : {nom}",
                                    "notes": {
                                        "plain": {
                                            "content": f"💡 USAGE TACTIQUE DANS LA PIÈCE :\n{it['desc']}\n\n⚙️ FICHE CYBERWARE ({raw_part} - {rarete}) :\n• Type : {type_}\n• Description : {desc_std}\n• Effets : {effets_std}"
                                        }
                                    }
                                })
                            category_nodes.append({
                                "id": f"{room_id}_cat_{cat_slug}",
                                "title": cat_title,
                                "children": {"attached": implant_nodes}
                            })

                    room["children"] = {
                        "attached": [{
                            "id": f"{room_id}_remplacements_root",
                            "title": "🦾 Remplacements",
                            "children": {"attached": category_nodes}
                        }]
                    }

# Conserver les fichiers existants de l'archive (Thumbnails, metadata, etc.)
existing_files = {}
if os.path.exists(xmind_filename):
    try:
        with zipfile.ZipFile(xmind_filename, "r") as zf:
            existing_files = {name: zf.read(name) for name in zf.namelist()}
    except Exception:
        pass

manifest_data = {
    "file-entries": {
        "content.json": {},
        "metadata.json": {}
    }
}
if "Thumbnails/thumbnail.png" in existing_files:
    manifest_data["file-entries"]["Thumbnails/thumbnail.png"] = {}

metadata_data = {}

with zipfile.ZipFile(xmind_filename, "w", zipfile.ZIP_DEFLATED) as zf:
    for name, content in existing_files.items():
        if name != "content.json" and name != "manifest.json" and name != "metadata.json":
            zf.writestr(name, content)
    zf.writestr("content.json", json.dumps(xmind_content, ensure_ascii=False, indent=2))
    zf.writestr("manifest.json", json.dumps(manifest_data, indent=2))
    zf.writestr("metadata.json", json.dumps(metadata_data, indent=2))

print(f"XMind Mindmap generated successfully at {xmind_filename}")

