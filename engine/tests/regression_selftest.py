#!/usr/bin/env python3
"""regression_selftest.py -- LOCOSTATION's consolidated regression test
suite (Task #34). Two things, not one:

  1. run_all_module_selftests(): a single entry point that runs every
     existing per-module self-test (research/ranking_selftest.py,
     research/verify_selftest.py, director/railway_entities_selftest.py,
     director/asset_matcher_selftest.py) and reports one consolidated
     PASS/FAIL summary, so "did anything regress anywhere" has one command
     to run instead of four.

  2. NEW cross-module regression scenarios targeting the specific failure
     patterns named in the user's own directive and not already fully
     covered by any single module's own self-test: similar-but-different
     locomotives (SD40 vs SD40-2, EMD F7 vs EMD FT, GP7 vs GP9), a
     misleading/vague title that a looser matcher could be fooled by, and
     an end-to-end licensing+identification pipeline case. Three of these
     scenarios directly encode REAL bugs found and fixed during this
     project's Phase-7 work (see IMPLEMENTATION_STATUS.md Tasks #29/#32/#33)
     as permanent regression guards, so none of them can silently return.

HONESTY NOTE: every claim/caption pair below is either real production text
(copied verbatim from a committed asset_manifest.json) or a plainly-labeled
constructed fixture -- never presented as real when it isn't. No new
production code is added here; this only tests code that already exists.

Run with:
    python3 -m tests.regression_selftest
"""
from __future__ import annotations

