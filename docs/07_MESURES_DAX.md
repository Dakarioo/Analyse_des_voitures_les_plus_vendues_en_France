# Mesures DAX

Le modèle contient 91 mesures, réunies dans la table `Mesures` et classées en 7 dossiers. Chacune a une description et, si elle est numérique, un format. Le code complet est dans [mesures.dax](../powerbi/dax/mesures.dax), un fichier exécutable tel quel dans la vue de requête DAX de Power BI Desktop.

La colonne « Pages » indique où la mesure apparaît : 1 à 4 pour les pages d'analyse, M pour la page de méthode. « Intermédiaire » désigne une mesure employée par d'autres mesures. « Aucune » désigne une mesure testée et disponible, sans visuel.

## Règles communes

- **Deux dénominateurs séparés.** Les volumes du SDES et de l'AEE ne sont jamais additionnés ni divisés l'un par l'autre, sauf dans `Écart AEE / SDES %`, dont c'est l'objet.
- **Divisions protégées.** `DIVIDE` renvoie une valeur vide si le dénominateur est nul.
- **Comparaisons annuelles.** Une variation reste vide si l'une des deux années manque ou si plusieurs années sont choisies.
- **Ruptures de périmètre.** `Variation comparable %` reste vide en 2012, 2015, 2016, 2019 et 2020, années où le périmètre de l'AEE change.
- **Année 2026.** Elle n'est comparée qu'aux mêmes mois de 2025.

## A. Marché national

Total officiel du marché. L'année 2010 est chargée mais exclue des comparaisons : l'étude commence en 2011. Source : SDES, Rsvero.

| Mesure | Rôle | Format | Pages |
|---|---|---|---|
| `Immatriculations marché` | Voitures particulières neuves immatriculées. Source : SDES, total officiel du marché. Vide en 2026, le fichier annuel s'arrêtant à 2025. | 1 234 | 1, 3, 4, M |
| `Immatriculations marché N-1` | Immatriculations de l'année précédente (SDES). Vide si plusieurs années sont sélectionnées, et en 2011 : l'année 2010 est hors de la période de référence. | 1 234 | intermédiaire |
| `Variation marché (volume)` | Écart en voitures avec l'année précédente (SDES). | +1 234 | 1, 3 |
| `Variation marché %` | Variation annuelle des immatriculations (SDES). Vide si l'une des deux années manque. | +1,2 % | 1, 3 |
| `Variation marché depuis 2019 %` | Écart avec 2019, dernière année avant la chute de 2020 (SDES). | +1,2 % | intermédiaire |
| `Moyenne annuelle marché` | Immatriculations moyennes par année sur la période sélectionnée (SDES). | 1 234 | 3 |
| `Rupture du marché` | Volume annuel, affiché seulement quand le marché varie d'au moins 10 % en un an. Sert à repérer les ruptures sur la courbe nationale. | 1 234 | 3 |
| `Immatriculations mensuelles` | Immatriculations par mois, France entière (SDES, série mensuelle). La somme des douze mois est égale au total annuel. | 1 234 | intermédiaire |
| `Cumul depuis janvier` | Cumul des immatriculations mensuelles depuis le 1er janvier. Vide pour les mois non publiés. | 1 234 | 1 |
| `Cumul N-1 à période comparable` | Cumul de l'année précédente sur les mêmes mois que l'année affichée : janvier à novembre 2025 pour 2026. | 1 234 | intermédiaire |
| `Variation à période comparable %` | Cumul depuis janvier comparé au cumul des mêmes mois de l'année précédente. Seule comparaison valable pour 2026. | +1,2 % | 1 |
| `Dernière année publiée` | Dernière année présente dans la série mensuelle, quels que soient les filtres. | Entier | intermédiaire |
| `Cumul de l'année en cours` | Cumul depuis janvier de la dernière année publiée. Ne dépend pas de l'année choisie dans la page. | 1 234 | 1 |
| `Variation de l'année en cours %` | Variation à période comparable de la dernière année publiée. Ne dépend pas de l'année choisie dans la page. | +1,2 % | 1 |
| `Point repère du marché` | Volume annuel, affiché seulement pour le maximum, le minimum et la dernière année de la période visible. | 1 234 | 1 |
| `Immatriculations mensuelles récentes` | Immatriculations mensuelles des deux dernières années publiées, pour les comparer mois par mois. | 1 234 | 1 |

## B. Constructeurs

Parts et rangs des marques. Le dénominateur est toujours le total de l'AEE, jamais celui du SDES. Source : AEE.

