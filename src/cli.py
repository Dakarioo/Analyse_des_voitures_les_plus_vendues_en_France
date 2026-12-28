"""Interface en ligne de commande du pipeline."""

from __future__ import annotations

import argparse
import logging
import re
import sys
import time
from collections.abc import Sequence

import duckdb
import pandas as pd

from src import pipeline
from src.extraction.aee import SchemaError
from src.ingestion.connectors import IntegrityError
from src.ingestion.http import SourceUnavailable
from src.utils.config import Config, load_config
from src.validation.checks import FAILED, PASSED, QualityError
from src.validation.report import number

ERRORS = (
    SourceUnavailable,
    IntegrityError,
    SchemaError,
    QualityError,
    FileNotFoundError,
    ValueError,
    duckdb.Error,
)
SELECTIVE = ("audit", "sources", "download", "extract")
COMMANDS = {
    "audit": "interroge les sources et compare leur version à celle de Bronze",
    "sources": "liste les sources configurées, leur licence et leur usage",
    "download": "télécharge les fichiers nouveaux ou modifiés dans Bronze",
    "extract": "lit les fichiers Bronze (résultats mis en cache)",
    "transform": "construit la couche Silver et la quarantaine",
    "validate": "contrôle Silver et écrit le rapport de qualité",
    "build": "construit la couche Gold si aucun contrôle critique n'échoue",
    "export-powerbi": "exporte les tables Gold en CSV et Parquet",
    "run-all": "enchaîne toutes les étapes, du téléchargement à l'export",
}


def _years(text: str) -> tuple[int, int]:
    match = re.fullmatch(r"(\d{4})(?:-(\d{4}))?", text)
    if not match or int(match[1]) > int(match[2] or match[1]):
        raise argparse.ArgumentTypeError("attendu : 2020 ou 2015-2020")
    return int(match[1]), int(match[2] or match[1])


def build_parser() -> argparse.ArgumentParser:
    """Describe the commands and their options."""
    parser = argparse.ArgumentParser(
        prog="python -m src.cli",
        description="Immatriculations de voitures neuves en France : des sources à Power BI.",
    )
    commands = parser.add_subparsers(dest="commande", required=True, metavar="commande")
    for name, text in COMMANDS.items():
        command = commands.add_parser(name, help=text, description=text)
        command.add_argument("-v", "--verbeux", action="store_true", help="journal détaillé")
        if name in SELECTIVE:
            command.add_argument(
                "--sources", nargs="+", metavar="ID", help="se limite à certaines sources"
            )
        if name not in ("audit", "sources", "download"):
            command.add_argument(
                "--annees",
                type=_years,
                metavar="AAAA[-AAAA]",
                help="remplace la période de config/pipeline.yaml",
            )
        if name in ("download", "extract"):
            command.add_argument("--forcer", action="store_true", help="ignore les fichiers connus")
        if name == "run-all":
            command.add_argument(
                "--hors-ligne", action="store_true", help="part des fichiers déjà dans Bronze"
            )
    return parser


def show(rows: list[dict[str, object]]) -> None:
    """Print a plain aligned table."""
    print(pd.DataFrame(rows).to_string(index=False) if rows else "Rien à afficher.")


def _audit(config: Config, options: argparse.Namespace) -> int:
    rows = pipeline.audit(config, options.sources)
    show(rows)
    down = {row["source"] for row in rows if row["etat"] == "indisponible"}
    return int(any(config.sources[source].get("obligatoire", True) for source in down))


def _sources(config: Config, options: argparse.Namespace) -> int:
    for key, source in config.active_sources(options.sources).items():
        need = "obligatoire" if source.get("obligatoire", True) else "facultative"
        print(f"{key} ({need})")
        for name in ("libelle", "producteur", "licence", "usage", "page"):
            print(f"  {name:<11}{source[name]}")
        files = ", ".join(f"{r['id']} [{r['periode']}]" for r in source["ressources"])
        print(f"  {'fichiers':<11}{files}\n")
    return 0


