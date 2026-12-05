"""Pixabay API adapter -- supplementary NON-ARCHIVAL stock photo/video source.

https://pixabay.com/api/ (images)
https://pixabay.com/api/videos/ (videos)

Same treatment as pexels.py: a lower-priority fallback source, never a
substitute for verified period material. Every record this module produces
must be marked `is_archival=False` on the resulting AssetRecord.

**Credential requirement (verified live):** a keyless request returns a
clean HTTP 400 with a structured error body (verified live while building
this module):

    GET https://pixabay.com/api/?q=train
    -> 400 "[ERROR 400] Invalid or missing API key (https://pixabay.com/api/docs/)."

Required credential: environment variable `PIXABAY_API_KEY`, sent as the
`key` query parameter.

Response shape (from Pixabay's publicly documented API):
  images: `{"total": int, "totalHits": int, "hits": [{"id", "pageURL",
  "type", "tags", "imageWidth", "imageHeight", "largeImageURL",
  "user", "user_id"}]}`.
  videos: `{"total": int, "totalHits": int, "hits": [{"id", "pageURL",
  "tags", "duration", "user", "videos": {"large": {"url", "width",
  "height", "size"}, "medium": {...}, "small": {...}, "tiny": {...}}}]}`.
"""
from __future__ import annotations

import os
from pathlib import Path

from . import http

IMAGE_SEARCH_URL = "https://pixabay.com/api/"
VIDEO_SEARCH_URL = "https://pixabay.com/api/videos/"
API_KEY_ENV = "PIXABAY_API_KEY"
IS_ARCHIVAL = False  # every asset from this adapter -- stock, not verified period material.


class MissingCredential(Exception):
    pass


def _api_key() -> str:
    key = os.environ.get(API_KEY_ENV)
    if not key:
        raise MissingCredential(
            f"{API_KEY_ENV} is not set. Pixabay requires a free API key "
            f"(https://pixabay.com/api/docs/) -- every request 400s without one (verified live). "
            f"Set {API_KEY_ENV} and retry."
        )
    return key


def search_images(query: str, rows: int = 20) -> list[dict]:
    url = http.build_url(IMAGE_SEARCH_URL, {"key": _api_key(), "q": query, "per_page": max(rows, 3)})
    data = http.getjson(url)
    return data.get("hits", [])


def search_videos(query: str, rows: int = 20) -> list[dict]:
    url = http.build_url(VIDEO_SEARCH_URL, {"key": _api_key(), "q": query, "per_page": max(rows, 3)})
    data = http.getjson(url)
    return data.get("hits", [])


def get_image(image_id: str | int) -> dict | None:
    url = http.build_url(IMAGE_SEARCH_URL, {"key": _api_key(), "id": image_id})
    hits = http.getjson(url).get("hits", [])
    return hits[0] if hits else None


def get_video(video_id: str | int) -> dict | None:
    url = http.build_url(VIDEO_SEARCH_URL, {"key": _api_key(), "id": video_id})
    hits = http.getjson(url).get("hits", [])
    return hits[0] if hits else None


def best_image_file(hit: dict) -> str | None:
    return hit.get("largeImageURL") or hit.get("webformatURL")


def best_video_file(hit: dict) -> dict | None:
    videos = hit.get("videos") or {}
    for q in ("large", "medium", "small", "tiny"):
        if videos.get(q, {}).get("url"):
            return videos[q]
    return None


def download_image(hit: dict, dest: Path, max_mb: float = 200) -> dict:
    url = best_image_file(hit)
    if not url:
        raise ValueError(f"no image URL on Pixabay hit {hit.get('id')}")
    info = http.download(url, dest, max_mb=max_mb)
    info["url"] = url
    return info


def download_video(hit: dict, dest: Path, max_mb: float = 1500) -> dict:
    f = best_video_file(hit)
    if not f or not f.get("url"):
        raise ValueError(f"no videos.* URL on Pixabay hit {hit.get('id')}")
    info = http.download(f["url"], dest, max_mb=max_mb)
    info["url"] = f["url"]
    return info


# ---------- licensing judgment ----------
# Pixabay grants a single, explicit, platform-wide license to content
# served by this API (the "Content License" / "Pixabay License"): free for
# commercial use, no attribution required, with narrow carve-outs (don't
# resell/redistribute an unaltered copy as-is, don't imply endorsement, and
# images depicting identifiable people/recognizable brands/trademarks may
# need separate permission for some commercial uses). Like Pexels this is
# an explicit platform-wide grant, not a guess -- confidence "high" -- but
# every record stays is_archival=False, and the trademark/identifiable-
# people caveat is surfaced in notes for a human to actually check per
# asset rather than silently assumed clear.

def judge_rights(_item: dict | None = None) -> dict:
    return {
        "license": "Pixabay Content License (free for commercial use, no attribution required)",
        "license_url": "https://pixabay.com/service/license/",
        "commercial_use": True,
        "attribution_required": False,
        "confidence": "high",
        "notes": ("Pixabay's platform-wide Content License applies to content served by this API "
                  "(an explicit, documented, unconditional grant Pixabay itself states), not a "
                  "per-item field this engine is inferring. Pixabay's own license carves out "
                  "identifiable people/recognizable trademarks/brands as needing separate permission "
                  "for some commercial uses -- a human should still check the specific image/video "
                  "before final use for that narrow case. This is supplementary stock material, not "
                  "verified archival/period footage -- is_archival=False."),
    }