| Mesure | Rôle | Format | Pages |
|---|---|---|---|
| `Immatriculations modèles` | Voitures neuves décrites par marque et par modèle. Source : AEE. Le périmètre diffère du SDES : ne pas additionner les deux. | 1 234 | 1, 2, 3, M |
| `Total AEE` | Dénominateur des parts de marché : toutes marques et tous modèles de l'AEE. L'année et la motorisation filtrées sont conservées. | 1 234 | intermédiaire |
| `Part de marché` | Part d'une marque ou d'un modèle dans le total de l'AEE. Avec un filtre d'énergie, part parmi les voitures de cette énergie. | 12,34 % | 1, 2, 3 |
| `Immatriculations modèles N-1` | Volume AEE de l'année précédente. Vide si plusieurs années sont sélectionnées. | 1 234 | intermédiaire |
| `Variation modèles (volume)` | Écart en voitures avec l'année précédente (AEE). Vide si l'une des deux années manque. | +1 234 | intermédiaire |
| `Variation modèles %` | Variation annuelle d'une marque ou d'un modèle (AEE), sans tenir compte des ruptures de périmètre. | +1,2 % | intermédiaire |
| `Variation comparable %` | Variation annuelle, vide les années où le périmètre de l'AEE change : 2012, 2015, 2016, 2019 et 2020. | +1,2 % | 1, 2 |
| `Rang marque` | Rang national de la marque, pour l'année et l'énergie filtrées. Un filtre de marque ne change pas ce rang. | Entier | 1, 2, 3 |
| `Variation du rang marque` | Places gagnées (+) ou perdues (-) par la marque en un an. | +3 | 1, 2 |
| `Contribution à la variation du marché` | Points de croissance du total AEE dus à la marque ou au modèle : variation en volume rapportée au total de l'année précédente. | +1,23 pt | 2 |
| `Nombre de marques` | Marques ayant au moins une immatriculation (AEE). | 1 234 | 1 |
| `Indice de concentration des marques` | Indice de Herfindahl-Hirschman : somme des carrés des parts de marché en pourcentage. Plus il est élevé, plus le marché est concentré. | 1 234 | aucune |
| `Écart AEE / SDES %` | Écart entre le total AEE et le total SDES d'une même année. Mesure la différence de périmètre entre les deux sources. | +1,2 % | M |

## C. Modèles

Seuls les modèles identifiés par la source sont classés. Mini et une partie des SUV BMW comptent dans le total, pas dans le classement. Source : AEE.

| Mesure | Rôle | Format | Pages |
|---|---|---|---|
| `Immatriculations classées` | Volume AEE des modèles identifiés. Exclut les lignes où la source s'arrête à la marque, comme Mini, qui ne peuvent pas être classées. | 1 234 | 2, 3 |
| `Rang modèle` | Rang national du modèle, pour l'année et l'énergie filtrées. Un filtre de marque ne change pas ce rang. | Entier | 2, 3 |
| `Variation du rang` | Places gagnées (+) ou perdues (-) par le modèle en un an, sur le rang national. | +3 | 2 |
| `Nombre de modèles` | Modèles identifiés ayant au moins une immatriculation (AEE). Les générations d'un même modèle sont confondues. | 1 234 | 1 |
| `Part du Top 10` | Part cumulée des 10 modèles les plus immatriculés dans le total AEE. À égalité, l'ordre alphabétique départage. | 12,3 % | 1, 3 |
| `Part du Top 20` | Part cumulée des 20 modèles les plus immatriculés dans le total AEE. À égalité, l'ordre alphabétique départage. | 12,3 % | aucune |
| `Premier modèle` | Nom du modèle le plus immatriculé pour l'année et l'énergie filtrées (AEE). | Texte | intermédiaire |
| `Première marque` | Nom de la marque la plus immatriculée pour l'année et l'énergie filtrées (AEE). | Texte | 1 |

## D. Motorisations

Répartition des motorisations. Les parts gardent les filtres d'année, de territoire et d'acheteur. Source : SDES, Rsvero.

| Mesure | Rôle | Format | Pages |
|---|---|---|---|
| `Part de la motorisation` | Part d'une motorisation dans le marché (SDES). Les filtres d'année, de département et de type d'acheteur sont conservés. | 12,3 % | 1, 4 |
| `Part de la motorisation N-1` | Part de la motorisation l'année précédente (SDES). Vide en 2011. | 12,3 % | intermédiaire |
| `Variation de part (points)` | Écart de part de marché en points avec l'année précédente (SDES). | +1,2 pt | 1, 4 |
| `Immatriculations électriques` | Voitures électriques à batterie et à hydrogène (SDES). Les hybrides rechargeables n'en font pas partie. | 1 234 | 4 |
| `Part électrique` | Part de l'électrique et de l'hydrogène dans le marché (SDES). Un filtre de motorisation ne la modifie pas. | 12,3 % | 1, 3, 4 |
| `Part électrique N-1` | Part électrique de l'année précédente (SDES). Vide en 2011. | 12,3 % | intermédiaire |
| `Variation part électrique (points)` | Progression de la part électrique en points sur un an (SDES). | +1,2 pt | 1, 4 |
| `Progression électrique %` | Variation annuelle du nombre de voitures électriques (SDES). | +1,2 % | 4 |
| `Part thermique` | Part des voitures essence et diesel sans hybridation (SDES). | 12,3 % | 4 |
| `Part hybride` | Part des hybrides, rechargeables ou non (SDES). | 12,3 % | 3, 4 |
| `Part diesel` | Part du diesel, thermique et hybride non rechargeable (SDES). Comparable depuis 2011. | 12,3 % | 3 |

