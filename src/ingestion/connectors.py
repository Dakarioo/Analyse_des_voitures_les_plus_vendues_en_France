"""One connector per kind of access. All of them feed the same bronze layer."""

from __future__ import annotations

import html
import logging
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

from src.ingestion.http import HttpClient, SourceUnavailable, sha256_file
from src.ingestion.manifest import Entry, Manifest

logger = logging.getLogger(__name__)

DIDO = "https://data.statistiques.developpement-durable.gouv.fr/dido/api/v1/datafiles/"
SIGNATURES = {".zip": b"PK\x03\x04", ".pdf": b"%PDF-"}


@dataclass(frozen=True)
class Remote:
    """What a source announces about a resource before any download."""

    url: str
    version: str
    published: str


class IntegrityError(RuntimeError):
    """A file does not contain what its source announced."""


class Connector:
    """Common behaviour: check, download once, verify, record."""

    def __init__(
        self,
        source_id: str,
        source: dict[str, Any],
        client: HttpClient,
        bronze: Path,
        manifest: Manifest,
    ) -> None:
        self.source_id = source_id
        self.source = source
        self.client = client
        self.bronze = bronze
        self.manifest = manifest

    @property
    def resources(self) -> list[dict[str, Any]]:
        return self.source["ressources"]

    def describe(self, resource: dict[str, Any]) -> Remote:
        """Locate the resource and read its published version."""
        raise NotImplementedError

    def fetch(self, resource: dict[str, Any], force: bool = False) -> tuple[Entry, bool]:
        """Return the bronze entry of a resource, and whether it was downloaded now."""
        remote = self.describe(resource)
        known = self.manifest.latest(self.source_id, resource["id"])
        same_version = known is not None and known.version_document == remote.version
        if known and same_version and not force and self._intact(known):
            return known, False

        staging = self.bronze / self.source_id / resource["fichier"]
        result = self.client.download(remote.url, staging, remote.version)
        self._check_signature(staging)
        # The hash is part of the path: another publication lands in another folder.
        final = self.bronze / self.source_id / result.sha256[:12] / resource["fichier"]
        final.parent.mkdir(parents=True, exist_ok=True)
        staging.replace(final)
        entry = Entry(
            source=self.source_id,
            ressource=resource["id"],
            url=remote.url,
            fichier=final.relative_to(self.bronze).as_posix(),
            periode=str(resource["periode"]),
            version_document=remote.version,
            date_publication=remote.published,
            date_recuperation=datetime.now(UTC).isoformat(timespec="seconds"),
            taille_octets=result.size,
            sha256=result.sha256,
            type_contenu=result.content_type,
            producteur=self.source["producteur"],
            licence=self.source["licence"],
            attribution=self.source["attribution"],
        )
        if not known or known.sha256 != entry.sha256 or not same_version:
            self.manifest.append(entry)
        return entry, True

    def _intact(self, entry: Entry) -> bool:
        path = self.bronze / entry.fichier
        return path.exists() and path.stat().st_size == entry.taille_octets

    @staticmethod
    def _check_signature(path: Path) -> None:
        with path.open("rb") as handle:
            head = handle.read(512)
        expected = SIGNATURES.get(path.suffix.lower())
        is_page = head.lstrip().lower().startswith((b"<!doctype html", b"<html"))
        if is_page or (expected and not head.startswith(expected)):
            path.unlink()
            raise IntegrityError(f"{path.name} : le contenu reçu n'est pas au format attendu")


class HttpFileConnector(Connector):
    """Plain files behind a stable address (EEA storage, Insee documents)."""

    def describe(self, resource: dict[str, Any]) -> Remote:
        url = urljoin(self.source["base"], resource["chemin"])
        headers = self.client.head(url)
        modified = headers.get("last-modified", "")
        # Insee sends neither ETag nor date: such a file is only fetched again on request.
        version = headers.get("etag") or modified or "non communiquée"
        published = parsedate_to_datetime(modified).date().isoformat() if modified else ""
        return Remote(url, version.strip('"'), published)


class DidoConnector(Connector):
    """Open data API of the SDES. Its metadata gives the vintage of each file."""

    def describe(self, resource: dict[str, Any]) -> Remote:
        url = DIDO + resource["rid"]
        metadata = self.client.get(url).json()
        version = f"{metadata['millesime']}|{metadata['last_modified']}"
        return Remote(f"{url}/csv", version, metadata["last_modified"][:10])


class SdesPageConnector(Connector):
    """Files attached to an SDES publication, whose addresses change every month."""

    def describe(self, resource: dict[str, Any]) -> Remote:
        page = self.client.get(resource["page"]).text
        url = urljoin(resource["page"], find_link(page, resource["lien_contient"]))
        headers = self.client.head(url)
        name = re.search(r"filename=\"?([^\";]+)", headers.get("content-disposition", ""))
        version = f"{url.split('?')[0]}|{name.group(1) if name else ''}"
        return Remote(url, version, _publication_date(page))


def find_link(page: str, text: str) -> str:
    """Return the address of the file whose link carries the given text."""
    for match in re.finditer(r'<a\s[^>]*href="([^"]*/download[^"]*)"[^>]*>(.*?)</a>', page, re.S):
        label = html.unescape(re.sub(r"<[^>]+>", " ", match.group(2)))
        if text.casefold() in re.sub(r"\s+", " ", label).casefold():
            return html.unescape(match.group(1))
    raise SourceUnavailable(f"Aucun lien « {text} » dans la page de publication")


def _publication_date(page: str) -> str:
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page))
    match = re.search(r"Publié le (\d{2})/(\d{2})/(\d{4})", text)
    return f"{match[3]}-{match[2]}-{match[1]}" if match else ""


CONNECTORS: dict[str, type[Connector]] = {
    "fichier_http": HttpFileConnector,
    "sdes_dido": DidoConnector,
    "sdes_page": SdesPageConnector,
}


def build_connector(
    source_id: str, source: dict[str, Any], client: HttpClient, bronze: Path
) -> Connector:
    """Instantiate the connector named in the configuration."""
    kind = CONNECTORS[source["connecteur"]]
    return kind(source_id, source, client, bronze, Manifest(bronze / "manifeste.jsonl"))


def verify_entry(bronze: Path, entry: Entry) -> bool:
    """Recompute the hash of a bronze file and compare it with the manifest."""
    path = bronze / entry.fichier
    return path.exists() and sha256_file(path) == entry.sha256
