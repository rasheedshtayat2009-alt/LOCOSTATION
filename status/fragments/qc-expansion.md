# QC System Expansion — status

All new files in `engine/qc/`, built and tested live against the real `steam-to-diesel-demo`
project (`final_video.mp4`, `scene_plan.json`, `asset_manifest.json`, `render/segments/`).

- `dedup.py` — exact (sha1) + near-duplicate (dHash, PIL-based, no new dependency) detection for
  images and video-thumbnail frames. **Tested**: correctly caught a deliberately duplicated file
  path (exact match) and correctly did NOT flag two genuinely different Clinton-Iowa photos from
  the same 1943 shoot as near-duplicates. Against the real demo manifest (6 raster assets, 1 PDF
  skipped as expected): 0 exact, 0 near-duplicates — correct, since the 7 demo assets are all
  genuinely distinct shots.
- `scene_plan_checks.py` + `_text_overflow_driver.mjs` — missing-asset detection, repeated-footage
  flagging (threshold 3+ scenes), aspect-ratio sanity for full-bleed scene types, and **real**
  text-overflow detection via a Playwright probe of each scene's `window.TEXTS(t)` (not a stub —
  confirmed it actually loads scene HTML in headless Chromium and samples real bounding boxes;
  ran successfully against 13 scene modules including several still being built by a parallel
  agent). Also explicitly reports when `engine/research/verify.py`/`licensing.py` aren't present
  yet rather than silently skipping locomotive/licensing verification.
- `audio_quality.py` — sample-level clipping (ffmpeg astats), far-threshold dropout detection
  (silencedetect), and a breath/pause "flag if there is none" heuristic. **Tested** against the
  real demo final_video.mp4: correctly read the known -2.20dB peak (matches the original
  quality_report.md), correctly found no clipping, correctly flagged the lack of narration-style
  pauses (accurate — the demo has no narration, only music).
- `visual_consistency.py` — frame-to-frame brightness/color-balance jump detection across scene
  cuts, resolving scene durations from `params.duration` or, when absent (footage-driven scenes),
  from the real rendered segment file via ffprobe. **Tested** against the real demo: correctly
  flagged the 3 cuts a human would expect to look different (dark title card → bright steam
  footage; dark engine-room shot → light engineering diagram; light map → footage) — flag-only,
  never hard-fails, by design.
- `mechanical_plausibility.py` — schema/range sanity for engineering-family scene params (no
  negative durations, no no-op exploded-assembly positions, bar values not exceeding their own
  max, etc.), with an explicit, prominent "NOT AUTOMATED — requires manual expert review" note for
  true kinematic/historical correctness, which this script does not and cannot check.
- `qc_report.py` — master aggregator producing ONE report with three sections: (1) automated
  pass/fail, (2) automated-but-flagged-for-human-review, (3) a fixed list of things that are
  **not automatable at all** (narration-pacing feel, true mechanical correctness, final
  locomotive/period/licensing sign-off, motif-vs-defect judgment on repetition, intentional vs.
  accidental grading jumps) — so a reader never mistakes "not checked" for "passed". **Tested**
  end-to-end against the real demo project: ran all 6 sub-checks as subprocesses, correctly
  aggregated PASS across section 1, correctly surfaced the visual-consistency and audio flags in
  section 2, correctly listed section 3. Found and fixed one real bug during this test: `dedup.py`
  crashed on the demo's actual `asset_manifest.json` shape (a plain JSON list, not
  `{"assets": [...]}`) — same class of bug already seen once before in `scene_plan_checks.py` and
  fixed there too; both now accept either shape.

## Honest limitations
- Locomotive-model verification, historical-period verification, and unified licensing validation
  are NOT duplicated here — they belong to `engine/research/verify.py` / `licensing.py` (being
  built in parallel). `scene_plan_checks.py` checks whether those modules exist and says plainly
  when they don't, rather than skipping silently.
- `visual_consistency.py`'s brightness/color check is a coarse downsampled-average proxy, not a
  real colorimetric analysis — good enough to flag obvious jumps, not to grade color.
- True mechanical/kinematic plausibility and narration-pacing judgment remain explicitly
  unautomated (see section 3 of every `qc_report.py` run).
