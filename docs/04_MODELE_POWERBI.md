# Modèle Power BI recommandé

Ce document prépare la construction du rapport. Aucun fichier PBIX n'a été créé. Les mesures DAX ci-dessous sont des propositions : elles n'ont pas été exécutées dans Power BI. Les valeurs de contrôle en fin de document servent à les vérifier.

## Fichiers à importer

Les exports sont dans `data/exports/powerbi/`, en CSV et en Parquet. **Parquet est recommandé** : les types sont déjà fixés.

```powerquery
let
    Dossier = "C:\chemin\vers\data\exports\powerbi\",
    Source = Parquet.Document(File.Contents(Dossier & "dim_modele.parquet"))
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

| Table | Rôle | À charger |
|---|---|---|
| `dim_annee`, `dim_date`, `dim_marque`, `dim_modele`, `dim_motorisation`, `dim_geographie`, `dim_source` | Dimensions | Oui |
| `fait_immatriculations_modeles` | Volumes par modèle et motorisation, AEE | Oui |
| `fait_immatriculations_geographiques` | Volumes par département et motorisation, SDES | Oui |
| `fait_marche_mensuel` | Série mensuelle, SDES | Oui |
| `indicateurs_marche` | Une ligne par année : écart entre sources, concentration | Pour une page de méthode |
| `indicateurs_modeles`, `indicateurs_marques` | Valeurs calculées | Pour vérifier les mesures, sans relation |
| `ref_correspondance_modeles` | Libellés d'origine et règles | Pour une page de méthode |
| `ref_controles_qualite` | Résultats des contrôles | Pour une page de méthode |

## Relations

Toutes les relations sont de un à plusieurs, avec un filtrage à sens unique, de la dimension vers le fait.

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

Quatre réglages :

- Ne pas relier `dim_marque` à `dim_modele`. La marque filtre déjà le fait, une relation de plus créerait un chemin ambigu.
- Marquer `dim_date` comme table de dates, sur la colonne `date`.
- Trier `nom_mois` par `mois`, et `motorisation` par `ordre`.
- Masquer les clés `id_*` et la colonne `cumul_annuel`, qui ne s'additionne pas.

## Croisements possibles

| Analyse | Table | Possible |
|---|---|---|
| Modèle par année et motorisation | `fait_immatriculations_modeles` | Oui |
| Département par année et motorisation | `fait_immatriculations_geographiques` | Oui |
| Marché par mois | `fait_marche_mensuel` | Oui, sans autre détail |
| Modèle par département | Aucune | Non, aucune source ne le publie |
| Modèle par mois | Aucune | Non à ce stade |

Dans un visuel qui mêle modèle et région, les volumes du SDES ne réagiraient pas au filtre de modèle. Il faut éviter de placer ces deux filtres sur la même page.

## Mesures prioritaires

### Volumes

```dax
Immatriculations modèles = SUM ( fait_immatriculations_modeles[volume] )

Immatriculations marché = SUM ( fait_immatriculations_geographiques[volume] )

Immatriculations mensuelles = SUM ( fait_marche_mensuel[volume] )
```

`Immatriculations marché` est le total officiel. `Immatriculations modèles` sert aux classements et aux parts. Leur écart est normal : les périmètres diffèrent.

### Part de marché

```dax
Part de marché =
DIVIDE (
    [Immatriculations modèles],
    CALCULATE (
        [Immatriculations modèles],
        REMOVEFILTERS ( dim_modele ),
        REMOVEFILTERS ( dim_marque )
    )
)
```

Le dénominateur conserve l'année et la motorisation : filtrée sur l'électrique, la mesure donne la part du modèle parmi les électriques. Diviser par `Immatriculations marché` serait une erreur, les deux sources n'ayant pas le même périmètre.

### Évolution annuelle

```dax
Volume N-1 =
VAR Annee = SELECTEDVALUE ( dim_annee[annee] )
RETURN
    IF (
        NOT ISBLANK ( Annee ),
        CALCULATE (
            [Immatriculations modèles],
            REMOVEFILTERS ( dim_annee ),
            dim_annee[annee] = Annee - 1
        )
    )

Évolution % =
IF (
    SELECTEDVALUE ( dim_annee[statut_aee] ) <> "Absent",
    DIVIDE ( [Immatriculations modèles] - [Volume N-1], [Volume N-1] )
)

Évolution comparable % =
IF ( SELECTEDVALUE ( dim_annee[rupture_perimetre] ) = FALSE (), [Évolution %] )
```

Le test sur `statut_aee` évite un faux -100 % en 2026, année sans donnée par modèle. La troisième mesure reste vide les années où le périmètre de la source change.

### Rang et variation

```dax
Rang modèle =
VAR Volume = [Immatriculations modèles]
RETURN
    IF (
        HASONEVALUE ( dim_modele[id_modele] )
            && SELECTEDVALUE ( dim_modele[gamme_identifiee] )
            && NOT ISBLANK ( Volume ),
        CALCULATE (
            RANKX (
                FILTER ( ALL ( dim_modele ), dim_modele[gamme_identifiee] ),
                [Immatriculations modèles],
                Volume,
                DESC,
                SKIP
            ),
            REMOVEFILTERS ( dim_marque )
        )
    )

