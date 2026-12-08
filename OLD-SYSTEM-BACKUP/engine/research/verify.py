"""verify_locomotive_claim(): does the source's own caption/notes text
actually say what we're claiming it shows?

This codifies, as a reusable function, the same manual check done for the
demo's `loc:fsac.1a34807` / `loc:fsac.1a34805` entries in
projects/steam-to-diesel-demo/research/CREDITS.md: the Chicago & North
Western "H class" identification was accepted there because the source
caption *literally contains the words* "H class locomotives" -- and
critically, the CREDITS.md notes are explicit that the wheel arrangement
(4-8-4 "Northern") is "general railfan knowledge, not stated in this
particular caption", i.e. it was deliberately NOT used as a basis for
verification, only mentioned as background.

That is the whole discipline this module enforces programmatically:

  - verified=True only when the claimed model/class string (or an exact,
    listed variant/abbreviation of it) appears as a real word-boundary
    match in the caption or notes text.
  - Otherwise verified=False, confidence="unverifiable". NEVER fuzzy-match,
    NEVER use general locomotive-naming knowledge (the reference table
    below) to manufacture a match that isn't actually in the text --
    false "verified" is far worse than an honest "can't verify" here.
"""
from __future__ import annotations

import re

# Context-only reference: common early-20th-century wheel-arrangement /
# class naming conventions. This is NEVER used to decide `verified` --
# only to make the `reasoning` string more useful to a human by naming the
# convention when a wheel arrangement happens to come up. Mirrors the
# demo CREDITS.md's own caveat almost verbatim.
WHEEL_ARRANGEMENT_NAMES: dict[str, str] = {
    "4-4-0": "American",
    "4-4-2": "Atlantic",
    "4-6-0": "Ten-Wheeler",
    "4-6-2": "Pacific",
    "4-6-4": "Hudson",
    "2-6-2": "Prairie",
    "2-8-0": "Consolidation",
    "2-8-2": "Mikado",
    "2-8-4": "Berkshire",
    "2-10-2": "Santa Fe",
    "2-10-4": "Texas",
    "4-8-2": "Mountain",
    "4-8-4": "Northern type",
    # C&NW's own "H class" was a 4-8-4 "Northern" type -- stored as a short name, same shape as
    # every other entry, so _wheel_arrangement_context()'s generic "(Context only, not a basis
    # for verification: ...)" wrapper reads correctly; a full explanatory sentence here used to
    # get nested inside that wrapper's own quoting and render garbled (found via real testing
    # against the actual loc:fsac.1a34807 caption, whose notes field is where this text ends up).
    "H class": "the 4-8-4 Northern type",
}

# A short, explicit, hand-maintained list of known abbreviation/variant forms for
# model/class strings this engine is likely to see. Deliberately NOT a fuzzy-matching
# algorithm -- every entry here is a specific, known-correct alternate spelling, and a
# match on a variant is reported with confidence="medium" rather than "high" (an exact
# match on the claimed string itself is always "high").
_KNOWN_VARIANTS: dict[str, tuple[str, ...]] = {
    # Deliberately NOT bare "ft" as a variant: found via real testing that a caption merely
    # describing a distance ("stopped 300 ft from the crossing") word-boundary-matches "ft" and
    # would falsely report the EMD FT model as verified -- exactly the false-positive this
    # module exists to prevent. "FT" is only a safe variant hyphenated/spaced against "EMD".
    "emd ft": ("emd-ft", "e-m-d ft"),
    "emd f7": ("f7", "emd-f7"),
    "emd gp7": ("gp7", "emd-gp7", "geep"),
    "emd e unit": ("e-unit", "e unit"),
    "alco pa": ("pa-1", "pa1", "alco pa-1"),
    "baldwin ds-4-4-1000": ("ds-4-4-1000", "baldwin shark"),
    # Manufacturer full-name <-> standard abbreviation pairs -- these are NOT a fuzzy guess, they
    # are the literal same real-world company/division under its own two standard names (found via
    # real QC testing: a narration sentence saying "Electro-Motive" against a real caption that
    # says "EMD" was reported unverifiable, even though every other mechanism in this project
    # (e.g. engine/director/asset_matcher.py's own ALIASES dict) already treats them as equivalent
    # for matching purposes -- this closes that inconsistency for the strict identification gate).
    "electro-motive": ("emd",),
    "electro-motive division": ("emd",),
    "general motors": ("gm",),
}


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()


