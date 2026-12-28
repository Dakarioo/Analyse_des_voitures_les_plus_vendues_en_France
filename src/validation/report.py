"""Human-readable quality report, generated from the results of the checks."""

from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

from src.ingestion.manifest import Manifest
from src.transformation.silver import Silver
from src.utils.config import Config
from src.validation.checks import CRITICAL, FAILED, PASSED, SKIPPED

NAME = "RAPPORT_QUALITE.md"


def number(value: float) -> str:
    """Write an integer with French thousands separators."""
    return f"{int(value):,}".replace(",", " ")


def decimal(value: float, digits: int = 2) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


def table(head: Iterable[str], rows: Iterable[Iterable[object]]) -> list[str]:
    """Render a Markdown table."""
    names = list(head)
    lines = [f"| {' | '.join(names)} |", f"|{'---|' * len(names)}"]
    return lines + [
        f"| {' | '.join(str(cell).replace('|', '/') for cell in row)} |" for row in rows
    ]


def write(config: Config, silver: Silver, checks: pd.DataFrame) -> None:
    """Write the report. It only depends on the data, so two runs give the same file."""
    entries = [
        entry
        for source_id, source in config.active_sources().items()
        for resource in source["ressources"]
        if (entry := Manifest(config.paths.manifest).latest(source_id, resource["id"]))
    ]
    stats, rejects = silver.stats, silver.rejects
    passed = int((checks["statut"] == PASSED).sum())
    failed = checks[checks["statut"] == FAILED]
    blocking = int((failed["niveau"] == CRITICAL).sum())
    skipped = int((checks["statut"] == SKIPPED).sum())

    lines = [
        "# Rapport de qualité des données",
        "",
        "Fichier généré par `python -m src.cli validate` puis complété par `build`. "
        "Ne pas le modifier à la main.",
        "",
        f"Années traitées : {config.years[0]} à {config.years[-1]}. "
        f"Données récupérées le {max(e.date_recuperation for e in entries)[:10]}.",
        "",
        "## Synthèse",
        "",
        f"- Contrôles exécutés : {passed + len(failed)}, dont {passed} réussis et "
        f"{len(failed)} échoués ({blocking} critique(s), {len(failed) - blocking} alerte(s)).",
        f"- Contrôles non exécutés : {skipped}.",
        f"- Lignes lues dans les sources : {number(stats['lignes_lues'].sum())}.",
        f"- Lignes retenues, France et voitures particulières : "
        f"{number(stats['lignes_retenues'].sum())}.",
        f"- Lignes rejetées : {number(rejects['lignes'].sum())}.",
        f"- Doublons d'identifiant : {number(stats['doublons'].sum())}.",
        "",
        "## Contrôles",
        "",
        *table(
            ["Contrôle", "Famille", "Vérification", "Niveau", "Statut", "Résultat"],
            checks[["controle", "famille", "libelle", "niveau", "statut", "mesure"]].values,
        ),
        "",
        "Un contrôle critique en échec empêche la construction de Gold. Une alerte signale une "
        "limite à connaître avant d'interpréter les chiffres.",
        "",
        "## Lignes par fichier",
        "",
        *table(
            ["Source", "Ressource", "Lignes lues", "Lignes retenues", "Doublons", "Volume"],
            [
                (
                    row.source,
                    row.ressource,
                    number(row.lignes_lues),
                    number(row.lignes_retenues),
                    number(row.doublons),
                    "" if pd.isna(row.volume) else number(row.volume),
                )
                for row in stats.itertuples()
            ],
        ),
        "",
        "Les lignes écartées à la lecture concernent d'autres pays (AEE) ou d'autres catégories "
        "de véhicules (SDES). Elles ne sont pas des rejets.",
        "",
        "## Lignes rejetées",
        "",
        *(
            table(["Source", "Motif", "Année", "Détail", "Lignes", "Volume"], rejects.values)
            if len(rejects)
            else ["Aucune."]
        ),
        "",
        "## Documents en quarantaine",
        "",
        *(
            table(["Source", "Document", "Motif"], silver.failures.values)
            if len(silver.failures)
            else ["Aucun."]
        ),
        "",
        "## Couverture historique et complétude",
        "",
        *_coverage(silver),
        "",
    ]
    config.paths.reports.mkdir(parents=True, exist_ok=True)
    text = "\n".join(lines)
    (config.paths.reports / NAME).write_text(text, encoding="utf-8", newline="\n")


def _coverage(silver: Silver) -> list[str]:
    models = silver.tables["immatriculations_modeles"]
    aee = models.groupby("annee")["volume"].sum()
    sdes = silver.tables["immatriculations_geographiques"].groupby("annee")["volume"].sum()
    months = silver.tables["marche_mensuel"].groupby("annee")["mois"].nunique()
    known = models[models["regle_modele"] != "non_renseigne"].groupby("annee")["volume"].sum()
    rows = []
    for year in sorted({*aee.index, *sdes.index, *months.index}):
        both = year in aee and year in sdes
        rows.append(
            (
                year,
                months.get(year, 0),
                number(sdes[year]) if year in sdes else "",
                number(aee[year]) if year in aee else "",
                decimal(100 * (aee[year] / sdes[year] - 1)) if both else "",
                decimal(100 * known[year] / aee[year], 3) if year in aee else "",
            )
        )
    head = [
        "Année",
        "Mois publiés",
        "Volume SDES",
        "Volume AEE",
        "Écart AEE/SDES (%)",
        "Volume avec modèle (%)",
    ]
    return table(head, rows)
