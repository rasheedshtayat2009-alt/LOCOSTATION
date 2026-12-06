#!/usr/bin/env python3
"""asset_matcher.py -- deterministic text-overlap asset matching for the
Intelligent Documentary Director.

HONESTY NOTE: this is a bag-of-words keyword-overlap scorer over each
asset's `subject`/`title` fields (see engine/research/manifest.py's
AssetRecord) against the sentence text and its extracted entities. It is
NOT semantic search, NOT an embedding/vector match, and has no image
understanding of the asset itself -- it only reads text metadata. Two
assets that are visually identical but differently captioned score
differently; two assets that are visually unrelated but share vocabulary
("steam locomotive... roundhouse...") can score similarly. This is a
documented limitation.

THE IMPORTANT RULE THIS MODULE ENFORCES: if no asset clears
MIN_MATCH_SCORE, `match_asset()` returns None rather than returning the
"least bad" asset. Per this project's standing rule (never substitute
wrong/irrelevant footage for accuracy), an unmatched sentence must fall
back to a non-asset scene type in the caller (composer.py /
scene_selector.py), not be forced onto whatever asset scored highest even
if that score was low.
"""
from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

# Same fix railway_entities.py already applies for its own `import verify`:
# a bare `import railway_entities` only finds this module's own sibling
# file when director/ is already on sys.path (true when a script here is
# run directly, e.g. `python3 composer.py`, since Python puts the running
# script's own directory on sys.path[0] -- false under `python3 -m
# director.whatever` from a different working directory, e.g. engine/
# self-tests). Inserting this file's own directory makes the import work
# either way. Found as a real failure (not hypothetical) while adding
# engine/director/asset_matcher_selftest.py's Task #32 regression test.
_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))

# A small, hand-written set of known synonym/alias pairs for this domain,
# so "Electro-Motive" in a sentence can match an asset whose subject says
# "EMD", and so on. Documented as a heuristic boost, not a knowledge base --
# unmapped synonyms (any pair not listed here) simply won't be connected.
ALIASES = {
    "emd": {"electro-motive", "electro", "motive"},
    "electro-motive": {"emd"},
    "atsf": {"santa", "fe"},
    "santa": {"atsf"},
    "c&nw": {"chicago", "north", "western"},
    "prr": {"pennsylvania"},
    "n&w": {"norfolk", "western"},
    "b&o": {"baltimore", "ohio"},
    "ft": {"emd", "electro-motive"},
}

_STOPWORDS = {
    "a", "an", "the", "and", "or", "of", "to", "in", "on", "at", "for",
    "with", "by", "from", "that", "this", "is", "was", "were", "be", "been",
    "its", "it", "as", "over", "into", "across", "within", "most", "had",
    "could", "would", "single", "truly", "every",
}

_WORD_RE = re.compile(r"[A-Za-z][A-Za-z'\-]*")

MIN_MATCH_SCORE = 2  # see module docstring; tuned by hand against the real
                      # steam-to-diesel-demo manifest, not learned/validated
                      # at scale -- documented as a hand-picked threshold.


def _tokenize(text: str) -> set[str]:
    toks = {w.lower() for w in _WORD_RE.findall(text or "")}
    return {t for t in toks if t not in _STOPWORDS and len(t) > 1}


def _expand_aliases(tokens: set[str]) -> set[str]:
    expanded = set(tokens)
    for t in tokens:
        if t in ALIASES:
            expanded |= ALIASES[t]
    return expanded


@dataclass
class AssetMatch:
    asset: dict
    score: int
    matched_terms: list
    identification: list = None  # populated only by match_asset_strict(); see its docstring


def score_asset(sentence_text: str, entities: list[str], asset: dict) -> AssetMatch:
    sent_tokens = _expand_aliases(_tokenize(sentence_text))
    for ent in entities:
        sent_tokens |= _expand_aliases(_tokenize(ent))

    asset_text = " ".join(filter(None, [asset.get("subject"), asset.get("title")]))
    asset_tokens = _expand_aliases(_tokenize(asset_text))

    shared = sent_tokens & asset_tokens
    # entity-token matches count double: an explicit proper-noun match is a
    # much stronger signal than two narration sentences happening to share
    # a common word like "locomotive".
    entity_tokens = set()
    for ent in entities:
        entity_tokens |= _expand_aliases(_tokenize(ent))
    score = len(shared) + len(shared & entity_tokens)
    return AssetMatch(asset=asset, score=score, matched_terms=sorted(shared))


