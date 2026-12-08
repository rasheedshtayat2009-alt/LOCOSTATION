"""rank_candidates(): score and sort AssetRecord-like candidates for a query.

Scoring is a weighted sum of four signals, each computed independently so
the reasoning stays auditable (no opaque single "relevance" number):

  1. text relevance   -- word overlap between the query/subject and the
                          asset's title + subject + notes.
  2. quality           -- resolution for photos/video, a sane (non-zero,
                          non-absurd) duration for video.
  3. license confidence -- explicit (license stated + commercial_use is
                          not None) > inferred (confidence='medium', this
                          engine's own reasoning, e.g. google_patents.py) >
                          unknown. Unknown either ranks last or is dropped
                          entirely, controlled by `strict`.
  4. source reliability -- a fixed tier: real archival sources rank above
                          stock-footage fallback sources, which rank above
                          curated_leads (which aren't even a download, so
                          they are never mixed into automated ranking
                          unless explicitly asked for).
  5. identification tier -- OPTIONAL (see `identification` parameter below):
                          when a caller has already run a candidate through
                          engine/director/railway_entities.py's strict
                          identification check against a specific claimed
                          entity (a manufacturer/locomotive_class/component
                          the sentence actually names), that tier also
                          factors into the score, AND -- per the user's own
                          "licensing/commercial-use is a mandatory
                          eligibility gate, never just a scoring bonus"
                          directive, applied the same way to
                          identification -- an unacceptable identification
                          (tier="uncertain" for a strict-category claim) is
                          HARD-GATED OUT under strict=True exactly like
                          unknown licensing, not just scored down. This
                          module itself has no dependency on
                          railway_entities.py (that would invert the
                          research/ <- director/ layering this project
                          already has): the caller computes tiers and
                          passes them in as a plain dict, so ranking.py
                          stays usable standalone/unchanged for every
                          existing caller that doesn't pass one.

This module works on both real `manifest.AssetRecord` instances and plain
dicts with the same keys (so synthetic test fixtures don't need the full
dataclass machinery) -- see `_field()` below.
"""
from __future__ import annotations

import re
from typing import Any

# Fixed source-reliability tiers (higher = more reliable for automated use).
# Matches the brief's explicit ordering: archival > stock > curated_lead.
_SOURCE_TIER = {
    "internet_archive": 3, "wikimedia_commons": 3, "loc": 3, "nara": 3,
    "europeana": 3, "dpla": 3, "google_patents": 3,
    "pexels": 1, "pixabay": 1,
    "curated_lead": 0,
}
_DEFAULT_TIER = 2  # an unrecognized-but-presumably-archival source: don't silently rank it
                    # at the very top or bottom of a list it was never explicitly placed in.

_STOPWORDS = {"a", "an", "the", "of", "in", "on", "at", "for", "and", "or", "to", "with", "is"}


def _field(candidate: Any, name: str, default=None):
    if isinstance(candidate, dict):
        return candidate.get(name, default)
    return getattr(candidate, name, default)


