"""Compare les mesures du rapport Power BI à un calcul indépendant en SQL.

Chaque contrôle interroge deux fois la même question : en DAX dans le rapport ouvert dans
Power BI Desktop, et en SQL sur les exports Parquet de la couche Gold. Le SQL repart des tables
de faits et n'utilise ni les mesures ni les tables d'indicateurs.

Prérequis : Windows, Power BI Desktop ouvert sur `powerbi/projet/Analyse_voitures_France.pbip`.

    python powerbi/validation/controler_mesures.py
"""

from __future__ import annotations

import csv
import json
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

import duckdb

ICI = Path(__file__).resolve().parent
EXPORTS = ICI.parents[1] / "data" / "exports" / "powerbi"
SORTIE = ICI / "controles_mesures.csv"
TOLERANCE = 1e-6

SDES = "SDES, Rsvero"
AEE = "AEE"
REFERENCE = "TREATAS ( { TRUE () }, dim_annee[periode_reference] )"

# Vues de travail. Les regroupements de motorisations sont réécrits ici, à partir des libellés
# Gold, pour ne pas dépendre de ceux que calcule Power Query.
VUES = """
CREATE VIEW an AS SELECT * FROM '{d}/dim_annee.parquet';
CREATE VIEW geo AS SELECT * FROM '{d}/dim_geographie.parquet';
CREATE VIEW mois AS
    SELECT year(date) AS annee, month(date) AS mois, volume FROM '{d}/fait_marche_mensuel.parquet';
CREATE VIEW moto AS
    SELECT *,
        CASE WHEN motorisation IN ('Essence hybride non rechargeable',
                                   'Diesel hybride non rechargeable')
             THEN 'Hybride non rechargeable' ELSE motorisation END AS groupe,
        motorisation IN ('Essence thermique', 'Diesel thermique') AS thermique,
        motorisation IN ('Essence hybride non rechargeable', 'Diesel hybride non rechargeable',
                         'Hybride rechargeable') AS hybride,
        energie_principale = 'Diesel' AS diesel,
        motorisation = 'Électrique et hydrogène' AS electrique
    FROM '{d}/dim_motorisation.parquet';
CREATE VIEW g AS
    SELECT f.annee, f.statut_utilisateur, f.volume, geo.departement, geo.code_departement,
           geo.region, geo.zone, moto.groupe, moto.thermique, moto.hybride, moto.diesel,
           moto.electrique
    FROM '{d}/fait_immatriculations_geographiques.parquet' f
    JOIN geo USING (id_geographie) JOIN moto USING (id_motorisation);
CREATE VIEW a AS
    SELECT f.annee, f.volume, q.marque, d.modele_complet, d.gamme_identifiee,
           moto.energie_principale
    FROM '{d}/fait_immatriculations_modeles.parquet' f
    JOIN '{d}/dim_marque.parquet' q USING (id_marque)
    JOIN '{d}/dim_modele.parquet' d USING (id_modele)
    JOIN moto USING (id_motorisation);
CREATE VIEW parts AS
    SELECT annee, sum(volume) AS total,
           sum(volume) FILTER (electrique) / sum(volume) AS elec,
           sum(volume) FILTER (electrique) AS n_elec,
           sum(volume) FILTER (hybride) / sum(volume) AS hybride,
           sum(volume) FILTER (diesel) / sum(volume) AS diesel,
           sum(volume) FILTER (thermique) / sum(volume) AS thermique
    FROM g WHERE annee BETWEEN 2011 AND 2025 GROUP BY annee;
CREATE VIEW dep AS
    SELECT annee, departement, sum(volume) AS volume,
           coalesce(sum(volume) FILTER (electrique), 0) / sum(volume) AS part
    FROM g WHERE code_departement <> '00' AND annee BETWEEN 2011 AND 2025
    GROUP BY annee, departement;
"""


@dataclass(frozen=True)
class Controle:
    """Une question posée en DAX et en SQL ; les colonnes `cles` viennent en premier."""

    code: str
    page: str
    visuel: str
    source: str
    filtres: str
    periode: str
    mesures: tuple[str, ...]
    dax: str
    sql: str
    cles: int = 1
    repere: tuple | None = None


def mesures_dax(noms: tuple[str, ...]) -> str:
    return ", ".join(f'"m{i}", [{nom}]' for i, nom in enumerate(noms))


