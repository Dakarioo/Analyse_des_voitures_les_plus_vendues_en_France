# Phase 03 : rapport Power BI

Exécution de référence : 28 décembre 2026.

## 1. Résumé exécutif

Le rapport Power BI est construit, ouvert et contrôlé dans Power BI Desktop. Il existe en deux formats : un projet PBIP, versionnable, et un fichier PBIX avec ses données.

- 4 pages d'analyse et une page de méthode, 78 visuels et éléments de page.
- 19 tables, dont les 15 tables Gold, 12 relations et 91 mesures.
- 52 995 valeurs comparées entre Power BI et les données Gold, sans écart.
- 7 captures faites dans Power BI Desktop.
- 168 tests automatisés réussis, dont 16 nouveaux.

L'ETL et les données Gold n'ont pas été modifiés.

## 2. Environnement Power BI détecté

| Élément | État |
|---|---|
| Power BI Desktop | 2.161.851.0, installé depuis le Microsoft Store, Windows 11 |
| Formats utilisés | PBIP, TMDL pour le modèle, PBIR pour le rapport, PBIX |
| Compte Power BI | Non connecté : aucune publication dans le service |
| Visuels externes | Aucun |

Les chiffres de référence de la phase 02 ont été vérifiés avant de commencer : 12 fichiers sources, 194 069 003 lignes lues, 15 tables, 31 fichiers exportés, 152 tests, 28 contrôles dont 4 alertes.

## 3. Méthode de création du rapport

1. Inspection des 15 exports et de leurs clés.
2. Écriture par script des définitions du modèle (TMDL) et du rapport (PBIR), à partir de la structure réelle des exports.
3. Ouverture dans Power BI Desktop, chargement des données, correction des défauts visibles, puis enregistrement par Power BI Desktop.
4. Contrôle des mesures sur le modèle ouvert et essai des filtres à l'écran.
5. Enregistrement au format PBIX, fermeture, réouverture, nouveau contrôle et captures.

Les scripts d'écriture ont servi à la construction et ne sont pas dans le dépôt. Le projet PBIP fait référence : il se modifie dans Power BI Desktop ou dans un éditeur de texte.

## 4. Modèle sémantique construit

| Tables | Nombre | Rôle |
|---|---|---|
| Faits | 3 | Modèles (AEE), départements (SDES), mois (SDES) |
| Dimensions | 7 | Année, date, marque, modèle, motorisation, géographie, source |
| Indicateurs et références | 5 | Contrôle et page de méthode, sans relation |
| Tables du rapport | 4 | Mesures, deux listes du comparateur, classes de la carte |

Les données sont importées depuis les fichiers Parquet. Quelques colonnes d'affichage sont ajoutées dans Power Query, sans changer les valeurs. Le détail est dans [docs/04_MODELE_POWERBI.md](../docs/04_MODELE_POWERBI.md).

## 5. Relations

Douze relations de un à plusieurs, actives, à sens unique, de la dimension vers le fait. Aucune ligne de fait n'est orpheline.

Aucune table ne relie un modèle à un département, et aucune page ne propose ces deux filtres ensemble. Un test automatisé le vérifie.

## 6. Mesures DAX implémentées

| Dossier | Mesures |
|---|---|
| A. Marché national | 16 |
| B. Constructeurs | 13 |
| C. Modèles | 8 |
| D. Motorisations | 11 |
| E. Territoires | 11 |
| F. Comparateur | 7 |
| G. Textes et affichage | 25 |

Toutes ont une description et sont documentées dans [docs/07_MESURES_DAX.md](../docs/07_MESURES_DAX.md). Trois règles y sont appliquées :

- les parts de marques et de modèles sont calculées sur le total de l'AEE, les autres sur celui du SDES ;
- une variation de volume par modèle reste vide les années où le périmètre de l'AEE change ;
- 2026 n'est comparée qu'aux mêmes mois de 2025.

## 7. Résultats des validations

