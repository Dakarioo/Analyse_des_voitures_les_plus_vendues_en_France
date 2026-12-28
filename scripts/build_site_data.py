"""Prépare les données statiques du site à partir des tables Gold publiées.

Every figure shown by the site comes from here: the front end formats numbers, it never
holds one. Series are recomputed from the fact tables, then compared with the indicator
tables built by the pipeline. Any mismatch stops the script before a file is written.

    python scripts/build_site_data.py            écrit les fichiers
    python scripts/build_site_data.py --verifier compare sans écrire
"""

from __future__ import annotations

import argparse
import ast
import csv
import json
import math
import re
import sys
from itertools import pairwise
from pathlib import Path
from typing import Any

import duckdb

ROOT = Path(__file__).resolve().parents[1]
GOLD = ROOT / "data" / "exports" / "powerbi"
MODEL = ROOT / "powerbi" / "projet" / "Analyse_voitures_France.SemanticModel" / "definition"
REPORT = ROOT / "powerbi" / "projet" / "Analyse_voitures_France.Report" / "definition"
SERIES = Path("site/public/data")  # chargées à la demande par les graphiques
CONTENT = Path("site/src/data")  # incluses dans la page : textes et chiffres clés

FIRST, LAST = 2011, 2025
YEARS = list(range(FIRST, LAST + 1))
AEE = "Agence européenne pour l'environnement (AEE)"
SDES = "SDES, Rsvero"
TRACKED_RANK = 20
GROUPS = {
    "Essence thermique": "essence",
    "Diesel thermique": "diesel",
    "Essence hybride non rechargeable": "hybride",
    "Diesel hybride non rechargeable": "hybride",
    "Hybride rechargeable": "rechargeable",
    "Électrique et hydrogène": "electrique",
    "Gaz et autres": "gaz",
}
GROUP_NAMES = {
    "essence": "Essence thermique",
    "diesel": "Diesel thermique",
    "hybride": "Hybride non rechargeable",
    "rechargeable": "Hybride rechargeable",
    "electrique": "Électrique et hydrogène",
    "gaz": "Gaz et autres",
}
LABEL_EXAMPLES = ("Toyota Yaris", "Renault Clio", "Audi A3", "DS 7", "BMW Série 1")
CODE_EXAMPLES = (
    ("src/extraction/aee.py", "extract"),
    ("src/transformation/labels.py", "Models.match"),
    ("src/transformation/periods.py", "add_up"),
    ("src/validation/checks.py", "require"),
)
DAX_EXAMPLES = (
    "Part de marché",
    "Variation comparable %",
    "Rang modèle",
    "Cumul N-1 à période comparable",
)


class Incoherence(RuntimeError):
    """Une valeur du site ne correspond pas aux tables Gold."""


class Gold:
    """Accès en lecture aux exports Parquet."""

    def __init__(self, folder: Path = GOLD) -> None:
        self._db = duckdb.connect()
        for file in sorted(folder.glob("*.parquet")):
            path = file.as_posix().replace("'", "''")
            self._db.execute(f"CREATE VIEW {file.stem} AS SELECT * FROM read_parquet('{path}')")

    def rows(self, sql: str) -> list[tuple[Any, ...]]:
        return self._db.execute(sql).fetchall()

    def one(self, sql: str) -> Any:
        return self.rows(sql)[0][0]


def pct(part: float, whole: float) -> float:
    return round(100 * part / whole, 4)


def growth(now: float, before: float) -> float:
    return round(100 * (now - before) / before, 4)


def by_year(rows: list[tuple[int, Any]]) -> list[Any]:
    """Une valeur par année de référence, None quand la source n'en a pas."""
    found = dict(rows)
    return [found.get(year) for year in YEARS]


def expect(label: str, left: float, right: float, tolerance: float = 1e-3) -> None:
    if not math.isclose(left, right, abs_tol=tolerance):
        raise Incoherence(f"{label} : {left} au lieu de {right}")


# --- Séries des graphiques ---------------------------------------------------------------


