"""Internet Archive adapter: advancedsearch.php + metadata + file listing +
download, with license/rights judgment from the item's own metadata only.

Ported (not copied) from the pattern in
vendor/lemo-opuscar/styles/kino-montage/demo/tools/footage.py's
`search_archive` / `archive_files` / the `archive:` branch of `resolve`.
"""
from __future__ import annotations

import urllib.parse
from pathlib import Path
from typing import Any

from . import http

SEARCH_URL = "https://archive.org/advancedsearch.php"
METADATA_URL = "https://archive.org/metadata/{ident}"
DOWNLOAD_URL = "https://archive.org/download/{ident}/{fname}"
DETAILS_URL = "https://archive.org/details/{ident}"

MEDIATYPE_FILTER = {"video": "movies", "image": "image", "document": "texts"}

VIDEO_EXTS = (".mp4", ".mpeg4", ".m4v", ".mov", ".ogv", ".mkv", ".mpg", ".mpeg")
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".tif", ".tiff")
DOC_EXTS = (".pdf", ".djvu", ".txt")


def search(query: str, rows: int = 20, media_type: str | None = None) -> list[dict]:
    """media_type: None|'video'|'image'|'document' (maps to IA mediatype)."""
    q = query
    if media_type and media_type in MEDIATYPE_FILTER:
        q = f"({query}) AND mediatype:({MEDIATYPE_FILTER[media_type]})"
    url = http.build_url(SEARCH_URL, {"q": q, "rows": rows, "output": "json"})
    # advancedsearch wants repeated fl[] params; urlencode can't repeat keys via a dict.
    for f in ("identifier", "title", "year", "licenseurl", "collection", "mediatype"):
        url += f"&fl[]={f}"
    data = http.getjson(url)
    return data.get("response", {}).get("docs", [])


def metadata(identifier: str) -> dict:
    return http.getjson(METADATA_URL.format(ident=identifier))


def files(identifier: str) -> list[dict]:
    md = metadata(identifier)
    return [f for f in md.get("files", []) if f.get("source") in ("original", "derivative")]


def pick_file(file_list: list[dict], kind: str | None = None) -> dict | None:
    """Pick the largest file matching `kind` ('video'/'image'/'document'), else largest overall."""
    exts = {"video": VIDEO_EXTS, "image": IMAGE_EXTS, "document": DOC_EXTS}.get(kind)
    candidates = file_list
    if exts:
        matched = [f for f in file_list if f["name"].lower().endswith(exts)]
        if matched:
            candidates = matched
    if not candidates:
        return None
    return sorted(candidates, key=lambda f: int(f.get("size", 0) or 0), reverse=True)[0]


# ---------- licensing judgment ----------
# Adapted reasoning from vendor/lemo-opuscar/styles/newsreel/STYLE.md section 9
# (federal works, explicit licenses, pre-1929 publication): never invent a
# license; only read what archive.org itself states.

_PD_LICENSE_MARKERS = ("publicdomain", "/zero/", "cc0", "pdm")
_CC_BY_MARKERS = ("licenses/by/", "licenses/by-sa/")
_NC_ND_MARKERS = ("licenses/by-nc", "licenses/by-nd")


def judge_rights(meta: dict) -> dict:
    """Return license/commercial_use/attribution_required/confidence/notes based
    strictly on fields archive.org itself provides. Never guesses: if nothing
    in the metadata states a license, every field here stays None/"unknown".
    """
    m = meta.get("metadata", {})
    out = {
        "license": None, "license_url": None, "commercial_use": None,
        "attribution_required": None, "confidence": "low",
        "notes": "", "subject_hint": m.get("subject"),
    }
    licenseurl = (m.get("licenseurl") or "").strip()
    collection = m.get("collection")
    collection = collection if isinstance(collection, list) else ([collection] if collection else [])
    collection_l = [c.lower() for c in collection]

    if licenseurl:
        lu = licenseurl.lower()
        out["license_url"] = licenseurl
        if any(mk in lu for mk in _PD_LICENSE_MARKERS):
            out.update(license="Public Domain / CC0 (stated by archive.org)", commercial_use=True,
                       attribution_required=False, confidence="high",
                       notes="licenseurl explicitly public domain / CC0.")
        elif any(mk in lu for mk in _NC_ND_MARKERS):
            out.update(license=licenseurl, commercial_use=False, attribution_required=True,
                       confidence="high", notes="NonCommercial/NoDerivatives license -- not usable commercially.")
        elif any(mk in lu for mk in _CC_BY_MARKERS):
            out.update(license=licenseurl, commercial_use=True, attribution_required=True,
                       confidence="high", notes="CC BY / CC BY-SA, attribution required.")
        else:
            out.update(license=licenseurl, commercial_use=None, attribution_required=True,
                        confidence="low", notes="licenseurl present but not a recognized PD/CC pattern; treat as unknown.")
        return out

    rights = (m.get("rights") or "").strip()
    if rights:
        rl = rights.lower()
        if "public domain" in rl or "no known copyright" in rl or "not protected by copyright" in rl:
            out.update(license=rights, commercial_use=True, attribution_required=False,
                       confidence="medium", notes="item 'rights' field states public domain / no known copyright.")
            return out

    # US federal government work signal (collection tag, or explicit creator).
    creator = (m.get("creator") or "")
    creator = " ".join(creator) if isinstance(creator, list) else creator
    is_fed = ("usgovernmentworks" in collection_l or "nara" in collection_l
              or "national archives" in creator.lower())
    if is_fed:
        out.update(license="US Government Work (public domain in the US, 17 U.S.C. 105)",
                   commercial_use=True, attribution_required=False, confidence="medium",
                   notes=f"collection/creator indicates a US federal government work (creator={creator!r}, collection={collection!r}); verify provenance before relying on this for a donated/contractor collection.")
        return out

    out["notes"] = "no license/rights field and no federal-work signal in archive.org metadata; marked unknown."
    return out


def download(identifier: str, filename: str, dest: Path, max_mb: float = 1500) -> dict:
    url = DOWNLOAD_URL.format(ident=identifier, fname=urllib.parse.quote(filename))
    info = http.download(url, dest, max_mb=max_mb)
    info["url"] = url
    return info


def details_url(identifier: str) -> str:
    return DETAILS_URL.format(ident=identifier)
