#!/usr/bin/env python3
"""auto_correct.py -- bounded automatic error-correction for a project's
scene_plan.json, run BEFORE the (potentially expensive) final render.

HONESTY / SAFETY SCOPE (deliberately narrow): this NEVER invents, swaps, or
substitutes an asset, and it NEVER touches anything licensing/identification/
historical-accuracy-related -- those categories are exactly what this
project's standing rule says must never be auto-"fixed" by guessing; a
licensing or identification failure stays a human-review item, full stop.
This module only corrects two categories of MECHANICAL, metadata-level
defect that scene_plan_checks.py can already detect and that have one
unambiguous, safe fix:

  1. TEXT OVERFLOW (scene_plan_checks.probe_scene_text_overflow): a scene's
     on-screen text (caption/title/label/description/... params) renders
     outside the safe frame. Fix: shorten the offending text param(s) via
     composer.py's own truncate() helper (same ellipsis convention already
     used everywhere else in this pipeline), in a few bounded, increasingly
     aggressive steps, re-probing THAT ONE SCENE after each step and
     stopping the moment it passes.

  2. MISSING ASSET FILE (scene_plan_checks.check_missing_assets_structured):
     a scene references an asset_id/local_cache_path that no longer
     resolves to a real file on disk (e.g. a stale scene_plan.json pointing
     at a since-deleted cache file, or a manifest edited after the plan was
     generated). Fix: NEVER substitutes a different real asset -- that
     would be exactly the silent-substitution failure mode this project's
     rules forbid, and picking a replacement asset would require re-running
     the full strict-identification gate, which this module deliberately
     does not attempt to second-guess. Instead this falls that one scene
     back to the SAME honest, always-renderable code-drawn scene type
     composer.py itself already uses whenever no asset matches at all
     (historical-reconstruction / mechanical-cutaway / etc., chosen by the
     real scene_selector.select_scene_type() with matched_asset_type=None
     -- not a new, separate fallback rule), with an explicit note appended
     to verification_status recording that this was an automatic
     correction and why.

BOUNDED MEANS BOUNDED: at most --max-attempts total correction passes over
the WHOLE plan (default 3); within that, each scene's text-overflow fix is
itself capped at a fixed, small list of truncation lengths. If issues
remain after the budget is exhausted, this STOPS and reports them as
still-failing -- it never loops forever, and it never claims a fix
succeeded without re-running the real check that found the problem in the
first place and seeing it pass.

SCOPE NOTE: this operates on scene_plan.json before rendering, not as a
post-render "re-render just the broken segment" loop -- a correction here
costs a few seconds of headless-browser probing per scene, not a video
encode. Correcting a defect only visible in a finished render (by
re-rendering just that one corrected segment rather than the whole video)
is a natural next step, named honestly here as NOT built in this round,
rather than silently assumed covered by this module's name.

Usage:
  python3 auto_correct.py --scene-plan P.json --asset-manifest M.json \\
      --project-root DIR [--out CORRECTED.json] [--max-attempts 3] [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from scene_plan_checks import (  # noqa: E402
    load_json, check_missing_assets_structured, probe_scene_text_overflow, _manifest_assets,
)

DIRECTOR_DIR = (HERE.parent / "director").resolve()
sys.path.insert(0, str(DIRECTOR_DIR))
from entity_extractor import extract  # noqa: E402
from scene_selector import select_scene_type  # noqa: E402
from composer import truncate, _build_params  # noqa: E402

# Params this module is willing to shorten for a text-overflow fix. Deliberately a fixed,
# explicit allowlist (not "every string param") so this never touches something that isn't
# actually on-screen prose, e.g. imagePath/videoPath (handled separately, never auto-shortened).
TEXT_PARAM_KEYS = ("caption", "title", "label", "description", "headline", "subtitle")
# Bounded, explicit, decreasing truncation lengths to try, per scene, for a text-overflow fix.
TRUNCATION_LADDER = (55, 45, 35, 25, 18)
DEFAULT_MAX_ATTEMPTS = 3


def _find_scene(scene_plan: dict, scene_id: str) -> "dict | None":
    for scene in scene_plan.get("scenes", []):
        if scene.get("id") == scene_id:
            return scene
    return None


def correct_missing_asset(scene_plan: dict, failure: dict, project_root: str) -> "str | None":
    """Falls `failure["scene_id"]`'s scene back to the honest no-asset scene
    type (never a different real asset -- see module docstring). Mutates
    `scene_plan` in place. Returns a human-readable note on success, or None
    if the scene couldn't be found (shouldn't happen -- defensive only)."""
    scene = _find_scene(scene_plan, failure["scene_id"])
    if scene is None:
        return None
    text = scene.get("narration_text", "")
    duration = (scene.get("params") or {}).get("duration", 1.0)
    extracted = extract(text, 0)
    choice = select_scene_type(extracted, duration, None)  # None: never re-guess a replacement asset
    clips_cache_dir = Path(project_root).resolve() / "director_cache" / "clips"
    params, assets = _build_params(choice.scene_type, extracted, duration, None, {}, clips_cache_dir)
    old_type = scene.get("type")
    note = (f"AUTO-CORRECTED (Task #33): original asset reference failed QC ({failure['kind']}: "
            f"{failure['line']}) -- fell back from `{old_type}` to the honest code-drawn "
            f"`{choice.scene_type}` scene type ({choice.reason}), NOT a replacement asset.")
    scene["type"] = choice.scene_type
    scene["params"] = params
    scene["assets"] = assets
    scene["verification_status"] = str(scene.get("verification_status", "")) + "; " + note
    return note


def correct_text_overflow(scene_plan: dict, scene_id: str, project_root: str) -> "tuple[bool, str]":
    """Bounded, ladder-stepped shortening of every TEXT_PARAM_KEYS string
    param on one scene, re-probing after each step via the SAME real
    headless-browser check scene_plan_checks.py itself uses (not a
    heuristic character-count guess at whether it will fit). Mutates
    `scene_plan` in place. Returns (fixed: bool, note: str)."""
    scene = _find_scene(scene_plan, scene_id)
    if scene is None:
        return False, f"scene `{scene_id}` not found (internal error)"
    params = scene.get("params") or {}
    original = {k: params[k] for k in TEXT_PARAM_KEYS if isinstance(params.get(k), str)}
    if not original:
        return False, (f"scene `{scene_id}` has no shortenable text param among {TEXT_PARAM_KEYS} -- "
                        f"this overflow is not auto-fixable by this module (likely a layout issue in "
                        f"the scene type itself, not a text-length issue)")

    for max_len in TRUNCATION_LADDER:
        changed = False
        for key, val in original.items():
            new_val = truncate(val, max_len)
            if new_val != params.get(key):
                params[key] = new_val
                changed = True
        if not changed:
            continue  # already this short or shorter -- no point re-probing an identical scene
        result = probe_scene_text_overflow(scene, project_root)
        if result["checked"] and not result["overflow"]:
            note = (f"AUTO-CORRECTED (Task #33): shortened text param(s) {list(original.keys())} to "
                     f"max {max_len} chars to fix a text-overflow QC failure; re-probed and confirmed "
                     f"the fix (no overflow boxes at max_len={max_len}).")
            scene["verification_status"] = str(scene.get("verification_status", "")) + "; " + note
            return True, note
    # Exhausted the ladder -- restore the shortest attempt's params (already in `params`, the
    # mutation is left in place since it's strictly shorter/safer than the original, but honestly
    # reported as NOT fixed) and report failure rather than silently claiming success.
    return False, (f"scene `{scene_id}`: text overflow persisted even after shortening "
                    f"{list(original.keys())} down to {TRUNCATION_LADDER[-1]} chars -- NOT auto-"
                    f"fixable by this module; likely a genuine layout issue in the scene type itself "
                    f"(e.g. a fixed-position element, not the text length) that needs manual review")


def run_auto_correct(scene_plan: dict, manifest, project_root: str, max_attempts: int = DEFAULT_MAX_ATTEMPTS):
    """Runs up to `max_attempts` bounded passes over the whole plan. Each
    pass: find every current missing-asset / text-overflow failure, apply
    the one safe fix for each, then loop (a fix is scene-local and normally
    resolves in one pass; the outer bound exists so this can never loop
    forever even if a fix were to somehow leave a check still failing).
    Returns a report dict: {"attempts_used", "corrected": [...], "still_failing": [...]}."""
    corrected = []
    still_failing = []
    for attempt in range(1, max_attempts + 1):
        missing = check_missing_assets_structured(scene_plan, manifest, project_root)
        any_action = False
        # A scene can have more than one missing-asset failure at once (e.g. both an unknown
        # asset_id AND a dangling imagePath) -- correct it once per pass, not once per failure,
        # since the SAME fallback (drop to the honest no-asset scene type) resolves all of them
        # together; a second pass's fresh check confirms nothing was missed.
        seen_scene_ids = set()
        for failure in missing:
            sid = failure["scene_id"]
            if sid in seen_scene_ids:
                continue
            seen_scene_ids.add(sid)
            note = correct_missing_asset(scene_plan, failure, project_root)
            if note:
                corrected.append({"attempt": attempt, "scene_id": sid,
                                   "category": "missing_asset", "note": note})
                any_action = True
            else:
                still_failing.append({"attempt": attempt, "scene_id": sid,
                                       "category": "missing_asset", "reason": "scene not found"})

        overflow_scene_ids = []
        for scene in scene_plan.get("scenes", []):
            result = probe_scene_text_overflow(scene, project_root)
            if result["checked"] and result["overflow"]:
                overflow_scene_ids.append(scene.get("id"))
        for sid in overflow_scene_ids:
            fixed, note = correct_text_overflow(scene_plan, sid, project_root)
            any_action = True
            if fixed:
                corrected.append({"attempt": attempt, "scene_id": sid, "category": "text_overflow", "note": note})
            else:
                still_failing.append({"attempt": attempt, "scene_id": sid, "category": "text_overflow",
                                       "reason": note})

        if not any_action:
            break  # nothing left to correct -- stop early, don't burn the rest of the budget

    # Final verification pass: re-run both checks fresh against the (possibly corrected) plan, so
    # the report's "still_failing" reflects REALITY after every correction, not just the last
    # attempt's own view mid-loop.
    final_missing = check_missing_assets_structured(scene_plan, manifest, project_root)
    final_overflow = [s.get("id") for s in scene_plan.get("scenes", [])
                       if (r := probe_scene_text_overflow(s, project_root))["checked"] and r["overflow"]]
    return {
        "attempts_used": attempt,
        "corrected": corrected,
        "still_failing_after_all_attempts": {
            "missing_assets": final_missing,
            "text_overflow_scene_ids": final_overflow,
        },
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scene-plan", required=True)
    ap.add_argument("--asset-manifest", required=True)
    ap.add_argument("--project-root", default=".")
    ap.add_argument("--out", default=None, help="write the corrected scene_plan.json here "
                                                  "(default: overwrite --scene-plan in place)")
    ap.add_argument("--max-attempts", type=int, default=DEFAULT_MAX_ATTEMPTS)
    ap.add_argument("--dry-run", action="store_true", help="report what would be corrected, write nothing")
    args = ap.parse_args()

    scene_plan = load_json(args.scene_plan)
    manifest = load_json(args.asset_manifest)

    report = run_auto_correct(scene_plan, manifest, args.project_root, args.max_attempts)

    print(f"[auto_correct] {len(report['corrected'])} correction(s) applied over "
          f"{report['attempts_used']} attempt(s):")
    for c in report["corrected"]:
        print(f"  - [{c['category']}] scene `{c['scene_id']}` (attempt {c['attempt']}): {c['note']}")

    still = report["still_failing_after_all_attempts"]
    any_still_failing = bool(still["missing_assets"]) or bool(still["text_overflow_scene_ids"])
    if any_still_failing:
        print("[auto_correct] STILL FAILING after all attempts (not auto-fixable by this module -- "
              "needs manual review):", file=sys.stderr)
        for f in still["missing_assets"]:
            print(f"  - [missing_asset] {f['line']}", file=sys.stderr)
        for sid in still["text_overflow_scene_ids"]:
            print(f"  - [text_overflow] scene `{sid}` still overflows", file=sys.stderr)

    if not args.dry_run:
        out_path = args.out or args.scene_plan
        with open(out_path, "w", encoding="utf-8") as fh:
            json.dump(scene_plan, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        print(f"[auto_correct] wrote {out_path}", file=sys.stderr)
    else:
        print("[auto_correct] --dry-run: nothing written", file=sys.stderr)

    sys.exit(1 if any_still_failing else 0)


if __name__ == "__main__":
    main()
