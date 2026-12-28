"""Project paths and typed access to the YAML configuration."""

from __future__ import annotations

import csv
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Paths:
    """Locations of the data layers, and of the generated reports."""

    data: Path
    reports: Path = ROOT / "reports"

    @property
    def bronze(self) -> Path:
        return self.data / "bronze"

    @property
    def silver(self) -> Path:
        return self.data / "silver"

    @property
    def extracts(self) -> Path:
        return self.silver / "extraits"

    @property
    def gold(self) -> Path:
        return self.data / "gold"

    @property
    def quarantine(self) -> Path:
        return self.data / "quarantine"

    @property
    def powerbi(self) -> Path:
        return self.data / "exports" / "powerbi"

    @property
    def manifest(self) -> Path:
        return self.bronze / "manifeste.jsonl"

    @property
    def database(self) -> Path:
        return self.gold / "immatriculations.duckdb"


@dataclass(frozen=True)
class Config:
    """Everything a pipeline step needs to know."""

    sources: dict[str, dict[str, Any]]
    settings: dict[str, Any]
    paths: Paths
    config_dir: Path

    def active_sources(self, only: list[str] | None = None) -> dict[str, dict[str, Any]]:
        """Return the enabled sources, optionally restricted to a selection."""
        unknown = set(only or []) - set(self.sources)
        if unknown:
            raise ValueError(f"Source inconnue : {', '.join(sorted(unknown))}")
        return {
            key: source
            for key, source in self.sources.items()
            if source.get("actif", True) and (not only or key in only)
        }

    @property
    def years(self) -> range:
        """Imported years, both ends included."""
        return range(self.settings["annees"]["debut"], self.settings["annees"]["fin"] + 1)

    @property
    def reference_start(self) -> int:
        return int(self.settings["annees"]["reference_debut"])

    def table(self, name: str) -> list[dict[str, str]]:
        """Read one of the CSV reference tables of the configuration folder."""
        with (self.config_dir / name).open(encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))


def load_config(
    config_dir: Path | None = None,
    data_dir: Path | None = None,
    reports_dir: Path | None = None,
    years: tuple[int, int] | None = None,
) -> Config:
    """Load the configuration. `IMMAT_DATA_DIR` can move the data folder to another disk."""
    config_dir = config_dir or ROOT / "config"
    data_dir = data_dir or Path(os.environ.get("IMMAT_DATA_DIR") or ROOT / "data")
    sources = yaml.safe_load((config_dir / "sources.yaml").read_text(encoding="utf-8"))
    settings = yaml.safe_load((config_dir / "pipeline.yaml").read_text(encoding="utf-8"))
    if years:
        settings["annees"] |= {"debut": years[0], "fin": years[1]}
    paths = Paths(data_dir, reports_dir or ROOT / "reports")
    return Config(sources["sources"], settings, paths, config_dir)
