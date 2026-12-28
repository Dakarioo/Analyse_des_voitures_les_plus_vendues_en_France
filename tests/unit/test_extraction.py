"""Lecture des formats sources : ZIP de l'AEE, CSV du SDES et tableaux PDF."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.extraction import aee, insee_pdf, sdes
from src.extraction.runner import covered_years
from tests.fabrique import (
    AEE_COLUMNS,
    CARS,
    aee_rows,
    write_aee,
    write_insee,
    write_monthly,
    write_yearly,
)


def test_aee_keeps_one_country_and_one_status(tmp_path: Path) -> None:
    rows = aee_rows(2020) + aee_rows(2020, "P") + aee_rows(2020, country="DE") + aee_rows(2021)
    found = aee.extract(write_aee(tmp_path / "a.zip", rows), 2020, 2020, "F")
    assert found.rows_read == len(rows)
    assert found.rows_france == len(CARS[2020])
    assert sum(found.table["volume"].to_pylist()) == sum(car[-1] for car in CARS[2020])


def test_aee_counts_repeated_identifiers(tmp_path: Path) -> None:
    archive = write_aee(tmp_path / "a.zip", aee_rows(2020) + aee_rows(2020)[:2])
    assert aee.extract(archive, 2020, 2020, "F").duplicated_ids == 2


def test_aee_refuses_an_unexpected_schema(tmp_path: Path) -> None:
    columns = [name for name in AEE_COLUMNS if name != "Cn"]
    archive = write_aee(tmp_path / "a.zip", aee_rows(2020), columns)
    with pytest.raises(aee.SchemaError, match="Cn"):
        aee.extract(archive, 2020, 2020, "F")


def test_aee_refuses_an_archive_without_the_requested_year(tmp_path: Path) -> None:
    with pytest.raises(aee.SchemaError, match="Aucune ligne"):
        aee.extract(write_aee(tmp_path / "a.zip", aee_rows(2020)), 2021, 2021, "F")


def test_sdes_yearly_excludes_trucks_and_reads_overseas_departments(tmp_path: Path) -> None:
    table, stats = sdes.extract_yearly(write_yearly(tmp_path / "c.csv"), range(2020, 2022))
    assert set(table["code_departement_source"]) == {"75", "974"}
    assert table.groupby("annee")["volume"].sum().to_dict() == {2020: 1000, 2021: 1000}
    assert stats["lignes_collectees"] - stats["lignes_vp"] == 1


def test_sdes_yearly_reports_unreadable_and_duplicated_rows(tmp_path: Path) -> None:
    bad = ["75056", "Paris", "Essence - thermique", "PP", "VP", "VP", "x", "1"]
    _, stats = sdes.extract_yearly(write_yearly(tmp_path / "c.csv", [bad]), range(2020, 2022))
    assert (stats["lignes_illisibles"], stats["lignes_doublons"]) == (1, 1)


def test_sdes_yearly_refuses_a_missing_year(tmp_path: Path) -> None:
    with pytest.raises(aee.SchemaError, match="IMMAT_2022"):
        sdes.extract_yearly(write_yearly(tmp_path / "c.csv"), range(2020, 2023))


def test_sdes_monthly_converts_thousands(tmp_path: Path) -> None:
    table = sdes.extract_monthly(write_monthly(tmp_path / "m.csv"))
    assert table["mois"].iloc[0] == "2020-01"
    assert table["volume_brut"].iloc[0] == 83  # 0,083 millier
    assert len(table) == 26


def test_sdes_monthly_refuses_another_unit(tmp_path: Path) -> None:
    path = write_monthly(tmp_path / "m.csv")
    path.write_text(path.read_text(encoding="utf-8").replace("en milliers", "en unites"), "utf-8")
    with pytest.raises(aee.SchemaError, match="unité"):
        sdes.extract_monthly(path)


def test_pdf_table_is_rebuilt_from_a_two_column_page(tmp_path: Path) -> None:
    table = insee_pdf.extract_manufacturers(write_insee(tmp_path / "t.pdf"))
    volumes = table.pivot(index="constructeur", columns="annee", values="volume_milliers")
    assert volumes.loc["Voitures de marques françaises", 2010] == 1200.5
    assert volumes.loc["Total des immatriculations", 2011] == 2001.0
    assert volumes.loc["Peugeot"].tolist() == [400.2, 350.1]
    assert len(volumes) == 7


def test_pdf_table_with_inconsistent_totals_is_refused(tmp_path: Path) -> None:
    with pytest.raises(insee_pdf.PdfExtractionError, match="PSA"):
        insee_pdf.extract_manufacturers(write_insee(tmp_path / "t.pdf", psa="928,8"))


@pytest.mark.parametrize(
    ("period", "years", "expected"),
    [
        ("2010-2019", range(2015, 2026), range(2015, 2020)),
        ("2020", range(2015, 2026), range(2020, 2021)),
        ("2010-01/2026-11", range(2015, 2026), range(2015, 2026)),
        ("2010-2011", range(2015, 2026), range(2015, 2012)),
    ],
)
def test_covered_years(period: str, years: range, expected: range) -> None:
    assert covered_years(period, years) == expected