def market(gold: Gold) -> dict[str, Any]:
    volumes = by_year(
        gold.rows("SELECT annee, sum(volume) FROM fait_immatriculations_geographiques GROUP BY 1")
    )
    monthly = {
        (year, month): volume
        for year, month, volume in gold.rows(
            "SELECT year(date), month(date), volume FROM fait_marche_mensuel"
        )
    }
    reference = dict(gold.rows("SELECT annee, volume_sdes FROM indicateurs_marche"))
    for year, volume in zip(YEARS, volumes, strict=True):
        expect(f"Marché {year}, indicateurs", volume, reference[year])
        months = sum(monthly[year, month] for month in range(1, 13))
        expect(f"Marché {year}, somme des mois", volume, months, tolerance=12)
    current = max(year for year, _ in monthly)
    published = max(month for year, month in monthly if year == current)
    names = dict(gold.rows("SELECT DISTINCT mois, nom_mois FROM dim_date"))
    return {
        "source": SDES,
        "annees": YEARS,
        "volumes": volumes,
        "variations_pct": [None] + [growth(b, a) for a, b in pairwise(volumes)],
        "mensuel": {
            "annee": current,
            "mois_publies": published,
            "mois": [names[month] for month in range(1, 13)],
            "precedente": [monthly[current - 1, month] for month in range(1, 13)],
            "courante": [monthly.get((current, month)) for month in range(1, 13)],
        },
    }


def scope(gold: Gold) -> dict[str, Any]:
    rows = gold.rows(
        f"""SELECT annee, ecart_aee_sdes_pct, rupture_perimetre, statut_aee FROM dim_annee
        WHERE annee BETWEEN {FIRST} AND {LAST} ORDER BY annee"""
    )
    return {
        "annees": [row[0] for row in rows],
        "ecarts_pct": [round(row[1], 4) for row in rows],
        "ruptures": [row[0] for row in rows if row[2]],
        "provisoires": [row[0] for row in rows if row[3] != "Définitif"],
    }


def aee_totals(gold: Gold) -> dict[int, int]:
    return dict(
        gold.rows("SELECT annee, sum(volume) FROM fait_immatriculations_modeles GROUP BY 1")
    )


def models(gold: Gold) -> dict[str, Any]:
    """Modèles entrés au moins une fois dans les vingt premiers depuis 2011."""
    totals = aee_totals(gold)
    volumes: dict[tuple[int, int], int] = {}
    names: dict[int, tuple[str, str]] = {}
    for year, model, name, brand, volume in gold.rows(
        """SELECT f.annee, f.id_modele, m.modele_complet, m.marque, sum(f.volume)
        FROM fait_immatriculations_modeles f JOIN dim_modele m USING (id_modele)
        WHERE m.gamme_identifiee GROUP BY ALL"""
    ):
        volumes[year, model] = volume
        names[model] = (name, brand)
    ranks: dict[tuple[int, int], int] = {}
    for year in range(FIRST - 1, LAST + 1):
        ordered = sorted(v for (y, _), v in volumes.items() if y == year)[::-1]
        position = {volume: ordered.index(volume) + 1 for volume in set(ordered)}
        ranks |= {(y, m): position[v] for (y, m), v in volumes.items() if y == year}
    reliable = {
        (year, model): (growth_pct, move)
        for year, model, growth_pct, move, ok in gold.rows(
            """SELECT annee, id_modele, evolution_pct, variation_rang, comparaison_fiable
            FROM indicateurs_modeles"""
        )
        if ok and growth_pct is not None
    }
    for year, model, volume, share, rank in gold.rows(
        "SELECT annee, id_modele, volume, part_marche_pct, rang FROM indicateurs_modeles"
    ):
        if rank is not None and (year, model) in volumes:
            expect(f"Volume modèle {model}, {year}", volumes[year, model], volume)
            expect(f"Part modèle {model}, {year}", pct(volume, totals[year]), share)
            expect(f"Rang modèle {model}, {year}", ranks[year, model], rank)
    tracked = sorted(
        {m for (y, m), r in ranks.items() if y >= FIRST and r <= TRACKED_RANK},
        key=lambda m: (-sum(volumes.get((y, m), 0) for y in YEARS), names[m][0]),
    )
    return {
        "source": AEE,
        "annees": YEARS,
        "provisoires": scope(gold)["provisoires"],
        "totaux": [totals[year] for year in YEARS],
        "modeles": [
            {
                "id": model,
                "nom": names[model][0],
                "marque": names[model][1],
                "volumes": [volumes.get((year, model)) for year in YEARS],
                "parts_pct": [
                    pct(volumes[year, model], totals[year]) if (year, model) in volumes else None
                    for year in YEARS
                ],
                "rangs": [ranks.get((year, model)) for year in YEARS],
                "evolutions_pct": [
                    round(reliable[year, model][0], 4) if (year, model) in reliable else None
                    for year in YEARS
                ],
            }
            for model in tracked
        ],
    }


