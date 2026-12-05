#!/usr/bin/env python3
"""railway_entities.py -- structured railway-entity extraction and strict
identification tiers, on top of entity_extractor.py's flat string list and
engine/research/verify.py's word-boundary text matching.

WHY THIS MODULE EXISTS

entity_extractor.py's extract_entities() returns an unstructured bag of
candidate strings ("EMD", "Santa Fe", "FT") with no notion of what KIND of
thing each one is, and asset_matcher.py's score_asset() only measures raw
token overlap -- it has no concept of "this sentence names a *specific*
locomotive class, and the candidate asset must actually show that specific
class, not just something diesel-shaped." That gap is exactly what allowed
the failure modes the user's own directive named explicitly:
  - "EMD SD40-2 must not be silently replaced with an unrelated diesel"
  - "UP Big Boy must not become generic steam"
  - "EMD 567 engine must not become unrelated modern diesel"
  - "a 1940 scene must not silently use modern footage as if archival"
  - "an air-brake explanation must not use unrelated wheel footage only"
None of these are caught by bag-of-words overlap alone (a "Big Boy" sentence
and a generic steam photo both contain the word "steam"/"locomotive" and
would happily score a token-overlap match).

This module adds two things on top of the existing pieces:
  1. extract_structured_entities(): the same hand-curated-registry approach
     as entity_extractor.py (NOT NLP, NOT a trained model -- same honesty
     note applies), but every hit is tagged with a CATEGORY (manufacturer /
     railroad / locomotive_class / wheel_arrangement / component / era) so
     a caller can tell "this sentence names a specific locomotive class"
     apart from "this sentence just says 'diesel' in general."
  2. classify_identification(): reuses engine/research/verify.py's existing
     word-boundary claim-matching (no new fuzzy logic) to assign one of
     four tiers for a given (claimed entity, candidate asset) pair:
       - "exact"        verify.py reports confidence="high" (claim appears
                         verbatim in the asset's own subject/title/notes)
       - "verified"      verify.py reports confidence="medium" (a known,
                         explicitly-listed variant/abbreviation matched)
       - "illustrative"  the asset's OWN manifest record already declares
                         reconstruction_status="illustrative_substitute" --
                         i.e. someone deliberately chose it as a disclosed
                         stand-in, with a reason_for_selection on record.
                         This tier is NEVER inferred from a text mismatch;
                         it only reflects a choice the asset record itself
                         already discloses.
       - "uncertain"     everything else -- the honest default. An asset
                         with no stated model/class (e.g. this project's
                         own ia:passenger_train record, whose subject
                         literally says "model/railroad not named in the
                         film") is "uncertain" for an EMD FT claim, not
                         silently exact and not silently illustrative.

is_acceptable_for_strict_entity() is the policy function callers actually
use: an asset may stand in for a STRICT-category claim (locomotive_class,
manufacturer, or component -- the categories the user's examples are all
drawn from) only at tier "exact"/"verified", or at tier "illustrative" with
a non-empty reason_for_selection already on record. A bare "uncertain"
match on one of these categories is rejected -- the caller (asset_matcher.py
/ composer.py) must fall back to a non-asset scene type rather than show
unrelated footage under a specific claim, exactly mirroring this project's
existing "never force a weak/irrelevant match" rule in asset_matcher.py.
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path

_RESEARCH_DIR = Path(__file__).resolve().parent.parent / "research"
if str(_RESEARCH_DIR) not in sys.path:
    sys.path.insert(0, str(_RESEARCH_DIR))

from verify import verify_locomotive_claim  # noqa: E402

# ---------------------------------------------------------------------------
# Category registry. Reuses the same real historical vocabulary as
# entity_extractor.py's KNOWN_FRAGMENTS and verify.py's _KNOWN_VARIANTS /
# WHEEL_ARRANGEMENT_NAMES rather than inventing a second list that could
# drift out of sync -- this module's job is to CATEGORIZE and TIER, not to
# re-decide what counts as a known fragment.
# ---------------------------------------------------------------------------

MANUFACTURERS = {
    "EMD", "Electro-Motive", "Electro-Motive Division", "GM", "General Motors",
    "Baldwin", "Baldwin Locomotive Works", "ALCO", "American Locomotive Company",
    "Lima", "Lima Locomotive Works", "GE", "General Electric", "Fairbanks-Morse",
}

RAILROADS = {
    "Santa Fe", "ATSF", "C&NW", "Chicago and North Western", "Chicago & North Western",
    "Union Pacific", "UP", "Southern Pacific", "SP", "Burlington", "CB&Q",
    "New York Central", "NYC", "Pennsylvania Railroad", "PRR", "Norfolk and Western", "N&W",
    "Great Northern", "GN", "Milwaukee Road", "Erie Railroad", "B&O", "Baltimore and Ohio",
}

# Specific locomotive model/class designations -- the category the user's
# directive names most explicitly (SD40-2, Big Boy, FT, 567). Deliberately
# a hand-curated list, not a regex over "anything alphanumeric-hyphenated",
# so a random hyphenated word in a script never gets misread as a model
# designator (same "exact listed terms only" discipline as verify.py's
# _KNOWN_VARIANTS).
LOCOMOTIVE_CLASSES = {
    "FT", "F3", "F7", "F9", "E unit", "E7", "E8", "GP7", "GP9", "GP38", "GP38-2",
    "GP40", "SD40", "SD40-2", "SD45", "PA-1", "PA1", "Big Boy", "Challenger",
    "Northern", "Mikado", "Pacific", "Hudson", "DS-4-4-1000",
}

# Wheel arrangements proper (Whyte notation + common names) -- kept separate
# from LOCOMOTIVE_CLASSES because a wheel arrangement describes a *type* of
# steam locomotive shared by many different classes/railroads, not one
# specific named class the way "Big Boy" or "SD40-2" is.
WHEEL_ARRANGEMENTS = {
    "4-4-0", "4-4-2", "4-6-0", "4-6-2", "4-6-4", "2-6-2", "2-8-0", "2-8-2",
    "2-8-4", "2-10-2", "2-10-4", "4-8-2", "4-8-4", "4-8-8-4",
}

# Major mechanical components -- the category covering the directive's
# "air-brake" / "567 engine" examples. "567 engine"/"645 engine" are EMD's
# own prime-mover model families, named directly in the user's own example,
# so they're listed as component+model compounds rather than bare numbers
# (a bare "567" or "645" alone is far too easy to false-positive on a page
# number, a year fragment, or an address -- exactly the class of bug
# verify.py's own _KNOWN_VARIANTS comment already warns about for "ft").
COMPONENTS = {
    "air brake", "air-brake", "567 engine", "645 engine", "dynamic brake",
    "dynamic braking", "traction motor", "generator", "throttle", "firebox",
    "boiler", "piston", "cylinder", "tender", "cab unit", "trucks",
}

CATEGORY_REGISTRY = {
    "manufacturer": MANUFACTURERS,
    "railroad": RAILROADS,
    "locomotive_class": LOCOMOTIVE_CLASSES,
    "wheel_arrangement": WHEEL_ARRANGEMENTS,
    "component": COMPONENTS,
}

# Categories a caller should treat strictly (per the user's directive's own
# examples, all drawn from manufacturer/class/component claims, never from
# a generic wheel-arrangement mention alone -- "4-8-4" by itself is weaker
# context than a railroad naming its own equipment by class).
STRICT_CATEGORIES = {"manufacturer", "locomotive_class", "component"}


@dataclass
class StructuredEntity:
    text: str            # exact fragment as matched, e.g. "SD40-2"
    category: str        # one of CATEGORY_REGISTRY's keys
    canonical: str        # lowercased form, for dict-keying/dedup


def _span_matches(phrase: str, text: str) -> list[tuple[int, int]]:
    """Same word-boundary/case-insensitive discipline as verify.py's
    _word_boundary_search, but returns character spans instead of a bare
    bool, so overlapping candidates across categories can be resolved by
    position rather than just by per-category length."""
    escaped = re.escape(phrase).replace(r"\ ", r"\s+")
    pattern = r"(?<![A-Za-z0-9])" + escaped + r"(?![A-Za-z0-9])"
    return [m.span() for m in re.finditer(pattern, text, re.IGNORECASE)]


def extract_structured_entities(text: str) -> list[StructuredEntity]:
    """Word-boundary scan of `text` against every category's known-fragment
    set. Longer matches win over shorter ones that overlap the same text
    span, ACROSS categories too -- e.g. "Union Pacific" (railroad) must
    claim the text it covers so the embedded word "Pacific" doesn't also
    get separately reported as a locomotive_class (the 4-6-2 wheel-
    arrangement nickname); found via testing this exact real sentence
    shape. Same honesty note as entity_extractor.py: a hand-curated list,
    not NLP -- will miss anything not in the lists above."""
    candidates = []  # (start, end, category, frag)
    for category, fragments in CATEGORY_REGISTRY.items():
        for frag in fragments:
            for start, end in _span_matches(frag, text):
                candidates.append((start, end, category, frag))

    # Longest span first (ties broken by earliest start), greedily accept
    # non-overlapping spans -- standard interval-scheduling-by-length.
    candidates.sort(key=lambda c: (-(c[1] - c[0]), c[0]))
    accepted_spans: list[tuple[int, int]] = []
    found: list[StructuredEntity] = []
    for start, end, category, frag in candidates:
        if any(start < a_end and end > a_start for a_start, a_end in accepted_spans):
            continue
        accepted_spans.append((start, end))
        found.append(StructuredEntity(text=frag, category=category, canonical=frag.lower()))
    return found


def classify_identification(claimed_entity: str, asset: dict) -> dict:
    """Returns {"tier": "exact"|"verified"|"illustrative"|"uncertain",
    "confidence": ..., "reasoning": str}.

    Reuses verify.verify_locomotive_claim() for the actual text match --
    that function's name says "locomotive" but its logic (word-boundary
    match against caption/notes, explicit variant list, never fuzzy) is
    generic to any claimed string, which is exactly what's needed here for
    manufacturer/railroad/component claims too, not just locomotive models.
    """
    if asset.get("reconstruction_status") == "illustrative_substitute":
        reason = asset.get("reason_for_selection")
        return {
            "tier": "illustrative", "confidence": "n/a", "has_reason": bool(reason),
            "reasoning": f"Asset record declares reconstruction_status='illustrative_substitute' "
                         f"(a deliberate, disclosed stand-in, not a text-match result). "
                         f"Recorded reason: {reason!r}" if reason else
                         "Asset record declares reconstruction_status='illustrative_substitute' but has "
                         "NO reason_for_selection on record -- an undisclosed substitution, not an "
                         "honestly-disclosed one.",
        }

    # Deliberately NOT asset.get("subject"): that field is this project's own researcher-written
    # description and can legitimately contain editorial context notes (e.g. the real committed
    # steam-to-diesel-demo record for loc:fsac.1a34807 explains in its `subject` text that C&NW's
    # "H class" was "a 4-8-4 'Northern' type... general railfan knowledge, not stated in this
    # particular caption") -- feeding that text back into verify_locomotive_claim would silently
    # launder exactly the kind of inferred-not-stated context verify.py's own docstring forbids as
    # a basis for verification. Only `title` (the source's own literal caption/title text, as every
    # adapter in engine/research/*.py populates it) is used here, matching cli.py's own
    # `caption_text = info.get("title")` convention -- found via testing this exact real record.
    caption = str(asset.get("title") or "")
    notes = asset.get("notes") or ""
    check = verify_locomotive_claim(claimed_entity, caption, notes)
    if check["verified"] and check["confidence"] == "high":
        return {"tier": "exact", "confidence": "high", "reasoning": check["reasoning"]}
    if check["verified"] and check["confidence"] == "medium":
        return {"tier": "verified", "confidence": "medium", "reasoning": check["reasoning"]}
    return {"tier": "uncertain", "confidence": "unverifiable", "reasoning": check["reasoning"]}


def is_acceptable_for_strict_entity(claimed_entity: str, category: str, asset: dict) -> dict:
    """Policy gate for STRICT_CATEGORIES (manufacturer/locomotive_class/
    component): returns {"acceptable": bool, "tier": ..., "reasoning": ...}.
    A non-strict category (railroad/wheel_arrangement/era) always passes
    this gate -- see module docstring for why those are treated as weaker
    context rather than a specific-equipment claim that could be silently
    wrong in the way the user's directive calls out.
    """
    result = classify_identification(claimed_entity, asset)
    if category not in STRICT_CATEGORIES:
        result["acceptable"] = True
        return result
    if result["tier"] == "illustrative":
        result["acceptable"] = result.get("has_reason", False)
    else:
        result["acceptable"] = result["tier"] in ("exact", "verified")
    return result


if __name__ == "__main__":
    import argparse
    import json

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("text")
    args = ap.parse_args()
    out = [e.__dict__ for e in extract_structured_entities(args.text)]
    print(json.dumps(out, indent=2))
