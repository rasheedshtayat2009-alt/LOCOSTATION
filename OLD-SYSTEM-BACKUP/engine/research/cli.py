#!/usr/bin/env python3
"""Command-line entry point for the research engine: search / fetch / report.

Not hardcoded to railways or to any topic -- `--project` is just a folder
(cache/ and research/ live under it); the search terms are whatever you
pass. Records go to <project>/research/SOURCES.jsonl; `report` derives
asset_manifest.json and CREDITS.md from it.

Usage:
    python3 -m research.cli search ia "diesel locomotive 1939" --type video
    python3 -m research.cli search commons "EMD FT 103" --type image
    python3 -m research.cli search loc "diesel locomotive" --rows 10

    python3 -m research.cli fetch ia:CEP515 --project PROJECT --name steam_plow_1936 --type video
    python3 -m research.cli fetch "commons:File:Foo.jpg" --project PROJECT --name foo --type photo
    python3 -m research.cli fetch loc:fsac.1a34711 --project PROJECT --name emd_ft_washing --type photo

    python3 -m research.cli report --project PROJECT
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

from . import commons, dpla, europeana, google_patents, http, ia, loc, museum_sources, nara, pexels, pixabay, web
from . import licensing, ranking, verify
from .http import SourceBlocked


def _url_ext(url: str, default: str) -> str:
    """File extension for a download, read from the URL's *path* only (query
    string / fragment stripped first).

    BUG FOUND DURING THE emd-ft-dieselization-test end-to-end run (2026-12-05):
    Wikimedia Commons' imageinfo API now appends tracking params to its `url`
    field (e.g. `...Illinois.JPG?utm_source=commons.wikimedia.org&utm_campaign=
    imageinfo&utm_content=original`). The old `Path(download_url).suffix`
    call doesn't know about query strings, so it returned the garbage suffix
    `.org&utm_campaign=imageinfo&utm_content=original` instead of `.JPG` --
    the downloaded file (real, correct JPEG bytes) was saved with that
    garbage string as its extension. Not fatal (ffprobe/the scene renderer
    both read file *content*, not the extension) but a real correctness bug
    that would confuse any extension-sniffing tool and is not the honest
    `.jpg`/`.JPG` this project's other examples always used. Fixed by
    stripping the query/fragment first via `urlsplit`, and only trusting the
    result if it looks like a real short alnum extension; falls back to
    `default` otherwise."""
    path = urlsplit(url).path
    suffix = Path(path).suffix
    if suffix and len(suffix) <= 6 and re.fullmatch(r"\.[A-Za-z0-9]+", suffix):
        return suffix
    return default
from .manifest import AssetRecord, append_record, build_manifest, load_records, write_credits_md

_MISSING_CREDENTIAL_TYPES = (
    nara.MissingCredential, europeana.MissingCredential, dpla.MissingCredential,
    pexels.MissingCredential, pixabay.MissingCredential,
)


def _probe(path: Path) -> dict:
    """Best-effort ffprobe of a downloaded file -- fills resolution/duration
    from the file itself rather than trusting a source's metadata alone.
    Silently returns {} if ffprobe isn't available or the file isn't media."""
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "stream=width,height:format=duration",
             "-of", "json", str(path)], capture_output=True, text=True, timeout=30,
        ).stdout
        j = json.loads(out)
        streams = j.get("streams", [])
        dims = next(((s.get("width"), s.get("height")) for s in streams if s.get("width")), (None, None))
        dur = j.get("format", {}).get("duration")
        return {
            "resolution": f"{dims[0]}x{dims[1]}" if dims[0] else None,
            "duration_seconds": float(dur) if dur else None,
        }
    except Exception:
        return {}


def _project_paths(project: str) -> dict[str, Path]:
    root = Path(project)
    research = root / "research"
    cache = root / "cache"
    return {
        "root": root, "research": research, "cache": cache,
        "sources": research / "SOURCES.jsonl",
        "manifest": research / "asset_manifest.json",
        "credits": research / "CREDITS.md",
    }


# ---------- search ----------

def cmd_search(a: argparse.Namespace) -> None:
    if a.source == "ia":
        for d in ia.search(a.query, rows=a.rows, media_type=a.type if a.type != "any" else None):
            col = d.get("collection"); col = ",".join(col) if isinstance(col, list) else col
            print(f"ia:{d['identifier']}\t{d.get('year', '')}\t{d.get('title', '')[:80]}\t[{col}]\t{d.get('licenseurl', '')}")
    elif a.source == "commons":
        for r in commons.search(a.query, limit=a.rows, file_type=a.type if a.type != "any" else None):
            print(f"commons:\"{r['title']}\"\t{r.get('width')}x{r.get('height')}\t{r.get('license_short')}")
    elif a.source == "loc":
        try:
            for r in loc.search(a.query, rows=a.rows):
                print(f"loc:{r.get('id', '')}\t{r.get('title', '')[:80]}\t{r.get('url', '')}")
        except SourceBlocked as e:
            print(f"BLOCKED: {e}", file=sys.stderr)
            print("loc.gov search is unreliable from this network (see loc.py docstring); "
                  "find an item id another way (a citation, a Commons mirror) and use "
                  "`fetch loc:<resource-or-item-id>` directly.", file=sys.stderr)
            sys.exit(2)
    elif a.source == "google_patents":
        try:
            country = "US"  # the brief's reasoning (granted-US-patent PD inference) only applies to US patents.
            for p in google_patents.search(a.query, country=country):
                print(f"google_patents:{p.get('publication_number')}\t{p.get('grant_date', '')}\t"
                      f"{(p.get('title') or '').strip()[:80]}\t{p.get('assignee', '')}")
        except SourceBlocked as e:
            print(f"BLOCKED: {e}", file=sys.stderr)
            print("Google Patents' xhr/query endpoint applies bot-defense throttling from this "
                  "network (observed live while building google_patents.py); retry later or with "
                  "a longer backoff.", file=sys.stderr)
            sys.exit(2)
    elif a.source == "nara":
        try:
            for r in nara.search(a.query, rows=a.rows):
                print(f"nara:{r.get('naId')}\t{r.get('title', '')[:80]}")
        except nara.MissingCredential as e:
            print(f"BLOCKED (missing credential): {e}", file=sys.stderr)
            sys.exit(2)
    elif a.source == "europeana":
        try:
            for it in europeana.search(a.query, rows=a.rows, media_type=a.type if a.type != "any" else None):
                title = (it.get("title") or [""])[0] if isinstance(it.get("title"), list) else it.get("title", "")
                print(f"europeana:{it.get('id')}\t{title[:80]}\t{it.get('rights', [''])}")
        except europeana.MissingCredential as e:
            print(f"BLOCKED (missing credential): {e}", file=sys.stderr)
            sys.exit(2)
    elif a.source == "dpla":
        try:
            for d in dpla.search(a.query, rows=a.rows, media_type=a.type if a.type != "any" else None):
                sr = d.get("sourceResource", {})
                print(f"dpla:{d.get('id')}\t{str(sr.get('title', ''))[:80]}\t{sr.get('rights', '')}")
        except dpla.MissingCredential as e:
            print(f"BLOCKED (missing credential): {e}", file=sys.stderr)
            sys.exit(2)
    elif a.source == "pexels":
        try:
            if a.type == "video":
                for v in pexels.search_videos(a.query, rows=a.rows):
                    print(f"pexels:video:{v.get('id')}\t{v.get('width')}x{v.get('height')}\t{v.get('duration')}s")
            else:
                for p in pexels.search_photos(a.query, rows=a.rows):
                    print(f"pexels:photo:{p.get('id')}\t{p.get('width')}x{p.get('height')}\t{p.get('photographer', '')}")
        except pexels.MissingCredential as e:
            print(f"BLOCKED (missing credential): {e}", file=sys.stderr)
            sys.exit(2)
    elif a.source == "pixabay":
        try:
            if a.type == "video":
                for v in pixabay.search_videos(a.query, rows=a.rows):
                    print(f"pixabay:video:{v.get('id')}\t{v.get('duration')}s\t{v.get('user', '')}")
            else:
                for p in pixabay.search_images(a.query, rows=a.rows):
                    print(f"pixabay:image:{p.get('id')}\t{p.get('imageWidth')}x{p.get('imageHeight')}\t{p.get('user', '')}")
        except pixabay.MissingCredential as e:
            print(f"BLOCKED (missing credential): {e}", file=sys.stderr)
            sys.exit(2)
    elif a.source == "curated_lead":
        for lead in museum_sources.make_leads(a.query):
            print(f"curated_lead:{lead['institution']}\t{lead['search_url'] or lead['base_url']}")


# ---------- fetch ----------

def _resolve_ia(ident_and_file: str, max_mb: float) -> tuple[str, dict, dict]:
    ident, _, fname = ident_and_file.partition("/")
    meta = ia.metadata(ident)
    rights = ia.judge_rights(meta)
    flist = ia.files(ident)
    if not fname:
        chosen = ia.pick_file(flist, "video") or ia.pick_file(flist, "image") or ia.pick_file(flist, "document")
        if not chosen:
            sys.exit(f"no video/image/document file in archive.org item {ident}")
        fname = chosen["name"]
    m = meta.get("metadata", {})
    info = {
        "source_page": ia.details_url(ident), "title": m.get("title"),
        "author": m.get("creator"), "date": m.get("date") or m.get("year"),
        "download_url": ia.DOWNLOAD_URL.format(ident=ident, fname=fname),
    }
    return fname, info, rights


def _resolve_commons(title: str) -> tuple[dict, dict]:
    title = title.strip('"')
    info = commons.imageinfo(title)
    if not info:
        sys.exit(f"not found on Commons: {title}")
    rights = commons.judge_rights(info)
    out = {
        "source_page": info["descriptionurl"], "title": info.get("object_name") or title,
        "author": info.get("artist") or info.get("credit"), "date": info.get("date"),
        "download_url": info["url"], "resolution": f"{info.get('width')}x{info.get('height')}" if info.get("width") else None,
        "duration_seconds": info.get("duration"),
    }
    return out, rights


def _resolve_loc(loc_id: str) -> tuple[dict, dict, str | None]:
    """loc_id is a resource id (e.g. 'fsac.1a34711') or a bare item id."""
    try:
        if "." in loc_id:
            res = loc.resource(loc_id)
            item_id = loc.item_id_from_resource(res)
            full = loc.item(item_id) if item_id else res
        else:
            full = loc.item(loc_id)
    except SourceBlocked as e:
        sys.exit(f"LOC blocked: {e}")
    rights = loc.judge_rights(full)
    best = loc.best_image_file(full)
    it = full.get("item", {})
    title = it.get("title")
    date = it.get("created_published") or it.get("date")
    date = " / ".join(date) if isinstance(date, list) else date
    info = {
        "source_page": full.get("item", {}).get("id") or f"https://www.loc.gov/resource/{loc_id}/",
        "title": title, "author": rights.get("repository") or "Library of Congress",
        "date": date, "download_url": best["url"] if best else None,
        "resolution": f"{best['width']}x{best['height']}" if best else None,
    }
    return info, rights, (it.get("call_number") if isinstance(it.get("call_number"), str) else None)


def _resolve_google_patents(pub_number: str) -> tuple[dict, dict]:
    patent = google_patents.patent_detail(pub_number)
    if not patent:
        sys.exit(f"not found on Google Patents: {pub_number}")
    rights = google_patents.judge_rights(patent)
    inventor = patent.get("inventor")
    assignee = patent.get("assignee")
    author = ", ".join(x for x in (inventor, f"assignor to {assignee}" if assignee else None) if x)
    info = {
        "source_page": google_patents.patent_page_url(patent), "title": (patent.get("title") or "").strip(),
        "author": author or None, "date": patent.get("grant_date") or patent.get("publication_date"),
        "download_url": google_patents.pdf_url(patent),
    }
    return info, rights


def _resolve_nara(na_id: str) -> tuple[dict, dict]:
    record = nara.record_by_naid(na_id)
    if not record:
        sys.exit(f"not found on NARA catalog: naId={na_id}")
    rights = nara.judge_rights(record)
    obj = nara.best_digital_object(record)
    creators = record.get("creators") or []
    author = ", ".join(str(c) for c in creators) if creators else None
    info = {
        "source_page": nara.catalog_page_url(na_id), "title": record.get("title"),
        "author": author, "date": None,
        "download_url": obj.get("objectUrl") if obj else None,
    }
    return info, rights


def _resolve_europeana(europeana_id: str) -> tuple[dict, dict]:
    item = europeana.record(europeana_id)
    if not item:
        sys.exit(f"not found on Europeana: {europeana_id}")
    rights = europeana.judge_rights(item)
    title = item.get("title")
    title = title[0] if isinstance(title, list) else title
    provider = item.get("dataProvider")
    provider = provider[0] if isinstance(provider, list) else provider
    year = item.get("year")
    year = year[0] if isinstance(year, list) else year
    info = {
        "source_page": europeana.landing_page_url(item), "title": title,
        "author": provider, "date": year,
        "download_url": europeana.best_media_url(item),
    }
    return info, rights


def _resolve_dpla(dpla_id: str) -> tuple[dict, dict]:
    doc = dpla.record_by_id(dpla_id)
    if not doc:
        sys.exit(f"not found on DPLA: {dpla_id}")
    rights = dpla.judge_rights(doc)
    sr = doc.get("sourceResource", {})
    title = sr.get("title")
    title = title[0] if isinstance(title, list) else title
    info = {
        "source_page": dpla.landing_page_url(doc), "title": title,
        "author": doc.get("dataProvider"), "date": (sr.get("date") or {}).get("displayDate") if isinstance(sr.get("date"), dict) else sr.get("date"),
        "download_url": dpla.thumbnail_url(doc),
    }
    return info, rights


def _resolve_pexels(kind_and_id: str) -> tuple[dict, dict, str]:
    kind, _, pid = kind_and_id.partition(":")
    rights = pexels.judge_rights()
    if kind == "video":
        v = pexels.get_video(pid)
        f = pexels.best_video_file(v)
        info = {
            "source_page": v.get("url"), "title": "Pexels stock video",
            "author": (v.get("user") or {}).get("name"), "date": None,
            "download_url": f.get("link") if f else None,
            "resolution": f"{f.get('width')}x{f.get('height')}" if f else None,
            "duration_seconds": v.get("duration"),
        }
    else:
        p = pexels.get_photo(pid)
        info = {
            "source_page": p.get("url"), "title": p.get("alt") or "Pexels stock photo",
            "author": p.get("photographer"), "date": None,
            "download_url": pexels.best_photo_file(p),
            "resolution": f"{p.get('width')}x{p.get('height')}" if p.get("width") else None,
        }
    return info, rights, kind


def _resolve_pixabay(kind_and_id: str) -> tuple[dict, dict, str]:
    kind, _, pid = kind_and_id.partition(":")
    rights = pixabay.judge_rights()
    if kind == "video":
        v = pixabay.get_video(pid)
        if not v:
            sys.exit(f"not found on Pixabay: video {pid}")
        f = pixabay.best_video_file(v)
        info = {
            "source_page": v.get("pageURL"), "title": v.get("tags") or "Pixabay stock video",
            "author": v.get("user"), "date": None,
            "download_url": f.get("url") if f else None,
            "resolution": f"{f.get('width')}x{f.get('height')}" if f else None,
            "duration_seconds": v.get("duration"),
        }
    else:
        p = pixabay.get_image(pid)
        if not p:
            sys.exit(f"not found on Pixabay: image {pid}")
        info = {
            "source_page": p.get("pageURL"), "title": p.get("tags") or "Pixabay stock image",
            "author": p.get("user"), "date": None,
            "download_url": pixabay.best_image_file(p),
            "resolution": f"{p.get('imageWidth')}x{p.get('imageHeight')}" if p.get("imageWidth") else None,
        }
    return info, rights, kind


def cmd_fetch(a: argparse.Namespace) -> None:
    paths = _project_paths(a.project)
    source, _, rest = a.src.partition(":")
    out_dir = paths["cache"] / a.name
    out_dir.mkdir(parents=True, exist_ok=True)

    if source == "ia":
        fname, info, rights = _resolve_ia(rest, a.max_mb)
        dest = out_dir / fname
        dl = ia.download(rest.partition("/")[0], fname, dest, max_mb=a.max_mb)
        asset_id = f"ia:{rest}"
    elif source == "commons":
        info, rights = _resolve_commons(rest)
        ext = _url_ext(info["download_url"], ".bin")
        dest = out_dir / f"{a.name}{ext}"
        dl = commons.download(rest, dest, max_mb=a.max_mb)
        asset_id = f"commons:{rest}"
    elif source == "loc":
        info, rights, call_number = _resolve_loc(rest)
        if not info.get("download_url"):
            sys.exit(f"no downloadable image file found for LOC id {rest}")
        ext = _url_ext(info["download_url"], ".jpg")
        dest = out_dir / f"{a.name}{ext}"
        dl = loc.download_file(info["download_url"], dest, max_mb=a.max_mb)
        asset_id = f"loc:{rest}"
    elif source == "google_patents":
        try:
            info, rights = _resolve_google_patents(rest)
        except SourceBlocked as e:
            sys.exit(f"Google Patents blocked: {e}")
        if not info.get("download_url"):
            sys.exit(f"no PDF file found for Google Patents publication {rest}")
        dest = out_dir / f"{a.name}.pdf"
        dl = http.download(info["download_url"], dest, max_mb=a.max_mb)
        dl["url"] = info["download_url"]
        asset_id = f"google_patents:{rest}"
    elif source == "nara":
        try:
            info, rights = _resolve_nara(rest)
        except nara.MissingCredential as e:
            sys.exit(f"NARA blocked (missing credential): {e}")
        if not info.get("download_url"):
            sys.exit(f"no digitalObjects.objectUrl found for NARA naId={rest}")
        ext = _url_ext(info["download_url"], ".bin")
        dest = out_dir / f"{a.name}{ext}"
        dl = nara.download(info["download_url"], dest, max_mb=a.max_mb)
        asset_id = f"nara:{rest}"
    elif source == "europeana":
        try:
            info, rights = _resolve_europeana(rest)
        except europeana.MissingCredential as e:
            sys.exit(f"Europeana blocked (missing credential): {e}")
        if not info.get("download_url"):
            sys.exit(f"no edmIsShownBy media URL for Europeana id={rest}")
        ext = _url_ext(info["download_url"], ".bin")
        dest = out_dir / f"{a.name}{ext}"
        dl = http.download(info["download_url"], dest, max_mb=a.max_mb)
        dl["url"] = info["download_url"]
        asset_id = f"europeana:{rest}"
    elif source == "dpla":
        try:
            info, rights = _resolve_dpla(rest)
        except dpla.MissingCredential as e:
            sys.exit(f"DPLA blocked (missing credential): {e}")
        if not info.get("download_url"):
            sys.exit(f"no object/thumbnail URL for DPLA id={rest}")
        ext = _url_ext(info["download_url"], ".bin")
        dest = out_dir / f"{a.name}{ext}"
        dl = http.download(info["download_url"], dest, max_mb=a.max_mb)
        dl["url"] = info["download_url"]
        asset_id = f"dpla:{rest}"
    elif source == "pexels":
        try:
            info, rights, kind = _resolve_pexels(rest)
        except pexels.MissingCredential as e:
            sys.exit(f"Pexels blocked (missing credential): {e}")
        if not info.get("download_url"):
            sys.exit(f"no downloadable file for Pexels {rest}")
        ext = ".mp4" if kind == "video" else _url_ext(info["download_url"], ".jpg")
        dest = out_dir / f"{a.name}{ext}"
        dl = http.download(info["download_url"], dest, max_mb=a.max_mb)
        dl["url"] = info["download_url"]
        asset_id = f"pexels:{rest}"
    elif source == "pixabay":
        try:
            info, rights, kind = _resolve_pixabay(rest)
        except pixabay.MissingCredential as e:
            sys.exit(f"Pixabay blocked (missing credential): {e}")
        if not info.get("download_url"):
            sys.exit(f"no downloadable file for Pixabay {rest}")
        ext = ".mp4" if kind == "video" else _url_ext(info["download_url"], ".jpg")
        dest = out_dir / f"{a.name}{ext}"
        dl = http.download(info["download_url"], dest, max_mb=a.max_mb)
        dl["url"] = info["download_url"]
        asset_id = f"pixabay:{rest}"
    elif source == "web":
        # General-internet-discovery adapter: `rest` is a direct, already-discovered media URL
        # (see engine/research/web.py's module docstring for why this is "already discovered by
        # the orchestrating agent", not a programmatic search). Nothing here is derived from an
        # API -- every metadata field must come from the caller via --title/--source-page/
        # --date/--license/--commercial-use/--attribution, since there is no adapter response to
        # read it from.
        if not a.source_page:
            sys.exit("web: --source-page is required (the human-browsable page this media was "
                      "found on, for attribution/audit -- a bare media URL alone isn't enough)")
        if not a.title:
            sys.exit("web: --title is required (no adapter metadata exists for a web-discovered asset)")
        ext = web.guess_extension(rest, None, ".jpg" if a.type == "photo" else ".bin")
        dest = out_dir / f"{a.name}{ext}"
        dl = web.fetch_web_asset(rest, dest, max_mb=a.max_mb)
        info = {"source_page": a.source_page, "title": a.title, "date": a.date}
        rights = {}
        asset_id = f"web:{a.name}"
    else:
        sys.exit(f"unknown source prefix {source!r} (expected ia:/commons:/loc:/google_patents:/nara:/"
                  f"europeana:/dpla:/pexels:/pixabay:/web:)")

    if not rights.get("license") and a.license:
        rights["license"] = a.license
        rights["commercial_use"] = a.commercial_use
    if not rights.get("license_url") and a.license_url:
        rights["license_url"] = a.license_url
    if a.attribution:
        info["author"] = a.attribution
    if not info.get("source_page") and a.source_page:
        info["source_page"] = a.source_page
    if not info.get("title") and a.title:
        info["title"] = a.title
    if not info.get("date") and a.date:
        info["date"] = a.date

    probed = _probe(dest)
    if probed.get("resolution"):
        info["resolution"] = probed["resolution"]
    if probed.get("duration_seconds"):
        info["duration_seconds"] = probed["duration_seconds"]

    source_name = {
        "ia": "internet_archive", "commons": "wikimedia_commons", "loc": "loc",
        "google_patents": "google_patents", "nara": "nara", "europeana": "europeana",
        "dpla": "dpla", "pexels": "pexels", "pixabay": "pixabay", "web": "web",
    }[source]
    is_archival = source not in ("pexels", "pixabay") and not (source == "web" and a.not_archival)

    notes = (a.note or "") + ((" | " if a.note else "") + rights.get("notes", "") if rights.get("notes") else "")
    record_date = str(info.get("date")) if info.get("date") else None
    caption_text = str(info.get("title") or "")

    # Optional, explicit model/period VERIFICATION: never derived from general knowledge, only
    # from whether the claimed string actually appears (or is matched by structured date) in
    # this specific source's own text/metadata -- see engine/research/verify.py's module
    # docstring for why a false "verified" would be worse than an honest "can't verify" here.
    entity_verification = None
    if a.claimed_model:
        entity_verification = entity_verification or {}
        check = verify.verify_locomotive_claim(a.claimed_model, caption_text, a.note or "")
        entity_verification["model"] = check
        notes += (" | " if notes else "") + f"MODEL CLAIM ({a.claimed_model!r}): {check['reasoning']}"
        if not check["verified"]:
            print(f"WARNING: locomotive-model claim {a.claimed_model!r} is unverified against this source's "
                  f"own caption/notes text for {asset_id} -- recorded as unverifiable, not excluded.",
                  file=sys.stderr)
    if a.claimed_period:
        entity_verification = entity_verification or {}
        check = verify.verify_historical_period(a.claimed_period, caption_text, a.note or "", record_date)
        entity_verification["period"] = check
        notes += (" | " if notes else "") + f"PERIOD CLAIM ({a.claimed_period!r}): {check['reasoning']}"
        if not check["verified"]:
            print(f"WARNING: historical-period claim {a.claimed_period!r} is unverified against this source's "
                  f"own date field/caption/notes text for {asset_id} -- recorded as unverifiable, not excluded.",
                  file=sys.stderr)

    visual_verification = None
    if a.vv_result:
        if not a.vv_reasoning:
            sys.exit("--visual-verification-reasoning is required whenever --visual-verification-result is given "
                      "-- a bare result with no stated reasoning is exactly the kind of unverifiable claim this "
                      "project's standing rules forbid.")
        visual_verification = {"performed": True, "result": a.vv_result, "reasoning": a.vv_reasoning}

    record = AssetRecord(
        asset_id=asset_id, type=a.type, source=source_name,
        source_page=str(info.get("source_page") or ""),
        download_url=dl.get("url"), title=info.get("title"), author=info.get("author"),
        date=record_date,
        license=rights.get("license"), license_url=rights.get("license_url"),
        commercial_use=rights.get("commercial_use"), attribution_required=rights.get("attribution_required"),
        attribution_text=info.get("author") if rights.get("attribution_required") else None,
        resolution=info.get("resolution"), duration_seconds=info.get("duration_seconds"),
        subject=a.subject, confidence=rights.get("confidence", "low"), is_archival=is_archival,
        notes=notes,
        local_cache_path=str(dest),
        search_provider=a.search_provider, search_query=a.search_query,
        video_start_seconds=a.video_start, video_end_seconds=a.video_end,
        reconstruction_status=a.reconstruction_status, reason_for_selection=a.reason,
        visual_verification=visual_verification, entity_verification=entity_verification,
    )
    append_record(paths["sources"], record)
    print(f"fetched -> {dest} ({dl.get('size', 0) / 1e6:.2f} MB)")
    if not record.is_verified():
        print(f"WARNING: license unknown/unverified for {asset_id} -- excluded from asset_manifest.json "
              f"until a real license is confirmed. notes: {rights.get('notes')}", file=sys.stderr)
    else:
        check = licensing.validate_license(record)
        if not check["valid_for_commercial_documentary_use"]:
            print(f"WARNING: {asset_id} passed basic is_verified() but FAILS licensing.validate_license(): "
                  f"{check['notes']} -- will be excluded from asset_manifest.json/CREDITS.md by `report`.",
                  file=sys.stderr)


# ---------- report ----------

def cmd_report(a: argparse.Namespace) -> None:
    paths = _project_paths(a.project)

    def _passes_full_validation(record_dict: dict) -> bool:
        ar = AssetRecord(**{k: v for k, v in record_dict.items() if k in AssetRecord.__dataclass_fields__})
        check = licensing.validate_license(ar)
        if not check["valid_for_commercial_documentary_use"]:
            print(f"EXCLUDED by licensing.validate_license: {check['notes']}", file=sys.stderr)
        return check["valid_for_commercial_documentary_use"]

    verified = build_manifest(paths["sources"], paths["manifest"], extra_filter=_passes_full_validation)
    write_credits_md(paths["sources"], paths["credits"], title=a.title or "Credits", extra_filter=_passes_full_validation)
    all_records = len(verified)
    print(f"wrote {paths['manifest']} ({all_records} verified assets, all passing licensing.validate_license)")
    print(f"wrote {paths['credits']}")


# ---------- visual verification workflow ----------
#
# WHY THIS EXISTS: `fetch`'s --visual-verification-result/--visual-verification-reasoning flags
# (added earlier this phase) can only record a result at fetch time, in one shot, for an asset
# already known to be a good candidate. In practice the orchestrating agent needs to look at a
# candidate's ACTUAL image/frame content -- not just its filename/title/caption -- to decide that
# in the first place (see manifest.py's AssetRecord docstring on reconstruction_status /
# visual_verification: "not_performed" is the honest default and must never be silently upgraded).
# These two subcommands close that gap for an asset already fetched into SOURCES.jsonl:
#   extract-frame             pulls one real frame out of a cached video asset to a plain image
#                              file, so the agent's own multimodal Read can actually look at it
#                              (a photo asset needs no extraction -- its local_cache_path is
#                              already a viewable image).
#   sample-frames             the video-content-analysis workflow: pulls several frames spread
#                              across a long cached video (evenly, or at given timestamps) in one
#                              call, so the agent can actually find WHERE in a long archival film
#                              the relevant footage is, instead of guessing or always using the
#                              start of the file (see composer.py's ensure_playable_video()).
#   set-video-segment         records the chosen in/out point (video_start_seconds/
#                              video_end_seconds) against the existing record, in place, once the
#                              agent has actually identified which segment is relevant.
#   set-visual-verification   records the result of that inspection against the existing record,
#                              in place, without re-fetching or re-downloading anything.
# None of these perform any computer-vision/image-understanding themselves -- see
# engine/research/web.py's module docstring for why (no vision-model API credential in this
# environment) and the same honesty note applies here.

def _require_source_record(paths: dict, asset_id: str) -> dict:
    records = load_records(paths["sources"])
    match = next((r for r in records if r.get("asset_id") == asset_id), None)
    if match is None:
        sys.exit(f"no SOURCES.jsonl record found for asset_id {asset_id!r} in {paths['sources']}")
    return match


def cmd_extract_frame(a: argparse.Namespace) -> None:
    paths = _project_paths(a.project)
    match = _require_source_record(paths, a.asset_id)
    src = match.get("local_cache_path")
    if not src or not Path(src).exists():
        sys.exit(f"record {a.asset_id!r} has no existing local_cache_path to extract a frame from "
                  f"(local_cache_path={src!r})")
    out_path = Path(a.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-ss", str(a.time), "-i", str(src), "-frames:v", "1", "-q:v", "2", str(out_path)],
            capture_output=True, text=True, timeout=60, check=True,
        )
    except FileNotFoundError:
        sys.exit("ffmpeg is not available in this environment -- cannot extract a frame")
    except subprocess.CalledProcessError as e:
        sys.exit(f"ffmpeg failed extracting a frame at t={a.time}s from {src}: {e.stderr.strip()[-500:]}")
    if not out_path.exists() or out_path.stat().st_size == 0:
        sys.exit(f"ffmpeg reported success but produced no usable frame at {out_path} -- either "
                  f"{src} isn't a video (a photo asset needs no extraction; read its "
                  f"local_cache_path directly) or t={a.time}s is past the end of the video")
    print(f"extracted frame at t={a.time}s -> {out_path} ({out_path.stat().st_size} bytes); "
          f"read this file directly to actually look at it before recording a verification result")


def cmd_sample_frames(a: argparse.Namespace) -> None:
    paths = _project_paths(a.project)
    match = _require_source_record(paths, a.asset_id)
    src = match.get("local_cache_path")
    if not src or not Path(src).exists():
        sys.exit(f"record {a.asset_id!r} has no existing local_cache_path to sample frames from "
                  f"(local_cache_path={src!r})")

    if a.times:
        times = [float(t) for t in a.times.split(",")]
    else:
        duration = match.get("duration_seconds")
        if not duration:
            sys.exit(f"record {a.asset_id!r} has no duration_seconds on file -- pass --times explicitly "
                      f"(cannot compute --count evenly-spaced timestamps without a known duration)")
        # Evenly spaced strictly inside the file, never exactly at 0 or the very last frame
        # (both are disproportionately likely to be black/title-card/cut-point frames rather
        # than representative footage).
        margin = min(1.0, duration * 0.05)
        span = max(duration - 2 * margin, 0.1)
        times = [margin + span * i / max(a.count - 1, 1) for i in range(a.count)] if a.count > 1 else [duration / 2]

    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    extracted = []
    for t in times:
        frame_path = out_dir / f"{re.sub(r'[^A-Za-z0-9_.-]', '_', a.asset_id)}_t{t:.2f}.jpg"
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-ss", str(t), "-i", str(src), "-frames:v", "1", "-q:v", "2", str(frame_path)],
                capture_output=True, text=True, timeout=60, check=True,
            )
        except FileNotFoundError:
            sys.exit("ffmpeg is not available in this environment -- cannot sample frames")
        except subprocess.CalledProcessError as e:
            print(f"WARNING: ffmpeg failed at t={t:.2f}s: {e.stderr.strip()[-300:]}", file=sys.stderr)
            continue
        if frame_path.exists() and frame_path.stat().st_size > 0:
            extracted.append({"time": round(t, 2), "path": str(frame_path)})
        else:
            print(f"WARNING: t={t:.2f}s produced no usable frame (past the end of the video?)", file=sys.stderr)

    if not extracted:
        sys.exit(f"no frames could be extracted from {src} at any of the requested timestamps")
    print(json.dumps({"asset_id": a.asset_id, "source_duration_seconds": match.get("duration_seconds"),
                       "frames": extracted}, indent=2))
    print(f"\n{len(extracted)} frame(s) written -- read each file directly to actually look at it, "
          f"then record the segment that's actually relevant with set-video-segment.", file=sys.stderr)


def cmd_set_video_segment(a: argparse.Namespace) -> None:
    paths = _project_paths(a.project)
    match = _require_source_record(paths, a.asset_id)
    if a.end is not None and a.end <= a.start:
        sys.exit(f"--end ({a.end}) must be greater than --start ({a.start})")
    duration = match.get("duration_seconds")
    if duration and a.start >= duration:
        sys.exit(f"--start ({a.start}s) is at/past this asset's own duration_seconds ({duration}s)")
    record = AssetRecord(**{k: v for k, v in match.items() if k in AssetRecord.__dataclass_fields__})
    record.video_start_seconds = a.start
    record.video_end_seconds = a.end
    if a.reason:
        record.reason_for_selection = a.reason
    append_record(paths["sources"], record)
    print(f"recorded video_start_seconds={a.start}, video_end_seconds={a.end} for {a.asset_id} in "
          f"{paths['sources']} -- composer.py's ensure_playable_video() will seek to this segment "
          f"the next time a scene_plan is generated from this project's asset_manifest.json")


def cmd_set_visual_verification(a: argparse.Namespace) -> None:
    paths = _project_paths(a.project)
    record_dict = _require_source_record(paths, a.asset_id)
    record = AssetRecord(**{k: v for k, v in record_dict.items() if k in AssetRecord.__dataclass_fields__})
    record.visual_verification = {"performed": True, "result": a.result, "reasoning": a.reasoning}
    append_record(paths["sources"], record)
    print(f"recorded visual_verification={record.visual_verification} for {a.asset_id} in {paths['sources']}")
    if a.result == "rejected":
        print(f"NOTE: {a.asset_id} is marked visually REJECTED -- it stays in SOURCES.jsonl for audit "
              f"but should not be selected for this subject; it will still pass licensing.validate_license() "
              f"if its license is otherwise valid, since that check and visual verification are independent "
              f"gates (see railway_entities.py / ranking.py's identification gate for the selection-time check).",
              file=sys.stderr)


# ---------- fallback chain ----------

# Order matters: archival sources first (most to least reliable/reachable from this
# environment), then non-archival stock as a documented fallback, then the manual-
# review curated_lead tier as the last resort before recommending an AI-reconstruction
# disclosure. This mirrors ranking.py's _SOURCE_TIER ordering.
FALLBACK_CHAIN = ["ia", "loc", "commons", "nara", "europeana", "dpla", "google_patents", "pexels", "pixabay"]


def _search_source_for_fallback(source: str, query: str, media_type: str | None, rows: int) -> list[dict]:
    """Returns a list of dicts shaped like {"source": str, "ref": str, "raw": <native result>}
    -- `ref` is what you'd pass to `fetch <source>:<ref>`."""
    try:
        if source == "ia":
            return [{"source": "ia", "ref": d["identifier"], "raw": d}
                    for d in ia.search(query, rows=rows, media_type=media_type)]
        if source == "loc":
            return [{"source": "loc", "ref": r.get("id", ""), "raw": r} for r in loc.search(query, rows=rows)]
        if source == "commons":
            return [{"source": "commons", "ref": r["title"], "raw": r}
                    for r in commons.search(query, limit=rows, file_type=media_type)]
        if source == "nara":
            return [{"source": "nara", "ref": str(r.get("naId")), "raw": r} for r in nara.search(query, rows=rows)]
        if source == "europeana":
            return [{"source": "europeana", "ref": it.get("id"), "raw": it}
                    for it in europeana.search(query, rows=rows, media_type=media_type)]
        if source == "dpla":
            return [{"source": "dpla", "ref": d.get("id"), "raw": d}
                    for d in dpla.search(query, rows=rows, media_type=media_type)]
        if source == "google_patents":
            if media_type not in (None, "document"):
                return []
            return [{"source": "google_patents", "ref": p.get("publication_number"), "raw": p}
                    for p in google_patents.search(query, country="US")
                    if p.get("publication_number", "").startswith("US") and p.get("grant_date")]
        if source == "pexels":
            if media_type == "video":
                return [{"source": "pexels", "ref": f"video:{v['id']}", "raw": v} for v in pexels.search_videos(query, rows=rows)]
            return [{"source": "pexels", "ref": f"photo:{p['id']}", "raw": p} for p in pexels.search_photos(query, rows=rows)]
        if source == "pixabay":
            if media_type == "video":
                return [{"source": "pixabay", "ref": f"video:{v['id']}", "raw": v} for v in pixabay.search_videos(query, rows=rows)]
            return [{"source": "pixabay", "ref": f"image:{p['id']}", "raw": p} for p in pixabay.search_images(query, rows=rows)]
    except (SourceBlocked,) + _MISSING_CREDENTIAL_TYPES as e:
        print(f"  [fallback-chain] {source}: skipped ({e.__class__.__name__}: {e})", file=sys.stderr)
        return []
    return []


