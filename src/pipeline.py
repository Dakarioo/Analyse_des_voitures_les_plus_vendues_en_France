"""The pipeline steps, in the order in which they run."""

from __future__ import annotations

import logging

import duckdb
import pandas as pd

from src.export import powerbi
from src.extraction.runner import Extracts, extract_all
from src.ingestion.connectors import build_connector
from src.ingestion.http import HttpClient, SourceUnavailable
from src.ingestion.manifest import Entry, Manifest
from src.modeling import gold
from src.transformation import silver as silver_layer
from src.transformation.silver import Silver
from src.utils.config import Config
from src.validation import report
from src.validation.checks import check_gold, check_silver, require, to_frame

logger = logging.getLogger(__name__)


def audit(config: Config, only: list[str] | None = None) -> list[dict[str, str]]:
    """Ask each source what it publishes today and compare it with the bronze layer."""
    manifest = Manifest(config.paths.manifest)
    rows = []
    with HttpClient(config.settings["reseau"]) as client:
        for source_id, source in config.active_sources(only).items():
            connector = build_connector(source_id, source, client, config.paths.bronze)
            for resource in connector.resources:
                known = manifest.latest(source_id, resource["id"])
                try:
                    remote = connector.describe(resource)
                except SourceUnavailable as error:
                    state, published, detail = "indisponible", "", str(error)
                else:
                    published, detail = remote.published, remote.url
                    if known is None:
                        state = "à télécharger"
                    elif known.version_document == remote.version:
                        state = "à jour"
                    else:
                        state = "nouvelle version"
                rows.append(
                    {
                        "source": source_id,
                        "ressource": resource["id"],
                        "periode": str(resource["periode"]),
                        "etat": state,
                        "publication": published,
                        "detail": detail,
                    }
                )
    return rows


def download(
    config: Config, only: list[str] | None = None, force: bool = False
) -> list[tuple[Entry, bool]]:
    """Fetch what is new. An unreachable source falls back on its last bronze version."""
    results = []
    manifest = Manifest(config.paths.manifest)
    with HttpClient(config.settings["reseau"]) as client:
        for source_id, source in config.active_sources(only).items():
            connector = build_connector(source_id, source, client, config.paths.bronze)
            for resource in connector.resources:
                try:
                    results.append(connector.fetch(resource, force))
                except SourceUnavailable as error:
                    known = manifest.latest(source_id, resource["id"])
                    if known is None or not (config.paths.bronze / known.fichier).exists():
                        raise
                    logger.warning("Source indisponible, version locale conservée : %s", error)
                    results.append((known, False))
    return results


def extract(config: Config, only: list[str] | None = None, force: bool = False) -> Extracts:
    """Read the bronze files. Unchanged files come from the cache."""
    return extract_all(config, only, force)


def transform(config: Config) -> Silver:
    """Build the silver layer and the quarantine."""
    result = silver_layer.build(config, extract_all(config))
    silver_layer.write(config, result)
    return result


def validate(config: Config) -> pd.DataFrame:
    """Check the silver layer, write the report, and fail on a critical error."""
    result = silver_layer.read(config)
    checks = check_silver(config, result)
    report.write(config, result, to_frame(checks))
    require(checks)
    return to_frame(checks)


def build(config: Config) -> pd.DataFrame:
    """Build the gold layer, unless a critical check fails before or after its construction.

    The database is written aside and replaces the previous one only once it is sound.
    """
    result = silver_layer.read(config)
    checks = check_silver(config, result)
    require(checks)

    database = config.paths.database
    partial = database.with_suffix(".partiel")
    gold.write(partial, gold.build(config, result, to_frame(checks)))
    with duckdb.connect(str(partial)) as db:
        checks += check_gold(db, result)
        table = to_frame(checks)
        db.register("resultats", table)
        db.execute("DELETE FROM ref_controles_qualite")
        db.execute("INSERT INTO ref_controles_qualite SELECT * FROM resultats")
    report.write(config, result, table)
    try:
        require(checks)
    except Exception:
        partial.unlink()
        raise
    partial.replace(database)
    return table


def export(config: Config) -> dict[str, int]:
    """Write the Power BI files from the gold layer."""
    return powerbi.export(config)
