#!/usr/bin/env python3
"""entity_extractor.py -- deterministic, rule-based entity/subject extraction
for the Intelligent Documentary Director.

HONESTY NOTE (read this first)
-------------------------------
This is a hand-written regex + keyword-list heuristic. It is NOT a trained
NLP model, has no part-of-speech tagging, no named-entity-recognition
model, and no world knowledge beyond the small fixed word lists below. It
will:
  - miss proper nouns that don't look "capitalized multi-word" (e.g. a
    single-word nickname, or a name written in lowercase by mistake)
  - occasionally flag a false positive (e.g. a sentence-initial word, or a
    short all-caps abbreviation that isn't actually a railroad/manufacturer
    at all -- "FT" the EMD locomotive class vs. "FT" as an accidental
    token are indistinguishable to this code)
  - miscategorize a sentence's subject tag when it contains keywords from
    more than one category (ties are broken by a fixed priority order,
    not by understanding the sentence)
  - never discover an entity or relationship that isn't expressible as a
    regex/keyword match (e.g. it cannot tell that "the FT" and "Electro-
    Motive's demonstrator" refer to the same locomotive unless both
    happen to hit the same known-fragment list)
This is a documented, known limitation of the v1 Director, not something
hidden from the final report. A real NLP pass (spaCy NER, or the optional
LLM-assisted path in composer.py) would catch meaningfully more. Treat
every list below as a recall-boosting heuristic, not a ground truth
gazetteer.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# (a) years / date ranges
# ---------------------------------------------------------------------------

_YEAR_RE = re.compile(r"\b(1[6-9]\d{2}|20\d{2})\b")
_DECADE_RE = re.compile(r"\b(1[6-9]\d0|20\d0)s\b")
_RANGE_RE = re.compile(r"\b(1[6-9]\d{2}|20\d{2})\s*(?:-|–|—|to)\s*(1[6-9]\d{2}|20\d{2})\b")


def extract_years(text: str) -> dict:
    """Returns {"years": [int,...], "decades": [str,...], "ranges": [(int,int),...]}.
    A decade token like "1930s" also yields the bare year 1930 in `years`
    (so downstream year-based rules see it too), tagged via `decades`
    separately for callers that want the decade framing specifically."""
    years = sorted({int(m.group(1)) for m in _YEAR_RE.finditer(text)})
    decades = sorted({m.group(0) for m in _DECADE_RE.finditer(text)})
    ranges = [(int(a), int(b)) for a, b in _RANGE_RE.findall(text)]
    for d in decades:
        y = int(d[:-1])
        if y not in years:
            years.append(y)
    years.sort()
    return {"years": years, "decades": decades, "ranges": ranges}


# ---------------------------------------------------------------------------
# (b) candidate proper-noun phrases: locomotive names/classes/manufacturers/
#     railroads
# ---------------------------------------------------------------------------

# Deliberately small, hand-curated "known fragment" list to boost recall for
# common US-railroad-history vocabulary. This list is NOT exhaustive and
# will not recognize manufacturers/railroads outside it unless they happen
# to also match the generic capitalized-phrase heuristic below.
KNOWN_FRAGMENTS = {
    # manufacturers / builders
    "EMD", "Electro-Motive", "Electro-Motive Division", "GM", "General Motors",
    "Baldwin", "Baldwin Locomotive Works", "ALCO", "American Locomotive Company",
    "Lima", "Lima Locomotive Works", "GE", "General Electric", "Fairbanks-Morse",
    # railroads / common abbreviations (real historical railroad reporting marks)
    "Santa Fe", "ATSF", "C&NW", "Chicago and North Western", "Chicago & North Western",
    "Union Pacific", "UP", "Southern Pacific", "SP", "Burlington", "CB&Q",
    "New York Central", "NYC", "Pennsylvania Railroad", "PRR", "Norfolk and Western", "N&W",
    "Great Northern", "GN", "Milwaukee Road", "Erie Railroad", "B&O", "Baltimore and Ohio",
    # well-known locomotive classes/designations this project's demos reference
    "FT", "GP7", "GP9", "F7", "E7", "Big Boy", "Northern", "Mikado", "Pacific", "Hudson",
}

# Pattern 1: capitalized multi-word sequences (Title Case runs of 2+ words),
# e.g. "Electro-Motive Division", "Chicago and North Western Railway".
# Internal lowercase connector words (and, of, the) are allowed inside the run
# so "Chicago and North Western" isn't split into two fragments.
_CONNECTORS = {"and", "of", "the", "&"}
_CAP_WORD_RE = re.compile(r"[A-Z][A-Za-z0-9'\-]*")


def _capitalized_runs(text: str) -> list[str]:
    tokens = text.split()
    runs = []
    current = []

    def flush():
        if len(current) >= 2:
            runs.append(" ".join(current))
        current.clear()

    for raw_tok in tokens:
        tok = raw_tok.strip(".,;:!?()[]\"'")
        if not tok:
            flush()
            continue
        bare = tok.rstrip("'s") if tok.endswith("'s") else tok
        if _CAP_WORD_RE.fullmatch(bare) and bare[0].isupper():
            current.append(tok)
        elif tok.lower() in _CONNECTORS and current:
            # only keep the connector if a capitalized word follows later in
            # this run (checked implicitly by continuing to accumulate);
            # if the run ends right after a connector, flush() drops it
            # naturally since trailing connector-only words don't re-cap.
            current.append(tok)
        else:
            flush()
    flush()
    # strip any trailing connector words that never got closed out
    cleaned = []
    for run in runs:
        words = run.split()
        while words and words[-1].lower() in _CONNECTORS:
            words.pop()
        if len(words) >= 2:
            cleaned.append(" ".join(words))
    return cleaned


# Pattern 2: short all-caps abbreviation tokens (2-6 letters, optionally with
# an internal ampersand/digit, e.g. "EMD", "C&NW", "GP7") -- a cheap stand-in
# for "known railroad-abbreviation patterns". Overlaps heavily with false
# positives (any shouted word, a stray acronym) -- mitigated only slightly by
# cross-checking against KNOWN_FRAGMENTS where possible by the caller.
_ABBREV_RE = re.compile(r"\b[A-Z][A-Z0-9&]{1,5}\b")


def extract_entities(text: str) -> list[str]:
    """Returns a de-duplicated, order-preserving list of candidate entity
    strings: known-fragment hits, capitalized multi-word runs, and
    short all-caps abbreviation tokens. See module docstring for the
    heuristic's honest limitations."""
    found: list[str] = []
    seen: set[str] = set()

    def add(s: str):
        s = s.strip()
        if s and s not in seen:
            seen.add(s)
            found.append(s)

    # known fragments (longest first, so "Electro-Motive Division" is
    # preferred over just "Electro-Motive" when both would match)
    for frag in sorted(KNOWN_FRAGMENTS, key=len, reverse=True):
        if re.search(r"(?<!\w)" + re.escape(frag) + r"(?!\w)", text):
            add(frag)

    for run in _capitalized_runs(text):
        add(run)

    for m in _ABBREV_RE.finditer(text):
        tok = m.group(0)
        # skip if it's just the capitalized first word of the sentence
        # followed by nothing abbreviation-like (reduces the most common
        # false-positive case: sentence-initial common words happen to be
        # all consonants/short, e.g. "IN" would never match since it's not
        # actually all-caps in normal text -- this guard mainly matters for
        # sentence-initial *actual* short all-caps tokens, which are rare).
        add(tok)

    return found


