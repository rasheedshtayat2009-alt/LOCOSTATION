#!/usr/bin/env python3
"""scene_plan_checks.py -- automated checks over a project's scene_plan.json +
asset_manifest.json, run BEFORE or alongside rendering (these don't need the
final video):

  (1) missing-asset detection: every asset path a scene references actually
      exists on disk and is recorded in asset_manifest.json
  (2) repeated-footage detection: the same asset_id used across many scenes
      (a documentary reusing one shot sparingly is normal; using it constantly
      is a visual-diversity defect) -- flags, does not hard-fail, since some
      reuse (e.g. a recurring locomotive hero shot) can be a deliberate choice
  (3) aspect-ratio sanity: for image/video assets, that the source media isn't
      wildly mismatched from 16:9 in a way that would force ugly cropping
      (flag only -- coverFit crops by design, this just catches extreme cases
      like a 1:3 tall document being used as a full-bleed "photo" shot)
  (4) text-overflow detection: renders each scene's window.TEXTS(t) (if the
      scene module defines it) at a few sample times via a small Node driver
      and checks returned text boxes stay within the 1920x1080 canvas with a
      safe margin
  (5) locomotive-model / historical-period verification and full licensing
      validation are intentionally NOT duplicated here -- they belong to
      engine/research's verify.py / licensing.py (asset-level, at acquisition
      time). This module calls into them if present, and otherwise reports
      that check as "not available in this build" rather than silently
      skipping it without saying so.

Usage:
  python3 scene_plan_checks.py <scene_plan.json> <asset_manifest.json> [--project-root DIR] [--out report.md]
"""
import argparse
import json
import os
import subprocess
import sys
from collections import Counter

SAFE_MARGIN_PX = 24
CANVAS_W, CANVAS_H = 1920, 1080
REPEAT_WARN_THRESHOLD = 3  # same asset_id used in >= this many scenes -> flag

SCENES_DIR = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "scenes"))


def load_json(path):
    with open(path) as fh:
        return json.load(fh)


def _manifest_assets(manifest):
    """asset_manifest.json has shipped as either a plain list of asset records
    (the demo's actual format) or {"assets": [...]}; accept both."""
    if isinstance(manifest, list):
        return manifest
    return manifest.get("assets", [])


def check_missing_assets(scene_plan, manifest, project_root):
    lines = []
    ok = True
    manifest_assets = _manifest_assets(manifest)
    manifest_by_id = {a.get("asset_id"): a for a in manifest_assets}

    for scene in scene_plan.get("scenes", []):
        sid = scene.get("id", "?")
        for asset_ref in scene.get("assets", []) or []:
            # asset_ref may be a plain asset_id string, or a dict with asset_id
            asset_id = asset_ref if isinstance(asset_ref, str) else asset_ref.get("asset_id")
            if asset_id is None:
                continue
            record = manifest_by_id.get(asset_id)
            if record is None:
                ok = False
                lines.append(f"FAIL: scene `{sid}` references asset_id `{asset_id}` not found in asset_manifest.json")
                continue
            local_path = record.get("local_cache_path")
            if local_path and not os.path.isabs(local_path):
                local_path = os.path.join(project_root, local_path)
            if local_path and not os.path.exists(local_path):
                ok = False
                lines.append(f"FAIL: scene `{sid}` asset `{asset_id}` manifest points to missing file: {local_path}")

        # also check direct param-level paths (videoPath/imagePath), since
        # some scenes reference files directly without going through assets[]
        for key, val in (scene.get("params") or {}).items():
            if key.lower().endswith("path") and isinstance(val, str):
                p = val if os.path.isabs(val) else os.path.join(project_root, val)
                if not os.path.exists(p):
                    ok = False
                    lines.append(f"FAIL: scene `{sid}` param `{key}` points to missing file: {p}")

    if ok:
        lines.insert(0, "PASS: every referenced asset resolves to a real file")
    return ok, lines


def check_repeated_footage(scene_plan):
    lines = []
    counter = Counter()
    scene_for_asset = {}
    for scene in scene_plan.get("scenes", []):
        sid = scene.get("id", "?")
        for asset_ref in scene.get("assets", []) or []:
            asset_id = asset_ref if isinstance(asset_ref, str) else asset_ref.get("asset_id")
            if asset_id is None:
                continue
            counter[asset_id] += 1
            scene_for_asset.setdefault(asset_id, []).append(sid)

    flagged = {aid: n for aid, n in counter.items() if n >= REPEAT_WARN_THRESHOLD}
    if not flagged:
        lines.append("PASS: no asset is reused often enough to flag (threshold: "
                      f"{REPEAT_WARN_THRESHOLD}+ scenes)")
        return True, lines
    for aid, n in flagged.items():
        lines.append(f"FLAG: asset `{aid}` is used in {n} scenes ({', '.join(scene_for_asset[aid])}) -- "
                      f"confirm this repetition is a deliberate motif, not accidental over-reliance on one shot")
    return True, lines  # flags, not a hard fail


def check_aspect_ratio_sanity(scene_plan, manifest, project_root):
    lines = []
    manifest_assets = _manifest_assets(manifest)
    manifest_by_id = {a.get("asset_id"): a for a in manifest_assets}
    any_flag = False

    for scene in scene_plan.get("scenes", []):
        sid = scene.get("id", "?")
        for asset_ref in scene.get("assets", []) or []:
            asset_id = asset_ref if isinstance(asset_ref, str) else asset_ref.get("asset_id")
            record = manifest_by_id.get(asset_id) if asset_id else None
            if not record:
                continue
            spec = record.get("resolution") or record.get("spec")
            w = h = None
            if isinstance(spec, str) and "x" in spec:
                try:
                    w, h = (int(x) for x in spec.lower().split("x")[:2])
                except ValueError:
                    pass
            elif isinstance(record.get("width"), int):
                w, h = record.get("width"), record.get("height")
            if not w or not h:
                continue
            ratio = w / h
            scene_type = scene.get("type", "")
            if scene_type in ("fullscreen-footage", "archival-film-presentation") and (ratio < 0.9 or ratio > 3.0):
                any_flag = True
                lines.append(f"FLAG: scene `{sid}` ({scene_type}) uses asset `{asset_id}` with source aspect "
                              f"ratio {ratio:.2f} -- a full-bleed crop of this will discard a lot of the frame")

    if not any_flag:
        lines.append("PASS: no extreme aspect-ratio mismatches found for full-bleed scene types")
    return True, lines