def brands(gold: Gold, count: int = 20) -> dict[str, Any]:
    totals = aee_totals(gold)
    volumes = {
        (year, brand): volume
        for year, brand, volume in gold.rows(
            """SELECT annee, marque, sum(volume) FROM fait_immatriculations_modeles
            JOIN dim_marque USING (id_marque) GROUP BY ALL"""
        )
    }
    for year, brand, share in gold.rows(
        "SELECT annee, marque, part_marche_pct FROM indicateurs_marques JOIN dim_marque "
        "USING (id_marque)"
    ):
        expect(f"Part {brand}, {year}", pct(volumes[year, brand], totals[year]), share)
    weight = {
        brand: sum(volumes.get((year, brand), 0) for year in YEARS)
        for brand in {name for _, name in volumes}
    }
    # Land Rover et Jaguar : déclaration 2025 incomplète, non commentées.
    kept = sorted(weight, key=lambda b: (-weight[b], b))
    kept = [brand for brand in kept if brand not in {"Land Rover", "Jaguar"}][:count]
    return {
        "source": AEE,
        "annees": YEARS,
        "marques": [
            {
                "nom": brand,
                "parts_pct": [
                    pct(volumes[year, brand], totals[year]) if (year, brand) in volumes else None
                    for year in YEARS
                ],
            }
            for brand in kept
        ],
    }


def energies(gold: Gold) -> dict[str, Any]:
    totals = dict.fromkeys(YEARS, 0)
    groups = {key: dict.fromkeys(YEARS, 0) for key in GROUP_NAMES}
    for year, energy, volume in gold.rows(
        f"""SELECT annee, motorisation, sum(volume) FROM fait_immatriculations_geographiques
        JOIN dim_motorisation USING (id_motorisation)
        WHERE annee BETWEEN {FIRST} AND {LAST} GROUP BY ALL"""
    ):
        groups[GROUPS[energy]][year] += volume
        totals[year] += volume
    return {
        "source": SDES,
        "annees": YEARS,
        "groupes": [
            {
                "cle": key,
                "nom": GROUP_NAMES[key],
                "volumes": list(series.values()),
                "parts_pct": [pct(series[year], totals[year]) for year in YEARS],
            }
            for key, series in groups.items()
        ],
    }


def buyers(gold: Gold) -> dict[str, Any]:
    volumes = {
        (year, buyer, electric): volume
        for year, buyer, electric, volume in gold.rows(
            """SELECT annee, statut_utilisateur, motorisation = 'Électrique et hydrogène',
            sum(volume) FROM fait_immatriculations_geographiques
            JOIN dim_motorisation USING (id_motorisation) GROUP BY ALL"""
        )
    }

    def total(year: int, buyer: str) -> int:
        return volumes.get((year, buyer, True), 0) + volumes.get((year, buyer, False), 0)

    statuses = ("Personne physique", "Personne morale", "Statut inconnu")
    everyone = {year: sum(total(year, buyer) for buyer in statuses) for year in YEARS}
    return {
        "source": SDES,
        "annees": YEARS,
        "acheteurs": [
            {
                "nom": buyer,
                "electriques": [volumes.get((year, buyer, True), 0) for year in YEARS],
                "part_electrique_pct": [
                    pct(volumes.get((year, buyer, True), 0), total(year, buyer)) for year in YEARS
                ],
                "part_du_marche_pct": [pct(total(year, buyer), everyone[year]) for year in YEARS],
            }
            for buyer in statuses[:2]
        ],
    }


