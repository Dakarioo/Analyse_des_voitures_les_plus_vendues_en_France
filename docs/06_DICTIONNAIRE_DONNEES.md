# Dictionnaire des données

Ce document décrit les 15 tables de la couche Gold et des exports Power BI. Il suit le schéma déclaré dans `src/modeling/schema.py` : un test échoue si une colonne manque ici ou si son type diffère.

## Conventions

| Élément | Règle |
|---|---|
| Unité de volume | Une voiture particulière neuve immatriculée pour la première fois |
| Pourcentages | De 0 à 100, avec le point comme séparateur décimal dans les CSV |
| Dates | `AAAA-MM-JJ` |
| Booléens | `true` ou `false` |
| Valeur absente | Champ vide dans les CSV, valeur nulle en Parquet |
| Encodage des CSV | UTF-8 sans BOM, virgule comme séparateur |
| Clés techniques `id_*` | Entiers recalculés à chaque construction : ne pas les conserver d'une version à l'autre |
| Codes de département et de région | Texte : `01`, `2A` et `974` ne sont pas des nombres |

Correspondance des types : `INTEGER` devient `Int64.Type`, `BIGINT` devient `Int64.Type`, `DOUBLE` devient `type number`, `BOOLEAN` devient `type logical`, `DATE` devient `type date`, `VARCHAR` devient `type text` dans Power Query.

## Dimensions

### dim_annee

Grain : Une ligne par année civile. Clé : `annee`. Lignes : 17.

L'année 2026 est partielle. `periode_homogene` repère les années dont les volumes par modèle se comparent sans réserve.

| Colonne | Type | Vide possible | Description | Référence |
|---|---|---|---|---|
| `annee` | INTEGER | non | Année civile |  |
| `mois_disponibles` | INTEGER | non | Nombre de mois publiés par le SDES |  |
| `annee_complete` | BOOLEAN | non | Vrai si les douze mois sont publiés |  |
| `periode_reference` | BOOLEAN | non | Vrai dans la période de référence des analyses |  |
| `statut_aee` | VARCHAR | non | Définitif, provisoire ou absent, pour les modèles |  |
| `ecart_aee_sdes_pct` | DOUBLE | oui | Écart du total AEE au total SDES |  |
| `rupture_perimetre` | BOOLEAN | non | Vrai si cet écart varie plus que le seuil fixé |  |
| `periode_homogene` | BOOLEAN | non | Vrai depuis la dernière rupture de périmètre |  |

### dim_date

Grain : Une ligne par jour, du 1er janvier de la première année au 31 décembre de la dernière. Clé : `date`. Lignes : 6 209.

| Colonne | Type | Vide possible | Description | Référence |
|---|---|---|---|---|
| `date` | DATE | non | Jour |  |
| `annee` | INTEGER | non | Année civile | `dim_annee` |
| `trimestre` | INTEGER | non | Trimestre, de 1 à 4 |  |
| `mois` | INTEGER | non | Mois, de 1 à 12 |  |
| `nom_mois` | VARCHAR | non | Nom du mois ; à trier par la colonne mois |  |
| `annee_mois` | VARCHAR | non | Mois au format AAAA-MM |  |

### dim_marque

Grain : Une ligne par marque commerciale. Clé : `id_marque`. Lignes : 112.

| Colonne | Type | Vide possible | Description | Référence |
|---|---|---|---|---|
| `id_marque` | INTEGER | non | Clé technique, recalculée à chaque construction |  |
| `marque` | VARCHAR | non | Marque commerciale normalisée |  |
| `premiere_annee` | INTEGER | non | Première année présente dans les données |  |
| `derniere_annee` | INTEGER | non | Dernière année présente dans les données |  |

### dim_modele

Grain : Une ligne par gamme commerciale au sein d'une marque. Clé : `id_modele`. Lignes : 1 037.

Une gamme regroupe ses générations, ses carrosseries et ses énergies. Les règles sont dans `config/model_mapping.csv`. `gamme_identifiee` vaut faux quand la source s'arrête à la marque : le volume compte dans le marché, mais pas dans les classements.

