# Rapport de qualité des données

Fichier généré par `python -m src.cli validate` puis complété par `build`. Ne pas le modifier à la main.

Années traitées : 2010 à 2025. Données récupérées le 2026-12-28.

## Synthèse

- Contrôles exécutés : 28, dont 24 réussis et 4 échoués (0 critique(s), 4 alerte(s)).
- Contrôles non exécutés : 0.
- Lignes lues dans les sources : 194 069 003.
- Lignes retenues, France et voitures particulières : 17 995 621.
- Lignes rejetées : 1.
- Doublons d'identifiant : 0.

## Contrôles

| Contrôle | Famille | Vérification | Niveau | Statut | Résultat |
|---|---|---|---|---|---|
| S1 | Structure | Empreinte SHA-256 des fichiers Bronze | Critique | Réussi | 12 fichiers, altérés : aucun |
| S2 | Structure | Colonnes et types des tables Silver | Critique | Réussi | 3 tables, non conformes : aucun |
| S3 | Structure | Absence de valeur manquante dans les tables Silver | Critique | Réussi | tables concernées : aucun |
| S4 | Structure | Unicité du grain des tables Silver | Critique | Réussi | tables concernées : aucun |
| S5 | Structure | Absence d'identifiant répété dans les sources | Critique | Réussi | 0 doublon(s) sur 17995621 lignes retenues |
| S6 | Structure | Lecture de tous les documents | Alerte | Réussi | 0 document(s) en quarantaine |
| M1 | Métier | Volumes entiers et strictement positifs | Critique | Réussi | tables concernées : aucun |
| M2 | Métier | Conservation : volume extrait = volume Silver + volume rejeté | Critique | Réussi | écarts : aucun ; 1 ligne(s) rejetée(s) |
| M3 | Métier | Volume dont le modèle vient d'une règle explicite | Alerte | Réussi | 96,48 % (seuil 90 %) |
| M4 | Métier | Volume sans nom de modèle dans la source | Alerte | Réussi | 0,0012 % (seuil 0,1 %) |
| M5 | Métier | Noms de modèles uniques sans tenir compte de la casse | Critique | Réussi | 1037 modèles |
| H1 | Historique | Présence de toutes les années demandées | Critique | Réussi | 2010-2025, absentes : aucun |
| H2 | Historique | Continuité de la série mensuelle depuis janvier | Critique | Réussi | 203 mois, années incomplètes à tort : aucun |
| H3 | Historique | Évolution annuelle du marché dans les limites fixées | Alerte | Réussi | extrêmes : -25,01 % et +15,24 % |
| H4 | Historique | Absence d'effondrement d'une marque d'une année à l'autre | Alerte | Échoué | Chevrolet 2015 (4808 puis 307), Smart 2020 (10295 puis 1694), Lynk & Co 2024 (3307 puis 519), Land Rover 2025 (11000 puis 818) |
| H5 | Historique | Données par modèle définitives pour toutes les années | Alerte | Échoué | provisoires : 2025 |
| A1 | Agrégats | Somme des mois = total annuel du SDES | Critique | Réussi | écart maximal 0,0000 % |
| A2 | Agrégats | Total AEE à moins de 10 % du total SDES | Critique | Réussi | de -2,41 % à +5,19 % |
| A3 | Agrégats | Total AEE à moins de 5 % du total SDES | Alerte | Échoué | dépassements : 2016 (+5,19 %) |
| A4 | Agrégats | Périmètre AEE stable d'une année à l'autre | Alerte | Échoué | ruptures : 2012, 2015, 2016, 2019, 2020 |
| A5 | Agrégats | Répartition par énergie de l'AEE proche de celle du SDES | Alerte | Réussi | écart maximal 1,92 points (Diesel, 2018) |
| A6 | Agrégats | Volumes de Peugeot, Citroën et Renault-Dacia face au tableau Insee | Alerte | Réussi | 12 comparaisons, écart maximal -3,46 % (Peugeot, 2011) |
| G1 | Gold | Unicité des clés primaires | Critique | Réussi | 15 tables, en défaut : aucun |
| G2 | Gold | Intégrité des clés étrangères | Critique | Réussi | 18 relations, orphelines : aucun |
| G3 | Gold | Totaux des faits égaux à ceux de Silver | Critique | Réussi | tables en écart : aucun |
| G4 | Gold | Parts de marché totalisant 100 % chaque année | Critique | Réussi | tables en défaut : aucun |
| G5 | Gold | Rangs annuels commençant à 1 et sans dépassement | Critique | Réussi | 0 année(s) en défaut |
| G6 | Gold | Marque du fait identique à celle du modèle | Critique | Réussi | 0 ligne(s) en défaut |

