# Analyse des voitures les plus vendues en France

## Présentation

Quels modèles et quels constructeurs dominent le marché français des voitures neuves, et comment les préférences des automobilistes ont-elles évolué ?

Ce projet rassemble les données publiques d'immatriculation de 2010 à 2026, les contrôle et les présente dans un rapport Power BI. Il porte sur les voitures particulières neuves. L'indicateur est la première immatriculation, qui diffère un peu de la vente : une voiture de démonstration est immatriculée sans avoir été vendue à un client.

**L'étude se lit en ligne : [dakarioo.github.io/Analyse_des_voitures_les_plus_vendues_en_France](https://dakarioo.github.io/Analyse_des_voitures_les_plus_vendues_en_France/)**

[![Page d'accueil du site de l'étude](reports/captures_site/identite/01_introduction.png)](https://dakarioo.github.io/Analyse_des_voitures_les_plus_vendues_en_France/)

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
    G --> E[Exports<br>CSV et Parquet]
    E --> P[Rapport Power BI<br>quatre pages]
    E --> W[Site de l'étude<br>GitHub Pages]
```

- **Bronze** conserve les fichiers d'origine. Une nouvelle version n'écrase jamais la précédente.
- **Silver** normalise les libellés et garde l'original avec la règle appliquée.
- **Gold** n'est construite que si tous les contrôles critiques réussissent.

Le fonctionnement complet est décrit dans l'[architecture](docs/02_ARCHITECTURE_ETL.md).

| Dossier | Contenu |
|---|---|
| [src](src) | Pipeline : ingestion, extraction, transformation, validation, modélisation, export |
| [config](config) | Sources, règles de normalisation, seuils |
| [data](data) | Manifeste des fichiers d'origine et exports Gold |
| [powerbi](powerbi) | Rapport PBIX, projet PBIP, mesures, thème, contrôles |
| [site](site) | Site de l'étude, en React et TypeScript |
| [scripts](scripts) | Préparation des données du site |
| [tests](tests) | Tests du pipeline, du projet Power BI et des données du site |
| [docs](docs), [reports](reports) | Documentation et rapports de chaque phase |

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

## Business Intelligence — Power BI

Le rapport répond à la question du projet en quatre pages. Il s'ouvre avec Power BI Desktop, gratuit, sous Windows :

- [Analyse_voitures_France.pbix](powerbi/Analyse_voitures_France.pbix) contient les données et s'ouvre directement ;
- [powerbi/projet](powerbi/projet) contient le projet PBIP, lisible et versionné dans Git.

### Pages

| Page | Ce qu'elle permet de voir |
|---|---|
| Vue d'ensemble | Volume annuel, motorisations, premières marques, 2026 comparée à 2025 mois par mois |
| Modèles et constructeurs | Classements, progression des rangs, comparaison de deux modèles |
| Évolution historique | Années de rupture, parts des marques, rangs des modèles depuis 2011 |
| Motorisations et territoires | Part de l'électrique par département, par région et par type d'acheteur |

Une page de méthode, accessible par un bouton, rappelle les sources et leurs limites.

![Vue d'ensemble du rapport Power BI](powerbi/exports/captures/01_vue_ensemble.png)

| Modèles et constructeurs | Évolution historique |
|---|---|
| ![Page Modèles et constructeurs](powerbi/exports/captures/02_modeles_constructeurs.png) | ![Page Évolution historique](powerbi/exports/captures/03_evolution_historique.png) |

| Motorisations et territoires | Méthode et limites |
|---|---|
| ![Page Motorisations et territoires](powerbi/exports/captures/04_motorisations_territoires.png) | ![Page Méthode et limites](powerbi/exports/captures/05_methode_limites.png) |

Ces images sont des captures du rapport ouvert dans Power BI Desktop.

### Modèle et mesures

Le modèle est un schéma en étoile : trois tables de faits, sept dimensions et douze relations à sens unique. Il contient [91 mesures DAX](docs/07_MESURES_DAX.md) : volumes, parts, rangs, évolutions, concentration, comparaison à période égale.

Un script compare les mesures du rapport ouvert à un calcul SQL indépendant sur les tables Gold : 52 995 valeurs vérifiées, aucun écart. Le détail est dans les [contrôles](powerbi/validation/controles_mesures.csv).

### Principaux résultats

- **Marché.** 1 664 674 voitures neuves en 2025, soit 26,3 % de moins qu'en 2019. De janvier à novembre 2026, la hausse est de 4,9 % à période égale.
- **Modèles.** La Renault Clio est première treize années sur quinze. La Renault 5 E-Tech atteint la septième place en 2025.
- **Marques.** Entre 2011 et 2025, Dacia passe de 4,1 à 8,6 % du total, et Citroën de 14,5 à 7,2 %.
- **Motorisations.** Une voiture neuve sur deux est hybride en 2025. L'électrique atteint 19,9 % et le diesel 5,8 %.
- **Acheteurs.** 53,0 % des voitures neuves de 2025 sont immatriculées par des personnes morales. Un classement de modèles ne reflète donc pas les seuls choix des particuliers.

Les marques et les modèles viennent de l'AEE, avec des données 2025 provisoires. Le reste vient du SDES. Les quatorze résultats, avec leurs limites, sont dans [docs/08_PREMIERS_RESULTATS.md](docs/08_PREMIERS_RESULTATS.md).

Pour aller plus loin : [guide d'ouverture](docs/09_GUIDE_POWERBI.md), [modèle de données](docs/04_MODELE_POWERBI.md), [conception visuelle](docs/10_DESIGN_POWERBI.md).

## Site de l'étude

Le [site](https://dakarioo.github.io/Analyse_des_voitures_les_plus_vendues_en_France/) présente les résultats, le pipeline, le rapport Power BI et la méthode en cinq sections. Ses graphiques se lisent à la souris, au doigt et au clavier.

Il est statique, sans serveur ni appel extérieur. Aucun chiffre n'est saisi dans le code : [build_site_data.py](scripts/build_site_data.py) les calcule à partir des exports Gold et s'arrête si une valeur diffère des tables d'indicateurs.

| Classement des modèles | Part de l'électrique par département |
|---|---|
| ![Classement annuel des modèles sur le site](reports/captures_site/identite/02_classement.png) | ![Carte des départements sur le site](reports/captures_site/identite/03_carte.png) |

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

## Limites

- Une immatriculation n'est pas une vente, et 53,0 % de celles de 2025 sont au nom de personnes morales.
- Les volumes de l'AEE et du SDES ne s'additionnent pas : leurs périmètres diffèrent.
- Les générations d'un modèle sont confondues dans la source.
- L'année 2026 s'arrête en novembre. Elle n'est comparée qu'aux mêmes mois de 2025.
- Aucun classement de modèles n'existe par département ou par région.

## Reproductibilité

```powershell
python -m src.cli run-all
python -m pytest
```

La première exécution télécharge 1,9 Go et dure moins de dix minutes. Les suivantes prennent environ 15 secondes et redonnent des fichiers identiques si les sources n'ont pas changé.

Pour le site, il faut aussi [Node.js](https://nodejs.org/) 22.12 ou plus récent et Google Chrome, qui sert aux tests :

```powershell
python scripts/build_site_data.py
Set-Location site
npm ci
npm run build
npm test
npm run preview
```

Les données brutes ne sont pas dans le dépôt. Le [manifeste](data/bronze/manifeste.jsonl) donne l'adresse, la version et l'empreinte de chaque fichier utilisé. Les commandes sont détaillées dans le [guide d'exécution](docs/05_GUIDE_EXECUTION.md).

## État du projet

| Phase | État |
|---|---|
| 01. Audit des sources | Terminée, voir le [rapport](reports/PHASE_01_AUDIT_REPORT.md) |
| 02. ETL et préparation Power BI | Terminée, voir le [rapport](reports/PHASE_02_ETL_REPORT.md) |
| 03. Rapport Power BI | Terminée, voir le [rapport](reports/PHASE_03_POWERBI_REPORT.md) |
| 04. Site GitHub Pages | Terminée, voir le [rapport](reports/PHASE_04_GITHUB_PAGES_REPORT.md) |
| 04B. Identité visuelle | Voir la [charte](docs/11_IDENTITE_SITE.md) et le [bilan illustré](reports/PHASE_04B_IDENTITE_SITE_REPORT.md) |

## Auteur

Antonin CAVORY--DUPUIS, [profil GitHub](https://github.com/Dakarioo).

Sources à citer pour toute réutilisation : « SDES, Rsvero » et « Agence européenne pour l'environnement (AEE) ». Le fond de carte vient des contours Admin Express de l'IGN, sous Licence Ouverte.
