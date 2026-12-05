#!/usr/bin/env python3
"""Self-test for railway_entities.py, run against REAL committed manifest
data (projects/steam-to-diesel-demo/research/asset_manifest.json) wherever
possible, plus the user's own explicitly-named failure-mode examples from
the Dec 2026 improvement directive. Same discipline as
engine/research/verify_selftest.py: real assertions, not just "it runs."
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import railway_entities as rx  # noqa: E402

DEMO_MANIFEST = HERE.parent.parent / "projects" / "steam-to-diesel-demo" / "research" / "asset_manifest.json"


def _load_demo():
    records = json.loads(DEMO_MANIFEST.read_text())
    return {r["asset_id"]: r for r in records}


def main() -> int:
    failures = []

    def check(label, cond):
        print(("PASS" if cond else "FAIL") + f": {label}")
        if not cond:
            failures.append(label)

    # --- extract_structured_entities: categorization + overlap resolution ---
    ents = {e.canonical: e.category for e in rx.extract_structured_entities(
        "The Santa Fe EMD SD40-2, built by General Motors, used dynamic braking and an air brake system.")}
    check("'SD40-2' is categorized as locomotive_class, not duplicated as 'SD40'",
          ents.get("sd40-2") == "locomotive_class" and "sd40" not in ents)
    check("'Santa Fe' is categorized as railroad", ents.get("santa fe") == "railroad")
    check("'air brake' is categorized as component", ents.get("air brake") == "component")

    ents2 = {e.canonical: e.category for e in rx.extract_structured_entities(
        "Union Pacific Big Boy locomotives were the largest steam engines ever built.")}
    check("'Union Pacific' claims its text span so embedded 'Pacific' isn't also reported as a "
          "locomotive_class wheel-arrangement nickname",
          ents2.get("union pacific") == "railroad" and "pacific" not in ents2)
    check("'Big Boy' is still categorized as locomotive_class", ents2.get("big boy") == "locomotive_class")

    # --- classify_identification / is_acceptable_for_strict_entity against REAL demo data ---
    demo = _load_demo()

    r = rx.is_acceptable_for_strict_entity("EMD FT", "locomotive_class", demo["loc:fsac.1a34711"])
    check("real exact match: 'EMD FT' against the real loc:fsac.1a34711 record -> tier=exact, acceptable",
          r["tier"] == "exact" and r["acceptable"] is True)

    r = rx.is_acceptable_for_strict_entity("EMD FT", "locomotive_class",
                                            demo["ia:passenger_train/passenger_train.mp4"])
    check("directive example (unnamed diesel must not become an exact match): 'EMD FT' against the "
          "real passenger_train record (whose own subject says 'model/railroad not named in the "
          "film') -> tier=uncertain, NOT acceptable",
          r["tier"] == "uncertain" and r["acceptable"] is False)

    r = rx.is_acceptable_for_strict_entity("Big Boy", "locomotive_class", demo["ia:CEP515"])
    check("directive example ('UP Big Boy must not become generic steam'): 'Big Boy' against a "
          "generic unidentified steam-locomotive record -> tier=uncertain, NOT acceptable",
          r["tier"] == "uncertain" and r["acceptable"] is False)

    r = rx.is_acceptable_for_strict_entity("air brake", "component", demo["ia:CEP515"])
    check("directive example ('air-brake explanation must not use unrelated wheel footage only'): "
          "'air brake' against a record with no component mention -> tier=uncertain, NOT acceptable",
          r["tier"] == "uncertain" and r["acceptable"] is False)

    # --- regression: subject-field editorial context must never leak into verification ---
    r = rx.is_acceptable_for_strict_entity("Northern", "wheel_arrangement", demo["loc:fsac.1a34807"])
    check("regression: the real loc:fsac.1a34807 record's own `subject` text explains C&NW's 'H "
          "class' was 'a 4-8-4 Northern type (general railfan knowledge, not stated in this "
          "particular caption)' -- classify_identification must NOT read that editorial context "
          "back in as if the source itself said 'Northern' -> tier=uncertain",
          r["tier"] == "uncertain")
    r2 = rx.is_acceptable_for_strict_entity("H class", "locomotive_class", demo["loc:fsac.1a34807"])
    check("same record's real literal title text DOES say '\"H\" class locomotive' -> tier=exact",
          r2["tier"] == "exact" and r2["acceptable"] is True)

    # --- illustrative tier: deliberate+disclosed vs undisclosed substitution ---
    disclosed = {"title": "Generic EMD F-unit, model not specified", "notes": "",
                 "reconstruction_status": "illustrative_substitute",
                 "reason_for_selection": "No exact SD40-2 photo found with usable license; disclosed stand-in."}
    r = rx.is_acceptable_for_strict_entity("SD40-2", "locomotive_class", disclosed)
    check("a disclosed illustrative substitute (reconstruction_status set AND reason_for_selection "
          "present) -> tier=illustrative, acceptable",
          r["tier"] == "illustrative" and r["acceptable"] is True)

    undisclosed = dict(disclosed)
    undisclosed.pop("reason_for_selection")
    r = rx.is_acceptable_for_strict_entity("SD40-2", "locomotive_class", undisclosed)
    check("an undisclosed substitution (reconstruction_status set but NO reason_for_selection) must "
          "NOT be silently accepted -> acceptable=False even though tier=illustrative",
          r["tier"] == "illustrative" and r["acceptable"] is False)

    # --- non-strict categories always pass (railroad/wheel_arrangement/era context is weaker) ---
    r = rx.is_acceptable_for_strict_entity("Big Boy", "wheel_arrangement", demo["ia:CEP515"])
    check("a non-STRICT category (wheel_arrangement here, used only for this test) always passes "
          "the policy gate regardless of tier",
          r["acceptable"] is True)

    print()
    if failures:
        print(f"{len(failures)} FAILURE(S): " + "; ".join(failures))
        return 1
    print("ALL SELF-TESTS PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
