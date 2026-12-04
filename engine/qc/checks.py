#!/usr/bin/env python3
"""checks.py — automated technical QC on a finished MP4; writes a markdown report.

Usage:
  python3 checks.py <inputMp4> <outPrefix>
      [--expected-duration SECONDS] [--tolerance SECONDS]
      [--expected-width 1920] [--expected-height 1080] [--expected-fps 30]

Writes <outPrefix>_quality_report.md with a PASS/FAIL verdict per check plus the
raw measured numbers:
  (a) black-frame detection (ffmpeg blackdetect)
  (b) integrated loudness / true peak / clipping flag (ffmpeg ebur128)
  (c) file sanity: duration (vs expected, if given), no zero-byte/corrupt stream (ffprobe)
  (d) resolution / fps / aspect ratio vs expected (default 1920x1080 / 30fps / 16:9)

Exit code is non-zero if any check fails, so this can gate a pipeline.
"""
import argparse
import math
import os
import re
import subprocess
import sys


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def ffprobe_json(path, extra_args):
    import json
    r = run(["ffprobe", "-v", "error", "-of", "json"] + extra_args + [path])
    if r.returncode != 0:
        return None, r.stderr
    try:
        return json.loads(r.stdout), None
    except Exception as e:
        return None, str(e)


def check_file_sanity(path, expected_duration, tolerance):
    lines = []
    ok = True
    if not os.path.exists(path):
        return False, [f"FAIL: file does not exist: {path}"], None, None
    size = os.path.getsize(path)
    if size == 0:
        return False, [f"FAIL: file is zero bytes: {path}"], None, None

    data, err = ffprobe_json(path, ["-show_format", "-show_streams"])
    if data is None:
        return False, [f"FAIL: ffprobe could not read the file (possibly corrupt): {err}"], None, None

    streams = data.get("streams", [])
    v_streams = [s for s in streams if s.get("codec_type") == "video"]
    a_streams = [s for s in streams if s.get("codec_type") == "audio"]
    if not v_streams:
        ok = False
        lines.append("FAIL: no video stream found")
    else:
        lines.append(f"PASS: video stream present ({v_streams[0].get('codec_name')})")
    if not a_streams:
        lines.append("WARN: no audio stream found (silent file?)")
    else:
        lines.append(f"PASS: audio stream present ({a_streams[0].get('codec_name')})")

    duration = None
    fmt = data.get("format", {})
    try:
        duration = float(fmt.get("duration"))
    except (TypeError, ValueError):
        pass
    if duration is None:
        ok = False
        lines.append("FAIL: could not read container duration")
    else:
        lines.append(f"INFO: duration = {duration:.3f}s, file size = {size} bytes")
        if expected_duration is not None:
            diff = abs(duration - expected_duration)
            if diff > tolerance:
                ok = False
                lines.append(f"FAIL: duration differs from expected {expected_duration:.3f}s by {diff:.3f}s "
                             f"(tolerance {tolerance:.3f}s)")
            else:
                lines.append(f"PASS: duration matches expected {expected_duration:.3f}s (diff {diff:.3f}s)")

    return ok, lines, v_streams[0] if v_streams else None, duration


def check_resolution_fps(video_stream, expected_w, expected_h, expected_fps, fps_tolerance=0.1):
    lines = []
    ok = True
    if video_stream is None:
        return False, ["FAIL: no video stream to check resolution/fps on"]

    w = video_stream.get("width")
    h = video_stream.get("height")
    r_frame_rate = video_stream.get("r_frame_rate", "0/1")
    try:
        num, den = r_frame_rate.split("/")
        fps = float(num) / float(den) if float(den) != 0 else 0.0
    except Exception:
        fps = 0.0

    if w == expected_w and h == expected_h:
        lines.append(f"PASS: resolution = {w}x{h} (expected {expected_w}x{expected_h})")
    else:
        ok = False
        lines.append(f"FAIL: resolution = {w}x{h}, expected {expected_w}x{expected_h}")

    if abs(fps - expected_fps) <= fps_tolerance:
        lines.append(f"PASS: frame rate = {fps:.3f} fps (expected {expected_fps})")
    else:
        ok = False
        lines.append(f"FAIL: frame rate = {fps:.3f} fps, expected {expected_fps}")

    if w and h:
        ratio = w / h
        expected_ratio = 16 / 9
        if abs(ratio - expected_ratio) < 0.02:
            lines.append(f"PASS: aspect ratio = {ratio:.4f} (~16:9)")
        else:
            ok = False
            lines.append(f"FAIL: aspect ratio = {ratio:.4f}, expected ~16:9 ({expected_ratio:.4f})")
    else:
        ok = False
        lines.append("FAIL: could not compute aspect ratio (missing width/height)")

    return ok, lines


