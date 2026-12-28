"""Quality checks. A failed critical check stops the construction of the gold layer."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass

import duckdb
import pandas as pd

from src.ingestion.connectors import verify_entry
from src.ingestion.manifest import Manifest
from src.modeling.metrics import growth, scope_gaps
from src.modeling.schema import BY_NAME, TABLES, relationships
from src.transformation.labels import EMPTY, TIDIED
from src.transformation.silver import Silver
from src.utils.config import Config

CRITICAL = "Critique"
WARNING = "Alerte"
PASSED = "Réussi"
FAILED = "Échoué"
SKIPPED = "Non exécuté"

SILVER_TYPES = {
    "immatriculations_modeles": {
        "annee": "i",
        "statut_source": "O",
        "marque_source": "O",
        "libelle_source": "O",
        "marque": "O",
        "regle_marque": "O",
        "modele": "O",
        "regle_modele": "O",
        "code_motorisation": "O",
        "volume": "i",
        "lignes_source": "i",
    },
    "immatriculations_geographiques": {
        "annee": "i",
        "code_departement": "O",
        "code_motorisation": "O",
        "statut_utilisateur": "O",
        "volume": "i",
    },
    "marche_mensuel": {"annee": "i", "mois": "i", "volume": "i", "volume_cvs_cjo": "i"},
}
SILVER_KEYS = {
    "immatriculations_modeles": [
        "annee",
        "marque_source",
        "libelle_source",
        "marque",
        "modele",
        "code_motorisation",
        "regle_marque",
        "regle_modele",
        "statut_source",
    ],
    "immatriculations_geographiques": [
        "annee",
        "code_departement",
        "code_motorisation",
        "statut_utilisateur",
    ],
    "marche_mensuel": ["annee", "mois"],
}


class QualityError(RuntimeError):
    """At least one critical check failed."""


@dataclass(frozen=True)
class Check:
    """The outcome of one check."""

    controle: str
    famille: str
    libelle: str
    niveau: str
    statut: str
    mesure: str


def to_frame(checks: list[Check]) -> pd.DataFrame:
    return pd.DataFrame([asdict(check) for check in checks], columns=list(Check.__annotations__))


def require(checks: list[Check]) -> None:
    """Raise when a critical check failed."""
    failed = [c for c in checks if c.niveau == CRITICAL and c.statut == FAILED]
    if failed:
        details = " ; ".join(f"{c.controle} {c.libelle} ({c.mesure})" for c in failed)
        raise QualityError(f"{len(failed)} contrôle(s) critique(s) en échec : {details}")


def _check(
    code: str, family: str, label: str, level: str, passed: bool | None, measure: str
) -> Check:
    status = SKIPPED if passed is None else PASSED if passed else FAILED
    return Check(code, family, label, level, status, measure)


def percent(value: float, digits: int = 2) -> str:
    """Write a signed percentage the French way."""
    return f"{value:+.{digits}f} %".replace(".", ",")


def _listing(items: list[str]) -> str:
    return ", ".join(items) if items else "aucun"


def check_silver(config: Config, silver: Silver) -> list[Check]:
    """Run every check that does not need the gold layer."""
    groups: list[Callable[[Config, Silver], list[Check]]] = [
        _structure,
        _business,
        _history,
        _aggregates,
    ]
    return [check for group in groups for check in group(config, silver)]


def _structure(config: Config, silver: Silver) -> list[Check]:
    family = "Structure"
    schema, empty, duplicated = [], [], []
    for name, expected in SILVER_TYPES.items():
        table = silver.tables[name]
        kinds = {c: "O" if t.kind not in "iufb" else t.kind for c, t in table.dtypes.items()}
        if kinds != expected:
            schema.append(name)
            continue
        if table.isna().any().any():
            empty.append(name)
        if table.duplicated(SILVER_KEYS[name]).any():
            duplicated.append(name)
    entries = [
        entry
        for source_id, source in config.active_sources().items()
        for resource in source["ressources"]
        if (entry := Manifest(config.paths.manifest).latest(source_id, resource["id"]))
    ]
    altered = [e.fichier for e in entries if not verify_entry(config.paths.bronze, e)]
    counts = silver.stats
    repeated = int(counts["doublons"].sum())
    return [
        _check(
            "S1",
            family,
            "Empreinte SHA-256 des fichiers Bronze",
            CRITICAL,
            not altered,
            f"{len(entries)} fichiers, altérés : {_listing(altered)}",
        ),
        _check(
            "S2",
            family,
            "Colonnes et types des tables Silver",
            CRITICAL,
            not schema,
            f"{len(SILVER_TYPES)} tables, non conformes : {_listing(schema)}",
        ),
        _check(
            "S3",
            family,
            "Absence de valeur manquante dans les tables Silver",
            CRITICAL,
            not empty,
            f"tables concernées : {_listing(empty)}",
        ),
        _check(
            "S4",
            family,
            "Unicité du grain des tables Silver",
            CRITICAL,
            not duplicated,
            f"tables concernées : {_listing(duplicated)}",
        ),
        _check(
            "S5",
            family,
            "Absence d'identifiant répété dans les sources",
            CRITICAL,
            repeated == 0,
            f"{repeated} doublon(s) sur {int(counts['lignes_retenues'].sum())} lignes retenues",
        ),
        _check(
            "S6",
            family,
            "Lecture de tous les documents",
            WARNING,
            silver.failures.empty,
            f"{len(silver.failures)} document(s) en quarantaine",
        ),
    ]


def _business(config: Config, silver: Silver) -> list[Check]:
    family = "Métier"
    limits = config.settings["qualite"]
    models = silver.tables["immatriculations_modeles"]
    volumes = {name: silver.tables[name]["volume"] for name in SILVER_TYPES}
    invalid = [name for name, volume in volumes.items() if (volume <= 0).any()]

    lost = []
    collected = silver.stats.groupby("source")["volume"].sum()
    for source, name in (
        ("aee_co2", "immatriculations_modeles"),
        ("sdes_annuel", "immatriculations_geographiques"),
        ("sdes_mensuel", "marche_mensuel"),
    ):
        rejected = silver.rejects.loc[silver.rejects["source"] == source, "volume"].sum()
        gap = int(collected[source]) - int(volumes[name].sum()) - int(rejected)
        if gap:
            lost.append(f"{source} ({gap:+d})")

    total = models["volume"].sum()
    by_rule = models.groupby("regle_modele")["volume"].sum()
    unknown = 100 * by_rule.get(EMPTY, 0) / total
    covered = 100 * (total - by_rule.get(TIDIED, 0) - by_rule.get(EMPTY, 0)) / total
    names = models[["marque", "modele"]].drop_duplicates()
    folded = names.apply(lambda column: column.str.casefold())
    return [
        _check(
            "M1",
            family,
            "Volumes entiers et strictement positifs",
            CRITICAL,
            not invalid,
            f"tables concernées : {_listing(invalid)}",
        ),
        _check(
            "M2",
            family,
            "Conservation : volume extrait = volume Silver + volume rejeté",
            CRITICAL,
            not lost,
            f"écarts : {_listing(lost)} ; {len(silver.rejects)} ligne(s) rejetée(s)",
        ),
        _check(
            "M3",
            family,
            "Volume dont le modèle vient d'une règle explicite",
            WARNING,
            covered >= limits["part_modele_regle_min_pct"],
            f"{covered:.2f} % (seuil {limits['part_modele_regle_min_pct']:g} %)".replace(".", ","),
        ),
        _check(
            "M4",
            family,
            "Volume sans nom de modèle dans la source",
            WARNING,
            unknown <= limits["part_modele_inconnu_max_pct"],
            f"{unknown:.4f} % (seuil {limits['part_modele_inconnu_max_pct']:g} %)".replace(
                ".", ","
            ),
        ),
        _check(
            "M5",
            family,
            "Noms de modèles uniques sans tenir compte de la casse",
            CRITICAL,
            not folded.duplicated().any(),
            f"{len(names)} modèles",
        ),
    ]


def _history(config: Config, silver: Silver) -> list[Check]:
    family = "Historique"
    limits = config.settings["qualite"]
    models = silver.tables["immatriculations_modeles"]
    market = silver.tables["immatriculations_geographiques"].groupby("annee")["volume"].sum()
    months = silver.tables["marche_mensuel"].groupby("annee")["mois"].agg(list)
    expected = set(config.years)

    absent = sorted((expected - set(models["annee"])) | (expected - set(market.index)))
    # Any year must run from January without a gap; the past ones up to December.
    gaps = [
        str(year)
        for year, found in months.items()
        if found != list(range(1, len(found) + 1)) or (year in expected and len(found) != 12)
    ]
    moves = growth(market, market.shift()).dropna()
    jumps = moves[moves.abs() > limits["variation_annuelle_pct"]]

    brands = models.pivot_table(index="marque", columns="annee", values="volume", aggfunc="sum")
    brands = brands.fillna(0)
    collapsed = []
    for year in brands.columns[1:]:
        if year - 1 not in brands:
            continue
        before, now = brands[year - 1], brands[year]
        large = before >= limits["chute_marque_volume_min"]
        drop = now < before * (1 - limits["chute_marque_pct"] / 100)
        collapsed += [
            f"{brand} {year} ({before[brand]:.0f} puis {now[brand]:.0f})"
            for brand in brands.index[large & drop]
        ]
    provisional = sorted(models.loc[models["statut_source"] == "P", "annee"].unique())
    return [
        _check(
            "H1",
            family,
            "Présence de toutes les années demandées",
            CRITICAL,
            not absent,
            f"{min(expected)}-{max(expected)}, absentes : {_listing([str(y) for y in absent])}",
        ),
        _check(
            "H2",
            family,
            "Continuité de la série mensuelle depuis janvier",
            CRITICAL,
            not gaps and expected <= set(months.index),
            f"{sum(map(len, months))} mois, années incomplètes à tort : {_listing(gaps)}",
        ),
        _check(
            "H3",
            family,
            "Évolution annuelle du marché dans les limites fixées",
            WARNING,
            jumps.empty,
            f"extrêmes : {percent(moves.min())} et {percent(moves.max())}"
            if len(moves)
            else "une seule année",
        ),
        _check(
            "H4",
            family,
            "Absence d'effondrement d'une marque d'une année à l'autre",
            WARNING,
            not collapsed,
            _listing(collapsed),
        ),
        _check(
            "H5",
            family,
            "Données par modèle définitives pour toutes les années",
            WARNING,
            not provisional,
            f"provisoires : {_listing([str(y) for y in provisional])}",
        ),
    ]


def _aggregates(config: Config, silver: Silver) -> list[Check]:
    family = "Agrégats"
    limits = config.settings["qualite"]
    models = silver.tables["immatriculations_modeles"]
    places = silver.tables["immatriculations_geographiques"]
    months = silver.tables["marche_mensuel"]
    market = places.groupby("annee")["volume"].sum()

    monthly = months.groupby("annee")["volume"].sum().reindex(market.index)
    worst_month = growth(monthly, market).abs().max()

    scope = scope_gaps(
        models.groupby("annee")["volume"].sum(), market, limits["rupture_perimetre_pts"]
    )
    gap = scope["ecart_pct"]
    worst = gap.abs().max()
    above = [
        f"{y} ({percent(v)})"
        for y, v in gap.items()
        if abs(v) > limits["ecart_aee_sdes_alerte_pct"]
    ]
    breaks = [str(year) for year in scope.index[scope["rupture"]]]

    energy_gap, energy_where = _energy_gap(config, models, places)
    return [
        _check(
            "A1",
            family,
            "Somme des mois = total annuel du SDES",
            CRITICAL,
            bool(worst_month <= limits["ecart_mensuel_annuel_pct"]),
            f"écart maximal {worst_month:.4f} %".replace(".", ","),
        ),
        _check(
            "A2",
            family,
            f"Total AEE à moins de {limits['ecart_aee_sdes_bloquant_pct']:g} % du total SDES",
            CRITICAL,
            bool(worst <= limits["ecart_aee_sdes_bloquant_pct"]),
            f"de {percent(gap.min())} à {percent(gap.max())}",
        ),
        _check(
            "A3",
            family,
            f"Total AEE à moins de {limits['ecart_aee_sdes_alerte_pct']:g} % du total SDES",
            WARNING,
            not above,
            f"dépassements : {_listing(above)}",
        ),
        _check(
            "A4",
            family,
            "Périmètre AEE stable d'une année à l'autre",
            WARNING,
            not breaks,
            f"ruptures : {_listing(breaks)}",
        ),
        _check(
            "A5",
            family,
            "Répartition par énergie de l'AEE proche de celle du SDES",
            WARNING,
            energy_gap <= limits["ecart_energie_pts"],
            f"écart maximal {energy_gap:.2f} points ({energy_where})".replace(".", ","),
        ),
        _insee(config, silver, models),
    ]


def _energy_gap(config: Config, models: pd.DataFrame, places: pd.DataFrame) -> tuple[float, str]:
    """Largest difference between the energy shares of the two sources."""
    family = {
        row["code_motorisation"]: row["energie_principale"]
        for row in config.table("motorisations.csv")
    }
    shares = []
    for table in (models, places):
        energy = table["code_motorisation"].map(family).rename("energie")
        volume = table.groupby(["annee", energy])["volume"].sum()
        shares.append(100 * volume / volume.groupby("annee").transform("sum"))
    difference = shares[0].sub(shares[1], fill_value=0).abs()
    year, energy = difference.idxmax()
    return float(difference.max()), f"{energy}, {year}"


def _insee(config: Config, silver: Silver, models: pd.DataFrame) -> Check:
    """Compare Peugeot, Citroën and Renault with Dacia to the figures printed by Insee.

    Insee moved Dacia under "Renault" in 2013. "French makes minus PSA" covers Renault and
    Dacia in every edition, so the comparison uses that difference.
    """
    label = "Volumes de Peugeot, Citroën et Renault-Dacia face au tableau Insee"
    limit = config.settings["qualite"]["ecart_marque_insee_pct"]
    insee = silver.tables["constructeurs_insee"]
    if insee.empty:
        return _check("A6", "Agrégats", label, WARNING, None, "tableau Insee non disponible")
    wide = insee.pivot(index="annee", columns="constructeur", values="volume_milliers")
    reference = pd.DataFrame(
        {
            "Peugeot": wide["Peugeot"],
            "Citroën": wide["Citroën"],
            "Renault-Dacia": wide["Voitures de marques françaises"] - wide["PSA"],
        }
    )
    grouped = models["marque"].replace({"Renault": "Renault-Dacia", "Dacia": "Renault-Dacia"})
    ours = models.groupby(["annee", grouped])["volume"].sum().unstack() / 1000
    gaps = growth(ours.reindex(reference.index)[reference.columns].stack(), reference.stack())
    year, brand = gaps.abs().idxmax()
    return _check(
        "A6",
        "Agrégats",
        label,
        WARNING,
        bool(gaps.abs().max() <= limit),
        f"{len(gaps)} comparaisons, écart maximal {percent(gaps[year, brand])} ({brand}, {year})",
    )


def check_gold(db: duckdb.DuckDBPyConnection, silver: Silver) -> list[Check]:
    """Check the finished star schema by querying the database itself."""
    family = "Gold"

    def value(query: str) -> float:
        return db.execute(query).fetchall()[0][0] or 0

    orphans = [
        f"{table}.{column}"
        for table, column, target in relationships()
        if value(f"SELECT count(*) FROM {table} ANTI JOIN {target} USING ({column})")
    ]
    repeated = [
        table.name
        for table in TABLES
        if value(f"SELECT count(*) - count(DISTINCT ({', '.join(table.key)})) FROM {table.name}")
    ]
    pairs = {
        "fait_immatriculations_modeles": "immatriculations_modeles",
        "fait_immatriculations_geographiques": "immatriculations_geographiques",
        "fait_marche_mensuel": "marche_mensuel",
        "ref_correspondance_modeles": "immatriculations_modeles",
    }
    different = [
        gold
        for gold, name in pairs.items()
        if value(f"SELECT sum(volume) FROM {gold}") != silver.tables[name]["volume"].sum()
    ]
    shares = [
        name
        for name in ("indicateurs_modeles", "indicateurs_marques")
        if value(
            "SELECT max(abs(total - 100)) FROM "
            f"(SELECT sum(part_marche_pct) AS total FROM {name} GROUP BY annee)"
        )
        > 1e-6
    ]
    ranks = value(
        "SELECT count(*) FROM (SELECT annee, min(rang) AS premier, max(rang) AS dernier, "
        "count(rang) AS effectif FROM indicateurs_modeles GROUP BY annee) "
        "WHERE premier <> 1 OR dernier > effectif"
    )
    mismatched = value(
        "SELECT count(*) FROM fait_immatriculations_modeles f JOIN dim_modele m USING (id_modele) "
        "JOIN dim_marque b USING (id_marque) WHERE b.marque <> m.marque"
    )
    links = len(relationships())
    return [
        _check(
            "G1",
            family,
            "Unicité des clés primaires",
            CRITICAL,
            not repeated,
            f"{len(BY_NAME)} tables, en défaut : {_listing(repeated)}",
        ),
        _check(
            "G2",
            family,
            "Intégrité des clés étrangères",
            CRITICAL,
            not orphans,
            f"{links} relations, orphelines : {_listing(orphans)}",
        ),
        _check(
            "G3",
            family,
            "Totaux des faits égaux à ceux de Silver",
            CRITICAL,
            not different,
            f"tables en écart : {_listing(different)}",
        ),
        _check(
            "G4",
            family,
            "Parts de marché totalisant 100 % chaque année",
            CRITICAL,
            not shares,
            f"tables en défaut : {_listing(shares)}",
        ),
        _check(
            "G5",
            family,
            "Rangs annuels commençant à 1 et sans dépassement",
            CRITICAL,
            ranks == 0,
            f"{ranks:.0f} année(s) en défaut",
        ),
        _check(
            "G6",
            family,
            "Marque du fait identique à celle du modèle",
            CRITICAL,
            mismatched == 0,
            f"{mismatched:.0f} ligne(s) en défaut",
        ),
    ]