def cmd_fallback_chain(a: argparse.Namespace) -> dict:
    """Try sources in FALLBACK_CHAIN priority order; stop once `--min-results`
    high-confidence candidates are found. Returns a structured result dict
    (also printed as JSON) -- if nothing is found even at the lowest
    (curated_lead) tier, `recommend_ai_reconstruction_disclosure` is set
    True so the caller falls back to a clearly-labeled historical-
    reconstruction scene, per this project's house rule. This function
    never generates or calls out to any AI-image tool itself -- it only
    raises the flag.
    """
    media_type = a.type if a.type != "any" else None
    collected: list[dict] = []
    tried: list[str] = []

    for source in FALLBACK_CHAIN:
        tried.append(source)
        hits = _search_source_for_fallback(source, a.query, media_type, a.rows)
        print(f"[fallback-chain] {source}: {len(hits)} raw hits", file=sys.stderr)
        for h in hits:
            h["is_archival"] = source not in ("pexels", "pixabay")
            collected.append(h)
        # Rough high-confidence pass: for sources whose raw search result already carries an
        # explicit license-ish signal we can read without a second fetch (IA licenseurl, Commons
        # license_short, Europeana/DPLA rights), count those; everything else just adds to the
        # pool for a human/ranking.py pass, since judging rights properly needs the per-item
        # metadata fetch most of these only do in `fetch`.
        high_conf_so_far = sum(1 for h in collected if _looks_high_confidence(h))
        if high_conf_so_far >= a.min_results:
            print(f"[fallback-chain] reached {high_conf_so_far} apparently high-confidence "
                  f"candidate(s) at tier {source!r}; stopping.", file=sys.stderr)
            return {
                "query": a.query, "stopped_at_tier": source, "tried_tiers": tried,
                "candidates": _rank_fallback_candidates(collected, a.query, a.subject),
                "recommend_ai_reconstruction_disclosure": False,
            }

    if collected:
        return {
            "query": a.query, "stopped_at_tier": None, "tried_tiers": tried,
            "candidates": _rank_fallback_candidates(collected, a.query, a.subject),
            "recommend_ai_reconstruction_disclosure": False,
            "notes": (f"No tier reached --min-results={a.min_results} apparently-high-confidence hits, "
                      f"but {len(collected)} lower-confidence candidate(s) were found across all tiers. "
                      f"A human should review these with ranking.py before falling back further."),
        }

    # Nothing at all, even the automated tiers -- offer the curated_lead manual-review tier,
    # and flag the AI-reconstruction-disclosure fallback per this project's house rule.
    leads = museum_sources.make_leads(a.query, subject=a.subject)
    return {
        "query": a.query, "stopped_at_tier": None, "tried_tiers": tried + ["curated_lead"],
        "candidates": [], "curated_leads": leads,
        "recommend_ai_reconstruction_disclosure": True,
        "notes": ("No automated source (archival or stock) returned anything for this query. "
                  "curated_leads lists real institutions for a human to check manually. If this "
                  "footage/image is still needed, the caller should fall back to a clearly-labeled "
                  "historical-reconstruction (AI-generated) scene, per this project's house rule that "
                  "AI-reconstructed imagery is only ever a last resort and must always be labeled "
                  "on screen -- this function does not generate or request any such image itself."),
    }


