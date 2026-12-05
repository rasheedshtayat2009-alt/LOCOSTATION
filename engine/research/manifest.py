"""Shared AssetRecord structure and SOURCES.jsonl / asset_manifest.json I/O.

Mirrors the spirit of lemo-opuscar's `footage.py` SOURCES.jsonl convention
(one line per asset, license/author/page recorded alongside the file) but
as a clean importable module rather than a copy-pasted script: any source
adapter (`ia.py`, `commons.py`, `loc.py`, or a future one) produces an
`AssetRecord` and hands it to `append_record`.

Rights policy (see STYLE.md "Material: where it comes from" in the
vendor reference library, adapted, not copied): an asset only enters the
*verified* manifest (`build_manifest` / `asset_manifest.json`) if the
source's own metadata states a clear public-domain or open license. If
`license` is None/"unknown", the record stays in SOURCES.jsonl (so the
search is auditable) but is excluded from the verified manifest and must
not be used in a render.

Reconstruction-status / visual-verification policy (added for the strict-identification
improvement round): `reconstruction_status` defaults to "authentic" and must only stay that
value when the asset genuinely is real archival/period material actually showing its claimed
subject -- an asset accepted as an "illustrative substitute" (a verified-related but not
exact-match asset) or a code-drawn/AI-generated stand-in must carry the matching non-"authentic"
value, so no downstream consumer (a render, a QC check, a human reviewing CREDITS.md) can
mistake one for the other. `visual_verification` records whether anyone actually looked at the
image/frame content and confirmed it shows what it claims, as opposed to the identification
resting on filename/title/caption text alone (this project has no vision-model API credential,
so in practice "anyone" means the orchestrating agent itself, reading the actual image/frame via
its own multimodal capability) -- `"result": "not_performed"` is the honest default and must
never be silently upgraded to "verified" without someone actually having looked.
"""
from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal

AssetType = Literal["video", "photo", "document", "audio", "other"]
Confidence = Literal["high", "medium", "low"]


@dataclass
class AssetRecord:
    asset_id: str                       # stable id, e.g. "ia:CEP515" / "commons:File:Foo.jpg" / "loc:fsac.1a34711"
    type: AssetType
    source: str                         # "internet_archive" | "wikimedia_commons" | "loc"
    source_page: str                    # human-browsable page the record/caption comes from
    download_url: str | None = None     # direct file URL actually fetched (None if not downloaded)
    title: str | None = None
    author: str | None = None           # creator / rights holder / credit line
    date: str | None = None             # as stated by the source, not normalized
    license: str | None = None          # None/"unknown" unless the source's own metadata states one
    license_url: str | None = None
    commercial_use: bool | None = None  # True/False/None=unknown -- never guessed
    attribution_required: bool | None = None
    attribution_text: str | None = None
    resolution: str | None = None       # "WxH" for images/video
    duration_seconds: float | None = None
    subject: str | None = None          # exact subject as stated by the source (class, wheel arrangement, loc.)
    confidence: Confidence = "low"
    is_archival: bool = True         # False for stock-footage fallback sources (Pexels/Pixabay) --
                                      # downstream code must never confuse these with verified
                                      # period material even if licensing checks out fine.
    notes: str = ""
    local_cache_path: str | None = None
    fetched_at: str = field(default_factory=lambda: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))

    # --- Traceability/verification fields (added for general-internet research + strict
    # identification support). All optional/default-None so every existing committed
    # asset_manifest.json / SOURCES.jsonl (which predate these fields) still loads unchanged --
    # see load_records()/build_manifest()'s "only known dataclass fields" filtering.
    search_provider: str | None = None   # e.g. "internet_archive", "loc", or for general web
                                          # research: "web:agent-websearch" / "web:agent-webfetch"
                                          # (this orchestrating agent's own search/fetch tools --
                                          # see engine/research/web.py's module docstring for why
                                          # there is no Bing/Google/SerpAPI credential here)
    search_query: str | None = None      # the actual query string that surfaced this candidate
    video_start_seconds: float | None = None  # for a video asset: the in-point actually used,
    video_end_seconds: float | None = None    # if only part of a longer source file is relevant
    reconstruction_status: str = "authentic"  # "authentic" | "illustrative_substitute" |
                                               # "schematic" | "ai_reconstruction" -- never
                                               # "authentic" unless the asset genuinely is what it
                                               # claims to show; see docstring below for the policy
    reason_for_selection: str | None = None   # one line: why THIS asset over other candidates
    visual_verification: dict | None = None   # {"performed": bool, "method": str,
                                               #  "result": "verified"|"uncertain"|"rejected"|
                                               #            "not_performed",
                                               #  "reasoning": str} -- see docstring below
    entity_verification: dict | None = None   # {"<claim_type>": {"verified": bool,
                                               #  "confidence": str, "reasoning": str}, ...} --
                                               # one entry per structured claim actually checked
                                               # (model/period/etc, via engine/research/verify.py)

    def is_verified(self) -> bool:
        """True only if licensing is actually established, not assumed."""
        return bool(self.license) and self.license.lower() != "unknown" and self.commercial_use is not None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def load_records(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if line:
            out.append(json.loads(line))
    return out


def append_record(path: Path, record: AssetRecord) -> None:
    """Append/replace by asset_id (idempotent re-runs), like footage.py's save()."""
    existing = [r for r in load_records(path) if r.get("asset_id") != record.asset_id]
    existing.append(record.to_dict())
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in existing))