def territories(gold: Gold) -> dict[str, Any]:
    families = {
        "electrique": ("Électrique et hydrogène",),
        "hybride": (
            "Essence hybride non rechargeable",
            "Diesel hybride non rechargeable",
            "Hybride rechargeable",
        ),
        "essence": ("Essence thermique",),
        "diesel": ("Diesel thermique",),
    }
    volumes: dict[tuple[str, int, str], int] = {}
    totals: dict[tuple[str, int], int] = {}
    names: dict[str, tuple[str, str]] = {}
    for code, name, region, year, energy, volume in gold.rows(
        f"""SELECT code_departement, departement, region, annee, motorisation, sum(volume)
        FROM fait_immatriculations_geographiques JOIN dim_geographie USING (id_geographie)
        JOIN dim_motorisation USING (id_motorisation)
        WHERE annee BETWEEN {FIRST} AND {LAST} GROUP BY ALL"""
    ):
        names[code] = (name, region)
        for area in (code, "France"):
            volumes[area, year, energy] = volumes.get((area, year, energy), 0) + volume
            totals[area, year] = totals.get((area, year), 0) + volume

    def shares(area: str) -> dict[str, list[float]]:
        return {
            key: [
                round(
                    100
                    * sum(volumes.get((area, year, m), 0) for m in members)
                    / totals[area, year],
                    4,
                )
                for year in YEARS
            ]
            for key, members in families.items()
        }

    return {
        "source": SDES,
        "annees": YEARS,
        "france": shares("France"),
        "departements": [
            {
                "code": code,
                "nom": names[code][0],
                "region": names[code][1],
                "volumes": [totals[code, year] for year in YEARS],
                "parts_pct": shares(code),
            }
            for code in sorted(names)
            if code != "00"  # voitures sans commune connue
        ],
    }


def outline() -> dict[str, Any]:
    """Contours des départements en projection conique conforme, prêts pour un SVG."""
    source = ROOT / "powerbi" / "carte" / "departements_encarts.geojson"
    features = json.loads(source.read_text(encoding="utf-8"))["features"]
    parallels = [math.radians(44), math.radians(49)]
    half = [math.tan(math.pi / 4 + p / 2) for p in parallels]
    n = math.log(math.cos(parallels[0]) / math.cos(parallels[1])) / math.log(half[1] / half[0])
    factor = math.cos(parallels[0]) * half[0] ** n / n

    def project(lon: float, lat: float) -> tuple[float, float]:
        radius = factor / math.tan(math.pi / 4 + math.radians(lat) / 2) ** n
        angle = n * math.radians(lon - 3)
        return radius * math.sin(angle), radius * math.cos(angle)

    shapes = {}
    for feature in features:
        geometry = feature["geometry"]
        polygons = geometry["coordinates"]
        if geometry["type"] == "Polygon":
            polygons = [polygons]
        shapes[feature["properties"]["code"]] = [
            [project(*point) for point in ring] for polygon in polygons for ring in polygon
        ]

    def draw(codes: list[str], width: int) -> dict[str, Any]:
        """Chemins SVG en coordonnées entières, cadrés sur les départements demandés."""
        points = [p for code in codes for ring in shapes[code] for p in ring]
        left, top = min(x for x, _ in points), min(y for _, y in points)
        scale = width / (max(x for x, _ in points) - left)

        def path(ring: list[tuple[float, float]]) -> str:
            dots = [(round((x - left) * scale), round((y - top) * scale)) for x, y in ring]
            steps = [f"{b[0] - a[0]} {b[1] - a[1]}" for a, b in pairwise(dots) if a != b]
            return f"M{dots[0][0]} {dots[0][1]}l{' '.join(steps)}z"

        return {
            "largeur": width,
            "hauteur": round((max(y for _, y in points) - top) * scale),
            "contours": {code: "".join(map(path, shapes[code])) for code in codes},
        }

    # Paris et la petite couronne sont trop petits à l'échelle du pays : un agrandissement suit.
    return draw(sorted(shapes), 1000) | {"encart": draw(["75", "92", "93", "94"], 220)}


