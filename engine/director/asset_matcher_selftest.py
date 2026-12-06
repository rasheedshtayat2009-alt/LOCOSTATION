#!/usr/bin/env python3
"""Real, runnable test cases for asset_matcher.py -- not pytest, just plain
assertions with printed output. Run with:

    python3 -m director.asset_matcher_selftest
"""
from __future__ import annotations

import random

from .asset_matcher import match_asset, score_asset


def main() -> None:
    print("=== tie-break determinism: a genuine multi-way score tie must pick the "
          "SAME winner regardless of manifest list order ===")
    # Real-world shape of the bug found while building Task #29's video-segment
    # tooling: three assets about steam-locomotive servicing/water-stops all
    # scored identically against this sentence, and match_asset() previously
    # kept whichever one happened to appear FIRST in the manifest list -- so an
    # unrelated edit elsewhere in the manifest (e.g. append_record() moving a
    # record to the end of the file) silently changed the Director's scene
    # choice for a totally different scene.
    text = ("Steam locomotives were powerful, but a steam engine's output fell "
            "off as it worked, needed frequent stops for water and fuel, and "
            "required a roundhouse crew to inspect and service it after nearly "
            "every run.")
    a = {"asset_id": "ia:nps-video-grca-grand-canyon-railway-steam-doubleheader-legacy-minute",
         "title": "Grand Canyon Railway Steam Doubleheader (Legacy Minute) (Grand Canyon National Park, NPS video)",
         "subject": "National Park Service 'Legacy Minute' video of a steam locomotive doubleheader on the "
                     "Grand Canyon Railway"}
    b = {"asset_id": "loc:fsac.1a34711",
         "title": "Washing one of the Santa Fe R.R. 54 hundred horse power diesel freight locomotives in the "
                   "roundhouse, Argentine, Kansas. Argentine yard is at Kansas City, Kansas",
         "subject": "EMD FT diesel-electric freight locomotives (A-B-B-A 4-unit set, 5,400 hp total -- 'Santa Fe "
                     "R.R. 54 hundred horse power diesel freight locomotives') being washed in the roundhouse at "
                     "the Santa Fe's Argentine Yard, Kansas City, Kansas, March 1943. Photographer Jack Delano, "
                     "FSA/OWI collection, call no. LC-USW36-650."}
    c = {"asset_id": "loc:fsac.1a34807",
         "title": "Mrs. Viola Sievers, one of the wipers at the roundhouse giving a giant \"H\" class locomotive "
                   "a bath of live steam, Clinton, Iowa. Mrs. Sievers is the sole support of her mother and has "
                   "a son-in-law in the Army",
         "subject": "Chicago and North Western Railway steam locomotive, named in the source caption as one of "
                     "the railroad's 'giant H class locomotives' (C&NW's class H was a 4-8-4 'Northern' type; the "
                     "wheel arrangement itself is general railfan knowledge, not stated in this particular "
                     "caption). Mrs. Viola Sievers, a wiper, giving the locomotive a bath of live steam in the "
                     "roundhouse at Clinton, Iowa, April 1943. Photographer Jack Delano, FSA/OWI collection."}
    base = [a, b, c]

    scores = {rec["asset_id"]: score_asset(text, [], rec).score for rec in base}
    tied = {aid for aid, s in scores.items() if s == max(scores.values())}
    assert len(tied) >= 2, f"test fixture must produce a genuine tie to be meaningful, got scores={scores}"

    orderings = [base, list(reversed(base)), [b, c, a], [c, a, b]]
    random.seed(7)
    shuffled = base[:]
    random.shuffle(shuffled)
    orderings.append(shuffled)

    winners = set()
    for order in orderings:
        m = match_asset(text, [], order)
        winners.add(m.asset["asset_id"] if m else None)
    assert len(winners) == 1, f"winner must be identical across every manifest ordering, got {winners}"
    print(f"PASS: all {len(orderings)} orderings of a {len(tied)}-way score tie "
          f"({sorted(tied)}) picked the same winner: {winners.pop()!r}.\n")

    print("=== tie-break is NOT just \"first in the dict\": picking the alphabetically-"
          "first asset_id must win even when it's NOT first in the list ===")
    # 'a' < 'b' < 'c' alphabetically but we deliberately start the list with 'c'.
    m = match_asset(text, [], [c, b, a])
    assert m is not None
    assert m.asset["asset_id"] == min(tied), \
        f"expected the alphabetically-lowest tied asset_id {min(tied)!r} to win, got {m.asset['asset_id']!r}"
    print(f"PASS: winner is {m.asset['asset_id']!r}, the alphabetically-lowest tied asset_id.\n")

    print("=== a genuinely higher score still wins outright (tie-break never overrides a real score diff) ===")
    strong = {"asset_id": "zz:not-alphabetically-first-but-scores-highest",
              "title": "Steam locomotive roundhouse crew water fuel stop inspect service run engine",
              "subject": "steam locomotive roundhouse crew water fuel stop inspect service run engine powerful"}
    m2 = match_asset(text, [], [strong, a, b, c])
    assert m2 is not None and m2.asset["asset_id"] == strong["asset_id"], \
        f"a strictly higher score must win regardless of asset_id, got {m2.asset['asset_id'] if m2 else None!r}"
    print(f"PASS: {strong['asset_id']!r} (highest score) wins over the tied, alphabetically-earlier candidates.\n")

    print("ALL SELF-TESTS PASSED.")


if __name__ == "__main__":
    main()
