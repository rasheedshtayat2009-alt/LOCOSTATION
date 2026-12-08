#!/usr/bin/env python3
"""audio_quality.py -- audio checks beyond the loudness/true-peak check already
in checks.py: sample-level clipping count, noise-floor estimate, and dropout
(unexpected silence) detection. These catch defects loudness alone misses --
e.g. a narration track that is correctly mastered to -14 LUFS on average but
has a few clipped transient samples, or a music bed that drops out mid-scene.

Usage: python3 audio_quality.py <inputMp4OrWav> [--out report.md]
"""
import argparse
import re
import subprocess
import sys


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def check_sample_clipping(path):
    """astats reports the count of samples at full scale per channel."""
    lines = []
    r = run(["ffmpeg", "-nostats", "-i", path, "-af", "astats=metadata=0:reset=0",
             "-f", "null", "-"])
    text = r.stderr
    nb_samples = None
    for m in re.finditer(r"Number of samples:\s*([\d]+)", text):
        nb_samples = int(m.group(1))

    max_diffs = [float(x) for x in re.findall(r"Peak level dB:\s*([-\d.]+)", text)]
    flat_counts = [float(x) for x in re.findall(r"Flat factor:\s*([\d.]+)", text)]

    clipped_hint = any(v >= 0.0 for v in max_diffs) if max_diffs else False
    if clipped_hint:
        lines.append(f"FAIL: at least one channel's peak level is at or above 0 dB (hard clipping) -- "
                      f"peaks seen: {max_diffs}")
        ok = False
    else:
        ok = True
        lines.append(f"PASS: no channel peak reaches 0 dB (peaks seen: {max_diffs or 'n/a'})")

    if flat_counts and any(fc > 50 for fc in flat_counts):
        lines.append(f"FLAG: high 'flat factor' ({flat_counts}) can indicate sustained clipping/limiting "
                      f"artifacts, not just a single loud transient -- worth a manual listen")

    return ok, lines


def check_noise_floor(path):
    """silencedetect at a conservative threshold estimates how much of the
    track is near-silent; a narration-only track with 0% near-silence across
    its whole runtime (no breaths/pauses at all) can indicate over-compression
    or a stuck audio processing stage -- flagged, not a hard fail, since a
    short clip or a continuously-scored music bed can legitimately have none."""
    lines = []
    r = run(["ffmpeg", "-nostats", "-i", path, "-af", "silencedetect=noise=-50dB:d=0.3",
             "-f", "null", "-"])
    text = r.stderr
    starts = re.findall(r"silence_start:\s*([\d.]+)", text)
    ends = re.findall(r"silence_end:\s*([\d.]+)", text)
    n = len(starts)
    if n == 0:
        lines.append("FLAG: no near-silence (-50dB, 0.3s+) detected anywhere in the track -- fine for a "
                      "continuous music bed, but check if this is a narration track that should have breaths/pauses")
    else:
        lines.append(f"INFO: {n} near-silent segment(s) detected (>= -50dB, >= 0.3s) -- "
                      f"consistent with natural pauses/breaths in narration or intentional quiet beats in music")
    return True, lines


def check_dropouts(path, min_silence_db=-45, min_silence_s=1.5):
    """Flags any *long* silence (default 1.5s+) as a possible dropout -- this
    is intentionally a higher threshold/duration than check_noise_floor's
    breath-level detection, aimed at catching a mixing bug (e.g. a scene with
    narration cut out) rather than normal pauses."""
    lines = []
    r = run(["ffmpeg", "-nostats", "-i", path, "-af",
             f"silencedetect=noise={min_silence_db}dB:d={min_silence_s}",
             "-f", "null", "-"])
    text = r.stderr
    events = re.findall(r"silence_start:\s*([\d.]+)", text)
    if events:
        lines.append(f"FLAG: {len(events)} long silence(s) (>= {min_silence_s}s at <= {min_silence_db}dB) "
                      f"at: {', '.join(f'{float(e):.1f}s' for e in events)} -- verify these are intentional "
                      f"(e.g. a deliberate beat between chapters), not a dropped narration/music cue")
    else:
        lines.append(f"PASS: no long silence (>= {min_silence_s}s) found -- no obvious dropout")
    return True, lines


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    report = [f"# Audio Quality Report (beyond loudness): {args.input}\n"]
    overall_ok = True

    report.append("## Sample-level clipping\n")
    ok, lines = check_sample_clipping(args.input)
    overall_ok &= ok
    report += [f"- {l}" for l in lines]
    report.append("")

    report.append("## Noise floor / natural pauses\n")
    _, lines = check_noise_floor(args.input)
    report += [f"- {l}" for l in lines]
    report.append("")

    report.append("## Dropout detection (long unexpected silence)\n")
    _, lines = check_dropouts(args.input)
    report += [f"- {l}" for l in lines]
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
