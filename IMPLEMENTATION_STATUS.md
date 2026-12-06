# LOCOSTATION — Implementation Status

Maintained continuously per the "FULL IMPLEMENTATION AUTHORIZATION." Every requirement from the
original 20-section spec is tracked here: status, source files, test evidence, limitations,
external dependencies/credentials needed. Updated as work lands — this is not a one-time audit.

Legend: ✅ done & tested · 🔶 partial/untested edge cases · ⬜ not started · 🔒 blocked (needs user)

## 0. Foundational system (built in Phase 1 / §18 demo)

| Item | Status | Files | Test evidence |
|---|---|---|---|
| Visual identity tokens | ✅ | `engine/style/tokens.mjs` | Rendered in all 7 scenes, visually confirmed |
| Shared render runtime (fonts, grain, vignette, Ken Burns, captions, video seek) | ✅ | `engine/scenes/_shared.mjs` | Font bug caught+fixed, screenshots confirmed |
| Headless-Chrome→ffmpeg capture pipeline | ✅ | `engine/render/capture.mjs` | 14/14 demo segments rendered; async-DUR path personally verified |
| Segment assembly (concat, codec/fps/res verification) | ✅ | `engine/render/assemble.mjs` | Demo's 14 segments → 92.033s assembled file |
| Audio mixing + loudness mastering (-14 LUFS target) | ✅ | `engine/audio/mix.py` | Demo mix measured -14.00 LUFS, peak -2.20dB, LRA 4.20 |
| Contact sheet generator | ✅ | `engine/qc/contact_sheet.mjs` | 9600x4320 sheet produced for demo |
| Basic automated QC (black-frame, loudness, file sanity, resolution/fps/aspect) | ✅ | `engine/qc/checks.py` | Demo quality_report.md: PASS on all |
| Research adapters: Internet Archive, Wikimedia Commons, Library of Congress | ✅ | `engine/research/{ia,commons,loc}.py` | 7 real verified assets fetched for demo |
| Manifest/credits generation | ✅ | `engine/research/manifest.py` | demo `asset_manifest.json` / `CREDITS.md` generated |
| Scene types (7 of 24) | ✅ | see §3 below | All rendered in demo, visually inspected |
| 92s demo film (steam-to-diesel) | ✅ | `projects/steam-to-diesel-demo/` | Rendered, QC-passed, delivered — development milestone per authorization, not final deliverable |
| Font vendoring (OFL, 3 families) | ✅ | `engine/assets/fonts/` | Rendering confirmed, license texts included |

## 1. Visual Research Engine (spec item A)