Un contrôle critique en échec empêche la construction de Gold. Une alerte signale une limite à connaître avant d'interpréter les chiffres.

## Lignes par fichier

| Source | Ressource | Lignes lues | Lignes retenues | Doublons | Volume |
|---|---|---|---|---|---|
| sdes_annuel | neufs_communal | 934 023 | 327 037 | 0 | 30 938 393 |
| sdes_mensuel | mensuel_national | 203 | 203 | 0 | 32 496 703 |
| aee_co2 | co2cars_2010_2019 | 129 641 422 | 7 048 217 | 0 | 21 082 279 |
| aee_co2 | co2cars_2020 | 11 742 439 | 1 761 404 | 0 | 1 761 404 |
| aee_co2 | co2cars_2021 | 9 920 521 | 1 777 879 | 0 | 1 777 879 |
| aee_co2 | co2cars_2022 | 9 479 544 | 1 638 878 | 0 | 1 638 878 |
| aee_co2 | co2cars_2023 | 10 734 898 | 1 889 602 | 0 | 1 889 602 |
| aee_co2 | co2cars_2024 | 10 782 314 | 1 820 622 | 0 | 1 820 622 |
| aee_co2 | co2cars_2025 | 10 833 597 | 1 731 737 | 0 | 1 731 737 |
| insee_tef | tef_2013 | 14 | 14 | 0 |  |
| insee_tef | tef_2014 | 14 | 14 | 0 |  |
| insee_tef | tef_2015 | 14 | 14 | 0 |  |

Les lignes écartées à la lecture concernent d'autres pays (AEE) ou d'autres catégories de véhicules (SDES). Elles ne sont pas des rejets.

## Lignes rejetées

| Source | Motif | Année | Détail | Lignes | Volume |
|---|---|---|---|---|---|
| aee_co2 | categorie_hors_perimetre | 2021 | MERCEDES-BENZ / VITO / N1 / DIESEL | 1 | 1 |

## Documents en quarantaine

Aucun.

## Couverture historique et complétude

| Année | Mois publiés | Volume SDES | Volume AEE | Écart AEE/SDES (%) | Volume avec modèle (%) |
|---|---|---|---|---|---|
| 2010 | 12 | 2 274 382 | 2 250 395 | -1,05 | 99,995 |
| 2011 | 12 | 2 227 506 | 2 173 906 | -2,41 | 99,989 |
| 2012 | 12 | 1 920 672 | 1 931 777 | 0,58 | 100,000 |
| 2013 | 12 | 1 816 678 | 1 827 319 | 0,59 | 100,000 |
| 2014 | 12 | 1 827 179 | 1 838 594 | 0,62 | 100,000 |
| 2015 | 12 | 1 955 937 | 2 010 922 | 2,81 | 100,000 |
| 2016 | 12 | 2 060 169 | 2 167 061 | 5,19 | 100,000 |
| 2017 | 12 | 2 157 670 | 2 255 660 | 4,54 | 100,000 |
| 2018 | 12 | 2 223 581 | 2 320 925 | 4,38 | 100,000 |
| 2019 | 12 | 2 258 277 | 2 305 720 | 2,10 | 100,000 |
| 2020 | 12 | 1 693 530 | 1 761 404 | 4,01 | 100,000 |
| 2021 | 12 | 1 708 675 | 1 777 878 | 4,05 | 100,000 |
| 2022 | 12 | 1 576 950 | 1 638 878 | 3,93 | 100,000 |
| 2023 | 12 | 1 817 346 | 1 889 602 | 3,98 | 100,000 |
| 2024 | 12 | 1 755 167 | 1 820 622 | 3,73 | 100,000 |
| 2025 | 12 | 1 664 674 | 1 731 737 | 4,03 | 100,000 |
| 2026 | 11 |  |  |  |  |