# --- Chiffres clés et contenus techniques ------------------------------------------------


def summary(gold: Gold, series: dict[str, Any]) -> dict[str, Any]:
    """Chiffres cités dans les textes du site."""
    at = YEARS.index
    volumes = series["marche"]["volumes"]
    before, after = volumes[: at(2020)], volumes[at(2020) :]
    month = series["marche"]["mensuel"]
    span = month["mois_publies"]
    current, previous = month["courante"][:span], month["precedente"][:span]
    below = [month["mois"][i] for i in range(span) if current[i] <= previous[i]]

    ranked = series["modeles"]["modeles"]
    leaders = []
    for i, year in enumerate(YEARS):
        first = next(m for m in ranked if m["rangs"][i] == 1)
        leaders.append({"annee": year, "modele": first["nom"], "part_pct": first["parts_pct"][i]})

    def model(name: str) -> dict[str, Any]:
        item = next(m for m in ranked if m["nom"] == name)
        return {
            "volume": item["volumes"][-1],
            "part_pct": item["parts_pct"][-1],
            "rang": item["rangs"][-1],
            "rang_precedent": item["rangs"][-2],
            "volume_precedent": item["volumes"][-2],
        }

    brand = {m["nom"]: m["parts_pct"] for m in series["marques"]["marques"]}
    energy = {g["cle"]: g for g in series["energies"]["groupes"]}
    diesel = dict(
        gold.rows(
            """SELECT annee, sum(volume) FILTER (energie_principale = 'Diesel') * 100.0
            / sum(volume) FROM fait_immatriculations_geographiques
            JOIN dim_motorisation USING (id_motorisation) GROUP BY 1"""
        )
    )
    zones = {
        zone: round(share, 4)
        for zone, share in gold.rows(
            f"""SELECT zone, sum(volume) FILTER (motorisation = 'Électrique et hydrogène') * 100.0
            / sum(volume) FROM fait_immatriculations_geographiques
            JOIN dim_geographie USING (id_geographie)
            JOIN dim_motorisation USING (id_motorisation) WHERE annee = {LAST} GROUP BY 1"""
        )
    }
    areas = sorted(
        series["territoires"]["departements"],
        key=lambda d: (-d["parts_pct"]["electrique"][-1], d["code"]),
    )
    companies = dict(
        gold.rows(
            f"""SELECT code_departement,
            sum(volume) FILTER (statut_utilisateur = 'Personne morale') * 100.0 / sum(volume)
            FROM fait_immatriculations_geographiques JOIN dim_geographie USING (id_geographie)
            WHERE annee = {LAST} GROUP BY 1"""
        )
    )

    def area(item: dict[str, Any]) -> dict[str, Any]:
        return {
            "code": item["code"],
            "nom": item["nom"],
            "part_pct": item["parts_pct"]["electrique"][-1],
            "personnes_morales_pct": round(companies[item["code"]], 4),
        }

    people, firms = series["acheteurs"]["acheteurs"]
    hybrid = [
        a + b
        for a, b in zip(
            energy["hybride"]["volumes"], energy["rechargeable"]["volumes"], strict=True
        )
    ]
    ten = {
        year: sum(m["parts_pct"][at(year)] for m in ranked if (m["rangs"][at(year)] or 99) <= 10)
        for year in (FIRST, LAST)
    }
    for year, share in ten.items():
        reference = gold.one(f"SELECT part_top_10_pct FROM indicateurs_marche WHERE annee = {year}")
        expect(f"Part des dix premiers, {year}", share, reference)
    newcomer = model("Renault 5 E-Tech Electric")
    electric_aee = gold.one(
        f"""SELECT sum(volume) FROM fait_immatriculations_modeles
        JOIN dim_motorisation USING (id_motorisation)
        WHERE annee = {LAST} AND motorisation = 'Électrique et hydrogène'"""
    )
    overtaken = next(
        year
        for year in YEARS
        if all(brand["Dacia"][at(y)] > brand["Citroën"][at(y)] for y in range(year, LAST + 1))
    )
    return {
        "donnees_au": str(gold.one("SELECT max(date_recuperation) FROM dim_source")),
        "premiere_annee": FIRST,
        "derniere_annee": LAST,
        "perimetre": {
            "ruptures": scope(gold)["ruptures"],
            "ecart_min_pct": min(scope(gold)["ecarts_pct"][at(2020) :]),
            "ecart_max_pct": max(scope(gold)["ecarts_pct"][at(2020) :]),
        },
        "marche": {
            "volume": volumes[-1],
            "volume_2019": volumes[at(2019)],
            "variation_2019_pct": growth(volumes[-1], volumes[at(2019)]),
            "variation_un_an_pct": growth(volumes[-1], volumes[-2]),
            "moyenne_avant": round(sum(before) / len(before)),
            "moyenne_apres": round(sum(after) / len(after)),
            "variation_moyennes_pct": growth(sum(after) / len(after), sum(before) / len(before)),
            "chute_2020": volumes[at(2020)] - volumes[at(2019)],
            "chute_2020_pct": growth(volumes[at(2020)], volumes[at(2019)]),
            "rebond_2023_pct": growth(volumes[at(2023)], volumes[at(2022)]),
        },
        "recent": {
            "annee": month["annee"],
            "dernier_mois": month["mois"][span - 1],
            "mois_publies": span,
            "cumul": sum(current),
            "cumul_precedent": sum(previous),
            "variation_pct": growth(sum(current), sum(previous)),
            "mois_en_hausse": span - len(below),
            "mois_en_baisse": below,
        },
        "modeles": {
            "premiers": leaders,
            "annees_en_tete": sum(1 for item in leaders if item["modele"] == "Renault Clio"),
            "clio": model("Renault Clio"),
            "peugeot_208": model("Peugeot 208"),
            "renault_5": newcomer
            | {"part_des_electriques_pct": pct(newcomer["volume"], electric_aee)},
            "part_dix_premiers_pct": {str(year): round(share, 4) for year, share in ten.items()},
        },
        "marques": {
            name.lower().replace("ë", "e"): {
                "debut_pct": brand[name][0],
                "fin_pct": brand[name][-1],
            }
            for name in ("Renault", "Peugeot", "Citroën", "Dacia")
        }
        | {"dacia_devant_depuis": overtaken},
        "energies": {
            "hybrides_pct": pct(hybrid[-1], volumes[-1]),
            "hybrides_2019_pct": pct(hybrid[at(2019)], volumes[at(2019)]),
            "non_rechargeables_pct": energy["hybride"]["parts_pct"][-1],
            "rechargeables_pct": energy["rechargeable"]["parts_pct"][-1],
            "diesel_debut_pct": round(diesel[FIRST], 4),
            "diesel_fin_pct": round(diesel[LAST], 4),
            "diesel_thermique_pct": energy["diesel"]["parts_pct"][-1],
            "electrique_pct": energy["electrique"]["parts_pct"][-1],
            "electrique_2019_pct": energy["electrique"]["parts_pct"][at(2019)],
            "electriques": energy["electrique"]["volumes"][-1],
        },
        "territoires": {
            "premiers": [area(item) for item in areas[:3]],
            "derniers": [area(item) for item in areas[:-3:-1]],
            "paris": area(next(item for item in areas if item["code"] == "75")),
            "metropole_pct": zones["Métropole"],
            "outre_mer_pct": zones["Outre-mer"],
        },
        "acheteurs": {
            "morales_du_marche_pct": firms["part_du_marche_pct"][-1],
            "morales_du_marche_debut_pct": firms["part_du_marche_pct"][0],
            "electrique_morales_pct": firms["part_electrique_pct"][-1],
            "electrique_morales_2024_pct": firms["part_electrique_pct"][-2],
            "electrique_physiques_pct": people["part_electrique_pct"][-1],
            "electrique_physiques_2024_pct": people["part_electrique_pct"][-2],
        },
    }


