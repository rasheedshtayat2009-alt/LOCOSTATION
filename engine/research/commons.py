"""Wikimedia Commons adapter: w/api.php search + imageinfo (extmetadata for
license/author/credit) + download.

Ported (not copied) from the pattern in
vendor/lemo-opuscar/styles/kino-montage/demo/tools/footage.py's
`search_commons` and the `commons:` branch of `resolve`.

Commons' own `extmetadata` is the single source of truth for license here --
per vendor/lemo-opuscar/styles/newsreel/STYLE.md section 9: read the license
template on the file page (PD-US-expired, PD-US-no-notice, PD-USGov, CC0,
CC BY ...); a vague "no known restrictions" statement from an upstream
institution (which Commons sometimes carries through from LOC/DPLA records)
is not itself sufficient and is treated as unknown here.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from . import http

API_URL = "https://commons.wikimedia.org/w/api.php"
PAGE_URL = "https://commons.wikimedia.org/wiki/{title}"

IIPROPS = "url|size|mime|extmetadata"


def _strip_html(s: str) -> str:
    return re.sub(r"<[^>]+>", "", s or "").strip()


def search(query: str, limit: int = 20, file_type: str | None = None) -> list[dict]:
    """file_type: None|'video'|'image'."""
    ft = {"video": " filetype:video", "image": " filetype:bitmap"}.get(file_type, "")
    url = http.build_url(API_URL, {
        "action": "query", "generator": "search", "gsrsearch": query + ft,
        "gsrnamespace": 6, "gsrlimit": limit, "prop": "imageinfo",
        "iiprop": IIPROPS, "format": "json",
    })
    data = http.getjson(url)
    pages = data.get("query", {}).get("pages", {})
    out = []
    for p in sorted(pages.values(), key=lambda p: p.get("index", 0)):
        ii = (p.get("imageinfo") or [{}])[0]
        em = ii.get("extmetadata", {})
        out.append({
            "title": p["title"],
            "width": ii.get("width"), "height": ii.get("height"),
            "mime": ii.get("mime"), "duration": ii.get("duration"),
            "license_short": em.get("LicenseShortName", {}).get("value"),
            "descriptionurl": ii.get("descriptionurl"),
        })
    return out


def imageinfo(title: str) -> dict | None:
    """title can be with or without the 'File:' prefix."""
    if not title.startswith("File:"):
        title = "File:" + title
    url = http.build_url(API_URL, {
        "action": "query", "titles": title, "prop": "imageinfo",
        "iiprop": IIPROPS, "format": "json",
    })
    data = http.getjson(url)
    pages = data.get("query", {}).get("pages", {})
    page = next(iter(pages.values()), None)
    if not page or "imageinfo" not in page:
        return None
    ii = page["imageinfo"][0]
    em = ii.get("extmetadata", {})

    def v(k: str) -> str:
        return _strip_html(em.get(k, {}).get("value", ""))

    return {
        "title": title,
        "url": ii.get("url"),
        "descriptionurl": ii.get("descriptionurl"),
        "width": ii.get("width"), "height": ii.get("height"),
        "mime": ii.get("mime"), "duration": ii.get("duration"),
        "license_short": v("LicenseShortName"),
        "license_url": v("LicenseUrl"),
        "attribution_required_raw": v("AttributionRequired"),
        "artist": v("Artist"),
        "credit": v("Credit"),
        "date": v("DateTimeOriginal") or v("DateTime"),
        "object_name": v("ObjectName"),
        "image_description": v("ImageDescription"),
        "usage_terms": v("UsageTerms"),
        "restrictions": v("Restrictions"),
    }


# ---------- licensing judgment ----------
# Trust Commons' own LicenseShortName/UsageTerms fields directly -- that IS
# the file page's license template, read programmatically. Never infer a
# license from "no known restrictions" alone (see STYLE.md section 9: LOC/DPLA
# "no known restrictions" carried onto a Commons page is not, by itself,
# enough -- only act on this module's own PD/CC0/CC-BY detection below).

_PD_PATTERNS = ("public domain", "pd-", "cc0")
_CC_BY_PATTERNS = ("cc by", "cc-by")  # includes cc by-sa
# Deliberately specific (not bare "nc"/"nd", which false-match ordinary words
# like "France" or "second") -- these are the actual Commons LicenseShortName
# tokens for non-free licenses.
_RESTRICTIVE_PATTERNS = ("-nc", " nc", "-nd", " nd", "non-commercial", "noncommercial", "no derivative")


def judge_rights(info: dict) -> dict:
    out = {"license": None, "license_url": info.get("license_url") or None,
           "commercial_use": None, "attribution_required": None,
           "confidence": "low", "notes": ""}
    lic = (info.get("license_short") or "").strip()
    if not lic:
        out["notes"] = "Commons extmetadata has no LicenseShortName; marked unknown."
        return out
    ll = lic.lower()
    out["license"] = lic
    if any(p in ll for p in _PD_PATTERNS):
        out.update(commercial_use=True, attribution_required=False, confidence="high",
                    notes="Commons file page states a public-domain / CC0 license.")
    elif any(p in ll for p in _RESTRICTIVE_PATTERNS):
        out.update(commercial_use=False, attribution_required=True, confidence="high",
                    notes="Commons file page states a NonCommercial/NoDerivatives-style license; not usable commercially.")
    elif any(p in ll for p in _CC_BY_PATTERNS):
        out.update(commercial_use=True, attribution_required=True, confidence="high",
                    notes="Commons file page states a CC BY / CC BY-SA license; attribution (and ShareAlike for -SA) required.")
    else:
        out.update(commercial_use=None, attribution_required=True, confidence="low",
                    notes=f"unrecognized license string {lic!r}; marked unknown rather than guessed.")
    return out


def download(title: str, dest: Path, max_mb: float = 1500) -> dict:
    info = imageinfo(title)
    if not info or not info.get("url"):
        raise ValueError(f"not found on Commons: {title}")
    result = http.download(info["url"], dest, max_mb=max_mb)
    result["url"] = info["url"]
    return result