def _download(config: Config, options: argparse.Namespace) -> int:
    results = pipeline.download(
        config, getattr(options, "sources", None), getattr(options, "forcer", False)
    )
    for entry, fetched in results:
        size = f"{entry.taille_octets / 1e6:,.1f}".replace(",", " ").replace(".", ",")
        state = "téléchargé" if fetched else "déjà présent"
        print(f"{entry.source:<14}{entry.ressource:<20}{size:>10} Mo  {state}")
    return 0


def _extract(config: Config, options: argparse.Namespace) -> int:
    result = pipeline.extract(
        config, getattr(options, "sources", None), getattr(options, "forcer", False)
    )
    show([{k: v for k, v in row.items() if k != "illisibles"} for row in result.stats])
    for failure in result.failures:
        print(f"Quarantaine : {failure['document']} ({failure['motif']})")
    return 0


def _transform(config: Config, options: argparse.Namespace) -> int:
    result = pipeline.transform(config)
    for name, table in result.tables.items():
        print(f"{name:<34}{number(len(table)):>10} lignes")
    rejected = int(result.rejects["lignes"].sum())
    print(f"Lignes rejetées : {rejected} ; documents en quarantaine : {len(result.failures)}")
    return 0


def _show_checks(checks: pd.DataFrame) -> None:
    for row in checks.itertuples():
        if row.statut != PASSED:
            print(f"{row.statut} [{row.niveau}] {row.controle} {row.libelle} : {row.mesure}")
    passed = int((checks["statut"] == PASSED).sum())
    failed = int((checks["statut"] == FAILED).sum())
    print(f"Contrôles réussis : {passed} ; échoués : {failed} ; total : {len(checks)}")


def _validate(config: Config, options: argparse.Namespace) -> int:
    _show_checks(pipeline.validate(config))
    return 0


def _build(config: Config, options: argparse.Namespace) -> int:
    _show_checks(pipeline.build(config))
    print(f"Base Gold : {config.paths.database}")
    return 0


def _export(config: Config, options: argparse.Namespace) -> int:
    for name, rows in pipeline.export(config).items():
        print(f"{name:<38}{number(rows):>10} lignes")
    files = [path for path in config.paths.powerbi.iterdir() if path.is_file()]
    size = sum(path.stat().st_size for path in files) / 1e6
    print(f"{len(files)} fichiers, {size:.1f} Mo : {config.paths.powerbi}".replace(".", ",", 1))
    return 0


def _run_all(config: Config, options: argparse.Namespace) -> int:
    steps = [
        ("Téléchargement", _download),
        ("Extraction", _extract),
        ("Couche Silver", _transform),
        ("Contrôles", _validate),
        ("Couche Gold", _build),
        ("Export Power BI", _export),
    ]
    if options.hors_ligne:
        steps = steps[1:]
    for position, (title, step) in enumerate(steps, 1):
        start = time.perf_counter()
        print(f"\n[{position}/{len(steps)}] {title}")
        step(config, options)
        print(f"Durée : {time.perf_counter() - start:.1f} s")
    return 0


HANDLERS = {
    "audit": _audit,
    "sources": _sources,
    "download": _download,
    "extract": _extract,
    "transform": _transform,
    "validate": _validate,
    "build": _build,
    "export-powerbi": _export,
    "run-all": _run_all,
}


def main(argv: Sequence[str] | None = None) -> int:
    """Run one command. Return 0, 1 for an expected failure, 2 for a usage error."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    options = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.INFO if options.verbeux else logging.WARNING,
        format="%(levelname)s %(name)s : %(message)s",
    )
    try:
        config = load_config(years=getattr(options, "annees", None))
        return HANDLERS[options.commande](config, options)
    except ERRORS as error:
        print(f"Erreur : {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