def match_asset_ranked(sentence_text: str, entities: list[str], manifest: list[dict]) -> list["AssetMatch"]:
    """Score every asset in `manifest` against the sentence and return every
    candidate that clears MIN_MATCH_SCORE, best-first (see module docstring
    -- an asset below MIN_MATCH_SCORE is never a valid candidate at all, so
    it is excluded here, not just sorted low).

    Ties are broken deterministically by asset_id, NOT by manifest list
    order. Without this, two (or more) assets scoring identically would
    have whichever happened to appear earliest in the manifest "win" by
    pure accident of file order -- so adding, removing or re-appending an
    unrelated record elsewhere in the manifest (e.g. recording a
    video_start_seconds value, which rewrites that record to the end of
    SOURCES.jsonl) could silently flip which asset gets chosen for a
    totally unrelated scene, with no principled reason behind the switch.
    This was discovered as a real bug, not a hypothetical: see
    IMPLEMENTATION_STATUS.md Task #29.

    Returning the FULL ranked list (not just the winner) is what makes
    Task #32's continuity-aware selection possible: composer.py can walk
    past the #1 candidate to a #2/#3 that's equally well-supported but
    wasn't just used in the immediately preceding scene, or that passes
    the strict identification gate when the #1 candidate doesn't --
    without ever being forced to settle for a genuinely worse-scoring
    asset. match_asset() below is now a thin wrapper over this."""
    scored = [score_asset(sentence_text, entities, asset) for asset in manifest]
    candidates = [m for m in scored if m.score >= MIN_MATCH_SCORE]
    candidates.sort(key=lambda m: (-m.score, str(m.asset.get("asset_id", ""))))
    return candidates


def match_asset(sentence_text: str, entities: list[str], manifest: list[dict]) -> "AssetMatch | None":
    """Score every asset in `manifest` against the sentence, return the
    single best match if its score clears MIN_MATCH_SCORE, else None (see
    module docstring -- never force a weak/irrelevant match). Thin wrapper
    over match_asset_ranked(); see its docstring for the tie-break rule."""
    ranked = match_asset_ranked(sentence_text, entities, manifest)
    return ranked[0] if ranked else None


def _check_identification_gate(sentence_text: str, asset: dict) -> "list[dict] | None":
    """Shared by match_asset_strict_ranked(): runs the strict railway-entity
    identification gate for `asset` against every STRICT_CATEGORIES entity
    named in `sentence_text`. Returns the identification list (possibly
    empty, if the sentence names no strict-category entity at all -- not a
    failure) on success, or None if ANY strict claim is unacceptable for
    this specific asset."""
    import railway_entities  # local import: keeps match_asset()'s existing callers/tests
                              # (e.g. any script invoking asset_matcher.py standalone) working
                              # even if railway_entities.py's verify.py dependency is unavailable

    structured = railway_entities.extract_structured_entities(sentence_text)
    identification = []
    for ent in structured:
        if ent.category not in railway_entities.STRICT_CATEGORIES:
            continue
        result = railway_entities.is_acceptable_for_strict_entity(ent.text, ent.category, asset)
        identification.append({"entity": ent.text, "category": ent.category, **result})
        if not result["acceptable"]:
            return None
    return identification


def match_asset_strict_ranked(sentence_text: str, entities: list[str], manifest: list[dict]) -> list["AssetMatch"]:
    """Same bag-of-words candidate ranking as match_asset_ranked(), plus the
    strict identification gate (engine/director/railway_entities.py) applied
    to EVERY ranked candidate in turn, not just the single top-scoring one:
    if the sentence names a SPECIFIC manufacturer/locomotive_class/
    component claim (e.g. "EMD SD40-2", "the 567 engine", "air brake"), a
    candidate's own metadata must actually support that specific claim at
    tier exact/verified, or be an explicitly disclosed illustrative
    substitute -- never just "something diesel/steam-shaped that scored
    highest on token overlap." This is exactly the gap the user's own
    directive named by example ("EMD SD40-2 must not be silently replaced
    with an unrelated diesel", "UP Big Boy must not become generic steam",
    etc.) -- bag-of-words overlap alone cannot catch these, since the wrong
    asset often shares plenty of generic vocabulary with the sentence.

    Returns only the candidates that PASS the gate, best-first (an empty
    list if none do -- the caller then falls back to a non-asset scene
    type, same "never force a weak/irrelevant match" contract as before).
    Each returned AssetMatch carries an `identification` list recording
    every structured entity actually checked and its tier.

    WHY THIS RETURNS A LIST, NOT JUST THE BEST (Task #32 fallback-hierarchy
    fix): the old match_asset_strict() checked ONLY the single top
    bag-of-words candidate, and returned None (no asset at all) if that one
    candidate failed the gate -- even when a #2 or #3 candidate, scoring
    almost as well, would have passed. That discarded a real, honestly-
    identifiable asset in favor of a code-drawn fallback scene for no good
    reason. Walking the full ranked list fixes that. It is also what makes
    continuity-aware selection in composer.py possible: when more than one
    candidate passes, the caller can prefer one that wasn't just used in
    the immediately preceding scene, without ever picking a candidate that
    failed the honesty gate to do so."""
    passing = []
    for m in match_asset_ranked(sentence_text, entities, manifest):
        ident = _check_identification_gate(sentence_text, m.asset)
        if ident is None:
            continue
        m.identification = ident
        passing.append(m)
    return passing