def grille(cles: str, noms: tuple[str, ...], *filtres: str) -> str:
    """Requête équivalente à celle d'un visuel : clés, filtres, mesures."""
    morceaux = [cles, *filtres, mesures_dax(noms)]
    return f"EVALUATE SUMMARIZECOLUMNS ( {', '.join(morceaux)} )"


def egal(colonne: str, valeur: str | int | bool) -> str:
    if isinstance(valeur, bool):
        texte = "TRUE ()" if valeur else "FALSE ()"
    else:
        texte = str(valeur) if isinstance(valeur, int) else f'"{valeur}"'
    return f"TREATAS ( {{ {texte} }}, {colonne} )"


def sql_classement(cle: str, condition: str = "TRUE", classable: str = "TRUE") -> str:
    """Volume, part du total, rang, variation comparable et places gagnées, par année.

    La condition s'applique aussi au dénominateur, comme un filtre d'énergie dans le rapport.
    """
    return f"""
    WITH v AS (SELECT annee, {cle} AS cle, sum(volume) AS v FROM a
               WHERE {condition} AND {classable} GROUP BY ALL),
         t AS (SELECT annee, sum(volume) AS t FROM a WHERE {condition} GROUP BY annee),
         r AS (SELECT *, rank() OVER (PARTITION BY annee ORDER BY v DESC) AS rang FROM v)
    SELECT r.annee, r.cle, r.v, r.v / t.t, r.rang,
           CASE WHEN NOT an.rupture_perimetre THEN (r.v - p.v) / p.v END, p.rang - r.rang
    FROM r JOIN t USING (annee) JOIN an USING (annee)
    LEFT JOIN r p ON p.annee = r.annee - 1 AND p.cle = r.cle
    """


def sql_comparateur(modele_a: str, modele_b: str) -> str:
    base = sql_classement("modele_complet", classable="gamme_identifiee")
    return f"""
    WITH c AS (SELECT * FROM ({base}) AS s(annee, cle, v, part, rang, variation, places))
    SELECT an.annee, x.v, x.part, x.rang, y.v, y.part, y.rang, x.v - y.v
    FROM an LEFT JOIN c x ON x.annee = an.annee AND x.cle = '{modele_a}'
            LEFT JOIN c y ON y.annee = an.annee AND y.cle = '{modele_b}'
    WHERE an.periode_homogene AND an.annee BETWEEN 2020 AND 2025
    """


