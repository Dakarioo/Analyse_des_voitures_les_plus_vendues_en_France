"""Append-only provenance log of the bronze layer."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class Entry:
    """One file of the bronze layer and everything known about its origin."""

    source: str
    ressource: str
    url: str
    fichier: str
    periode: str
    version_document: str
    date_publication: str
    date_recuperation: str
    taille_octets: int
    sha256: str
    type_contenu: str
    producteur: str
    licence: str
    attribution: str


class Manifest:
    """Reads and extends the JSON Lines manifest. Existing lines are never rewritten."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def entries(self) -> list[Entry]:
        if not self.path.exists():
            return []
        lines = self.path.read_text(encoding="utf-8").splitlines()
        return [Entry(**json.loads(line)) for line in lines if line.strip()]

    def latest(self, source: str, resource: str) -> Entry | None:
        """Return the last recorded publication of a resource."""
        found = [e for e in self.entries() if (e.source, e.ressource) == (source, resource)]
        return found[-1] if found else None

    def append(self, entry: Entry) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(asdict(entry), ensure_ascii=False) + "\n")