| Contrôle | Résultat |
|---|---|
| Mesures comparées à un calcul SQL indépendant | 110 comparaisons, 52 995 valeurs, 0 écart |
| Lignes chargées, table par table | Identiques aux exports pour les 15 tables |
| Mesures en erreur | 0 sur 91 |
| Requête la plus lente | 0,7 seconde, classement de tous les modèles sur toutes les années |
| Filtres, boutons et infobulle essayés à l'écran | 15 essais, deux défauts trouvés et corrigés |
| Tests automatisés | 168 réussis |

Les mesures de couleur et de texte du dossier G ne sont pas couvertes par la comparaison SQL : elles ont été relues à l'écran. Les résultats sont dans [controles_mesures.csv](../powerbi/validation/controles_mesures.csv) et [controles_visuels.md](../powerbi/validation/controles_visuels.md).

## 8. Pages développées

| Page | Question | Filtres |
|---|---|---|
| Vue d'ensemble | Où en est le marché français des voitures neuves ? | Année, période de la courbe |
| Modèles et constructeurs | Quels modèles et quelles marques dominent ? | Année, énergie, marque, deux modèles |
| Évolution historique | Comment le marché a-t-il changé depuis 2011 ? | Période, marques |
| Motorisations et territoires | Où et chez qui l'électrique progresse-t-il ? | Année, zone, région, type d'acheteur |
| Méthode et limites | Que mesurent ces chiffres ? | Aucun |

La page de méthode est masquée dans les onglets et s'ouvre par un bouton présent sur les quatre autres.

## 9. Visuels créés

| Type | Emplacement |
|---|---|
| Cartes d'indicateurs et constats | Pages 1 et 2 |
| Courbes | Pages 1 à 4 |
| Barres et colonnes | Pages 1 à 4 et méthode |
| Matrices | Page 3 : rangs des modèles, avant et après 2020 |
| Tableaux | Pages 2, 4 et méthode |
| Carte de formes des 101 départements | Page 4 |
| Infobulles enrichies | Classements, courbes et carte |

## 10. Choix de direction artistique

Fond clair, bleu nuit pour les données principales, un seul accent rouge pour ce qu'il faut remarquer. Une motorisation ou une marque suivie garde la même couleur partout. Aucun élément décoratif.

Le thème et les raisons de chaque choix sont dans [docs/10_DESIGN_POWERBI.md](../docs/10_DESIGN_POWERBI.md).

## 11. Captures réellement obtenues

Toutes viennent du fichier PBIX ouvert dans Power BI Desktop. Elles ont été recadrées, sans autre retouche.

| Fichier | Contenu |
|---|---|
| [00_power_bi_desktop.png](../powerbi/exports/captures/00_power_bi_desktop.png) | Fenêtre complète de Power BI Desktop |
| [01_vue_ensemble.png](../powerbi/exports/captures/01_vue_ensemble.png) | Page 1 |
| [02_modeles_constructeurs.png](../powerbi/exports/captures/02_modeles_constructeurs.png) | Page 2 |
| [03_evolution_historique.png](../powerbi/exports/captures/03_evolution_historique.png) | Page 3 |
| [04_motorisations_territoires.png](../powerbi/exports/captures/04_motorisations_territoires.png) | Page 4 |
| [05_methode_limites.png](../powerbi/exports/captures/05_methode_limites.png) | Méthode |
| [06_infobulle.png](../powerbi/exports/captures/06_infobulle.png) | Infobulle d'un modèle |

## 12. Résultats analytiques identifiés

- Le marché compte 1 664 674 immatriculations en 2025, soit 26,3 % de moins qu'en 2019.
- De janvier à novembre 2026, il progresse de 4,9 % à période égale.
- La Renault Clio est première treize années sur quinze, avec 6,89 % du total en 2025.
- Dacia passe de 4,1 à 8,6 % du total entre 2011 et 2025, Citroën de 14,6 à 7,2 %.
- Le diesel passe de 72,0 à 5,8 %, les hybrides atteignent 50,1 % et l'électrique 19,9 %.
- La hausse de l'électrique en 2025 vient des personnes morales. Sa part recule chez les particuliers.

