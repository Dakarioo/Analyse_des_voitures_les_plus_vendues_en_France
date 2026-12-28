"""Fixtures communes. Les sources synthétiques viennent de tests/fabrique.py."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import pipeline
from src.utils.config import Config
from tests.fabrique import make_project


@pytest.fixture
def project(tmp_path: Path) -> Config:
    """Projet neuf, sources synthétiques en Bronze, rien d'autre de construit."""
    return make_project(tmp_path)


@pytest.fixture(scope="session")
def built(tmp_path_factory: pytest.TempPathFactory) -> Config:
    """Projet synthétique entièrement construit, partagé par les tests de lecture."""
    config = make_project(tmp_path_factory.mktemp("projet"), processes=2)
    pipeline.transform(config)
    pipeline.validate(config)
    pipeline.build(config)
    pipeline.export(config)
    return config