_QUOTE_CHARS = re.compile(r'["“”]')  # double-quote variants only -- deliberately NOT the
                                      # apostrophe/single-quote, which appears inside real words
                                      # (contractions, possessives like "O'Brien") and stripping
                                      # it there could manufacture a spurious match.


def _strip_quotes_for_matching(text: str) -> str:
    """Double-quote marks (e.g. a caption writing 'the "H" class
    locomotive' to call out a single letter) carry no real word-boundary
    meaning -- stripped before matching so 'H" class' still matches the
    phrase 'H class'."""
    return _normalize(_QUOTE_CHARS.sub(" ", text))


def _word_boundary_search(phrase: str, text: str) -> bool:
    """Case-insensitive, whitespace-normalized phrase search with real word
    boundaries on both ends -- deliberately NOT a bare substring check.
    commons.py's own history (an 'nc'/'nd' substring bug matching inside
    unrelated words like 'France') is exactly the class of bug this guards
    against: a short claim like 'H' must not match inside 'Smith' or
    'Washington'."""
    if not phrase.strip():
        return False
    escaped = re.escape(_normalize(phrase))
    # Allow the internal whitespace of a multi-word phrase to be any whitespace run.
    escaped = escaped.replace(r"\ ", r"\s+")
    pattern = r"(?<![A-Za-z0-9])" + escaped + r"(?![A-Za-z0-9])"
    return re.search(pattern, text, re.IGNORECASE) is not None


def verify_locomotive_claim(claimed_model_or_class: str, caption_text: str, notes_text: str) -> dict:
    claim = _normalize(claimed_model_or_class)
    haystack = _strip_quotes_for_matching(f"{caption_text or ''} {notes_text or ''}")

    if not claim:
        return {"verified": False, "confidence": "unverifiable",
                "reasoning": "No claimed model/class string was given to check."}
    if not haystack:
        return {"verified": False, "confidence": "unverifiable",
                "reasoning": "No caption or notes text was provided to check the claim against."}

    if _word_boundary_search(claim, haystack):
        reasoning = (f"The claimed model/class {claimed_model_or_class!r} appears verbatim (word-boundary "
                     f"match, case-insensitive) in the source's own caption/notes text. This mirrors the "
                     f"EMD FT identification precedent in the demo project's CREDITS.md (loc:fsac.1a34711): "
                     f"verified directly from text the source itself states, not inferred.")
        reasoning += _wheel_arrangement_context(claim)
        return {"verified": True, "confidence": "high", "reasoning": reasoning}

    claim_key = claim.lower()
    variants = _KNOWN_VARIANTS.get(claim_key, ())
    for variant in variants:
        if _word_boundary_search(variant, haystack):
            reasoning = (f"The claimed model/class {claimed_model_or_class!r} does not appear verbatim, but a "
                         f"known, explicitly-listed variant/abbreviation ({variant!r}) does appear (word-"
                         f"boundary match) in the source's caption/notes. Confidence is medium rather than "
                         f"high because this relies on this module's own small hand-maintained variant list, "
                         f"not a direct textual match of the exact claim.")
            reasoning += _wheel_arrangement_context(claim)
            return {"verified": True, "confidence": "medium", "reasoning": reasoning}

    reasoning = (f"The claimed model/class {claimed_model_or_class!r} (and no listed variant/abbreviation of "
                 f"it) was NOT found anywhere in the source's caption/notes text. Per this project's standing "
                 f"rule, this is reported as unverifiable rather than guessed at from general locomotive-"
                 f"naming knowledge -- a false 'verified' here would be far worse than an honest "
                 f"'can't verify'.")
    reasoning += _wheel_arrangement_context(claim)
    return {"verified": False, "confidence": "unverifiable", "reasoning": reasoning}


def _wheel_arrangement_context(claim: str) -> str:
    """If the claim itself happens to look like (or name) a wheel
    arrangement this engine recognizes, append a purely informational note
    -- never used to flip `verified`."""
    for arrangement, name in WHEEL_ARRANGEMENT_NAMES.items():
        if arrangement.lower() == claim.lower():
            return f" (Context only, not a basis for verification: {arrangement} is commonly called '{name}'.)"
    return ""


# ---------------------------------------------------------------------------
# Historical-period verification: same discipline as verify_locomotive_claim()
# above -- verified=True only on an actual match against the asset's own
# structured date field or its caption/notes text, never inferred from
# general historical knowledge about when something "must have" happened.