## E. Territoires

Départements, régions, types d'acheteur et classes de la carte. Source : SDES, Rsvero.

| Mesure | Rôle | Format | Pages |
|---|---|---|---|
| `Part nationale du territoire` | Part du département ou de la région dans les immatriculations françaises (SDES). | 12,34 % | 4 |
| `Écart à la part électrique nationale` | Part électrique du territoire moins part électrique de la France, en points (SDES). | +1,2 pt | 4 |
| `Rang départemental de la part électrique` | Rang du département parmi les 101 départements, selon la part électrique (SDES). Les volumes non localisés sont exclus. | Entier | 4 |
| `Part du type d'acheteur` | Part des personnes physiques, des personnes morales ou des acheteurs de statut inconnu dans le marché (SDES). | 12,3 % | 4 |
| `Part électrique, personnes physiques` | Part électrique parmi les voitures immatriculées par des personnes physiques (SDES). | 12,3 % | 4 |
| `Part électrique, personnes morales` | Part électrique parmi les voitures immatriculées par des personnes morales : entreprises, loueurs, administrations (SDES). | 12,3 % | 4 |
| `Borne de classe` | Borne supérieure de la classe de la carte : quintiles de la part électrique des 101 départements, pour les filtres de la page. | 12,3 % | intermédiaire |
| `Classe de la carte` | Classe du département, de 1 (part électrique la plus faible) à 5 (la plus forte). Chaque classe compte un cinquième des départements. | Entier | intermédiaire |
| `Couleur de la carte` | Couleur de la classe du département. Gris si aucune donnée. | Texte | 4 |
| `Couleur de la légende` | Couleur associée à chaque classe dans la légende de la carte. | Texte | 4 |
| `Libellé de la légende` | Intervalle de part électrique de chaque classe de la carte. | Texte | 4 |

## F. Comparateur

Deux listes indépendantes choisissent les modèles A et B. Les mesures ignorent les autres filtres de modèle et de marque. Source : AEE.

| Mesure | Rôle | Format | Pages |
|---|---|---|---|
| `Modèle A` | Volume annuel du modèle choisi dans la liste A (AEE). Vide si aucun modèle ou plusieurs modèles sont choisis. | 1 234 | 2 |
| `Part modèle A` | Part de marché du modèle A dans le total AEE. | 12,34 % | 2 |
| `Rang modèle A` | Rang national du modèle A pour l'année affichée. | Entier | 2 |
| `Modèle B` | Volume annuel du modèle choisi dans la liste B (AEE). Vide si aucun modèle ou plusieurs modèles sont choisis. | 1 234 | 2 |
| `Part modèle B` | Part de marché du modèle B dans le total AEE. | 12,34 % | 2 |
| `Rang modèle B` | Rang national du modèle B pour l'année affichée. | Entier | 2 |
| `Écart A - B` | Volume du modèle A moins volume du modèle B (AEE). | +1 234 | 2 |

## G. Textes et affichage

Titres dynamiques, constats rédigés et couleurs conditionnelles. Aucune valeur n'y est saisie à la main.