| Colonne | Type | Vide possible | Description | Référence |
|---|---|---|---|---|
| `id_modele` | INTEGER | non | Clé technique, recalculée à chaque construction |  |
| `marque` | VARCHAR | non | Marque commerciale normalisée |  |
| `modele` | VARCHAR | non | Gamme commerciale, générations confondues |  |
| `modele_complet` | VARCHAR | non | Marque et modèle, unique : libellé pour les visuels |  |
| `gamme_identifiee` | BOOLEAN | non | Faux si la source ne précise pas le modèle |  |
| `libelles_source` | INTEGER | non | Nombre de libellés d'origine regroupés |  |
| `premiere_annee` | INTEGER | non | Première année présente dans les données |  |
| `derniere_annee` | INTEGER | non | Dernière année présente dans les données |  |

### dim_motorisation

Grain : Une ligne par catégorie de motorisation. Clé : `id_motorisation`. Lignes : 9.

Les catégories « hybridation non distinguée » n'existent que dans la source AEE avant 2019. `energie_principale` se compare sur toute la période.

| Colonne | Type | Vide possible | Description | Référence |
|---|---|---|---|---|
| `id_motorisation` | INTEGER | non | Clé technique |  |
| `motorisation` | VARCHAR | non | Catégorie détaillée |  |
| `energie_principale` | VARCHAR | non | Regroupement comparable sur toute la période |  |
| `ordre` | INTEGER | non | Ordre d'affichage |  |
| `note` | VARCHAR | oui | Précision de périmètre |  |

### dim_geographie

Grain : Une ligne par département, plus une ligne pour les volumes non localisés. Clé : `id_geographie`. Lignes : 102.

La ligne `00` reçoit les immatriculations que le SDES ne rattache à aucune commune.

| Colonne | Type | Vide possible | Description | Référence |
|---|---|---|---|---|
| `id_geographie` | INTEGER | non | Clé technique |  |
| `code_departement` | VARCHAR | non | Code Insee du département, en texte |  |
| `departement` | VARCHAR | non | Nom du département |  |
| `code_region` | VARCHAR | oui | Code Insee de la région, en texte |  |
| `region` | VARCHAR | non | Nom de la région |  |
| `zone` | VARCHAR | non | Métropole, Outre-mer ou Non localisé |  |

### dim_source

Grain : Une ligne par source. Clé : `id_source`. Lignes : 4.

| Colonne | Type | Vide possible | Description | Référence |
|---|---|---|---|---|
| `id_source` | INTEGER | non | Clé technique |  |
| `source` | VARCHAR | non | Identifiant de la source dans le projet |  |
| `libelle` | VARCHAR | non | Intitulé du jeu de données |  |
| `producteur` | VARCHAR | non | Organisme producteur |  |
| `licence` | VARCHAR | non | Conditions de réutilisation |  |
| `attribution` | VARCHAR | non | Mention à faire figurer sous les visuels |  |
| `page` | VARCHAR | non | Page de présentation |  |
| `usage` | VARCHAR | non | Rôle dans le projet |  |
| `derniere_publication` | DATE | oui | Date de publication du fichier le plus récent |  |
| `date_recuperation` | DATE | non | Date de téléchargement du fichier le plus récent |  |

## Faits

### fait_immatriculations_modeles

Grain : Année x modèle x motorisation, France entière. Clé : `annee`, `id_modele`, `id_motorisation`. Lignes : 11 347.

Source : AEE. Aucune dimension géographique : la source ne la publie pas.

| Colonne | Type | Vide possible | Description | Référence |
|---|---|---|---|---|
| `annee` | INTEGER | non | Année civile d'immatriculation | `dim_annee` |
| `id_marque` | INTEGER | non | Marque | `dim_marque` |
| `id_modele` | INTEGER | non | Modèle | `dim_modele` |
| `id_motorisation` | INTEGER | non | Motorisation | `dim_motorisation` |
| `id_source` | INTEGER | non | Source de la mesure | `dim_source` |
| `volume` | BIGINT | non | Nombre de voitures particulières neuves immatriculées |  |

### fait_immatriculations_geographiques

Grain : Année x département x motorisation x statut de l'utilisateur. Clé : `annee`, `id_geographie`, `id_motorisation`, `statut_utilisateur`. Lignes : 23 518.

Source : SDES. Aucune dimension marque ou modèle : la source ne la publie pas. Les combinaisons à zéro ne sont pas écrites.

