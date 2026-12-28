# Phase 02 : rapport d'ETL et de préparation Power BI

Exécution de référence : 28 décembre 2026.

## 1. Résumé exécutif

Le pipeline télécharge douze fichiers officiels, lit 194 millions de lignes et produit quinze tables prêtes pour Power BI. Il a été exécuté sur les données réelles et complètes, de 2010 à 2026.

- 28 contrôles de qualité exécutés : 24 réussis, 4 alertes, aucun échec critique.
- 152 tests automatisés réussis, plus un test d'accès aux sources réelles.
- Deux exécutions successives donnent des exports identiques, à l'octet près.

Aucun fichier PBIX, site ou tableau de bord n'a été créé, conformément au périmètre de la phase.

## 2. Architecture implémentée

```mermaid
flowchart LR
    A[Sources] --> B[Bronze]
    B --> C[Extraits en cache]
    C --> D[Silver]
    C --> Q[Quarantaine]
    D --> V{Contrôles}
    V --> E[Gold]
    E --> F[Exports Power BI]
```

Le détail est dans [docs/02_ARCHITECTURE_ETL.md](../docs/02_ARCHITECTURE_ETL.md).

## 3. Modules développés

| Domaine | Modules | Rôle |
|---|---|---|
| Collecte | `ingestion/http`, `connectors`, `manifest` | Trois connecteurs, reprise, empreintes, provenance |
| Extraction | `extraction/aee`, `sdes`, `insee_pdf`, `runner` | Lecture en flux, tableaux PDF, cache |
| Transformation | `transformation/numbers`, `periods`, `labels`, `silver` | Typage, périodes, normalisation, quarantaine |
| Validation | `validation/checks`, `report` | 28 contrôles et leur rapport |
| Modélisation | `modeling/schema`, `metrics`, `gold` | Schéma en étoile et indicateurs |
| Export | `export/powerbi` | CSV, Parquet, schéma et relecture |
| Commandes | `cli`, `pipeline` | Neuf commandes |

## 4. Sources intégrées

| Source | Connecteur | Fichiers | Usage |
|---|---|---|---|
| AEE | Fichier HTTP | 7 ZIP | Volumes par modèle et motorisation |
| SDES, communal | API DiDo | 1 CSV | Volumes par département et motorisation |
| SDES, mensuel | Page de publication | 1 CSV | Série mensuelle |
| Insee | Fichier HTTP | 3 PDF | Contrôle externe |

## 5. Années réellement importées

| Table | Années |
|---|---|
| Modèles | 2010 à 2025, 2025 provisoire |
| Départements | 2010 à 2025 |
| Mois | Janvier 2010 à novembre 2026 |

## 6. Volumes réels

| Étape | Quantité |
|---|---|
| Fichiers bruts | 12 fichiers, 1,9 Go |
| Lignes lues | 194 069 003 |
| Lignes retenues, France et voitures particulières | 17 995 621 |
| Lignes rejetées | 1 |
| Tables Silver | 5, dont la plus grande compte 23 518 lignes |
| Tables Gold | 15, soit 53 118 lignes |
| Voitures décrites par modèle, 2010-2025 | 31 702 400 |
| Voitures décrites par département, 2010-2025 | 30 938 393 |

## 7. Transformations

- Sélection d'un seul statut de publication par année, pour éviter le double comptage entre provisoire et définitif.
- Agrégation des lignes de l'AEE par libellé d'origine, énergie et année.
- Normalisation de 142 marques déclarées en 112 marques, et de 2 874 combinaisons de libellés et de règles en 1 037 modèles.
- 404 règles de modèle, qui couvrent 96,5 % du volume. Les autres libellés sont conservés, seulement remis en forme.
- Neuf motorisations, dont deux réservées aux années où l'AEE ne distingue pas les hybrides.
- Conversion de la série mensuelle de milliers en unités, puis calcul des cumuls depuis janvier.

Aucune donnée n'est estimée. Aucune répartition régionale par modèle n'est calculée.

## 8. Modèle de données Gold

Sept dimensions, trois faits, trois tables d'indicateurs et deux références. Les 18 clés étrangères sont contrôlées par DuckDB.

| Fait | Grain | Lignes |
|---|---|---|
| `fait_immatriculations_modeles` | Année, modèle, motorisation | 11 347 |
| `fait_immatriculations_geographiques` | Année, département, motorisation, type d'acheteur | 23 518 |
| `fait_marche_mensuel` | Mois | 203 |

Deux tables envisageables n'ont pas été créées, car elles seraient redondantes et risqueraient un double comptage : un fait national annuel et un fait national par motorisation. Les deux s'obtiennent en additionnant le fait géographique.

## 9. Exports Power BI

