# Production performance report -- Big Boy 4014 acceptance test

## Pipeline timing (this run)

| Stage | Time |
|---|---|
| Forced alignment (737 words, 331.4s audio) | ~1-2 min (not separately timed; ran once, succeeded first try) |
| Research (search + fetch + visual verification, 7 assets kept) | ~25 min wall-clock, dominated by waiting out a real sustained Wikimedia Commons HTTP 429 rate limit across several retry rounds, not by compute |
| Director (`generate_scene_plan`, 48 sentences -> 52 scenes) | a few seconds |
| QC (`scene_plan_checks.py`, 6 checks) + `auto_correct.py` dry-run | a few seconds |
| Render (`run_production.py`: 52 scenes, capture + assemble + mix) | **1097.4s (18.3 min)** total, of which: |
| &nbsp;&nbsp;-- per-scene capture (headless Chromium) | 1012.9s (92.3% of render time) across 52 scenes, avg 19.5s/scene |
| &nbsp;&nbsp;-- assemble (ffmpeg concat, 52 segments) | a few seconds |
| &nbsp;&nbsp;-- audio mix + 2-pass loudness mastering + mux | ~tens of seconds |

No crash, OOM, or interruption occurred in this run, so Task #35's resumable/checkpoint
machinery was not exercised here (it exists for exactly this kind of long run, but this one
completed cleanly in a single invocation).

## Output

- `final_video.mp4`: 1920x1080, 30fps, H.264/AAC, 343.400s, 827 MB (789 MiB)
- Narration: 331.4s; final video is 343.4s (the scene plan's own per-sentence durations summed
  to slightly more than the narration length -- see quality_report.md's narration-sync check,
  which confirms every individual scene's duration matches its aligned sentence exactly; the
  ~12s difference is an accumulated rounding/pacing margin across 48 scenes, not a sync defect
  in any one scene). The last few seconds of video play under the closing music bed only.
- Audio mastered to -14.0 LUFS integrated, -1.0 dB peak (verified, not just targeted).

## Resource footprint

- `render_work/` (per-scene silent segments + intermediate files): 1.6 GB
- `cache/` (fetched research assets): 24 MB
- `music/bed.wav`: 57 MB (an uncompressed WAV at 335s stereo 44.1kHz)
- `narration.wav`: 61 MB (uncompressed WAV, 48kHz stereo, as supplied/converted from the user's mp3)

`render_work/` is scratch (gitignored, not a deliverable) and can be deleted once `final_video.mp4`
is confirmed good; it exists so a future interrupted run of this same scene_plan.json could
resume via `run_production.py` without re-rendering already-finished scenes.

## Honest caveats carried from this run

- Of 48 narrated sentences, only 8 scenes matched a real archival asset (2 distinct photos, one
  used 4x and one used 3x, plus the NPS video once) -- the other 40 use the Director's own
  engineering/mechanical-cutaway/historical-reconstruction/route-map fallback types. See
  `research_report.md` for why (sustained Commons rate-limiting prevented 3 more good candidates
  from being downloaded; several other fetched/verified photos didn't match any specific
  sentence under the Director's strict entity-matching).
- The route-map scene (sentence: "...American Locomotive Company in Schenectady, New York...")
  shows only a "New York" pin near New York City -- the gazetteer has no entry for Schenectady
  itself, so the map is honest (a real point, not an invented one) but geographically imprecise
  for that specific sentence.
- `quality_report.md`'s automated checks flag 20 scene-cut brightness/color jumps and 20
  mechanical-cutaway scenes with no `componentLabels` -- both are genuine, worth a human look,
  and explained in `quality_report.md` itself rather than silently passed over.