| Colonne | Type | Vide possible | Description | Référence |
|---|---|---|---|---|
| `annee` | INTEGER | non | Année civile d'immatriculation | `dim_annee` |
| `id_geographie` | INTEGER | non | Département | `dim_geographie` |
| `id_motorisation` | INTEGER | non | Motorisation | `dim_motorisation` |
| `statut_utilisateur` | VARCHAR | non | Personne physique, personne morale ou inconnu |  |
| `id_source` | INTEGER | non | Source de la mesure | `dim_source` |
| `volume` | BIGINT | non | Nombre de voitures particulières neuves immatriculées |  |

### fait_marche_mensuel

Grain : Une ligne par mois, France entière. Clé : `date`. Lignes : 203.

Source : SDES. `volume` s'additionne, `cumul_annuel` jamais. Les deux séries, brute et corrigée, ne se mélangent pas.

| Colonne | Type | Vide possible | Description | Référence |
|---|---|---|---|---|
| `date` | DATE | non | Premier jour du mois | `dim_date` |
| `id_source` | INTEGER | non | Source de la mesure | `dim_source` |
| `volume` | BIGINT | non | Nombre de voitures particulières neuves immatriculées |  |
| `volume_cvs_cjo` | BIGINT | non | Volume corrigé des saisons et des jours ouvrables |  |
| `cumul_annuel` | BIGINT | non | Cumul depuis janvier : ne jamais additionner |  |

## Indicateurs calculés

### indicateurs_modeles

Grain : Année x modèle. Clé : `annee`, `id_modele`. Lignes : 6 623.

Table de contrôle et d'accès rapide : dans Power BI, les mêmes valeurs s'obtiennent par des mesures.

| Colonne | Type | Vide possible | Description | Référence |
|---|---|---|---|---|
| `annee` | INTEGER | non | Année civile d'immatriculation | `dim_annee` |
| `id_modele` | INTEGER | non | Modèle | `dim_modele` |
| `volume` | BIGINT | non | Nombre de voitures particulières neuves immatriculées |  |
| `part_marche_pct` | DOUBLE | non | 100 x volume / total AEE de l'année |  |
| `rang` | INTEGER | oui | Rang annuel par volume décroissant ; vide hors classement |  |
| `part_cumulee_pct` | DOUBLE | oui | Part cumulée des rangs 1 à n ; vide hors classement |  |
| `volume_precedent` | BIGINT | oui | Volume de l'année précédente ; vide la première année |  |
| `evolution_volume` | BIGINT | oui | volume - volume_precedent |  |
| `evolution_pct` | DOUBLE | oui | 100 x evolution_volume / volume_precedent |  |
| `variation_rang` | INTEGER | oui | Rang précédent - rang : positif si la place s'améliore |  |
| `comparaison_fiable` | BOOLEAN | non | Faux si le périmètre de la source a changé depuis l'année précédente |  |

### indicateurs_marques

Grain : Année x marque. Clé : `annee`, `id_marque`. Lignes : 1 019.

Même définition que pour les modèles, à la maille de la marque.

| Colonne | Type | Vide possible | Description | Référence |
|---|---|---|---|---|
| `annee` | INTEGER | non | Année civile d'immatriculation | `dim_annee` |
| `id_marque` | INTEGER | non | Marque | `dim_marque` |
| `volume` | BIGINT | non | Nombre de voitures particulières neuves immatriculées |  |
| `part_marche_pct` | DOUBLE | non | 100 x volume / total AEE de l'année |  |
| `rang` | INTEGER | oui | Rang annuel par volume décroissant ; vide hors classement |  |
| `part_cumulee_pct` | DOUBLE | oui | Part cumulée des rangs 1 à n ; vide hors classement |  |
| `volume_precedent` | BIGINT | oui | Volume de l'année précédente ; vide la première année |  |
| `evolution_volume` | BIGINT | oui | volume - volume_precedent |  |
| `evolution_pct` | DOUBLE | oui | 100 x evolution_volume / volume_precedent |  |
| `variation_rang` | INTEGER | oui | Rang précédent - rang : positif si la place s'améliore |  |
| `comparaison_fiable` | BOOLEAN | non | Faux si le périmètre de la source a changé depuis l'année précédente |  |

