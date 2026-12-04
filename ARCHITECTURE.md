# LOCOSTATION — architecture

An independent, reusable production system for cinematic railway documentaries
(20–30 min), built next to the Lemo-Opuscar library at `vendor/lemo-opuscar/`
(never modified; read-only reference). Normal use, once this is built and
approved, needs only a script and a voice-over recording.

## Why independent, not a library style

Lemo-Opuscar's styles are short-form (30–60 s), code-drawn, hand-authored
per shot. Several "Edit & Documentary" styles (`kino-montage`, `newsreel`,
`visual-investigation`, `archive-lighttable`) already composite *real*
archival footage/photos with working search/fetch/license tools
(`footage.py`, `sru.py`) — that substrate is genuinely reusable. What's
missing for a 20–30 min documentary — multi-scene assembly, forced
alignment, broad archive coverage, licensing verification at scale,
automated QC, checkpointed rendering — doesn't exist anywhere in the
library and has to be built new. Building it as an independent engine
lets it survive Opuscar updates and avoids distorting the library's own
model (one style = one short hand-authored film).

`locostation-railway` itself stays a **thin visual-identity layer**
(palette, type, grade, native moves — the things `STYLE.md` actually
governs), registered under `~/lemo-my-styles/` per `MY-STYLES.md` §19
once approved. It does not carry the engine's logic.

## Modules (`engine/`)

| Module | Responsibility | Reuses from Opuscar |
|---|---|---|
| `research/` | Query archives (Internet Archive, Wikimedia Commons, Library of Congress now; NARA, Europeana, DPLA, Google Patents, Pexels/Pixabay as adapters added), generate per-segment search queries from script analysis | `footage.py` (IA/Commons/NASA), `sru.py` (LoC) patterns, ported and extended |
| `assets/` | `asset_manifest.json`, license verification, confidence/relevance scoring, dedup/repetition tracking, local cache | `SOURCES.jsonl` → `CREDITS` convention |
| `alignment/` | Forced word-level alignment of a recorded voice-over against the full script (faster-whisper), scene-timestamp derivation | `asr_check.py`'s faster-whisper dependency, repurposed: that tool verifies *generated* TTS against its own script; this module aligns an arbitrary *recorded* file against arbitrary text — new code |
| `scenes/` | Scene-plan schema (`scene_plan.json`) + the reusable scene component library (footage, photo parallax, locomotive intro, spec reveal, engineering cutaway, map, document reveal, timeline, comparison, chapter transition, …) | Canvas2D/WebGL render contract (`render(t)`, `window.TEXTS`) shared across all styles |
| `animation/` | Mechanically-plausible engine/mechanism animation (pistons, valve gear, traction motors, couplers) | `precise-mechanism`'s Three.js engine (involute gears, torque solving, outline pass); `teardown`'s real-CAD exploded-view approach for anything with source drawings |
| `maps/` | Route maps, terrain flyovers | `map-explainer`'s real elevation/imagery tile fetch + relief rendering |
| `dataviz/` | Stat/comparison graphics | `dataviz`'s data-driven chart primitives |
| `audio/` | Music/SFX mixing, ducking under narration, mastering to ≈−14 LUFS | `mux.sh`'s two-pass `loudnorm` approach |
| `render/` | Per-scene headless-Chrome capture → ffmpeg encode, checkpointed/resumable, parallel workers, final concat/assembly | `core/render/video.mjs`'s playwright+ffmpeg pipeline, extended with checkpoint files and multi-scene concat (neither exists upstream) |
| `qc/` | Automated checks: black frames, clipping, LUFS drift, missing/corrupt assets, duplicate-asset detection, text overflow, aspect ratio, narration-sync gaps; contact sheet | `sheet.py`/`still.mjs` contact-sheet tool, extended; everything else is new (upstream QC beyond the contact sheet is manual-review prose only) |
| `cli/` | Orchestration commands tying the stages together | — |

## Scene-plan contract

A documentary is a `scene_plan.json`: an ordered list of scenes, each with
`id`, `narration_text`, `start`/`end` (seconds, from forced alignment),
`visual_purpose`, `required_subject`, `selected_assets` (ids into
`asset_manifest.json`), `shot`, `camera`, `overlays`, `transition`,
`verification_status`. Each scene component in `engine/scenes/` is a pure
`render(t, params)` function (same contract as Opuscar styles), so the
render pipeline doesn't care whether a scene is real footage, a photo, or
a Three.js mechanism animation — it just renders whatever `scene_plan.json`
points it at, for the scene's own duration, then moves to the next.

## Honesty about current limits (as of this build)

- Archive coverage today: Internet Archive, Wikimedia Commons, Library of
  Congress. NARA, Europeana, DPLA, Google Patents, manufacturer/museum
  archives, and commercial libraries (Pexels/Pixabay etc., which need a
  free API key) are **not yet wired up** — adapters follow the same
  pattern and are the next increment, built on request or as a real demo
  needs them.
- No paid/licensed commercial assets are used without the user's explicit
  approval and credentials (`request_credential`), per the user's own
  brief §6.
- This first build proves the pipeline end-to-end on a 90–120 s demo
  (§18 of the brief), not a full 20–30 min film. Scaling to 20–30 min is
  mostly a matter of running the same pipeline over more scenes — the
  open question is hand-authoring cost per scene for a full film, which
  the demo's scene-component library is designed to reduce but not
  eliminate.
- Rendering here runs on this container's CPU (libx264 software encode).
  The user's local Windows machine (RTX 4060) can run the same Node/Python
  code with hardware encode (`-c:v h264_nvenc`) once the repo is cloned
  there — the render module takes an encoder flag for this, untested on
  that hardware from here.
