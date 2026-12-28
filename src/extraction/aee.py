"""Extraction of French registrations from the EEA archives.

Each archive holds one CSV of several gigabytes with a row per vehicle (or per group of
identical vehicles before 2017). It is read as a stream: nothing is unpacked on disk.
"""

from __future__ import annotations

import zipfile
from dataclasses import dataclass
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.csv as csv

COUNTRY = "FR"
# Column of the archive -> column of the project.
KEYS = {
    "Year": "annee",
    "Status": "statut_source",
    "Version_file": "version_source",
    "Mh": "constructeur_source",
    "Mk": "marque_source",
    "Cn": "libelle_source",
    "Ct": "categorie_homologuee",
    "Cr": "categorie_immatriculee",
    "Ft": "energie_source",
    "Fm": "mode_energie_source",
}
VOLUME = "R"


class SchemaError(RuntimeError):
    """A source no longer has the expected columns."""


@dataclass(frozen=True)
class AeeExtract:
    """French registrations of one archive, with the figures needed to audit it."""

    table: pa.Table
    rows_read: int
    rows_france: int
    duplicated_ids: int


def extract(archive: Path, first_year: int, last_year: int, status: str) -> AeeExtract:
    """Aggregate the French rows of the requested years and publication status.

    Provisional and final figures of a year may share an archive. Selecting one status is
    what prevents counting every car twice.
    """
    with zipfile.ZipFile(archive) as bundle:
        members = [n for n in bundle.namelist() if n.lower().endswith(".csv")]
        if len(members) != 1:
            raise SchemaError(f"{archive.name} : un seul CSV attendu, {len(members)} trouvé(s)")
        with bundle.open(members[0]) as header:
            names = header.readline().decode("utf-8-sig").strip().replace('"', "").split(";")
        if missing := {"ID", "MS", VOLUME, *KEYS} - set(names):
            raise SchemaError(f"{archive.name} : colonnes absentes {sorted(missing)}")
        with bundle.open(members[0]) as stream:
            return _aggregate(_reader(stream), first_year, last_year, status)


def _reader(stream: object) -> csv.CSVStreamingReader:
    types = dict.fromkeys(["MS", *KEYS], pa.string())
    types |= {"Year": pa.int32(), VOLUME: pa.int64(), "ID": pa.int64()}
    return csv.open_csv(
        stream,
        read_options=csv.ReadOptions(block_size=32 << 20),
        parse_options=csv.ParseOptions(delimiter=";"),
        convert_options=csv.ConvertOptions(column_types=types, include_columns=list(types)),
    )


def _aggregate(
    reader: csv.CSVStreamingReader, first_year: int, last_year: int, status: str
) -> AeeExtract:
    rows_read = 0
    parts: list[pa.Table] = []
    ids: list[pa.Table] = []
    for batch in reader:
        rows_read += batch.num_rows
        mask = pc.and_(
            pc.and_(pc.equal(batch["MS"], COUNTRY), pc.equal(batch["Status"], status)),
            pc.and_(
                pc.greater_equal(batch["Year"], first_year),
                pc.less_equal(batch["Year"], last_year),
            ),
        )
        kept = pa.Table.from_batches([batch.filter(mask)])
        if kept.num_rows:
            ids.append(kept.select(["Year", "ID"]))
            parts.append(kept.group_by(list(KEYS)).aggregate([(VOLUME, "sum"), (VOLUME, "count")]))
    if not parts:
        raise SchemaError(f"Aucune ligne {COUNTRY} de {first_year} à {last_year} ({status})")
    sums = [(f"{VOLUME}_sum", "sum"), (f"{VOLUME}_count", "sum")]
    table = pa.concat_tables(parts).group_by(list(KEYS)).aggregate(sums)
    table = table.rename_columns(
        [
            KEYS.get(n, "volume" if n == f"{VOLUME}_sum_sum" else "lignes_source")
            for n in table.column_names
        ]
    )
    all_ids = pa.concat_tables(ids)
    distinct = all_ids.group_by(["Year", "ID"]).aggregate([]).num_rows
    return AeeExtract(table, rows_read, all_ids.num_rows, all_ids.num_rows - distinct)
