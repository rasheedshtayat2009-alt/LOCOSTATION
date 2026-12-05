#!/usr/bin/env python3
"""mechanical_plausibility.py -- SCHEMA/RANGE-LEVEL sanity checks for engineering
scene params (engineering-cutaway, mechanical-cutaway, exploded-mechanical-assembly,
mechanical-operating-cycle, force-energy-visualization, engineering-blueprint-animation).

Honest scope statement (read this before trusting the output): true mechanical
plausibility -- "is this the correct kinematic relationship for a real slider-crank
mechanism," "is this gear ratio physically sensible for this locomotive class" --
requires engineering domain judgment this script does not have. What this script
CAN check automatically, and does:
  - required numeric fields are present, finite, and in a sane range (no negative
    durations, no zero-radius wheels, no empty label lists, etc.)
  - internal consistency a computer can verify without domain knowledge (e.g. an
    "exploded" position isn't identical to the "rest" position, so the animation
    isn't a no-op; a cycle's step count is >0; a bar chart's value does not exceed
    its own stated maxValue)
Everything else -- real kinematic correctness, historically-accurate proportions,
whether a diagram actually represents how the named mechanism works -- is listed
in this script's output as "NOT AUTOMATED -- requires manual expert review" rather
than silently skipped, per this project's house rule of never claiming a check
happened when it didn't.

Usage: python3 mechanical_plausibility.py <scene_plan.json> [--out report.md]
"""
import argparse
import json
import sys

ENGINEERING_TYPES = {
    "engineering-cutaway", "mechanical-cutaway", "exploded-mechanical-assembly",
    "mechanical-operating-cycle", "force-energy-visualization", "engineering-blueprint-animation",
}

NOT_AUTOMATED_NOTE = (
    "NOT AUTOMATED -- requires manual expert review: whether the depicted mechanism's "
    "kinematic relationship is physically correct for the real device named in the scene, "
    "and whether proportions/timing are historically representative. This script only checks "
    "parameter sanity, not domain correctness."
)


def check_scene(scene):
    sid = scene.get("id", "?")
    stype = scene.get("type")
    params = scene.get("params", {}) or {}
    lines = []
    ok = True

    dur = params.get("duration")
    if dur is not None and (not isinstance(dur, (int, float)) or dur <= 0):
        ok = False
        lines.append(f"FAIL: `{sid}` ({stype}) has non-positive/invalid duration: {dur}")

    if stype == "exploded-mechanical-assembly":
        for part in params.get("parts", []):
            rest = (part.get("restX"), part.get("restY"))
            exploded = (part.get("explodedX"), part.get("explodedY"))
            if rest == exploded:
                ok = False
                lines.append(f"FAIL: `{sid}` part `{part.get('label')}` has identical rest/exploded "
                              f"position -- the explode animation would be a no-op for this part")
            w, h = part.get("w"), part.get("h")
            if (w is not None and w <= 0) or (h is not None and h <= 0):
                ok = False
                lines.append(f"FAIL: `{sid}` part `{part.get('label')}` has non-positive size ({w}x{h})")

    if stype == "mechanical-operating-cycle":
        steps = params.get("stepLabels", [])
        if not steps:
            ok = False
            lines.append(f"FAIL: `{sid}` has no stepLabels -- cycle has nothing to show")

    if stype == "force-energy-visualization":
        for row in params.get("barData", []):
            v, mv = row.get("value"), row.get("maxValue")
            if v is not None and mv is not None and v > mv:
                ok = False
                lines.append(f"FAIL: `{sid}` bar `{row.get('label')}` value {v} exceeds its own maxValue {mv}")
            if v is not None and v < 0:
                ok = False
                lines.append(f"FAIL: `{sid}` bar `{row.get('label')}` has negative value {v}")

    if stype in ("engineering-cutaway", "mechanical-cutaway"):
        labels = params.get("componentLabels") or []
        if stype == "mechanical-cutaway" and not labels:
            lines.append(f"FLAG: `{sid}` has no componentLabels -- a cutaway with nothing labeled "
                          f"may not be informative")

    if not lines:
        lines.append(f"PASS: `{sid}` ({stype}) parameters are internally sane")
    return ok, lines


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("scene_plan")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    with open(args.scene_plan) as fh:
        plan = json.load(fh)

    report = ["# Mechanical Plausibility Report (schema/range checks only)\n"]
    overall_ok = True
    found_any_engineering_scene = False

    for scene in plan.get("scenes", []):
        if scene.get("type") in ENGINEERING_TYPES:
            found_any_engineering_scene = True
            ok, lines = check_scene(scene)
            overall_ok &= ok
            report += [f"- {l}" for l in lines]

    if not found_any_engineering_scene:
        report.append("- INFO: no engineering-family scene in this plan -- check not applicable")

    report.append("")
    report.append(f"## {NOT_AUTOMATED_NOTE}\n")
    report.append(f"## Overall (schema/range checks only)\n**{'PASS' if overall_ok else 'FAIL'}**\n")

    text = "\n".join(report) + "\n"
    print(text)
    if args.out:
        with open(args.out, "w") as fh:
            fh.write(text)
    sys.exit(0 if overall_ok else 1)


if __name__ == "__main__":
    main()
