"""HTTP access: timeouts, bounded retries and resumable downloads."""

from __future__ import annotations

import hashlib
import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

logger = logging.getLogger(__name__)

RETRYABLE = {408, 425, 429, 500, 502, 503, 504}
CHUNK = 1 << 20


class SourceUnavailable(RuntimeError):
    """A source could not be reached, or refused the request."""


@dataclass(frozen=True)
class Download:
    """Result of a completed download."""

    size: int
    sha256: str
    content_type: str


class HttpClient:
    """Thin wrapper around httpx with one retry policy for every connector."""

    def __init__(
        self,
        settings: dict[str, Any],
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._attempts = int(settings["tentatives"])
        self._backoff = float(settings["attente_initiale_s"])
        self._pause = float(settings["pause_entre_requetes_s"])
        self._sleep = sleep
        self._client = httpx.Client(
            headers={"User-Agent": settings["agent"]},
            timeout=httpx.Timeout(
                settings["delai_lecture_s"], connect=settings["delai_connexion_s"]
            ),
            follow_redirects=True,
            transport=transport,
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> HttpClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _retry[T](self, url: str, action: Callable[[], T]) -> T:
        """Run an action, waiting longer after each transient failure."""
        reason = "aucune tentative"
        for attempt in range(1, self._attempts + 1):
            try:
                return action()
            except httpx.HTTPStatusError as error:
                status = error.response.status_code
                reason = f"HTTP {status}"
                if status not in RETRYABLE:
                    break
            except httpx.TransportError as error:
                reason = f"{type(error).__name__}: {error}"
            if attempt < self._attempts:
                wait = self._backoff * 2 ** (attempt - 1)
                logger.warning("%s : %s, nouvel essai dans %.0f s", url, reason, wait)
                self._sleep(wait)
        raise SourceUnavailable(f"{url} : {reason}")

    def head(self, url: str) -> httpx.Headers:
        """Return the response headers without downloading the body."""

        def action() -> httpx.Headers:
            response = self._client.head(url)
            response.raise_for_status()
            return response.headers

        return self._retry(url, action)

    def get(self, url: str) -> httpx.Response:
        """Fetch a small resource in memory."""

        def action() -> httpx.Response:
            response = self._client.get(url)
            response.raise_for_status()
            return response

        response = self._retry(url, action)
        self._sleep(self._pause)
        return response

    def download(self, url: str, target: Path, version: str | None = None) -> Download:
        """Stream a file to disk, resuming a partial one when the version is known.

        The partial file carries the remote version in its name: a new publication never
        continues the download of an older one.
        """
        target.parent.mkdir(parents=True, exist_ok=True)
        tag = hashlib.sha256((version or url).encode()).hexdigest()[:8]
        partial = target.with_name(f"{target.name}.{tag}.partiel")
        content_type = ""

        def action() -> None:
            nonlocal content_type
            start = partial.stat().st_size if version and partial.exists() else 0
            headers = {"Range": f"bytes={start}-"} if start else {}
            with self._client.stream("GET", url, headers=headers) as response:
                if response.status_code == 416:  # the partial file is already complete
                    return
                response.raise_for_status()
                resumed = response.status_code == 206
                content_type = response.headers.get("content-type", "")
                expected = response.headers.get("content-length")
                received = 0
                with partial.open("ab" if resumed else "wb") as handle:
                    for chunk in response.iter_raw(CHUNK):
                        handle.write(chunk)
                        received += len(chunk)
                if expected and received != int(expected):
                    raise httpx.ReadError(f"{received} octets reçus sur {expected}")

        self._retry(url, action)
        digest = sha256_file(partial)
        size = partial.stat().st_size
        partial.replace(target)
        self._sleep(self._pause)
        return Download(size, digest, content_type)


def sha256_file(path: Path) -> str:
    """Hash a file without loading it in memory."""
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()
