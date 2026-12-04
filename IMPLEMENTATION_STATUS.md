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
| Google Patents | 🔶 | Used once manually for demo (`patents.google.com/xhr/query`); no formal adapter module/CLI integration yet |
| NARA (National Archives Catalog API) | ⬜ | Not started |
| Europeana | ⬜ | Not started |
| DPLA | ⬜ | Not started — **needs API key** (free, self-service; will request via request_credential if/when adapter is being live-tested) |
| Pexels | ⬜ | Not started — **needs API key** |
| Pixabay | ⬜ | Not started — **needs API key** |
| Railway museum / manufacturer / historical-society archives | ⬜ | No standard API; needs a per-site adapter pattern (likely scrape+manual-rights-review template) |
| Intelligent ranking across sources | ⬜ | Not started |
| Locomotive-model verification (cross-reference claimed model/class against caption text + known specs) | ⬜ | Not started |
| Licensing validation (structured, machine-checkable) | 🔶 | Each adapter judges rights, but no unified validator/report step yet |
| Fallback strategy chain (archival → licensed stock → clearly-labeled AI reconstruction) | ⬜ | Not started |

## 2. Forced Alignment (spec item B)

| Item | Status | Notes |
|---|---|---|
| Test narration generator | ✅ | `espeak-ng` confirmed working offline (edge-tts blocked by aiohttp/proxy TLS trust issue — documented, not a credential problem, root cause is aiohttp needing code-level `trust_env=True`) |
| Word-level alignment pipeline | ⬜ | Not started — next task in progress |
| Validated against test script + generated narration | ⬜ | Pending pipeline build |

## 3. Scene Types (spec item D — 24 total)

Implemented (7):
1. ✅ `fullscreen-footage` — archival video, Ken-Burns-free direct playback + caption
2. ✅ `archival-photo` — Ken Burns pan/zoom photo
3. ✅ `document-reveal` — zoom-to-focus-region spotlight on document/photo
4. ✅ `locomotive-spec-card` — data card with animated spec rows
5. ✅ `chapter-transition` — full-bleed title card
6. ✅ `engineering-cutaway` — steam vs diesel-electric mechanical comparison (real slider-crank kinematics)
7. ✅ `route-map` — lat/lon locator map, no borders, schematic-labeled

Not yet built (17, grouped into batches — see §7 Pending Work):
8–12. `cinematic-opening-montage`, `archival-film-presentation`, `photograph-parallax`, `historical-timeline`, `cinematic-closing-sequence`
13–17. `engineering-blueprint-animation`, `mechanical-cutaway`, `exploded-mechanical-assembly`, `mechanical-operating-cycle`, `force-energy-visualization`
18–21. `3d-terrain-visualization`, `railway-network-schematic`, `animated-statistical-comparison`, `infrastructure-explanation`
22–24. `locomotive-introduction`, `document-text-highlighting`, `locomotive-comparison`, `historical-reconstruction` (4 items — list totals 24 incl. the 7 above)

Each new scene type requires, before being marked ✅ here: functional renderer, config schema, ≥2 composition variations, an actual rendered test frame/clip inspected via screenshot, and a QC pass.

## 4. Intelligent Documentary Director (spec item C)

| Item | Status |
|---|---|
| Script entity/subject extraction | ⬜ |
| Scene-type selection logic | ⬜ |
| Asset-to-scene assignment | ⬜ |
| Automatic `scene_plan.json` generation from script+alignment | ⬜ |
| Shot timing / camera-move / transition decisions | ⬜ |

All ⬜ — not started. Depends on Forced Alignment (§2) for timing and benefits from more scene types (§3) existing first, but entity-extraction/scene-selection logic itself can be built in parallel.

## 5. Engineering Accuracy (spec item E)

| Item | Status |
|---|---|
| 2D slider-crank steam mechanism (real kinematics) | ✅ (in `engineering-cutaway.mjs`) |
| Diesel-electric power-transmission schematic | ✅ (in `engineering-cutaway.mjs`, honestly labeled schematic) |
| Additional engineering modules (blueprint animation, exploded assembly, operating cycle, force/energy viz) | ⬜ — tracked under §3 scene types 13-17 |
| 3D engineering visualization | ⬜ — not started; no 3D scene exists yet (Three.js is installed as a dependency but unused so far) |

## 6. Quality Control (spec item F)

| Check | Status |
|---|---|
| Black-frame detection | ✅ |
| Loudness/peak/clipping | ✅ |
| File sanity / resolution / fps / aspect | ✅ |
| Exact/near-duplicate asset detection | ⬜ |
| Repeated-footage detection (reuse across scenes) | ⬜ |
| Locomotive model verification | ⬜ |
| Historical period verification | ⬜ |
| Asset licensing verification (structured) | ⬜ |
| Text overflow detection | ⬜ |
| Missing-asset detection | ⬜ |
| Mechanical plausibility checks | ⬜ |
| Narration sync checks | ⬜ — depends on Forced Alignment |
| Audio quality checks beyond loudness | 🔶 (loudness done; no noise/clipping-source analysis) |
| Visual consistency checks | ⬜ |
| Automated vs. manual-review labeling | ⬜ — needs to be added as checks are built |

## 7. Long-Form Production (spec item G)

| Item | Status |
|---|---|
| Segmented rendering | ✅ (demo built 14 independent segments) |
| Checkpoint/resume (`.done` hash files) | ✅ |
| Caching | ✅ (asset cache dirs used in demo) |
| Individual scene re-render | ✅ (implicit via checkpoint mechanism) |
| Hardware acceleration (NVENC) | 🔶 — probed with fallback, never actually exercised on real NVENC hardware (this container has no GPU) |
| Memory management for long renders | ⬜ — untested at scale |
| Automated 3–5 min end-to-end test, scenes from automatic Director | ⬜ — blocked on Director (§4) existing |
| Full 20–30 min workflow test | ⬜ — blocked on above |

## 8. Permanent Style Registration (spec item H)

⬜ Not yet done. Per the authorization: registration happens once the broader system has real, tested capability to show — not a placeholder registration. Demo-stage style frame/identity exists and could be registered now as a first version; full registration with production capability claims will follow once §4/§7 end-to-end tests succeed.

## 9. External dependencies / credentials that will be needed later

- DPLA API key (free self-service) — for item A's DPLA adapter
- Pexels API key (free) — for item A's Pexels adapter
- Pixabay API key (free) — for item A's Pixabay adapter
- None of the above are blocking current work; they'll be requested via `request_credential` at the point each specific adapter is being live-tested, not speculatively now.
- No paid assets, no payment authorization needed so far.

## 10. Known limitations to report honestly (do not overclaim)

- The system cannot yet go from "script + VO" to a finished film automatically — the Director (§4) and most scene types (§3) and QC (§6) are not built. The 92s demo was scene-by-scene hand-assembled.
- `edge-tts` does not work in this container (aiohttp/proxy TLS trust gap); `espeak-ng` is used instead for all *test* narration — this has no effect on the final system, which accepts the user's own real recorded VO.
- No GPU is present in this dev container; NVENC path is implemented but unverified on real hardware. RTX 4060 optimization claims are code-level only until tested on such hardware.
- 3D visualization is entirely unbuilt despite Three.js being installed.

---
*Next update: after Forced Alignment pipeline (§2) and first new scene-type batches (§3) land.*