| Source | Status | Notes |
|---|---|---|
| Internet Archive | ✅ | Live-tested, used in demo |
| Wikimedia Commons | ✅ | Live-tested, rights-judgment logic fixed (nc/nd substring bug) |
| Library of Congress | ✅ | Live-tested, used in demo (loc.gov JSON API) |
| Google Patents | ✅ | Formal adapter (`engine/research/google_patents.py`): search/detail/download/judge_rights. Live-tested — a real search correctly triggered its own retry/backoff logic against a transient 503 from Google's bot defense (~32s observed); the block itself may be environment-specific, logic is confirmed correct |
| NARA (National Archives Catalog API) | 🔒 | `engine/research/nara.py` fully implemented against NARA's own live-fetched OpenAPI schema; blocked on a free `NARA_API_KEY` (no public/demo key exists). Confirmed live that the unauthenticated endpoint is real and reachable; clean `MissingCredential` failure independently re-verified (`BLOCKED (missing credential): ...`, exit code 2) |
| Europeana | 🔒 | `engine/research/europeana.py` fully implemented; blocked on free `EUROPEANA_API_KEY`. Confirmed live HTTP 401 against the real endpoint without a key |
| DPLA | 🔒 | `engine/research/dpla.py` fully implemented; blocked on free `DPLA_API_KEY`. Confirmed live structured `invalid_api_key` response without a key |
| Pexels | 🔒 | `engine/research/pexels.py` fully implemented; blocked on free `PEXELS_API_KEY`. Every record is correctly forced `is_archival=False` (new `AssetRecord` field) so it can never be confused with verified period material. Clean `MissingCredential` failure independently re-verified |
| Pixabay | 🔒 | `engine/research/pixabay.py` fully implemented; blocked on free `PIXABAY_API_KEY`. Same `is_archival=False` discipline as Pexels |
| Railway museum / manufacturer / historical-society archives | ✅ | `engine/research/museum_sources.py` — a curated registry of 5 real railway institutions, every URL live-verified (HTTP 200); 2 candidates (Smithsonian: HTTP 403 from this environment; a since-rebranded B&O Railroad Museum domain) were deliberately dropped rather than guessed. Independently re-verified: `search curated_lead "diesel locomotive"` returns all 5 real institution URLs with correctly query-filled search links where one exists |
| Intelligent ranking across sources | ✅ (overhauled Phase 7) | `engine/research/ranking.py` — scores relevance/quality/license-confidence/source-tier/**identification-tier** (new); `strict=True` drops unknown/non-commercial candidates entirely — confirmed this was already a hard eligibility gate (not a scoring bonus), per the user's own directive wording. **New in this phase**: an optional `identification` parameter accepts per-candidate tier results from `railway_entities.is_acceptable_for_strict_entity()` (exact/verified/illustrative/uncertain) and applies the *same hard-gate treatment* to an unacceptable identification as to unknown licensing — a candidate that fails a specific manufacturer/locomotive_class/component claim is dropped entirely under `strict=True`, never merely ranked lower. Deliberately no import dependency from `ranking.py` (research/) on `railway_entities.py` (director/) — the caller computes tiers and passes them in as a plain dict, preserving the existing one-way research→director layering. `ranking_selftest.py` extended with 4 new real assertions: the hard-gate drop, a measured score increase from a "verified" tier, exact>verified>illustrative>uncertain ordering with everything else equal, and a backward-compatibility check that omitting `identification` entirely reproduces byte-identical orderings to before this change. All pass. |
| Locomotive-model verification | ✅ | `engine/research/verify.py` — word-boundary claim matching (guards the exact `nc`/`nd`-inside-"France" bug class already fixed in `commons.py`). Independently re-ran all 6 of its claimed test cases myself against the real demo's captions — all passed exactly as claimed, including the false-positive guards |
| Licensing validation (unified, structured) | ✅ | `engine/research/licensing.py` — `validate_license()`, wired into `cli.py`'s `fetch` (warns) and `report` (excludes with a logged reason). Independently re-ran against all 7 real records in the demo's `SOURCES.jsonl` myself: 7/7 pass, zero regressions |
| Fallback strategy chain | ✅ | `cli.py fallback-chain` tries `ia→loc→commons→nara→europeana→dpla→google_patents→pexels→pixabay`, then `museum_sources` curated leads, setting `recommend_ai_reconstruction_disclosure: true` only if nothing at all is found — it never generates or calls an AI-image tool itself, only raises the flag for the caller to route to `historical-reconstruction`. Independently re-ran myself with a nonsense query: correctly fell through every tier to all 5 real curated leads with the disclosure flag set |

Built by a background agent (NARA/Europeana/DPLA/Pexels/Pixabay/museum_sources/ranking/verify/
licensing/cli.py wiring — 10 of these 11 items in one pass, after an earlier rate-limit
interruption left only Google Patents done). Before committing: ran a safety scan across all new
files (clean — no eval/exec/shell-injection patterns, no suspicious URLs, no prompt-injection
phrasing), reviewed the diffs to the two existing files it touched (`manifest.py`'s new
`is_archival` field and optional `extra_filter` parameter; `cli.py`'s new source wiring), and
independently re-ran its own claimed tests myself rather than trusting its report (all of the
above ✅ rows reflect what I personally re-verified, not just what was reported). One disclosed,
not-fully-authorized action from the agent's own report: it attempted to use a plausible guessed
"apidemo" key for a real Europeana content request; the harness's own permission layer declined
that attempt (not something the agent could override), so no unauthorized credential use actually
occurred — noted here for transparency rather than omitted.

## 2. Forced Alignment (spec item B)

| Item | Status | Notes |
|---|---|---|
| Test narration generator | ✅ | `espeak-ng` confirmed working offline |
| Word-level alignment pipeline | ✅ | `engine/alignment/align.py` — true forced alignment (aeneas: MFCC+DTW, itself espeak-based), two-pass (sentence then word) design |
| Validated against test script + generated narration | ✅ | Re-verified independently (not just trusting the building agent): re-ran align.py on its 73-word test fixture, confirmed monotonic non-overlapping timestamps, and spot-checked 2 word slices + the post-speech tail via `ffmpeg volumedetect` — both words showed real speech energy (-18.7dB, -22.6dB mean), tail showed near-silence (-91dB) |
| Genericity (any script+audio, no code changes) | ✅ | Building agent tested a second unrelated script; both produced correct word counts with no code changes |
| Format robustness (non-WAV input, different sample rates) | ✅ | Tested against transcoded MP3 and resampled WAV per the agent's README; results within ~0.2s of the original |
| Real human voice-over | ⬜ | Only tested against synthetic espeak-ng narration so far — explicitly documented as unproven in `engine/alignment/README.md` |
| Environment reproducibility | ✅ | `engine/alignment/fix_aeneas_compat.py` added (idempotent, re-verified) so the two numpy/Python-version patches aeneas needed aren't lost on a fresh environment rebuild |

## 3. Scene Types (spec item D — 25 built, exceeds the original 24-item list)

Implemented and each individually rendered + visually inspected at least once (not merely
written):
1–7 (Phase 1): `fullscreen-footage`, `archival-photo`, `document-reveal`, `locomotive-spec-card`,
`chapter-transition`, `engineering-cutaway`, `route-map`
8–25 (this phase): `cinematic-opening-montage`, `archival-film-presentation`,
`photograph-parallax`, `historical-timeline`, `cinematic-closing-sequence`,
`engineering-blueprint-animation`, `mechanical-cutaway`, `exploded-mechanical-assembly`,
`mechanical-operating-cycle`, `force-energy-visualization`, `3d-terrain-visualization` (first
Three.js/WebGL scene — confirmed genuinely rendering via two different-angle frames, not a static
fallback), `railway-network-schematic`, `animated-statistical-comparison`,
`infrastructure-explanation`, `locomotive-introduction`, `document-text-highlighting`,
`locomotive-comparison`, `historical-reconstruction`

Two real bugs were found by personally re-rendering and inspecting frames (not just trusting
completion reports), and fixed:
- `locomotive-comparison.mjs`: the shared `coverFit()` helper doesn't clip to its own box (fine for
  existing full-bleed callers, but this scene used it on a sub-panel) — image was bleeding over the
  name/spec text below it. Fixed with an explicit clip.
- `mechanical-operating-cycle.mjs` (built directly, not by an agent): the wedge-highlight angle and
  the sweep-indicator angle used different zero-points, so the highlighted step lagged the visual
  indicator by one step. Fixed.

Previously logged as an unresolved cosmetic issue, now diagnosed and fixed: `archival-film-presentation`
showed a solid ~8px dark band at one edge of its inset video frame. Direct pixel inspection of the
raw source file (`steam_horizon_1936.mp4`, decoded outside any LOCOSTATION code) proved this was
baked into the source itself — a real telecine/scanner gate edge artifact present at every row —
not a bug in our render/clip code (the earlier theory of a sub-pixel clip/antialiasing gap against
a non-square-pixel source was investigated and disproved: the band was identical across all rows,
which a float-rounding gap would not be). Fixed with a small (1.5%) symmetric edge-trim applied to
the source before the cover-fit crop — the same practice as a broadcast "clean aperture" crop,
removing scanner artifacts rather than real picture content — added as a local helper in
`archival-film-presentation.mjs` only (`_shared.mjs` untouched). Verified: rebuilt, re-rendered, and
inspected a full-resolution frame plus raw per-pixel scans of all four frame edges — band gone,
clean gradient into real image content on every edge.

Multi-variation composition testing (previously "not yet done" for any type): built, rendered,
and visually inspected a second, structurally distinct composition for 10 representative types
spanning the maps/data/engineering/comparison families — `route-map` (multi-point route with
intermediate stops), `historical-timeline` (5 out-of-order events spanning 35 years, confirming
internal sort-by-year), `locomotive-comparison` (the no-photo fallback-panel code path, not
exercised by the original single example), `animated-statistical-comparison` (5 categories, the
`sourced=true` caption branch), `engineering-blueprint-animation` (4 simultaneous annotations,
leader lines radiating in different directions), `railway-network-schematic` (8 stations with a
genuine branching topology, not a single line), `locomotive-spec-card` (8 specs, near the card's
real display capacity), `document-text-highlighting` (3 simultaneous highlight regions over a
real photo), `force-energy-visualization` (the `sourced=true` branch — see the real bug found
below), and `infrastructure-explanation` (`diagramMode=true`, the generated-schematic path never
exercised by the original photo-based example). 9 of 10 rendered correctly on the first attempt;
one surfaced my own test-params mistake (`route-map`'s `bounds` object needs `{latMin, latMax,
lonMin, lonMax}` — I first tried `{north, south, east, west}`, which silently produced an empty
map since nothing threw; corrected and re-verified, not a module bug).

**Real bug found and fixed**: `force-energy-visualization.mjs` — when a bar's `value` equals its
`maxValue` (i.e. it fills 100% of the track, as the real "EMD FT: 90,000 lbf" bar did in this
test, since that was the group's own scale ceiling), the trailing value label was drawn
unconditionally 18px past the bar's tip; with no track space left past a full bar, that put the
label's left edge past the track's right edge, running the text off the canvas entirely — visually
confirmed via a rendered frame. The automated text-overflow QC probe would not have caught this
either: `window.TEXTS()`'s self-reported bounding box for that row was hardcoded to end at a fixed
`W - MARGIN_R`, regardless of where the label actually landed, so it under-reported the real
extent. Fixed both: `render()` now measures the label's real width and, when it wouldn't fit past
the bar's tip, draws it right-aligned just inside the bar (in the ivory background color, legible
against the fill) instead of past it; `TEXTS()` now reports the full possible extent (`W - 16`) so
a future regression of this exact failure mode would be caught by the probe. Rebuilt, re-rendered,
and visually confirmed: the "90,000 lbf" label now sits cleanly inside the bar.

**Batch 2** (8 more types): `chapter-transition` (a deliberately long 52-character title, to
stress-test it), `cinematic-opening-montage` (3 real clips + title/subtitle over a real photo),
`cinematic-closing-sequence` (title/subtitle + 3 credits lines), `document-reveal` (a focus-region
zoom to a specific part of a real photo), `exploded-mechanical-assembly` (5 parts across all 3
supported shapes: rect/circle/cylinder), `mechanical-operating-cycle` (6 steps instead of the
original's fewer), `locomotive-introduction` (full metadata set over a real photo), and
`photograph-parallax` (`depthHint: "vertical"`, the branch the original example didn't exercise).

**Real bug found and fixed, found the hard way (I introduced a second bug while fixing the
first, then caught and fixed that too — both are recorded here in full rather than quietly
folded together)**: `chapter-transition.mjs`'s long test title rendered at a single fixed 110px
font with no check against its measured width, running off both the left and right edges of the
frame simultaneously. Investigating further, `cinematic-closing-sequence.mjs` and
`cinematic-opening-montage.mjs` share the identical fixed-font-no-fit pattern for their own title
text (100px and 118px respectively) — not yet triggered by either one's original shorter test
title, but the same risk. Added a shared `fitFontSize()` helper to `_shared.mjs` (shrinks the
font down to a floor of 36px until the text's real measured width fits a safe margin) and applied
it to the title in all three files. First attempt at applying it introduced a *second*, unrelated
real bug of my own: the generated canvas font string put the font-weight token after the size
(`"100px 600 Barlow Condensed"` instead of the CSS-shorthand-required `"600 100px Barlow
Condensed"`), which is invalid syntax that Chrome's canvas silently rejects — the assignment was
a no-op, so the title fell back to whatever font the canvas context happened to have left over
from a previous save/restore block (effectively the browser's ~10px default), while the subtitle
(unaffected, already valid) looked comparatively huge next to it. Caught immediately by re-
rendering and visually inspecting the actual output rather than assuming the fix worked; fixed by
changing `fitFontSize()`'s signature to take weight and family as separate arguments and build
the string in the correct order. Rebuilt, re-rendered, and visually re-confirmed all three scenes
render their titles correctly (the long title now shrinks to fit legibly; the two shorter titles
are pixel-for-pixel back to their original correct appearance).

Minor cosmetic observation, not fixed (same severity class as the already-logged
`mechanical-cutaway` wheel-spoke label overlap): in the `exploded-mechanical-assembly` test, the
"Piston" label's baseline sits right at the top edge of its circle shape with a sliver of visual
overlap — legible, not cut off, not worth a structural fix given the scope of this round.

**Multi-variation composition testing batch 3** (final 7 scene types, completing full 25/25
coverage): tested `3d-terrain-visualization`, `archival-photo`, `archival-film-presentation`,
`fullscreen-footage`, `historical-reconstruction`, `engineering-cutaway`, and `mechanical-cutaway`
with structurally distinct compositions (real local assets — an actual archival photo and an
actual archival film clip from the demo project's own cache, not synthetic stand-ins — a
deliberately long elevation-profile title, a long reconstruction description, long engineering
captions, and an edge-anchored component call-out), each built, rendered, and the resulting frames
visually inspected. Found and fixed three real bugs:
- `_shared.mjs`'s `drawLowerThirdCaption()` helper (shared by 7 scene types: `3d-terrain-
  visualization`, `archival-film-presentation`, `archival-photo`, `document-reveal`, `fullscreen-
  footage`, `locomotive-introduction`, `photograph-parallax`) had no width check or wrapping at
  all — a caption long enough to describe its source in full (measured at 2504px against an
  1848px available width) ran silently off the right edge of the canvas with no error of any
  kind, nothing wrapped, nothing truncated, just invisible past x=1920. Fixed by shrinking the
  font down to a 16px floor to try to fit one line, then truncating with an ellipsis as a last
  resort if it still doesn't fit even at the floor size. Verified via rebuild+re-render: the same
  test caption that previously overflowed by 656px now renders complete on one line with margin
  to spare.
- `engineering-cutaway.mjs` had two independent real bugs from the same fixed-size/no-fit pattern
  already seen and fixed in batch 2: (1) its header title used a fixed 44px font with zero width
  checking, and a 119-character test title was cut off at *both* the left and right edges
  simultaneously — fixed with `fitFontSize()`. (2) its two bottom explanatory captions (steam vs.
  diesel-electric) wrap correctly by width via an existing `wrapText()` call, but the block had no
  check against available *vertical* space — long captions wrapped to enough lines that the later
  lines ran off the bottom of the frame entirely (confirmed in two different frames of the same
  render, not a one-off). Fixed by adding a loop that shrinks the caption font (and proportional
  line height) down to a 15px floor until the taller of the two wrapped columns fits between its
  start position and the frame's bottom edge; also widened the `TEXTS()` self-report for both
  columns to the full available area so the automated overflow probe can't miss a regression of
  this exact failure mode (the previous hardcoded `y1: 1070` had the same self-report-too-small
  gap already found and fixed in `force-energy-visualization.mjs` in batch 1). Verified via
  rebuild+re-render: title now fits fully on one line, both caption columns shrink to a smaller
  legible size and fit completely within the frame.
- `mechanical-cutaway.mjs`'s sequential component call-out labels are drawn `textAlign: 'center'`
  anchored on the call-out's own point with no boundary awareness; a label anchored near the
  frame's right edge (`x: 0.95`) ran its back half off-canvas and invisible. Fixed by adding a
  `labelPlacement()` helper that measures the label's width and flips to left- or right-aligned
  text clamped to a 16px margin whenever centering on the anchor would overflow either edge,
  applied consistently in both `render()` and the `TEXTS()` self-report (so the overflow probe's
  own box matches the actually-drawn position). Verified via rebuild+re-render: the previously
  truncated "CRANK PIN (OFFSET FROM AXLE CENTERLINE)" label now renders complete, right-aligned
  flush against the margin.

Also proactively applied `fitFontSize()` to the two other scene types in this family that share
the identical unguarded fixed-title-font pattern (`mechanical-cutaway.mjs`, `historical-
reconstruction.mjs`) even though neither one's test title actually overflowed — the pattern had
just caused two real, confirmed overflows elsewhere in the same family of diagram scenes in this
same testing round, and `_shared.mjs`'s own `fitFontSize()` doc comment already states this is
meant to make that failure mode "structurally impossible for any caller that uses it." Verified
via rebuild+re-render that this is a true no-op for both (pixel-for-pixel identical to their
pre-change output) since the text already fit.

Not fixed, re-confirmed as fine on this pass: `3d-terrain-visualization`'s header title (fixed
44px, no width check) held up against a 95-character test title with margin to spare on both
sides — close but not overflowing, left as-is rather than fixed speculatively.
`historical-reconstruction`'s body description wraps correctly by width already (`wrapText()`,
unaffected by either bug class above). `archival-film-presentation`'s `'plain'` frameStyle variant
and `fullscreen-footage`'s `'static'` cameraMove variant both rendered correctly with no issues.

All 25 of 25 scene types have now had at least one structurally-distinct variation tested beyond
their original demo/build-time example, across three testing rounds (batches 1, 2, and 3). Not yet
done: a dedicated automated QC pass per type beyond the general pipeline in §6.

Memory management for long renders (§7's previously-untested item): directly stress-tested
`capture.mjs`'s own per-frame loop (`page.evaluate(render)` + `page.screenshot()`) against a
single page held open for 2,500 synthetic frames (83s of simulated video at 30fps, far more than
any real single scene in this project), sampling total Chromium process-tree RSS every 100
frames. Result: RSS rises from 809MB to ~849MB over the first ~400 frames (JIT/texture-cache
warm-up), then plateaus — only +7.5MB over the remaining ~2,000 frames (noise-level, not a linear
leak). Separately, the project's actual architecture renders each scene in its own fresh
`node capture.mjs` process (launch browser → render → close browser → exit), so even a long
multi-scene project cannot accumulate memory *across* scenes regardless of this within-scene
result — each process is reclaimed by the OS on exit. Combined, this is real evidence (not just
code inspection) that memory is managed soundly for both a single long scene and a long multi-
scene project.

## 4. Intelligent Documentary Director (spec item C)

| Item | Status |
|---|---|
| Script entity/subject extraction | 🔶 `engine/director/entity_extractor.py` — deterministic regex/keyword heuristic (years/decades, proper-noun-like phrases, 1-of-6 subject tag), explicitly NOT NLP/NER; optional LLM-assisted enhancement in `llm_assist.py` (Anthropic API, `--use-llm`, never a hard dependency) |
| Scene-type selection logic | 🔶 `engine/director/scene_selector.py` — fixed, commented rule list covering 7 of the 25 real scene types; the other 18 are explicitly listed as unwired and why (mostly: need fabricated structured data this heuristic won't invent) |
| Asset-to-scene assignment | 🔶 `engine/director/asset_matcher.py` — bag-of-words text-overlap scoring against `asset_manifest.json`, with a hard score floor below which it returns no match rather than force a weak/wrong asset |
| Automatic `scene_plan.json` generation from script+alignment | ✅ `engine/director/composer.py` — real CLI, produces the exact hand-written scene_plan.json format every prior example used |
| Shot timing / camera-move / transition decisions | 🔶 real timing from forced alignment; pan/camera-move varied round-robin; chapter-transitions auto-inserted on subject-tag change — all simple fixed heuristics, not learned editing judgment |

Built by a background agent, independently re-verified (not just trusted) by rebuilding/re-running
its real end-to-end test myself: generated narration + alignment for
`engine/alignment/test_fixtures/test_script.txt`, ran `composer.py` against the real
`projects/steam-to-diesel-demo/asset_manifest.json`, got the same 7-scene plan, ran
`engine/qc/scene_plan_checks.py` against it (PASS, all 4 automated checks), and personally
built+rendered+visually inspected 4 of the resulting scenes:
- `engineering-cutaway` (steam-vs-diesel schematic) — correct, clean, labeled "SCHEMATIC — not a
  measured drawing" as designed.
- `historical-reconstruction` (no asset cleared the match threshold) — correct honest fallback,
  disclaimer bars render exactly as designed, narration text shown as body copy.
- `archival-photo` (EMD FT demonstrator photo, match score 7) — a strong, genuinely correct match;
  caption built only from the asset's own real date/title metadata.
- `fullscreen-footage` (generic 1936 steam clip, match score 2 — right at the floor) — this is a
  **real, honestly-documented weakness**: the matched footage is topically related (steam,
  locomotive) but not unit-specific to the sentence ("the locomotive, numbered 103..."); the
  agent's own report flagged this exact case before I found it independently. This is the
  bag-of-words matcher's documented limitation (no semantic/image understanding), not a bug, and
  not hidden — the scene's own caption still only states real metadata, so nothing false is
  asserted on screen, but the visual choice is loose.

Also found and fixed one real bug during the agent's own testing (not by me): `historical-timeline`
with a single extracted year collapsed its axis range to one point, pushing the label off-canvas —
fixed in `composer.py`'s param-building (widen range ±5y for a lone event), re-rendered and
confirmed.

Honest limitations (from both the code's own docstrings and independent review): 7/25 scene types
wired, regex-based (not NLP) entity extraction, a 9-city hardcoded gazetteer for route-map, a
literal "steam AND diesel" keyword rule (not a general comparison detector), and asset matching
that can honestly land on a generic-but-real asset rather than a unit-specific one. The optional
`--use-llm` path was tested for both failure modes (no key; invalid key, real 401 from the real
Anthropic API) falling back cleanly, but not yet with a working key (not requested — this path is
optional polish, not a blocking requirement).

## 5. Engineering Accuracy (spec item E)

| Item | Status |
|---|---|
| 2D slider-crank steam mechanism (real kinematics) | ✅ (in `engineering-cutaway.mjs`) |
| Diesel-electric power-transmission schematic | ✅ (in `engineering-cutaway.mjs`, honestly labeled schematic) |
| Additional engineering modules (blueprint animation, exploded assembly, operating cycle, force/energy viz) | ✅ — built and rendered, see §3 |
| 3D engineering/terrain visualization | ✅ — `3d-terrain-visualization.mjs`, first real Three.js/WebGL scene in the project, confirmed genuinely rendering (two frames at different times show real camera movement, no console/WebGL errors) |

## 6. Quality Control (spec item F)

| Check | Status |
|---|---|
| Black-frame detection | ✅ |
| Loudness/peak/clipping | ✅ |
| File sanity / resolution / fps / aspect | ✅ |
| Exact/near-duplicate asset detection | ✅ `engine/qc/dedup.py` — sha1 exact + dHash near-duplicate, tested against real demo assets |
| Repeated-footage detection (reuse across scenes) | ✅ `engine/qc/scene_plan_checks.py` — flags (not hard-fails) asset reuse at a 3+-scene threshold |
| Locomotive model verification | ✅ `engine/research/verify.py` — see detailed note below (this table previously said "verify.py not built yet", which was stale: the file already existed with a real, well-designed `verify_locomotive_claim()`, but was never actually called from anywhere in the pipeline; now wired into `research.cli fetch` via `--claimed-model` and covered by a real self-test) |
| Historical period verification | ✅ `engine/research/verify.py`'s new `verify_historical_period()` — see note below (this genuinely did not exist before; the previous ⬜ was accurate for this one) |
| Asset licensing verification (structured) | ✅ `engine/research/licensing.py` — this table previously said "not built yet", which was stale and wrong: `licensing.py` already existed, already fully wired into `research.cli`'s `fetch` and `report` commands (`validate_license()` gates every asset actually accepted into `asset_manifest.json`/`CREDITS.md`, confirmed by reading the real wiring in `cli.py`), and is exercised on every real project's manifest, including the two existing end-to-end test projects. No code change was needed here, only the documentation correction. |
| Text overflow detection | ✅ `engine/qc/scene_plan_checks.py` + `_text_overflow_driver.mjs` — a real Playwright probe of each scene's `window.TEXTS(t)`, not a stub; confirmed working against 13+ real scene modules |
| Missing-asset detection | ✅ `engine/qc/scene_plan_checks.py` |
| Aspect-ratio sanity | ✅ `engine/qc/scene_plan_checks.py` |
| Mechanical plausibility checks | ✅ `engine/qc/mechanical_plausibility.py` — schema/range sanity only, with an explicit "NOT AUTOMATED — requires manual expert review" note for true kinematic/historical correctness |
| Narration sync checks | ✅ `engine/qc/narration_sync.py` — matches each scene's `narration_text` against a real `align.py` alignment.json (exact/fuzzy text match + duration comparison with FLAG/FAIL thresholds), wired into `qc_report.py` via optional `--alignment`; says "NOT AVAILABLE" if no alignment is supplied rather than silently passing. Tested against a synthetic 6-scene fixture (built from a real alignment run on the test narration) exercising all 6 code paths — exact pass, small-diff pass, moderate flag, severe fail, fuzzy-match + out-of-order flag, and unmatched-text flag — each produced the expected verdict; also confirmed the real demo's music-only scene_plan (no narration_text at all) reports "nothing to check" rather than a false failure. No real end-to-end project has recorded narration yet, so this has not yet been exercised on genuine production data — only on a deliberately constructed fixture. |
| Audio quality checks beyond loudness | ✅ `engine/qc/audio_quality.py` — sample clipping, dropout detection, pause-pattern flag; tested against the real demo final_video.mp4 |
| Visual consistency checks | ✅ `engine/qc/visual_consistency.py` — scene-cut brightness/color-balance jump flagging (flag-only by design); tested against the real demo, correctly flagged the 3 cuts a human would expect |
| Automated vs. manual-review labeling | ✅ `engine/qc/qc_report.py` — master aggregator with three explicit sections: automated pass/fail, automated-but-flagged, and a fixed list of what is not automatable at all |

**Locomotive-model / historical-period / licensing verification audit (this round):** while
auditing this table's three ⬜ rows against the actual codebase (rather than trusting the stale
table text), found that `engine/research/licensing.py` and `engine/research/verify.py` **both
already existed** — the table's claims that they were "not built yet" were simply stale
documentation, a real instance of the standing rule that documentation must be checked against
code, not assumed correct. Reading further, though, surfaced three real, substantive problems that
needed actual fixing, not just a table correction:
1. `verify.py` contained a complete, carefully-designed `verify_locomotive_claim()` function
   (word-boundary matching against a source's own caption/notes text, explicit variant list,
   never inferring from general knowledge) — but it was never called from anywhere in the
   pipeline. A correct function nobody invokes is not meaningfully implemented, so wired it into
   `research.cli fetch` via a new `--claimed-model` argument: when given, the claim is checked
   against the fetched asset's own title/notes text and the result (verified/unverifiable,
   confidence, full reasoning) is appended to the asset's `notes` field — informational only,
   never excludes the asset (an unverified model claim could still be a real, correctly-
   illustrated asset whose caption just doesn't happen to name the model).
2. "Historical period verification" had no implementation at all (the one ⬜ that actually was
   accurate). Added `verify_historical_period()` to `verify.py`, same discipline: checks a
   claimed year/decade against the asset's own structured `date` field first (most reliable),
   then its caption/notes text verbatim, then (medium confidence only) a specific year mentioned
   in the text that falls inside a claimed decade's range. Wired into `research.cli fetch` via a
   new `--claimed-period` argument, same notes-field/non-excluding behavior as above.
3. Writing a real self-test (`engine/research/verify_selftest.py`, same plain-assertions style as
   the existing `ranking_selftest.py`) against **real data** (the actual caption/date fields from
   `projects/emd-ft-dieselization-test/asset_manifest.json`'s `loc:fsac.1a34807` entry, not a
   synthetic stand-in) surfaced a genuine pre-existing bug: the "EMD FT" variant list included
   bare `"ft"` as a recognized abbreviation, which word-boundary-matches an ordinary distance-in-
   feet mention (tested: `"the locomotive came to a stop about 300 ft from the depot crossing"`
   reported `verified: True` for an "EMD FT" claim) — exactly the false-positive failure mode this
   module's own docstring says is "far worse than an honest can't verify". Fixed by removing the
   bare `"ft"` variant, keeping only the unambiguous hyphenated/spaced forms (`"emd-ft"`,
   `"e-m-d ft"`). Also fixed a real grammar bug in the unverified-path reasoning string (was
   missing the word "NOT", so it read as though a match *was* found when it wasn't — a genuine
   risk of misleading a human reviewing `CREDITS.md`), and a real display bug where the `"H
   class"` wheel-arrangement context entry stored a full explanatory sentence instead of a short
   name like every other entry, producing garbled nested quoting when wrapped by
   `_wheel_arrangement_context()` (caught by actually reading the real notes text this change
   produces, not just the pass/fail of an assertion). All 13 self-test assertions pass, including
   the real-data case and the false-positive regression case. Also ran a real, live end-to-end
   fetch (`research.cli fetch loc:fsac.1a34807 --claimed-model "H class" --claimed-period 1943`
   against a scratch project) to confirm the full CLI wiring, not just the underlying functions,
   actually works — the resulting `SOURCES.jsonl` entry's `notes` field correctly carries both
   verification results with clean, readable reasoning text.

## 7. Long-Form Production (spec item G)

| Item | Status |
|---|---|
| Segmented rendering | ✅ (demo built 14 independent segments) |
| Checkpoint/resume (`.done` hash files) | ✅ |
| Caching | ✅ (asset cache dirs used in demo) |
| Individual scene re-render | ✅ (implicit via checkpoint mechanism) |
| Hardware acceleration (NVENC) | 🔶 — probed with fallback, never actually exercised on real NVENC hardware (this container has no GPU) |
| Memory management for long renders | ✅ — see detailed note in §3 above |
| Automated 3–5 min end-to-end test, scenes from automatic Director | ✅ — `projects/emd-ft-dieselization-test/`: a real 4m19s (258.87s) film produced from nothing but a new plain-text script, going through real narration (espeak-ng) + real forced alignment + real research (8 verified IA/LOC assets) + Director-generated `scene_plan.json` (26 scenes, zero hand-authoring) + full render/assembly/audio-mastering + full QC. Automated hard-fail QC verdict: **PASS**. Independently re-verified by me (not just trusted): re-ran `qc_report.py` myself end-to-end — output byte-for-byte identical to the committed `quality_report.md`; confirmed `final_video.mp4` via `ffprobe` (258.866667s, h264/1920x1080 + aac mono, matches claim exactly); extracted and visually inspected 4 frames across the timeline (a real archival photo with correct period caption, a real archival-film clip, a correctly-disclaimered `historical-reconstruction` fallback, and the same archival photo reused later — matching the QC's own 12×-reuse flag); reviewed the `engine/research/cli.py` diff in full (a clean, well-scoped `_url_ext()` fix for Wikimedia's new query-string-bearing URLs, documented inline with exactly how/why it was found); safety-scanned every new file (clean). The agent's own report (`status/fragments/e2e-test.md`) is honest and matches what I found independently, including two real, non-hidden findings it surfaced itself: (1) Wikimedia Commons was rate-limited (HTTP 429) for the entire session on this environment's egress IP — a real upstream/network limitation, not a code bug, so this run's real-asset pool ended up Internet-Archive-heavy with zero new Commons assets despite ~12 good candidates found by search; (2) the bag-of-words asset matcher, given a script that repeats a few strong keywords ("EMD", "FT", "Electro-Motive", "Santa Fe"), converged on one strongly-matching photo for 12 of 26 scenes rather than spreading usage across the asset pool — a real, reproducible limitation of the matcher (not a bug), caught correctly by the project's own repeated-footage QC check rather than hidden. This closes the "cannot yet go from script+VO to a finished film automatically" gap referenced in earlier versions of this document. |
| Full 20–30 min workflow test | ⬜ — not yet attempted; now unblocked since the 3–5 min test (above) passed |

## 8. Permanent Style Registration (spec item H)

🔶 Partially investigated, intentionally not pushed to completion yet — and for a different reason
than before. This spec item turns out to refer to a completely separate, unrelated Claude
plugin/skill installed alongside this project (`/home/user/vendor/lemo-opuscar`, "Lemo-Opuscar": a
generic short-film-style library with its own rendering engine, `core/`, entirely independent of
LOCOSTATION's own `engine/`), which supports saving a custom visual "style" permanently to
`~/lemo-my-styles/<slug>/` so it can be invoked later as `"Make a film in my <name> style about…"`.
A draft already exists at `styles-draft/locostation-railway/` (`STYLE.md` — 109 lines, `style.json`,
a rendered `styleframe.jpg`, from earlier work in this project), covering roughly the first half of
that system's own documented registration procedure (`MY-STYLES.md` §1–§4: plan the style, write
`STYLE.md`/`style.json`, render and approve a style frame).

What's genuinely left (`MY-STYLES.md` §5–§6) is NOT a case of "don't ask which feature to build
next": it is building a 15–30s demo film using that *other* system's own code (`core/`, a different
stack from this repo's `engine/`), then an explicit, built-in human-approval gate before anything
is written to `~/lemo-my-styles/`: *"Show the user the demo film... then ask: Keep it as my style /
One more round / Not now."* That confirmation step exists by that system's own design, the same
category as this project's own "needs the user" exceptions (a decision only a person can make, not
a technical blocker to push through). I have not silently skipped past that approval gate, and have
not spent further effort building a full demo film in a separate codebase that the user hasn't
asked to use, beyond LOCOSTATION's own scope — the draft is ready to finish once asked.

## 9. Phase 7 — Final production improvements per user's Dec 2026 directive (COMPLETE)

See `PHASE7_FINAL_REPORT.md` at the repo root for the consolidated final report (executive
summary, the full bug list found and fixed this round, and an honest account of what this
round deliberately did not do) written for the user ahead of the official acceptance test.

Governing constraint, stated explicitly by the user and followed throughout this phase: **do not
restart the long-form production test, do not create another long demonstration video, do not pick
a new full documentary topic.** Only targeted component tests and short validation renders are in
scope until the user supplies their own 5-minute script + recorded ElevenLabs voice-over for the
official acceptance test. Nothing below is or includes a long-form production run.

The interrupted 20–30 min test (Task #20) that preceded this phase was manually stopped by the
user, not a rendering failure — its leftover directory (`projects/american-dieselization-full-
production-test/`) is being left completely untouched (not committed, not deleted, not edited) per
the user's own explicit instruction, confirmed still untracked in `git status` throughout this phase.

| Item | Status | Notes |
|---|---|---|
| General internet-discovery adapter (`engine/research/web.py`) | ✅ | New module: `fetch_web_asset()` (thin wrapper over `http.download`), `guess_extension()`. Architecture, stated honestly: this environment has no Bing/Google/SerpAPI credential and no vision-model API credential (checked: `env \| grep -iE "anthropic\|api_key\|bing\|google\|serp\|azure"` returns nothing usable) — so "general internet research" here is the orchestrating agent performing real `WebSearch` + real page-read + real multimodal image inspection itself, then handing an already-found, already-license-read candidate to this thin adapter, which goes through the exact same `licensing.validate_license()` gate as every other source. This is NOT a fully autonomous CV/search-API pipeline, and is documented as such in the module's own docstring rather than overclaimed. |
| `AssetRecord` schema extended for traceability | ✅ | 8 new optional/defaulted fields in `engine/research/manifest.py`: `search_provider`, `search_query`, `video_start_seconds`, `video_end_seconds`, `reconstruction_status` (default `"authentic"`), `reason_for_selection`, `visual_verification` (dict), `entity_verification` (dict). All optional so every already-committed `SOURCES.jsonl`/`asset_manifest.json` still loads unchanged — independently re-verified by loading the real committed `projects/emd-ft-dieselization-test/asset_manifest.json` (8 records) through the updated dataclass with no errors. |
| `cli.py fetch web:<url>` wiring | ✅ | New `--source-page`/`--title`/`--date`/`--license-url`/`--not-archival`/`--search-provider`/`--search-query`/`--video-start`/`--video-end`/`--reconstruction-status`/`--reason`/`--visual-verification-result`/`--visual-verification-reasoning` args added to the `fetch` subcommand; `entity_verification` built once from the same `verify.py` calls already used for the notes/warning text (no duplicate verification logic); `visual_verification` requires `--visual-verification-reasoning` whenever a result is given (`sys.exit` otherwise) so a bare unexplained claim can't be recorded. |
| Real end-to-end test of the new `web:` path | ✅ | Found a real candidate myself: `WebSearch` → `commons.wikimedia.org/wiki/File:Santa_Fe_FT_locomotive_1941.JPG` (a 1941 Santa Fe EMD FT press photo). Read the real Commons page myself (via the `web-fetch` agent) and confirmed its actual license template text verbatim: "This work is in the public domain in the United States because it was published in the United States between 1931 and 1977, inclusive, without a copyright notice" (`PD-US-no-notice`). Downloaded the real full-resolution JPEG and **visually inspected it myself** (multimodal `Read` on the actual image bytes): a black/silver/red four-unit EMD "bulldog nose" diesel consist with "SANTA FE" lettering, period-correct b/w photographic quality — genuinely matches the claimed subject. Ran `research.cli fetch web:https://upload.wikimedia.org/wikipedia/commons/1/12/Santa_Fe_FT_locomotive_1941.JPG ...` with all new flags against a disposable scratch project, then `research.cli report`, and inspected the real output: `SOURCES.jsonl`/`asset_manifest.json` correctly carry `search_provider`, `search_query`, `reconstruction_status="authentic"`, `reason_for_selection`, a populated `visual_verification` dict, and an `entity_verification` dict with two independent sub-checks. The model claim (`"EMD FT"`) I supplied correctly came back `verified: false, confidence: "unverifiable"` because the `--title`/`--note` text I gave the CLI did not itself literally contain the phrase "EMD FT" (only the Commons page's separate description text did, which I did not pass through) — a real, honest demonstration of `verify.py`'s no-fuzzy-matching discipline catching an incomplete claim rather than rubber-stamping it. The period claim (`"1941"`) correctly verified high-confidence against the date field. Re-ran `ranking_selftest.py`/`verify_selftest.py` after all edits: all pass, zero regressions. The scratch test project was deleted afterward (disposable pipeline validation only, not a real research asset, not committed). |
| Real-world limitation observed and worth recording | ✅ noted | Attempted real `WebFetch` reads of three different institutional digital-archive item pages (Denver Public Library, Smithsonian Institution Archives, Florida State Archives/"Florida Memory") while searching for a genuinely new (non-Commons) archival source for this test — all three returned a bare HTTP 403 to the automated fetch. Per this project's own standing rule ("never bypass access restrictions"), none of these were worked around (no header-spoofing, no proxy evasion attempted) — the search simply moved on to a fetchable source instead. This is an honest, real constraint on "general internet research" as implemented (agent-driven, not a dedicated scraping toolchain) worth knowing before relying on it broadly: many institutional archive sites block automated page reads outright, independent of licensing. |
| Structured railway entity extraction + strict identification (`engine/director/railway_entities.py`) | ✅ | New module on top of `entity_extractor.py`'s flat string list and `verify.py`'s word-boundary matching: `extract_structured_entities()` tags each hit with a category (manufacturer/railroad/locomotive_class/wheel_arrangement/component), resolving overlaps by span length *across* categories (e.g. "Union Pacific" claims its text so the embedded word "Pacific" isn't separately mis-tagged as the 4-6-2 wheel-arrangement nickname — found and fixed via real testing). `classify_identification()`/`is_acceptable_for_strict_entity()` assign one of 4 tiers — exact / verified / illustrative (only when the asset's own `reconstruction_status="illustrative_substitute"` **and** a `reason_for_selection` is actually on record — an undisclosed substitution is correctly rejected, not silently waved through) / uncertain — and gate manufacturer/locomotive_class/component claims (the categories the user's own directive drew its examples from) at exact/verified/disclosed-illustrative only. Regression-tested against the real `loc:fsac.1a34807` record: its own `subject` field explains in parentheses that C&NW's "H class" was "a 4-8-4 Northern type (general railfan knowledge, not stated in this particular caption)" -- confirmed `classify_identification()` reads only `title`/`notes` (the source's own literal text), never `subject`, so that editorial aside can never be laundered back in as if the source itself said "Northern". `engine/director/railway_entities_selftest.py` (new, 13 real assertions) directly tests the user directive's own named examples against real committed manifest data: "EMD FT" vs. the real exact-match photo → exact; "EMD FT" vs. the real `ia:passenger_train` record (whose own subject says "model/railroad not named in the film") → uncertain, rejected; "Big Boy" vs. a generic unidentified steam photo → uncertain, rejected; "air brake" vs. an unrelated record → uncertain, rejected. All 13 pass. |
| Wired into the actual Director pipeline (`asset_matcher.match_asset_strict()`, `composer.py`) | ✅ | New `match_asset_strict()` wraps the existing bag-of-words `match_asset()` with the strict gate above; any strict-category claim the chosen asset can't support at an acceptable tier makes it return `None` (same "never force a weak/irrelevant match" contract `match_asset()` already had) so the caller falls back to a non-asset scene type instead of showing unrelated footage under a specific claim. `composer.py` now calls `match_asset_strict()` and records the real per-entity tiers in each scene's `verification_status` string. **Measured before/after on real data**: re-ran the Director against the real committed `projects/emd-ft-dieselization-test/` script+alignment+manifest (unchanged inputs) — scene count held at 26/26, but `loc:fsac.1a34711` (the real EMD FT washing photo) dropped from being asset-matched in 12/26 scenes to 9/26. Inspected the 3 sentences that changed: one about the 1939 demonstrator tour's departure, one about EMD's sales/order process, one about the tour's cross-country route — none of which the washing-roundhouse photo actually depicts; all three now correctly fall back to `historical-reconstruction`/`mechanical-cutaway` instead of silently reusing that photo under an unrelated narration beat. This is the concrete fix for the exact over-reuse limitation flagged honestly in §7 above ("converged on one strongly-matching photo for 12 of 26 scenes"). Re-ran `ranking_selftest.py`/`verify_selftest.py`/`railway_entities_selftest.py` after the change: all pass, zero regressions. No long-form render was performed — this was a Director-only (text/JSON) re-run, not a video render. |
| Visual verification workflow (`engine/research/cli.py` `extract-frame` / `set-visual-verification`) | ✅ | Two new subcommands close the gap left by `fetch`'s one-shot-at-fetch-time `--visual-verification-result`: `extract-frame --project P --asset-id X --time T --out PATH` pulls one real frame out of an already-cached video asset via `ffmpeg` so the orchestrating agent's own multimodal `Read` can actually look at it (fails loudly, not silently, if the asset isn't a video or `t` is past the file's end); `set-visual-verification --project P --asset-id X --result R --reasoning TEXT` updates an existing `SOURCES.jsonl` record's `visual_verification` field in place (idempotent, via the existing replace-by-`asset_id` mechanism), without re-fetching anything. **Tested end-to-end against real cached data** (a scratch copy of `projects/emd-ft-dieselization-test/research/`, not the committed project itself): extracted a real frame from the real cached `ia:CEP515` video at t=2.0s, **actually viewed it myself**, confirmed it genuinely shows a small steam-locomotive silhouette with a smoke plume on a flat horizon matching the record's own subject text, and recorded a real `verified` result through `set-visual-verification`; confirmed the record's other fields were preserved. One honest, non-bug observation from this test: round-tripping a record that predates this phase's new optional fields through `AssetRecord` reconstruction backfills them with their dataclass defaults (e.g. `reconstruction_status` appears explicitly as `"authentic"` where it was previously just absent) — harmless and already-correct for every such pre-existing record, since those are exactly the right default values, but worth knowing since any command that round-trips a record this way (not unique to these two new ones) will do the same. Also tested the `rejected` result path (prints a clear stderr note that a visually-rejected asset still passes `licensing.validate_license()` independently, since licensing and visual verification are separate gates) and the missing-asset-id error path. |
| Video content analysis — shot/segment selection within long footage (`engine/research/cli.py` `sample-frames`/`set-video-segment`, `engine/director/composer.py` `ensure_playable_video()`) | ✅ | Closes the exact gap the user's directive named: "find exact relevant timestamps inside long archival films rather than arbitrary excerpts." New `sample-frames --project P --asset-id X [--times T1,T2,... \| --count N] --out-dir DIR` extracts several real frames via `ffmpeg` across a cached video's duration (evenly spaced with a 5% safety margin off each end when `--count` is used, explicit timestamps otherwise) so the orchestrating agent can actually look at multiple points before picking one, rather than guessing a single timestamp. New `set-video-segment --project P --asset-id X --start S [--end E] [--reason TEXT]` records the chosen in/out point onto the asset's `video_start_seconds`/`video_end_seconds` fields (added in the earlier Phase-7 schema work but never wired to anything that consumed them until now) via the existing replace-by-`asset_id` mechanism. `composer.py`'s `ensure_playable_video()` was rewritten to actually honor these fields: it now seeks with `ffmpeg -ss` to `video_start_seconds` and clips to `video_end_seconds` (or a safe default length when only a start point is recorded), and its cache filename is now content-addressed by `{asset_id}_s{start}_d{duration}` instead of bare `{asset_id}` — fixing a latent cache-aliasing bug where the same long source file excerpted at two different segments for two different scenes would have silently collided on one cached clip. Exact prior behavior (return the source file unchanged) is preserved whenever `video_start_seconds` is absent/zero and the codec is already web-safe, so every asset fetched before this phase renders identically to before. |
| Real end-to-end test proving this gap was real, not hypothetical | ✅ | Tested against the real cached `ia:nps-video-grca-grand-canyon-railway-steam-doubleheader-legacy-minute` asset (111.5s). First tried a *guessed* segment (45–60s, picked without sampling) — the resulting clip showed modern diesel-era passenger cars, **not** the steam doubleheader the asset's own title describes. Then ran `sample-frames` for real (5 evenly-spaced frames), **actually viewed two of them myself** (t=1.0s: empty track; t=28.4s: the genuine two-locomotive steam doubleheader), and recorded the real, correct segment (`--start 26 --end 40`) via `set-video-segment`. This directly confirms the directive's concern — an arbitrary excerpt from a long archival film can show the wrong era/subject entirely — and that systematic frame sampling, not guessing, is genuinely necessary to fix it. |
| Real, pre-existing bug found and fixed during this task's integration testing: `asset_matcher.match_asset()` tie-break was manifest-list-order-dependent, not deterministic | ✅ fixed | While regenerating a scratch project's `asset_manifest.json` after a `set-video-segment` call (which, via the existing replace-by-`asset_id` mechanism, moves the updated record to the end of `SOURCES.jsonl`), an unrelated record (`ia:atsf-2-e-1-press-photo...`) was separately dropped by `licensing.validate_license()`, reshuffling list order — and the Director's asset choice for two *unrelated* sentences flipped as a result. Root-caused with a direct side-by-side test: three real assets (`ia:nps-video-grca-...`, `loc:fsac.1a34711`, `loc:fsac.1a34807`) tie at score=2 for a real sentence about steam-locomotive servicing, and `match_asset()`'s old tie-break (`if best is None or m.score > best.score`) silently kept whichever tied asset happened to appear *first* in the input list — an arbitrary, non-principled criterion, exactly the kind of "arbitrary" behavior the directive's Director-improvements section warns against. **Fix**: `match_asset()` in `engine/director/asset_matcher.py` now breaks ties deterministically by `asset_id` (lowest wins) instead of by list position; a real score difference still always wins outright regardless of `asset_id` — only genuine ties are affected. **Verified**: the real 3-way tie now picks the identical winner across 5 different manifest orderings (original, reversed, two hand-picked permutations, and a `random.seed(7)`-shuffled order) — new `engine/director/asset_matcher_selftest.py` (3 assertions, using the real production titles/subjects, not synthetic text) encodes this as a permanent regression test, since `asset_matcher.py` previously had no dedicated self-test at all. Re-ran the full Director against the real, committed `projects/emd-ft-dieselization-test/` script+alignment (unchanged) with both the original and a `random.seed(99)`-shuffled copy of its real 8-record `asset_manifest.json`: all 26/26 scenes produced **identical** asset choices between the two runs (0 differing scenes) — confirmed via a scratch copy, the real committed project itself was never touched. Re-ran `ranking_selftest.py`/`verify_selftest.py`/`railway_entities_selftest.py` after the fix: all pass, zero regressions. No long-form render was performed — this was a Director-only (text/JSON) re-run. |
| Director improvements: whole-script understanding, continuity, fallback hierarchy (`engine/director/asset_matcher.py`, `engine/director/composer.py`) | ✅ | Three concrete, separately-tested improvements, scoped narrowly per the user directive's own caution against "scene-type-count maximization" (chasing a diversity metric for its own sake rather than making genuinely justified choices) — none of these ever trade a real accuracy/score advantage for variety; they only resolve cases that were already ties, already-rejected, or already blind to the rest of the script. |
| → Fallback hierarchy: `match_asset_strict_ranked()` | ✅ | The old `match_asset_strict()` checked ONLY the single top bag-of-words candidate and gave up (no asset at all, forced fallback to a code-drawn scene) the moment that one candidate failed the strict railway-entity identification gate — even when a lower-scoring candidate would have actually passed. New `match_asset_strict_ranked()` walks the full ranked candidate list (via new `match_asset_ranked()`) and returns every candidate that passes the gate, best-first; `match_asset_strict()` is now a thin single-result wrapper over it, so every existing caller/test keeps working unchanged. **Verified with a constructed case proving the mechanism**: a sentence claiming "EMD SD40-2" against two candidates — a higher-scoring one (shares more generic vocabulary) that's actually an unnamed/different model (GP9), and a lower-scoring one that explicitly names the SD40-2 — correctly rejects the higher-scoring wrong-model candidate and falls through to the correct one, rather than abandoning the asset match. **Measured on the real `emd-ft-dieselization-test` project**: 0 sentences were actually rescued by this fix (the single top candidate already happened to pass or fail cleanly for all 26 real sentences) — an honest negative result confirming this fix changes nothing on existing real data while still closing a genuine, provable gap for future/other data. New `engine/director/asset_matcher_selftest.py` (did not exist before Task #29/#32) encodes the constructed case as a permanent regression test. |
| → Continuity / narrow visual-diversity: `select_asset_with_continuity()` | ✅ | Among candidates that are ALREADY tied for the single best score (and, via `match_asset_strict_ranked()`, already passed the identification gate), prefers one that wasn't just used in the immediately preceding scene. A non-tied repeat (the same asset is simply the clear best choice for consecutive sentences) is left exactly as-is — this only resolves an *existing* tie in the less-repetitive candidate's favor, never forces variety beyond that. **Measured on the real project**: one real scene (`s26-through-late-nineteen`, narrating the broad 1940s–50s industry-wide decline of steam, naming no specific locomotive) was about to repeat the EMD FT washing photo (`loc:fsac.1a34711`) for what would have been its 9th use across the script; a genuine score tie (score=2, both candidates sharing the terms "roundhouse"/"steam") let the Director instead pick `loc:fsac.1a34807` (a different real, already-identification-verified steam photo whose own caption literally mentions a roundhouse and live steam) — reducing that one asset's real reuse from 9/26 to 8/26 scenes, with the swap recorded honestly in that scene's `verification_status` ("visual-diversity note: ..."). Re-verified full determinism is preserved end-to-end with this logic active: ran the complete Director against the real script+alignment with the manifest in its original order vs. a `random.seed(123)`-shuffled copy — 0/26 differing scenes, identical forecast. 3 new self-test assertions cover: continuity correctly breaks a real tie; continuity never overrides a uniquely-highest real score; behavior with no previous scene (`prev_asset_id=None`) is unchanged from plain `match_asset()`. |
| → Whole-script understanding: forecast pre-pass in `generate_scene_plan()` | ✅ | Before this, the Director's per-sentence loop had zero look-ahead or look-behind of any kind beyond the immediately preceding chapter tag — a purely greedy, sentence-at-a-time process with no whole-script signal computed or recorded anywhere. A new pre-pass (deterministic entity extraction only — `--use-llm` is never invoked twice for the same sentence here, so this costs nothing extra and makes no duplicate API call) runs `match_asset_strict_ranked()` across every sentence in the script up front and tallies `asset_usage_forecast: {asset_id: predicted_count}`, logged when any asset would appear in 3+ sentences and written into the output as `plan["director_notes"]["asset_usage_forecast"]` for a human reviewer to check before the detailed per-scene render even starts. Documented honestly as a *forecast*, not a guarantee: the continuity adjustment above can still shift an individual scene's actual pick, so the real per-scene tally can differ slightly (confirmed on the real test project: forecast said `loc:fsac.1a34711`→9, actual came out 8, exactly matching the one continuity-driven swap above). |
| QC improvements + bounded auto-correction/re-render loop (`engine/qc/`) | ✅ | Three parts: a genuine, serious **pre-existing bug found and fixed** in the text-overflow check itself; a new "trust but verify" check connecting QC to the Director's own strict-identification gate for the first time; and a new bounded auto-correction module. None of this touches licensing/identification/historical-accuracy -- those stay human-review-only, exactly as before. |
| → **Real, serious pre-existing bug found and fixed**: `_text_overflow_driver.mjs` had NEVER actually detected any overflow, for any scene, ever | ✅ fixed | Found while building a real end-to-end test for the new auto-correction module (not a hypothetical): the driver's overflow condition read `box.x`/`box.y`/`box.w`/`box.h`, but **every real `engine/scenes/*.mjs` module's `window.TEXTS()`** (checked all 8 that implement it) emits `{x0, y0, x1, y1}` -- a field-name mismatch means `box.x`/`box.w` were always `undefined`, silently coerced to `0` via `?? 0`, so the overflow condition (`x < -24 \|\| ... \|\| x+w > 1944 \|\| ...`) was comparing `0`s against `0`s and could never be true. `check_text_overflow` had been an unconditional PASS for every scene in every project, in this check's entire existence, regardless of actual content. **Proof it was really broken**: built a real scratch test scene (measured-width caption box, mirroring `mechanical-cutaway.mjs`'s own real `ctx.measureText()` pattern) with a caption obviously too long to fit -- ran it through the REAL, unmodified driver, got `{"overflow": []}` every time. **Fix**: read `x0/y0/x1/y1` (the fields the contract actually uses, per `scene_plan_checks.py`'s own docstring and every real scene module). **Re-verified after the fix**: the same scratch test now correctly reports overflow; both real committed projects (`emd-ft-dieselization-test`, `steam-to-diesel-demo`) still PASS with the corrected logic (confirming their actual existing captions/titles -- already kept short via composer.py's own `truncate()` calls -- genuinely don't overflow; this wasn't previously-undetected real breakage in either shipped project, just an untested, inert check). |
| → New check: strict-identification consistency (`check_identification_consistency`, trust-but-verify) | ✅ | Before this, QC had ZERO independent knowledge of the Director's Task #27/#32 strict-identification gate -- nothing would catch a stale `scene_plan.json` (asset_manifest.json edited after the plan was generated) or a bug in that gate. This new check re-derives, from scratch, via `railway_entities.py` directly against the two files on disk, whether every strict-category claim a scene's narration names is still supported by that scene's actual currently-assigned asset. **Immediately found a real, genuine issue on first real-data run**: the real committed `emd-ft-dieselization-test/scene_plan.json` FAILED this new check -- 3 scenes say "Electro-Motive" but their asset's caption/notes only say "EMD FT" (the committed plan predates the Task #27 strict gate ever running against it). Root-caused as a second, smaller, genuinely-worth-fixing gap: `verify.py`'s `_KNOWN_VARIANTS` had no entry connecting "Electro-Motive" (the full company name) to "EMD" (its own standard abbreviation), even though `asset_matcher.py`'s own `ALIASES` dict already treats them as equivalent for scoring. **Fixed** by adding `"electro-motive"/"electro-motive division"/"general motors" -> ("emd",)/("gm",)` to `_KNOWN_VARIANTS` (a literal same-entity full-name/abbreviation pair, not a fuzzy guess -- same class of entry as the pre-existing `"emd ft": ("emd-ft", ...)`). Re-ran the new QC check after the fix: PASS, 11/11 strict claims re-verified. 2 new `verify_selftest.py` assertions (a positive case using the real `loc:fsac.1a34711` record's actual `notes` text, and a negative guard proving this isn't a general fuzzy manufacturer-matcher). |
| → New module: `engine/qc/auto_correct.py` -- bounded automatic error-correction | ✅ | Operates on `scene_plan.json` BEFORE the (expensive) final render -- a correction costs a few seconds of headless-browser probing, not a video encode; explicitly documented as NOT a post-render "re-render just the broken segment" loop (named honestly as not built this round, not silently assumed covered). Handles exactly 2 safe, mechanical defect categories, each bounded (≤3 whole-plan passes; text-overflow additionally capped at a fixed 5-rung truncation ladder) and never silently claiming success without re-running the real check: **(1) text overflow** -- shortens the offending scene's text param(s) (`caption`/`title`/`label`/`description`/`headline`/`subtitle`) via composer.py's own `truncate()`, re-probing after each step via the SAME real Playwright driver scene_plan_checks.py uses (not a heuristic guess), stopping the moment it genuinely passes; **(2) missing asset file** -- NEVER substitutes a different real asset (would re-introduce exactly the silent-substitution risk this project forbids) -- instead falls that one scene back to the same honest code-drawn scene type `composer.py` itself already uses when no asset matches (via the real `scene_selector.select_scene_type()`, not a new separate rule), with an explicit `AUTO-CORRECTED` note appended to `verification_status`. **Tested end-to-end against the real Playwright-based checks** (not mocked): a constructed scene with a genuinely-overflowing measured caption box was fixed and re-confirmed clean; a constructed scene with a dangling `imagePath` + unknown `asset_id` was correctly folded into ONE fallback correction (not two redundant ones) and re-confirmed clean, with `assets: []` and a different scene `type` in the output (never a replacement asset); a constructed GEOMETRY-only overflow (independent of text length, so no truncation could ever fix it) was honestly reported as still-failing after all 3 bounded attempts, never falsely claimed fixed. Dry-run against both real committed projects: 0 corrections needed (clean). |
| Regression test suite (`engine/tests/regression_selftest.py`, Task #34) | ✅ | New `engine/tests/` module, two parts. **(1) Aggregator**: `run_all_module_selftests()` runs the 4 existing per-module self-tests (`research.ranking_selftest`, `research.verify_selftest`, `director.railway_entities_selftest`, `director.asset_matcher_selftest`) via `importlib`, so there is finally one single command that runs every self-test this project has built across Phase 7, instead of 4 separate invocations someone has to remember. **(2) New cross-module regression scenarios** (6), targeting exactly the categories named in the task itself: `scenario_similar_locomotives_sd40_vs_sd40_2`, `_f7_vs_ft`, `_gp7_vs_gp9` -- each asserts a claim about one specific locomotive model does NOT falsely verify against a caption that only names a close sibling model (e.g. "EMD SD40-2" must not verify against a caption that says only "EMD SD40"), using `verify_locomotive_claim()` directly, in both directions. `scenario_misleading_vague_title_not_exploited` -- a real measured BEFORE/AFTER: a constructed asset with a generic, enticing-sounding title ("Powerful Diesel Giants of the Santa Fe Railway") but a subject field that explicitly states the specific model is not named; the bag-of-words `match_asset()` (BEFORE/old behavior) scores it `>=2` and would have matched it, while `match_asset_strict()` (AFTER/current behavior) correctly rejects it outright -- a permanent regression guard for the exact "misleading titles" failure mode the task is named for. `scenario_licensing_and_identification_both_gate_together` -- 3 constructed `AssetRecord`s (passes both gates / fails licensing only / fails identification only) confirm `rank_with_scores(strict=True)` keeps ONLY the one record that passes BOTH, not either alone -- directly testing that the two independent hard gates (Task #30's licensing gate, Task #27's identification gate) actually compose correctly together rather than only being tested in isolation. `scenario_text_overflow_driver_field_names` -- a permanent Python-side regression guard mirroring the FIXED `_text_overflow_driver.mjs` condition exactly (same `x0/y0/x1/y1` field reads, same margin/canvas constants), run against both a real safe box and the real overflow-box shape found while fixing that bug, so a future edit that regresses the field names back to `x/y/w/h` is caught here even without spinning up headless Chromium. **Verified the harness itself is real, not a rubber stamp**: ran the unbroken suite (`python3 -m tests.regression_selftest` from `engine/`) -- all 4 module self-tests + all 6 scenarios pass, process exits 0; separately, in an ad-hoc check, monkeypatched one scenario in `REGRESSION_SCENARIOS` with a deliberately-failing function and confirmed `run_regression_scenarios()` printed a `FAILED:` line with a full traceback for that one scenario, correctly continued running and passing the other 5, and returned `False` overall -- proving the suite actually detects and reports a real failure rather than always reporting success. No long-form render was performed or required for this task. |
| Resumable/checkpointed rendering for interrupted production runs (`engine/render/capture.mjs`, new `engine/render/run_production.py`, Task #35) | ✅ | Before this, a full production run had no single resumable entry point at all: `capture.mjs` only checkpointed a whole scene's render as one atomic unit (its pre-existing `.done` marker), and nothing above it tracked which of potentially dozens of scenes in a long-form plan were already finished -- a crash midway through, e.g., scene 15 of 26 meant a human had to reconstruct that state by hand, and interrupting one particularly long single scene (duration is unbounded per-scene, per the memory-management testing in Task #22) threw away that entire scene's render, not just its unfinished tail. Two layers, each independently real-tested. |
| → Layer 1: intra-scene chunked checkpointing in `capture.mjs` | ✅ | Frames are now rendered and encoded in fixed-length chunks (new `--chunk-seconds`, default 10s), each written to its own `<out>.chunk<i>of<n>.mp4` + a matching `.done` marker, then losslessly concatenated (ffmpeg concat demuxer, `-c copy`, the same technique `render/assemble.mjs` already uses to join whole scenes) into the final output once every chunk is present; chunk files are deleted only after that concat succeeds. This needs no special handling across chunk boundaries because the render contract (`window.render(t)` is a pure function of `t`) already guarantees each frame is independent of the others. **Real, serious pre-existing bug found and fixed in the same code path**: the whole-scene `.done` marker was hashed from the input HTML file's mtime+size alone -- changing only `--fps`/`--size`/`--encoder` between two runs of the *same* unchanged scene would have incorrectly reused a stale, differently-encoded output. Fixed by hashing the HTML's actual byte content plus fps/size/encoder together (content, not mtime, so an orchestrator that regenerates byte-identical HTML on every resume attempt -- which `run_production.py` below does -- can't spuriously invalidate a correct checkpoint either). **Tested for real, not with a hypothetical**: built a real 24s test scene (production `locomotive-spec-card` type, no mocks) at `--chunk-seconds 5` (5 chunks) and ran it to completion normally (5/5 chunks rendered, concatenated, cleaned up, 240/240 frames, correct 24.000s duration). Re-ran it unchanged: skipped entirely via the whole-scene marker (near-instant). Then **genuinely interrupted it mid-render** with `timeout -s TERM 7` (a real SIGTERM mid-chunk-2, not a simulated/injected failure) -- confirmed chunk 1's `.mp4`+`.done` survived on disk and chunk 2 was correctly incomplete/absent; re-running (no special flag, just the same command) logged `chunk 1/5 already rendered (resumed, skipping frames 0-49)` and rendered only chunks 2-5. Verified the resumed output is correct: identical frame count/duration (240 frames/24.000s) to the uninterrupted run, and `ffmpeg ssim` between the two outputs measures 0.9998 (effectively identical; the tiny residual difference is expected since each chunk is independently CRF-encoded by a separate ffmpeg process at the chunk boundary). Also re-tested against a real committed-project scene (`archival-photo` with the real `loc:fsac.1a34711` photo asset, full 1920x1080/24fps/13s) to confirm the chunking logic isn't only exercised by synthetic canvas-text scenes -- renders correctly end-to-end (312/312 frames, correct duration). |
| → Layer 2: new top-level orchestrator, `engine/render/run_production.py` | ✅ | Drives the full build-HTML → capture (per scene) → assemble → audio-mix pipeline for one `scene_plan.json` as a single command, safely re-runnable after any interruption. Resume model is deliberately "disk is the source of truth, not a side ledger": it writes `checkpoint.json` into `--work-dir` purely as a human-readable progress report (per-scene timings, last error) -- it is **never** consulted to decide what to skip. That decision is always re-derived from the real artifacts on disk: `capture.mjs`'s own content-hash markers for each scene, and output-newer-than-inputs checks for assemble/mix. Deleting `checkpoint.json` therefore cannot cause either a silent skip of unfinished work or a wasteful re-render of finished work. If any scene fails, every *other* scene still renders (so one bad scene doesn't block the rest), then it exits non-zero and explicitly skips assemble/mix (an incomplete segment set can't be honestly assembled) rather than silently producing a broken or partial final file. **Real, serious bug found and fixed while testing this exact mechanism**: the assemble step's own segment-list file is rewritten (same content, fresh mtime) on every invocation to feed `assemble.mjs`, which was making the output-newer-than-inputs check see it as "stale" on literally every resume, forcing a full re-assemble (and, by cascading through the newly-rewritten `silent_cut.mp4`'s mtime, a full re-mix too) every single time -- defeating those two layers' checkpointing entirely. The exact same class of bug `capture.mjs`'s own content-hash fix (this same task) addresses for scene HTML, caught here independently. Fixed by judging staleness only against the real scene segment files, never the regenerated list file. **Tested end-to-end for real** with a real 4-scene plan (`chapter-transition` x2, `locomotive-spec-card`, `historical-timeline` -- real production scene types, no mocks) plus a synthetic music bed, all in scratch, nothing committed: (1) a full clean run produced a correct, fully mastered/muxed final MP4 (23.000s, -14.00 LUFS, verified peak); (2) re-running the identical command afterward completed in 1.7s (down from 18.1s) by skipping every single phase, confirming the list-file bug fix; (3) a real `timeout`-interrupted run (SIGTERM mid-scene-2) left scene 1 complete and scene 2 at 2/3 chunks, confirmed via disk inspection; resuming skipped scene 1 entirely, resumed scene 2 from its last completed chunk, rendered scenes 3-4 fresh, and produced a correct final file; (4) a deliberately broken scene (`type: "does-not-exist"`) correctly rendered the other 3 scenes, reported the one failure clearly, skipped assemble/mix, and exited non-zero with no partial `final.mp4` written; fixing just that one scene and re-running correctly skipped the 3 already-good scenes and only re-rendered the previously-failed one, then completed assemble/mix successfully. Re-ran `engine/tests/regression_selftest.py` (Task #34) after all of this work: still passes, zero regressions (expected, since these changes are isolated to the render layer and untouched by that suite). No long-form production render was performed or required for this task -- all testing used short scratch fixtures and real-but-brief existing assets. |

## 10. External dependencies / credentials that will be needed later

- `NARA_API_KEY` (free, email `Catalog_API@nara.gov`) — for the NARA adapter; implementation confirmed complete and live-reachable, blocked only on this key
- `EUROPEANA_API_KEY` (free, https://pro.europeana.eu/get-api) — same, for Europeana
- `DPLA_API_KEY` (free, `POST https://api.dp.la/v2/api_key/<email>`) — same, for DPLA
- `PEXELS_API_KEY` (free, https://www.pexels.com/api/) — same, for Pexels (non-archival stock fallback)
- `PIXABAY_API_KEY` (free, https://pixabay.com/api/docs/) — same, for Pixabay (non-archival stock fallback)
- None of the above are currently blocking end-to-end production: the Director and render pipeline work fully on the key-free sources (IA/LOC/Commons/Google Patents) plus the honest code-drawn fallbacks; these 5 simply widen real-asset coverage once available. They'll be requested via `request_credential` if/when the user wants that wider coverage, not speculatively now.
- No paid assets, no payment authorization needed so far.

## 11. Known limitations to report honestly (do not overclaim)

- The Director (§4) is a rule-based v1 covering 7 of 25 scene types with regex/keyword entity extraction and bag-of-words asset matching (not NLP, not semantic search) — real, working, and independently verified, but a narrower slice of "intelligence" than the name suggests. See §4 for the honestly-documented weak-match case found during review.
- `edge-tts` does not work in this container (aiohttp/proxy TLS trust gap); `espeak-ng` is used instead for all *test* narration — this has no effect on the final system, which accepts the user's own real recorded VO. Forced alignment itself is untested against a real human voice recording (only synthetic espeak-ng narration so far).
- No GPU is present in this dev container; NVENC path is implemented but unverified on real hardware. RTX 4060 optimization claims are code-level only until tested on such hardware.
- (Resolved — see §3) The `archival-film-presentation.mjs` edge artifact is fixed: it was a real source-footage scan artifact, not a LOCOSTATION rendering bug.
- Research-adapter expansion (NARA, Europeana, DPLA, Pexels, Pixabay, museum/manufacturer sources, ranking, locomotive-model verification, unified licensing validation, fallback-chain wiring) is complete and independently re-verified (see §1); the 5 key-gated sources remain 🔒 only on free API keys, not on missing code.
- Wikimedia Commons, while fully implemented, was observed completely rate-limited (HTTP 429 on every search/download, including plain API probes) for an entire multi-hour test session on this container's shared egress IP — a real, environment-specific network condition, not a code defect, but worth knowing if a production run on this same infrastructure comes up short on Commons assets.
- QC's locomotive-model/period/licensing checks depend on the research module's `verify.py`/`licensing.py`, both of which now exist and are independently verified (see §1, §6); `scene_plan_checks.py`/`qc_report.py` correctly reference them rather than silently skipping.
- The Director's bag-of-words asset matcher (§4), when a script repeats a few strong keywords many times, can converge on reusing one strongly-matching asset across most matched scenes instead of spreading usage across the available pool — demonstrated at full 21-sentence/26-scene scale in the §7 end-to-end test (12 of 26 scenes used the same single photo) and correctly caught by the project's own repeated-footage QC check, not hidden by it. A real, reproducible limitation of the current (non-semantic) matcher design, not a bug.

---
*Next update: after Forced Alignment pipeline (§2) and first new scene-type batches (§3) land.*
