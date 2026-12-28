"""Nombres français, périodes et cumuls."""

from __future__ import annotations

import pytest

from src.transformation.numbers import parse_number
from src.transformation.periods import (
    IncompatiblePeriods,
    Measure,
    Period,
    add_up,
    month_from_cumulative,
    parse_period,
)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("1 331,3", 1331.3),
        ("1\u202f664\u00a0674", 1664674),
        ("174,792", 174.792),
        ("56,2 %", 56.2),
        ("−2,5", -2.5),
        ("+3,1", 3.1),
        ("0", 0),
    ],
)
def test_french_numbers(text: str, expected: float) -> None:
    assert parse_number(text) == expected


@pytest.mark.parametrize("text", ["", "-", "…", "nd", "n.d.", None])
def test_missing_numbers_are_none_and_not_zero(text: str | None) -> None:
    assert parse_number(text) is None


@pytest.mark.parametrize("text", ["abc", "1,2,3", "12 modèles", "1.234,5"])
def test_unreadable_numbers_are_refused(text: str) -> None:
    with pytest.raises(ValueError, match="illisible"):
        parse_number(text)


@pytest.mark.parametrize(
    ("text", "period", "kind"),
    [
        ("2026_11", Period(2026, 11, 11), "mensuel"),
        ("Août 2025", Period(2025, 8, 8), "mensuel"),
        ("janvier à novembre 2026", Period(2026, 1, 11), "cumul"),
        ("mars à mai 2026", Period(2026, 3, 5), "partiel"),
        ("2025", Period(2025, 1, 12), "annuel"),
        ("janvier à décembre 2025", Period(2025, 1, 12), "annuel"),
    ],
)
def test_periods_and_their_kind(text: str, period: Period, kind: str) -> None:
    assert parse_period(text) == period
    assert period.kind == kind


@pytest.mark.parametrize("text", ["13/2025", "2025_13", "décembre à janvier 2025", "bientôt"])
def test_invalid_periods_are_refused(text: str) -> None:
    with pytest.raises(ValueError, match=r"illisible|invalide"):
        parse_period(text)


def measure(first: int, last: int, volume: float, scope: str = "VP", year: int = 2025) -> Measure:
    return Measure(Period(year, first, last), volume, scope)


def test_months_add_up_to_a_traced_cumulative() -> None:
    total = add_up([measure(2, 2, 20), measure(1, 1, 10), measure(3, 3, 30)])
    assert (total.volume, total.period.kind, total.derived) == (60, "cumul", True)


@pytest.mark.parametrize(
    "measures",
    [
        [measure(1, 6, 60), measure(1, 7, 75)],  # deux cumuls
        [measure(1, 1, 10), measure(3, 3, 30)],  # mois manquant
        [measure(1, 1, 10), measure(2, 2, 20, scope="VP + VUL")],
        [measure(1, 1, 10), measure(2, 2, 20, year=2024)],
        [],
    ],
)
def test_incompatible_figures_are_never_added(measures: list[Measure]) -> None:
    with pytest.raises(IncompatiblePeriods):
        add_up(measures)


def test_month_derived_from_two_cumulatives() -> None:
    month = month_from_cumulative(measure(1, 7, 75), measure(1, 6, 60))
    assert (month.volume, month.period, month.derived) == (15, Period(2025, 7, 7), True)


@pytest.mark.parametrize(
    ("current", "previous"),
    [
        (measure(1, 7, 55), measure(1, 6, 60)),  # révision à la baisse
        (measure(1, 8, 90), measure(1, 6, 60)),  # non consécutifs
        (measure(7, 7, 15), measure(1, 6, 60)),  # pas un cumul
        (measure(1, 7, 75, scope="VP + VUL"), measure(1, 6, 60)),
    ],
)
def test_revised_or_mismatched_cumulatives_are_refused(current: Measure, previous: Measure) -> None:
    with pytest.raises(IncompatiblePeriods):
        month_from_cumulative(current, previous)
