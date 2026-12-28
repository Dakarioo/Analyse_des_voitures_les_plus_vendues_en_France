"""Runs the extractors on the bronze layer and caches their results.

An extract is named after the hash of its bronze file: it is computed once per publication,
and a new publication never reuses the result of the previous one.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd

from src.extraction import aee, insee_pdf, sdes
from src.ingestion.http import SourceUnavailable
from src.ingestion.manifest import Entry, Manifest
from src.utils.config import Config

logger = logging.getLogger(__name__)

# To be raised when an extractor changes: it invalidates the cached extracts.
VERSION = 1

Result = tuple[pd.DataFrame, dict[str, int]]


@dataclass(frozen=True)
class Task:
    """One bronze file to read, and where its extract goes."""

    source: str
    resource: dict[str, Any]
    entry: Entry
    path: Path
    years: range
    target: Path


@dataclass
class Extracts:
    """Extracted tables by source, with the counts and failures of each document."""

    tables: dict[str, pd.DataFrame] = field(default_factory=dict)
    stats: list[dict[str, Any]] = field(default_factory=list)
    failures: list[dict[str, str]] = field(default_factory=list)


def _aee(path: Path, resource: dict[str, Any], years: range) -> Result:
    found = aee.extract(path, years[0], years[-1], resource["statut"])
    table = found.table.to_pandas()
    return table, {
        "lignes_lues": found.rows_read,
        "lignes_retenues": found.rows_france,
        "doublons": found.duplicated_ids,
        "volume": int(table["volume"].sum()),
    }


def _sdes_yearly(path: Path, resource: dict[str, Any], years: range) -> Result:
    table, counts = sdes.extract_yearly(path, years)
    return table, {
        "lignes_lues": counts["lignes_collectees"],
        "lignes_retenues": counts["lignes_vp"],
        "doublons": counts["lignes_doublons"],
        "illisibles": counts["lignes_illisibles"],
        "volume": int(table["volume"].sum()),
    }


def _sdes_monthly(path: Path, resource: dict[str, Any], years: range) -> Result:
    # The months after the last full year are kept: they describe the current year.
    table = sdes.extract_monthly(path)
    kept = table[table["mois"].str[:4].astype(int) >= years[0]].reset_index(drop=True)
    return kept, {
        "lignes_lues": len(table),
        "lignes_retenues": len(kept),
        "doublons": int(kept["mois"].duplicated().sum()),
        "volume": int(kept["volume_brut"].sum()),
    }


def _insee(path: Path, resource: dict[str, Any], years: range) -> Result:
    table = insee_pdf.extract_manufacturers(path)
    table.insert(0, "document", path.name)
    kept = table[table["annee"].isin(years)].reset_index(drop=True)
    return kept, {"lignes_lues": len(table), "lignes_retenues": len(kept), "doublons": 0}


EXTRACTORS: dict[str, Callable[[Path, dict[str, Any], range], Result]] = {
    "aee_co2": _aee,
    "sdes_annuel": _sdes_yearly,
    "sdes_mensuel": _sdes_monthly,
    "insee_tef": _insee,
}


def covered_years(period: str, years: range) -> range:
    """Intersect the period of a resource ("2010-2019", "2020") with the requested years."""
    first, last = int(period[:4]), int(period[-4:]) if "/" not in period else years[-1]
    return range(max(first, years[0]), min(last, years[-1]) + 1)


def _run(task: Task) -> dict[str, int]:
    """Extract one file. Written aside first: an interrupted run leaves no partial cache."""
    table, stats = EXTRACTORS[task.source](task.path, task.resource, task.years)
    task.target.parent.mkdir(parents=True, exist_ok=True)
    table = table.sort_values(list(table.columns)).reset_index(drop=True)
    partial = task.target.with_suffix(".partiel")
    table.to_parquet(partial, index=False)
    task.target.with_suffix(".json").write_text(json.dumps(stats), encoding="utf-8")
    partial.replace(task.target)
    return stats


def plan(config: Config, only: list[str] | None = None) -> list[Task]:
    """List the bronze files to read for the requested sources and years."""
    manifest = Manifest(config.paths.manifest)
    tasks = []
    for source_id, source in config.active_sources(only).items():
        for resource in source["ressources"]:
            years = covered_years(str(resource["periode"]), config.years)
            if not years:
                continue
            entry = manifest.latest(source_id, resource["id"])
            path = config.paths.bronze / entry.fichier if entry else None
            if entry is None or path is None or not path.exists():
                raise SourceUnavailable(
                    f"{source_id}/{resource['id']} absent de Bronze : lancer « download »"
                )
            name = f"{resource['id']}-{entry.sha256[:12]}-{years[0]}-{years[-1]}-v{VERSION}"
            target = config.paths.extracts / source_id / f"{name}.parquet"
            tasks.append(Task(source_id, resource, entry, path, years, target))
    return tasks


def extract_all(config: Config, only: list[str] | None = None, force: bool = False) -> Extracts:
    """Extract every planned file, in parallel, then gather the tables by source.

    A document that cannot be read is set aside when its source is optional. For a
    mandatory source the error stops the pipeline.
    """
    tasks = plan(config, only)
    todo = [t for t in tasks if force or not t.target.exists()]
    failed: dict[Path, Exception] = {}
    if todo:
        logger.info("%d fichier(s) à extraire, %d en cache", len(todo), len(tasks) - len(todo))
        workers = min(config.settings["extraction"]["processus"], len(todo))
        # Starting a process costs more than it saves when there is only one.
        executor = ProcessPoolExecutor if workers > 1 else ThreadPoolExecutor
        with executor(max_workers=workers) as pool:
            jobs = {pool.submit(_run, task): task for task in todo}
            for job, task in jobs.items():
                try:
                    job.result()
                    logger.info("%s : extrait", task.resource["id"])
                except (aee.SchemaError, insee_pdf.PdfExtractionError) as error:
                    if config.sources[task.source].get("obligatoire", True):
                        raise
                    logger.warning("%s : mis en quarantaine (%s)", task.resource["id"], error)
                    failed[task.target] = error

    result = Extracts()
    parts: dict[str, list[pd.DataFrame]] = {}
    for task in tasks:
        if task.target in failed:
            result.failures.append(
                {
                    "source": task.source,
                    "document": task.entry.fichier,
                    "motif": str(failed[task.target]),
                }
            )
            continue
        parts.setdefault(task.source, []).append(pd.read_parquet(task.target))
        stats = json.loads(task.target.with_suffix(".json").read_text(encoding="utf-8"))
        result.stats.append({"source": task.source, "ressource": task.resource["id"], **stats})
    result.tables = {key: pd.concat(tables, ignore_index=True) for key, tables in parts.items()}
    return result
