"""Pexels API adapter -- supplementary NON-ARCHIVAL stock photo/video source.

https://api.pexels.com/v1/search (photos)
https://api.pexels.com/videos/search (videos)

This is explicitly a lower-priority fallback source, never a substitute for
verified period material: every record this module produces must be marked
`is_archival=False` on the resulting AssetRecord (see `IS_ARCHIVAL` below
and cli.py's wiring) so downstream code can never confuse modern stock
footage/photography with real historical material.

**Credential requirement (verified live):** a keyless request returns a
clean HTTP 401 with a structured JSON error body (verified live while
building this module):

    GET https://api.pexels.com/v1/search?query=train
    -> 401 {"status":401,"code":"Unauthorized","message":"Missing API key"}

Required credential: environment variable `PEXELS_API_KEY`, sent as the
`Authorization` header (per Pexels' own documentation -- not a Bearer
prefix, just the raw key).

Response shape (from Pexels' publicly documented API):
  photos search: `{"photos": [{"id", "width", "height", "url"
  (Pexels page), "photographer", "photographer_url", "alt",
  "src": {"original", "large2x", "large", ...}}], "total_results": int}`.
  videos search: `{"videos": [{"id", "width", "height", "duration", "url",
  "user": {"name", "url"}, "video_files": [{"link", "quality", "width",
  "height", "file_type"}]}], "total_results": int}`.
"""
from __future__ import annotations

import os
import urllib.request
from pathlib import Path

from . import http

PHOTO_SEARCH_URL = "https://api.pexels.com/v1/search"
VIDEO_SEARCH_URL = "https://api.pexels.com/videos/search"
API_KEY_ENV = "PEXELS_API_KEY"
IS_ARCHIVAL = False  # every asset from this adapter -- stock, not verified period material.


class MissingCredential(Exception):
    pass


def _api_key() -> str:
    key = os.environ.get(API_KEY_ENV)
    if not key:
        raise MissingCredential(
            f"{API_KEY_ENV} is not set. Pexels requires a free API key "
            f"(https://www.pexels.com/api/) -- every request 401s without one (verified live). "
            f"Set {API_KEY_ENV} and retry."
        )
    return key


def _get_json_with_auth(url: str, timeout: float = 30) -> dict:
    import json
    req = urllib.request.Request(url, headers={
        "User-Agent": http.USER_AGENT, "Authorization": _api_key(),
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception as e:  # noqa: BLE001
        raise http.SourceBlocked(f"{url} -> {e!r}") from e


def search_photos(query: str, rows: int = 20) -> list[dict]:
    url = http.build_url(PHOTO_SEARCH_URL, {"query": query, "per_page": rows})
    return _get_json_with_auth(url).get("photos", [])


def search_videos(query: str, rows: int = 20) -> list[dict]:
    url = http.build_url(VIDEO_SEARCH_URL, {"query": query, "per_page": rows})
    return _get_json_with_auth(url).get("videos", [])


def get_photo(photo_id: str | int) -> dict:
    return _get_json_with_auth(f"https://api.pexels.com/v1/photos/{photo_id}")


def get_video(video_id: str | int) -> dict:
    return _get_json_with_auth(f"https://api.pexels.com/videos/videos/{video_id}")


def best_photo_file(photo: dict) -> str | None:
    src = photo.get("src") or {}
    return src.get("original") or src.get("large2x") or src.get("large")


def best_video_file(video: dict) -> dict | None:
    files = video.get("video_files") or []
    if not files:
        return None
    return sorted(files, key=lambda f: (f.get("width") or 0) * (f.get("height") or 0), reverse=True)[0]


def download_photo(photo: dict, dest: Path, max_mb: float = 200) -> dict:
    url = best_photo_file(photo)
    if not url:
        raise ValueError(f"no src file on Pexels photo {photo.get('id')}")
    info = http.download(url, dest, max_mb=max_mb)
    info["url"] = url
    return info


def download_video(video: dict, dest: Path, max_mb: float = 1500) -> dict:
    f = best_video_file(video)
    if not f or not f.get("link"):
        raise ValueError(f"no video_files on Pexels video {video.get('id')}")
    info = http.download(f["link"], dest, max_mb=max_mb)
    info["url"] = f["link"]
    return info


# ---------- licensing judgment ----------
# Pexels grants a single, explicit, platform-wide license to every photo
# and video on the service (the "Pexels License"): free for commercial and
# non-commercial use, no attribution required. This is not guessed -- it is
# Pexels' own published terms applying uniformly to all content served by
# this API (https://www.pexels.com/license/), which is a meaningfully
# different situation from an aggregator like DPLA/Commons where each item
# carries its own independent rights statement. Confidence is "high" (the
# platform states this unconditionally) but every record is still also
# marked `is_archival=False` -- a clean commercial license does not make
# stock footage into verified historical material.

def judge_rights(_item: dict | None = None) -> dict:
    return {
        "license": "Pexels License (free for commercial & non-commercial use, no attribution required)",
        "license_url": "https://www.pexels.com/license/",
        "commercial_use": True,
        "attribution_required": False,
        "confidence": "high",
        "notes": ("Pexels' platform-wide license applies uniformly to all content served by this API "
                  "(not a per-item license field, but an explicit, documented, unconditional grant "
                  "Pexels itself states for everything on the service). This is supplementary stock "
                  "material, not verified archival/period footage -- is_archival=False."),
    }