def build_manifest(sources_path: Path, manifest_path: Path, extra_filter=None) -> list[dict]:
    """Filter SOURCES.jsonl down to the verified set and write asset_manifest.json.

    An asset is excluded (never guessed into inclusion) if its license is
    unknown, or commercial_use couldn't be determined from the source's own
    metadata.

    `extra_filter`, if given, is called as `extra_filter(record_dict) ->
    bool` on every already-`is_verified()` record, for a caller (cli.py,
    via licensing.validate_license) to apply a stricter check -- e.g.
    requiring attribution text to actually be present -- without this
    module needing to import licensing.py itself (manifest.py stays the
    low-level storage layer; licensing.py is the policy layer on top).
    """
    records = load_records(sources_path)
    verified = [r for r in records if AssetRecord(**{k: v for k, v in r.items() if k in AssetRecord.__dataclass_fields__}).is_verified()]
    if extra_filter is not None:
        verified = [r for r in verified if extra_filter(r)]
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(verified, indent=2, ensure_ascii=False) + "\n")
    return verified


def write_credits_md(sources_path: Path, out_path: Path, title: str = "Credits", extra_filter=None) -> None:
    records = [r for r in load_records(sources_path)
               if AssetRecord(**{k: v for k, v in r.items() if k in AssetRecord.__dataclass_fields__}).is_verified()]
    if extra_filter is not None:
        records = [r for r in records if extra_filter(r)]
    lines = [f"# {title}", "", "Every asset actually used, with its source, license and required attribution.",
             "Generated from SOURCES.jsonl -- do not hand-edit; re-run the report command instead.", ""]
    for r in records:
        lines.append(f"## {r.get('title') or r['asset_id']}")
        lines.append("")
        lines.append(f"- **Asset id:** `{r['asset_id']}`")
        lines.append(f"- **Type:** {r.get('type')}")
        lines.append(f"- **Source:** {r.get('source')} -- {r.get('source_page')}")
        if r.get("author"):
            lines.append(f"- **Author / credit:** {r['author']}")
        if r.get("date"):
            lines.append(f"- **Date:** {r['date']}")
        lines.append(f"- **License:** {r.get('license')}" + (f" ({r['license_url']})" if r.get("license_url") else ""))
        lines.append(f"- **Commercial use:** {r.get('commercial_use')}")
        if r.get("attribution_required"):
            lines.append(f"- **Attribution required:** {r.get('attribution_text') or 'yes -- see author/credit above'}")
        if r.get("subject"):
            lines.append(f"- **Subject (as stated by source):** {r['subject']}")
        if r.get("resolution") or r.get("duration_seconds"):
            spec = r.get("resolution") or ""
            if r.get("duration_seconds"):
                spec += f" {r['duration_seconds']:.1f}s" if spec else f"{r['duration_seconds']:.1f}s"
            lines.append(f"- **Spec:** {spec}")
        if r.get("local_cache_path"):
            lines.append(f"- **Local cache:** `{r['local_cache_path']}`")
        if r.get("notes"):
            lines.append(f"- **Notes:** {r['notes']}")
        lines.append("")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n")
