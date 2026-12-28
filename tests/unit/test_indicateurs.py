"""Parts de marché, rangs, évolutions et ruptures de périmètre."""

from __future__ import annotations

import pandas as pd
import pytest

from src.modeling.metrics import (
    concentration,
    growth,
    herfindahl,
    scope_gaps,
    share,
    yearly_indicators,
)


@pytest.fixture
def indicators() -> pd.DataFrame:
    volumes = pd.DataFrame(
        [(2020, 1, 50), (2020, 2, 30), (2020, 3, 20), (2021, 1, 40), (2021, 2, 40), (2021, 4, 20)],
        columns=["annee", "id", "volume"],
    )
    return yearly_indicators(
        volumes,
        "id",
        totals=volumes.groupby("annee")["volume"].sum(),
        reliable=pd.Series({2020: False, 2021: True}),
        ranked=pd.Series({1: True, 2: True, 3: False, 4: True}),
    )


def row(table: pd.DataFrame, year: int, key: int) -> pd.Series:
    return table[(table["annee"] == year) & (table["id"] == key)].iloc[0]


def test_shares_use_the_total_of_their_own_scope(indicators: pd.DataFrame) -> None:
    assert indicators.groupby("annee")["part_marche_pct"].sum().tolist() == [100, 100]


def test_share_refuses_a_missing_or_smaller_total() -> None:
    with pytest.raises(ValueError, match="dénominateur"):
        share(pd.Series([1]), pd.Series([0]))
    with pytest.raises(ValueError, match="périmètres"):
        share(pd.Series([11]), pd.Series([10]))


def test_ranks_ties_and_unidentified_models(indicators: pd.DataFrame) -> None:
    assert row(indicators, 2021, 1)["rang"] == row(indicators, 2021, 2)["rang"] == 1
    assert row(indicators, 2021, 4)["rang"] == 3
    assert pd.isna(row(indicators, 2020, 3)["rang"])  # hors classement, mais dans le total


def test_changes_since_the_previous_year(indicators: pd.DataFrame) -> None:
    stable = row(indicators, 2021, 2)
    assert (stable["evolution_volume"], stable["variation_rang"]) == (10, 1)
    assert stable["evolution_pct"] == pytest.approx(100 / 3)
    assert stable["comparaison_fiable"]


def test_new_model_and_first_year_have_no_growth_rate(indicators: pd.DataFrame) -> None:
    new = row(indicators, 2021, 4)
    assert new["volume_precedent"] == 0
    assert pd.isna(new["evolution_pct"])
    assert pd.isna(row(indicators, 2020, 1)["volume_precedent"])


def test_concentration_and_herfindahl(indicators: pd.DataFrame) -> None:
    assert concentration(indicators, 2).to_dict() == {2020: 80, 2021: 80}
    assert herfindahl(indicators)[2020] == 50**2 + 30**2 + 20**2


def test_growth_without_a_base_is_missing() -> None:
    assert growth(pd.Series([10.0]), pd.Series([0.0])).isna().all()


def test_scope_break_starts_a_new_homogeneous_period() -> None:
    market = pd.Series({2018: 1000, 2019: 1000, 2020: 1000, 2021: 1000})
    models = pd.Series({2018: 1000, 2019: 1005, 2020: 1040, 2021: 1042})
    gaps = scope_gaps(models, market, threshold=1.5)
    assert gaps["rupture"].to_dict() == {2018: False, 2019: False, 2020: True, 2021: False}
    assert gaps["homogene"].to_dict() == {2018: False, 2019: False, 2020: True, 2021: True}
