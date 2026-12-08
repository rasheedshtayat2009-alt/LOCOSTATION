#!/usr/bin/env python3
"""script_parser.py -- split a plain-text script into an ordered list of
sentences for the Intelligent Documentary Director.

Why this exists / the one thing it must get right
---------------------------------------------------
Downstream, each sentence here gets matched 1:1 against the `sentences`
field of a forced-alignment JSON produced by `engine/alignment/align.py`
(see that module's `split_sentences()`), which carries the *exact* sentence
text aeneas aligned timing to. If this parser split sentences differently
(different whitespace collapsing, different punctuation handling, merging
or splitting differently), the text wouldn't line up and timing would be
silently wrong for every downstream scene.

So: `split_sentences()` below is intentionally byte-for-byte the same
algorithm as `align.py`'s `split_sentences()` -- regex `[^.!?]+[.!?]*`,
then `.strip()`. This is duplicated here (not imported from align.py)
deliberately, so the Director has no hard import dependency on the
alignment module's internals; but if align.py's splitting logic ever
changes, this must change with it or the text-matching in composer.py
will start failing to find alignment timing for sentences.

What this does NOT do
----------------------
- No paragraph detection (railway documentary scripts in this project are
  one flat run of sentences; there is no paragraph marker convention to
  key off).
- No clause-level splitting, no handling of ellipses/abbreviations like
  "U.S." or "Mr." as *not* sentence boundaries -- "Mr. Smith" splits into
  two "sentences" here, exactly as it does in align.py. This is a known,
  shared limitation, not something fixed here while left broken there
  (fixing it in only one place would break the 1:1 text match).
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class ParsedSentence:
    text: str
    order: int


def split_sentences(text: str) -> list[str]:
    """Identical algorithm to align.py's split_sentences(): naive regex
    split on [.!?] boundaries, punctuation kept, whitespace stripped.
    Deliberately duplicated here -- see module docstring."""
    raw = re.findall(r"[^.!?]+[.!?]*", text)
    return [s.strip() for s in raw if s.strip()]


def parse_script(script_path: str) -> list[ParsedSentence]:
    """Read a plain-text script file and return ordered ParsedSentence
    records. `order` is a 0-based index matching the sentence's position
    in both this list and (expected to be) the alignment JSON's
    `sentences` list, since both use the same splitting algorithm over
    the same input text."""
    with open(script_path, "r", encoding="utf-8") as fh:
        text = fh.read()
    return [ParsedSentence(text=s, order=i) for i, s in enumerate(split_sentences(text))]


def parse_script_text(text: str) -> list[ParsedSentence]:
    """Same as parse_script() but takes the script text directly."""
    return [ParsedSentence(text=s, order=i) for i, s in enumerate(split_sentences(text))]


if __name__ == "__main__":
    import argparse
    import json
    import sys

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("script", help="path to a plain-text script file")
    args = ap.parse_args()
    sentences = parse_script(args.script)
    json.dump(
        [{"text": s.text, "order": s.order} for s in sentences],
        sys.stdout,
        indent=2,
        ensure_ascii=False,
    )
    print()
