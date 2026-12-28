# Architecture du pipeline

## Vue d'ensemble

```mermaid
flowchart LR
    A[Sources publiques] -->|download| B[Bronze<br>fichiers d'origine]
    B -->|extract| C[Extraits<br>cache par empreinte]
    C -->|transform| D[Silver<br>lignes normalisées]
    C -->|rejets| Q[Quarantaine]
    D -->|validate| V{Contrôles<br>critiques}
    V -->|réussis| E[Gold<br>DuckDB]
    V -->|échec| X[Arrêt]
    E -->|export-powerbi| F[CSV et Parquet<br>pour Power BI]
```

Chaque étape est une commande. Chacune lit la sortie de la précédente sur disque et peut donc être relancée seule.

## Couches

### Bronze

Les fichiers sont conservés tels que publiés, dans `data/bronze/<source>/<empreinte>/<fichier>`. L'empreinte est le début du SHA-256 : une nouvelle version arrive dans un autre dossier et n'écrase jamais l'ancienne.

`data/bronze/manifeste.jsonl` reçoit une ligne par version téléchargée : adresse, période, version annoncée par la source, dates de publication et de récupération, taille, empreinte et licence. Ce fichier est publié dans le dépôt, les données brutes ne le sont pas.

### Extraits

La lecture des archives de l'AEE est la seule étape longue : 193 millions de lignes, dont 33,5 Go décompressés pour la seule archive 2010-2019. Chaque archive est lue en flux, sans être décompressée sur le disque, et son extrait est mis en cache. Le nom du cache contient l'empreinte du fichier, la période et la version de l'extracteur : si l'un des trois change, l'extrait est recalculé.

### Silver

Les lignes reçoivent leur marque, leur modèle et leur motorisation. Les libellés d'origine et l'identifiant de la règle appliquée restent à côté de la valeur normalisée. Une ligne invalide part en quarantaine avec son motif.

### Gold

Un schéma en étoile dans DuckDB, avec clés primaires et étrangères contrôlées par la base. La base est construite à côté de la précédente et ne la remplace qu'après les contrôles.

## Modules

| Module | Rôle |
|---|---|
| `src/cli.py` | Commandes, options et codes de retour |
| `src/pipeline.py` | Enchaînement des étapes |
| `src/ingestion/http.py` | Téléchargements : nouvelles tentatives, reprise, vérification de taille |
| `src/ingestion/connectors.py` | Trois connecteurs : fichier HTTP, API DiDo, page de publication du SDES |
| `src/ingestion/manifest.py` | Journal de provenance |
| `src/extraction/aee.py` | Lecture en flux des archives de l'AEE |
| `src/extraction/sdes.py` | Fichier communal et série mensuelle |
| `src/extraction/insee_pdf.py` | Tableau des constructeurs dans les PDF |
| `src/extraction/runner.py` | Parallélisme et cache |
| `src/transformation/numbers.py` | Nombres écrits à la française |
| `src/transformation/periods.py` | Mois, cumuls et années |
| `src/transformation/labels.py` | Normalisation des marques, modèles et énergies |
| `src/transformation/silver.py` | Tables Silver et quarantaine |
| `src/validation/checks.py` | Contrôles |
| `src/validation/report.py` | Rapport de qualité |
| `src/modeling/schema.py` | Schéma déclaré des tables Gold |
| `src/modeling/metrics.py` | Indicateurs |
| `src/modeling/gold.py` | Construction des tables Gold |
| `src/export/powerbi.py` | Exports et relecture |

## Configuration

| Fichier | Contenu |
|---|---|
| `config/sources.yaml` | Adresses, licences, périodes et statut de chaque source |
| `config/pipeline.yaml` | Années, réseau, parallélisme et seuils des contrôles |
| `config/marques.csv` | Marque déclarée vers marque commerciale |
| `config/model_mapping.csv` | Règles de rattachement des modèles |
| `config/energies.csv` | Énergie déclarée vers motorisation |
| `config/motorisations.csv` | Catégories de motorisation |
| `config/departements.csv` | Départements et régions, d'après geo.api.gouv.fr |

## Normalisation des modèles

Un modèle désigne une **gamme commerciale** : la Clio, toutes générations confondues, parce que la source ne les distingue pas. Quatre principes guident les règles :

1. L'énergie, la carrosserie et les versions sportives se rattachent à la gamme : `CLIO E-TECH HYBRID` devient Clio, `A3 SPORTBACK` devient A3.
2. Un véhicule vendu sous une désignation propre reste séparé : la Mégane E-Tech Electric n'est pas une Mégane, la Golf Sportsvan n'est pas une Golf.
3. Un simple changement de nom est suivi : `DS 7 CROSSBACK` et `DS7` forment un seul modèle.
4. Sans règle, deux libellés différents restent deux modèles. Aucune fusion ne repose sur une ressemblance.

Quand un même libellé désigne deux véhicules, la règle dépend de l'année. `DS 3` désigne la citadine jusqu'en 2019, puis le DS 3 Crossback rebaptisé.

Les 404 règles couvrent 96,5 % du volume. Les 3,5 % restants gardent leur libellé, seulement remis en forme. La table `ref_correspondance_modeles` permet de tout vérifier.

Trois limites viennent de la source :

- Mini déclare surtout `MINI`, `ONE` ou `COOPER`, sans préciser la gamme. Ces volumes sont hors classement.
- BMW déclare `SERIE X` pour ses SUV au début de la période. Même traitement.
- Le libellé `SX4` de Suzuki couvre la SX4 et le S-Cross, qui restent donc ensemble.

## Périodes et cumuls

Le module `periods.py` distingue le mois, le cumul depuis janvier, l'année entière et toute autre période. L'addition refuse deux périodes qui se chevauchent, un mois manquant ou deux périmètres différents. Un mois peut être déduit de deux cumuls consécutifs. Si le résultat est négatif, la série a été révisée et le calcul est refusé.

La source mensuelle retenue publie déjà des mois. Le pipeline ne déduit donc aucun mois : il calcule seulement les cumuls.

## Choix techniques

| Choix | Raison |
|---|---|
| PyArrow pour l'AEE | Lit un CSV en flux depuis un ZIP |
| DuckDB pour Gold | Contraintes de clés, SQL, un seul fichier, aucun serveur |
| pandas pour Silver | Volumes réduits après agrégation : moins de 25 000 lignes par table |
| Règles en CSV | Relecture et correction sans toucher au code |
| Pas d'orchestrateur | Six étapes successives, une exécution à la demande |

## Reprise sur erreur

- Une requête en échec temporaire est relancée jusqu'à quatre fois, avec une attente croissante.
- Un téléchargement interrompu reprend où il s'est arrêté, sauf si la version a changé.
- Une source injoignable laisse place à la dernière version présente dans Bronze, avec un avertissement.
- Un PDF illisible est isolé sans arrêter le pipeline. Une source obligatoire illisible l'arrête.
