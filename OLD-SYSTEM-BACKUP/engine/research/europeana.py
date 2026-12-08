"""Europeana Search API adapter.

https://api.europeana.eu/record/v2/search.json

**Credential requirement (verified live):** a keyless request returns a
clean HTTP 401 with a structured JSON error body (verified live while
building this module):

    GET https://api.europeana.eu/record/v2/search.json?query=locomotive
    -> 401 {"success":false,"error":"Unauthorized",
             "message":"Invalid API key provided!","code":"invalid_apikey"}

This confirms the endpoint, host and base query param (`query`) are right,
and that Europeana requires a key for every request -- there is no
keyless/demo tier. A free key is requested at
https://pro.europeana.eu/get-api (not attempted here; this task does not
acquire credentials).

Required credential: environment variable `EUROPEANA_API_KEY`, sent as the
`wskey` query parameter (per Europeana's own published documentation).

Response shape (from Europeana's publicly documented Search API -- a
long-stable, versioned public API, not guessed): a top-level
`{"success": bool, "itemsCount": int, "totalResults": int, "items": [...]}`.
Each item in `items` carries (field names per Europeana's EDM-based schema):
    id, title (list[str]), edmIsShownBy (list[str], a direct media URL),
    edmIsShownAt (list[str], the provider's landing page),
    edmPreview (list[str], thumbnail), dataProvider (list[str]),
    provider (list[str]), year (list[str]), rights (list[str] -- a
    CC/RightsStatements.org URI per item, sometimes per-media-object),
    type ("IMAGE"|"VIDEO"|"TEXT"|"SOUND"|"3D"), guid (search-result page URL).
"""
from __future__ import annotations

import os
from pathlib import Path

from . import http

SEARCH_URL = "https://api.europeana.eu/record/v2/search.json"
API_KEY_ENV = "EUROPEANA_API_KEY"

_TYPE_MAP = {"video": "VIDEO", "image": "IMAGE", "document": "TEXT"}


class MissingCredential(Exception):
    pass


def _api_key() -> str:
    key = os.environ.get(API_KEY_ENV)
    if not key:
        raise MissingCredential(
            f"{API_KEY_ENV} is not set. Europeana requires a free API key "
            f"(https://pro.europeana.eu/get-api) -- every request 401s without one "
            f"(verified live). Set {API_KEY_ENV} and retry."
        )
    return key


def search(query: str, rows: int = 20, media_type: str | None = None, reusability: str | None = "open") -> list[dict]:
    """`media_type`: None|'video'|'image'|'document'.
    `reusability`: Europeana's own `reusability` filter -- 'open' (CC0/CC BY/
    public domain, per Europeana's own classification) is the default here
    because it's the one Europeana-documented signal that's an *explicit*
    per-item rights classification rather than something this module would
    have to infer; pass None to get everything and judge per-item instead.
    """
    params = {"wskey": _api_key(), "query": query, "rows": rows}
    if media_type and media_type in _TYPE_MAP:
        params["qf"] = f"TYPE:{_TYPE_MAP[media_type]}"
    if reusability:
        params["reusability"] = reusability
    url = http.build_url(SEARCH_URL, params)
    data = http.getjson(url)
    if not data.get("success", True):
        raise http.SourceBlocked(f"Europeana search failed: {data}")
    return data.get("items", [])


def record(europeana_id: str) -> dict | None:
    """Fetch one item by exact `id` (e.g. '/9200579/abcdef123'). Europeana's
    search endpoint supports an exact-id query via `rights` ... in practice
    the documented way is `query=europeana_id:"<id>"`."""
    items = search(f'europeana_id:"{europeana_id}"', rows=1, reusability=None)
    return items[0] if items else None


def best_media_url(item: dict) -> str | None:
    shown_by = item.get("edmIsShownBy") or []
    return shown_by[0] if shown_by else None


def landing_page_url(item: dict) -> str | None:
    shown_at = item.get("edmIsShownAt") or []
    if shown_at:
        return shown_at[0]
    guid = item.get("guid")
    return guid


def download(item: dict, dest: Path, max_mb: float = 1500) -> dict:
    url = best_media_url(item)
    if not url:
        raise ValueError(f"no edmIsShownBy media URL on item {item.get('id')}")
    info = http.download(url, dest, max_mb=max_mb)
    info["url"] = url
    return info


# ---------- licensing judgment ----------
# Europeana attaches an explicit `rights` URI (a CC license or a
# rightsstatements.org URI) to each item -- unlike a vague textual
# disclaimer, these are structured, checkable per-item fields designed
# exactly for this purpose. Still never guessed: an item with no
# recognizable rights URI, or a non-open rightsstatements.org code (e.g.
# InC = "In Copyright"), stays unknown/excluded.

_PD_URIS = ("creativecommons.org/publicdomain/zero", "creativecommons.org/publicdomain/mark",
            "rightsstatements.org/vocab/nocopyright", "rightsstatements.org/vocab/cnt")
_CC_BY_URIS = ("creativecommons.org/licenses/by/", "creativecommons.org/licenses/by-sa/")
_RESTRICTIVE_URIS = ("creativecommons.org/licenses/by-nc", "creativecommons.org/licenses/by-nd",
                      "rightsstatements.org/vocab/inc", "rightsstatements.org/vocab/ncr")


def judge_rights(item: dict) -> dict:
    out = {"license": None, "license_url": None, "commercial_use": None,
           "attribution_required": None, "confidence": "low", "notes": ""}
    rights = item.get("rights") or []
    rights_uri = (rights[0] if rights else "").strip()
    if not rights_uri:
        out["notes"] = "no `rights` field on this Europeana item; marked unknown."
        return out
    ru = rights_uri.lower()
    out["license_url"] = rights_uri
    if any(mk in ru for mk in _PD_URIS):
        out.update(license=rights_uri, commercial_use=True, attribution_required=False, confidence="high",
                    notes="Europeana item `rights` field is a CC0/Public Domain Mark / "
                          "No-Known-Copyright rightsstatements.org URI.")
    elif any(mk in ru for mk in _RESTRICTIVE_URIS):
        out.update(license=rights_uri, commercial_use=False, attribution_required=True, confidence="high",
                    notes="Europeana item `rights` field is an In-Copyright / NC / ND rights URI -- "
                          "not usable commercially.")
    elif any(mk in ru for mk in _CC_BY_URIS):
        out.update(license=rights_uri, commercial_use=True, attribution_required=True, confidence="high",
                    notes="Europeana item `rights` field is CC BY / CC BY-SA.")
    else:
        out.update(license=rights_uri, commercial_use=None, attribution_required=True, confidence="low",
                    notes=f"unrecognized rights URI {rights_uri!r}; marked unknown rather than guessed.")
    return out
