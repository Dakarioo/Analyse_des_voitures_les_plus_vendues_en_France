"""Chaîne complète sur des sources synthétiques."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import duckdb
import pandas as pd
import pytest

from src import pipeline
from src.export.powerbi import ExportError, verify
from src.ingestion.http import SourceUnavailable
from src.modeling.schema import TABLES
from src.transformation import silver
from src.utils.config import Config
from src.validation.checks import QualityError
from src.validation.report import NAME
from tests.fabrique import CARS, aee_rows, record, write_aee, write_insee


def query(config: Config, sql: str) -> pd.DataFrame:
    with duckdb.connect(str(config.paths.database), read_only=True) as db:
        return db.execute(sql).df()


def digests(config: Config) -> dict[str, str]:
    files = [*config.paths.powerbi.iterdir(), config.paths.reports / NAME]
    return {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in files}


def replace_aee(config: Config, rows: list[dict[str, object]]) -> None:
    """Publie une nouvelle version synthétique du fichier AEE de 2020."""
    path = write_aee(config.paths.bronze / "aee_co2" / "nouveau" / "a2020.zip", rows)
    resource = config.sources["aee_co2"]["ressources"][0]
    record(config, "aee_co2", resource, path)


def test_gold_has_every_declared_table_and_column(built: Config) -> None:
    for table in TABLES:
        found = query(built, f"DESCRIBE {table.name}")
        assert found["column_name"].tolist() == table.names
        assert found["column_type"].tolist() == [column.type for column in table.columns]


def test_dimensions(built: Config) -> None:
    years = query(built, "SELECT * FROM dim_annee ORDER BY annee").set_index("annee")
    assert years["annee_complete"].to_dict() == {2020: True, 2021: True, 2022: False}
    assert years["mois_disponibles"].tolist() == [12, 12, 2]
    assert years["statut_aee"].tolist() == ["Définitif", "Provisoire", "Absent"]
    assert query(built, "SELECT count(*) AS n FROM dim_date")["n"][0] == 366 + 365 + 365
    places = query(built, "SELECT * FROM dim_geographie")
    assert len(places) == 102
    assert {"01", "2A", "974", "00"} <= set(places["code_departement"])
    models = query(built, "SELECT * FROM dim_modele").set_index("modele_complet")
    assert models.loc["Toyota Yaris", "libelles_source"] == 2
    assert not models.loc["Mini (gamme non précisée)", "gamme_identifiee"]


def test_facts_keep_the_volumes_of_the_sources(built: Config) -> None:
    found = query(
        built,
        "SELECT annee, modele_complet, sum(volume)::INT AS volume FROM "
        "fait_immatriculations_modeles JOIN dim_modele USING (id_modele) GROUP BY ALL",
    ).set_index(["annee", "modele_complet"])["volume"]
    assert found[2020, "Peugeot 208"] == 400
    assert found[2021, "Renault Clio"] == 400
    assert found.groupby("annee").sum().to_dict() == {
        year: sum(car[-1] for car in cars) for year, cars in CARS.items()
    }


def test_cumulative_restarts_every_january(built: Config) -> None:
    months = query(built, "SELECT * FROM fait_marche_mensuel ORDER BY date")
    assert months["cumul_annuel"].iloc[[11, 12, 23, 25]].tolist() == [1000, 83, 1000, 140]


def test_foreign_keys_are_enforced_by_the_database(built: Config, tmp_path: Path) -> None:
    copy = tmp_path / "copie.duckdb"
    copy.write_bytes(built.paths.database.read_bytes())
    with duckdb.connect(str(copy)) as db, pytest.raises(duckdb.ConstraintException):
        db.execute("INSERT INTO fait_immatriculations_modeles VALUES (2020, 1, 999999, 1, 1, 5)")


def test_every_label_keeps_its_rule(built: Config) -> None:
    links = query(built, "SELECT * FROM ref_correspondance_modeles")
    assert set(links["libelle_source"]) == {car[1] for cars in CARS.values() for car in cars}
    assert (links["regle_modele"] != "").all()


def test_exports_match_their_schema(built: Config) -> None:
    folder = built.paths.powerbi
    verify(folder)
    schema = json.loads((folder / "schema.json").read_text(encoding="utf-8"))
    assert len(list(folder.iterdir())) == 2 * len(schema["tables"]) + 1
    raw = (folder / "dim_geographie.csv").read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert "Réunion".encode() in raw
    assert (
        (folder / "dim_date.csv")
        .read_text(encoding="utf-8")
        .splitlines()[1]
        .startswith("2020-01-01,2020,1,1,janvier")
    )


def test_damaged_export_is_detected(built: Config, tmp_path: Path) -> None:
    for path in built.paths.powerbi.iterdir():
        (tmp_path / path.name).write_bytes(path.read_bytes())
    target = tmp_path / "dim_marque.csv"
    target.write_text(target.read_text(encoding="utf-8").rsplit("\n", 2)[0] + "\n", "utf-8")
    with pytest.raises(ExportError, match="dim_marque"):
        verify(tmp_path)


def test_running_twice_changes_nothing(built: Config) -> None:
    before = digests(built)
    pipeline.transform(built)
    pipeline.validate(built)
    pipeline.build(built)
    pipeline.export(built)
    assert digests(built) == before


def test_invalid_rows_go_to_quarantine_with_a_reason(project: Config) -> None:
    rows = aee_rows(2020)
    van = rows[0] | {"ID": 1, "Ct": "N1", "R": 7}
    steam = rows[0] | {"ID": 2, "Ft": "steam", "R": 3}
    empty = rows[0] | {"ID": 3, "Mk": "FIAT", "R": 0}
    replace_aee(project, [*rows, van, steam, empty])
    result = pipeline.transform(project)
    assert dict(zip(result.rejects["motif"], result.rejects["volume"], strict=True)) == {
        "categorie_hors_perimetre": 7,
        "energie_inconnue": 3,
        "volume_invalide": 0,
    }
    assert len(silver.read(project).rejects) == 3
    pipeline.validate(project)  # rejetées et comptées : la conservation est respectée


def test_critical_failure_blocks_gold(project: Config) -> None:
    replace_aee(project, aee_rows(2020)[:1])  # moitié du marché absente
    pipeline.transform(project)
    with pytest.raises(QualityError, match="A2"):
        pipeline.validate(project)
    with pytest.raises(QualityError):
        pipeline.build(project)
    assert not project.paths.database.exists()
    assert "Échoué" in (project.paths.reports / NAME).read_text(encoding="utf-8")


def test_repeated_source_rows_block_gold(project: Config) -> None:
    replace_aee(project, aee_rows(2020) + aee_rows(2020)[-1:])
    pipeline.transform(project)
    with pytest.raises(QualityError, match="S5"):
        pipeline.validate(project)


def test_unreadable_pdf_is_isolated_without_stopping(project: Config) -> None:
    path = write_insee(project.paths.bronze / "insee_tef" / "faux" / "tef.pdf", psa="928,8")
    record(project, "insee_tef", project.sources["insee_tef"]["ressources"][0], path)
    result = pipeline.transform(project)
    assert result.failures["motif"].str.contains("PSA").all()
    checks = pipeline.validate(project).set_index("controle")["statut"]
    assert (checks["S6"], checks["A6"]) == ("Échoué", "Non exécuté")


def test_missing_bronze_file_names_the_command_to_run(project: Config) -> None:
    project.paths.manifest.unlink()
    with pytest.raises(SourceUnavailable, match="download"):
        pipeline.transform(project)


def test_disabled_mandatory_source_is_refused(project: Config) -> None:
    project.sources["sdes_mensuel"]["actif"] = False
    with pytest.raises(ValueError, match="sdes_mensuel"):
        pipeline.transform(project)