def match_asset_strict(sentence_text: str, entities: list[str], manifest: list[dict]) -> "AssetMatch | None":
    """Single-best-result wrapper over match_asset_strict_ranked(), kept for
    existing callers/tests that only want one answer. See its docstring --
    this walks past a top candidate that fails the identification gate to
    the next one that passes, rather than giving up at the first failure."""
    ranked = match_asset_strict_ranked(sentence_text, entities, manifest)
    return ranked[0] if ranked else None


def select_asset_with_continuity(ranked: list["AssetMatch"], prev_asset_id: "str | None") -> "AssetMatch | None":
    """Given a best-first ranked candidate list (match_asset_ranked() or
    match_asset_strict_ranked()), pick the one to actually use for a scene.
    Normally this is just ranked[0] -- EXCEPT when the single best score is
    a genuine TIE among two or more candidates, and ranked[0] (the
    alphabetically-first tied candidate; see match_asset_ranked()'s own
    tie-break) happens to be the exact same asset_id as `prev_asset_id`
    (the asset the immediately preceding scene used): in that one case,
    prefer a tied candidate that ISN'T a repeat, if one exists among the
    tie.

    WHY ONLY FOR GENUINE TIES (Task #32 continuity/visual-diversity, scoped
    deliberately narrowly): this never settles for a lower-scoring or
    identification-rejected asset just to avoid a repeat -- every candidate
    considered here already scored exactly as well as the best candidate
    available (and, for match_asset_strict_ranked() input, already passed
    the strict identification gate). Per the user directive's own caution
    against "scene-type-count maximization" (chasing a diversity metric
    for its own sake rather than making genuinely justified choices), this
    deliberately does NOT try to force variety beyond resolving a real,
    already-existing tie in the less-repetitive candidate's favor -- a
    NON-tied repeat (the same asset is simply the clear, uniquely best
    choice for two consecutive sentences, e.g. the EMD FT washing photo
    for several consecutive sentences that are all specifically about that
    photo's own exact subject) is left exactly as-is, since that is a
    genuinely correct choice, not an accident of scoring or ordering. This
    is the real bug found while building Task #29 (see match_asset_ranked's
    docstring) turned into a deliberate feature: now that ties are resolved
    deterministically rather than by manifest order, this picks which tied
    candidate to prefer on purpose, instead of leaving it to chance."""
    if not ranked:
        return None
    top_score = ranked[0].score
    tied = [m for m in ranked if m.score == top_score]
    if len(tied) == 1 or ranked[0].asset.get("asset_id") != prev_asset_id:
        return ranked[0]
    for m in tied:
        if m.asset.get("asset_id") != prev_asset_id:
            return m
    return ranked[0]  # every tied candidate is the same repeated asset_id -- nothing to switch to


def load_manifest(path: str) -> list[dict]:
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, dict):
        return data.get("assets", [])
    return data


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("sentence")
    ap.add_argument("manifest")
    args = ap.parse_args()
    manifest = load_manifest(args.manifest)
    from entity_extractor import extract_entities

    ents = extract_entities(args.sentence)
    m = match_asset(args.sentence, ents, manifest)
    if m is None:
        print("no asset cleared MIN_MATCH_SCORE =", MIN_MATCH_SCORE)
    else:
        print(f"best match: {m.asset.get('asset_id')} score={m.score} terms={m.matched_terms}")