def controles() -> list[Controle]:
    annee, marque = "dim_annee[annee]", "dim_marque[marque]"
    modele, departement = "dim_modele[modele_complet]", "dim_geographie[departement]"
    region = "dim_geographie[region]"
    statut = "fait_immatriculations_geographiques[statut_utilisateur]"
    groupe = "dim_motorisation[groupe_motorisation]"
    energie = "dim_motorisation[energie_principale]"
    localise = (
        "FILTER ( ALL ( dim_geographie[code_departement] ),"
        ' dim_geographie[code_departement] <> "00" )'
    )
    liste: list[Controle] = []

    def ajoute(*champs, **options) -> None:
        liste.append(Controle(*champs, **options))

    noms = (
        "Immatriculations marché",
        "Immatriculations marché N-1",
        "Variation marché (volume)",
        "Variation marché %",
        "Variation marché depuis 2019 %",
    )
    ajoute(
        "M01", "1 et 3", "Courbe nationale, variation annuelle, carte du volume", SDES,
        "aucun", "2011-2025", noms, grille(annee, noms, REFERENCE),
        """SELECT annee, total, lag(total) OVER w, total - lag(total) OVER w,
                  total / lag(total) OVER w - 1,
                  total / (SELECT total FROM parts WHERE annee = 2019) - 1
           FROM parts WINDOW w AS (ORDER BY annee)""",
        repere=(2025,),
    )  # fmt: skip
    noms = ("Rupture du marché", "Point repère du marché")
    ajoute(
        "M02", "1 et 3", "Points repères des courbes nationales", SDES,
        "aucun", "2011-2025", noms, grille(annee, noms, REFERENCE),
        """WITH v AS (SELECT annee, total, total / lag(total) OVER (ORDER BY annee) - 1 AS e
                      FROM parts)
           SELECT annee, CASE WHEN abs(e) >= 0.1 THEN total END,
                  CASE WHEN annee = 2025 OR total IN ((SELECT max(total) FROM parts),
                                                      (SELECT min(total) FROM parts))
                       THEN total END FROM v""",
        repere=(2020,),
    )  # fmt: skip
    noms = (
        "Part électrique",
        "Immatriculations électriques",
        "Part électrique N-1",
        "Variation part électrique (points)",
        "Progression électrique %",
        "Part hybride",
        "Part diesel",
        "Part thermique",
    )
    ajoute(
        "M03", "1, 3 et 4", "Part de l'électrique, constat, courbe par acheteur", SDES,
        "aucun", "2011-2025", noms, grille(annee, noms, REFERENCE),
        """SELECT annee, elec, n_elec, lag(elec) OVER w, 100 * (elec - lag(elec) OVER w),
                  n_elec / lag(n_elec) OVER w - 1, hybride, diesel, thermique
           FROM parts WINDOW w AS (ORDER BY annee)""",
        repere=(2025,),
    )  # fmt: skip
    noms = (
        "Immatriculations marché",
        "Part de la motorisation",
        "Part de la motorisation N-1",
        "Variation de part (points)",
    )
    ajoute(
        "M04", "1 et 4", "Répartition et évolution des motorisations", SDES,
        "aucun", "2011-2025", noms, grille(f"{annee}, {groupe}", noms, REFERENCE),
        """WITH v AS (SELECT annee, groupe, sum(volume) AS v FROM g
                      WHERE annee >= 2011 GROUP BY ALL),
                p AS (SELECT v.*, v.v / parts.total AS p FROM v JOIN parts USING (annee))
           SELECT p.annee, p.groupe, p.v, p.p, n.p, 100 * (p.p - n.p) FROM p
           LEFT JOIN p n ON n.annee = p.annee - 1 AND n.groupe = p.groupe""",
        cles=2, repere=(2025, "Électrique et hydrogène"),
    )  # fmt: skip
    noms = (
        "Immatriculations mensuelles",
        "Cumul depuis janvier",
        "Cumul N-1 à période comparable",
        "Variation à période comparable %",
    )
    ajoute(
        "M05", "1", "Immatriculations par mois", SDES,
        "aucun", "janvier 2010 à novembre 2026", noms,
        grille("dim_date[annee], dim_date[mois]", noms),
        """WITH c AS (SELECT annee, mois, volume,
                             sum(volume) OVER (PARTITION BY annee ORDER BY mois) AS cumul FROM mois)
           SELECT c.annee, c.mois, c.volume, c.cumul, p.cumul, c.cumul / p.cumul - 1
           FROM c LEFT JOIN c p ON p.annee = c.annee - 1 AND p.mois = c.mois""",
        cles=2, repere=(2026, 11),
    )  # fmt: skip
    noms = ("Immatriculations mensuelles récentes",)
    ajoute(
        "M08", "1", "Comparaison mensuelle des deux dernières années", SDES,
        "aucun", "janvier 2025 à novembre 2026", noms,
        grille(f"{annee}, dim_date[mois]", noms),
        "SELECT annee, mois, volume FROM mois WHERE annee >= 2025", cles=2, repere=(2026, 11),
    )  # fmt: skip
    noms = (
        "Cumul de l'année en cours",
        "Variation de l'année en cours %",
        "Dernière année publiée",
    )
    ajoute(
        "M06", "1", "Carte du cumul 2026", SDES,
        "année 2025 choisie dans la page", "janvier à novembre 2026", noms,
        grille(annee, noms, egal(annee, 2025)),
        """WITH c AS (SELECT annee, sum(volume) AS v FROM mois WHERE mois <= 11 GROUP BY annee)
           SELECT 2025, (SELECT v FROM c WHERE annee = 2026),
                  (SELECT v FROM c WHERE annee = 2026)
                  / (SELECT v FROM c WHERE annee = 2025) - 1,
                  (SELECT max(annee) FROM mois)""",
        repere=(2025,),
    )  # fmt: skip
    noms = ("Immatriculations mensuelles", "Immatriculations marché")
    ajoute(
        "M07", "1", "Somme des mois et total annuel", SDES,
        "aucun", "2011-2025", noms, grille(annee, noms, REFERENCE),
        """SELECT annee, m, total FROM parts
           JOIN (SELECT annee, sum(volume) AS m FROM mois GROUP BY annee) USING (annee)""",
        repere=(2025,),
    )  # fmt: skip

    noms = (
        "Immatriculations modèles",
        "Part de marché",
        "Rang marque",
        "Variation comparable %",
        "Variation du rang marque",
    )
    ajoute(
        "C01", "1, 2 et 3", "Classement des marques, parts depuis 2011", AEE,
        "aucun", "2010-2025, toutes marques", noms, grille(f"{annee}, {marque}", noms),
        sql_classement("marque"), cles=2, repere=(2025, "Renault"),
    )  # fmt: skip
    noms = (
        "Nombre de marques",
        "Nombre de modèles",
        "Part du Top 10",
        "Part du Top 20",
        "Indice de concentration des marques",
        "Premier modèle",
        "Première marque",
        "Écart AEE / SDES %",
        "Total AEE",
    )
    ajoute(
        "C02", "1, 3 et méthode", "Cartes des marques et des modèles, écart entre sources", AEE,
        "aucun", "2011-2025", noms, grille(annee, noms, REFERENCE),
        """WITH d AS (SELECT annee, modele_complet, sum(volume) AS v,
                       row_number() OVER (PARTITION BY annee
                                          ORDER BY sum(volume) DESC, modele_complet) AS n
                      FROM a WHERE gamme_identifiee GROUP BY annee, modele_complet),
                q AS (SELECT annee, marque, sum(volume) AS v,
                             row_number() OVER (PARTITION BY annee ORDER BY sum(volume) DESC) AS n
                      FROM a GROUP BY annee, marque),
                t AS (SELECT annee, sum(volume) AS t FROM a GROUP BY annee),
                dd AS (SELECT annee, count(*) AS nb, sum(v) FILTER (n <= 10) AS v10,
                              sum(v) FILTER (n <= 20) AS v20,
                              max(modele_complet) FILTER (n = 1) AS premier FROM d GROUP BY annee),
                qq AS (SELECT annee, count(*) AS nb, sum((100 * v / t) ** 2) AS hhi,
                              max(marque) FILTER (n = 1) AS premiere
                       FROM q JOIN t USING (annee) GROUP BY annee)
           SELECT annee, qq.nb, dd.nb, v10 / t, v20 / t, hhi, premier, premiere, t / total - 1, t
           FROM t JOIN dd USING (annee) JOIN qq USING (annee) JOIN parts USING (annee)""",
        repere=(2025,),
    )  # fmt: skip
    noms = (
        "Immatriculations classées",
        "Part de marché",
        "Rang modèle",
        "Variation comparable %",
        "Variation du rang",
    )
    ajoute(
        "D01", "2 et 3", "Classement des modèles, tableau détaillé, matrice des rangs", AEE,
        "modèles identifiés", "2010-2025, tous modèles", noms,
        grille(f"{annee}, {modele}", noms, egal("dim_modele[gamme_identifiee]", True)),
        sql_classement("modele_complet", classable="gamme_identifiee"),
        cles=2, repere=(2025, "Renault Clio"),
    )  # fmt: skip
    ajoute(
        "D02", "2", "Classement des modèles filtré par énergie", AEE,
        "énergie = Électrique et hydrogène", "2010-2025", noms,
        grille(f"{annee}, {modele}", noms, egal("dim_modele[gamme_identifiee]", True),
               egal(energie, "Électrique et hydrogène")),
        sql_classement("modele_complet", "energie_principale = 'Électrique et hydrogène'",
                       "gamme_identifiee"),
        cles=2, repere=(2025, "Renault 5 E-Tech Electric"),
    )  # fmt: skip
    ajoute(
        "D03", "2", "Classement des modèles filtré par marque", AEE,
        "marque = Peugeot", "2010-2025", noms,
        grille(f"{annee}, {modele}", noms, egal("dim_modele[gamme_identifiee]", True),
               egal(marque, "Peugeot")),
        f"""SELECT * FROM ({sql_classement("modele_complet", classable="gamme_identifiee")})
                AS s(annee, cle, v, part, rang, variation, places)
            WHERE cle IN (SELECT modele_complet FROM a WHERE marque = 'Peugeot')""",
        cles=2, repere=(2025, "Peugeot 208"),
    )  # fmt: skip
    noms = ("Contribution à la variation du marché", "Variation modèles (volume)")
    ajoute(
        "D04", "2", "Contribution des marques à la variation du total", AEE,
        "aucun", "2011-2025", noms, grille(f"{annee}, {marque}", noms, REFERENCE),
        """WITH v AS (SELECT annee, marque, sum(volume) AS v FROM a GROUP BY ALL),
                t AS (SELECT annee, sum(volume) AS t FROM a GROUP BY annee)
           SELECT v.annee, v.marque, 100 * (v.v - p.v) / t.t, v.v - p.v
           FROM v JOIN v p ON p.annee = v.annee - 1 AND p.marque = v.marque
           JOIN t ON t.annee = v.annee - 1 WHERE v.annee >= 2011""",
        cles=2, repere=(2025, "Renault"),
    )  # fmt: skip

    noms = ("Immatriculations modèles N-1", "Variation modèles %")
    ajoute(
        "D05", "2", "Volume de l'année précédente et variation brute", AEE,
        "aucun", "2011-2025, toutes marques", noms, grille(f"{annee}, {marque}", noms, REFERENCE),
        """WITH v AS (SELECT annee, marque, sum(volume) AS v FROM a GROUP BY annee, marque)
           SELECT p.annee + 1, p.marque, p.v, v.v / p.v - 1
           FROM v p LEFT JOIN v ON v.annee = p.annee + 1 AND v.marque = p.marque
           WHERE p.annee BETWEEN 2010 AND 2024""",
        cles=2, repere=(2025, "Renault"),
    )  # fmt: skip

    noms = (
        "Modèle A",
        "Part modèle A",
        "Rang modèle A",
        "Modèle B",
        "Part modèle B",
        "Rang modèle B",
        "Écart A - B",
    )
    couples = (
        ("Renault Clio", "Peugeot 208"),
        ("Dacia Sandero", "Citroën C3"),
        ("Renault 5 E-Tech Electric", "Tesla Model Y"),
    )
    for i, (modele_a, modele_b) in enumerate(couples, 1):
        ajoute(
            f"K0{i}", "2", "Comparateur de deux modèles", AEE,
            f"A = {modele_a}, B = {modele_b}", "2020-2025", noms,
            grille(annee, noms, egal("dim_annee[periode_homogene]", True),
                   egal("comparateur_modele_a[modele_complet]", modele_a),
                   egal("comparateur_modele_b[modele_complet]", modele_b)),
            sql_comparateur(modele_a, modele_b), repere=(2025,),
        )  # fmt: skip

    noms = (
        "Moyenne annuelle marché",
        "Part diesel",
        "Part hybride",
        "Part électrique",
        "Part du Top 10",
    )
    ajoute(
        "H01", "3", "Avant et après 2020", f"{SDES} et {AEE}",
        "aucun", "2011-2019 et 2020-2025", noms,
        grille("dim_annee[periode_comparee]", noms, REFERENCE),
        """WITH p AS (SELECT if(annee < 2020, '2011-2019', '2020-2025') AS periode, *
                      FROM g WHERE annee BETWEEN 2011 AND 2025),
                s AS (SELECT periode, sum(volume) / count(DISTINCT annee) AS moyenne,
                             sum(volume) FILTER (diesel) / sum(volume) AS diesel,
                             sum(volume) FILTER (hybride) / sum(volume) AS hybride,
                             sum(volume) FILTER (electrique) / sum(volume) AS elec
                      FROM p GROUP BY periode),
                b AS (SELECT if(annee < 2020, '2011-2019', '2020-2025') AS periode, *
                      FROM a WHERE annee BETWEEN 2011 AND 2025),
                d AS (SELECT periode, sum(volume) AS v,
                             row_number() OVER (PARTITION BY periode ORDER BY sum(volume) DESC) AS n
                      FROM b WHERE gamme_identifiee GROUP BY periode, modele_complet)
           SELECT periode, moyenne, diesel, hybride, elec,
                  (SELECT sum(v) FROM d WHERE d.periode = s.periode AND n <= 10)
                  / (SELECT sum(volume) FROM b WHERE b.periode = s.periode) FROM s""",
        repere=("2020-2025",),
    )  # fmt: skip

    noms = (
        "Immatriculations marché",
        "Part électrique",
        "Variation part électrique (points)",
        "Rang départemental de la part électrique",
        "Part nationale du territoire",
        "Écart à la part électrique nationale",
    )
    ajoute(
        "T01", "4", "Carte et classement des départements", SDES,
        "101 départements", "2011-2025", noms,
        grille(f"{annee}, {departement}", noms, REFERENCE, localise),
        """WITH r AS (SELECT *, rank() OVER (PARTITION BY annee ORDER BY part DESC) AS rang
                      FROM dep)
           SELECT r.annee, r.departement, r.volume, r.part, 100 * (r.part - p.part), r.rang,
                  r.volume / parts.total, 100 * (r.part - parts.elec)
           FROM r JOIN parts USING (annee)
           LEFT JOIN r p ON p.annee = r.annee - 1 AND p.departement = r.departement""",
        cles=2, repere=(2025, "Hauts-de-Seine"),
    )  # fmt: skip
    noms = ("Classe de la carte",)
    ajoute(
        "T02", "4", "Classes de la carte", SDES,
        "101 départements", "2019 et 2025", noms,
        grille(f"{annee}, {departement}", noms, localise,
               f"TREATAS ( {{ 2019, 2025 }}, {annee} )"),
        """WITH q AS (SELECT annee, quantile_cont(part, [0.2, 0.4, 0.6, 0.8]) AS q
                      FROM dep GROUP BY annee)
           SELECT annee, departement,
                  1 + (part > q[1])::INT + (part > q[2])::INT + (part > q[3])::INT
                    + (part > q[4])::INT
           FROM dep JOIN q USING (annee) WHERE annee IN (2019, 2025)""",
        cles=2, repere=(2025, "Hauts-de-Seine"),
    )  # fmt: skip
    noms = ("Borne de classe",)
    ajoute(
        "T03", "4", "Bornes affichées dans la légende", SDES,
        "101 départements, année = 2025", "2025", noms,
        grille("classe_carte[classe]", noms, egal(annee, 2025)),
        """WITH d AS (SELECT part FROM dep WHERE annee = 2025)
           SELECT 1, quantile_cont(part, 0.2) FROM d UNION ALL
           SELECT 2, quantile_cont(part, 0.4) FROM d UNION ALL
           SELECT 3, quantile_cont(part, 0.6) FROM d UNION ALL
           SELECT 4, quantile_cont(part, 0.8) FROM d UNION ALL
           SELECT 5, max(part) FROM d""",
        repere=(1,),
    )  # fmt: skip
    noms = ("Part thermique", "Part hybride", "Part électrique")
    sql_region = """SELECT region, coalesce(sum(volume) FILTER (thermique), 0) / sum(volume),
                           coalesce(sum(volume) FILTER (hybride), 0) / sum(volume),
                           coalesce(sum(volume) FILTER (electrique), 0) / sum(volume)
                    FROM g WHERE annee = 2025 AND code_departement <> '00' {filtre}
                    GROUP BY region"""
    ajoute(
        "T04", "4", "Motorisations par région", SDES,
        "année = 2025", "2025", noms, grille(region, noms, localise, egal(annee, 2025)),
        sql_region.format(filtre=""), repere=("Provence-Alpes-Côte d'Azur",),
    )  # fmt: skip
    ajoute(
        "T05", "4", "Motorisations par région, filtrées par acheteur", SDES,
        "année = 2025, acheteur = Personne physique", "2025", noms,
        grille(region, noms, localise, egal(annee, 2025), egal(statut, "Personne physique")),
        sql_region.format(filtre="AND statut_utilisateur = 'Personne physique'"),
        repere=("Bretagne",),
    )  # fmt: skip
    noms = ("Part de la motorisation", "Immatriculations marché")
    ajoute(
        "T06", "4", "Évolution des motorisations, filtrée par région", SDES,
        "région = Bretagne", "2011-2025", noms,
        grille(f"{annee}, {groupe}", noms, REFERENCE, egal(region, "Bretagne")),
        """SELECT annee, groupe, sum(volume) / sum(sum(volume)) OVER (PARTITION BY annee),
                  sum(volume) FROM g
           WHERE region = 'Bretagne' AND annee BETWEEN 2011 AND 2025 GROUP BY annee, groupe""",
        cles=2, repere=(2025, "Électrique et hydrogène"),
    )  # fmt: skip
    noms = ("Part du type d'acheteur", "Immatriculations marché")
    ajoute(
        "T07", "4", "Répartition par type d'acheteur", SDES,
        "aucun", "2011-2025", noms, grille(f"{annee}, {statut}", noms, REFERENCE),
        """SELECT annee, statut_utilisateur,
                  sum(volume) / sum(sum(volume)) OVER (PARTITION BY annee), sum(volume)
           FROM g WHERE annee BETWEEN 2011 AND 2025 GROUP BY annee, statut_utilisateur""",
        cles=2, repere=(2025, "Personne morale"),
    )  # fmt: skip
    noms = ("Part électrique, personnes physiques", "Part électrique, personnes morales")
    ajoute(
        "T08", "4", "Part de l'électrique selon l'acheteur", SDES,
        "aucun", "2011-2025", noms, grille(annee, noms, REFERENCE),
        """SELECT annee,
                  sum(volume) FILTER (electrique AND statut_utilisateur = 'Personne physique')
                  / sum(volume) FILTER (statut_utilisateur = 'Personne physique'),
                  sum(volume) FILTER (electrique AND statut_utilisateur = 'Personne morale')
                  / sum(volume) FILTER (statut_utilisateur = 'Personne morale')
           FROM g WHERE annee BETWEEN 2011 AND 2025 GROUP BY annee""",
        repere=(2025,),
    )  # fmt: skip
    return liste + controles_modele()


