"""Market indicators. Each formula states the denominator it relies on."""

from __future__ import annotations

import pandas as pd


def share(part: pd.Series, whole: pd.Series) -> pd.Series:
    """Percentage of a total measured on the same scope.

    A part above its total means that the two figures do not share a scope: refused.
    """
    if (whole <= 0).any() or whole.isna().any():
        raise ValueError("Part de marché sans dénominateur")
    if (part > whole).any():
        raise ValueError("Part supérieure à son total : périmètres différents")
    return 100 * part / whole


def growth(current: pd.Series, previous: pd.Series) -> pd.Series:
    """Percentage change. Undefined, hence missing, when nothing was sold before."""
    return 100 * (current - previous) / previous.where(previous > 0)


def scope_gaps(models: pd.Series, market: pd.Series, threshold: float) -> pd.DataFrame:
    """Compare two yearly totals and locate the changes of scope.

    Both series are indexed by year. A break is a move of the gap larger than `threshold`
    points. The homogeneous period starts at the last break.
    """
    gap = growth(models.astype(float), market.astype(float)).sort_index()
    broken = gap.diff().abs() > threshold
    last_break = max((year for year, value in broken.items() if value), default=gap.index.min())
    return pd.DataFrame(
        {"ecart_pct": gap, "rupture": broken, "homogene": gap.index >= last_break},
        index=gap.index,
    )


def yearly_indicators(
    volumes: pd.DataFrame, key: str, totals: pd.Series, reliable: pd.Series, ranked: pd.Series
) -> pd.DataFrame:
    """Compute share, rank, cumulative share and year-on-year changes.

    `volumes` has the columns annee, `key` and volume. `totals` gives the volume of the
    whole source by year, `reliable` tells whether a year compares with the previous one,
    and `ranked` (by key) whether an item takes part in the ranking.
    """
    table = volumes.sort_values(["annee", "volume", key], ascending=[True, False, True])
    table = table.reset_index(drop=True)
    table["part_marche_pct"] = share(table["volume"], table["annee"].map(totals))

    listed = table[table[key].map(ranked)]
    by_year = listed.groupby("annee")
    table["rang"] = by_year["volume"].rank(method="min", ascending=False).astype("Int64")
    table["part_cumulee_pct"] = by_year["part_marche_pct"].cumsum()

    before = table[["annee", key, "volume", "rang"]].assign(annee=table["annee"] + 1)
    table = table.merge(before, on=["annee", key], how="left", suffixes=("", "_precedent"))
    # Absent last year means zero, except in the first year where nothing is known.
    known = table["annee"] > table["annee"].min()
    previous = table["volume_precedent"].fillna(0).where(known).astype("Int64")
    table["volume_precedent"] = previous
    table["evolution_volume"] = table["volume"] - previous
    table["evolution_pct"] = growth(table["volume"], previous.astype("Float64")).astype("Float64")
    table["variation_rang"] = table["rang_precedent"] - table["rang"]
    table["comparaison_fiable"] = table["annee"].map(reliable).astype(bool)
    return table.drop(columns="rang_precedent")


def concentration(indicators: pd.DataFrame, top: int) -> pd.Series:
    """Share of the first `top` items of each year, exact even when ranks are tied."""
    listed = indicators.dropna(subset=["rang"]).sort_values(["annee", "rang"])
    return listed.groupby("annee").head(top).groupby("annee")["part_marche_pct"].sum()


def herfindahl(indicators: pd.DataFrame) -> pd.Series:
    """Herfindahl-Hirschman index: sum of squared shares, from 0 to 10,000."""
    return (indicators["part_marche_pct"] ** 2).groupby(indicators["annee"]).sum()
