#!/usr/bin/env python3
"""scene_selector.py -- choose a scene `type` (from the real 25-type menu in
engine/scenes/*.mjs) for one sentence, given its extracted entities/subject
tag (entity_extractor.py) and its aligned duration.

HONESTY NOTE: this is a fixed, explainable rule list, not a learned
classifier and not an attempt to cover all 25 scene types. It covers a
deliberately narrow, defensible subset:

    engineering-cutaway, route-map, historical-timeline, mechanical-cutaway,
    archival-photo, fullscreen-footage, historical-reconstruction,
    chapter-transition (inserted by composer.py, not chosen here)

Scene types NOT wired into this selector in v1, and why:
  - locomotive-comparison / animated-statistical-comparison: both need real
    per-locomotive numeric specs (horsepower, weight, tractive effort, ...)
    to be honest. The rule-based extractor here has no way to pull real
    numbers for *specific* locomotives out of prose (it only finds bare
    years and proper-noun-looking phrases) -- fabricating specs to fill
    those params would violate this project's standing "never substitute
    wrong/fabricated material" rule, so this selector deliberately avoids
    them and uses `engineering-cutaway` for a steam-vs-diesel comparison
    sentence instead, since that scene type's params are just descriptive
    labels, not numbers.
  - engineering-blueprint-animation / exploded-mechanical-assembly /
    mechanical-operating-cycle / force-energy-visualization / 3d-terrain-
    visualization / railway-network-schematic / infrastructure-explanation
    / document-text-highlighting / locomotive-introduction / locomotive-
    spec-card / document-reveal / photograph-parallax / cinematic-opening-
    montage / cinematic-closing-sequence / archival-film-presentation:
    each needs either real structured data this heuristic can't derive
    from prose alone (outline geometry, callout coordinates, patent focus
    regions, exploded-part layouts, specific per-unit specs) or belongs to
    a whole-film framing role (open/close montage, credits) rather than a
    per-sentence choice. Wiring these in is future work, not claimed done
    here.

Every rule below is commented with its reasoning. The final fallback
(`historical-reconstruction` with no image) is guaranteed always valid --
this selector never returns a type it hasn't validated has a safe,
always-satisfiable param set, so composer.py never "falls through" to an
invalid scene.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# A small, explicitly-incomplete gazetteer of named places this project's
# own demo content already uses (see projects/steam-to-diesel-demo's
# scene_plan.json route-map scene). This is NOT a geocoding service -- it
# is a hardcoded lookup table, so a script naming any place outside this
# list will never trigger the route-map rule, by design (better to skip
# route-map than invent coordinates).
GAZETTEER = {
    "kansas city": {"label": "Kansas City", "lat": 39.07, "lon": -94.64},
    "clinton": {"label": "Clinton, Iowa", "lat": 41.84, "lon": -90.19},
    "chicago": {"label": "Chicago", "lat": 41.88, "lon": -87.63},
    "omaha": {"label": "Omaha", "lat": 41.26, "lon": -95.93},
    "denver": {"label": "Denver", "lat": 39.74, "lon": -104.99},
    "st. louis": {"label": "St. Louis", "lat": 38.63, "lon": -90.20},
    "los angeles": {"label": "Los Angeles", "lat": 34.05, "lon": -118.24},
    "san francisco": {"label": "San Francisco", "lat": 37.77, "lon": -122.42},
    "new york": {"label": "New York", "lat": 40.71, "lon": -74.01},
}

_STEAM_RE = re.compile(r"\bsteam\b", re.IGNORECASE)
_DIESEL_RE = re.compile(r"\bdiesel\b", re.IGNORECASE)


@dataclass
class SceneChoice:
    scene_type: str
    reason: str
    gazetteer_hits: list | None = None  # populated only for route-map choices


def find_gazetteer_hits(text: str) -> list[dict]:
    lower = text.lower()
    hits = []
    for key, place in GAZETTEER.items():
        if re.search(r"(?<!\w)" + re.escape(key) + r"(?!\w)", lower):
            hits.append(place)
    return hits


def select_scene_type(
    extracted,
    duration: float,
    matched_asset_type: "str | None" = None,
) -> SceneChoice:
    """`extracted` is an entity_extractor.ExtractedSentence.
    `matched_asset_type` is None, "photo", or "video" (from asset_matcher.py).

    Rules are checked in this fixed priority order:
    """
    text = extracted.text

    # Rule 1 -- explicit steam-vs-diesel comparison framing.
    # Reasoning: when a sentence's whole point is comparing the two
    # propulsion types, the mechanism-comparison schematic is more
    # illustrative of *that specific point* than any single archival photo
    # could be, and (per the module docstring) avoids fabricating numeric
    # specs that a true side-by-side comparison scene would need. This
    # check wins even over an asset match.
    if _STEAM_RE.search(text) and _DIESEL_RE.search(text):
        return SceneChoice(
            "engineering-cutaway",
            "sentence names both steam and diesel explicitly -- mechanism "
            "comparison schematic chosen over a single photo or fabricated "
            "numeric comparison",
        )

    # Rule 2 -- a recognized place name (gazetteer hit).
    # Reasoning: geographic/location sentences are best served by showing
    # the real place, when we actually have real coordinates for it (never
    # invented). Only fires for places in the small hardcoded GAZETTEER.
    hits = find_gazetteer_hits(text)
    if hits:
        return SceneChoice(
            "route-map",
            f"sentence names a recognized place ({', '.join(h['label'] for h in hits)}) "
            "with known real coordinates",
            gazetteer_hits=hits,
        )

    # Rule 3 -- explicit year/decade, chronology-tagged, no strong asset.
    # Reasoning: a bare date reference with no other strong signal and no
    # real photo/video to show is better served by a timeline marker (an
    # honest, code-drawn chronological placement) than an irrelevant photo.
    if extracted.years and extracted.subject_tag == "chronology/history" and not matched_asset_type:
        return SceneChoice(
            "historical-timeline",
            f"sentence carries explicit year(s) {extracted.years} and is tagged "
            "chronology/history with no matched asset -- timeline marker over "
            "a forced/irrelevant photo",
        )

    # Rule 4 -- engineering/mechanical subject, no asset match.
    # Reasoning: per the spec's own example. mechanical-cutaway's default
    # geometry (wheel/crank/rod) needs no sentence-specific data, so it is
    # always safely renderable, unlike engineering-blueprint-animation
    # (needs real outline-point geometry we don't have) or exploded-
    # mechanical-assembly (needs real part layouts) -- see module docstring.
    if extracted.subject_tag == "engineering/mechanical" and not matched_asset_type:
        return SceneChoice(
            "mechanical-cutaway",
            "sentence tagged engineering/mechanical with no matched asset -- "
            "generic mechanism cutaway (always-valid default geometry) chosen "
            "over blueprint/exploded-assembly types that would need fabricated "
            "geometry data",
        )

    # Rule 5 -- a real matching asset was found (the spec's documented
    # default/fallback case for a plain narrative sentence).
    if matched_asset_type == "photo":
        return SceneChoice(
            "archival-photo",
            "matched a real photo asset via asset_matcher.py -- default "
            "treatment for a plain narrative sentence with a real image",
        )
    if matched_asset_type == "video":
        return SceneChoice(
            "fullscreen-footage",
            "matched a real video asset via asset_matcher.py -- default "
            "treatment for a plain narrative sentence with real footage",
        )

    # Rule 6 (final fallback) -- no asset, no stronger signal of any kind.
    # Reasoning: never force a wrong/irrelevant photo onto the sentence.
    # historical-reconstruction with no imagePath is always renderable (its
    # only required param is duration) and the scene type itself carries an
    # on-screen "ILLUSTRATIVE HISTORICAL RECONSTRUCTION" disclaimer, which is
    # the most honest code-drawn treatment available for an unmatched
    # narrative sentence, regardless of its subject tag.
    return SceneChoice(
        "historical-reconstruction",
        "no real asset matched and no other rule applied -- honest "
        "code-drawn fallback (never substitutes a wrong/irrelevant asset)",
    )
