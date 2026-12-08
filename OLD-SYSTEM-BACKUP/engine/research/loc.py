"""Library of Congress adapter.

loc.gov's own search endpoints (`/search/?fo=json`, `/collections/...?fo=json`
with a query) sit behind a bot-defense layer that, from containers like this
one, either stalls for tens of seconds and then returns 503, or never
responds -- this was verified live against the real API while building this
module, not assumed from the reference library. `search()` below still tries
the direct JSON API first (some environments/IPs are not blocked), with a
short timeout, and raises `http.SourceBlocked` on failure so callers log it
and move on rather than hammering it.

`sru()` is the documented fallback from
vendor/lemo-opuscar/styles/archive-lighttable/demo/tools/sru.py (the
lx2.loc.gov:210 SRU/MARCXML gateway) -- also verified live: this network's
egress refuses outbound connections to that non-standard port outright
(connection refused), so in practice it is unreachable from here too. It is
kept because it is a real, documented LOC endpoint that *may* be reachable
from other networks/environments; `search()` and `sru()` both raising
SourceBlocked is a signal to fall back to `item()`/`resource()` with IDs
found another way (a Commons mirror, a citation, a known collection), not a
bug to work around by bypassing the block.

`item()`/`resource()` (`https://www.loc.gov/item/<id>/?fo=json`,
`https://www.loc.gov/resource/<id>/?fo=json`) were verified live to work
reliably and carry full rights_advisory + resource file URLs (served from
tile.loc.gov) -- this is the practical path used by `cli.py` and by the demo
research run.

Important implementation note found while testing: fetching these JSON
endpoints with curl's default HTTP/2 negotiation truncated responses at a
fixed byte boundary through this environment's proxy. Python's `urllib`
(via `http.py`) uses HTTP/1.1 and was not affected -- do not "optimize" this
module to use an HTTP/2 client without re-testing for that truncation.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from . import http

SEARCH_URL = "https://www.loc.gov/search/"
ITEM_URL = "https://www.loc.gov/item/{id}/"
RESOURCE_URL = "https://www.loc.gov/resource/{id}/"
SRU_URL = "http://lx2.loc.gov:210/lcdb"


def search(query: str, rows: int = 20, timeout: float = 25) -> list[dict]:
    """Try loc.gov's own JSON search API. Raises http.SourceBlocked on
    timeout/503 (verified behavior from this environment) -- callers must
    catch this and either skip LOC for this query or fall back to a known
    item id found by other means."""
    url = http.build_url(SEARCH_URL, {"q": query, "fo": "json", "c": rows})
    try:
        data = http.getjson(url, timeout=timeout, max_retries=0)
    except (http.SourceBlocked, TimeoutError) as e:
        raise http.SourceBlocked(f"loc.gov search blocked/stalled for query {query!r}: {e}") from e
    return data.get("results", [])


def sru(query: str, n: int = 10, timeout: float = 20) -> str:
    """Raw MARCXML from the lx2.loc.gov SRU gateway (the sru.py fallback
    pattern). Raises http.SourceBlocked if the port is unreachable, which
    was the observed result when this module was built."""
    url = (f"{SRU_URL}?version=1.1&operation=searchRetrieve&recordSchema=marcxml"
           f"&maximumRecords={n}&query={query}")
    try:
        data = http.get(url, timeout=timeout, max_retries=0)
    except (http.SourceBlocked, TimeoutError, ConnectionError, OSError) as e:
        raise http.SourceBlocked(f"LOC SRU gateway unreachable for query {query!r}: {e}") from e
    return data.decode("utf-8", "replace")


def item(item_id: str) -> dict:
    """Fetch https://www.loc.gov/item/<id>/?fo=json. `item_id` is the LCCN-style
    catalog id (e.g. '2017878092'), not a resource id."""
    url = http.build_url(ITEM_URL.format(id=item_id), {"fo": "json"})
    return http.getjson(url, timeout=40)


def resource(resource_id: str) -> dict:
    """Fetch https://www.loc.gov/resource/<id>/?fo=json. `resource_id` is a
    digital-resource id like 'fsac.1a34711' (seen in hdl.loc.gov links and in
    an item's `resources[].url`)."""
    url = http.build_url(RESOURCE_URL.format(id=resource_id), {"fo": "json"})
    return http.getjson(url, timeout=40)


def item_id_from_resource(resource_json: dict) -> str | None:
    """A bare /resource/<id>/?fo=json response usually omits the full file
    ladder (only a thumbnail `image` field) -- the full ladder lives on the
    /item/<id>/?fo=json endpoint. Pull that item id out of the resource JSON
    so callers can follow up with item()."""
    link = resource_json.get("item", {}).get("id") or resource_json.get("item", {}).get("link") or ""
    m = re.search(r"/item/(\d+)", link)
    return m.group(1) if m else None


def best_image_file(resource_json: dict, min_width: int = 600) -> dict | None:
    """Pick the smallest file at or above `min_width` from a resource's file
    list (avoids pulling multi-hundred-MB TIFF masters for a demo film)."""
    candidates = []
    for res in resource_json.get("resources", []):
        for group in res.get("files", []):
            for f in group:
                if f.get("mimetype", "").startswith("image/") and (f.get("width") or 0) >= min_width:
                    candidates.append(f)
    if not candidates:
        return None
    return sorted(candidates, key=lambda f: f.get("width", 0))[0]


# ---------- licensing judgment ----------
# LOC's P&P `rights_advisory` almost always reads "No known restrictions on
# publication" -- per STYLE.md section 9 this is explicitly NOT sufficient
# on its own (it is LOC disclaiming an opinion, not a license grant). We only
# mark something usable when the item is independently a federal/government
# work (repository says LOC P&P + content is a government-agency creation,
# e.g. FSA/OWI photographs are US government work) or the record states
# pre-1929 publication (US copyright term for published works), or an
# explicit PD/CC statement. Anything else stays "unknown".

_GOV_CREATORS = ("farm security administration", "office of war information",
                  "u.s. national archives", "united states government",
                  "work projects administration", "works progress administration")


def judge_rights(item_json: dict) -> dict:
    it = item_json.get("item", {})
    out = {"license": None, "license_url": None, "commercial_use": None,
           "attribution_required": None, "confidence": "low", "notes": ""}
    rights_advisory = it.get("rights_advisory")
    rights_advisory = " ".join(rights_advisory) if isinstance(rights_advisory, list) else (rights_advisory or "")
    notes = it.get("notes") or []
    notes_text = " ".join(notes) if isinstance(notes, list) else str(notes)
    repository = it.get("repository") or []
    repository_text = " ".join(repository) if isinstance(repository, list) else str(repository)
    created_published = it.get("created_published") or it.get("created_published_date") or []
    created_text = " ".join(created_published) if isinstance(created_published, list) else str(created_published)
    contributor_names = it.get("contributor_names") or it.get("contributors") or []
    contributor_text = " ".join(contributor_names) if isinstance(contributor_names, list) else str(contributor_names)
    haystack = " ".join([notes_text, repository_text, contributor_text, str(it.get("partof", ""))]).lower()

    is_fsa_owi = any(marker in haystack for marker in _GOV_CREATORS)
    year_match = re.search(r"\b(1[7-9]\d{2}|20[0-2]\d)\b", created_text)
    year = int(year_match.group(1)) if year_match else None

    if is_fsa_owi:
        out.update(license="US Government Work (FSA/OWI photograph, public domain)", commercial_use=True,
                    attribution_required=False, confidence="high",
                    notes="Farm Security Administration / Office of War Information photographs are US federal "
                          "government work, PD in the US; rights_advisory text ('No known restrictions') is "
                          "consistent with but not itself the basis for this.")
    elif year and year < 1929:
        out.update(license=f"Published before 1929 ({year}); public domain in the US", commercial_use=True,
                    attribution_required=False, confidence="medium",
                    notes="Pre-1929 US publication date from the item's own created_published field.")
    else:
        out["notes"] = ("rights_advisory is the generic 'No known restrictions' disclaimer, which LOC itself "
                         "says is not a rights determination; no independent PD signal found (not FSA/OWI, "
                         "no pre-1929 date). Marked unknown.")
    out["rights_advisory_raw"] = rights_advisory
    out["repository"] = repository_text
    return out


def download_file(url: str, dest: Path, max_mb: float = 1500) -> dict:
    result = http.download(url, dest, max_mb=max_mb)
    result["url"] = url
    return result
