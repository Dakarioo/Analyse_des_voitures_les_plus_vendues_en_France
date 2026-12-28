"""Declared schema of the gold layer.

It is the single definition of the tables: the database constraints, the export checks and
the data dictionary all derive from it.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Column:
    """A column, its SQL type and its meaning."""

    name: str
    type: str
    description: str
    nullable: bool = False
    references: str | None = None  # referenced table, joined on the column of the same name


@dataclass(frozen=True)
class Table:
    """A gold table and its grain."""

    name: str
    role: str  # dimension, fait, indicateur ou reference
    grain: str
    key: tuple[str, ...]
    columns: tuple[Column, ...]

    @property
    def names(self) -> list[str]:
        return [column.name for column in self.columns]

    def ddl(self) -> str:
        """Return the CREATE TABLE statement with its keys."""
        lines = [f"{c.name} {c.type}{'' if c.nullable else ' NOT NULL'}" for c in self.columns]
        lines.append(f"PRIMARY KEY ({', '.join(self.key)})")
        lines += [
            f"FOREIGN KEY ({c.name}) REFERENCES {c.references} ({c.name})"
            for c in self.columns
            if c.references
        ]
        return f"CREATE TABLE {self.name} ({', '.join(lines)})"


C = Column
YEAR = C("annee", "INTEGER", "Année civile d'immatriculation", references="dim_annee")
SOURCE = C("id_source", "INTEGER", "Source de la mesure", references="dim_source")
ENGINE = C("id_motorisation", "INTEGER", "Motorisation", references="dim_motorisation")
BRAND = C("id_marque", "INTEGER", "Marque", references="dim_marque")
MODEL = C("id_modele", "INTEGER", "Modèle", references="dim_modele")
VOLUME = C("volume", "BIGINT", "Nombre de voitures particulières neuves immatriculées")

INDICATORS = (
    VOLUME,
    C("part_marche_pct", "DOUBLE", "100 x volume / total AEE de l'année"),
    C("rang", "INTEGER", "Rang annuel par volume décroissant ; vide hors classement", True),
    C("part_cumulee_pct", "DOUBLE", "Part cumulée des rangs 1 à n ; vide hors classement", True),
    C("volume_precedent", "BIGINT", "Volume de l'année précédente ; vide la première année", True),
    C("evolution_volume", "BIGINT", "volume - volume_precedent", True),
    C("evolution_pct", "DOUBLE", "100 x evolution_volume / volume_precedent", True),
    C("variation_rang", "INTEGER", "Rang précédent - rang : positif si la place s'améliore", True),
    C(
        "comparaison_fiable",
        "BOOLEAN",
        "Faux si le périmètre de la source a changé depuis l'année précédente",
    ),
)

TABLES: tuple[Table, ...] = (
    Table(
        "dim_annee",
        "dimension",
        "Une ligne par année civile",
        ("annee",),
        (
            C("annee", "INTEGER", "Année civile"),
            C("mois_disponibles", "INTEGER", "Nombre de mois publiés par le SDES"),
            C("annee_complete", "BOOLEAN", "Vrai si les douze mois sont publiés"),
            C("periode_reference", "BOOLEAN", "Vrai dans la période de référence des analyses"),
            C("statut_aee", "VARCHAR", "Définitif, provisoire ou absent, pour les modèles"),
            C("ecart_aee_sdes_pct", "DOUBLE", "Écart du total AEE au total SDES", True),
            C("rupture_perimetre", "BOOLEAN", "Vrai si cet écart varie plus que le seuil fixé"),
            C("periode_homogene", "BOOLEAN", "Vrai depuis la dernière rupture de périmètre"),
        ),
    ),
    Table(
        "dim_date",
        "dimension",
        "Une ligne par jour, du 1er janvier de la première année au 31 décembre de la dernière",
        ("date",),
        (
            C("date", "DATE", "Jour"),
            C("annee", "INTEGER", "Année civile", references="dim_annee"),
            C("trimestre", "INTEGER", "Trimestre, de 1 à 4"),
            C("mois", "INTEGER", "Mois, de 1 à 12"),
            C("nom_mois", "VARCHAR", "Nom du mois ; à trier par la colonne mois"),
            C("annee_mois", "VARCHAR", "Mois au format AAAA-MM"),
        ),
    ),
    Table(
        "dim_marque",
        "dimension",
        "Une ligne par marque commerciale",
        ("id_marque",),
        (
            C("id_marque", "INTEGER", "Clé technique, recalculée à chaque construction"),
            C("marque", "VARCHAR", "Marque commerciale normalisée"),
            C("premiere_annee", "INTEGER", "Première année présente dans les données"),
            C("derniere_annee", "INTEGER", "Dernière année présente dans les données"),
        ),
    ),
    Table(
        "dim_modele",
        "dimension",
        "Une ligne par gamme commerciale au sein d'une marque",
        ("id_modele",),
        (
            C("id_modele", "INTEGER", "Clé technique, recalculée à chaque construction"),
            C("marque", "VARCHAR", "Marque commerciale normalisée"),
            C("modele", "VARCHAR", "Gamme commerciale, générations confondues"),
            C("modele_complet", "VARCHAR", "Marque et modèle, unique : libellé pour les visuels"),
            C("gamme_identifiee", "BOOLEAN", "Faux si la source ne précise pas le modèle"),
            C("libelles_source", "INTEGER", "Nombre de libellés d'origine regroupés"),
            C("premiere_annee", "INTEGER", "Première année présente dans les données"),
            C("derniere_annee", "INTEGER", "Dernière année présente dans les données"),
        ),
    ),
    Table(
        "dim_motorisation",
        "dimension",
        "Une ligne par catégorie de motorisation",
        ("id_motorisation",),
        (
            C("id_motorisation", "INTEGER", "Clé technique"),
            C("motorisation", "VARCHAR", "Catégorie détaillée"),
            C("energie_principale", "VARCHAR", "Regroupement comparable sur toute la période"),
            C("ordre", "INTEGER", "Ordre d'affichage"),
            C("note", "VARCHAR", "Précision de périmètre", True),
        ),
    ),
    Table(
        "dim_geographie",
        "dimension",
        "Une ligne par département, plus une ligne pour les volumes non localisés",
        ("id_geographie",),
        (
            C("id_geographie", "INTEGER", "Clé technique"),
            C("code_departement", "VARCHAR", "Code Insee du département, en texte"),
            C("departement", "VARCHAR", "Nom du département"),
            C("code_region", "VARCHAR", "Code Insee de la région, en texte", True),
            C("region", "VARCHAR", "Nom de la région"),
            C("zone", "VARCHAR", "Métropole, Outre-mer ou Non localisé"),
        ),
    ),
    Table(
        "dim_source",
        "dimension",
        "Une ligne par source",
        ("id_source",),
        (
            C("id_source", "INTEGER", "Clé technique"),
            C("source", "VARCHAR", "Identifiant de la source dans le projet"),
            C("libelle", "VARCHAR", "Intitulé du jeu de données"),
            C("producteur", "VARCHAR", "Organisme producteur"),
            C("licence", "VARCHAR", "Conditions de réutilisation"),
            C("attribution", "VARCHAR", "Mention à faire figurer sous les visuels"),
            C("page", "VARCHAR", "Page de présentation"),
            C("usage", "VARCHAR", "Rôle dans le projet"),
            C(
                "derniere_publication",
                "DATE",
                "Date de publication du fichier le plus récent",
                True,
            ),
            C("date_recuperation", "DATE", "Date de téléchargement du fichier le plus récent"),
        ),
    ),
    Table(
        "fait_immatriculations_modeles",
        "fait",
        "Année x modèle x motorisation, France entière",
        ("annee", "id_modele", "id_motorisation"),
        (YEAR, BRAND, MODEL, ENGINE, SOURCE, VOLUME),
    ),
    Table(
        "fait_immatriculations_geographiques",
        "fait",
        "Année x département x motorisation x statut de l'utilisateur",
        ("annee", "id_geographie", "id_motorisation", "statut_utilisateur"),
        (
            YEAR,
            C("id_geographie", "INTEGER", "Département", references="dim_geographie"),
            ENGINE,
            C("statut_utilisateur", "VARCHAR", "Personne physique, personne morale ou inconnu"),
            SOURCE,
            VOLUME,
        ),
    ),
    Table(
        "fait_marche_mensuel",
        "fait",
        "Une ligne par mois, France entière",
        ("date",),
        (
            C("date", "DATE", "Premier jour du mois", references="dim_date"),
            SOURCE,
            VOLUME,
            C("volume_cvs_cjo", "BIGINT", "Volume corrigé des saisons et des jours ouvrables"),
            C("cumul_annuel", "BIGINT", "Cumul depuis janvier : ne jamais additionner"),
        ),
    ),
    Table(
        "indicateurs_modeles",
        "indicateur",
        "Année x modèle",
        ("annee", "id_modele"),
        (YEAR, MODEL, *INDICATORS),
    ),
    Table(
        "indicateurs_marques",
        "indicateur",
        "Année x marque",
        ("annee", "id_marque"),
        (YEAR, BRAND, *INDICATORS),
    ),
    Table(
        "indicateurs_marche",
        "indicateur",
        "Une ligne par année complète",
        ("annee",),
        (
            YEAR,
            C("volume_sdes", "BIGINT", "Total officiel du marché, source SDES"),
            C("evolution_sdes_pct", "DOUBLE", "Évolution annuelle du total SDES", True),
            C("volume_aee", "BIGINT", "Total de la source par modèle, source AEE"),
            C("ecart_aee_sdes_pct", "DOUBLE", "100 x (volume_aee - volume_sdes) / volume_sdes"),
            C("marques", "INTEGER", "Nombre de marques présentes"),
            C("modeles", "INTEGER", "Nombre de modèles identifiés présents"),
            C("part_top_10_pct", "DOUBLE", "Part des dix premiers modèles dans le total AEE"),
            C("part_top_20_pct", "DOUBLE", "Part des vingt premiers modèles dans le total AEE"),
            C("hhi_marques", "DOUBLE", "Somme des carrés des parts des marques, de 0 à 10 000"),
        ),
    ),
    Table(
        "ref_correspondance_modeles",
        "reference",
        "Une ligne par libellé d'origine et règle appliquée",
        ("id_modele", "marque_source", "libelle_source", "regle_marque", "regle_modele"),
        (
            MODEL,
            C("marque_source", "VARCHAR", "Marque telle que publiée"),
            C("libelle_source", "VARCHAR", "Dénomination commerciale telle que publiée"),
            C("regle_marque", "VARCHAR", "Ligne de config/marques.csv, ou libelle_nettoye"),
            C("regle_modele", "VARCHAR", "Règle de config/model_mapping.csv, ou libelle_nettoye"),
            C("premiere_annee", "INTEGER", "Première année du libellé"),
            C("derniere_annee", "INTEGER", "Dernière année du libellé"),
            VOLUME,
        ),
    ),
    Table(
        "ref_controles_qualite",
        "reference",
        "Une ligne par contrôle",
        ("controle",),
        (
            C("controle", "VARCHAR", "Identifiant du contrôle"),
            C("famille", "VARCHAR", "Structure, métier, historique ou agrégats"),
            C("libelle", "VARCHAR", "Ce qui est vérifié"),
            C("niveau", "VARCHAR", "Critique (bloque Gold) ou alerte"),
            C("statut", "VARCHAR", "Réussi, échoué ou non exécuté"),
            C("mesure", "VARCHAR", "Résultat observé"),
        ),
    ),
)

BY_NAME = {table.name: table for table in TABLES}


def relationships() -> list[tuple[str, str, str]]:
    """List the foreign keys as (table, column, referenced table)."""
    return [(t.name, c.name, c.references) for t in TABLES for c in t.columns if c.references]