Variation du rang =
VAR Annee = SELECTEDVALUE ( dim_annee[annee] )
VAR Actuel = [Rang modèle]
VAR Precedent =
    CALCULATE ( [Rang modèle], REMOVEFILTERS ( dim_annee ), dim_annee[annee] = Annee - 1 )
RETURN
    IF ( NOT ISBLANK ( Actuel ) && NOT ISBLANK ( Precedent ), Precedent - Actuel )
```

Une variation positive est une progression.

### Concentration

```dax
Part du Top 10 =
VAR Premiers =
    TOPN (
        10,
        FILTER ( ALL ( dim_modele ), dim_modele[gamme_identifiee] ),
        [Immatriculations modèles], DESC
    )
RETURN
    DIVIDE (
        CALCULATE ( [Immatriculations modèles], Premiers ),
        CALCULATE (
            [Immatriculations modèles],
            REMOVEFILTERS ( dim_modele ),
            REMOVEFILTERS ( dim_marque )
        )
    )

Indice de concentration des marques =
VAR Total =
    CALCULATE (
        [Immatriculations modèles],
        REMOVEFILTERS ( dim_modele ),
        REMOVEFILTERS ( dim_marque )
    )
RETURN
    SUMX ( ALL ( dim_marque ), ( 100 * DIVIDE ( [Immatriculations modèles], Total ) ) ^ 2 )
```

Pour le Top 20, remplacer 10 par 20. `TOPN` retient plus de dix modèles en cas d'égalité au dixième rang, alors que `part_top_10_pct` en retient toujours dix.

### Motorisation

```dax
Part de la motorisation =
DIVIDE (
    [Immatriculations marché],
    CALCULATE ( [Immatriculations marché], REMOVEFILTERS ( dim_motorisation ) )
)
```

Employer `energie_principale` pour une série longue. Le détail des hybrides n'est complet depuis 2010 que dans la source SDES.

### Année en cours

```dax
Cumul annuel = TOTALYTD ( [Immatriculations mensuelles], dim_date[date] )

Cumul N-1 à même date =
VAR DernierMois =
    CALCULATE (
        MAX ( fait_marche_mensuel[date] ),
        REMOVEFILTERS ( dim_date ),
        REMOVEFILTERS ( dim_annee )
    )
VAR Jours =
    FILTER ( VALUES ( dim_date[date] ), dim_date[date] <= EOMONTH ( DernierMois, 0 ) )
RETURN
    CALCULATE (
        [Immatriculations mensuelles],
        SAMEPERIODLASTYEAR ( Jours ),
        REMOVEFILTERS ( dim_annee )
    )
```

Deux pièges. L'année 2026 n'a que onze mois : la comparer à l'année 2025 entière donnerait une fausse baisse. Et le filtre posé sur `dim_annee` doit être retiré, sinon il vide le résultat de l'année précédente.

## Valeurs de contrôle

Ces valeurs viennent des tables Gold. Une mesure correcte les retrouve.

| Mesure | Filtre | Valeur attendue |
|---|---|---|
| Immatriculations marché | 2025 | 1 664 674 |
| Immatriculations modèles | 2025 | 1 731 737 |
| Immatriculations modèles | 2025, Renault Clio | 119 322 |
| Part de marché | 2025, Renault Clio | 6,89 % |
| Part de marché | 2025, marque Renault | 17,94 % |
| Évolution % | 2025, Renault Clio | +11,5 % |
| Évolution comparable % | 2020, tout modèle | Vide |
| Rang modèle | 2025, Dacia Sandero | 3 |
| Variation du rang | 2025, Peugeot 3008 | +3 |
| Part du Top 10 | 2025 | 34,15 % |
| Indice de concentration des marques | 2025 | 809 |
| Part de la motorisation | 2025, électrique et hydrogène | 19,9 % |
| Cumul annuel | 2026 | 1 558 310 |
| Cumul N-1 à même date | 2026 | 1 485 470 |

## Structure proposée du rapport

| Page | Question | Contenu |
|---|---|---|
| 1. Marché | Combien de voitures neuves chaque année ? | Volume annuel, série mensuelle, cumul 2026 à même date |
| 2. Modèles | Quels modèles dominent ? | Classement annuel, part, variation du rang |
| 3. Constructeurs | Qui progresse, qui recule ? | Part par marque, concentration |
| 4. Énergies | Comment les motorisations évoluent-elles ? | Répartition annuelle, part de l'électrique |
| 5. Territoires | Où l'électrique progresse-t-il ? | Carte par département, comparaison des régions |
| 6. Méthode | Quelles limites ? | Écart entre sources, contrôles, correspondances |

## Limites à afficher

- Indiquer sous chaque visuel la source : « SDES, Rsvero » ou « Agence européenne pour l'environnement (AEE) ». L'AEE exige cette mention.
- Signaler 2025 comme provisoire pour les modèles, et 2026 comme partielle.
- Comparer des volumes par modèle de 2020 à 2025. Avant 2020, montrer des rangs ou des parts.
- Ne pas présenter une part calculée sur l'AEE comme une part du marché officiel.
- Ne pas commenter Land Rover et Jaguar en 2025.