| Mesure | Rôle | Format | Pages |
|---|---|---|---|
| `Titre comparateur` | Titre du comparateur, avec les deux modèles choisis. | Texte | 2 |
| `Bilan comparateur` | Phrase de synthèse du comparateur, sur la dernière année AEE disponible. | Texte | 2 |
| `Titre marques` | Titre du classement des marques, avec l'année affichée. | Texte | 2 |
| `Titre marques, vue d'ensemble` | Titre du classement court des marques, avec l'année affichée. | Texte | 1 |
| `Titre modèles` | Titre du classement des modèles, avec l'année affichée. | Texte | 2 |
| `Titre tableau modèles` | Titre du tableau détaillé, avec l'année affichée. | Texte | 2 |
| `Titre motorisations` | Titre de la répartition par motorisation, avec l'année affichée. | Texte | 1 |
| `Titre carte` | Titre de la carte, avec l'année affichée. | Texte | 4 |
| `Titre départements` | Titre du tableau des départements, avec l'année affichée. | Texte | 4 |
| `Titre régions` | Titre de la comparaison des régions, avec l'année affichée. | Texte | 4 |
| `Libellé immatriculations` | Libellé de la carte du volume annuel. | Texte | 1 |
| `Libellé électrique` | Libellé de la carte de la part électrique. | Texte | 1 |
| `Libellé marques` | Libellé de la carte du nombre de marques. | Texte | 1 |
| `Libellé modèles` | Libellé de la carte du nombre de modèles. | Texte | 1 |
| `Libellé année en cours` | Libellé de la carte du cumul de l'année en cours, avec les mois couverts. | Texte | 1 |
| `Constat marché` | Constat calculé : volume de l'année, variation annuelle et écart avec 2019 (SDES). | Texte | 1 |
| `Constat motorisation` | Constat calculé : parts de l'électrique, des hybrides et du diesel (SDES). | Texte | 1 |
| `Constat modèles` | Constat calculé : première marque et premier modèle de l'année (AEE). | Texte | 1 |
| `Couleur variation` | Couleur d'une variation : vert pour une hausse, rouge pour une baisse, gris sinon. Le signe reste toujours affiché. | Texte | 1, 3 |
| `Couleur variation modèle` | Couleur de la variation annuelle d'un modèle ou d'une marque. | Texte | 2 |
| `Couleur variation rang` | Couleur de la variation de rang d'un modèle. | Texte | 2 |
| `Couleur du rang` | Fond de la matrice des rangs : foncé pour la première place, de plus en plus clair ensuite, blanc au-delà de la dixième. | Texte | 3 |
| `Couleur texte du rang` | Texte blanc sur les fonds foncés de la matrice des rangs, anthracite ailleurs. | Texte | 3 |
| `Titre marché mensuel` | Titre de la comparaison mensuelle des deux dernières années publiées. | Texte | 1 |
| `Couleur écart AEE` | Couleur d'accent les années où le périmètre de l'AEE change. | Texte | M |

## Mesures à comprendre

### Part de marché

Le dénominateur retire les filtres de marque et de modèle, mais garde l'année et l'énergie. Filtrée sur l'électrique, la mesure donne donc la part d'un modèle parmi les électriques.

```dax
Total AEE =
CALCULATE (
    [Immatriculations modèles],
    REMOVEFILTERS ( dim_modele ),
    REMOVEFILTERS ( dim_marque )
)
```

```dax
Part de marché =
DIVIDE ( [Immatriculations modèles], [Total AEE] )
```

### Rang national d'un modèle

Le rang se calcule sur tous les modèles, même quand une marque est filtrée. Deux modèles à égalité ont le même rang.

```dax
Rang modèle =
VAR Volume = [Immatriculations classées]
RETURN
    IF (
        HASONEVALUE ( dim_modele[id_modele] ) && NOT ISBLANK ( Volume ),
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
```

### Variation comparable

L'opérateur `==` est nécessaire. Avec `=`, une valeur vide serait égale à `FALSE`, et la mesure s'afficherait aussi quand plusieurs années sont choisies.

```dax
Variation comparable % =
IF (
    SELECTEDVALUE ( dim_annee[rupture_perimetre] ) == FALSE (),
    [Variation modèles %]
)
```

### Cumul de l'année précédente à période comparable

Sans la limite au dernier mois publié, le cumul de 2026 serait comparé aux douze mois de 2025.

```dax
Cumul N-1 à période comparable =
VAR DernierMois =
    CALCULATE (
        MAX ( fait_marche_mensuel[date] ),
        REMOVEFILTERS ( dim_date ),
        REMOVEFILTERS ( dim_annee )
    )
VAR JoursPublies =
    CALCULATETABLE (
        VALUES ( dim_date[date] ),
        KEEPFILTERS ( dim_date[date] <= EOMONTH ( DernierMois, 0 ) )
    )
VAR JoursCumules = DATESYTD ( TREATAS ( JoursPublies, dim_date[date] ) )
RETURN
    IF (
        NOT ISBLANK ( [Immatriculations mensuelles] ),
        CALCULATE (
            [Immatriculations mensuelles],
            REMOVEFILTERS ( dim_date ),
            REMOVEFILTERS ( dim_annee ),
            SAMEPERIODLASTYEAR ( JoursCumules )
        )
    )
```

## Vérification

Le script [controler_mesures.py](../powerbi/validation/controler_mesures.py) pose chaque question deux fois : en DAX au rapport ouvert, et en SQL aux exports Parquet. Le SQL repart des tables de faits et n'utilise ni les mesures ni les tables d'indicateurs.

```powershell
python powerbi/validation/controler_mesures.py
```

Au 28 décembre 2026 : 110 comparaisons, 52 995 valeurs, aucun écart. Le détail est dans [controles_mesures.csv](../powerbi/validation/controles_mesures.csv).

Les mesures de couleur et de texte du dossier G ne sont pas couvertes par ce script. Elles ont été relues à l'écran, page par page. Les valeurs qu'elles citent viennent de mesures contrôlées.
