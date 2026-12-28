"""Silver layer: typed, normalised and traceable rows, with rejected rows set aside."""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from src.extraction.runner import Extracts
from src.transformation.labels import Brands, Energies, Models, clean
from src.utils.config import Config

CAR_CATEGORIES = {"M1", "M1G"}
UNLOCATED = "00"
# Users as written by the SDES. An empty status means that it is unknown.
USERS = {"PP": "Personne physique", "PM": "Personne morale", "": "Statut inconnu"}
REJECT_COLUMNS = ["source", "motif", "annee", "detail", "lignes", "volume"]


@dataclass
class Silver:
    """The silver tables, the rejected rows and the documents that could not be read."""

    tables: dict[str, pd.DataFrame] = field(default_factory=dict)
    rejects: pd.DataFrame = field(default_factory=lambda: pd.DataFrame(columns=REJECT_COLUMNS))
    failures: pd.DataFrame = field(
        default_factory=lambda: pd.DataFrame(columns=["source", "document", "motif"])
    )
    stats: pd.DataFrame = field(default_factory=pd.DataFrame)


def build(config: Config, extracts: Extracts) -> Silver:
    """Turn the extracts into silver tables."""
    missing = [
        key
        for key, source in config.sources.items()
        if source.get("obligatoire", True) and key not in extracts.tables
    ]
    if missing:
        raise ValueError(f"Sources obligatoires absentes : {', '.join(missing)}")

    models, rejected_models = normalise_models(config, extracts.tables["aee_co2"])
    places, rejected_places = normalise_places(config, extracts.tables["sdes_annuel"])
    stats = pd.DataFrame(extracts.stats)
    counts = stats.columns.drop(["source", "ressource"])
    silver = Silver(
        tables={
            "immatriculations_modeles": models,
            "correspondances": correspondences(models),
            "immatriculations_geographiques": places,
            "marche_mensuel": normalise_months(extracts.tables["sdes_mensuel"]),
            "constructeurs_insee": latest_edition(extracts.tables.get("insee_tef")),
        },
        failures=pd.DataFrame(extracts.failures, columns=["source", "document", "motif"]),
        stats=stats.astype(dict.fromkeys(counts, "Int64")),
    )
    rejects = [frame for frame in (rejected_models, rejected_places) if not frame.empty]
    if rejects:
        silver.rejects = pd.concat(rejects, ignore_index=True)
    return silver


def _reject(
    source: str, rows: pd.DataFrame, reasons: pd.Series, details: list[str]
) -> pd.DataFrame:
    kept = rows[reasons.notna()]
    labels = kept[details].fillna("").astype(str).to_numpy().tolist()
    return pd.DataFrame(
        {
            "source": source,
            "motif": reasons.dropna(),
            "annee": kept["annee"],
            "detail": [" | ".join(values) for values in labels],
            "lignes": kept.get("lignes_source", 1),
            "volume": kept["volume"],
        },
        columns=REJECT_COLUMNS,
    )


def _invalid_volume(volume: pd.Series, zero_allowed: bool) -> pd.Series:
    number = pd.to_numeric(volume, errors="coerce")
    low = number < 0 if zero_allowed else number <= 0
    return number.isna() | low | (number % 1 != 0)


