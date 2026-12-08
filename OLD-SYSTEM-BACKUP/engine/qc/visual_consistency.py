#!/usr/bin/env python3
"""visual_consistency.py -- frame-to-frame visual-continuity check across scene
cuts. Extracts the last frame of each scene and the first frame of the next
(from the assembled video, using each scene's known start/end time from
scene_plan.json) and compares average brightness + average color temperature
proxy (R-B channel balance). A large jump can mean an unintentional exposure/
color mismatch between archival sources (e.g. a desaturated 1930s newsreel
cut directly against a saturated 1943 Kodachrome photo with no grading pass).

This is a FLAG-only check, never a hard fail -- a real cut between visually
different eras/sources is often correct and intentional in a documentary;
a human editor makes the final call. It exists so that call has data behind
it instead of being made blind.

Usage:
  python3 visual_consistency.py <final_video.mp4> <scene_plan.json> [--out report.md]
"""
import argparse
import json
import subprocess
import sys
import tempfile
import os

import warnings
from PIL import Image
warnings.filterwarnings("ignore", category=DeprecationWarning)

BRIGHTNESS_FLAG_DELTA = 60      # out of 0-255
COLOR_BALANCE_FLAG_DELTA = 25   # out of 0-255 (R-B difference delta)


def extract_frame(video_path, t, out_path):
    r = subprocess.run(
        ["ffmpeg", "-y", "-ss", f"{max(0, t):.3f}", "-i", video_path, "-frames:v", "1", out_path],
        capture_output=True, text=True)
    return r.returncode == 0 and os.path.exists(out_path)


def frame_stats(path):
    img = Image.open(path).convert("RGB")
    img_small = img.resize((64, 36))  # downsample, we only need coarse averages
    pixels = list(img_small.getdata())
    n = len(pixels)
    r_sum = sum(p[0] for p in pixels)
    g_sum = sum(p[1] for p in pixels)
    b_sum = sum(p[2] for p in pixels)
    brightness = (r_sum + g_sum + b_sum) / (3 * n)
    r_minus_b = (r_sum - b_sum) / n
    return brightness, r_minus_b


def probe_duration(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
         "default=noprint_wrappers=1:nokey=1", path],
        capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return None


def compute_scene_boundaries(scene_plan, segments_dir=None):
    """Prefer params.duration (set for code-drawn/fixed-duration scenes). For
    scenes whose duration comes from their source media (e.g. fullscreen-footage
    with no explicit override), params.duration is absent -- fall back to
    ffprobing the actual rendered segment file in segments_dir, if given."""
    boundaries = []
    t = 0.0
    for scene in scene_plan.get("scenes", []):
        dur = scene.get("params", {}).get("duration") or scene.get("duration")
        if dur is None and segments_dir:
            seg_path = os.path.join(segments_dir, f"{scene.get('id')}.mp4")
            if os.path.exists(seg_path):
                dur = probe_duration(seg_path)
        if dur is None:
            return None  # can't compute without durations
        start, end = t, t + float(dur)
        boundaries.append((scene.get("id", "?"), start, end))
        t = end
    return boundaries


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("video")
    ap.add_argument("scene_plan")
    ap.add_argument("--segments-dir", default=None,
                    help="dir of per-scene rendered mp4s (named <scene id>.mp4), used to resolve "
                         "duration for scenes whose length comes from source media")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    with open(args.scene_plan) as fh:
        plan = json.load(fh)

    boundaries = compute_scene_boundaries(plan, args.segments_dir)
    report = ["# Visual Consistency Report (scene-cut continuity)\n"]

    if not boundaries:
        report.append("- INFO: could not compute scene start/end times from scene_plan.json "
                       "(missing per-scene duration) -- check not applicable")
        text = "\n".join(report) + "\n"
        print(text)
        if args.out:
            with open(args.out, "w") as fh:
                fh.write(text)
        sys.exit(0)

    tmp_dir = tempfile.mkdtemp(prefix="locostation_visualcheck_")
    flags = []
    EPS = 0.08  # seconds before a cut / after a cut, avoid exact boundary frame ambiguity

    for i in range(len(boundaries) - 1):
        sid_a, _, end_a = boundaries[i]
        sid_b, start_b, _ = boundaries[i + 1]
        f_a = os.path.join(tmp_dir, f"{i}_a.jpg")
        f_b = os.path.join(tmp_dir, f"{i}_b.jpg")
        ok_a = extract_frame(args.video, end_a - EPS, f_a)
        ok_b = extract_frame(args.video, start_b + EPS, f_b)
        if not (ok_a and ok_b):
            report.append(f"- INFO: could not extract boundary frames between `{sid_a}` and `{sid_b}` (skipped)")
            continue
        b_a, c_a = frame_stats(f_a)
        b_b, c_b = frame_stats(f_b)
        d_brightness = abs(b_a - b_b)
        d_color = abs(c_a - c_b)
        if d_brightness > BRIGHTNESS_FLAG_DELTA or d_color > COLOR_BALANCE_FLAG_DELTA:
            flags.append((sid_a, sid_b, d_brightness, d_color))

    report.append(f"Checked {len(boundaries) - 1} scene cut(s).\n")
    if flags:
        report.append("## Flagged cuts (large brightness/color jump -- may be intentional, review by eye)\n")
        for sid_a, sid_b, db, dc in flags:
            report.append(f"- FLAG: `{sid_a}` -> `{sid_b}`: brightness delta {db:.1f}/255, "
                          f"color-balance delta {dc:.1f}/255")
    else:
        report.append("- PASS: no scene cut shows an extreme brightness/color-balance jump")

    text = "\n".join(report) + "\n"
    print(text)
    if args.out:
        with open(args.out, "w") as fh:
            fh.write(text)
    sys.exit(0)  # flag-only check, never hard-fails the pipeline


if __name__ == "__main__":
    main()
