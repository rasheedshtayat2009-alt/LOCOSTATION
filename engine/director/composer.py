#!/usr/bin/env python3
"""composer.py -- the Intelligent Documentary Director's main entry point.

    python3 composer.py --script script.txt --alignment alignment.json \\
        --assets asset_manifest.json --out scene_plan.json \\
        --title "..." --topic "..." [--use-llm]

Turns a plain-text script + its forced-alignment JSON (engine/alignment/
align.py) + a project's asset_manifest.json (engine/research/manifest.py)
into a scene_plan.json in exactly the hand-written format this project has
used for every example so far (see projects/steam-to-diesel-demo/
scene_plan.json): `{title, topic, fps, size, scenes: [...], director_notes}`,
each scene `{id, type, narration_text, params, assets, verification_status}`.

Pipeline:
  0. WHOLE-SCRIPT FORECAST PASS (Task #32, runs once before any per-sentence
     decision): every sentence is run through deterministic entity
     extraction + asset_matcher.match_asset_strict_ranked() to tally how
     reused each asset WOULD be with no continuity adjustment, logged and
     recorded as `plan["director_notes"]["asset_usage_forecast"]`. This
     replaces pure sentence-by-sentence greediness with a real (if
     approximate -- see the in-code comment) look at the whole piece
     before any single scene is finalized.
  Then, per sentence (in script order):
  1. script_parser.parse_script()            -- split script into sentences
  2. match each sentence's exact text against the alignment JSON's
     `sentences` field to get real start/end timestamps (falls back to
     index-based pairing with a logged warning if an exact text match
     isn't found -- see `_match_alignment()`)
  3. entity_extractor.extract() (deterministic) OR, only if --use-llm is
     given AND ANTHROPIC_API_KEY is set AND the call succeeds,
     llm_assist.llm_extract() (see that module + `maybe_llm_extract()`
     below for the fallback guarantee)
  4. asset_matcher.match_asset_strict_ranked() against the real asset
     manifest -- a FALLBACK HIERARCHY (Task #32), not a single try: walks
     past any top bag-of-words candidate that fails the strict railway-
     entity identification gate to the next-best candidate that actually
     supports the sentence's claim, rather than giving up on a real asset
     match the moment the #1 candidate fails (see that module's docstring).
     Never forces a weak/unsupported match either way.
  4a. asset_matcher.select_asset_with_continuity() -- CONTINUITY (Task
      #32): among genuinely tied top candidates from step 4, prefers one
      that wasn't just used in the immediately preceding scene. Never
      trades a real score lead for variety (see that function's docstring
      for exactly why this is scoped narrowly, per the user directive's
      own caution against chasing diversity metrics for their own sake).
  5. scene_selector.select_scene_type() -- deterministic rule list (see
     that module's docstring for exactly which rules exist and why)
  6. build that scene type's exact params (this file, `_build_params()`)
  7. assign a stable id, an honest verification_status string (notes when
     step 4a actually changed the pick, and why)
  8. before appending, insert an auto chapter-transition scene if the
     sentence's subject tag has changed chapter-worthy categories since
     the last one (see `_maybe_insert_chapter()`)

HONESTY NOTE: like every module in this package, this is a rule-based v1.
It covers 7 of the 25 scene types (see scene_selector.py's docstring for
the full list of what's NOT wired in and why), and its visual-diversity
discipline (varying panDirection/cameraMove, step 4a above, and chapter-
insertion logic) are simple fixed heuristics, not learned pacing/editing
judgment.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from script_parser import parse_script, ParsedSentence  # noqa: E402
from entity_extractor import extract, ExtractedSentence  # noqa: E402
import entity_extractor as _ee  # noqa: E402
from asset_matcher import (  # noqa: E402
    load_manifest, match_asset, match_asset_strict, match_asset_strict_ranked,
    select_asset_with_continuity, MIN_MATCH_SCORE,
)
from scene_selector import select_scene_type, GAZETTEER, find_gazetteer_hits  # noqa: E402
import llm_assist  # noqa: E402

WEB_SAFE_VIDEO_CODECS = {"h264", "vp8", "vp9", "av01"}
PAN_DIRECTIONS = ["in", "left", "right", "up", "down", "out"]
CAMERA_MOVES = ["slowPushIn", "static"]

# Chapter-worthy subject tags: a change between any two of *these* (and only
# these) triggers an automatic chapter-transition insertion. statistics/
# comparison and generic-narrative are deliberately excluded -- they read
# as continuations of whatever chapter is already running, not a topic
# shift on their own (a single "replace steam" aside shouldn't spawn a new
# chapter card). This is a simple, documented heuristic, not editorial
# judgment.
CHAPTER_WORTHY_TAGS = {
    "engineering/mechanical", "geography/route", "people/labor", "chronology/history",
}
CHAPTER_TITLES = {
    "engineering/mechanical": "THE MACHINE",
    "geography/route": "THE ROUTE",
    "people/labor": "THE PEOPLE",
    "chronology/history": "THE TIMELINE",
}


def log(msg: str) -> None:
    print(msg, file=sys.stderr)


# ---------------------------------------------------------------------------
# alignment matching
# ---------------------------------------------------------------------------

def _match_alignment(sentences: list[ParsedSentence], alignment: dict) -> list[dict]:
    """Returns, for each parsed sentence (in order), a dict with real
    start/end seconds. Primary strategy: exact text match (stripped)
    against alignment["sentences"]. Falls back to index-based pairing
    (with a logged warning) if the exact text isn't found there, which
    should only happen if script_parser's splitting ever drifts from
    align.py's (see script_parser.py's module docstring)."""
    align_sentences = alignment.get("sentences", [])
    by_text = {}
    for a in align_sentences:
        by_text.setdefault(a["text"].strip(), a)

    out = []
    for s in sentences:
        key = s.text.strip()
        hit = by_text.get(key)
        if hit is None and s.order < len(align_sentences):
            hit = align_sentences[s.order]
            log(f"[composer] WARNING: sentence #{s.order} text did not exact-match the "
                f"alignment JSON's sentences[] -- falling back to index-based pairing "
                f"(sentence={key!r})")
        if hit is None:
            log(f"[composer] WARNING: no alignment timing found at all for sentence "
                f"#{s.order} ({key!r}); defaulting to a 5s placeholder duration")
            out.append({"start": 0.0, "end": 5.0})
        else:
            out.append({"start": float(hit["start"]), "end": float(hit["end"])})
    return out


# ---------------------------------------------------------------------------
# optional LLM-assisted entity extraction (never a hard dependency)
# ---------------------------------------------------------------------------

def maybe_llm_extract(sentence_text: str, order: int, use_llm: bool) -> "tuple[ExtractedSentence, str]":
    """Returns (ExtractedSentence, provenance_string). Always falls back to
    the deterministic entity_extractor.extract() if use_llm is False, the
    API key is unset, the anthropic package is missing, or the call fails
    for ANY reason -- this function never raises and never blocks the
    pipeline on the LLM path."""
    deterministic = extract(sentence_text, order)
    if not use_llm:
        return deterministic, "deterministic rule-based extraction (entity_extractor.py)"

    try:
        llm_result = llm_assist.llm_extract(sentence_text, log=log)
    except Exception as e:  # noqa: BLE001 -- belt-and-suspenders; llm_assist already catches
        log(f"[composer] llm_assist raised unexpectedly ({e!r}) -- falling back to deterministic path")
        llm_result = None

    if llm_result is None:
        return deterministic, "deterministic rule-based extraction (LLM path unavailable/failed, fell back)"

    merged = ExtractedSentence(
        text=sentence_text,
        order=order,
        years=sorted(set(deterministic.years) | set(llm_result.get("years", []))),
        decades=deterministic.decades,
        year_ranges=deterministic.year_ranges,
        entities=list(dict.fromkeys(llm_result.get("entities", []) + deterministic.entities)),
        subject_tag=llm_result.get("subject_tag") or deterministic.subject_tag,
    )
    return merged, "LLM-assisted extraction (anthropic API), deterministic path available as fallback"


# ---------------------------------------------------------------------------
# video transcoding: make sure a matched video asset is actually web-playable
# ---------------------------------------------------------------------------

def _ffprobe_video_codec(path: str) -> "str | None":
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=codec_name", "-of", "default=noprint_wrappers=1:nokey=1", path],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
        return out or None
    except Exception:
        return None


def ensure_playable_video(asset: dict, clips_cache_dir: Path, needed_duration: float) -> str:
    """Returns an absolute path to a web-playable (h264/vp8/vp9/av1) mp4 of
    this asset. If the asset's local_cache_path is already in a web-safe
    codec AND no specific in-point was chosen (`video_start_seconds`),
    returns it unchanged -- the exact previous behavior, so every asset
    fetched before video_start_seconds/video_end_seconds existed renders
    identically to before. Otherwise transcodes (once; cached by asset_id
    *and* the actual start/duration used, so two scenes drawing different
    segments of the same long source file never collide on the same cache
    file -- re-runs are idempotent) a clip starting at `video_start_seconds`
    (default 0, i.e. the start of the file, same as before) via ffmpeg.

    WHY video_start_seconds MATTERS: without it, this function (like every
    version of it before this phase) always took its excerpt from the very
    start of the source file, regardless of where in a long archival film
    the actually-relevant footage is -- exactly the "arbitrary excerpt
    rather than the exact relevant timestamp" gap the user's own directive
    named. engine/research/cli.py's `extract-frame`/`set-video-segment`
    subcommands are how an in/out point actually gets chosen and recorded
    on the asset record in the first place (see their own docstrings)."""
    src = asset["local_cache_path"]
    start = float(asset.get("video_start_seconds") or 0.0)
    end = asset.get("video_end_seconds")
    codec = _ffprobe_video_codec(src)
    if codec in WEB_SAFE_VIDEO_CODECS and start <= 0:
        return src

    clips_cache_dir.mkdir(parents=True, exist_ok=True)
    safe_id = re.sub(r"[^A-Za-z0-9_.-]", "_", asset["asset_id"])

    src_duration = asset.get("duration_seconds")
    if end is not None and end > start:
        clip_duration = end - start
        if src_duration:
            clip_duration = min(clip_duration, max(src_duration - start, 0.1))
    else:
        remaining = (src_duration - start) if src_duration else None
        clip_duration = min(remaining, needed_duration + 1.0) if remaining else needed_duration + 1.0
    clip_duration = max(clip_duration, 0.1)

    out_path = clips_cache_dir / f"{safe_id}_s{start:.3f}_d{clip_duration:.3f}.mp4"
    if out_path.exists():
        return str(out_path)

    log(f"[composer] {'transcoding' if codec not in WEB_SAFE_VIDEO_CODECS else 'extracting segment from'} "
        f"video asset {asset['asset_id']!r} (codec={codec}, start={start:.2f}s) -> {out_path} ({clip_duration:.1f}s)")
    cmd = ["ffmpeg", "-y", "-v", "error"]
    if start > 0:
        cmd += ["-ss", f"{start:.3f}"]
    cmd += ["-i", src, "-t", f"{clip_duration:.3f}",
            "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "fast", str(out_path)]
    subprocess.run(cmd, check=True)
    return str(out_path)


# ---------------------------------------------------------------------------
# small text helpers
# ---------------------------------------------------------------------------

_STOP_FOR_SLUG = {"the", "a", "an", "of", "in", "on", "to", "and", "that", "this", "had", "is"}


def slugify(text: str, max_words: int = 3) -> str:
    words = re.findall(r"[A-Za-z0-9]+", text.lower())
    words = [w for w in words if w not in _STOP_FOR_SLUG]
    if not words:
        words = re.findall(r"[A-Za-z0-9]+", text.lower())
    words = words[:max_words] or ["scene"]
    return "-".join(words)


def truncate(text: str, n: int = 70) -> str:
    text = " ".join(text.split())
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def _build_caption(asset: dict, max_len: int = 70) -> str:
    """Lower-third caption text for a matched photo/video asset, built
    only from real metadata fields already present in the asset manifest
    (asset.get('date') / .get('title') / .get('subject')) -- never
    invented. Combined then truncated as one string so it fits the
    scene's lower-third safely regardless of how long the date prefix
    is."""
    parts = []
    if asset.get("date"):
        parts.append(asset["date"].upper())
    parts.append((asset.get("title") or asset.get("subject") or "").upper())
    return truncate(" · ".join(p for p in parts if p), max_len)


# ---------------------------------------------------------------------------
# per-scene-type param building
# ---------------------------------------------------------------------------

def _build_params(
    scene_type: str,
    extracted: ExtractedSentence,
    duration: float,
    matched,
    pan_state: dict,
    clips_cache_dir: Path,
) -> tuple[dict, list]:
    """Returns (params, assets) for the chosen scene_type. `assets` is the
    list of asset_id strings this scene actually visually uses (empty for
    every code-drawn/generic scene, since nothing is claimed as sourced
    material there)."""
    text = extracted.text

    if scene_type == "archival-photo":
        asset = matched.asset
        pan_state["pan_i"] = (pan_state.get("pan_i", -1) + 1) % len(PAN_DIRECTIONS)
        pan = PAN_DIRECTIONS[pan_state["pan_i"]]
        caption = _build_caption(asset)
        params = {
            "imagePath": asset["local_cache_path"],
            "duration": round(duration, 2),
            "caption": caption,
            "panDirection": pan,
        }
        return params, [asset["asset_id"]]

    if scene_type == "fullscreen-footage":
        asset = matched.asset
        video_path = ensure_playable_video(asset, clips_cache_dir, duration)
        cam_state_i = (pan_state.get("cam_i", -1) + 1) % len(CAMERA_MOVES)
        pan_state["cam_i"] = cam_state_i
        caption = _build_caption(asset)
        src_duration = asset.get("duration_seconds")
        play_duration = duration
        if src_duration and duration > src_duration:
            play_duration = max(0.5, src_duration - 0.05)
            log(f"[composer] NOTE: narration duration ({duration:.2f}s) exceeds source video "
                f"{asset['asset_id']}'s own length ({src_duration:.2f}s) -- capping scene "
                f"duration to {play_duration:.2f}s rather than freezing on the last frame for "
                "the remainder")
        params = {
            "videoPath": video_path,
            "duration": round(play_duration, 2),
            "caption": caption,
            "cameraMove": CAMERA_MOVES[cam_state_i],
        }
        return params, [asset["asset_id"]]

    if scene_type == "engineering-cutaway":
        params = {
            "duration": round(duration, 2),
            "title": truncate(text, 60).upper(),
        }
        return params, []

    if scene_type == "mechanical-cutaway":
        params = {
            "duration": round(duration, 2),
            "title": truncate(text, 60).upper(),
        }
        return params, []

    if scene_type == "route-map":
        hits = find_gazetteer_hits(text)
        lats = [h["lat"] for h in hits]
        lons = [h["lon"] for h in hits]
        pad = 2.0
        bounds = {
            "lonMin": min(lons) - pad, "lonMax": max(lons) + pad,
            "latMin": min(lats) - pad, "latMax": max(lats) + pad,
        }
        points = [{"label": h["label"], "lat": h["lat"], "lon": h["lon"], "primary": True} for h in hits]
        params = {
            "duration": round(duration, 2),
            "title": truncate(text, 50).upper(),
            "bounds": bounds,
            "points": points,
        }
        if len(points) >= 2:
            params["routeBetween"] = [0, 1]
        return params, []

    if scene_type == "historical-timeline":
        years = extracted.years or [0]
        events = [{"year": y, "label": truncate(text, 40)} for y in years]
        params = {
            "duration": round(duration, 2),
            "events": events,
        }
        # historical-timeline.mjs places a single event at yearX(year), which maps to the exact
        # left edge of the axis (AXIS_L) whenever rangeStart == rangeEnd == that one year (the
        # scene's own default when only one event is given) -- its text is center-aligned on that
        # x, so with a single event it bleeds off the left edge of the canvas. Caught by actually
        # rendering this scene type during testing (see director.md), not assumed safe. Fixed here
        # (not in the scene module) by widening the axis range so a lone event lands away from the
        # edge, rather than touching engine/scenes/*.mjs for a param-construction issue.
        if len(years) == 1:
            params["rangeStart"] = years[0] - 5
            params["rangeEnd"] = years[0] + 5
        return params, []

    if scene_type == "historical-reconstruction":
        params = {
            "duration": round(duration, 2),
            "title": truncate(text, 50).upper(),
            "reconstructionLabel": "ILLUSTRATIVE RECONSTRUCTION — NO ARCHIVAL IMAGE MATCHED FOR THIS MOMENT",
            "description": text,
        }
        return params, []

    raise ValueError(f"composer._build_params: no param builder for scene_type {scene_type!r}")


# ---------------------------------------------------------------------------
# chapter-transition auto-insertion
# ---------------------------------------------------------------------------

def _maybe_insert_chapter(prev_tag: "str | None", new_tag: str, idx: int) -> "dict | None":
    if new_tag not in CHAPTER_WORTHY_TAGS:
        return None
    if prev_tag is None or prev_tag == new_tag:
        return None
    if prev_tag not in CHAPTER_WORTHY_TAGS:
        return None
    return {
        "id": f"s{idx:02d}-chapter-{slugify(new_tag.replace('/', ' '))}",
        "type": "chapter-transition",
        "narration_text": None,
        "params": {"title": CHAPTER_TITLES.get(new_tag, new_tag.upper()), "kicker": "", "duration": 3},
        "assets": [],
        "verification_status": (
            f"auto-inserted: subject-tag changed from {prev_tag!r} to {new_tag!r} "
            "(chapter-worthy tag change heuristic, composer.py)"
        ),
    }


# ---------------------------------------------------------------------------
# main pipeline
# ---------------------------------------------------------------------------

def generate_scene_plan(
    script_path: str,
    alignment_json_path: str,
    asset_manifest_path: str,
    output_path: str,
    title: "str | None" = None,
    topic: "str | None" = None,
    use_llm: bool = False,
    fps: int = 30,
    size: str = "1920x1080",
) -> dict:
    sentences = parse_script(script_path)
    with open(alignment_json_path, "r", encoding="utf-8") as fh:
        alignment = json.load(fh)
    manifest = load_manifest(asset_manifest_path)
    timings = _match_alignment(sentences, alignment)

    out_dir = Path(output_path).resolve().parent
    clips_cache_dir = out_dir / "director_cache" / "clips"

    # --- Task #32: whole-script forecast pass -------------------------------------------------
    # Before making any single-sentence decision, look at the ENTIRE script once (deterministic
    # entity extraction only -- never --use-llm here, so this costs nothing and never makes a
    # real API call twice for one sentence) and tally which asset each sentence would match on
    # its own, with no continuity adjustment applied. This is a real, auditable step beyond pure
    # per-sentence greediness (there was previously no whole-script signal computed or recorded
    # anywhere in this pipeline): it tells a human reviewer, before the detailed per-scene loop
    # even runs, how reused any given asset is likely to be across the whole piece. It is a
    # forecast, not a guarantee -- the continuity adjustment below (select_asset_with_continuity)
    # can still shift an individual scene's pick away from this forecast's prediction for that
    # one sentence, so the final per-scene choices and this count can differ slightly; that
    # possible drift is documented here rather than papered over.
    asset_usage_forecast: dict[str, int] = {}
    for s in sentences:
        forecast_extracted = extract(s.text, s.order)
        forecast_ranked = match_asset_strict_ranked(s.text, forecast_extracted.entities, manifest)
        if forecast_ranked:
            aid = forecast_ranked[0].asset.get("asset_id")
            asset_usage_forecast[aid] = asset_usage_forecast.get(aid, 0) + 1
    heavily_reused = {aid: n for aid, n in asset_usage_forecast.items() if n >= 3}
    if heavily_reused:
        log(f"[composer] whole-script forecast: {len(heavily_reused)} asset(s) would be matched in "
            f"3+ of this script's {len(sentences)} sentences before any diversity adjustment: "
            f"{heavily_reused} -- reviewer should check these for genuine over-reuse")

    scenes = []
    pan_state: dict = {}
    prev_chapter_tag: "str | None" = None
    prev_asset_id: "str | None" = None

    for s, timing in zip(sentences, timings):
        duration = max(0.5, timing["end"] - timing["start"])
        extracted, provenance = maybe_llm_extract(s.text, s.order, use_llm)

        strict_ranked = match_asset_strict_ranked(s.text, extracted.entities, manifest)
        matched = select_asset_with_continuity(strict_ranked, prev_asset_id)
        continuity_switched = (
            matched is not None and strict_ranked and matched.asset.get("asset_id") != strict_ranked[0].asset.get("asset_id")
        )
        # Bag-of-words-only candidate, for an honest status string even when the strict gate
        # rejects every candidate: lets the caller tell "nothing scored above MIN_MATCH_SCORE at
        # all" apart from "something scored well but failed the strict railway-entity
        # identification gate" (see railway_entities.py / asset_matcher.match_asset_strict_ranked's
        # own docstring for why that gate exists -- it's the fix for the user directive's "EMD
        # SD40-2 must not silently become an unrelated diesel" class of failure).
        raw_matched = matched if matched is not None else match_asset(s.text, extracted.entities, manifest)
        matched_type = None
        if matched is not None and matched.asset.get("type") in ("photo", "video"):
            matched_type = matched.asset["type"]

        choice = select_scene_type(extracted, duration, matched_type)

        chapter_scene = _maybe_insert_chapter(prev_chapter_tag, extracted.subject_tag, len(scenes) + 1)
        if chapter_scene is not None:
            scenes.append(chapter_scene)
            log(f"[composer] inserted chapter-transition before sentence #{s.order}: "
                f"{prev_chapter_tag!r} -> {extracted.subject_tag!r}")
        if extracted.subject_tag in CHAPTER_WORTHY_TAGS:
            prev_chapter_tag = extracted.subject_tag

        params, assets = _build_params(choice.scene_type, extracted, duration, matched, pan_state, clips_cache_dir)

        low_confidence = (
            not extracted.entities and not extracted.years
            and extracted.subject_tag == "generic-narrative"
        )

        if assets:
            ident = ""
            if matched.identification:
                tiers = ", ".join(f"{i['entity']!r}={i['tier']}" for i in matched.identification)
                ident = f"; strict identification: {tiers}"
            continuity_note = ""
            if continuity_switched:
                continuity_note = (
                    f"; visual-diversity note: {strict_ranked[0].asset.get('asset_id')} tied at the "
                    f"same score but was just used in the immediately preceding scene, so this tied "
                    f"candidate was preferred instead (see select_asset_with_continuity())"
                )
            status = (
                f"auto-selected ({choice.scene_type}): {choice.reason}; "
                f"asset-matched {assets[0]} (heuristic text-overlap score={matched.score}, "
                f"matched terms: {matched.matched_terms}){ident}{continuity_note}; entities via {provenance}"
            )
        else:
            if raw_matched is None:
                reason = f"no candidate scored at/above MIN_MATCH_SCORE={MIN_MATCH_SCORE}"
            else:
                reason = (f"best-scoring candidate {raw_matched.asset.get('asset_id')} "
                           f"(score={raw_matched.score}) failed the strict railway-entity "
                           f"identification gate -- a specific manufacturer/locomotive_class/"
                           f"component claim in this sentence is not supported by that asset's own "
                           f"metadata at tier exact/verified/disclosed-illustrative; see "
                           f"railway_entities.py")
            status = (
                f"auto-selected ({choice.scene_type}): {choice.reason}; "
                f"no asset match ({reason}); code-drawn fallback; entities via {provenance}"
            )
        if low_confidence:
            status += "; NEEDS MANUAL REVIEW: low-confidence entity extraction (no entities/years found)"

        scene = {
            "id": f"s{len(scenes) + 1:02d}-{slugify(s.text)}",
            "type": choice.scene_type,
            "narration_text": s.text,
            "params": params,
            "assets": assets,
            "verification_status": status,
        }
        scenes.append(scene)
        prev_asset_id = matched.asset.get("asset_id") if matched is not None else None
        log(f"[composer] sentence #{s.order} -> {choice.scene_type} "
            f"(duration={duration:.2f}s, assets={assets}, tag={extracted.subject_tag})"
            + (" [continuity-adjusted]" if continuity_switched else ""))

    plan = {
        "title": title or Path(script_path).stem.replace("_", " ").title(),
        "topic": topic or "(auto-generated by engine/director/composer.py -- no --topic supplied)",
        "fps": fps,
        "size": size,
        "scenes": scenes,
        "director_notes": {
            "asset_usage_forecast": asset_usage_forecast,
            "forecast_note": "computed in a whole-script pre-pass before per-scene continuity "
                              "adjustment; see generate_scene_plan()'s own comment for why the "
                              "final per-scene counts can differ slightly from this forecast.",
        },
    }

    Path(output_path).write_text(json.dumps(plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    log(f"[composer] wrote {output_path} ({len(scenes)} scenes)")
    return plan


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--script", required=True)
    ap.add_argument("--alignment", required=True)
    ap.add_argument("--assets", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default=None)
    ap.add_argument("--topic", default=None)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--size", default="1920x1080")
    ap.add_argument(
        "--use-llm", action="store_true",
        help="Enable the optional LLM-assisted entity/subject-tag enhancement path "
             "(requires ANTHROPIC_API_KEY; falls back to the deterministic path on any failure)",
    )
    args = ap.parse_args()

    if args.use_llm and not os.environ.get("ANTHROPIC_API_KEY"):
        log("[composer] --use-llm given but ANTHROPIC_API_KEY is not set -- "
            "proceeding with the deterministic path only")

    generate_scene_plan(
        script_path=args.script,
        alignment_json_path=args.alignment,
        asset_manifest_path=args.assets,
        output_path=args.out,
        title=args.title,
        topic=args.topic,
        use_llm=args.use_llm,
        fps=args.fps,
        size=args.size,
    )


if __name__ == "__main__":
    main()