Quatorze résultats sont détaillés, avec leur source et leur limite, dans [docs/08_PREMIERS_RESULTATS.md](../docs/08_PREMIERS_RESULTATS.md).

## 13. Difficultés rencontrées

| Difficulté | Réponse |
|---|---|
| Power BI n'accepte pas de chemin relatif vers les exports | Paramètre `DossierExports`, à régler une fois par poste |
| Aucun fond des départements français n'était disponible dans le rapport | Fond IGN simplifié, ajouté au projet |
| Une année choisie réduirait les courbes historiques à un point | Interactions de filtre désactivées pour ces visuels |
| Le bouton Réinitialiser remplaçait les bornes propres au filtre de période | Bornes ajoutées dans le signet |
| Classer les 1 037 modèles sur toutes les années est le calcul le plus lourd | Mesure de rang revue, 0,7 seconde au plus |

## 14. Limites méthodologiques

- Une immatriculation n'est pas toujours une vente, ni l'achat d'un particulier.
- L'AEE et le SDES n'ont pas le même périmètre. Leurs volumes ne s'additionnent pas.
- Les volumes par modèle se comparent de 2020 à 2025. Avant, le rapport montre des rangs et des parts.
- Les données par modèle de 2025 sont provisoires. L'année 2026 s'arrête en novembre.
- Les générations d'un modèle sont confondues.
- Land Rover et Jaguar en 2025 semblent incomplets et ne sont pas commentés.
- Aucune source ouverte ne croise modèle et département.

## 15. Livrables disponibles

| Livrable | Emplacement |
|---|---|
| Rapport PBIX | `powerbi/Analyse_voitures_France.pbix` |
| Projet PBIP | `powerbi/projet/` |
| Thème, fond de carte, mesures | `powerbi/theme`, `powerbi/carte`, `powerbi/dax` |
| Contrôles | `powerbi/validation/` et `tests/unit/test_powerbi.py` |
| Captures | `powerbi/exports/captures/` |
| Documentation | `docs/04` et `docs/07` à `docs/10` |

Le dossier `exports/apercus` prévu au départ n'a pas été créé : il aurait répété les captures.

## 16. État de publication GitHub

| Élément | État |
|---|---|
| Branche | `main`, suivie par `origin/main` |
| Auteur et committer | Propriétaire du dépôt, avec son adresse GitHub |
| Trailers | Aucun |
| Données publiées | Tables agrégées issues de sources réutilisables, avec leur mention |
| Fichiers exclus | Cache et réglages locaux de Power BI Desktop |
| Fichier le plus lourd | PBIX, 1,0 Mo |

Le chemin du dossier d'exports enregistré dans le projet est celui du poste de l'auteur. Il est à remplacer après un clonage, comme l'explique le [guide](../docs/09_GUIDE_POWERBI.md).

## 17. Recommandations pour le futur site GitHub Pages

1. Partir des quatorze résultats de `docs/08` et en retenir cinq ou six pour la page d'accueil.
2. Reconstruire les graphiques à partir des fichiers CSV et Parquet. Un fichier PBIX ne s'affiche pas dans une page web, et une publication depuis le service Power BI demande un compte adapté.
3. Reprendre la palette du thème pour garder la même lecture des motorisations et des marques.
4. Placer la source et la réserve sous chaque graphique, comme dans le rapport.
5. Proposer le PBIX en téléchargement et montrer les captures.

## Bilan de la phase

| État | Éléments |
|---|---|
| Terminé | Modèle, mesures, quatre pages, page de méthode, PBIP, PBIX, captures, contrôles, documentation |
| Non testé | Service Power BI, téléphone, lecteur d'écran, export PDF, changement de `DossierExports` sur un autre poste |
| Reste à faire | Remplacer 2025 par la version définitive de l'AEE quand elle paraîtra, relire les textes fixes à chaque nouvelle année, préparer le site |
