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
import subprocess
import sys
from pathlib import Path

from . import commons, ia, loc
from .http import SourceBlocked
from .manifest import AssetRecord, append_record, build_manifest, write_credits_md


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
        ext = Path(info["download_url"]).suffix or ".bin"
        dest = out_dir / f"{a.name}{ext}"
        dl = commons.download(rest, dest, max_mb=a.max_mb)
        asset_id = f"commons:{rest}"
    elif source == "loc":
        info, rights, call_number = _resolve_loc(rest)
        if not info.get("download_url"):
            sys.exit(f"no downloadable image file found for LOC id {rest}")
        ext = Path(info["download_url"]).suffix or ".jpg"
        dest = out_dir / f"{a.name}{ext}"
        dl = loc.download_file(info["download_url"], dest, max_mb=a.max_mb)
        asset_id = f"loc:{rest}"
    else:
        sys.exit(f"unknown source prefix {source!r} (expected ia:/commons:/loc:)")

    if not rights.get("license") and a.license:
        rights["license"] = a.license
        rights["commercial_use"] = a.commercial_use
    if a.attribution:
        info["author"] = a.attribution

    probed = _probe(dest)
    if probed.get("resolution"):
        info["resolution"] = probed["resolution"]
    if probed.get("duration_seconds"):
        info["duration_seconds"] = probed["duration_seconds"]

    record = AssetRecord(
        asset_id=asset_id, type=a.type,
        source={"ia": "internet_archive", "commons": "wikimedia_commons", "loc": "loc"}[source],
        source_page=str(info.get("source_page") or ""),
        download_url=dl.get("url"), title=info.get("title"), author=info.get("author"),
        date=str(info.get("date")) if info.get("date") else None,
        license=rights.get("license"), license_url=rights.get("license_url"),
        commercial_use=rights.get("commercial_use"), attribution_required=rights.get("attribution_required"),
        attribution_text=info.get("author") if rights.get("attribution_required") else None,
        resolution=info.get("resolution"), duration_seconds=info.get("duration_seconds"),
        subject=a.subject, confidence=rights.get("confidence", "low"),
        notes=(a.note or "") + ((" | " if a.note else "") + rights.get("notes", "") if rights.get("notes") else ""),
        local_cache_path=str(dest),
    )
    append_record(paths["sources"], record)
    print(f"fetched -> {dest} ({dl.get('size', 0) / 1e6:.2f} MB)")
    if not record.is_verified():
        print(f"WARNING: license unknown/unverified for {asset_id} -- excluded from asset_manifest.json "
              f"until a real license is confirmed. notes: {rights.get('notes')}", file=sys.stderr)


# ---------- report ----------

def cmd_report(a: argparse.Namespace) -> None:
    paths = _project_paths(a.project)
    verified = build_manifest(paths["sources"], paths["manifest"])
    write_credits_md(paths["sources"], paths["credits"], title=a.title or "Credits")
    all_records = len(verified)
    print(f"wrote {paths['manifest']} ({all_records} verified assets)")
    print(f"wrote {paths['credits']}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)

    s = sp.add_parser("search")
    s.add_argument("source", choices=["ia", "commons", "loc"])
    s.add_argument("query")
    s.add_argument("-n", "--rows", type=int, default=15)
    s.add_argument("--type", default="any", choices=["any", "video", "image", "document"])

    f = sp.add_parser("fetch")
    f.add_argument("src", help="ia:<identifier>[/<file>] | commons:\"File:...\" | loc:<resource-or-item-id>")
    f.add_argument("--project", required=True, help="project folder (cache/ and research/ live under it)")
    f.add_argument("--name", required=True)
    f.add_argument("--type", required=True, choices=["video", "photo", "document", "audio", "other"])
    f.add_argument("--subject", default=None, help="exact subject as stated by the source (class/manufacturer/date/location)")
    f.add_argument("--max-mb", type=float, default=800)
    f.add_argument("--note", default=None)
    f.add_argument("--license", default=None, help="only used if the source's own metadata gave none")
    f.add_argument("--commercial-use", type=lambda s: s.lower() in ("1", "true", "yes"), default=None)
    f.add_argument("--attribution", default=None)

    r = sp.add_parser("report")
    r.add_argument("--project", required=True)
    r.add_argument("--title", default=None)

    a = ap.parse_args()
    {"search": cmd_search, "fetch": cmd_fetch, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    main()