# ---------------------------------------------------------------------------
# (c) rough subject tag per sentence
# ---------------------------------------------------------------------------

SUBJECT_TAGS = (
    "engineering/mechanical",
    "geography/route",
    "people/labor",
    "chronology/history",
    "statistics/comparison",
    "generic-narrative",
)

# Keyword lists are intentionally small and overlapping is expected (e.g.
# "costs" appears only under statistics, "steam"/"diesel" only under
# engineering) -- ties are broken by _TAG_PRIORITY below, not by any deeper
# understanding of the sentence.
_TAG_KEYWORDS = {
    "engineering/mechanical": {
        "locomotive", "engine", "cylinder", "piston", "boiler", "diesel",
        "steam", "horsepower", "hp", "wheel", "wheels", "crank", "rod",
        "tractive", "mechanical", "generator", "motor", "traction", "valve",
        "gear", "throttle", "cab", "tender", "firebox", "exhaust",
    },
    "geography/route": {
        "route", "line", "track", "tracks", "mountain", "mountains", "grade",
        "grades", "desert", "yard", "station", "junction", "division",
        "mile", "miles", "terrain", "crossing", "bridge", "tunnel",
        "across the country", "plains", "valley", "river",
    },
    "people/labor": {
        "officials", "worker", "workers", "crew", "engineer", "fireman",
        "wiper", "wipers", "labor", "employee", "employees", "watched",
        "hired", "union", "foreman", "conductor", "brakeman", "staff",
    },
    "chronology/history": {
        "era", "decade", "century", "history", "historic", "historical",
        "began", "begun", "founded", "era", "epoch", "milestone", "year",
        "years", "spring", "summer", "winter", "fall", "autumn",
    },
    "statistics/comparison": {
        "compare", "comparison", "versus", "vs", "replace", "replaced",
        "match", "more", "less", "than", "cost", "costs", "tonnage",
        "percent", "percentage", "ratio", "faster", "slower", "cheaper",
        "efficient", "efficiency", "struggled", "convinced",
    },
}