def check_black_frames(path, duration):
    lines = []
    r = run(["ffmpeg", "-i", path, "-vf", "blackdetect=d=0.5:pix_th=0.10",
             "-an", "-f", "null", "-"])
    text = r.stderr
    events = re.findall(r"black_start:([\d.]+) black_end:([\d.]+) black_duration:([\d.]+)", text)
    total_black = sum(float(e[2]) for e in events)
    frac = (total_black / duration) if duration else 0.0

    if not events:
        lines.append("PASS: no sustained black frames detected")
        return True, lines, events

    lines.append(f"INFO: {len(events)} black segment(s) detected, totaling {total_black:.2f}s "
                 f"({frac * 100:.1f}% of runtime)")
    for s, e, d in events[:10]:
        lines.append(f"  - black from {s}s to {e}s (duration {d}s)")
    # A black segment at the very start/end (fade-in/out) is common and not
    # necessarily a defect; flag only if black frames dominate the runtime.
    if frac > 0.10:
        lines.append(f"FAIL: black frames cover more than 10% of the runtime ({frac * 100:.1f}%)")
        return False, lines, events
    lines.append("PASS: black-frame coverage is within tolerance (likely intentional fades)")
    return True, lines, events


def check_loudness(path):
    lines = []
    r = run(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128=peak=true",
             "-f", "null", "-"])
    text = r.stderr

    i_candidates = []
    peak_candidates = []
    lra_candidates = []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("I:"):
            parts = s.split()
            if len(parts) > 1 and _is_float(parts[1]):
                i_candidates.append(float(parts[1]))
        if s.startswith("Peak:"):
            parts = s.split()
            if len(parts) > 1 and _is_float(parts[1]):
                peak_candidates.append(float(parts[1]))
        if s.startswith("LRA:"):
            parts = s.split()
            if len(parts) > 1 and _is_float(parts[1]):
                lra_candidates.append(float(parts[1]))

    integrated = i_candidates[-1] if i_candidates else None
    peak = peak_candidates[-1] if peak_candidates else None
    lra = lra_candidates[-1] if lra_candidates else None

    ok = True
    if integrated is None:
        ok = False
        lines.append("FAIL: could not measure integrated loudness (no audio stream, or unmeasurable)")
    else:
        lines.append(f"INFO: integrated loudness = {integrated:.2f} LUFS")
        if abs(integrated - (-14.0)) > 1.5:
            ok = False
            lines.append(f"FAIL: integrated loudness {integrated:.2f} LUFS is more than 1.5 LU from -14 LUFS target")
        else:
            lines.append("PASS: integrated loudness within 1.5 LU of -14 LUFS target")

    if peak is None:
        lines.append("WARN: could not measure peak level")
    else:
        lines.append(f"INFO: true/sample peak = {peak:.2f} dB")
        if peak > -0.1:
            ok = False
            lines.append(f"FAIL: peak level {peak:.2f} dB indicates clipping (> -0.1 dB)")
        else:
            lines.append("PASS: no clipping detected (peak <= -0.1 dB)")

    if lra is not None:
        lines.append(f"INFO: loudness range (LRA) = {lra:.2f} LU")

    return ok, lines


def _is_float(s):
    try:
        float(s)
        return True
    except ValueError:
        return False


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", help="input MP4 to check")
    ap.add_argument("out_prefix", help="output prefix; report written to <prefix>_quality_report.md")
    ap.add_argument("--expected-duration", type=float, default=None)
    ap.add_argument("--tolerance", type=float, default=0.5)
    ap.add_argument("--expected-width", type=int, default=1920)
    ap.add_argument("--expected-height", type=int, default=1080)
    ap.add_argument("--expected-fps", type=float, default=30.0)
    args = ap.parse_args()

    report_lines = []
    report_lines.append(f"# QC Report: {os.path.basename(args.input)}\n")
    all_ok = True

    report_lines.append("## (c) File sanity\n")
    ok, lines, video_stream, duration = check_file_sanity(args.input, args.expected_duration, args.tolerance)
    all_ok &= ok
    report_lines += [f"- {l}" for l in lines]
    report_lines.append("")

    report_lines.append("## (d) Resolution / fps / aspect ratio\n")
    ok, lines = check_resolution_fps(video_stream, args.expected_width, args.expected_height, args.expected_fps)
    all_ok &= ok
    report_lines += [f"- {l}" for l in lines]
    report_lines.append("")

    report_lines.append("## (a) Black-frame detection\n")
    if duration:
        ok, lines, _events = check_black_frames(args.input, duration)
    else:
        ok, lines = False, ["FAIL: skipped (no valid duration)"]
    all_ok &= ok
    report_lines += [f"- {l}" for l in lines]
    report_lines.append("")

    report_lines.append("## (b) Loudness / true peak / clipping\n")
    ok, lines = check_loudness(args.input)
    all_ok &= ok
    report_lines += [f"- {l}" for l in lines]
    report_lines.append("")

    report_lines.append("## Overall\n")
    report_lines.append(f"**{'PASS' if all_ok else 'FAIL'}**\n")

    out_path = f"{args.out_prefix}_quality_report.md"
    with open(out_path, "w") as fh:
        fh.write("\n".join(report_lines) + "\n")

    print(f"[checks] wrote {out_path}")
    print(f"[checks] overall: {'PASS' if all_ok else 'FAIL'}")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