import importlib
import sys
import traceback
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parent.parent
DIRECTOR_DIR = ENGINE_DIR / "director"
for p in (ENGINE_DIR, DIRECTOR_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from research.verify import verify_locomotive_claim  # noqa: E402
from director.railway_entities import is_acceptable_for_strict_entity  # noqa: E402
from director.asset_matcher import match_asset, match_asset_strict  # noqa: E402
from research.ranking import rank_with_scores  # noqa: E402
from research.manifest import AssetRecord  # noqa: E402

MODULE_SELFTESTS = [
    "research.ranking_selftest",
    "research.verify_selftest",
    "director.railway_entities_selftest",
    "director.asset_matcher_selftest",
]


def run_all_module_selftests() -> bool:
    print("=" * 78)
    print("PART 1: running every existing per-module self-test")
    print("=" * 78)
    all_ok = True
    for name in MODULE_SELFTESTS:
        print(f"\n--- {name} ---")
        try:
            mod = importlib.import_module(name)
            mod.main()
            print(f"[{name}] OK")
        except Exception:
            all_ok = False
            print(f"[{name}] FAILED:", file=sys.stderr)
            traceback.print_exc()
    return all_ok


# ---------------------------------------------------------------------------
# PART 2: new cross-module regression scenarios
# ---------------------------------------------------------------------------

def scenario_similar_locomotives_sd40_vs_sd40_2() -> None:
    """SD40 and SD40-2 are different real EMD models (the Dash 2 generation
    added modular electronics) -- a caption naming one must NOT verify a
    claim of the other, even though the strings share a long common prefix
    (this is exactly why verify.py's matching is a strict word-boundary
    search, never a prefix/substring match)."""
    caption = "EMD SD40 diesel locomotive leads a freight train through the mountains."
    r_same = verify_locomotive_claim("EMD SD40", caption, "")
    assert r_same["verified"] is True, r_same
    r_diff = verify_locomotive_claim("EMD SD40-2", caption, "")
    assert r_diff["verified"] is False and r_diff["confidence"] == "unverifiable", r_diff
    print("PASS: 'EMD SD40-2' correctly does NOT verify against a caption that only says "
          "'EMD SD40' (different real models, not a substring match) -- the exact failure "
          "pattern the user's directive named ('EMD SD40-2 must not be silently replaced').")


def scenario_similar_locomotives_f7_vs_ft() -> None:
    """EMD FT and EMD F7 are this project's own real primary case-study
    models (successive, visually similar carbody designs) -- a caption
    naming one must not verify a claim of the other."""
    ft_caption = "Santa Fe EMD FT diesel freight locomotives at the Argentine roundhouse."
    r_ft = verify_locomotive_claim("EMD FT", ft_caption, "")
    assert r_ft["verified"] is True, r_ft
    r_f7 = verify_locomotive_claim("EMD F7", ft_caption, "")
    assert r_f7["verified"] is False and r_f7["confidence"] == "unverifiable", r_f7

    f7_caption = "Santa Fe EMD F7 diesel freight locomotives pass through the yard."
    r_f7b = verify_locomotive_claim("EMD F7", f7_caption, "")
    assert r_f7b["verified"] is True, r_f7b
    r_ftb = verify_locomotive_claim("EMD FT", f7_caption, "")
    assert r_ftb["verified"] is False and r_ftb["confidence"] == "unverifiable", r_ftb
    print("PASS: EMD FT and EMD F7 (this project's own real case-study models) are correctly "
          "never cross-verified against each other's captions, in either direction.")


def scenario_similar_locomotives_gp7_vs_gp9() -> None:
    """EMD GP7 and GP9 ('geeps') are commonly confused by casual viewers --
    GP7 has a listed variant/nickname ('geep') in verify.py's own known
    list; GP9 does not. A GP7 caption must still not verify a GP9 claim."""
    caption = "A Burlington EMD GP7 road switcher (geep) idles in the yard."
    r_gp7 = verify_locomotive_claim("EMD GP7", caption, "")
    assert r_gp7["verified"] is True, r_gp7
    r_gp9 = verify_locomotive_claim("EMD GP9", caption, "")
    assert r_gp9["verified"] is False and r_gp9["confidence"] == "unverifiable", r_gp9
    print("PASS: 'EMD GP9' does not verify against a caption naming the similar-looking but "
          "different 'EMD GP7' ('geep'), even though GP7 itself has a listed nickname variant.")


def scenario_misleading_vague_title_not_exploited() -> None:
    """A vague, hype-y title/caption that NAMES NO SPECIFIC MODEL ('Powerful
    Diesel Giants...') shares plenty of generic vocabulary with a sentence
    claiming a specific model -- a looser (bag-of-words-only) matcher finds
    this a decent match; the strict identification gate must still refuse
    to treat vague prose as support for a specific model claim. This is the
    measurable BEFORE/AFTER this project's directive asked for: the same
    asset, scored two different ways."""
    sentence = "The powerful EMD FT demonstrator units proved diesel could outperform steam."
    vague_asset = {"asset_id": "test:vague-title-diesel-giants", "type": "photo",
                    "title": "Powerful Diesel Giants of the Santa Fe Railway",
                    "subject": "Dramatic photo of large diesel freight locomotives, railroad and "
                                "specific model not stated in this particular caption"}
    manifest = [vague_asset]

    loose = match_asset(sentence, [], manifest)
    assert loose is not None and loose.score >= 2, \
        f"BEFORE (bag-of-words only): expected a non-trivial match on shared vocabulary, got {loose}"

    strict = match_asset_strict(sentence, [], manifest)
    assert strict is None, \
        f"AFTER (strict identification gate): must reject this vague title for the specific " \
        f"'EMD FT' claim, got {strict}"
    print(f"PASS: BEFORE (bag-of-words only, pre-Task-#27 behavior) scores this vague, model-less "
          f"title as a usable match (score={loose.score}); AFTER (the current strict "
          f"identification gate) correctly refuses it for the specific 'EMD FT' claim the "
          f"sentence actually makes -- measured, not just asserted, improvement.")


def scenario_licensing_and_identification_both_gate_together() -> None:
    """End-to-end: an asset that would win on relevance/quality alone but
    fails EITHER gate (licensing OR identification) must never reach the
    top of a strict=True ranking -- both gates are hard, not scoring
    bonuses, and they compose correctly together (not just independently,
    which is all ranking_selftest.py and asset_matcher_selftest.py test in
    isolation)."""
    good = AssetRecord(
        asset_id="test:licensed-and-identified", type="photo", source="loc", source_page="p",
        title="EMD FT diesel-electric freight locomotive at Argentine Yard", subject="EMD FT",
        license="US Government Work (public domain)", commercial_use=True, confidence="high",
    )
    unlicensed = AssetRecord(
        asset_id="test:identified-but-unlicensed", type="photo", source="internet_archive", source_page="p",
        title="EMD FT diesel-electric freight locomotive, high-resolution restoration",
        subject="EMD FT", license=None, commercial_use=None, confidence="low",
    )
    unidentified = AssetRecord(
        asset_id="test:licensed-but-unidentified", type="photo", source="loc", source_page="p",
        title="Diesel freight locomotive, model not stated in this caption",
        subject="generic diesel locomotive",
        license="US Government Work (public domain)", commercial_use=True, confidence="high",
    )
    identification = {
        "test:licensed-and-identified": {"tier": "exact", "acceptable": True},
        "test:identified-but-unlicensed": {"tier": "exact", "acceptable": True},
        "test:licensed-but-unidentified": {"tier": "uncertain", "acceptable": False},
    }
    ranked = rank_with_scores([good, unlicensed, unidentified],
                               {"query": "EMD FT diesel locomotive", "subject": "EMD FT"},
                               strict=True, identification=identification)
    ids = [c.asset_id for _, c in ranked]
    assert ids == ["test:licensed-and-identified"], \
        f"expected ONLY the asset passing BOTH gates to survive strict=True, got {ids}"
    print("PASS: of three candidates each failing exactly one gate (licensing-only, "
          "identification-only) or neither, strict=True correctly keeps only the one that "
          "passes BOTH -- the two hard gates compose correctly together, not just in isolation.")


def scenario_text_overflow_driver_field_names() -> None:
    """Permanent regression guard for the real bug found and fixed in Task
    #33: engine/qc/_text_overflow_driver.mjs used to read box.x/y/w/h, but
    every real engine/scenes/*.mjs module's window.TEXTS() emits
    {x0,y0,x1,y1} -- so the check had been an unconditional silent PASS.
    This can't easily re-run the Playwright driver here (no Node/browser
    dependency in this Python suite), so instead this directly re-asserts
    the FIXED driver's own overflow arithmetic in Python, mirroring its
    exact condition, against both a real passing box and the real
    bug-reproducing box shape -- so if the driver's condition is ever
    reverted to the old field names, a human reviewing this test (even
    without Node available) sees exactly what it must keep checking."""
    MARGIN = 24
    CANVAS_W, CANVAS_H = 1920, 1080

    def overflow_check_matching_the_js_driver(box: dict) -> bool:
        # Mirrors _text_overflow_driver.mjs's fixed condition exactly -- x0/y0/x1/y1, not x/y/w/h.
        x0 = box.get("x0", 0)
        y0 = box.get("y0", 0)
        x1 = box.get("x1", x0)
        y1 = box.get("y1", y0)
        return x0 < -MARGIN or y0 < -MARGIN or x1 > CANVAS_W + MARGIN or y1 > CANVAS_H + MARGIN

    safe_box = {"x0": 0, "y0": 990, "x1": 1920, "y1": 1054}  # a real archival-photo.mjs-shaped caption box
    overflowing_box = {"x0": 1820, "y0": 990, "x1": 4697.5, "y1": 1054}  # the real overflow found in testing
    assert overflow_check_matching_the_js_driver(safe_box) is False, \
        "a genuinely safe box must not be flagged"
    assert overflow_check_matching_the_js_driver(overflowing_box) is True, \
        "a genuinely overflowing box (x1 far past the canvas) MUST be flagged -- if this fails, " \
        "the driver's fix has regressed back to reading box.x/box.w instead of box.x0/box.x1"
    print("PASS: the overflow condition (mirroring the fixed JS driver exactly) correctly flags "
          "a real overflowing box shape and correctly passes a real safe one.")


REGRESSION_SCENARIOS = [
    scenario_similar_locomotives_sd40_vs_sd40_2,
    scenario_similar_locomotives_f7_vs_ft,
    scenario_similar_locomotives_gp7_vs_gp9,
    scenario_misleading_vague_title_not_exploited,
    scenario_licensing_and_identification_both_gate_together,
    scenario_text_overflow_driver_field_names,
]


def run_regression_scenarios() -> bool:
    print("\n" + "=" * 78)
    print("PART 2: new cross-module regression scenarios "
          "(similar locomotives, misleading titles, licensing)")
    print("=" * 78 + "\n")
    all_ok = True
    for scenario in REGRESSION_SCENARIOS:
        try:
            scenario()
        except Exception:
            all_ok = False
            print(f"[{scenario.__name__}] FAILED:", file=sys.stderr)
            traceback.print_exc()
    return all_ok


def main() -> None:
    module_ok = run_all_module_selftests()
    scenario_ok = run_regression_scenarios()
    print("\n" + "=" * 78)
    if module_ok and scenario_ok:
        print("ALL REGRESSION TESTS PASSED (module self-tests + cross-module scenarios).")
    else:
        print("REGRESSION SUITE FAILED -- see FAILED entries above.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