def controles_modele() -> list[Controle]:
    """Chargement complet des tables et intégrité des relations."""
    tables = sorted(p.stem for p in EXPORTS.glob("*.parquet"))
    lignes_dax = ", ".join(f'( "{t}", COUNTROWS ( {t} ) )' for t in tables)
    lignes_sql = " UNION ALL ".join(
        f"SELECT '{t}', count(*) FROM '{(EXPORTS / t).as_posix()}.parquet'" for t in tables
    )
    liens = (
        ("fait_immatriculations_modeles", "dim_annee[annee]"),
        ("fait_immatriculations_modeles", "dim_marque[id_marque]"),
        ("fait_immatriculations_modeles", "dim_modele[id_modele]"),
        ("fait_immatriculations_modeles", "dim_motorisation[id_motorisation]"),
        ("fait_immatriculations_modeles", "dim_source[id_source]"),
        ("fait_immatriculations_geographiques", "dim_annee[annee]"),
        ("fait_immatriculations_geographiques", "dim_geographie[id_geographie]"),
        ("fait_immatriculations_geographiques", "dim_motorisation[id_motorisation]"),
        ("fait_immatriculations_geographiques", "dim_source[id_source]"),
        ("fait_marche_mensuel", "dim_date[date]"),
        ("fait_marche_mensuel", "dim_source[id_source]"),
        ("dim_date", "dim_annee[annee]"),
    )
    orphelins = ", ".join(
        f'( "{fait} vers {cle}",'
        f" COUNTROWS ( FILTER ( {fait}, ISBLANK ( RELATED ( {cle} ) ) ) ) + 0 )"
        for fait, cle in liens
    )
    attendus = " UNION ALL ".join(f"SELECT '{fait} vers {cle}', 0" for fait, cle in liens)
    return [
        Controle(
            "R01", "modèle", "Nombre de lignes chargées par table", "Gold", "aucun", "toutes",
            ("Lignes",), f"EVALUATE {{ {lignes_dax} }}", lignes_sql,
            repere=("fait_immatriculations_geographiques",),
        ),
        Controle(
            "R02", "modèle", "Lignes sans correspondance dans la dimension", "Gold", "aucun",
            "toutes", ("Lignes orphelines",), f"EVALUATE {{ {orphelins} }}", attendus,
            repere=("fait_immatriculations_modeles vers dim_modele[id_modele]",),
        ),
    ]  # fmt: skip