31 fichiers dans `data/exports/powerbi/` : 15 CSV, 15 Parquet et `schema.json`. L'ensemble pèse 2,6 Mo. Après écriture, chaque fichier est relu et comparé au schéma déclaré.

## 10. Résultats des tests

| Suite | Résultat |
|---|---|
| Tests unitaires | 124 réussis |
| Tests d'intégration | 28 réussis |
| Accès aux sources réelles, lancé à part | 1 réussi |
| Ruff, analyse et format | Aucune erreur |
| GitHub Actions, Ubuntu et Windows | Réussi |

| Attendu | Fichier de test |
|---|---|
| Marques, modèles | `unit/test_libelles.py` |
| Nombres français, périodes, cumuls incompatibles | `unit/test_nombres_periodes.py` |
| Tableaux PDF, schémas, doublons à la lecture | `unit/test_extraction.py` |
| Parts de marché, rangs, évolutions | `unit/test_indicateurs.py` |
| Sources indisponibles, reprises, versions | `unit/test_collecte.py` et `integration/test_cli.py` |
| Dimensions, clés, idempotence, exports, rejets, blocage de Gold | `integration/test_pipeline.py` |
| Exports publiés | `integration/test_donnees_publiees.py` |

Les tests emploient des sources synthétiques, créées par `tests/fabrique.py` et signalées comme telles. Elles n'entrent jamais dans les exports.

## 11. Résultats de qualité

| Vérification | Résultat |
|---|---|
| Doublons d'identifiant | 0 |
| Somme des mois et total annuel du SDES | Écart nul sur 16 années |
| Total AEE et total SDES | De -2,41 % à +5,19 % |
| Constructeurs face à l'Insee | Écart maximal de 3,46 % |
| Clés uniques et relations | Aucun défaut |
| Parts de marché | 100 % chaque année |

Les quatre alertes portent sur le périmètre de l'AEE, sur l'écart de 2016, sur l'année 2025 provisoire et sur quatre marques en forte baisse. Elles sont expliquées dans [docs/03_QUALITE_DONNEES.md](../docs/03_QUALITE_DONNEES.md).

## 12. Erreurs et limitations

- Les services officiels de l'AEE étaient en panne le jour de l'exécution. Les archives viennent du stockage des tables Discodata, dont l'adresse reste à confirmer sur une page officielle.
- Les déclarations de Land Rover en 2025 semblent incomplètes.
- Mini n'est pas détaillé par modèle : 317 611 voitures sont hors classement. Il en va de même pour 96 469 SUV de BMW.
- Les générations d'un même modèle ne sont pas séparées.
- L'adresse mensuelle du SDES est à changer à chaque publication.
- Les mesures DAX sont proposées mais n'ont pas été exécutées dans Power BI.

## 13. Commandes de reproduction

```powershell
git clone https://github.com/Dakarioo/Analyse_des_voitures_les_plus_vendues_en_France.git
Set-Location Analyse_des_voitures_les_plus_vendues_en_France
uv sync
.\.venv\Scripts\Activate.ps1
python -m src.cli run-all
python -m pytest
```

## 14. Publication sur GitHub

| Élément | État |
|---|---|
| Branche | `main`, suivie par `origin/main` |
| Auteur et committer | Propriétaire du dépôt, identité Git reprise de ses autres dépôts locaux |
| Trailers | Aucun |
| Données brutes | Non publiées, seulement leur manifeste |
| Secrets | Aucun |
| Intégration continue | Lecture seule, aucun téléchargement externe, aucun commit automatique |

## 15. Recommandations pour le rapport Power BI

1. Importer les fichiers Parquet et créer les relations décrites dans [docs/04_MODELE_POWERBI.md](../docs/04_MODELE_POWERBI.md).
2. Créer d'abord les volumes, la part de marché, le rang et l'évolution, puis les comparer aux valeurs de contrôle.
3. Garder deux pages distinctes pour les modèles et pour les territoires.
4. Comparer les volumes par modèle de 2020 à 2025, et montrer des rangs ou des parts avant.
5. Comparer 2026 à 2025 sur onze mois : 1 558 310 voitures contre 1 485 470.
6. Afficher la source sous chaque visuel et prévoir une page de méthode.

## Bilan de la phase

| État | Éléments |
|---|---|
| Réalisé | Pipeline, neuf commandes, quinze tables, exports, documentation, intégration continue |
| Testé | Exécution complète sur données réelles, idempotence, 153 tests, relecture des exports |
| Échoué | Aucune étape du pipeline ; quatre contrôles d'alerte signalent des limites des sources |
| Reste à faire | Construire le rapport Power BI, exécuter les mesures DAX, remplacer 2025 par la version définitive, confirmer les adresses de l'AEE |