### indicateurs_marche

Grain : Une ligne par année complète. Clé : `annee`. Lignes : 16.

Les deux totaux ont des périmètres différents : ne pas les additionner.

| Colonne | Type | Vide possible | Description | Référence |
|---|---|---|---|---|
| `annee` | INTEGER | non | Année civile d'immatriculation | `dim_annee` |
| `volume_sdes` | BIGINT | non | Total officiel du marché, source SDES |  |
| `evolution_sdes_pct` | DOUBLE | oui | Évolution annuelle du total SDES |  |
| `volume_aee` | BIGINT | non | Total de la source par modèle, source AEE |  |
| `ecart_aee_sdes_pct` | DOUBLE | non | 100 x (volume_aee - volume_sdes) / volume_sdes |  |
| `marques` | INTEGER | non | Nombre de marques présentes |  |
| `modeles` | INTEGER | non | Nombre de modèles identifiés présents |  |
| `part_top_10_pct` | DOUBLE | non | Part des dix premiers modèles dans le total AEE |  |
| `part_top_20_pct` | DOUBLE | non | Part des vingt premiers modèles dans le total AEE |  |
| `hhi_marques` | DOUBLE | non | Somme des carrés des parts des marques, de 0 à 10 000 |  |

## Références

### ref_correspondance_modeles

Grain : Une ligne par libellé d'origine et règle appliquée. Clé : `id_modele`, `marque_source`, `libelle_source`, `regle_marque`, `regle_modele`. Lignes : 2 874.

Permet de remonter d'un modèle à chaque libellé d'origine et à la règle appliquée.

| Colonne | Type | Vide possible | Description | Référence |
|---|---|---|---|---|
| `id_modele` | INTEGER | non | Modèle | `dim_modele` |
| `marque_source` | VARCHAR | non | Marque telle que publiée |  |
| `libelle_source` | VARCHAR | non | Dénomination commerciale telle que publiée |  |
| `regle_marque` | VARCHAR | non | Ligne de config/marques.csv, ou libelle_nettoye |  |
| `regle_modele` | VARCHAR | non | Règle de config/model_mapping.csv, ou libelle_nettoye |  |
| `premiere_annee` | INTEGER | non | Première année du libellé |  |
| `derniere_annee` | INTEGER | non | Dernière année du libellé |  |
| `volume` | BIGINT | non | Nombre de voitures particulières neuves immatriculées |  |

### ref_controles_qualite

Grain : Une ligne par contrôle. Clé : `controle`. Lignes : 28.

| Colonne | Type | Vide possible | Description | Référence |
|---|---|---|---|---|
| `controle` | VARCHAR | non | Identifiant du contrôle |  |
| `famille` | VARCHAR | non | Structure, métier, historique ou agrégats |  |
| `libelle` | VARCHAR | non | Ce qui est vérifié |  |
| `niveau` | VARCHAR | non | Critique (bloque Gold) ou alerte |  |
| `statut` | VARCHAR | non | Réussi, échoué ou non exécuté |  |
| `mesure` | VARCHAR | non | Résultat observé |  |

## Tables Silver

Ces tables intermédiaires restent locales, dans `data/silver/`.

| Table | Contenu | Grain |
|---|---|---|
| `immatriculations_modeles` | Lignes AEE normalisées, avec libellés d'origine et règles | Année, libellés d'origine, modèle, motorisation |
| `correspondances` | Lien entre libellé d'origine et modèle | Libellé d'origine et règle |
| `immatriculations_geographiques` | Lignes SDES normalisées | Année, département, motorisation, statut de l'utilisateur |
| `marche_mensuel` | Série mensuelle du SDES, en unités | Mois |
| `constructeurs_insee` | Tableau extrait des PDF de l'Insee, en milliers | Constructeur et année |
| `statistiques` | Lignes lues, retenues et répétées | Fichier source |

Les lignes rejetées vont dans `data/quarantine/rejets.csv`, avec leur motif : `categorie_hors_perimetre`, `energie_inconnue`, `annee_hors_periode`, `volume_invalide`, `departement_inconnu` ou `statut_utilisateur_inconnu`. Les documents illisibles sont listés dans `data/quarantine/documents.csv`.
