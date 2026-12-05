"""National Archives Catalog (NARA) API adapter.

https://catalog.archives.gov/api/v2/records/search

Endpoint shape, parameters and schema below were taken from NARA's own
published OpenAPI spec, fetched live while building this module:

    https://catalog.archives.gov/api/v2/swagger.json

(itself discovered live by following archives.gov/developer ->
github.com/usnationalarchives/Catalog-API -> the README's documented API
base URL `https://catalog.archives.gov/api/v2/api-docs/` -> that Swagger
UI's own `swagger-ui-init.js`, which names `/api/v2/swagger.json` as its
spec source -- not guessed.)

**Credential requirement (verified live):** a bare keyless GET to
`/api/v2/records/search` does NOT 401/403 -- it returns HTTP 200 but with
the *website's* SPA HTML shell (served from the same CloudFront
distribution as catalog.archives.gov's front end), not JSON. NARA's own
README (github.com/usnationalarchives/Catalog-API) states the API requires
an `x-api-key` header issued by emailing Catalog_API@nara.gov; there is no
public/demo key. This module is therefore implemented fully against the
documented schema but is **untested live** pending a real key.

Required credential: environment variable `NARA_API_KEY`, sent as the
`x-api-key` header (per the README's own example curl command).

Response shape (from the OpenAPI schema's `item`/`itemCommon` definitions,
not from a live response body, since none could be fetched without a key):
    {"body": {"hits": {"total": {"value": int},
                        "hits": [{"_source": {"record": {<item fields>}}}]}}}
Key fields on a record (per schema): `naId`, `title`, `levelOfDescription`,
`recordType`, `accessRestriction` {status, note}, `useRestriction`
{status, note}, `creators`, `copyrightDates`, `digitalObjects`
(on `itemCommon`) each with `objectUrl`, `thumbnailUrl`, `objectType`,
`objectDescription`.

If NARA ever changes this response envelope, `_iter_records()` below is the
one place that would need updating -- it is written defensively (dict.get
throughout) rather than assuming a rigid shape, precisely because it has
not been checked against a real response.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from . import http

SEARCH_URL = "https://catalog.archives.gov/api/v2/records/search"
CATALOG_PAGE_URL = "https://catalog.archives.gov/id/{na_id}"

API_KEY_ENV = "NARA_API_KEY"


class MissingCredential(Exception):
    """Raised when NARA_API_KEY is not set -- callers should catch this and
    report the source as blocked-pending-credential, not retry or guess."""


def _api_key() -> str:
    key = os.environ.get(API_KEY_ENV)
    if not key:
        raise MissingCredential(
            f"{API_KEY_ENV} is not set. NARA requires an API key (free, issued by emailing "
            f"Catalog_API@nara.gov per https://github.com/usnationalarchives/Catalog-API) -- "
            f"there is no public/demo key. Set {API_KEY_ENV} and retry."
        )
    return key


def _get_json_with_key(url: str, timeout: float = 30) -> dict:
    """Like http.getjson, but sends the x-api-key header NARA's docs require.
    http.py's get() only builds a User-Agent header; this is the one place
    an adapter needs an extra header, so it goes through urllib directly
    rather than extending the shared helper's signature for one caller."""
    import json
    import urllib.request

    req = urllib.request.Request(url, headers={
        "User-Agent": http.USER_AGENT,
        "x-api-key": _api_key(),
        "Accept": "application/json",
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception as e:  # noqa: BLE001 -- surfaced to caller, not swallowed
        raise http.SourceBlocked(f"{url} -> {e!r}") from e


def search(query: str, rows: int = 20, online_only: bool = True) -> list[dict]:
    """Search the NARA catalog. `online_only=True` restricts to records with
    a viewable digital object (the `online` param per the OpenAPI spec's
    `paramOnline`), since this engine only cares about fetchable assets.

    Returns a list of raw record dicts (the `_source.record` objects), each
    defensively parsed -- see module docstring for why.

    Raises MissingCredential if NARA_API_KEY is unset -- this is expected
    and should be caught by callers (cli.py) to report this source as
    blocked-pending-credential rather than crash.
    """
    params = {"q": query, "limit": rows}
    if online_only:
        params["online"] = "true"
    url = http.build_url(SEARCH_URL, params)
    data = _get_json_with_key(url)
    return _iter_records(data)


def _iter_records(data: dict) -> list[dict]:
    hits = (data.get("body") or {}).get("hits") or {}
    out = []
    for h in hits.get("hits", []):
        rec = (h.get("_source") or {}).get("record")
        if rec:
            out.append(rec)
    return out


def record_by_naid(na_id: str) -> dict | None:
    """Fetch a single record by its NARA identifier (naId). NARA's search
    endpoint supports `naId` as a query param (per `paramNaIdIs` in the
    OpenAPI spec) -- there's no separate /records/{naId} GET documented."""
    url = http.build_url(SEARCH_URL, {"naIdIs": na_id, "limit": 1})
    data = _get_json_with_key(url)
    records = _iter_records(data)
    return records[0] if records else None


def digital_objects(record: dict) -> list[dict]:
    return record.get("digitalObjects") or []


def best_digital_object(record: dict) -> dict | None:
    objs = digital_objects(record)
    if not objs:
        return None
    # Prefer anything that isn't just a thumbnail-only entry (objectUrl present).
    with_url = [o for o in objs if o.get("objectUrl")]
    candidates = with_url or objs
    # No reliable size field in the schema to rank by; keep the first.
    return candidates[0]


def catalog_page_url(na_id: str | int) -> str:
    return CATALOG_PAGE_URL.format(na_id=na_id)


def download(url: str, dest: Path, max_mb: float = 1500) -> dict:
    info = http.download(url, dest, max_mb=max_mb)
    info["url"] = url
    return info


# ---------- licensing judgment ----------
# Per NARA's own Catalog-API README (fetched live, see module docstring):
# "NARA's archival metadata is all assumed to be in the public domain, as a
# work of the federal government ... Digital images themselves are
# generally also in the public domain for the same reason. In general, all
# government records are in the public domain and may be freely used. We do
# have some donated or other materials that might be copyrighted ... Please
# read the instructions noted in the 'Use Restrictions' field of each
# catalog record."
#
# This is NARA's own general statement, not a per-item license field -- so,
# matching this project's discipline (see loc.py's treatment of LOC's
# equally generic "No known restrictions" disclaimer), it is NOT enough on
# its own. We only mark an asset usable when the record's own
# `useRestriction.status` is explicitly "Unrestricted" (or absent/no-note,
# meaning NARA recorded no restriction) AND `accessRestriction.status` is
# also "Unrestricted" / absent. Any restriction note (donated/copyrighted
# material, privacy, etc.) is marked unknown, never guessed past.

def judge_rights(record: dict) -> dict:
    out = {"license": None, "license_url": None, "commercial_use": None,
           "attribution_required": None, "confidence": "low", "notes": ""}
    use_r = record.get("useRestriction") or {}
    access_r = record.get("accessRestriction") or {}
    use_status = (use_r.get("status") or "").strip()
    access_status = (access_r.get("status") or "").strip()
    use_note = (use_r.get("note") or "").strip()
    access_note = (access_r.get("note") or "").strip()

    if use_note or access_note:
        out["notes"] = (f"useRestriction/accessRestriction carry an explicit note "
                         f"(use_note={use_note!r}, access_note={access_note!r}); NARA's README "
                         f"explicitly says donated/copyrighted material is flagged this way -- not "
                         f"guessing past a human-written restriction note. Marked unknown.")
        return out

    if use_status.lower() == "unrestricted" and (not access_status or access_status.lower() == "unrestricted"):
        out.update(
            license="US federal government record (public domain); catalog record states "
                     "useRestriction.status=Unrestricted with no restriction note",
            commercial_use=True, attribution_required=False, confidence="medium",
            notes=("NARA's catalog record itself states no use restriction and no access restriction "
                   "note. Per NARA's Catalog-API README, government records are generally public "
                   "domain; confidence is medium (not high) because this combines NARA's general "
                   "policy statement with this specific record's restriction-status fields, rather "
                   "than a single explicit per-item license string the way archive.org's licenseurl "
                   f"works. useRestriction.status={use_status!r}, accessRestriction.status={access_status!r}."),
        )
        return out

    out["notes"] = (f"useRestriction.status={use_status!r}, accessRestriction.status={access_status!r} "
                     f"-- not an unambiguous 'Unrestricted' pair; marked unknown rather than guessed.")
    return out