def normalise_models(config: Config, raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Attach make, model range and engine category to the EEA rows."""
    brands = Brands(config.table("marques.csv"))
    models = Models(config.table("model_mapping.csv"))
    energies = Energies(config.table("energies.csv"))

    rows = raw.copy()
    codes = [
        energies.match("aee_co2", r.energie_source, r.mode_energie_source, r.annee)
        for r in rows.itertuples()
    ]
    reasons = pd.Series(None, index=rows.index, dtype=object)
    category = rows["categorie_homologuee"].map(clean)
    reasons[~category.isin({*CAR_CATEGORIES, ""})] = "categorie_hors_perimetre"
    reasons[pd.Series(codes, index=rows.index).isna()] = "energie_inconnue"
    reasons[~rows["annee"].isin(config.years)] = "annee_hors_periode"
    reasons[_invalid_volume(rows["volume"], zero_allowed=False)] = "volume_invalide"
    rejected = _reject(
        "aee_co2",
        rows,
        reasons,
        ["marque_source", "libelle_source", "categorie_homologuee", "energie_source"],
    )

    rows["code_motorisation"] = codes
    rows = rows[reasons.isna()].copy()
    matches = []
    for r in rows.itertuples():
        brand = brands.match(r.marque_source, r.libelle_source)
        model = models.match(brand.value, r.marque_source, r.libelle_source, r.annee)
        matches.append((brand.value, brand.rule, model.value, model.rule))
    names = ["marque", "regle_marque", "modele", "regle_modele"]
    rows[names] = pd.DataFrame(matches, columns=names, index=rows.index)
    for column in ("marque_source", "libelle_source", "constructeur_source"):
        rows[column] = rows[column].fillna("").str.strip()

    keys = [
        "annee",
        "statut_source",
        "marque_source",
        "libelle_source",
        *names,
        "code_motorisation",
    ]
    table = rows.groupby(keys, as_index=False)[["volume", "lignes_source"]].sum()
    return table.sort_values(keys).reset_index(drop=True), rejected


def correspondences(models: pd.DataFrame) -> pd.DataFrame:
    """One row per original label: which make and model it became, and by which rule."""
    keys = ["marque", "modele", "marque_source", "libelle_source", "regle_marque", "regle_modele"]
    return (
        models.groupby(keys, as_index=False)
        .agg(
            premiere_annee=("annee", "min"),
            derniere_annee=("annee", "max"),
            volume=("volume", "sum"),
        )
        .sort_values(keys)
        .reset_index(drop=True)
    )


def normalise_places(config: Config, raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Attach department codes and engine categories to the SDES rows."""
    energies = Energies(config.table("energies.csv"))
    known = {row["code_departement"] for row in config.table("departements.csv")} | {UNLOCATED}
    rows = raw.copy()
    status = rows["statut_utilisateur_source"].map(clean)
    rows["code_motorisation"] = [
        energies.match("sdes_annuel", r.energie_source, "", r.annee) for r in rows.itertuples()
    ]
    reasons = pd.Series(None, index=rows.index, dtype=object)
    reasons[~status.isin(USERS)] = "statut_utilisateur_inconnu"
    reasons[rows["code_motorisation"].isna()] = "energie_inconnue"
    reasons[~rows["code_departement_source"].isin(known)] = "departement_inconnu"
    reasons[_invalid_volume(rows["volume"], zero_allowed=True)] = "volume_invalide"
    rejected = _reject(
        "sdes_annuel",
        rows,
        reasons,
        ["code_departement_source", "energie_source", "statut_utilisateur_source"],
    )
    rows = rows[reasons.isna()].assign(statut_utilisateur=status.map(USERS))
    rows = rows.rename(columns={"code_departement_source": "code_departement"})
    keys = ["annee", "code_departement", "code_motorisation", "statut_utilisateur"]
    table = rows.groupby(keys, as_index=False)["volume"].sum()
    # A zero means that nothing was registered: absent rows say the same in a star schema.
    table = table[table["volume"] > 0].astype({"volume": "int64"})
    return table.sort_values(keys).reset_index(drop=True), rejected


def normalise_months(raw: pd.DataFrame) -> pd.DataFrame:
    """Split the month label into a year and a month number."""
    month = raw["mois"].str.split("-", expand=True).astype("int64")
    table = pd.DataFrame(
        {
            "annee": month[0],
            "mois": month[1],
            "volume": raw["volume_brut"].astype("int64"),
            "volume_cvs_cjo": raw["volume_cvs_cjo"].astype("int64"),
        }
    )
    return table.sort_values(["annee", "mois"]).reset_index(drop=True)


def latest_edition(raw: pd.DataFrame | None) -> pd.DataFrame:
    """Keep one figure per manufacturer and year, from the most recent Insee edition."""
    columns = ["constructeur", "annee", "volume_milliers", "part_pct", "document"]
    if raw is None or raw.empty:
        return pd.DataFrame(columns=columns)
    ordered = raw.sort_values("document")
    kept = ordered.drop_duplicates(["constructeur", "annee"], keep="last")
    return kept[columns].sort_values(["annee", "constructeur"]).reset_index(drop=True)


def write(config: Config, silver: Silver) -> None:
    """Write the silver tables and the quarantine."""
    config.paths.silver.mkdir(parents=True, exist_ok=True)
    config.paths.quarantine.mkdir(parents=True, exist_ok=True)
    for name, table in silver.tables.items():
        table.to_parquet(config.paths.silver / f"{name}.parquet", index=False)
    silver.stats.to_parquet(config.paths.silver / "statistiques.parquet", index=False)
    for name, table in (("rejets", silver.rejects), ("documents", silver.failures)):
        target = config.paths.quarantine / f"{name}.csv"
        table.to_csv(target, index=False, encoding="utf-8", lineterminator="\n")


def read(config: Config) -> Silver:
    """Read back what `write` saved."""
    folder = config.paths.silver
    if not (folder / "statistiques.parquet").exists():
        raise FileNotFoundError("Couche Silver absente : lancer « transform »")
    names = (
        "immatriculations_modeles",
        "correspondances",
        "immatriculations_geographiques",
        "marche_mensuel",
        "constructeurs_insee",
    )
    return Silver(
        tables={name: pd.read_parquet(folder / f"{name}.parquet") for name in names},
        rejects=pd.read_csv(config.paths.quarantine / "rejets.csv", keep_default_na=False),
        failures=pd.read_csv(config.paths.quarantine / "documents.csv", keep_default_na=False),
        stats=pd.read_parquet(folder / "statistiques.parquet"),
    )
