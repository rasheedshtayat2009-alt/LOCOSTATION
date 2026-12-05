"""Google Patents adapter: the undocumented `patents.google.com/xhr/query`
JSON search endpoint, plus per-patent PDF download.

This is the same endpoint that was used *manually* (outside any adapter) to
find the "Dynamic Braking and Control System (US Patent 2,304,895)" entry in
projects/steam-to-diesel-demo/research/CREDITS.md. This module formalizes
that into a reusable adapter with the same search/detail/download/
judge_rights shape as ia.py/commons.py/loc.py.

Endpoint shape (reverse-engineered live against the real endpoint while
building this module -- there is no public API docs page for it):

    GET https://patents.google.com/xhr/query?url=q%3D<query>

returns JSON:
    {"results": {"total_num_results": int, "total_num_pages": int,
                 "cluster": [{"result": [{"id": "patent/US123A/en",
                                            "patent": {...fields...}}, ...]}]}}

Each `patent` object carries (all observed live, not guessed):
    title, snippet, priority_date, filing_date, grant_date, publication_date,
    inventor, assignee, publication_number, language, pdf (relative path),
    figures ([{thumbnail, full}]), family_metadata.aggregated.country_status.

The `pdf` field is a path relative to patentimages.storage.googleapis.com
(verified live: a path from a real search result 200'd there as
application/pdf).

Bot defense: like loc.py's search(), this endpoint intermittently returns a
Google "Sorry... automated queries" HTML page (observed live, HTTP 200 with
an HTML body, *not* a clean error code) instead of JSON. `http.get`'s
built-in 429/503 retry does not catch this since it's a 200; `_request_json`
below detects the HTML sorry-page body itself and treats it as
`http.SourceBlocked` so callers log it and back off rather than hammering
the endpoint or spoofing headers to evade the block.
"""
from __future__ import annotations

import re
import time
import urllib.parse
from pathlib import Path
from typing import Any

from . import http

QUERY_URL = "https://patents.google.com/xhr/query"
PATENT_PAGE_URL = "https://patents.google.com/patent/{pub_number}/en"
PDF_BASE_URL = "https://patentimages.storage.googleapis.com/{path}"

_SORRY_MARKER = "but your computer or network may be sending automated queries"


def _request_json(url: str, timeout: float = 30, max_retries: int = 3, backoff: float = 10.0) -> dict:
    """GET + json.loads, but also treats Google's HTML 'Sorry...' bot-defense
    page (observed served with a plain HTTP 200, so http.get's own 429/503
    retry logic never sees an error code to react to) as a transient block.
    A real HTTP 503 from the same bot-defense layer (observed live too, on a
    second request made moments after a successful first one) is retried
    here as well -- both are treated as politeness/rate-limit signals to
    back off on, exactly like loc.py's SourceBlocked handling, never as a
    reason to spoof headers or otherwise evade the defense."""
    last_err: Exception | None = None
    for attempt in range(max_retries + 1):
        try:
            raw = http.get(url, timeout=timeout, max_retries=0)
        except http.SourceBlocked as e:
            last_err = e
            if attempt < max_retries:
                time.sleep(backoff)
                continue
            raise
        text = raw.decode("utf-8", "replace")
        if _SORRY_MARKER in text:
            last_err = http.SourceBlocked(f"{url} -> Google Patents bot-defense 'Sorry...' page")
            if attempt < max_retries:
                time.sleep(backoff)
                continue
            raise last_err
        try:
            import json
            return json.loads(text)
        except ValueError as e:
            raise http.SourceBlocked(f"{url} -> non-JSON, non-sorry-page response: {e}") from e
    raise http.SourceBlocked(f"{url} -> exhausted retries: {last_err!r}")


def search(query: str, page: int = 0, country: str | None = None) -> list[dict]:
    """Search Google Patents. `country` (e.g. 'US') is appended as a Google
    Patents query filter token (`country=US`) the same way the site's own UI
    builds query strings; omit for unfiltered (all-countries) search.

    Returns a flat list of raw `patent` dicts (as Google Patents itself
    returns them -- see module docstring for fields), each with an added
    `_id` (the `patent/<pubnum>/<lang>` id string) and `_rank`.
    """
    q = query
    if country:
        q = f"{q} country={country}"
    inner = f"q={q}" + (f"&page={page}" if page else "")
    url = QUERY_URL + "?" + urllib.parse.urlencode({"url": inner})
    data = _request_json(url)
    results = data.get("results") or {}
    out = []
    for group in results.get("cluster", []):
        for r in group.get("result", []):
            p = dict(r.get("patent") or {})
            p["_id"] = r.get("id")
            p["_rank"] = r.get("rank")
            out.append(p)
    return out


