"""Extraction of the manufacturer table from Insee PDF sheets.

Pages have two columns of independent tables, so the text order of the file mixes them.
The table is therefore rebuilt from word coordinates, then checked against its own totals.
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
import pymupdf

from src.transformation.numbers import parse_number

ANCHOR = "selon le constructeur"
END = "Total des immatriculations"
YEAR = re.compile(r"(?:19|20)\d{2}")
NUMERIC = re.compile(r"[\d,.]+")
SAME_LINE = 3.0  # points
SAME_NUMBER = 5.0  # widest gap between two groups of digits of one number
ROUNDING = 1.6  # thousands: three rounded figures can drift by 1.5

type Word = tuple[float, float, float, str]  # x0, x1, y, text


class PdfExtractionError(RuntimeError):
    """The table could not be rebuilt with certainty. The document must be set aside."""


def extract_manufacturers(path: Path) -> pd.DataFrame:
    """Return `constructeur, annee, volume_milliers, part_pct` for one document."""
    with pymupdf.open(path) as document:
        for page in document:
            if hits := page.search_for(ANCHOR):
                lines = _table_lines(page, hits[0])
                break
        else:
            raise PdfExtractionError(f"{path.name} : tableau « {ANCHOR} » introuvable")
    table = _read_rows(lines, path.name)
    _check(table, path.name)
    return table


def _table_lines(page: pymupdf.Page, title: pymupdf.Rect) -> list[list[Word]]:
    """Group the words of the table by line, leaving out the neighbouring column."""
    words = [(w[0], w[2], (w[1] + w[3]) / 2, w[4]) for w in page.get_text("words")]
    middle = (title.y0 + title.y1) / 2
    heading = [w for w in words if -14 < w[2] - middle < 3 and w[0] < title.x1 + 80]
    left = min(w[0] for w in heading if w[0] > title.x0 - 60) - 3
    ends = [w[2] for w in words if w[3] == "immatriculations" and w[2] > middle and w[0] > left]
    if not ends:
        raise PdfExtractionError(f"Ligne « {END} » introuvable")
    bottom = min(ends) + SAME_LINE
    band = [w for w in words if middle + 4 < w[2] <= bottom and w[0] >= left]
    # The gutter is the first vertical strip without any word, right of the "en %" column.
    percent = [w[1] for w in band if w[3] == "%" and w[0] < title.x1 + 90]
    if not percent:
        raise PdfExtractionError("Colonne « en % » introuvable")
    right = max(percent) + 10
    lines: list[list[Word]] = []
    for word in sorted((w for w in band if w[1] <= right), key=lambda w: w[2]):
        if lines and abs(lines[-1][0][2] - word[2]) <= SAME_LINE:
            lines[-1].append(word)
        else:
            lines.append([word])
    return [sorted(line) for line in lines]


def _read_rows(lines: list[list[Word]], name: str) -> pd.DataFrame:
    years = [int(w[3]) for line in lines for w in line if YEAR.fullmatch(w[3])]
    if len(years) != 2 or years[1] != years[0] + 1:
        raise PdfExtractionError(f"{name} : années attendues introuvables ({years})")
    rows = []
    for line in lines:
        label = " ".join(w[3] for w in line if not NUMERIC.fullmatch(w[3]))
        label = label.removeprefix("dont : ").strip()
        numbers = _numbers(line)
        if not label or label.startswith("en ") or not numbers:
            continue
        if len(numbers) != 3:
            raise PdfExtractionError(f"{name} : {len(numbers)} valeurs pour « {label} »")
        rows.append((label, years[0], numbers[0], None))
        rows.append((label, years[1], numbers[1], numbers[2]))
    return pd.DataFrame(rows, columns=["constructeur", "annee", "volume_milliers", "part_pct"])


def _numbers(line: list[Word]) -> list[float]:
    """Join the groups of digits separated by a thin space, then parse them."""
    groups: list[tuple[float, str]] = []
    for x0, x1, _, text in line:
        if not NUMERIC.fullmatch(text):
            continue
        if groups and x0 - groups[-1][0] < SAME_NUMBER:
            groups[-1] = (x1, groups[-1][1] + text)
        else:
            groups.append((x1, text))
    return [value for _, text in groups if (value := parse_number(text)) is not None]


def _check(table: pd.DataFrame, name: str) -> None:
    """Refuse a table whose parts do not add up to its totals."""
    wide = table.pivot(index="annee", columns="constructeur", values="volume_milliers")
    names = {
        "françaises": "Voitures de marques françaises",
        "étrangères": "Voitures de marques étrangères",
    }
    needed = {"PSA", "Peugeot", "Citroën", "Renault", END, *names.values()}
    if missing := needed - set(wide.columns):
        raise PdfExtractionError(f"{name} : lignes absentes {sorted(missing)}")
    gaps = {
        "PSA": wide["Peugeot"] + wide["Citroën"] - wide["PSA"],
        END: wide[names["françaises"]] + wide[names["étrangères"]] - wide[END],
    }
    for label, gap in gaps.items():
        if gap.abs().max() > ROUNDING:
            raise PdfExtractionError(f"{name} : « {label} » ne correspond pas à ses composantes")
    last = table.dropna(subset=["part_pct"]).set_index("constructeur")
    computed = 100 * last["volume_milliers"] / last.loc[END, "volume_milliers"]
    if (computed - last["part_pct"]).abs().max() > 0.15:
        raise PdfExtractionError(f"{name} : parts de marché incohérentes avec les volumes")