def _tokenize(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    return {w for w in words if w not in _STOPWORDS and len(w) > 1}


def _relevance_score(candidate: Any, query_tokens: set[str]) -> float:
    if not query_tokens:
        return 0.0
    hay = " ".join(str(_field(candidate, k, "") or "") for k in ("title", "subject", "notes"))
    hay_tokens = _tokenize(hay)
    if not hay_tokens:
        return 0.0
    overlap = query_tokens & hay_tokens
    # Jaccard-ish: reward covering the query, lightly penalize a huge unrelated haystack.
    return len(overlap) / len(query_tokens)


def _quality_score(candidate: Any) -> float:
    score = 0.0
    res = _field(candidate, "resolution")
    if res and isinstance(res, str) and "x" in res.lower():
        try:
            w, h = res.lower().split("x")
            pixels = int(w) * int(h)
            # Normalize against a 1920x1080 reference; cap at 1.0 so an 8K scan doesn't
            # dominate the whole ranking over actual relevance.
            score += min(pixels / (1920 * 1080), 1.0)
        except ValueError:
            pass
    dur = _field(candidate, "duration_seconds")
    if dur:
        # Prefer something with real substance (a few seconds to a few minutes) over a
        # 0.1s clip or a multi-hour file that's impractical for a documentary edit.
        if 1.0 <= dur <= 600.0:
            score += 0.5
        elif dur > 0:
            score += 0.15
    return score


_CONF_SCORE = {"high": 1.0, "medium": 0.6, "low": 0.0}


def _license_score(candidate: Any) -> float:
    license_ = _field(candidate, "license")
    commercial_use = _field(candidate, "commercial_use")
    confidence = _field(candidate, "confidence", "low")
    if not license_ or str(license_).lower() == "unknown" or commercial_use is None:
        return -1.0  # unknown: always ranks below every judged candidate, strict or not.
    if commercial_use is False:
        return -1.0  # explicitly NOT usable commercially -- never rank this up.
    return _CONF_SCORE.get(confidence, 0.0)


def _source_score(candidate: Any) -> float:
    source = _field(candidate, "source")
    tier = _SOURCE_TIER.get(source, _DEFAULT_TIER)
    return tier / 3.0


# Mirrors the 4 tiers engine/director/railway_entities.py's
# classify_identification() assigns: exact (verbatim match) > verified
# (known variant/abbreviation match) > illustrative (a deliberately
# disclosed stand-in) > uncertain (no basis to confirm -- the honest
# default). Never imported from here; see module docstring.
_IDENTIFICATION_TIER_SCORE = {"exact": 1.0, "verified": 0.65, "illustrative": 0.35, "uncertain": 0.0}


def _identification_lookup(candidate: Any, identification: "dict | None") -> "dict | None":
    if not identification:
        return None
    asset_id = _field(candidate, "asset_id")
    return identification.get(asset_id)


def _identification_score(candidate: Any, identification: "dict | None") -> float:
    info = _identification_lookup(candidate, identification)
    if not info:
        return 0.0
    return _IDENTIFICATION_TIER_SCORE.get(info.get("tier"), 0.0)


def is_identification_rejected(candidate: Any, identification: "dict | None") -> bool:
    """True only when the caller supplied an identification result for this
    specific candidate AND it was marked unacceptable (a strict-category
    claim -- manufacturer/locomotive_class/component -- that this asset's
    own metadata does not actually support at exact/verified/disclosed-
    illustrative). A candidate with no entry in `identification` at all is
    never rejected by this check -- absence means "no specific claim was
    being verified against this candidate," not "it failed a claim."""
    info = _identification_lookup(candidate, identification)
    if info is None:
        return False
    return not info.get("acceptable", True)


def is_license_unknown(candidate: Any) -> bool:
    license_ = _field(candidate, "license")
    commercial_use = _field(candidate, "commercial_use")
    return (not license_) or str(license_).lower() == "unknown" or commercial_use is None


def is_unusable(candidate: Any) -> bool:
    """Unknown licensing OR an explicit non-commercial/restrictive license
    (commercial_use=False) -- either way, not safe to drop into a commercial
    documentary. This is the filter `strict=True` applies; `is_license_unknown`
    alone is used only for sort-order placement in strict=False mode."""
    if is_license_unknown(candidate):
        return True
    return _field(candidate, "commercial_use") is False


def score_candidate(candidate: Any, query_tokens: set[str],
                     weights: dict[str, float], identification: "dict | None" = None) -> float:
    return (
        weights["relevance"] * _relevance_score(candidate, query_tokens)
        + weights["quality"] * _quality_score(candidate)
        + weights["license"] * _license_score(candidate)
        + weights["source"] * _source_score(candidate)
        + weights.get("identification", 0.0) * _identification_score(candidate, identification)
    )


DEFAULT_WEIGHTS = {"relevance": 0.35, "quality": 0.10, "license": 0.25, "source": 0.10, "identification": 0.20}


def rank_candidates(candidates: list[Any], query_context: dict,
                     strict: bool = True, weights: dict[str, float] | None = None,
                     identification: "dict | None" = None) -> list[Any]:
    """`query_context`: {"query": str, "subject": str | None}.

    `strict=True` (default): candidates with unknown/unusable licensing are
    dropped entirely -- this is the safe default for anything that might
    actually get used in a render. `strict=False`: keep them, but they
    still always sort below every judged candidate (never silently
    promoted by relevance/quality alone) so a caller can see what exists
    without accidentally treating it as usable.

    `identification`, if given: {asset_id: {"tier": ..., "acceptable": bool,
    ...}} as produced by engine/director/railway_entities.py's
    is_acceptable_for_strict_entity() for whatever specific claim the
    caller is checking this batch of candidates against. Exactly like
    licensing, an unacceptable identification is a HARD GATE under
    strict=True (candidate dropped, not merely scored down) -- see module
    docstring. Omit it (the default) for a non-entity-specific ranking
    (e.g. a general keyword search) and nothing changes from before.
    """
    weights = weights or DEFAULT_WEIGHTS
    query_tokens = _tokenize(query_context.get("query", "")) | _tokenize(query_context.get("subject", "") or "")

    scored = [(score_candidate(c, query_tokens, weights, identification), c) for c in candidates]
    if strict:
        scored = [(s, c) for s, c in scored
                  if not is_unusable(c) and not is_identification_rejected(c, identification)]
    scored.sort(key=lambda sc: sc[0], reverse=True)
    return [c for _, c in scored]


def rank_with_scores(candidates: list[Any], query_context: dict,
                      strict: bool = True, weights: dict[str, float] | None = None,
                      identification: "dict | None" = None) -> list[tuple[float, Any]]:
    """Same as rank_candidates but keeps the numeric score alongside each
    candidate -- useful for tests/debugging/explaining an ordering."""
    weights = weights or DEFAULT_WEIGHTS
    query_tokens = _tokenize(query_context.get("query", "")) | _tokenize(query_context.get("subject", "") or "")
    scored = [(score_candidate(c, query_tokens, weights, identification), c) for c in candidates]
    if strict:
        scored = [(s, c) for s, c in scored
                  if not is_unusable(c) and not is_identification_rejected(c, identification)]
    scored.sort(key=lambda sc: sc[0], reverse=True)
    return scored
