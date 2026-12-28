"""Extraction of the two SDES files: yearly by municipality, and monthly for France."""

from __future__ import annotations

import csv
import re
from pathlib import Path

import duckdb
import pandas as pd

from src.extraction.aee import SchemaError
from src.transformation.numbers import parse_number

DIMENSIONS = ("COMMUNE_CODE", "COMMUNE_NOM", "CARBURANT", "STATUT_UTILISATEUR", "GROUPE")
MONTH_ROW = re.compile(r"\d{4}_\d{2}")


def extract_yearly(path: Path, years: range) -> tuple[pd.DataFrame, dict[str, int]]:
    """Return new cars (group VP) by year, department, energy and user status.

    The file has one column per year. Vans, trucks, buses and two-wheelers share it: they
    are excluded here, and counted so that nothing disappears unnoticed.
    """
    with path.open(encoding="utf-8-sig", newline="") as handle:
        header = next(csv.reader(handle, delimiter=";"))
    columns = [f"IMMAT_{year}" for year in years]
    if missing := {*DIMENSIONS, *columns} - set(header):
        raise SchemaError(f"{path.name} : colonnes absentes {sorted(missing)}")

    with duckdb.connect() as db:
        db.execute(
            "CREATE TEMP TABLE brut AS SELECT * FROM "
            "read_csv(?, delim=';', header=true, all_varchar=true, quote='\"')",
            [str(path)],
        )
        total, cars, invalid = db.execute(
            "SELECT count(*), count(*) FILTER (GROUPE = 'VP'), count(*) FILTER (GROUPE = 'VP' "
            f"AND ({' OR '.join(f'TRY_CAST({c} AS BIGINT) IS NULL' for c in columns)})) FROM brut"
        ).fetchall()[0]
        duplicated = db.execute(
            "SELECT count(*) - count(DISTINCT (COMMUNE_CODE, CARBURANT, STATUT_UTILISATEUR)) "
            "FROM brut WHERE GROUPE = 'VP'"
        ).fetchall()[0][0]
        table = db.execute(
            f"""
            WITH long AS (
                UNPIVOT (SELECT COMMUNE_CODE, CARBURANT, STATUT_UTILISATEUR,
                                {", ".join(columns)} FROM brut WHERE GROUPE = 'VP')
                ON {", ".join(columns)} INTO NAME colonne VALUE texte
            )
            SELECT CAST(right(colonne, 4) AS INTEGER) AS annee,
                   CASE WHEN COMMUNE_CODE LIKE '97%' THEN left(COMMUNE_CODE, 3)
                        ELSE left(COMMUNE_CODE, 2) END AS code_departement_source,
                   CARBURANT AS energie_source,
                   STATUT_UTILISATEUR AS statut_utilisateur_source,
                   sum(TRY_CAST(texte AS BIGINT)) AS volume
            FROM long GROUP BY ALL ORDER BY ALL
            """
        ).df()
    stats = {
        "lignes_collectees": total,
        "lignes_vp": cars,
        "lignes_illisibles": invalid,
        "lignes_doublons": duplicated,
    }
    return table, stats


def extract_monthly(path: Path) -> pd.DataFrame:
    """Return the monthly series, converted from thousands to units."""
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.reader(handle, delimiter=";"))
    head = " ".join(" ".join(row) for row in rows[:5]).casefold()
    if "donnees brutes (en milliers)" not in head or "cvs-cjo" not in head:
        raise SchemaError(f"{path.name} : en-tête inattendu, unité ou séries non reconnues")
    data = [
        (
            row[0].replace("_", "-"),
            round(1000 * (parse_number(row[1]) or 0)),
            round(1000 * (parse_number(row[2]) or 0)),
        )
        for row in rows
        if row and MONTH_ROW.fullmatch(row[0])
    ]
    if not data:
        raise SchemaError(f"{path.name} : aucune ligne mensuelle")
    return pd.DataFrame(data, columns=["mois", "volume_brut", "volume_cvs_cjo"])
