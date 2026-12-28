# Modèle Power BI

Ce document décrit le modèle de données du rapport : tables, relations, colonnes ajoutées et réglages. Il a été préparé en phase 02, puis mis à jour après la construction du rapport en phase 03.

Les mesures sont décrites dans [07_MESURES_DAX.md](07_MESURES_DAX.md), et l'ouverture du fichier dans [09_GUIDE_POWERBI.md](09_GUIDE_POWERBI.md).

## Fichiers importés

Les exports sont dans `data/exports/powerbi/`, en CSV et en Parquet. Le rapport lit les fichiers **Parquet**, dont les types sont déjà fixés. Leur dossier est un paramètre Power Query, `DossierExports`.

```powerquery
let
    Source = Parquet.Document(File.Contents(DossierExports & "dim_modele.parquet"))
in
    Source
```

Avec les CSV, fixer l'encodage et la culture. Sans cela, un poste réglé en français lit mal les décimales, et `01` devient `1` :

```powerquery
let
    Dossier = "C:\chemin\vers\data\exports\powerbi\",
    Source = Csv.Document(
        File.Contents(Dossier & "dim_geographie.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    EnTetes = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Types = Table.TransformColumnTypes(
        EnTetes,
        {{"id_geographie", Int64.Type}, {"code_departement", type text},
         {"departement", type text}, {"code_region", type text},
         {"region", type text}, {"zone", type text}},
        "en-US"
    )
in
    Types
```

Le type à choisir pour chaque colonne figure dans `schema.json`.

## Tables

| Table | Rôle | Usage dans le rapport |
|---|---|---|
| `dim_annee`, `dim_date`, `dim_marque`, `dim_modele`, `dim_motorisation`, `dim_geographie`, `dim_source` | Dimensions | Filtres et axes |
| `fait_immatriculations_modeles` | Volumes par modèle et motorisation, AEE | Pages 1 à 3 |
| `fait_immatriculations_geographiques` | Volumes par département et motorisation, SDES | Pages 1, 3 et 4 |
| `fait_marche_mensuel` | Série mensuelle, SDES | Page 1 |
| `indicateurs_marche` | Une ligne par année : écart entre sources, concentration | Chargée, sans relation |
| `indicateurs_modeles`, `indicateurs_marques` | Valeurs calculées | Chargées, masquées, sans relation |
| `ref_correspondance_modeles` | Libellés d'origine et règles | Chargée, masquée |
| `ref_controles_qualite` | Résultats des contrôles | Page de méthode |

Le rapport ajoute quatre tables :

| Table | Rôle |
|---|---|
| `Mesures` | Contient toutes les mesures, aucune donnée |
| `comparateur_modele_a`, `comparateur_modele_b` | Listes des deux modèles à comparer. Sans relation, pour que les choix restent indépendants |
| `classe_carte` | Les cinq classes de la légende de la carte |

## Colonnes ajoutées dans Power Query

Ces colonnes servent à l'affichage. Elles ne modifient aucune valeur des tables Gold.

| Table | Colonnes | Rôle |
|---|---|---|
| `dim_annee` | `periode_comparee`, `ordre_periode` | Comparer 2011-2019 et 2020-2025 |
| `dim_date` | `mois_court`, `libelle_mois`, `annee_mois_num`, `annee_complete` | Mois abrégés et triés |
| `dim_motorisation` | `groupe_motorisation`, `famille_motorisation` et leurs ordres | Réunir les hybrides non rechargeables essence et diesel, puis les grandes familles |
| `ref_controles_qualite` | `resultat` | Afficher « Alerte » pour un contrôle d'alerte non satisfait |

## Relations

Les douze relations sont de un à plusieurs, avec un filtrage à sens unique, de la dimension vers le fait.

```mermaid
erDiagram
    dim_annee ||--o{ dim_date : annee
    dim_annee ||--o{ fait_immatriculations_modeles : annee
    dim_annee ||--o{ fait_immatriculations_geographiques : annee
    dim_date ||--o{ fait_marche_mensuel : date
    dim_marque ||--o{ fait_immatriculations_modeles : id_marque
    dim_modele ||--o{ fait_immatriculations_modeles : id_modele
    dim_motorisation ||--o{ fait_immatriculations_modeles : id_motorisation
    dim_motorisation ||--o{ fait_immatriculations_geographiques : id_motorisation
    dim_geographie ||--o{ fait_immatriculations_geographiques : id_geographie
    dim_source ||--o{ fait_immatriculations_modeles : id_source
    dim_source ||--o{ fait_immatriculations_geographiques : id_source
    dim_source ||--o{ fait_marche_mensuel : id_source
```

Réglages appliqués :

- `dim_marque` et `dim_modele` ne sont pas reliées. La marque filtre déjà le fait, une relation de plus créerait un chemin ambigu.
- `dim_date` est marquée comme table de dates, sur la colonne `date`. La date/heure automatique est désactivée.
- `nom_mois` et `mois_court` sont triés par `mois`, `motorisation` par `ordre`.
- Les clés `id_*` et la colonne `cumul_annuel`, qui ne s'additionne pas, sont masquées. Les sommes implicites sont désactivées.

## Croisements possibles

| Analyse | Table | Possible |
|---|---|---|
| Modèle par année et motorisation | `fait_immatriculations_modeles` | Oui |
| Département par année et motorisation | `fait_immatriculations_geographiques` | Oui |
| Marché par mois | `fait_marche_mensuel` | Oui, sans autre détail |
| Modèle par département | Aucune | Non, aucune source ne le publie |
| Modèle par mois | Aucune | Non à ce stade |

Dans un visuel qui mêle modèle et région, les volumes du SDES ne réagiraient pas au filtre de modèle. Aucune page du rapport ne place ces deux filtres ensemble, et un test le vérifie.

## Valeurs de contrôle

Ces valeurs viennent des tables Gold. Les mesures du rapport les retrouvent toutes.

| Mesure | Filtre | Valeur attendue |
|---|---|---|
| Immatriculations marché | 2025 | 1 664 674 |
| Immatriculations modèles | 2025 | 1 731 737 |
| Immatriculations modèles | 2025, Renault Clio | 119 322 |
| Part de marché | 2025, Renault Clio | 6,89 % |
| Part de marché | 2025, marque Renault | 17,94 % |
| Variation modèles % | 2025, Renault Clio | +11,5 % |
| Variation comparable % | 2020, tout modèle | Vide |
| Rang modèle | 2025, Dacia Sandero | 3 |
| Variation du rang | 2025, Peugeot 3008 | +3 |
| Part du Top 10 | 2025 | 34,15 % |
| Indice de concentration des marques | 2025 | 809 |
| Part de la motorisation | 2025, électrique et hydrogène | 19,9 % |
| Cumul depuis janvier | 2026 | 1 558 310 |
| Cumul N-1 à période comparable | 2026 | 1 485 470 |

## Limites affichées dans le rapport

- Chaque page cite ses sources en pied : « SDES, Rsvero » ou « Agence européenne pour l'environnement (AEE) ». L'AEE exige cette mention.
- L'année 2025 est signalée comme provisoire pour les modèles, et 2026 comme partielle.
- Les volumes par modèle sont comparés de 2020 à 2025. Avant 2020, le rapport montre des rangs et des parts.
- Une part calculée sur l'AEE est nommée « part du total AEE », jamais part du marché officiel.
- Land Rover et Jaguar ne sont pas commentées en 2025.