_YEAR_RE = re.compile(r"\b(1[6-9]\d{2}|20\d{2})\b")  # 1600-2099 covers any real photographic asset
_DECADE_RE = re.compile(r"\b(1[6-9]\d0|20\d0)s\b", re.IGNORECASE)


def _extract_years(text: str) -> set[int]:
    return {int(y) for y in _YEAR_RE.findall(text or "")}


def _decade_range(claim: str) -> tuple[int, int] | None:
    """'1930s' / '1930's' -> (1930, 1939). None if the claim isn't a decade string."""
    m = _DECADE_RE.search(claim.replace("'", ""))
    if not m:
        return None
    start = int(m.group(1))
    return (start, start + 9)


def verify_historical_period(claimed_period: str, caption_text: str, notes_text: str,
                              record_date: str | None = None) -> dict:
    """claimed_period: a year ("1943"), a decade ("1930s"), or a fuller date
    string ("March 1943") to check against the source's own data.

    Returns {"verified": bool, "confidence": "high"|"medium"|"unverifiable",
             "reasoning": str}, same shape as verify_locomotive_claim().
    """
    claim = _normalize(claimed_period)
    if not claim:
        return {"verified": False, "confidence": "unverifiable",
                "reasoning": "No claimed period was given to check."}

    years_claimed = _extract_years(claim)
    decade_claimed = _decade_range(claim)

    # 1) The asset's own structured date field is the single most reliable signal -- it comes
    # from the source's actual metadata, not a caption string someone wrote or paraphrased.
    if record_date:
        years_in_date = _extract_years(record_date)
        if years_claimed and years_in_date and (years_claimed & years_in_date):
            return {"verified": True, "confidence": "high",
                    "reasoning": f"The claimed period {claimed_period!r} matches the source's own structured "
                                 f"date field ({record_date!r})."}
        if decade_claimed and years_in_date and any(decade_claimed[0] <= y <= decade_claimed[1] for y in years_in_date):
            return {"verified": True, "confidence": "high",
                    "reasoning": f"The claimed decade {claimed_period!r} matches the source's own structured "
                                 f"date field ({record_date!r})."}

    haystack = _strip_quotes_for_matching(f"{caption_text or ''} {notes_text or ''}")
    if not haystack and not record_date:
        return {"verified": False, "confidence": "unverifiable",
                "reasoning": "No date field, caption, or notes text was provided to check the claim against."}

    # 2) The claimed string itself appears verbatim in the caption/notes (e.g. a caption that
    # itself says "1930s" or "March 1943").
    if haystack and _word_boundary_search(claim, haystack):
        return {"verified": True, "confidence": "high",
                "reasoning": f"The claimed period {claimed_period!r} appears verbatim (word-boundary match) "
                             f"in the source's own caption/notes text."}

    if haystack:
        years_in_text = _extract_years(haystack)
        # 3) A specific year in the claim is directly stated somewhere in the caption/notes.
        if years_claimed and years_in_text and (years_claimed & years_in_text):
            matched = sorted(years_claimed & years_in_text)
            return {"verified": True, "confidence": "high",
                    "reasoning": f"A year matching the claimed period {claimed_period!r} ({matched}) appears "
                                 f"in the source's caption/notes text."}
        # 4) The claim is a decade, and some specific year stated in the caption/notes falls
        # inside that decade's range -- not a literal match of the claim string itself, so this
        # is reported at medium rather than high confidence.
        if decade_claimed and years_in_text:
            matched = sorted(y for y in years_in_text if decade_claimed[0] <= y <= decade_claimed[1])
            if matched:
                return {"verified": True, "confidence": "medium",
                        "reasoning": f"The claimed decade {claimed_period!r} is not stated verbatim, but the "
                                     f"caption/notes text gives a specific year ({matched}) that falls within "
                                     f"that decade's range. Confidence is medium rather than high because this "
                                     f"relies on a decade-range inference, not a literal match of the claim "
                                     f"itself."}

    return {"verified": False, "confidence": "unverifiable",
            "reasoning": f"The claimed period {claimed_period!r} was NOT found (verbatim, as a matching year, "
                         f"or via a decade-range match) in the source's own date field or caption/notes text. "
                         f"Per this project's standing rule, this is reported as unverifiable rather than "
                         f"guessed at from general historical context."}
