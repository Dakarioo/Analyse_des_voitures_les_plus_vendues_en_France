"""Données SYNTHÉTIQUES : sources miniatures aux formats réels, volumes inventés.

Rien de ce qui est produit ici ne décrit le marché automobile. Ces fichiers reprennent
seulement la structure des sources (colonnes, séparateurs, mise en page) pour les tests.
"""

from __future__ import annotations

import csv
import io
import zipfile
from pathlib import Path

import pymupdf
import yaml

from src.ingestion.http import sha256_file
from src.ingestion.manifest import Entry, Manifest
from src.utils.config import ROOT, Config, load_config

AEE_COLUMNS = ["ID", "MS", "Mh", "Mk", "Cn", "Ct", "Cr", "Ft", "Fm", "R", "Year", "Status"]
AEE_COLUMNS += ["Version_file"]

# marque, dénomination, énergie, mode, volume
CARS = {
    2020: [
        ("RENAULT", "CLIO", "petrol", "M", 500),
        ("PEUGEOT", "208", "petrol", "M", 300),
        ("PEUGEOT", "208", "electric", "E", 100),
        ("TOYOTA", "TOYOTA YARIS", "petrol", "H", 60),
        ("MINI", "MINI", "diesel", "M", 40),
    ],
    2021: [
        ("PEUGEOT", "208", "petrol", "M", 450),
        ("RENAULT", "CLIO E-TECH HYBRID", "petrol", "H", 400),
        ("TOYOTA", "YARIS HYBRID", "petrol", "H", 100),
        ("DS", "DS 3 CROSSBACK", "petrol/electric", "P", 50),
    ],
}
MARKET = {
    year: {
        "Essence - thermique": sum(v for *_, f, m, v in cars if (f, m) == ("petrol", "M")),
        "Essence - hybride NR": sum(v for *_, f, m, v in cars if (f, m) == ("petrol", "H")),
        "Diesel - thermique": sum(v for *_, f, _, v in cars if f == "diesel"),
        "Hybride rechargeable": sum(v for *_, f, _, v in cars if f == "petrol/electric"),
        "Electrique et hydrogène": sum(v for *_, f, _, v in cars if f == "electric"),
    }
    for year, cars in CARS.items()
}


def aee_rows(year: int, status: str = "F", country: str = "FR") -> list[dict[str, object]]:
    """Lignes AEE d'une année, un groupe de véhicules par ligne."""
    return [
        {
            "ID": year * 1000 + position,
            "MS": country,
            "Mh": "CONSTRUCTEUR",
            "Mk": brand,
            "Cn": name,
            "Ct": "M1",
            "Cr": "M1",
            "Ft": fuel,
            "Fm": mode,
            "R": volume,
            "Year": year,
            "Status": status,
            "Version_file": "synthetique",
        }
        for position, (brand, name, fuel, mode, volume) in enumerate(CARS[year])
    ]


