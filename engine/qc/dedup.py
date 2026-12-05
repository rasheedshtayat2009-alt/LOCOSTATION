#!/usr/bin/env python3
"""dedup.py -- exact and near-duplicate asset detection.

Computes a perceptual hash (dHash, 8x8 gradient hash -> 64-bit int) for every
image (and, for video, a representative middle-frame thumbnail) in a set of
files, then reports any pair whose Hamming distance is below a threshold as
a likely duplicate/near-duplicate -- e.g. the same archival photo downloaded
twice under different asset ids, or two scenes accidentally using the same
frame. Exact duplicates (distance 0, or identical file sha1) are reported
separately from near-duplicates (small nonzero distance), since the two call
for different fixes.

No new third-party dependency: uses PIL (already used elsewhere in this
project for contact sheets) + ffmpeg for video thumbnails.

Usage:
  python3 dedup.py <file1> <file2> ... [--near-threshold 6]
  python3 dedup.py --manifest <asset_manifest.json> [--near-threshold 6]
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile

import warnings
from PIL import Image
warnings.filterwarnings("ignore", category=DeprecationWarning)

NEAR_THRESHOLD_DEFAULT = 6  # Hamming distance out of 64 bits; lower = stricter
VIDEO_EXT = {".mp4", ".mov", ".mkv", ".mpg", ".mpeg", ".webm"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".bmp"}


def sha1_of_file(path):
    h = hashlib.sha1()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def dhash(image_path, hash_size=8):
    """8x8 gradient hash: resize to (hash_size+1)x hash_size grayscale, compare
    adjacent pixels horizontally. Robust to resizing/recompression, not to
    crops/rotations -- good enough for "same asset downloaded twice" /
    "same frame reused" detection, not a general reverse-image-search tool."""
    img = Image.open(image_path).convert("L").resize((hash_size + 1, hash_size), Image.LANCZOS)
    pixels = list(img.getdata())
    bits = []
    for row in range(hash_size):
        row_pixels = pixels[row * (hash_size + 1):(row + 1) * (hash_size + 1)]
        for col in range(hash_size):
            bits.append(1 if row_pixels[col] < row_pixels[col + 1] else 0)
    value = 0
    for b in bits:
        value = (value << 1) | b
    return value


def hamming(a, b):
    return bin(a ^ b).count("1")


def extract_video_thumbnail(video_path, tmp_dir):
    out_path = os.path.join(tmp_dir, os.path.basename(video_path) + ".thumb.jpg")
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
         "default=noprint_wrappers=1:nokey=1", video_path],
        capture_output=True, text=True)
    try:
        duration = float(r.stdout.strip())
    except ValueError:
        duration = 2.0
    mid = max(0.0, duration / 2.0)
    r = subprocess.run(
        ["ffmpeg", "-y", "-ss", str(mid), "-i", video_path, "-frames:v", "1", out_path],
        capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(out_path):
        return None
    return out_path


def collect_assets_from_manifest(manifest_path):
    with open(manifest_path) as fh:
        data = json.load(fh)
    assets = data if isinstance(data, list) else data.get("assets", [])
    paths = []
    for a in assets:
        p = a.get("local_cache_path") or a.get("path")
        if p and os.path.exists(p):
            paths.append((a.get("asset_id", p), p))
    return paths


def analyze(files_with_labels, near_threshold):
    tmp_dir = tempfile.mkdtemp(prefix="locostation_dedup_")
    entries = []  # (label, path, hashvalue, sha1)
    for label, path in files_with_labels:
        ext = os.path.splitext(path)[1].lower()
        try:
            if ext in VIDEO_EXT:
                thumb = extract_video_thumbnail(path, tmp_dir)
                if thumb is None:
                    continue
                h = dhash(thumb)
            elif ext in IMAGE_EXT:
                h = dhash(path)
            else:
                continue
            entries.append((label, path, h, sha1_of_file(path)))
        except Exception as e:
            print(f"[dedup] WARN: could not hash {path}: {e}", file=sys.stderr)

    exact_dupes = []
    near_dupes = []
    seen_sha1 = {}
    for label, path, h, sha1 in entries:
        if sha1 in seen_sha1:
            exact_dupes.append((seen_sha1[sha1], (label, path)))
        else:
            seen_sha1[sha1] = (label, path)

    for i in range(len(entries)):
        for j in range(i + 1, len(entries)):
            l1, p1, h1, s1 = entries[i]
            l2, p2, h2, s2 = entries[j]
            if s1 == s2:
                continue  # already reported as exact
            d = hamming(h1, h2)
            if d <= near_threshold:
                near_dupes.append(((l1, p1), (l2, p2), d))

    return entries, exact_dupes, near_dupes


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("files", nargs="*")
    ap.add_argument("--manifest", default=None, help="asset_manifest.json to pull files from")
    ap.add_argument("--near-threshold", type=int, default=NEAR_THRESHOLD_DEFAULT)
    ap.add_argument("--out", default=None, help="write a markdown report here instead of just printing")
    args = ap.parse_args()

    files_with_labels = [(f, f) for f in args.files]
    if args.manifest:
        files_with_labels += collect_assets_from_manifest(args.manifest)

    if not files_with_labels:
        print("[dedup] no files to check", file=sys.stderr)
        sys.exit(2)

    entries, exact_dupes, near_dupes = analyze(files_with_labels, args.near_threshold)

    lines = []
    lines.append(f"# Duplicate / Near-Duplicate Asset Report\n")
    lines.append(f"Checked {len(entries)} asset(s) (images + video thumbnails), "
                 f"near-duplicate threshold = {args.near_threshold}/64 bits.\n")

    if exact_dupes:
        lines.append("## Exact duplicates (identical file content)\n")
        for (l1, p1), (l2, p2) in exact_dupes:
            lines.append(f"- FAIL: `{l1}` ({p1}) is byte-identical to `{l2}` ({p2})")
    else:
        lines.append("## Exact duplicates\n- PASS: none found")
    lines.append("")

    if near_dupes:
        lines.append("## Near-duplicates (visually very similar, likely same source re-downloaded or reused)\n")
        for (l1, p1), (l2, p2), d in sorted(near_dupes, key=lambda x: x[2]):
            lines.append(f"- FLAG (distance {d}): `{l1}` and `{l2}` look near-identical -- verify these are "
                         f"meant to be distinct shots, not the same asset counted twice")
    else:
        lines.append("## Near-duplicates\n- PASS: none found")

    report = "\n".join(lines) + "\n"
    print(report)
    if args.out:
        with open(args.out, "w") as fh:
            fh.write(report)
        print(f"[dedup] wrote {args.out}", file=sys.stderr)

    sys.exit(1 if exact_dupes else 0)


if __name__ == "__main__":
    main()
