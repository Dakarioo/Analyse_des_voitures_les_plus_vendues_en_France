"""Commandes : aide, sélection, codes de retour."""

from __future__ import annotations

import pytest

from src import cli, pipeline
from src.ingestion.http import HttpClient, SourceUnavailable
from src.utils.config import Config


@pytest.fixture
def here(project: Config, monkeypatch: pytest.MonkeyPatch) -> Config:
    """Fait porter les commandes sur le projet synthétique."""
    monkeypatch.setattr(cli, "load_config", lambda years=None: project)
    return project


def test_help_lists_every_command(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stop:
        cli.main(["--help"])
    assert stop.value.code == 0
    text = capsys.readouterr().out
    assert all(command in text for command in cli.COMMANDS)
    assert set(cli.COMMANDS) == set(cli.HANDLERS)


@pytest.mark.parametrize("years", ["2020-2019", "20", "abc"])
def test_invalid_years_are_a_usage_error(years: str) -> None:
    with pytest.raises(SystemExit) as stop:
        cli.main(["extract", "--annees", years])
    assert stop.value.code == 2


def test_offline_run_builds_everything(here: Config, capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["run-all", "--hors-ligne"]) == 0
    assert here.paths.database.exists()
    assert (here.paths.powerbi / "schema.json").exists()
    assert "[5/5] Export Power BI" in capsys.readouterr().out


def test_commands_in_the_wrong_order_explain_what_is_missing(
    here: Config, capsys: pytest.CaptureFixture[str]
) -> None:
    for command, needed in (("validate", "transform"), ("build", "transform")):
        assert cli.main([command]) == 1
        assert needed in capsys.readouterr().err
    assert cli.main(["export-powerbi"]) == 1
    assert "build" in capsys.readouterr().err


def test_sources_can_be_selected(here: Config, capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["sources", "--sources", "insee_tef"]) == 0
    text = capsys.readouterr().out
    assert "insee_tef (facultative)" in text
    assert "aee_co2" not in text
    assert cli.main(["sources", "--sources", "inconnue"]) == 1


def refuse(self: HttpClient, url: str) -> None:
    raise SourceUnavailable(f"{url} : HTTP 503")


def test_audit_reports_unavailable_sources(
    here: Config, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(HttpClient, "head", refuse)
    monkeypatch.setattr(HttpClient, "get", refuse)
    assert cli.main(["audit"]) == 1
    assert capsys.readouterr().out.count("indisponible") == 5
    assert cli.main(["audit", "--sources", "insee_tef"]) == 0  # source facultative


def test_download_falls_back_on_the_local_version(
    here: Config, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(HttpClient, "head", refuse)
    monkeypatch.setattr(HttpClient, "get", refuse)
    assert not any(fetched for _, fetched in pipeline.download(here))
    here.paths.manifest.unlink()
    assert cli.main(["download"]) == 1