def _find(pattern: str, file: Path) -> str:
    match = re.search(pattern, file.read_text(encoding="utf-8"))
    if not match:
        raise Incoherence(f"{file.name} : « {pattern} » introuvable")
    return match[1]


def _number(text: str) -> int:
    return int(re.sub(r"\D", "", text))


def _source(file: str, name: str) -> dict[str, Any]:
    """Copie une fonction du pipeline, avec ses numéros de ligne."""
    text = (ROOT / file).read_text(encoding="utf-8")
    node: Any = ast.parse(text)
    for part in name.split("."):
        node = next(child for child in node.body if getattr(child, "name", None) == part)
    lines = text.splitlines()[node.lineno - 1 : node.end_lineno]
    indent = len(lines[0]) - len(lines[0].lstrip())
    return {
        "fichier": file,
        "nom": name,
        "debut": node.lineno,
        "fin": node.end_lineno,
        "code": "\n".join(line[indent:] for line in lines),
    }


def engineering(gold: Gold) -> dict[str, Any]:
    """Chiffres du pipeline, contrôles et extraits de code réels."""
    quality = ROOT / "reports" / "RAPPORT_QUALITE.md"
    etl_report = ROOT / "reports" / "PHASE_02_ETL_REPORT.md"
    manifest = [
        json.loads(line)
        for line in (ROOT / "data/bronze/manifeste.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    with (ROOT / "config/model_mapping.csv").open(encoding="utf-8", newline="") as file:
        rules = sum(1 for _ in csv.DictReader(file))
    checks = gold.rows(
        """SELECT controle, famille, libelle, niveau, statut, mesure FROM ref_controles_qualite
        ORDER BY list_position(['Structure', 'Métier', 'Historique', 'Agrégats', 'Gold'], famille),
        controle"""
    )
    labels = {}
    for name in LABEL_EXAMPLES:
        rows = gold.rows(
            f"""SELECT marque_source, libelle_source, regle_modele, sum(volume) AS total
            FROM ref_correspondance_modeles JOIN dim_modele USING (id_modele)
            WHERE modele_complet = '{name}' GROUP BY ALL ORDER BY total DESC, libelle_source"""
        )
        labels[name] = {
            "libelles": len(rows),
            "volume": sum(row[3] for row in rows),
            "exemples": [
                {"marque": r[0], "libelle": r[1], "regle": r[2], "volume": r[3]} for r in rows[:6]
            ],
        }
    tables = {
        file.stem: gold.one(f'SELECT count(*) FROM "{file.stem}"')
        for file in sorted(GOLD.glob("*.parquet"))
    }
    audit = (ROOT / "docs/01_AUDIT_SOURCES.md").read_text(encoding="utf-8")
    matrix = audit.split("## Matrice des sources")[1].split("##")[0]
    return {
        "sources_examinees": sum(line.startswith("| ") for line in matrix.splitlines()) - 1,
        "fichiers_sources": len(manifest),
        "octets_sources": sum(entry["taille_octets"] for entry in manifest),
        "lignes_lues": _number(_find(r"Lignes lues dans les sources : ([\d\s]+)\.", quality)),
        "lignes_retenues": _number(
            _find(r"Lignes retenues, France et voitures particulières : ([\d\s]+)\.", quality)
        ),
        "lignes_rejetees": _number(_find(r"Lignes rejetées : ([\d\s]+)\.", quality)),
        "tables_silver": int(_find(r"\| Tables Silver \| (\d+)", etl_report)),
        "tables_gold": len(tables),
        "lignes_gold": sum(tables.values()),
        "fichiers_exportes": sum(1 for file in GOLD.iterdir() if file.is_file()),
        "octets_exportes": sum(file.stat().st_size for file in GOLD.iterdir() if file.is_file()),
        "tables": tables,
        "marques_declarees": gold.one(
            "SELECT count(DISTINCT marque_source) FROM ref_correspondance_modeles"
        ),
        "marques": tables["dim_marque"],
        "libelles": tables["ref_correspondance_modeles"],
        "modeles": tables["dim_modele"],
        "regles": rules,
        "tests_etl": int(_find(r"- (\d+) tests automatisés réussis", etl_report)),
        "tests_powerbi": int(
            _find(r"dont (\d+) nouveaux", ROOT / "reports" / "PHASE_03_POWERBI_REPORT.md")
        ),
        "controles": [
            dict(zip(("code", "famille", "libelle", "niveau", "statut", "mesure"), c, strict=True))
            for c in checks
        ],
        "libelles_exemples": labels,
        "code": [_source(file, name) for file, name in CODE_EXAMPLES],
    }


def intelligence(gold: Gold) -> dict[str, Any]:
    """Structure du modèle Power BI, lue dans le projet PBIP, et mesures réelles."""
    tables = sorted(file.stem for file in (MODEL / "tables").glob("*.tmdl"))
    measures = (MODEL / "tables" / "Mesures.tmdl").read_text(encoding="utf-8")
    links = re.findall(
        r"fromColumn: (\w+)\.(\w+)\s+toColumn: (\w+)\.(\w+)",
        (MODEL / "relationships.tmdl").read_text(encoding="utf-8"),
    )
    pages = []
    for name in json.loads((REPORT / "pages/pages.json").read_text(encoding="utf-8"))["pageOrder"]:
        page = json.loads((REPORT / "pages" / name / "page.json").read_text(encoding="utf-8"))
        pages.append(page["displayName"])
    with (ROOT / "powerbi/validation/controles_mesures.csv").open(
        encoding="utf-8", newline=""
    ) as file:
        checks = list(csv.DictReader(file))
    if gaps := [row["mesure"] for row in checks if row["statut"] != "Conforme"]:
        raise Incoherence(f"Mesures Power BI en écart : {gaps}")
    dax = (ROOT / "powerbi/dax/mesures.dax").read_text(encoding="utf-8")
    extracts = []
    for name in DAX_EXAMPLES:
        match = re.search(rf"MEASURE Mesures\[{re.escape(name)}\] =\n(.*?)\n\n", dax, re.DOTALL)
        if not match:
            raise Incoherence(f"Mesure « {name} » introuvable")
        body = "\n".join(line.removeprefix("    ") for line in match[1].splitlines())
        extracts.append({"nom": name, "code": f"{name} =\n{body}"})
    return {
        "tables": len(tables),
        "relations": [dict(zip(("de", "cle", "vers"), link[:3], strict=True)) for link in links],
        "mesures": len(re.findall(r"^\tmeasure ", measures, re.MULTILINE)),
        "pages": pages,
        "comparaisons": len(checks),
        "valeurs_controlees": sum(int(row["valeurs_comparees"]) for row in checks),
        "octets_pbix": (ROOT / "powerbi/Analyse_voitures_France.pbix").stat().st_size,
        "dax": extracts,
    }


def build(gold: Gold | None = None) -> dict[Path, str]:
    """Contenu de chaque fichier, par chemin relatif à la racine du dépôt."""
    gold = gold or Gold()
    series = {
        "marche": market(gold) | {"perimetre": scope(gold)},
        "modeles": models(gold),
        "marques": brands(gold),
        "energies": energies(gold),
        "territoires": territories(gold),
        "acheteurs": buyers(gold),
        "carte": outline(),
    }
    content = {
        "resume": summary(gold, series),
        "etl": engineering(gold),
        "powerbi": intelligence(gold),
    }

    def dump(value: Any, indent: int | None) -> str:
        separators = (",", ": ") if indent else (",", ":")
        return json.dumps(value, ensure_ascii=False, indent=indent, separators=separators) + "\n"

    return {SERIES / f"{name}.json": dump(value, None) for name, value in series.items()} | {
        CONTENT / f"{name}.json": dump(value, 2) for name, value in content.items()
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--verifier", action="store_true", help="compare sans écrire")
    options = parser.parse_args()
    stale = []
    for path, text in build().items():
        target = ROOT / path
        if options.verifier:
            if not target.exists() or target.read_text(encoding="utf-8") != text:
                stale.append(str(path))
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8", newline="\n")
        print(f"{path.as_posix()} : {len(text.encode()) / 1024:.1f} ko")
    if stale:
        print(f"À régénérer : {', '.join(stale)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
