"""Statistical periods: monthly figures, year-to-date totals and full years never mix."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass

MONTHS = [
    "janvier",
    "fevrier",
    "mars",
    "avril",
    "mai",
    "juin",
    "juillet",
    "aout",
    "septembre",
    "octobre",
    "novembre",
    "decembre",
]
MONTH = "|".join(MONTHS)


class IncompatiblePeriods(ValueError):
    """Two figures cannot be added or subtracted."""


@dataclass(frozen=True, order=True)
class Period:
    """A range of whole months within one calendar year."""

    year: int
    first: int
    last: int

    def __post_init__(self) -> None:
        if not 1 <= self.first <= self.last <= 12:
            raise ValueError(f"Période invalide : {self}")

    @property
    def kind(self) -> str:
        """`mensuel`, `annuel`, `cumul` (since January) or `partiel` (any other range)."""
        if self.first == self.last:
            return "mensuel"
        if self.first == 1:
            return "annuel" if self.last == 12 else "cumul"
        return "partiel"

    def overlaps(self, other: Period) -> bool:
        return self.year == other.year and self.first <= other.last and other.first <= self.last


@dataclass(frozen=True)
class Measure:
    """A volume, the period it covers and the scope it was measured on."""

    period: Period
    volume: float
    scope: str
    derived: bool = False


def parse_period(text: str) -> Period:
    """Read "2026_11", "novembre 2026", "janvier à juillet 2026" or "2025"."""
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    plain = re.sub(r"\s+", " ", plain).strip().casefold()
    if match := re.fullmatch(r"(?:annee )?(\d{4})", plain):
        return Period(int(match[1]), 1, 12)
    if match := re.fullmatch(r"(\d{4})[-_/](\d{1,2})", plain):
        return Period(int(match[1]), int(match[2]), int(match[2]))
    if match := re.fullmatch(rf"({MONTH}) (\d{{4}})", plain):
        month = MONTHS.index(match[1]) + 1
        return Period(int(match[2]), month, month)
    if match := re.fullmatch(rf"(?:de )?({MONTH}) (?:a|-) ({MONTH}) (\d{{4}})", plain):
        return Period(int(match[3]), MONTHS.index(match[1]) + 1, MONTHS.index(match[2]) + 1)
    raise ValueError(f"Période illisible : {text!r}")


def add_up(measures: Iterable[Measure]) -> Measure:
    """Add adjacent periods of one year. Overlaps, gaps and mixed scopes are refused."""
    ordered = sorted(measures, key=lambda m: m.period)
    if not ordered:
        raise IncompatiblePeriods("Aucune mesure à additionner")
    total = ordered[0]
    for item in ordered[1:]:
        _require_same_scope(total, item)
        if total.period.overlaps(item.period):
            raise IncompatiblePeriods(f"Double comptage : {total.period} et {item.period}")
        if item.period.first != total.period.last + 1:
            raise IncompatiblePeriods(f"Mois manquant entre {total.period} et {item.period}")
        period = Period(total.period.year, total.period.first, item.period.last)
        total = Measure(period, total.volume + item.volume, total.scope, derived=True)
    return total


def month_from_cumulative(current: Measure, previous: Measure) -> Measure:
    """Derive a month as the difference between two consecutive year-to-date totals.

    A negative result reveals a revision of earlier months: it is refused, not corrected.
    """
    _require_same_scope(current, previous)
    if current.period.first != 1 or previous.period.first != 1:
        raise IncompatiblePeriods("Les deux mesures doivent être cumulées depuis janvier")
    if current.period.last != previous.period.last + 1:
        raise IncompatiblePeriods("Les deux cumuls ne sont pas consécutifs")
    volume = current.volume - previous.volume
    if volume < 0:
        raise IncompatiblePeriods(f"Cumul en baisse de {-volume:g} : série révisée")
    month = current.period.last
    return Measure(Period(current.period.year, month, month), volume, current.scope, derived=True)


def _require_same_scope(left: Measure, right: Measure) -> None:
    if left.scope != right.scope or left.period.year != right.period.year:
        raise IncompatiblePeriods("Périmètres ou années différents")
