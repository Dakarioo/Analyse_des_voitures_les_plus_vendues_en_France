"""Téléchargements : reprises, versions, pannes. Aucun accès au réseau."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import httpx
import pytest

from src.ingestion.connectors import IntegrityError, build_connector, find_link, verify_entry
from src.ingestion.http import HttpClient, SourceUnavailable
from src.ingestion.manifest import Manifest

SETTINGS = {
    "agent": "test",
    "delai_connexion_s": 1,
    "delai_lecture_s": 1,
    "tentatives": 3,
    "attente_initiale_s": 2,
    "pause_entre_requetes_s": 0,
}
RESOURCE = {"id": "doc", "chemin": "doc.pdf", "fichier": "doc.pdf", "periode": "2020"}
SOURCE = {
    "connecteur": "fichier_http",
    "base": "https://exemple.invalid/",
    "producteur": "Test",
    "licence": "Test",
    "attribution": "Test",
    "ressources": [RESOURCE],
}


class Server:
    """Serveur simulé : un fichier, une version, et le compte des requêtes reçues."""

    def __init__(self, body: bytes = b"%PDF-1.7 contenu", etag: str = "v1") -> None:
        self.body, self.etag, self.gets = body, etag, 0

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            self.gets += 1
        headers = {"ETag": f'"{self.etag}"', "Content-Length": str(len(self.body))}
        return httpx.Response(200, stream=httpx.ByteStream(self.body), headers=headers)


def client(handler: Callable[[httpx.Request], httpx.Response], waits: list | None = None):
    sleep = waits.append if waits is not None else lambda _: None
    return HttpClient(SETTINGS, transport=httpx.MockTransport(handler), sleep=sleep)


def test_same_version_is_downloaded_once(tmp_path: Path) -> None:
    server = Server()
    connector = build_connector("src", SOURCE, client(server), tmp_path)
    first, fetched = connector.fetch(RESOURCE)
    second, fetched_again = connector.fetch(RESOURCE)
    assert (fetched, fetched_again, server.gets) == (True, False, 1)
    assert first == second
    assert verify_entry(tmp_path, first)


def test_new_version_never_overwrites_the_previous_one(tmp_path: Path) -> None:
    server = Server()
    connector = build_connector("src", SOURCE, client(server), tmp_path)
    old, _ = connector.fetch(RESOURCE)
    server.body, server.etag = b"%PDF-1.7 autre contenu", "v2"
    new, _ = connector.fetch(RESOURCE)
    assert old.fichier != new.fichier
    assert verify_entry(tmp_path, old)
    assert verify_entry(tmp_path, new)
    assert Manifest(tmp_path / "manifeste.jsonl").latest("src", "doc") == new


def test_altered_file_is_detected(tmp_path: Path) -> None:
    entry, _ = build_connector("src", SOURCE, client(Server()), tmp_path).fetch(RESOURCE)
    (tmp_path / entry.fichier).write_bytes(b"%PDF-1.7 modifie")
    assert not verify_entry(tmp_path, entry)


def test_web_page_instead_of_a_document_is_refused(tmp_path: Path) -> None:
    page = Server(b"<!DOCTYPE html><html>Service en maintenance</html>")
    with pytest.raises(IntegrityError):
        build_connector("src", SOURCE, client(page), tmp_path).fetch(RESOURCE)
    assert not Manifest(tmp_path / "manifeste.jsonl").entries()


def test_temporary_failure_is_retried_with_growing_waits() -> None:
    waits: list[float] = []
    answers = iter([503, 503, 200])
    with client(lambda _: httpx.Response(next(answers), text="ok"), waits) as http:
        assert http.get("https://exemple.invalid/").text == "ok"
    assert waits[:2] == [2, 4]


@pytest.mark.parametrize(("status", "calls"), [(503, 3), (404, 1)])
def test_unavailable_source_raises_a_clear_error(status: int, calls: int) -> None:
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(status)

    with client(handler) as http, pytest.raises(SourceUnavailable, match=f"HTTP {status}"):
        http.head("https://exemple.invalid/doc")
    assert len(seen) == calls


def test_interrupted_download_resumes_where_it_stopped(tmp_path: Path) -> None:
    body = b"0123456789"
    ranges = []

    def handler(request: httpx.Request) -> httpx.Response:
        asked = request.headers.get("range")
        ranges.append(asked)
        if asked is None:  # coupure après quatre octets
            stream = httpx.ByteStream(body[:4])
            return httpx.Response(200, stream=stream, headers={"content-length": "10"})
        return httpx.Response(206, stream=httpx.ByteStream(body[int(asked[6:-1]) :]))

    with client(handler) as http:
        result = http.download("https://exemple.invalid/f", tmp_path / "f.bin", "v1")
    assert (tmp_path / "f.bin").read_bytes() == body
    assert (ranges, result.size) == ([None, "bytes=4-"], 10)


def test_link_is_found_by_its_label() -> None:
    page = '<a href="/media/1/download">Autre</a><a href="/media/2/download"><b>Données</b> CSV</a>'
    assert find_link(page, "données csv") == "/media/2/download"
    with pytest.raises(SourceUnavailable):
        find_link(page, "absent")