def write_aee(path: Path, rows: list[dict[str, object]], columns: list[str] | None = None) -> Path:
    """Archive ZIP contenant un CSV séparé par des points-virgules, comme celles de l'AEE."""
    text = io.StringIO()
    names = columns or AEE_COLUMNS
    writer = csv.DictWriter(text, names, delimiter=";", extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as bundle:
        bundle.writestr(f"{path.stem}.csv", text.getvalue())
    return path


def write_yearly(path: Path, extra: list[list[str]] | None = None) -> Path:
    """Fichier communal du SDES : une colonne par année, voitures et camions mêlés."""
    head = ["COMMUNE_CODE", "COMMUNE_NOM", "CARBURANT", "STATUT_UTILISATEUR", "GROUPE", "CATEGORIE"]
    rows = [[*head, *(f"IMMAT_{year}" for year in MARKET)]]
    for energy in next(iter(MARKET.values())):
        volumes = [MARKET[year][energy] for year in MARKET]
        paris = [volume // 2 for volume in volumes]
        rest = [volume - half for volume, half in zip(volumes, paris, strict=True)]
        rows.append(["75056", "Paris", energy, "PP", "VP", "VP", *map(str, paris)])
        rows.append(["97411", "Saint-Denis", energy, "PM", "VP", "VP", *map(str, rest)])
    rows.append(["75056", "Paris", "Diesel - thermique", "PM", "PL", "CAMION", "9999", "9999"])
    rows += extra or []
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        csv.writer(handle, delimiter=";", quoting=csv.QUOTE_ALL).writerows(rows)
    return path


def write_monthly(path: Path, partial_months: int = 2) -> Path:
    """Série mensuelle du SDES, en milliers, avec le début de l'année suivante."""
    lines = [
        '\ufeff"Immatriculations de voitures particulières neuves";;;',
        ';"Donnees brutes (en milliers)";"Donnees CVS-CJO* (en milliers)";',
    ]

    def month(year: int, number: int, volume: int) -> str:
        text = f"{volume / 1000:.3f}".replace(".", ",")
        return f'"{year}_{number:02d}";{text};{text};'

    for year, energies in MARKET.items():
        total = sum(energies.values())
        volumes = [total // 12] * 11
        volumes.append(total - sum(volumes))
        lines += [month(year, i, volume) for i, volume in enumerate(volumes, 1)]
    lines += [month(max(MARKET) + 1, i, 70) for i in range(1, partial_months + 1)]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


# Reprend la disposition d'une fiche de l'Insee : deux colonnes, milliers séparés, virgules.
PDF_ROWS = [
    ("Voitures de marques françaises", [("1", "200,5"), ("1", "100,4")], "55,0", 57),
    ("dont : PSA", [("", "700,3"), ("", "650,2")], "32,5", 57),
    ("Peugeot", [("", "400,2"), ("", "350,1")], "17,5", 73),
    ("Citroën", [("", "300,1"), ("", "300,1")], "15,0", 73),
    ("Renault", [("", "500,2"), ("", "450,2")], "22,5", 73),
    ("Voitures de marques étrangères", [("", "800,5"), ("", "900,6")], "45,0", 57),
    ("Total des immatriculations", [("2", "001,0"), ("2", "001,0")], "100,0", 57),
]


def write_insee(path: Path, psa: str = "700,3") -> Path:
    """Page PDF synthétique où un autre tableau occupe la colonne voisine."""
    document = pymupdf.open()
    page = document.new_page(width=482, height=709)

    def put(x: float, y: float, text: str, right: bool = False) -> None:
        size = 6
        if right:
            x -= pymupdf.get_text_length(text, fontsize=size)
        page.insert_text((x, y), text, fontsize=size)

    put(57, 217, "Immatriculations de voitures particulières neuves")
    put(57, 226, "en France selon le constructeur")
    put(206, 238, "en milliers")
    put(159, 251, "2010")
    put(201, 251, "2011")
    put(216, 261, "en %")
    for position, (label, values, share, x) in enumerate(PDF_ROWS):
        y = 272 + 8 * position
        put(x, y, label)
        for right, (thousands, rest) in zip((176, 204), values, strict=True):
            shown = psa if label == "dont : PSA" and right == 176 else rest
            put(right, y, shown, right=True)
            if thousands:
                put(
                    right - pymupdf.get_text_length(shown, fontsize=6) - 2, y, thousands, right=True
                )
        put(229, y, share, right=True)
        # Colonne voisine : un tableau sans rapport, à hauteur légèrement différente.
        put(256, y + 1, f"Production mondiale {position} 80 108")
    path.parent.mkdir(parents=True, exist_ok=True)
    document.save(path)
    document.close()
    return path


def record(config: Config, source: str, resource: dict[str, object], path: Path) -> None:
    """Inscrit un fichier synthétique au manifeste, comme le ferait un connecteur."""
    Manifest(config.paths.manifest).append(
        Entry(
            source=source,
            ressource=str(resource["id"]),
            url=f"https://exemple.invalid/{path.name}",
            fichier=path.relative_to(config.paths.bronze).as_posix(),
            periode=str(resource["periode"]),
            version_document="synthetique",
            date_publication="2022-01-15",
            date_recuperation="2022-02-01T08:00:00+00:00",
            taille_octets=path.stat().st_size,
            sha256=sha256_file(path),
            type_contenu="application/octet-stream",
            producteur="Test",
            licence="Test",
            attribution="Test",
        )
    )


def make_project(root: Path, processes: int = 1) -> Config:
    """Projet complet : vraies tables de correspondance, sources synthétiques en Bronze."""
    folder = root / "config"
    folder.mkdir(parents=True)
    for table in (ROOT / "config").glob("*.csv"):
        (folder / table.name).write_bytes(table.read_bytes())
    settings = yaml.safe_load((ROOT / "config" / "pipeline.yaml").read_text(encoding="utf-8"))
    settings["annees"] = {"debut": 2020, "fin": 2021, "reference_debut": 2020}
    settings["extraction"]["processus"] = processes
    sources = yaml.safe_load((ROOT / "config" / "sources.yaml").read_text(encoding="utf-8"))
    sources["sources"]["aee_co2"]["ressources"] = [
        {"id": "aee_2020", "fichier": "a2020.zip", "periode": "2020", "statut": "F", "chemin": "a"},
        {"id": "aee_2021", "fichier": "a2021.zip", "periode": "2021", "statut": "P", "chemin": "b"},
    ]
    sources["sources"]["sdes_annuel"]["ressources"][0]["periode"] = "2020-2021"
    sources["sources"]["sdes_mensuel"]["ressources"][0]["periode"] = "2020-01/2022-02"
    sources["sources"]["insee_tef"]["ressources"] = [
        {"id": "tef", "fichier": "tef.pdf", "periode": "2010-2021", "chemin": "c"}
    ]
    for name, content in (("pipeline.yaml", settings), ("sources.yaml", sources)):
        text = yaml.safe_dump(content, allow_unicode=True)
        (folder / name).write_text(text, encoding="utf-8")

    config = load_config(folder, root / "data", root / "reports")
    bronze = config.paths.bronze
    noise = aee_rows(2020, "P") + aee_rows(2020, country="DE")
    files = {
        "aee_2020": write_aee(bronze / "aee_co2" / "a2020.zip", aee_rows(2020) + noise),
        "aee_2021": write_aee(bronze / "aee_co2" / "a2021.zip", aee_rows(2021, "P")),
        "neufs_communal": write_yearly(bronze / "sdes_annuel" / "communal.csv"),
        "mensuel_national": write_monthly(bronze / "sdes_mensuel" / "mensuel.csv"),
        "tef": write_insee(bronze / "insee_tef" / "tef.pdf"),
    }
    for source_id, source in config.sources.items():
        for resource in source["ressources"]:
            record(config, source_id, resource, files[resource["id"]])
    return config