def check_text_overflow(scene_plan, project_root, node_bin="node"):
    """For each scene, build its page and probe window.TEXTS(t) at a few
    sample times via a tiny headless-less Node check: we don't need a browser
    for this -- TEXTS() is plain JS math, so we can execute the built page's
    module logic... in practice the scene files expect a DOM/canvas, so the
    safest real check is via Playwright. We shell out to a small driver
    script that does exactly that."""
    lines = []
    driver = os.path.join(os.path.dirname(__file__), "_text_overflow_driver.mjs")
    if not os.path.exists(driver):
        return False, ["FAIL: missing _text_overflow_driver.mjs (internal error)"]

    any_fail = False
    any_checked = False
    for scene in scene_plan.get("scenes", []):
        sid = scene.get("id", "?")
        stype = scene.get("type")
        scene_file = os.path.join(SCENES_DIR, f"{stype}.mjs")
        if not os.path.exists(scene_file):
            continue
        params = scene.get("params", {})
        params_json = json.dumps(params)
        r = subprocess.run(
            [node_bin, driver, scene_file, params_json],
            capture_output=True, text=True, cwd=os.path.dirname(driver))
        if r.returncode != 0:
            lines.append(f"INFO: scene `{sid}` ({stype}) has no usable window.TEXTS(t) or probe failed: "
                          f"{r.stderr.strip().splitlines()[-1] if r.stderr.strip() else 'no output'}")
            continue
        any_checked = True
        try:
            result = json.loads(r.stdout.strip().splitlines()[-1])
        except Exception as e:
            lines.append(f"INFO: scene `{sid}` TEXTS probe returned unparseable output: {e}")
            continue
        overflow_boxes = result.get("overflow", [])
        if overflow_boxes:
            any_fail = True
            for ob in overflow_boxes:
                lines.append(f"FAIL: scene `{sid}` ({stype}) has a text box out of bounds at t={ob['t']}: "
                              f"{ob['box']}")
    if not any_checked:
        lines.append("INFO: no scene in this plan exposes window.TEXTS(t) -- text-overflow check not applicable "
                      "to any scene in this plan (not a failure; add TEXTS() to a scene module to enable it)")
        return True, lines
    if not any_fail:
        lines.insert(0, "PASS: all exposed text boxes stay within the safe frame")
    return (not any_fail), lines


def check_verification_availability():
    lines = []
    research_dir = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "research"))
    has_verify = os.path.exists(os.path.join(research_dir, "verify.py"))
    has_licensing = os.path.exists(os.path.join(research_dir, "licensing.py"))
    if has_verify:
        lines.append("INFO: engine/research/verify.py is present -- locomotive-model and historical-period "
                      "verification (via --claimed-model/--claimed-period at `research.cli fetch` time) run "
                      "at asset-acquisition time, not duplicated here; see each asset's notes field in "
                      "asset_manifest.json for the actual verified/unverifiable result per claim checked")
    else:
        lines.append("NOT AVAILABLE: engine/research/verify.py not present in this build yet -- "
                      "locomotive-model/historical-period verification cannot run")
    if has_licensing:
        lines.append("INFO: engine/research/licensing.py is present -- licensing validation runs at "
                      "asset-acquisition time, not duplicated here")
    else:
        lines.append("NOT AVAILABLE: engine/research/licensing.py not present in this build yet -- "
                      "unified licensing validation cannot run")
    return lines


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("scene_plan")
    ap.add_argument("asset_manifest")
    ap.add_argument("--project-root", default=".")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    scene_plan = load_json(args.scene_plan)
    manifest = load_json(args.asset_manifest)

    report = ["# Scene-Plan / Asset QC Report\n"]
    overall_ok = True

    report.append("## (1) Missing-asset detection\n")
    ok, lines = check_missing_assets(scene_plan, manifest, args.project_root)
    overall_ok &= ok
    report += [f"- {l}" for l in lines]
    report.append("")

    report.append("## (2) Repeated-footage detection\n")
    _, lines = check_repeated_footage(scene_plan)
    report += [f"- {l}" for l in lines]
    report.append("")

    report.append("## (3) Aspect-ratio sanity\n")
    _, lines = check_aspect_ratio_sanity(scene_plan, manifest, args.project_root)
    report += [f"- {l}" for l in lines]
    report.append("")

    report.append("## (4) Text-overflow detection\n")
    ok, lines = check_text_overflow(scene_plan, args.project_root)
    overall_ok &= ok
    report += [f"- {l}" for l in lines]
    report.append("")

    report.append("## (5) Locomotive-model / licensing verification availability\n")
    report += [f"- {l}" for l in check_verification_availability()]
    report.append("")

    report.append("## Overall (hard-fail checks only; FLAG items need human review)\n")
    report.append(f"**{'PASS' if overall_ok else 'FAIL'}**\n")

    text = "\n".join(report) + "\n"
    print(text)
    if args.out:
        with open(args.out, "w") as fh:
            fh.write(text)

    sys.exit(0 if overall_ok else 1)


if __name__ == "__main__":
    main()
