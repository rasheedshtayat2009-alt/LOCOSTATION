"""Shared stdlib HTTP helpers for the research engine.

Every source module (`ia.py`, `commons.py`, `loc.py`) goes through here so
retry/backoff/UA/blocked-source handling is consistent and auditable in one
place. No third-party HTTP library is used -- stdlib `urllib` only.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

USER_AGENT = (
    "locostation-research-engine/1.0 "
    "(https://github.com/locostation; contact: research@example.org)"
)


class SourceBlocked(Exception):
    """Raised when a source actively refuses us (timeout, 429, 503, connection
    refused, Cloudflare-style stall). Callers should catch this, log a
    'blocked' note, and move on -- never retry forever, never bypass."""


def _request(url: str, headers: dict | None = None) -> urllib.request.Request:
    h = {"User-Agent": USER_AGENT}
    if headers:
        h.update(headers)
    return urllib.request.Request(url, headers=h)


MAX_POLITE_WAIT = 90.0  # never silently sleep longer than this per retry, even if a
                        # Retry-After header asks for more (e.g. Wikimedia has been
                        # observed sending Retry-After: 600) -- cap it and surface
                        # SourceBlocked instead of hanging the caller indefinitely.


def get(url: str, timeout: float = 60, max_retries: int = 2, backoff: float = 5.0) -> bytes:
    """GET bytes with a couple of polite retries on 429/503/timeout.

    Raises SourceBlocked if the source keeps refusing after retries -- this
    is a signal to log it and skip the source, not to try harder.
    """
    last_err: Exception | None = None
    for attempt in range(max_retries + 1):
        try:
            with urllib.request.urlopen(_request(url), timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            last_err = e
            if e.code in (429, 503):
                wait = backoff
                try:
                    wait = min(float(e.headers.get("Retry-After", backoff)) + 2, MAX_POLITE_WAIT)
                except (TypeError, ValueError):
                    pass
                if attempt < max_retries:
                    time.sleep(wait)
                    continue
                raise SourceBlocked(f"{url} -> HTTP {e.code} after {attempt + 1} attempts") from e
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last_err = e
            if attempt < max_retries:
                time.sleep(backoff)
                continue
            raise SourceBlocked(f"{url} -> {e!r} after {attempt + 1} attempts") from e
    raise SourceBlocked(f"{url} -> {last_err!r}")


def getjson(url: str, **kw) -> Any:
    return json.loads(get(url, **kw).decode("utf-8", "replace"))


def build_url(base: str, params: dict) -> str:
    clean = {k: v for k, v in params.items() if v is not None}
    return base + "?" + urllib.parse.urlencode(clean)


def download(url: str, dest: Path, max_mb: float = 1500, timeout: float = 180,
             max_retries: int = 3, backoff: float = 20.0) -> dict:
    """Stream a file to `dest`. Returns {'size': bytes, 'content_type': str}.

    Refuses (raises ValueError) if the server-declared size exceeds max_mb --
    callers should not silently raise this; it's a guardrail against
    accidentally pulling huge masters into a demo project.

    Retries politely on 429/503 (shared-IP rate limits are common on public
    archive hosts); raises SourceBlocked if the source keeps refusing.
    """
    dest.parent.mkdir(parents=True, exist_ok=True)
    last_err: Exception | None = None
    for attempt in range(max_retries + 1):
        try:
            req = _request(url)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                total = int(r.headers.get("Content-Length") or 0)
                if total and total > max_mb * 1e6:
                    raise ValueError(f"{url} is {total / 1e6:.0f} MB, over max_mb={max_mb}")
                ctype = r.headers.get("Content-Type", "")
                got = 0
                with open(dest, "wb") as f:
                    while True:
                        chunk = r.read(1 << 20)
                        if not chunk:
                            break
                        f.write(chunk)
                        got += len(chunk)
                        if got > max_mb * 1e6:
                            dest.unlink(missing_ok=True)
                            raise ValueError(f"{url} exceeded max_mb={max_mb} mid-download")
            return {"size": got, "content_type": ctype}
        except urllib.error.HTTPError as e:
            last_err = e
            if e.code in (429, 503) and attempt < max_retries:
                wait = backoff
                try:
                    wait = min(float(e.headers.get("Retry-After", backoff)) + 2, MAX_POLITE_WAIT)
                except (TypeError, ValueError):
                    pass
                time.sleep(wait)
                continue
            if e.code in (429, 503):
                raise SourceBlocked(f"{url} -> HTTP {e.code} after {attempt + 1} attempts") from e
            raise
    raise SourceBlocked(f"{url} -> {last_err!r}")