def interroger(requetes: dict[str, str]) -> dict:
    """Exécute les requêtes DAX sur le rapport ouvert, sans rien modifier."""
    with tempfile.TemporaryDirectory() as dossier:
        fichier = Path(dossier) / "requetes.json"
        fichier.write_text(json.dumps(requetes, ensure_ascii=False), encoding="utf-8")
        commande = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File"]
        commande += [str(ICI / "Interroger-Modele.ps1"), "-Fichier", str(fichier)]
        sortie = subprocess.run(commande, capture_output=True, timeout=300, check=False)  # noqa: S603
    if sortie.returncode:
        sys.exit(sortie.stderr.decode("utf-8", "replace"))
    return json.loads(sortie.stdout.decode("utf-8-sig"))


def indexer(lignes: list, cles: int) -> dict[tuple, tuple]:
    return {tuple(ligne[:cles]): tuple(ligne[cles:]) for ligne in lignes}


def ecart(attendu, obtenu) -> float:
    """Écart absolu entre deux nombres ; 0 ou infini pour un texte ou une valeur vide."""
    if attendu is None or obtenu is None or isinstance(attendu, str):
        return 0.0 if attendu == obtenu else float("inf")
    return abs(float(attendu) - float(obtenu))


def comparer(controle: Controle, attendu: dict, obtenu: dict) -> list[dict]:
    """Une ligne de résultat par mesure, sur l'ensemble des clés des deux côtés."""
    vide = (None,) * len(controle.mesures)
    toutes = attendu.keys() | obtenu.keys()
    resultats = []
    for i, mesure in enumerate(controle.mesures):
        couples = {c: (attendu.get(c, vide)[i], obtenu.get(c, vide)[i]) for c in toutes}
        renseignes = {c: v for c, v in couples.items() if v != (None, None)}
        pire = max(renseignes, key=lambda c: ecart(*renseignes[c]), default=None)
        maximum = ecart(*renseignes[pire]) if pire else float("inf")
        conforme = maximum <= TOLERANCE
        repere = controle.repere if conforme else pire
        valeurs = couples.get(repere, (None, None))
        resultats.append(
            {
                "controle": controle.code,
                "page": controle.page,
                "visuel": controle.visuel,
                "mesure": mesure,
                "source": controle.source,
                "filtres": controle.filtres,
                "periode": controle.periode,
                "valeurs_comparees": len(renseignes),
                "ecart_maximal": f"{maximum:.1e}" if maximum else "0",
                "repere": " / ".join(str(c) for c in repere or ()),
                "valeur_attendue": affiche(valeurs[0]),
                "valeur_power_bi": affiche(valeurs[1]),
                "statut": "Conforme" if conforme else "Écart",
            }
        )
    return resultats


