# Analyse des voitures les plus vendues en France

## Présentation

Quels modèles et quels constructeurs dominent le marché français des voitures neuves, et comment les préférences des automobilistes ont-elles évolué ?

Ce projet rassemble les données publiques d'immatriculation de 2010 à 2026, les contrôle et les prépare pour un rapport Power BI. Il porte sur les voitures particulières neuves. L'indicateur est la première immatriculation, qui diffère un peu de la vente : une voiture de démonstration est immatriculée sans avoir été vendue à un client.

L'étape actuelle couvre l'audit des sources et le pipeline de données. Le rapport Power BI viendra ensuite.

## Objectifs

- Mesurer les volumes, les parts de marché et les rangs par modèle et par marque.
- Suivre le passage du diesel à l'essence, à l'hybride et à l'électrique.
- Comparer les départements et les régions.
- Signaler ce que les données ne permettent pas d'affirmer.

## Sources de données

| Source | Contenu retenu | Période | Licence |
|---|---|---|---|
| [Agence européenne pour l'environnement](https://www.eea.europa.eu/en/datahub/datahubitem-view/fa8b1229-3db6-495d-b18e-9c9b3267c02b) | Volumes par modèle et motorisation | 2010-2025, 2025 provisoire | Réutilisation libre avec mention de l'AEE |
| [SDES, fichier communal](https://www.data.gouv.fr/datasets/immatriculations-de-vehicules-routiers) | Volumes par département et motorisation | 2010-2025 | Licence Ouverte 2.0 |
| [SDES, série mensuelle](https://www.statistiques.developpement-durable.gouv.fr/immatriculation-des-vehicules-routiers) | Marché national par mois | Janvier 2010 à novembre 2026 | Licence Ouverte 2.0 |
| [Insee, tableaux de l'économie française](https://www.insee.fr/fr/information/2008466) | Contrôle des volumes par constructeur | 2010-2013 | Licence Ouverte 2.0 |

Les classements de la PFA, du CCFA et de la FIEV ne sont pas utilisés : leurs conditions interdisent la réutilisation sans accord. Aucune source ouverte ne croise modèle et région, et le projet n'estime pas ce croisement.

Le détail est dans l'[audit des sources](docs/01_AUDIT_SOURCES.md).

## Architecture

```mermaid
flowchart LR
    S1[AEE<br>modèles] --> B
    S2[SDES<br>départements et mois] --> B
    S3[Insee<br>contrôle] --> B
    B[Bronze<br>fichiers d'origine, empreintes] --> S[Silver<br>typage, normalisation]
    S --> Q[Quarantaine]
    S --> G[Gold<br>schéma en étoile DuckDB]
    G --> P[Power BI<br>CSV et Parquet]
```

- **Bronze** conserve les fichiers d'origine. Une nouvelle version n'écrase jamais la précédente.
- **Silver** normalise les libellés et garde l'original avec la règle appliquée.
- **Gold** n'est construite que si tous les contrôles critiques réussissent.

Le fonctionnement complet est décrit dans l'[architecture](docs/02_ARCHITECTURE_ETL.md).

## Données

Le pipeline lit 194 millions de lignes et en tire 15 tables, publiées dans [data/exports/powerbi](data/exports/powerbi).

| Table | Grain | Lignes |
|---|---|---|
| `fait_immatriculations_modeles` | Année, modèle, motorisation | 11 347 |
| `fait_immatriculations_geographiques` | Année, département, motorisation, type d'acheteur | 23 518 |
| `fait_marche_mensuel` | Mois | 203 |
| `dim_modele` | Modèle | 1 037 |
| `dim_marque` | Marque | 112 |
| `dim_geographie` | Département | 102 |

S'y ajoutent quatre dimensions, trois tables d'indicateurs et deux tables de référence. Toutes les colonnes sont décrites dans le [dictionnaire](docs/06_DICTIONNAIRE_DONNEES.md).

Quelques repères issus des tables Gold :

| Indicateur | 2011 | 2020 | 2025 |
|---|---|---|---|
| Voitures neuves immatriculées (SDES) | 2 227 506 | 1 693 530 | 1 664 674 |
| Part du diesel (SDES) | 72,0 % | 31,7 % | 5,8 % |
| Part de l'électrique et de l'hydrogène (SDES) | 0,1 % | 6,7 % | 19,9 % |
| Premier modèle (AEE) | Renault Clio | Renault Clio | Renault Clio |

Dans ces données, la Peugeot 208 occupe la première place en 2021 et en 2022.

## Installation

Il faut Git et [uv](https://docs.astral.sh/uv/).

```powershell
git clone https://github.com/Dakarioo/Analyse_des_voitures_les_plus_vendues_en_France.git
Set-Location Analyse_des_voitures_les_plus_vendues_en_France
uv sync
.\.venv\Scripts\Activate.ps1
python -m src.cli --help
```

## Qualité

L'exécution du 28 décembre 2026 a donné 24 contrôles réussis sur 28, sans échec critique. Une ligne a été rejetée. Le résultat complet est dans le [rapport de qualité](reports/RAPPORT_QUALITE.md).

Les quatre alertes sont à connaître avant toute analyse :

- **Périmètre.** Le total de l'AEE dépasse celui du SDES de 3,7 à 4,1 % depuis 2020, et cet écart varie avant. Les volumes par modèle se comparent sans réserve de 2020 à 2025.
- **2016.** L'écart entre les deux sources atteint 5,2 %.
- **2025.** Les données par modèle sont provisoires.
- **Marques.** Quatre marques chutent de plus de 80 % en un an. Pour Land Rover en 2025, la déclaration semble incomplète.

La [documentation de la qualité](docs/03_QUALITE_DONNEES.md) explique chaque contrôle.

## Reproductibilité

```powershell
python -m src.cli run-all
python -m pytest
```

La première exécution télécharge 1,9 Go et dure moins de dix minutes. Les suivantes prennent environ 15 secondes et redonnent des fichiers identiques si les sources n'ont pas changé.

Les données brutes ne sont pas dans le dépôt. Le [manifeste](data/bronze/manifeste.jsonl) donne l'adresse, la version et l'empreinte de chaque fichier utilisé. Les commandes sont détaillées dans le [guide d'exécution](docs/05_GUIDE_EXECUTION.md).

## État du projet

| Phase | État |
|---|---|
| 01. Audit des sources | Terminée, voir le [rapport](reports/PHASE_01_AUDIT_REPORT.md) |
| 02. ETL et préparation Power BI | Terminée, voir le [rapport](reports/PHASE_02_ETL_REPORT.md) |
| 03. Rapport Power BI | À faire, à partir du [modèle recommandé](docs/04_MODELE_POWERBI.md) |

## Auteur

Projet de [Dakarioo](https://github.com/Dakarioo).

Sources à citer pour toute réutilisation : « SDES, Rsvero » et « Agence européenne pour l'environnement (AEE) ».
