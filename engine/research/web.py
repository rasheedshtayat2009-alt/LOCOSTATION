"""General-internet-discovery adapter -- the landing point for "web" assets
found beyond the fixed archive adapters (ia.py/commons.py/loc.py/etc).

WHY THIS MODULE EXISTS, AND WHY IT IS SHAPED THE WAY IT IS:

This project has no Bing Web Search API / Google Custom Search / SerpAPI
credential configured in this environment (checked: no such key is set,
and none of those providers are free/keyless). Scraping Google/Bing search
result pages directly without an official API would mean bypassing their
anti-bot/ToS restrictions -- something this project's own standing rules
explicitly forbid ("never bypass access restrictions ... or authentication").

What this environment DOES have is an orchestrating agent (the Claude
session that runs this whole pipeline, exactly as it has for every other
step: the Director, the QC frame-by-frame visual inspection throughout
this project's own development, etc.) with its own real web-search and
page-fetch tools, AND a real multimodal/vision capability of its own (it
can look at an actual image or a video frame and judge what's really in
it, not just trust a filename or caption).

So "general internet research" in this pipeline is NOT a fully-autonomous
Python API call chain (there is no such API available here) -- it is the
orchestrating agent performing the actual search/fetch/visual-inspection
steps itself, using tools it already has, and then handing each accepted
candidate to THIS module (a thin, deterministic "accept what's already
been found and verified" adapter) so it goes through the exact same
download/cache/licensing-gate/manifest pipeline as every archive-adapter
asset. This keeps the one invariant that matters most -- nothing enters
asset_manifest.json without passing licensing.validate_license() -- true
for web-discovered assets exactly as it is for IA/LOC/Commons ones.

If a real search-API credential (Bing Web Search API, SerpAPI, etc.) is
later supplied, a proper programmatic search function can be added here
alongside fetch_web_asset() without changing the manifest/licensing
contract at all -- this module's shape does not assume one search method
over another.
"""
from __future__ import annotations

from pathlib import Path
from urllib.parse import urlsplit

from . import http

IS_ARCHIVAL_DEFAULT = True  # a web-discovered asset CAN be genuine archival material (a railway
                             # museum's own site, a digitized newspaper, a manufacturer's archived
                             # manual) -- unlike Pexels/Pixabay this is not inherently non-archival.
                             # The caller must say so explicitly per-asset (see fetch_web_asset).


def fetch_web_asset(download_url: str, dest: Path, max_mb: float = 1500) -> dict:
    """Downloads a specific, already-discovered media URL. Does not search,
    does not guess a license, does not invent metadata -- every piece of
    information about this asset (title, author, license, subject, whether
    it's really archival) must come from the caller, who found and read
    the actual source page themselves. Raises the same exceptions as
    http.download (SourceBlocked, ValueError on oversize)."""
    info = http.download(download_url, dest, max_mb=max_mb)
    info["url"] = download_url
    return info


def guess_extension(url: str, content_type: str | None, default: str) -> str:
    """Best-effort file extension for a web-discovered URL: prefer the
    URL's own path suffix (stripped of query/fragment, same discipline as
    cli.py's _url_ext -- a bare path suffix, not a guess from content-type
    alone, since content-type strings vary a lot across ad-hoc web hosts)."""
    path = urlsplit(url).path
    suffix = Path(path).suffix
    import re
    if suffix and re.fullmatch(r"\.[A-Za-z0-9]+", suffix) and len(suffix) <= 6:
        return suffix
    # fall back to content-type only if the URL path gave nothing usable
    if content_type:
        ct = content_type.split(";")[0].strip().lower()
        _CT_EXT = {
            "image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp",
            "video/mp4": ".mp4", "video/webm": ".webm", "application/pdf": ".pdf",
        }
        if ct in _CT_EXT:
            return _CT_EXT[ct]
    return default
