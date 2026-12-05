#!/usr/bin/env python3
"""narration_sync.py -- checks a scene_plan.json's per-scene narration against
a real forced-alignment output (engine/alignment/align.py's alignment.json),
so a scene's on-screen duration can be verified to actually match how long its
narration_text takes a real voice to say, instead of being guessed/eyeballed.

What this checks, for every scene with a non-empty `narration_text`:
  (1) text match -- the scene's narration_text is found among the alignment's
      `sentences` (exact match preferred; a close fuzzy match, ratio >= 0.85,
      is accepted and reported as such, since a scene_plan may legitimately
      paraphrase/trim a sentence slightly). No match at all is FLAGGED (not
      hard-failed): it usually means the scene_plan and the narrated script
      have drifted apart, which is worth a human's attention but is not on
      its own proof the render is wrong.
  (2) duration match -- the scene's own duration (params.duration if present,
      else not checked) is compared against that sentence's aligned
      (end - start) duration. A small gap is normal (lead-in/settle animation,
      a beat of silence before/after); FAIL only on a large gap (default:
      more than 1.0s AND more than 30% relative), FLAG on a moderate one
      (default: more than 0.3s AND more than 10% relative).
  (3) ordering -- narrated scenes should reference sentences in the same
      relative order they appear in the alignment output. Out-of-order
      matches are FLAGGED (could be a real re-ordering in the edit, or could
      be a sign the wrong sentence matched).

This check is OPTIONAL and additive: a project with no recorded voice-over
yet (e.g. this codebase's own 92s music-only demo) has no alignment.json to
check against, and this script says so plainly (NOT AVAILABLE) rather than
failing or silently passing.

Usage:
  python3 narration_sync.py <scene_plan.json> --alignment <alignment.json>
      [--flag-abs 0.3] [--flag-frac 0.10] [--fail-abs 1.0] [--fail-frac 0.30]
"""
import argparse
import difflib
import json
import re
import sys

FUZZY_MATCH_THRESHOLD = 0.85


def load_json(path):
    with open(path) as fh:
        return json.load(fh)


def normalize(text):
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def best_sentence_match(narration_text, sentences):
    """Returns (index, ratio) of the best-matching alignment sentence, or
    (None, 0.0) if nothing clears FUZZY_MATCH_THRESHOLD."""
    target = normalize(narration_text)
    if not target:
        return None, 0.0
    best_idx, best_ratio = None, 0.0
    for i, s in enumerate(sentences):
        cand = normalize(s.get("text", ""))
        if not cand:
            continue
        ratio = difflib.SequenceMatcher(None, target, cand).ratio()
        if ratio > best_ratio:
            best_idx, best_ratio = i, ratio
    if best_ratio >= FUZZY_MATCH_THRESHOLD:
        return best_idx, best_ratio
    return None, best_ratio


def check_narration_sync(scene_plan, alignment, flag_abs, flag_frac, fail_abs, fail_frac):
    lines = []
    hard_ok = True
    sentences = alignment.get("sentences", [])
    if not sentences:
        return True, ["NOT AVAILABLE: alignment.json has no 'sentences' -- nothing to check against"]

    scenes = scene_plan.get("scenes", [])
    narrated = [s for s in scenes if (s.get("narration_text") or "").strip()]
    if not narrated:
        lines.append("INFO: no scene in this scene_plan has a non-empty narration_text -- "
                      "nothing to check (e.g. a music-only cut with no voice-over)")
        return True, lines

    last_matched_idx = -1
    any_unmatched = False
    any_flag = False
    for scene in narrated:
        sid = scene.get("id", "?")
        text = scene["narration_text"].strip()
        duration = (scene.get("params") or {}).get("duration")

        idx, ratio = best_sentence_match(text, sentences)
        if idx is None:
            lines.append(f"FLAG: scene {sid} -- narration_text has no matching sentence in the "
                          f"alignment output (best fuzzy ratio {ratio:.2f} < {FUZZY_MATCH_THRESHOLD}); "
                          f"scene_plan and narrated script may have drifted apart: {text[:80]!r}")
            any_unmatched = True
            any_flag = True
            continue

        sent = sentences[idx]
        aligned_dur = sent["end"] - sent["start"]
        match_kind = "exact/near-exact" if ratio > 0.98 else f"fuzzy match (ratio {ratio:.2f})"

        if idx < last_matched_idx:
            lines.append(f"FLAG: scene {sid} -- matched alignment sentence #{idx} is earlier in the "
                         f"narration than the previous narrated scene's match (#{last_matched_idx}); "
                         f"scene order and narration order may be out of sync")
            any_flag = True
        last_matched_idx = idx

        if duration is None:
            lines.append(f"INFO: scene {sid} -- matched sentence #{idx} ({match_kind}), aligned "
                          f"duration {aligned_dur:.2f}s; scene has no params.duration to compare against")
            continue

        diff = abs(duration - aligned_dur)
        rel = diff / aligned_dur if aligned_dur > 0 else 0.0
        if diff > fail_abs and rel > fail_frac:
            lines.append(f"FAIL: scene {sid} -- duration {duration:.2f}s vs. aligned narration "
                          f"duration {aligned_dur:.2f}s (off by {diff:.2f}s, {rel*100:.0f}%) -- "
                          f"matched sentence #{idx} ({match_kind}): {sent['text'][:80]!r}")
            hard_ok = False
        elif diff > flag_abs and rel > flag_frac:
            lines.append(f"FLAG: scene {sid} -- duration {duration:.2f}s vs. aligned narration "
                          f"duration {aligned_dur:.2f}s (off by {diff:.2f}s, {rel*100:.0f}%) -- "
                          f"matched sentence #{idx} ({match_kind}); likely fine if this is lead-in/"
                          f"settle time, worth a glance otherwise")
            any_flag = True
        else:
            lines.append(f"PASS: scene {sid} -- duration {duration:.2f}s matches aligned narration "
                         f"duration {aligned_dur:.2f}s ({match_kind}, sentence #{idx})")

    if not any_unmatched and not any_flag and hard_ok:
        lines.insert(0, f"PASS: all {len(narrated)} narrated scene(s) matched and duration-checked "
                        f"against the alignment output with no issues")
    return hard_ok, lines


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scene_plan")
    ap.add_argument("--alignment", default=None, help="path to align.py's alignment.json output")
    ap.add_argument("--flag-abs", type=float, default=0.3)
    ap.add_argument("--flag-frac", type=float, default=0.10)
    ap.add_argument("--fail-abs", type=float, default=1.0)
    ap.add_argument("--fail-frac", type=float, default=0.30)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    scene_plan = load_json(args.scene_plan)

    if not args.alignment:
        text = ("NOT AVAILABLE: no --alignment given -- narration-sync check needs a real "
                "forced-alignment output (engine/alignment/align.py) against the project's "
                "recorded voice-over; nothing to check without one")
        print(text)
        if args.out:
            with open(args.out, "w") as fh:
                fh.write(text + "\n")
        sys.exit(0)

    alignment = load_json(args.alignment)
    ok, lines = check_narration_sync(scene_plan, alignment, args.flag_abs, args.flag_frac,
                                      args.fail_abs, args.fail_frac)
    text = "\n".join(f"- {l}" for l in lines)
    print(text)
    if args.out:
        with open(args.out, "w") as fh:
            fh.write(text + "\n")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
