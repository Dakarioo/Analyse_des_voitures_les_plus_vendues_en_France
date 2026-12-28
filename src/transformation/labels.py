"""Controlled normalisation of makes, models and energies.

Every decision comes from a rule written in `config/`, and its identifier travels with the
result. A label that no rule covers is only tidied up: two different labels are never
merged on the basis of their resemblance.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

TIDIED = "libelle_nettoye"
EMPTY = "non_renseigne"
UNKNOWN_MODEL = "Non renseigné"
# Placeholders written by the source itself, one of them with a broken accent.
BLANKS = re.compile(r"(UNKNOWN|N\/?A|NON RENSEIGN\S*|-)?")

Row = Mapping[str, str]


def clean(text: object) -> str:
    """Upper case, without accents or repeated spaces: the form used for comparisons.

    A missing value, None or NaN, gives an empty string.
    """
    plain = unicodedata.normalize("NFKD", text if isinstance(text, str) else "")
    plain = "".join(c for c in plain if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", plain).strip().upper()


def tidy(label: str) -> str:
    """Make an upper-case label readable. Short words and codes keep their capitals."""
    return " ".join(
        word.capitalize() if word.isalpha() and len(word) > 3 else word for word in label.split()
    )


@dataclass(frozen=True)
class Match:
    """A normalised value and the rule that produced it."""

    value: str
    rule: str


@dataclass(frozen=True)
class _Rule:
    id: str
    key: str
    pattern: re.Pattern[str]
    value: str
    first: int
    last: int

    def applies(self, label: str, year: int) -> bool:
        return self.first <= year <= self.last and bool(self.pattern.search(label))


def _bounds(row: Row) -> tuple[int, int]:
    return int(row.get("annee_min") or 0), int(row.get("annee_max") or 9999)


class Brands:
    """Maps the make declared by a source to a commercial make."""

    def __init__(self, rows: Iterable[Row]) -> None:
        self._rules: dict[str, list[_Rule]] = {}
        for row in rows:
            key = clean(row["marque_source"])
            pattern = re.compile(row["motif_libelle"])
            suffix = f" ~ {row['motif_libelle']}" if row["motif_libelle"] else ""
            rule = _Rule(f"marque:{key}{suffix}", key, pattern, row["marque"], 0, 9999)
            self._rules.setdefault(key, []).append(rule)

    def match(self, brand: object, label: object = "") -> Match:
        key = clean(brand)
        if not key:
            return Match("Non renseignée", EMPTY)
        for rule in self._rules.get(key, []):
            if rule.pattern.search(clean(label)):
                return Match(rule.value, rule.id)
        return Match(tidy(key), TIDIED)


class Models:
    """Maps the commercial name declared by a source to a model range."""

    def __init__(self, rows: Iterable[Row]) -> None:
        self._rules: dict[str, list[_Rule]] = {}
        for row in rows:
            rule = _Rule(
                row["regle"],
                row["marque"],
                re.compile(row["motif"]),
                row["modele"],
                *_bounds(row),
            )
            self._rules.setdefault(rule.key, []).append(rule)

    def match(self, brand: str, brand_label: object, label: object, year: int) -> Match:
        """`brand` is the normalised make, `brand_label` the one written in the source."""
        name = clean(label)
        if BLANKS.fullmatch(name):
            return Match(UNKNOWN_MODEL, EMPTY)
        # "TOYOTA YARIS" and "YARIS" are the same label: the repeated make goes first.
        for prefix in {clean(brand), clean(brand).replace(" & ", "&"), clean(brand_label)}:
            if prefix and name.startswith(f"{prefix} "):
                name = name.removeprefix(f"{prefix} ")
                break
        for rule in self._rules.get(brand, []):
            if rule.applies(name, year):
                found = rule.pattern.search(name)
                return Match(found.expand(rule.value) if found else rule.value, rule.id)
        return Match(tidy(name), TIDIED)


class Energies:
    """Maps the energy declared by a source to a category of `motorisations.csv`."""

    def __init__(self, rows: Iterable[Row]) -> None:
        self._rules = [
            (
                row["source"],
                clean(row["energie_source"]),
                clean(row["mode_energie_source"]),
                *_bounds(row),
                row["code_motorisation"],
            )
            for row in rows
        ]

    def match(self, source: str, energy: object, mode: object, year: int) -> str | None:
        """Return the category, or None when the label is unknown (the row is rejected)."""
        for rule_source, rule_energy, rule_mode, first, last, code in self._rules:
            if (
                (rule_source, rule_energy) == (source, clean(energy))
                and rule_mode in ("", clean(mode))
                and first <= year <= last
            ):
                return code
        return None
