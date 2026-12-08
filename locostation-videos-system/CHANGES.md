# CHANGES — what was reused, adapted, or dropped

LOCOSTATION is a new, independent project. It does not modify the Rasheed History system or the
Lemo-Opuscar library; it borrows techniques from both, by copying and re-theming code into this
project's own `demo/engine/`. This file is the honest record of what came from where.

## From the Rasheed History engine (`core.js`, `camera.js`, `transitions.js`, `film.js`)

| Component | Status | Notes |
|---|---|---|
| `camera.js` | Reused near-verbatim | Fully generic cinematography (monotone-cubic keyframes, log-space zoom, drift). No evidence-desk content to remove. |
| `film.js` | Reused near-verbatim | Fully generic scene runner / transition compositor. |
| `core.js` maths, QC registry, text/shape helpers | Reused | `clamp/seg/lerp/easing`, `qcBegin/qcEnd`, `txt/wrap/para`, `line/rect/fill/poly`, `img/cover/contain`. |
| `core.js: leader()` | Reused, renamed | Was an evidence-ring annotation leader; now a plain copper-coloured pointer line, no "ring" framing. |
| `core.js: placeCard()` | Reused, re-themed | Newsreel-style place/date card, used once per scene — not an evidence authenticity tag. |
| `core.js: buildMaterials/grain/filmic/liftShadow/ground/vignette/flash/highlight/plate/printObj` | Reused | The one approved grade (`filmic()`) is explicitly documented as never tinting toward sepia and never desaturating — this was checked against the Rasheed original and confirmed it already met that bar; nothing needed loosening. |
| `transitions.js: cut/flash/mask/iris/focus/dip/dissolve/match` | Reused | — |
| **Dropped**: `desk()`, `ring()/ringBox()`, evidence-status `tag()` with authenticity chips, halftone backdrop, index cards | Not carried over | These are the specific "crime-investigation desk" devices the brief named for removal. |
| **Dropped**: constructivist diagonal "band" and collage "paper" transitions | Not carried over | Named in the brief as kino-montage's aggressive/constructivist aesthetic to remove. |
| `scenes/common.js` pattern | Adapted | Kept the general shape (typed captions with QC ids, a name/spec plate, a statement caption, raw-coordinate helpers). Replaced the evidence-desk `namePlate`/index-card look with a plain lower-third name plate and a mono spec row. |
| `scenes/footage.js` frame-cache/playlist technique (`CACHE`, `frame()`, `plan()`, `at()`) | Reused near-verbatim | This is generic "scrub real video frames deterministically" logic, not an evidence-desk device. Dropped the desk surround and the freeze-to-print-with-nameplate device (kept a plain `namePlate` for that case instead). |

## From Lemo-Opuscar (`MY-STYLES.md` convention; kino-montage, archive-lighttable, precise-mechanism, map-explainer, blueprint, newsreel)

| Borrowed from | What | Status |
|---|---|---|
| kino-montage | Provisional base (restrained version) | Its constructivist aesthetics and aggressive cutting are explicitly **not** carried over, per the brief. What remains is the general idea of a confident condensed-type, steel-toned industrial frame. |
| archive-lighttable | Full-bleed photograph/document presentation, minimal framing | Informed `photograph.js` / `document.js`'s "plate in frame, no decorative border" rule. |
| precise-mechanism | "Colour is the structure; cut and animate truthfully" | Directly shaped `mechanism.js`'s steam/diesel-electric diagram: only the parts that truly move, move; nothing is animated for effect. |
| map-explainer | Real-data chart, honest projection notes | Shaped `map.js`'s on-screen honesty notes ("ROUTE SCHEMATIC · NOT TRACK GEOMETRY", "U.S. CENSUS BUREAU STATE BOUNDARIES"). |
| blueprint | A sheet, drafted in order | Shaped the two-panel, labelled-in-sequence layout of `mechanism.js`. |
| newsreel | Plain place/date caption card | Directly the model for `core.js: placeCard()`. |
| `render/serve.mjs`, `render/page.mjs`, `render/sheet.py` | Reused, lightly adapted | `page.mjs` changed to `import {chromium} from 'playwright'` (not `playwright-core`) and simplified (no WebGL-lost detection, not needed for a Canvas2D-only engine). `serve.mjs` and `sheet.py` are unchanged in logic. |
| `render/video.mjs` | Simplified | Dropped the multi-worker/lock-file machinery (Opuscar's version supports long renders); this demo is one worker, one 45–60s pass. |

## Reimplemented rather than reused, on purpose

- **`mechanism.js`** is flat Canvas2D, not three.js. At the level of diagram this milestone needs (a
  slider-crank; a generator feeding a traction motor), a true 3D engine would have added complexity
  without adding honesty or clarity — the brief's own standard for when to reach for 2D vs 3D.
- **`map.js`** is a schematic equirectangular chart with a cosine-latitude correction, not a baked
  terrain-relief render. This is a smaller scope than Rasheed's `mapbake.py` pipeline; it is disclosed as
  a limitation in `milestone1/LIMITATIONS.md`, not hidden.

## New in LOCOSTATION, not derived from either source

- `engine/tokens.json` — the LOCOSTATION design tokens (palette, grade, type, motion, QC budgets).
- `scenes/locomotive.js` — locomotive introduction + Whyte-notation wheel diagram
  (`wheelDiagram()`), generalised to handle both ordinary (3-group) and articulated (4-group, e.g.
  Union Pacific Big Boy's 4-8-8-4) notations.
- `scenes/map.js`'s real US Census Bureau state-boundary data integration and route-plotting.
- `tools/prep.py` — crops the Library of Congress slide-mount border off a raw scan using a
  content-variance scan, rather than a fixed-pixel crop.
- `tools/clipprep.py` — crops archival 4:3 footage to 16:9 and extracts a JPEG frame sequence,
  disclosing the modest Lanczos upscale it applies (see `milestone1/LIMITATIONS.md`).