def affiche(valeur) -> str:
    if valeur is None:
        return "vide"
    if isinstance(valeur, str):
        return valeur
    nombre = round(float(valeur), 6)
    return str(int(nombre)) if nombre == int(nombre) else str(nombre)


def main() -> int:
    connexion = duckdb.connect()
    for requete in VUES.replace("{d}", EXPORTS.as_posix()).split(";\n"):
        if requete.strip():
            connexion.execute(requete)
    liste = controles()
    reponses = interroger({c.code: c.dax for c in liste})
    lignes = []
    for controle in liste:
        reponse = reponses[controle.code]
        if "erreur" in reponse:
            sys.exit(f"{controle.code} : {reponse['erreur']}")
        obtenu = indexer([list(x.values()) for x in reponse["lignes"]], controle.cles)
        attendu = indexer(connexion.execute(controle.sql).fetchall(), controle.cles)
        resultats = comparer(controle, attendu, obtenu)
        lignes += resultats
        faux = sum(r["statut"] != "Conforme" for r in resultats)
        etat = f"{faux} écart(s)" if faux else "conforme"
        print(f"{controle.code} {controle.visuel} : {etat} ({reponse['duree_ms']} ms)")
    with SORTIE.open("w", encoding="utf-8", newline="") as fichier:
        ecrivain = csv.DictWriter(fichier, lignes[0].keys(), lineterminator="\n")
        ecrivain.writeheader()
        ecrivain.writerows(lignes)
    ecarts = [r for r in lignes if r["statut"] != "Conforme"]
    for r in ecarts:
        print("ÉCART", r["controle"], r["mesure"], r["repere"], r["valeur_attendue"],
              r["valeur_power_bi"])  # fmt: skip
    total = sum(r["valeurs_comparees"] for r in lignes)
    print(f"{len(lignes)} comparaisons de mesures, {total} valeurs, {len(ecarts)} écart(s)")
    return 1 if ecarts else 0


if __name__ == "__main__":
    sys.exit(main())
