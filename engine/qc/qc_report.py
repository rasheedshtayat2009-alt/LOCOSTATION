#!/usr/bin/env python3
"""qc_report.py -- master QC aggregator for a finished LOCOSTATION project.

Runs every automated check this project has and produces ONE markdown report
with three clearly separated sections, because conflating these three kinds
of result is exactly the kind of overclaiming this project's house rules
forbid:
  1. AUTOMATED -- PASS/FAIL  (a real automated check ran and gives a hard verdict)
  2. AUTOMATED -- FLAGGED FOR MANUAL REVIEW  (a real automated check ran, found
     something worth a human look, but cannot or should not hard-fail on it)
  3. NOT AUTOMATABLE -- REQUIRES MANUAL EXPERT REVIEW  (listed explicitly, so a
     reader never mistakes "we didn't check this" for "this passed")

Usage:
  python3 qc_report.py --video final_video.mp4 --scene-plan scene_plan.json \\
      --asset-manifest asset_manifest.json --project-root . \\
      [--segments-dir render/segments] [--expected-duration 92.0] --out quality_report.md
"""
import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def run_module(module, args_list):
    """Run one of this directory's checker scripts as a subprocess (so a crash
    in one checker can't take down the whole report) and capture its stdout."""
    cmd = [sys.executable, os.path.join(HERE, module)] + args_list
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


MANUAL_ONLY_ITEMS = [
    "Final subjective judgment on whether narration timing *feels* right against picture "
    "(the automated narration-sync check below verifies numeric alignment against a "
    "forced-alignment timestamp file when one is supplied, but not editorial pacing judgment).",
    "True kinematic/engineering correctness of any mechanical diagram (see mechanical_plausibility.py's "
    "own scope note -- only parameter sanity is automated).",
    "Historical-period and locomotive-model verification for any asset not already verified at "
    "research time (automated where engine/research/verify.py has run on an asset; otherwise this "
    "report says so explicitly rather than skipping silently).",
    "Final confirmation of licensing/rights for any asset marked 'medium' or lower confidence "
    "by the research module (e.g. inferred patent-publication reasoning) -- a human should sign "
    "off before commercial publication.",
    "Whether visual-diversity/repetition is a *deliberate* motif vs. an accidental defect "
    "(this report flags repeated assets; a human decides which).",
    "Whether a flagged brightness/color jump at a scene cut is an intentional stylistic choice "
    "(e.g. archival footage vs. a title card) vs. an unintended grading mismatch.",
]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--video", required=True)
    ap.add_argument("--scene-plan", required=True)
    ap.add_argument("--asset-manifest", required=True)
    ap.add_argument("--project-root", default=".")
    ap.add_argument("--segments-dir", default=None)
    ap.add_argument("--expected-duration", type=float, default=None)
    ap.add_argument("--alignment", default=None,
                     help="path to a forced-alignment JSON (engine/alignment/align.py output), "
                          "for the narration-sync check; omit if this project has no recorded VO yet")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    sections_pass_fail = []
    sections_flagged = []
    overall_hard_ok = True

    def record(title, stdout, failed_hard):
        nonlocal overall_hard_ok
        body = stdout.strip()
        # Split FLAG lines out into the flagged section, keep the rest (PASS/FAIL/INFO) here.
        flag_lines = [l for l in body.splitlines() if l.strip().startswith(("- FLAG", "FLAG"))]
        other_lines = [l for l in body.splitlines() if not l.strip().startswith(("- FLAG", "FLAG"))]
        sections_pass_fail.append((title, "\n".join(other_lines)))
        if flag_lines:
            sections_flagged.append((title, "\n".join(flag_lines)))
        overall_hard_ok &= (not failed_hard)

    rc, out, err = run_module("checks.py", [args.video, args.project_root + "/_tmp_base",
                                              *(["--expected-duration", str(args.expected_duration)]
                                                if args.expected_duration else [])])
    record("Technical QC (file sanity, resolution/fps/aspect, black frames, loudness/peak)", out, rc != 0)

    rc, out, err = run_module("audio_quality.py", [args.video])
    record("Audio quality (sample clipping, noise floor, dropouts)", out, rc != 0)

    rc, out, err = run_module("scene_plan_checks.py",
                               [args.scene_plan, args.asset_manifest, "--project-root", args.project_root])
    record("Scene-plan / asset checks (missing assets, repeated footage, aspect ratio, text overflow)", out, rc != 0)

    rc, out, err = run_module("mechanical_plausibility.py", [args.scene_plan])
    record("Mechanical-scene parameter sanity", out, rc != 0)

    dedup_args = ["--manifest", args.asset_manifest]
    rc, out, err = run_module("dedup.py", dedup_args)
    record("Duplicate / near-duplicate asset detection", out, rc != 0)

    vc_args = [args.video, args.scene_plan]
    if args.segments_dir:
        vc_args += ["--segments-dir", args.segments_dir]
    rc, out, err = run_module("visual_consistency.py", vc_args)
    record("Visual consistency across scene cuts", out, False)  # flag-only, never hard-fails

    ns_args = [args.scene_plan] + (["--alignment", args.alignment] if args.alignment else [])
    rc, out, err = run_module("narration_sync.py", ns_args)
    record("Narration-sync (scene duration vs. real forced-alignment timing)", out, rc != 0)

    report = []
    report.append(f"# LOCOSTATION Quality Report: {os.path.basename(args.video)}\n")

    report.append("## 1. AUTOMATED CHECKS -- PASS / FAIL\n")
    for title, body in sections_pass_fail:
        report.append(f"### {title}\n")
        report.append(body if body else "(no output)")
        report.append("")

    report.append("## 2. AUTOMATED CHECKS -- FLAGGED FOR MANUAL REVIEW\n")
    if sections_flagged:
        for title, body in sections_flagged:
            report.append(f"### {title}\n")
            report.append(body)
            report.append("")
    else:
        report.append("(nothing flagged)\n")

    report.append("## 3. NOT AUTOMATABLE -- REQUIRES MANUAL EXPERT REVIEW\n")
    for item in MANUAL_ONLY_ITEMS:
        report.append(f"- {item}")
    report.append("")

    report.append("## Overall\n")
    report.append(f"**Automated hard-fail checks: {'PASS' if overall_hard_ok else 'FAIL'}**\n")
    report.append("This verdict covers section 1 only. Section 2 items and all of section 3 "
                  "require a human decision before this project is considered release-ready.")

    text = "\n".join(report) + "\n"
    print(text)
    if args.out:
        with open(args.out, "w") as fh:
            fh.write(text)
        print(f"[qc_report] wrote {args.out}", file=sys.stderr)

    sys.exit(0 if overall_hard_ok else 1)


if __name__ == "__main__":
    main()
