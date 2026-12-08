# Adaptation report — Rasheed History → LOCOSTATION

LOCOSTATION is a direct, literal adaptation of the Rasheed History Videos System (built on the
Lemo-Opuscar engine), not a reimplementation. The shared engine (`lib/lemo-opuscar/`: render pipeline,
audio sampler, fonts, `tools/`) is used unmodified. The project copy (`demo/engine/`) carries every
scene module (`character.js`, `footage.js`, `document.js`, `map.js`/`atlas.js`, `reconstruction.js`,
`parallax.js`, `typography.js`, `chapter.js`, `common.js`) and the full research/media tool suite
(`find.py`, `footage.py`, `clipprep.py`, `mapbake.py`, …), kept intact end to end.

## What changed

1. **Palette** (`engine/tokens.json`) — Steel Black / Industrial Navy / Industrial Steel Gray / Warm
   Copper / Historical Ivory / Rust Accent, replacing the crime-history palette. See `docs/STYLE.md`.

2. **`character.js` locomotive-card variant** — added `locoCard()`, producing a typed data-plate card
   from a `loco: {model, builder, year, wheels, power, speed, weight, tractive_effort, rows, tab, at}`
   object instead of a person's biography card. Only the fields the narration actually needs are shown.

3. **`tools/clipprep.py` colour discipline** — the stock pipeline hardcoded `format=gray` (correct for
   Rasheed History's all-archival-B&W sourcing, wrong for railway subjects that include real colour
   footage). Added a per-clip `"bw"` flag in `clips.json`, default `false`: colour footage stays colour,
   and only a source flagged `bw: true` (because it was actually shot in black-and-white) is converted.
   Nothing is colourised; nothing that was shot in colour is forced to grayscale.

4. **Sound palette** (`tools/foley.py`, `audio/mix.py`) — added railway foley events (`wheel`, `steam`,
   `diesel`, `brake`, `points`, `horn`, `bell`) alongside the existing generic set. `mix.py`'s scoring
   logic (sections, motion, ducking, the true-peak limiter) is unchanged.

5. **Generic defaults** — `connections.js`'s wordmark and `verdict.js`'s labels, which carried
   crime-history-specific copy, were genericized so the engine makes no assumption about subject matter.

6. **Project-local assets** — `assets/manifest.json`, `clips.json`, `SOURCES.jsonl`, `CREDITS` and the
   researched media under `raw/` and `assets/clips/` are new to this project (the scaffold copy did not
   include a prior episode's assets).

## What was deliberately left alone

- The `window.render(t)` / `TEXTS` / `QC` / `EV` contract, 1920×1080 @ 24fps.
- The map-baking pipeline (`tools/mapbake.py`, real Natural Earth/OSM data) — no new map engine.
- `core/render/*`, `core/audio/sampler.py`, the sample-library fetch mechanism (`tools/fetch.sh`).
- Document handling (`document.js`, `rawBox`/`rawCrop` in `common.js`) — pixel-space highlight
  calibration against the real scan, unchanged.

## Infrastructure gaps found and fixed while building the acceptance test

These were missing from the initial library copy and are now restored/fixed (not part of the
railway-specific adaptation, but necessary for the engine to run at all):

- `lib/lemo-opuscar/tools/` (incl. `fetch.sh`, `assets.json`), `core/fonts/`, `core/assets/`,
  `core/image/`, `core/post/`, `core/three/`, `core/README.md` were absent from the scaffolded library
  copy and were restored from the upstream Lemo-Opuscar repository.
- The orchestral sample libraries `audio/mix.py` needs (VSCO 2 Community Edition, VCSL — about 700 MB)
  are fetched on demand via `tools/fetch.sh instruments <lib>` and are intentionally **not** committed
  to the repository (`.gitignore`: `**/lib/lemo-opuscar/core/audio/instruments/`) — they're a reusable,
  re-fetchable shared dependency, not project content.
- `core/render/mux.sh` requires ffmpeg 7+ (this environment ships 6.1); a static ffmpeg 7.0.2 build was
  used for muxing. Anyone rebuilding this project needs ffmpeg 7+ on `PATH`.

## A real bug found by personally inspecting rendered output

`character.js`'s `locoCard()` initially supplied 6 rows (5 standard spec fields + a verbatim `rows`
entry) for the `loco_intro` scene. `indexCard()` (`engine/scenes/common.js`) draws a fixed-height
(300px) card with room for exactly 5 text lines before the layout overflows — a 6th row renders past
the card's bottom edge and collides with the caption below it. This was only caught by rendering a
still frame and looking at it, not by any gate or type check. Fixed by trimming the intro card to its
5 most relevant, verified fields (the dropped spec — engine wheelbase — is still covered, with more
context, in the later `under_the_hood` reconstruction scene). See the `edit.json` / `film.json` commit
history for the exact change.

## Licensing

See `docs/LICENSING.md` and `CREDITS` for the full source-by-source breakdown. One asset (the CSL-1007
specification document) carries **UNCONFIRMED** rights status and is used here only for this internal
engine acceptance test — not cleared for public release.
