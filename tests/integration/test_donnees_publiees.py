"""Contrôles sur les exports réels du dépôt, et accès aux sources réelles."""

from __future__ import annotations

import pandas as pd
import pytest

from src import pipeline
from src.export.powerbi import verify
from src.modeling.schema import TABLES, relationships
from src.utils.config import ROOT, load_config

EXPORTS = ROOT / "data" / "exports" / "powerbi"


def load(name: str) -> pd.DataFrame:
    return pd.read_parquet(EXPORTS / f"{name}.parquet")


def test_published_exports_match_the_schema() -> None:
    verify(EXPORTS)


def test_published_keys_are_unique_and_resolved() -> None:
    for table in TABLES:
        assert not load(table.name).duplicated(list(table.key)).any(), table.name
    for table, column, target in relationships():
        assert load(table)[column].isin(load(target)[column]).all(), (table, column)


def test_published_totals_agree_between_tables() -> None:
    market = load("indicateurs_marche").set_index("annee")
    places = load("fait_immatriculations_geographiques").groupby("annee")["volume"].sum()
    models = load("fait_immatriculations_modeles").groupby("annee")["volume"].sum()
    months = load("fait_marche_mensuel")
    monthly = months.groupby(pd.to_datetime(months["date"]).dt.year)["volume"].sum()
    assert market["volume_sdes"].equals(places)
    assert market["volume_aee"].equals(models)
    assert monthly.reindex(places.index).equals(places)


def test_dictionary_describes_every_column() -> None:
    text = (ROOT / "docs" / "06_DICTIONNAIRE_DONNEES.md").read_text(encoding="utf-8")
    for table in TABLES:
        section = text.split(f"### {table.name}\n")[1].split("\n### ")[0]
        assert table.grain in section
        for column in table.columns:
            assert f"| `{column.name}` | {column.type} |" in section, (table.name, column.name)
            assert column.description in section, (table.name, column.name)


@pytest.mark.reseau
def test_real_sources_answer() -> None:
    states = {row["ressource"]: row["etat"] for row in pipeline.audit(load_config())}
    assert "indisponible" not in states.values(), states
