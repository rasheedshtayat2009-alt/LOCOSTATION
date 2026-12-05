#!/usr/bin/env python3
"""llm_assist.py -- OPTIONAL, non-default LLM-assisted entity/subject-tag
enhancement for the Intelligent Documentary Director.

This module is only ever consulted when the caller (composer.py) is run
with `--use-llm` AND the `ANTHROPIC_API_KEY` environment variable is set.
It is purely an enhancement layer over entity_extractor.py's deterministic
regex/keyword heuristic -- it is NEVER a hard dependency, and asset
matching / timing are deliberately NOT touched by this module (those stay
grounded in real local data per the project's standing rule against
fabricating or AI-guessing anything that must be factually/technically
accurate).

Every call here is wrapped by the caller in a try/except that falls back
to the deterministic path on ANY failure (missing key, network error,
bad response shape, rejected model id, timeout, etc.) -- see
composer.py's `maybe_llm_extract()`. This module itself also degrades
gracefully (returns None) rather than raising, as a second line of
defense, but the hard guarantee lives in composer.py.
"""
from __future__ import annotations

import json
import os

PRIMARY_MODEL = "claude-sonnet-5-5"
FALLBACK_MODEL = "claude-sonnet-4-5"

_PROMPT_TEMPLATE = """You are assisting a deterministic documentary-scene-planning pipeline.
Given one sentence of narration from a railway-history documentary script, extract:
  - "entities": a short list of proper-noun phrases (locomotive names/classes, manufacturers,
    railroads, people, specific place names) actually present in the sentence text
  - "years": a list of integer years explicitly mentioned (4-digit years only; convert a decade
    reference like "1930s" to 1930)
  - "subject_tag": exactly one of "engineering/mechanical", "geography/route", "people/labor",
    "chronology/history", "statistics/comparison", "generic-narrative" -- whichever best
    describes the sentence's main subject

Respond with ONLY a JSON object with keys "entities", "years", "subject_tag". No prose, no
markdown fences.

Sentence: {sentence}
"""

_ALLOWED_TAGS = {
    "engineering/mechanical", "geography/route", "people/labor",
    "chronology/history", "statistics/comparison", "generic-narrative",
}


def llm_extract(sentence_text: str, log=print) -> "dict | None":
    """Returns {"entities": [...], "years": [...], "subject_tag": "..."} or
    None if the API key is unset, the package is missing, the call fails,
    or the response can't be parsed into the expected shape. Never raises."""
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return None

    try:
        import anthropic
    except ImportError:
        log("[llm_assist] 'anthropic' package not installed -- skipping LLM path")
        return None

    client = anthropic.Anthropic(api_key=api_key)
    prompt = _PROMPT_TEMPLATE.format(sentence=sentence_text)

    last_err = None
    for model in (PRIMARY_MODEL, FALLBACK_MODEL):
        try:
            resp = client.messages.create(
                model=model,
                max_tokens=300,
                messages=[{"role": "user", "content": prompt}],
            )
            text = "".join(
                block.text for block in resp.content if getattr(block, "type", None) == "text"
            ).strip()
            # strip accidental markdown fences defensively
            if text.startswith("```"):
                text = text.strip("`")
                if text.lower().startswith("json"):
                    text = text[4:]
            data = json.loads(text)
            tag = data.get("subject_tag")
            if tag not in _ALLOWED_TAGS:
                tag = "generic-narrative"
            return {
                "entities": [str(e) for e in data.get("entities", []) if isinstance(e, (str,))],
                "years": [int(y) for y in data.get("years", []) if isinstance(y, (int, float))],
                "subject_tag": tag,
            }
        except Exception as e:  # noqa: BLE001 -- intentionally broad: any failure must fall back
            last_err = e
            log(f"[llm_assist] model {model!r} failed ({e!r}); trying next fallback if any")
            continue

    log(f"[llm_assist] all model attempts failed, last error: {last_err!r} -- falling back to "
        "deterministic entity_extractor path")
    return None