def _hit_title(hit: dict) -> str:
    raw, source = hit["raw"], hit["source"]
    if source in ("ia", "loc"):
        return raw.get("title", "") or ""
    if source == "commons":
        return raw.get("title", "") or ""
    if source == "nara":
        return raw.get("title", "") or ""
    if source == "europeana":
        t = raw.get("title")
        return (t[0] if isinstance(t, list) and t else t) or ""
    if source == "dpla":
        t = (raw.get("sourceResource") or {}).get("title")
        return (t[0] if isinstance(t, list) and t else t) or ""
    if source == "google_patents":
        return (raw.get("title") or "").strip()
    if source in ("pexels", "pixabay"):
        return raw.get("alt") or raw.get("tags") or ""
    return ""


def _rank_fallback_candidates(hits: list[dict], query: str, subject: str | None) -> list[dict]:
    """Best-effort pre-fetch ranking of raw search hits (title overlap +
    source tier + the coarse `_looks_high_confidence` read as a confidence
    stand-in) -- full licensing.validate_license()-grade judgment only
    happens once a specific item goes through `fetch`, so this always runs
    non-strict (nothing is dropped here, only ordered) via ranking.py."""
    rankable = []
    for h in hits:
        conf = "high" if _looks_high_confidence(h) else "low"
        rankable.append({
            "title": _hit_title(h), "subject": subject or "", "notes": "",
            "license": "pending-fetch" if conf == "high" else None,
            "commercial_use": True if conf == "high" else None,
            "confidence": conf, "source": h["source"], "_hit": h,
        })
    ordered = ranking.rank_candidates(rankable, {"query": query, "subject": subject}, strict=False)
    return [r["_hit"] for r in ordered]


