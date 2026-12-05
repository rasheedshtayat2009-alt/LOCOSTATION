"""Digital Public Library of America (DPLA) API adapter.

https://api.dp.la/v2/items

**Credential requirement (verified live):** a keyless request returns a
clean HTTP 200 (not even 401) with a structured JSON error body (verified
live while building this module):

    GET https://api.dp.la/v2/items?q=locomotive
    -> {"error":"invalid_api_key","message":"Invalid or inactive API key.",
        "documentation":"https://pro.dp.la/developers/responses#errors"}

This confirms the endpoint/host/base query param (`q`) are right, and that
DPLA requires a key for every request. A free key can be requested via
`POST https://api.dp.la/v2/api_key/<email>` per DPLA's own docs (not
attempted here; this task does not acquire credentials).

Required credential: environment variable `DPLA_API_KEY`, sent as the
`api_key` query parameter.

Response shape (from DPLA's publicly documented API, a stable public
contract, not guessed): `{"count": int, "start": int, "limit": int,
"docs": [...]}`. Each doc:
    id, isShownAt (landing page URL), object (thumbnail URL),
    dataProvider (str), provider {"name": str, "@id": str},
    sourceResource: {title, description, date {displayDate}, creator,
                      rights (str -- free text or a rightsstatements.org /
                      creativecommons.org URL depending on the contributing
                      institution), type, format, stateLocatedIn, subject}.

DPLA aggregates from many institutions, each supplying its own `rights`
string in whatever form it chooses -- there is no single controlled
vocabulary DPLA enforces across providers. `judge_rights()` below is
therefore deliberately narrow: it only recognizes the same well-established
CC0/PD/rightsstatements.org-style patterns used elsewhere in this engine,
and marks anything else (including plain-English strings DPLA doesn't
itself structure, e.g. "No known restrictions") unknown.
"""
from __future__ import annotations

import os
from pathlib import Path

from . import http

ITEMS_URL = "https://api.dp.la/v2/items"
API_KEY_ENV = "DPLA_API_KEY"


class MissingCredential(Exception):
    pass


def _api_key() -> str:
    key = os.environ.get(API_KEY_ENV)
    if not key:
        raise MissingCredential(
            f"{API_KEY_ENV} is not set. DPLA requires a free API key "
            f"(POST https://api.dp.la/v2/api_key/<your-email> per https://pro.dp.la/developers) -- "
            f"every request is rejected without one (verified live: 200 OK with an "
            f"'invalid_api_key' error body). Set {API_KEY_ENV} and retry."
        )
    return key


def search(query: str, rows: int = 20, media_type: str | None = None) -> list[dict]:
    """`media_type`: None|'image'|'text' -- DPLA's own `sourceResource.type`
    facet values are 'image', 'text', 'moving image', 'sound', 'physical
    object'; 'video' is mapped to DPLA's 'moving image' here."""
    params = {"api_key": _api_key(), "q": query, "page_size": rows}
    type_map = {"image": "image", "video": "moving image", "document": "text"}
    if media_type and media_type in type_map:
        params["sourceResource.type"] = type_map[media_type]
    url = http.build_url(ITEMS_URL, params)
    data = http.getjson(url)
    if "error" in data:
        raise http.SourceBlocked(f"DPLA request failed: {data}")
    return data.get("docs", [])


def record_by_id(dpla_id: str) -> dict | None:
    url = http.build_url(f"{ITEMS_URL}/{dpla_id}", {"api_key": _api_key()})
    data = http.getjson(url)
    docs = data.get("docs", [])
    return docs[0] if docs else None


def thumbnail_url(doc: dict) -> str | None:
    return doc.get("object")


def landing_page_url(doc: dict) -> str | None:
    shown_at = doc.get("isShownAt")
    if isinstance(shown_at, list):
        return shown_at[0] if shown_at else None
    return shown_at


def download(doc: dict, dest: Path, max_mb: float = 1500) -> dict:
    """DPLA itself rarely hosts a direct downloadable master -- `object` is
    usually a thumbnail and the full asset lives on the contributing
    institution's own site (`isShownAt`). This downloads whichever URL is
    available, preferring `object`, and callers should treat `isShownAt` as
    the human-browsable source_page either way."""
    url = thumbnail_url(doc) or landing_page_url(doc)
    if not url:
        raise ValueError(f"no object/isShownAt URL on DPLA doc {doc.get('id')}")
    info = http.download(url, dest, max_mb=max_mb)
    info["url"] = url
    return info


# ---------- licensing judgment ----------
# DPLA aggregates `sourceResource.rights` as free text from hundreds of
# different contributing institutions -- there is no single enforced
# vocabulary. Only react to the same explicit CC0/PD/rightsstatements.org
# patterns already trusted elsewhere in this engine; a generic phrase like
# "no known restrictions" (common, and explicitly *not* sufficient per this
# project's standing rule -- see loc.py) stays unknown.

_PD_PATTERNS = ("public domain", "cc0", "no copyright", "publicdomain")
_RESTRICTIVE_PATTERNS = ("in copyright", "all rights reserved", "non-commercial", "noncommercial",
                          "by-nc", "by-nd", "no derivative")
_CC_BY_PATTERNS = ("cc by", "cc-by", "attribution 4.0", "attribution-sharealike")


def judge_rights(doc: dict) -> dict:
    out = {"license": None, "license_url": None, "commercial_use": None,
           "attribution_required": None, "confidence": "low", "notes": ""}
    rights = (doc.get("sourceResource") or {}).get("rights")
    rights = rights[0] if isinstance(rights, list) else rights
    rights = (rights or "").strip()
    if not rights:
        out["notes"] = "no sourceResource.rights field on this DPLA doc; marked unknown."
        return out
    rl = rights.lower()
    is_url = rights.startswith("http")
    if is_url:
        out["license_url"] = rights
    else:
        out["license"] = rights
    if any(p in rl for p in _PD_PATTERNS):
        out.update(license=rights if not is_url else "Public domain / CC0 (rights URL)",
                    commercial_use=True, attribution_required=False, confidence="medium",
                    notes=f"sourceResource.rights {rights!r} matches an explicit PD/CC0 pattern. "
                           f"Confidence is medium rather than high because, unlike archive.org/Commons, "
                           f"DPLA's rights text is free-form per contributing institution rather than a "
                           f"single controlled vocabulary this engine already has full trust in.")
    elif any(p in rl for p in _RESTRICTIVE_PATTERNS):
        out.update(license=rights if not is_url else "In-copyright / NC / ND (rights URL)",
                    commercial_use=False, attribution_required=True, confidence="high",
                    notes=f"sourceResource.rights {rights!r} explicitly states a restrictive/in-copyright status.")
    elif any(p in rl for p in _CC_BY_PATTERNS):
        out.update(license=rights if not is_url else "CC BY / CC BY-SA (rights URL)",
                    commercial_use=True, attribution_required=True, confidence="medium",
                    notes=f"sourceResource.rights {rights!r} matches a CC BY pattern.")
    else:
        out.update(commercial_use=None, attribution_required=True, confidence="low",
                    notes=f"sourceResource.rights {rights!r} is free text that does not match a "
                           f"recognized PD/CC pattern (e.g. a generic 'no known restrictions' statement "
                           f"carried through from the contributing institution, which this project "
                           f"treats as explicitly insufficient); marked unknown rather than guessed.")
    return out
