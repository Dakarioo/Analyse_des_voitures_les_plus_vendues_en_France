"""Exports for Power BI: one CSV and one Parquet file per gold table, with their schema."""

from __future__ import annotations

import json
from pathlib import Path

import duckdb

from src.modeling.schema import TABLES, relationships
from src.utils.config import Config

# SQL type -> type to choose in Power Query.
POWER_QUERY = {
    "INTEGER": "Int64.Type",
    "BIGINT": "Int64.Type",
    "DOUBLE": "type number",
    "BOOLEAN": "type logical",
    "DATE": "type date",
    "VARCHAR": "type text",
}
FORMATS = {
    "encodage": "UTF-8 sans BOM",
    "separateur": ",",
    "decimale": ".",
    "date": "AAAA-MM-JJ",
    "booleen": "true ou false",
    "valeur_absente": "champ vide",
}


class ExportError(RuntimeError):
    """An exported file does not match the declared schema."""


def export(config: Config) -> dict[str, int]:
    """Write every gold table and return the number of rows of each."""
    database = config.paths.database
    if not database.exists():
        raise FileNotFoundError("Base Gold absente : lancer « build »")
    folder = config.paths.powerbi
    folder.mkdir(parents=True, exist_ok=True)
    counts = {}
    with duckdb.connect(str(database), read_only=True) as db:
        db.execute("SET threads = 1")  # stable row order, hence identical files
        for table in TABLES:
            query = (
                f"SELECT {', '.join(table.names)} FROM {table.name} ORDER BY {_order(table.key)}"
            )
            for suffix, options in (
                ("csv", "FORMAT csv, HEADER, DELIMITER ','"),
                ("parquet", "FORMAT parquet, COMPRESSION zstd"),
            ):
                target = (folder / f"{table.name}.{suffix}").as_posix()
                db.execute(f"COPY ({query}) TO '{target}' ({options})")
            counts[table.name] = db.execute(f"SELECT count(*) FROM {table.name}").fetchall()[0][0]
    schema = {
        "formats": FORMATS,
        "tables": [
            {
                "table": table.name,
                "role": table.role,
                "grain": table.grain,
                "cle": list(table.key),
                "lignes": counts[table.name],
                "colonnes": [
                    {
                        "nom": column.name,
                        "type": column.type,
                        "type_power_query": POWER_QUERY[column.type],
                        "vide_possible": column.nullable,
                        "description": column.description,
                    }
                    for column in table.columns
                ],
            }
            for table in TABLES
        ],
        "relations": [
            {"table": table, "colonne": column, "vers": target}
            for table, column, target in relationships()
        ],
    }
    text = json.dumps(schema, ensure_ascii=False, indent=2) + "\n"
    (folder / "schema.json").write_text(text, encoding="utf-8", newline="\n")
    verify(folder)
    return counts


def _order(key: tuple[str, ...]) -> str:
    return ", ".join(key)


def verify(folder: Path) -> None:
    """Read every file back and compare it with the declared schema."""
    schema = json.loads((folder / "schema.json").read_text(encoding="utf-8"))
    with duckdb.connect() as db:
        for table in schema["tables"]:
            expected = {c["nom"]: c["type"] for c in table["colonnes"]}
            types = ", ".join(f"'{name}': '{kind}'" for name, kind in expected.items())
            for suffix in ("csv", "parquet"):
                target = (folder / f"{table['table']}.{suffix}").as_posix()
                reader = (
                    f"read_csv('{target}', header=true, delim=',', columns={{{types}}})"
                    if suffix == "csv"
                    else f"read_parquet('{target}')"
                )
                found = {r[0]: r[1] for r in db.execute(f"DESCRIBE FROM {reader}").fetchall()}
                rows = db.execute(f"SELECT count(*) FROM {reader}").fetchall()[0][0]
                if found != expected or rows != table["lignes"]:
                    raise ExportError(f"{table['table']}.{suffix} : schéma ou volume inattendu")