def _looks_high_confidence(hit: dict) -> bool:
    source, raw = hit["source"], hit["raw"]
    if source == "ia":
        return bool(raw.get("licenseurl"))
    if source == "commons":
        lic = (raw.get("license_short") or "").lower()
        return bool(lic) and not any(p in lic for p in ("-nc", " nc", "-nd", " nd", "noncommercial"))
    if source == "europeana":
        rights = raw.get("rights") or []
        rights0 = (rights[0] if rights else "").lower()
        return "publicdomain" in rights0 or "/by/" in rights0
    if source == "dpla":
        rights = (raw.get("sourceResource") or {}).get("rights", "")
        return isinstance(rights, str) and "public domain" in rights.lower()
    if source == "google_patents":
        return bool(raw.get("grant_date")) and (raw.get("publication_number") or "").startswith("US")
    if source in ("pexels", "pixabay"):
        return True  # platform-wide explicit license -- see pexels.py/pixabay.py judge_rights().
    return False  # loc/nara: raw search hit alone never carries enough to call high-confidence;
                   # needs the per-item judge_rights() fetch `fetch` does.


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)

    s = sp.add_parser("search")
    s.add_argument("source", choices=["ia", "commons", "loc", "google_patents", "nara", "europeana",
                                       "dpla", "pexels", "pixabay", "curated_lead"])
    s.add_argument("query")
    s.add_argument("-n", "--rows", type=int, default=15)
    s.add_argument("--type", default="any", choices=["any", "video", "image", "document"])

    f = sp.add_parser("fetch")
    f.add_argument("src", help="ia:<identifier>[/<file>] | commons:\"File:...\" | loc:<resource-or-item-id> | "
                                "google_patents:<publication_number> | nara:<naId> | europeana:<id> | "
                                "dpla:<id> | pexels:photo:<id>|video:<id> | pixabay:image:<id>|video:<id> | "
                                "web:<direct-media-url> (a specific URL already found and read by the "
                                "orchestrating agent -- see engine/research/web.py)")
    f.add_argument("--project", required=True, help="project folder (cache/ and research/ live under it)")
    f.add_argument("--name", required=True)
    f.add_argument("--type", required=True, choices=["video", "photo", "document", "audio", "other"])
    f.add_argument("--subject", default=None, help="exact subject as stated by the source (class/manufacturer/date/location)")
    f.add_argument("--claimed-model", default=None,
                   help="locomotive model/class this asset is being used to illustrate (e.g. 'EMD FT'); "
                        "checked against the source's own caption/notes text via verify.py and recorded "
                        "in notes as verified/unverifiable -- never excludes the asset either way")
    f.add_argument("--claimed-period", default=None,
                   help="historical period this asset is being used to illustrate (e.g. '1943' or '1930s'); "
                        "checked against the source's own date field/caption/notes via verify.py and "
                        "recorded in notes as verified/unverifiable -- never excludes the asset either way")
    f.add_argument("--max-mb", type=float, default=800)
    f.add_argument("--note", default=None)
    f.add_argument("--license", default=None, help="only used if the source's own metadata gave none")
    f.add_argument("--commercial-use", type=lambda s: s.lower() in ("1", "true", "yes"), default=None)
    f.add_argument("--attribution", default=None)
    f.add_argument("--license-url", default=None, help="only used if the source's own metadata gave none")
    f.add_argument("--source-page", default=None,
                   help="required for web: (no adapter metadata exists); for other sources, only "
                        "used if the adapter's own response gave none")
    f.add_argument("--title", default=None,
                   help="required for web: (no adapter metadata exists); for other sources, only "
                        "used if the adapter's own response gave none")
    f.add_argument("--date", default=None,
                   help="as stated by the source, not normalized; required for web: if a date claim "
                        "will be checked via --claimed-period (otherwise there's nothing to check "
                        "the claim against besides caption/notes text)")
    f.add_argument("--not-archival", action="store_true",
                   help="mark a web: asset as NOT genuine archival/period material (e.g. a modern "
                        "stock-like photo found on the open web) -- default is archival=True for "
                        "web:, since many web sources (museum sites, digitized newspapers, "
                        "manufacturer archives) ARE genuinely archival, unlike Pexels/Pixabay")
    f.add_argument("--search-provider", default=None,
                   help="e.g. 'internet_archive', 'web:agent-websearch' -- recorded for traceability")
    f.add_argument("--search-query", default=None, help="the actual query that surfaced this candidate")
    f.add_argument("--video-start", type=float, default=None, dest="video_start",
                   help="in-point actually used, in seconds, if only part of a longer source is relevant")
    f.add_argument("--video-end", type=float, default=None, dest="video_end", help="out-point, in seconds")
    f.add_argument("--reconstruction-status", default="authentic",
                   choices=["authentic", "illustrative_substitute", "schematic", "ai_reconstruction"],
                   help="'authentic' (default) only if this genuinely is real material actually "
                        "showing its claimed subject -- see manifest.py's AssetRecord docstring")
    f.add_argument("--reason", default=None, help="one line: why THIS asset over other candidates")
    f.add_argument("--visual-verification-result", default=None,
                   choices=["verified", "uncertain", "rejected"], dest="vv_result",
                   help="set only after someone (this project has no vision-API credential, so in "
                        "practice: the orchestrating agent itself) actually looked at the image/frame "
                        "and judged whether it shows the claimed subject -- never set from filename/"
                        "title/caption alone")
    f.add_argument("--visual-verification-reasoning", default=None, dest="vv_reasoning",
                   help="required together with --visual-verification-result: what was actually seen")

    r = sp.add_parser("report")
    r.add_argument("--project", required=True)
    r.add_argument("--title", default=None)

    fc = sp.add_parser("fallback-chain", help="try sources in priority order (archival -> stock -> "
                        "curated_lead) and stop once enough high-confidence candidates are found")
    fc.add_argument("query")
    fc.add_argument("--subject", default=None, help="exact subject, used for relevance ranking / curated_lead notes")
    fc.add_argument("--type", default="any", choices=["any", "video", "image", "document"])
    fc.add_argument("-n", "--rows", type=int, default=15, help="rows requested per source")
    fc.add_argument("--min-results", type=int, default=1, dest="min_results",
                     help="stop once this many apparently-high-confidence candidates are found")

    ef = sp.add_parser("extract-frame", help="pull one real frame out of an already-fetched video "
                        "asset for the orchestrating agent to actually look at before recording a "
                        "visual-verification result (a photo asset needs no extraction)")
    ef.add_argument("--project", required=True)
    ef.add_argument("--asset-id", required=True, dest="asset_id",
                     help="an asset_id already present in this project's SOURCES.jsonl, e.g. 'ia:CEP515'")
    ef.add_argument("--time", type=float, default=1.0, help="timestamp in seconds to extract (default 1.0)")
    ef.add_argument("--out", required=True, help="output image path, e.g. a .jpg under a scratch dir")

    sv = sp.add_parser("set-visual-verification", help="record (or update) the visual_verification "
                        "field of an already-fetched SOURCES.jsonl record in place, after the "
                        "orchestrating agent has actually looked at the asset's image/frame content")
    sv.add_argument("--project", required=True)
    sv.add_argument("--asset-id", required=True, dest="asset_id")
    sv.add_argument("--result", required=True, choices=["verified", "uncertain", "rejected"])
    sv.add_argument("--reasoning", required=True, help="what was actually seen in the image/frame")

    sf = sp.add_parser("sample-frames", help="video content analysis: pull several frames spread "
                        "across a long cached video asset in one call, to actually find where the "
                        "relevant footage is rather than guessing or always using the start of the file")
    sf.add_argument("--project", required=True)
    sf.add_argument("--asset-id", required=True, dest="asset_id")
    sf.add_argument("--out-dir", required=True, dest="out_dir")
    sf.add_argument("--count", type=int, default=6,
                     help="number of evenly-spaced frames to extract across the video's own "
                          "duration_seconds (default 6; ignored if --times is given)")
    sf.add_argument("--times", default=None,
                     help="comma-separated explicit timestamps in seconds instead of evenly-spaced "
                          "sampling, e.g. '10,25.5,60' -- use this for a second, narrower pass once "
                          "the first evenly-spaced pass has narrowed down roughly where to look")

    sg = sp.add_parser("set-video-segment", help="record the chosen in/out point "
                        "(video_start_seconds/video_end_seconds) for an already-fetched video "
                        "asset, once the orchestrating agent has identified which segment of a "
                        "long source file is actually relevant")
    sg.add_argument("--project", required=True)
    sg.add_argument("--asset-id", required=True, dest="asset_id")
    sg.add_argument("--start", type=float, required=True, help="in-point, in seconds")
    sg.add_argument("--end", type=float, default=None,
                     help="out-point, in seconds; omit to use a duration computed from the scene's "
                          "own narration timing at render time instead of a fixed out-point")
    sg.add_argument("--reason", default=None, help="one line: why this segment, over the rest of the file")

    a = ap.parse_args()
    if a.cmd == "fallback-chain":
        result = cmd_fallback_chain(a)
        print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
        return
    {
        "search": cmd_search, "fetch": cmd_fetch, "report": cmd_report,
        "extract-frame": cmd_extract_frame, "set-visual-verification": cmd_set_visual_verification,
        "sample-frames": cmd_sample_frames, "set-video-segment": cmd_set_video_segment,
    }[a.cmd](a)


if __name__ == "__main__":
    main()
