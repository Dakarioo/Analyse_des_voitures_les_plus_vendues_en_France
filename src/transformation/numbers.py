"""Parsing of numbers written with French typography."""

from __future__ import annotations

import re

SPACES = dict.fromkeys(map(ord, " \t\u00a0\u202f\u2009"))
MISSING = {"", "-", "–", "...", "…", "nd", "n.d.", "ns", "n.s."}
NUMBER = re.compile(r"[+-]?\d+(\.\d+)?")


def parse_number(text: str | None) -> float | None:
    """Convert "1 331,3" to 1331.3. A marker of missing data gives None.

    Anything else that is not a number raises ValueError: a silent zero would be a lie.
    """
    raw = (text or "").strip()
    if raw.casefold() in MISSING:
        return None
    compact = raw.translate(SPACES).removesuffix("%").replace("−", "-").replace("–", "-")
    compact = compact.replace(",", ".")
    if not NUMBER.fullmatch(compact):
        raise ValueError(f"Nombre illisible : {text!r}")
    return float(compact)
