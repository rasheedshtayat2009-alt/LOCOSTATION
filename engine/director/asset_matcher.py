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
from dataclasses import dataclass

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


def match_asset(sentence_text: str, entities: list[str], manifest: list[dict]) -> "AssetMatch | None":
    """Score every asset in `manifest` against the sentence, return the
    best match if its score clears MIN_MATCH_SCORE, else None (see module
    docstring -- never force a weak/irrelevant match).

    Ties are broken deterministically by asset_id, NOT by manifest list
    order. Without this, two (or more) assets scoring identically would
    have whichever happened to appear earliest in the manifest "win" by
    pure accident of file order -- so adding, removing or re-appending an
    unrelated record elsewhere in the manifest (e.g. recording a
    video_start_seconds value, which rewrites that record to the end of
    SOURCES.jsonl) could silently flip which asset gets chosen for a
    totally unrelated scene, with no principled reason behind the switch.
    This was discovered as a real bug, not a hypothetical: see
    IMPLEMENTATION_STATUS.md Task #29."""
    best: "AssetMatch | None" = None
    for asset in manifest:
        m = score_asset(sentence_text, entities, asset)
        if best is None or m.score > best.score or (
            m.score == best.score and str(asset.get("asset_id", "")) < str(best.asset.get("asset_id", ""))
        ):
            best = m
    if best is not None and best.score >= MIN_MATCH_SCORE:
        return best
    return None


def match_asset_strict(sentence_text: str, entities: list[str], manifest: list[dict]) -> "AssetMatch | None":
    """Same bag-of-words candidate selection as match_asset(), plus a strict
    identification gate (engine/director/railway_entities.py) on top: if the
    sentence names a SPECIFIC manufacturer/locomotive_class/component claim
    (e.g. "EMD SD40-2", "the 567 engine", "air brake"), the chosen asset's
    own metadata must actually support that specific claim at tier
    exact/verified, or be an explicitly disclosed illustrative substitute --
    never just "something diesel/steam-shaped that scored highest on token
    overlap." This is exactly the gap the user's own directive named by
    example ("EMD SD40-2 must not be silently replaced with an unrelated
    diesel", "UP Big Boy must not become generic steam", etc.) -- bag-of-
    words overlap alone cannot catch these, since the wrong asset often
    shares plenty of generic vocabulary with the sentence.

    If the chosen asset fails the gate for ANY strict claim in the
    sentence, this returns None (same "never force a weak/irrelevant
    match" contract as match_asset()) -- the caller falls back to a
    non-asset scene type rather than show a specific claim next to
    unrelated footage. The returned AssetMatch (on success) carries an
    extra `identification` list recording every structured entity actually
    checked and its tier, for an honest verification_status string
    downstream (composer.py) -- nothing here is a silent pass/fail.
    """
    import railway_entities  # local import: keeps match_asset()'s existing callers/tests
                              # (e.g. any script invoking asset_matcher.py standalone) working
                              # even if railway_entities.py's verify.py dependency is unavailable

    best = match_asset(sentence_text, entities, manifest)
    if best is None:
        return best

    structured = railway_entities.extract_structured_entities(sentence_text)
    identification = []
    for ent in structured:
        if ent.category not in railway_entities.STRICT_CATEGORIES:
            continue
        result = railway_entities.is_acceptable_for_strict_entity(ent.text, ent.category, best.asset)
        identification.append({"entity": ent.text, "category": ent.category, **result})
        if not result["acceptable"]:
            return None

    best.identification = identification
    return best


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
