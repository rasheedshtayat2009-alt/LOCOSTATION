"""validate_license(): the single place the rest of the pipeline checks
before accepting any AssetRecord for actual use.

This does not re-derive a license (that's each adapter's own
`judge_rights()`) -- it checks that an *already-produced* AssetRecord
carries everything a final human/legal sign-off would need, and reports
exactly what's missing rather than silently passing something incomplete.
`cli.py`'s `fetch`/`report` commands call this and exclude (with a logged
reason) anything that fails, instead of letting an incomplete record slip
into asset_manifest.json/CREDITS.md.
"""
from __future__ import annotations

from typing import Any

from .manifest import AssetRecord


def _get(record: Any, name: str, default=None):
    if isinstance(record, dict):
        return record.get(name, default)
    return getattr(record, name, default)


def validate_license(record: AssetRecord | dict) -> dict:
    """Returns {"valid_for_commercial_documentary_use": bool,
                "missing_fields": [...], "notes": str}.

    A record is valid only if ALL of:
      - license is present and not "unknown"/empty.
      - commercial_use is explicitly True (False or None both fail --
        None because it means licensing was never actually established,
        not because it's being treated as False).
      - source_page or download_url is present (something for a human to
        go check / cite).
      - author/credit is present, OR attribution_required is explicitly
        False (i.e. the source itself says no attribution is needed, so
        "no author on file" is fine) -- otherwise a required attribution
        with nothing to attribute is itself a missing field.
    """
    missing: list[str] = []

    license_ = _get(record, "license")
    if not license_ or str(license_).strip().lower() == "unknown":
        missing.append("license")

    commercial_use = _get(record, "commercial_use")
    if commercial_use is not True:
        missing.append("commercial_use (must be explicitly True; "
                        f"got {commercial_use!r})")

    source_page = _get(record, "source_page")
    download_url = _get(record, "download_url")
    if not source_page and not download_url:
        missing.append("source_page/download_url (nothing to cite for attribution/audit)")

    attribution_required = _get(record, "attribution_required")
    author = _get(record, "author") or _get(record, "attribution_text")
    if attribution_required is not False and not author:
        missing.append("author/credit (attribution_required is not explicitly False, "
                        "and no author/attribution_text is on file)")

    valid = not missing
    if valid:
        notes = "All required licensing fields are present and explicit; safe to include in CREDITS.md / asset_manifest.json."
    else:
        asset_id = _get(record, "asset_id", "<unknown asset_id>")
        notes = f"Excluded ({asset_id}): missing/invalid -- " + "; ".join(missing)

    return {"valid_for_commercial_documentary_use": valid, "missing_fields": missing, "notes": notes}