def patent_detail(publication_number: str) -> dict | None:
    """Fetch a single patent's record by searching for its exact publication
    number (there is no separate single-item JSON endpoint; this mirrors
    what Google Patents' own search box does for an exact pub-number query).
    Returns None if no result matches `publication_number` exactly."""
    results = search(publication_number)
    norm = publication_number.upper().replace(" ", "")
    for p in results:
        if (p.get("publication_number") or "").upper().replace(" ", "") == norm:
            return p
    return None


def pdf_url(patent: dict) -> str | None:
    path = patent.get("pdf")
    if not path:
        return None
    return PDF_BASE_URL.format(path=path)


def patent_page_url(patent: dict) -> str:
    pub = patent.get("publication_number") or ""
    return PATENT_PAGE_URL.format(pub_number=pub)


def download(patent: dict, dest: Path, max_mb: float = 200) -> dict:
    url = pdf_url(patent)
    if not url:
        raise ValueError(f"no pdf field on patent record: {patent.get('publication_number')}")
    info = http.download(url, dest, max_mb=max_mb)
    info["url"] = url
    return info


# ---------- licensing judgment ----------
# Reasoning codified from projects/steam-to-diesel-demo/research/CREDITS.md's
# patent:US2304895A entry's "Notes" field (that entry was found manually,
# outside any adapter, before this module existed): a *granted* US patent's
# specification and drawings, as published by the USPTO, are an official
# government publication and are not themselves protected by copyright. This
# is a distinct question from whether the underlying *invention* is still
# under patent protection (irrelevant to documentary reuse of the published
# document/drawings, and in any case long expired for anything old enough to
# be of railway-history interest).
#
# This is this adapter's own inference, not an explicit per-item license
# field the source states (unlike ia.py/commons.py/loc.py, which only read a
# field the source itself publishes) -- confidence is therefore capped at
# "medium", never "high", and only applies to *granted* US patents (not
# pending applications, not non-US patents, whose publication-copyright
# status this module does not reason about and marks unknown).

_GRANT_STATUS_HINTS = ("grant_date",)


def judge_rights(patent: dict) -> dict:
    out = {
        "license": None, "license_url": None, "commercial_use": None,
        "attribution_required": None, "confidence": "low", "notes": "",
    }
    pub = (patent.get("publication_number") or "").upper()
    is_us = pub.startswith("US")
    is_granted = bool(patent.get("grant_date"))
    # Pending-application publications (kind code 'A1' typically) are not
    # granted patents; be conservative and only apply the reasoning to
    # records that both look like a granted US patent number and carry a
    # grant_date field.
    if is_us and is_granted:
        out.update(
            license="US patent document (granted/published by the USPTO) -- not protected by "
                     "copyright; an official US government publication",
            commercial_use=True, attribution_required=False, confidence="medium",
            notes=("Granted US patent specifications and drawings, as published by the USPTO, are "
                   "official government publications and not subject to copyright. This is this "
                   "adapter's own inference (grounded in established US patent-publication practice), "
                   "not an explicit license field Google Patents/USPTO states -- hence medium rather "
                   "than high confidence. Distinct from any patent *rights* in the invention itself, "
                   f"which are a separate and (for anything historically relevant) long-expired matter. "
                   f"publication_number={pub!r}, grant_date={patent.get('grant_date')!r}."),
        )
    elif is_us and not is_granted:
        out["notes"] = (f"publication_number {pub!r} has no grant_date (looks like a pending/published "
                         "application rather than a granted patent); the granted-US-patent PD reasoning "
                         "does not apply. Marked unknown rather than guessed.")
    else:
        out["notes"] = (f"publication_number {pub!r} is not a US patent (or country could not be "
                         "determined); this module only reasons about granted US patent publications. "
                         "Marked unknown rather than guessed.")
    return out
