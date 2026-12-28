"""Gold layer: a star schema in DuckDB, built aside and published only when it is sound."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from src.ingestion.manifest import Entry, Manifest
from src.modeling.metrics import (
    concentration,
    growth,
    herfindahl,
    scope_gaps,
    yearly_indicators,
)
from src.modeling.schema import TABLES
from src.transformation.labels import UNKNOWN_MODEL
from src.transformation.periods import MONTHS, Measure, Period, add_up
from src.transformation.silver import UNLOCATED, Silver
from src.utils.config import Config

MONTH_NAMES = {
    i: name.replace("fevrier", "février").replace("aout", "août").replace("decembre", "décembre")
    for i, name in enumerate(MONTHS, 1)
}
AEE_STATUS = {"F": "Définitif", "P": "Provisoire"}
UNSPECIFIED = "non précisé"

Frames = dict[str, pd.DataFrame]


def build(config: Config, silver: Silver, checks: pd.DataFrame) -> Frames:
    """Compute every gold table as a DataFrame, columns in the declared order."""
    models = silver.tables["immatriculations_modeles"]
    places = silver.tables["immatriculations_geographiques"]
    months = silver.tables["marche_mensuel"]
    gaps = scope_gaps(
        models.groupby("annee")["volume"].sum(),
        places.groupby("annee")["volume"].sum(),
        config.settings["qualite"]["rupture_perimetre_pts"],
    )

    frames: Frames = {
        "dim_annee": _years(config, models, months, gaps),
        "dim_marque": _brands(models),
        "dim_modele": _models(models),
        "dim_motorisation": _engines(config),
        "dim_geographie": _places(config),
        "dim_source": _sources(config),
        "ref_controles_qualite": checks,
    }
    frames["dim_date"] = _dates(frames["dim_annee"]["annee"])
    sources = frames["dim_source"].set_index("source")["id_source"]

    facts = _with_keys(models, frames, config)
    frames["fait_immatriculations_modeles"] = (
        facts.groupby(["annee", "id_marque", "id_modele", "id_motorisation"], as_index=False)[
            "volume"
        ]
        .sum()
        .assign(id_source=sources["aee_co2"])
    )
    frames["fait_immatriculations_geographiques"] = _geographic_fact(
        places, frames, config, sources["sdes_annuel"]
    )
    frames["fait_marche_mensuel"] = _monthly_fact(months, sources["sdes_mensuel"])
    frames |= _indicators(frames, gaps)

    links = silver.tables["correspondances"].merge(
        frames["dim_modele"][["marque", "modele", "id_modele"]], on=["marque", "modele"]
    )
    frames["ref_correspondance_modeles"] = links
    return {
        t.name: frames[t.name][t.names].sort_values(list(t.key)).reset_index(drop=True)
        for t in TABLES
    }


def _years(
    config: Config, models: pd.DataFrame, months: pd.DataFrame, gaps: pd.DataFrame
) -> pd.DataFrame:
    available = months.groupby("annee")["mois"].nunique()
    status = models.groupby("annee")["statut_source"].max().map(AEE_STATUS)
    table = pd.DataFrame({"annee": sorted({*config.years, *available.index})})
    year = table["annee"]
    return table.assign(
        mois_disponibles=year.map(available).fillna(0).astype(int),
        annee_complete=year.map(available) == 12,
        periode_reference=year.between(config.reference_start, config.years[-1]),
        statut_aee=year.map(status).fillna("Absent"),
        ecart_aee_sdes_pct=year.map(gaps["ecart_pct"]),
        rupture_perimetre=year.map(gaps["rupture"]).eq(True),
        periode_homogene=year.map(gaps["homogene"]).eq(True),
    )


def _dates(years: pd.Series) -> pd.DataFrame:
    days = pd.Series(pd.date_range(f"{years.min()}-01-01", f"{years.max()}-12-31"))
    return pd.DataFrame(
        {
            "date": days.dt.date,
            "annee": days.dt.year,
            "trimestre": days.dt.quarter,
            "mois": days.dt.month,
            "nom_mois": days.dt.month.map(MONTH_NAMES),
            "annee_mois": days.dt.strftime("%Y-%m"),
        }
    )


def _numbered(table: pd.DataFrame, name: str) -> pd.DataFrame:
    table.insert(0, name, range(1, len(table) + 1))
    return table


def _brands(models: pd.DataFrame) -> pd.DataFrame:
    table = models.groupby("marque", as_index=False).agg(
        premiere_annee=("annee", "min"), derniere_annee=("annee", "max")
    )
    return _numbered(table, "id_marque")


def _models(models: pd.DataFrame) -> pd.DataFrame:
    labels = models[["marque", "modele", "marque_source", "libelle_source"]].drop_duplicates()
    count = labels.groupby(["marque", "modele"]).size()
    table = models.groupby(["marque", "modele"], as_index=False).agg(
        premiere_annee=("annee", "min"), derniere_annee=("annee", "max")
    )
    table["libelles_source"] = [count[key] for key in zip(table.marque, table.modele, strict=True)]
    table["modele_complet"] = [
        full_name(brand, model) for brand, model in zip(table.marque, table.modele, strict=True)
    ]
    table["gamme_identifiee"] = ~(
        table["modele"].eq(UNKNOWN_MODEL) | table["modele"].str.contains(UNSPECIFIED)
    )
    return _numbered(table, "id_modele")


def full_name(brand: str, model: str) -> str:
    """Prefix the model with its make, unless the model name already starts with it."""
    return model if model.casefold().startswith(brand.casefold()) else f"{brand} {model}"


def _engines(config: Config) -> pd.DataFrame:
    table = pd.DataFrame(config.table("motorisations.csv")).sort_values("ordre", key=pd.to_numeric)
    table["id_motorisation"] = table["ordre"] = table["ordre"].astype(int)
    table["note"] = table["note"].replace("", None)
    return table


def _places(config: Config) -> pd.DataFrame:
    table = pd.DataFrame(config.table("departements.csv")).sort_values("code_departement")
    unknown = {
        "code_departement": UNLOCATED,
        "departement": "Non localisé",
        "code_region": None,
        "region": "Non localisée",
        "zone": "Non localisé",
    }
    table = pd.concat([table, pd.DataFrame([unknown])], ignore_index=True)
    return _numbered(table, "id_geographie")


def _sources(config: Config) -> pd.DataFrame:
    manifest = Manifest(config.paths.manifest)
    rows = []
    for source_id, source in config.active_sources().items():
        entries = [manifest.latest(source_id, r["id"]) for r in source["ressources"]]
        found: list[Entry] = [entry for entry in entries if entry]
        if not found:
            continue
        rows.append(
            {
                "source": source_id,
                **{k: source[k] for k in ("libelle", "producteur", "licence", "attribution")},
                "page": source["page"],
                "usage": source["usage"],
                "derniere_publication": max(e.date_publication for e in found) or None,
                "date_recuperation": max(e.date_recuperation for e in found)[:10],
            }
        )
    return _numbered(pd.DataFrame(rows), "id_source")


def _with_keys(table: pd.DataFrame, frames: Frames, config: Config) -> pd.DataFrame:
    """Replace the labels of a silver table by the technical keys of the dimensions."""
    table = table.assign(id_motorisation=table["code_motorisation"].map(engine_ids(config)))
    if "modele" in table:
        table = table.merge(frames["dim_marque"][["marque", "id_marque"]], on="marque")
        models = frames["dim_modele"][["marque", "modele", "id_modele"]]
        table = table.merge(models, on=["marque", "modele"])
    return table


def engine_ids(config: Config) -> dict[str, int]:
    """Technical key of each engine category."""
    return {
        row["code_motorisation"]: int(row["ordre"]) for row in config.table("motorisations.csv")
    }


def _geographic_fact(
    places: pd.DataFrame, frames: Frames, config: Config, source: int
) -> pd.DataFrame:
    ids = frames["dim_geographie"].set_index("code_departement")["id_geographie"]
    table = _with_keys(places, frames, config)
    return table.assign(id_geographie=table["code_departement"].map(ids), id_source=source)


def _monthly_fact(months: pd.DataFrame, source: int) -> pd.DataFrame:
    """Add the year-to-date total, computed from the months and never from other totals."""
    cumulative = []
    for year, group in months.groupby("annee"):
        measures = [
            Measure(Period(year, r.mois, r.mois), r.volume, "France entière, VP")
            for r in group.itertuples()
        ]
        cumulative += [add_up(measures[: i + 1]).volume for i in range(len(measures))]
    dates = pd.to_datetime({"year": months["annee"], "month": months["mois"], "day": 1})
    return months.assign(date=dates.dt.date, id_source=source, cumul_annuel=cumulative)


def _indicators(frames: Frames, gaps: pd.DataFrame) -> Frames:
    fact = frames["fait_immatriculations_modeles"]
    totals = fact.groupby("annee")["volume"].sum()
    reliable = ~gaps["rupture"] & (gaps.index > gaps.index.min())
    result: Frames = {}
    for name, key, dimension in (
        ("indicateurs_modeles", "id_modele", "dim_modele"),
        ("indicateurs_marques", "id_marque", "dim_marque"),
    ):
        items = frames[dimension].set_index(key)
        ranked = (
            items["gamme_identifiee"] if "gamme_identifiee" in items else items["marque"].ne("")
        )
        volumes = fact.groupby(["annee", key], as_index=False)["volume"].sum()
        result[name] = yearly_indicators(volumes, key, totals, reliable, ranked)

    market = frames["fait_immatriculations_geographiques"].groupby("annee")["volume"].sum()
    models, brands = result["indicateurs_modeles"], result["indicateurs_marques"]
    result["indicateurs_marche"] = (
        pd.DataFrame(
            {
                "volume_sdes": market,
                "evolution_sdes_pct": growth(market, market.shift()),
                "volume_aee": totals,
                "ecart_aee_sdes_pct": gaps["ecart_pct"],
                "marques": brands.groupby("annee").size(),
                "modeles": models.dropna(subset=["rang"]).groupby("annee").size(),
                "part_top_10_pct": concentration(models, 10),
                "part_top_20_pct": concentration(models, 20),
                "hhi_marques": herfindahl(brands),
            }
        )
        .rename_axis("annee")
        .reset_index()
    )
    return result


def write(path: Path, frames: Frames) -> None:
    """Load the tables into a new DuckDB file, with keys enforced by the database."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.unlink(missing_ok=True)
    with duckdb.connect(str(path)) as db:
        for table in TABLES:
            db.execute(table.ddl())
            db.register("source", frames[table.name])
            columns = ", ".join(table.names)
            db.execute(f"INSERT INTO {table.name} ({columns}) SELECT {columns} FROM source")
            db.unregister("source")
