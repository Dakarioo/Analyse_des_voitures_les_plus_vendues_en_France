# Guide d'exécution

## Prérequis

- Windows 10 ou 11, avec PowerShell. Le code fonctionne aussi sous Linux.
- [uv](https://docs.astral.sh/uv/), qui installe Python 3.12 au besoin.
- Git.
- Environ 3 Go d'espace disque, dont 1,9 Go de fichiers sources.

## Installation

```powershell
git clone https://github.com/Dakarioo/Analyse_des_voitures_les_plus_vendues_en_France.git
Set-Location Analyse_des_voitures_les_plus_vendues_en_France
uv sync
.\.venv\Scripts\Activate.ps1
```

Si PowerShell refuse le script d'activation, préfixer les commandes par `uv run` : `uv run python -m src.cli --help`.

## Exécution complète

```powershell
python -m src.cli run-all
```

Durées relevées le 28 décembre 2026 sur un poste de travail :

| Situation | Durée |
|---|---|
| Téléchargement de tous les fichiers (1,9 Go) | Environ 5 minutes, selon la connexion |
| Première extraction | 2 min 20 s |
| Exécution suivante, sources inchangées | 15 s |

## Commandes

| Commande | Effet |
|---|---|
| `audit` | Interroge les sources et indique si une nouvelle version existe |
| `sources` | Liste les sources, leur licence et leur usage |
| `download` | Télécharge les fichiers nouveaux ou modifiés |
| `extract` | Lit les fichiers Bronze, avec un cache |
| `transform` | Construit Silver et la quarantaine |
| `validate` | Contrôle Silver et écrit `reports/RAPPORT_QUALITE.md` |
| `build` | Construit Gold si aucun contrôle critique n'échoue |
| `export-powerbi` | Écrit les CSV, les Parquet et `schema.json` |
| `run-all` | Enchaîne les six étapes |

`python -m src.cli <commande> --help` détaille les options.

| Option | Commandes | Effet |
|---|---|---|
| `--sources ID ...` | `audit`, `sources`, `download`, `extract` | Se limite à certaines sources |
| `--annees 2020-2025` | `extract` et suivantes, `run-all` | Remplace la période de la configuration |
| `--forcer` | `download`, `extract` | Ignore les fichiers déjà connus |
| `--hors-ligne` | `run-all` | Part des fichiers déjà présents |
| `-v` | Toutes | Affiche le journal détaillé |

Avec `--annees`, les étapes suivantes doivent recevoir la même période. Les exports sont alors remplacés par une version réduite : relancer `run-all --hors-ligne` pour revenir à la période complète.

Codes de retour : 0 en cas de succès, 1 pour une erreur expliquée à l'écran, 2 pour une commande mal écrite.

## Configuration

- **Période** : `annees` dans `config/pipeline.yaml`.
- **Désactiver une source** : `actif: false` dans `config/sources.yaml`. Une source obligatoire désactivée empêche la construction de Silver.
- **Emplacement des données** : variable d'environnement `IMMAT_DATA_DIR`.

```powershell
$env:IMMAT_DATA_DIR = "D:\immatriculations"
```

Le fichier `.env.example` rappelle cette variable. Le programme ne lit pas de fichier `.env`.

## Mettre à jour les données

**Chaque mois.** Remplacer l'adresse `page` de la ressource `mensuel_national` par celle de la nouvelle publication du SDES, actualiser `periode`, puis lancer `run-all`.

**Chaque année.**

1. Lancer `audit` pour repérer les nouvelles versions.
2. Ajouter l'archive de l'AEE dans `config/sources.yaml`, avec le statut `P` (provisoire) ou `F` (définitif).
3. Augmenter `annees.fin` quand le SDES a publié l'année entière.
4. Lancer `run-all`, puis lire les alertes du rapport de qualité.

**Nouveau modèle.** Il apparaît seul, avec son libellé remis en forme. Ajouter une ligne dans `config/model_mapping.csv` s'il doit rejoindre une gamme existante, puis relancer `transform` et les étapes suivantes. La première règle qui correspond l'emporte, dans l'ordre du fichier.

## Mettre à jour le site

Le site lit des fichiers calculés à partir des exports Gold. Après un nouveau `run-all` :

```powershell
python scripts/build_site_data.py
python -m pytest tests/unit/test_site_data.py
Set-Location site
npm ci
npm run build
npm run partage
npm test
```

1. Le script recalcule les fichiers JSON et s'arrête si une valeur diffère des tables d'indicateurs.
2. Les tests signalent les phrases du site qui ne seraient plus vraies avec les nouvelles données. Elles sont à corriger dans `site/src/sections`.
3. `npm run partage` reprend la couverture compilée dans `dist` et enregistre la carte de partage dans `public` et `dist`.
4. Un push sur `main` publie le site, puis contrôle la version en ligne. `npm run vues` photographie ensuite le site public pour le README.

## Tests

```powershell
python -m pytest
python -m pytest -m reseau
ruff check .
ruff format --check .
```

La première commande n'utilise pas le réseau. La deuxième interroge les sources réelles.

## Problèmes fréquents

| Message | Cause et solution |
|---|---|
| `absent de Bronze : lancer « download »` | Fichier jamais téléchargé |
| `Source indisponible, version locale conservée` | Le service ne répond pas : le pipeline continue avec la version précédente |
| `HTTP 404` sur une ressource de l'AEE | Une version a été remplacée : chercher la nouvelle adresse sur la page de présentation |
| `Aucun lien « ... » dans la page de publication` | L'adresse mensuelle du SDES est à actualiser |
| `contrôle(s) critique(s) en échec` | Lire `reports/RAPPORT_QUALITE.md` ; la base Gold précédente reste en place |