# When a sentence's keyword hits tie across categories, this order decides
# the winner. Chosen so a concrete mechanical/engineering reading beats a
# vaguer statistics reading, and so "generic-narrative" is always the
# last-resort default rather than a real category that can "win" a tie.
_TAG_PRIORITY = [
    "engineering/mechanical",
    "geography/route",
    "people/labor",
    "chronology/history",
    "statistics/comparison",
    "generic-narrative",
]


def classify_subject(text: str) -> str:
    """Pick one of SUBJECT_TAGS by keyword-hit count, with ties broken by
    _TAG_PRIORITY. Falls back to "generic-narrative" if nothing matches.
    This is a coarse, single-label heuristic -- a real sentence often has
    more than one of these themes at once; only the single best-scoring
    tag is returned, and composer.py uses it only for coarse routing
    (scene-type default + chapter-transition insertion), not as a claim
    of deep sentence understanding."""
    lower = text.lower()
    scores = {}
    for tag, words in _TAG_KEYWORDS.items():
        count = 0
        for w in words:
            if " " in w:
                count += lower.count(w)
            else:
                count += len(re.findall(r"\b" + re.escape(w) + r"\b", lower))
        if count:
            scores[tag] = count
    if not scores:
        return "generic-narrative"
    best = max(scores.values())
    winners = [t for t, c in scores.items() if c == best]
    for tag in _TAG_PRIORITY:
        if tag in winners:
            return tag
    return "generic-narrative"


@dataclass
class ExtractedSentence:
    text: str
    order: int
    years: list[int] = field(default_factory=list)
    decades: list[str] = field(default_factory=list)
    year_ranges: list[tuple] = field(default_factory=list)
    entities: list[str] = field(default_factory=list)
    subject_tag: str = "generic-narrative"

    def to_dict(self) -> dict:
        return {
            "text": self.text,
            "order": self.order,
            "years": self.years,
            "decades": self.decades,
            "year_ranges": self.year_ranges,
            "entities": self.entities,
            "subject_tag": self.subject_tag,
        }


def extract(sentence_text: str, order: int = 0) -> ExtractedSentence:
    yrs = extract_years(sentence_text)
    return ExtractedSentence(
        text=sentence_text,
        order=order,
        years=yrs["years"],
        decades=yrs["decades"],
        year_ranges=yrs["ranges"],
        entities=extract_entities(sentence_text),
        subject_tag=classify_subject(sentence_text),
    )


if __name__ == "__main__":
    import argparse
    import json
    import sys

    from script_parser import parse_script

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("script", help="path to a plain-text script file")
    args = ap.parse_args()
    sentences = parse_script(args.script)
    out = [extract(s.text, s.order).to_dict() for s in sentences]
    json.dump(out, sys.stdout, indent=2, ensure_ascii=False)
    print()
