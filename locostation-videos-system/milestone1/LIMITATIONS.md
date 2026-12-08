# Limitations — Milestone 1

An honest account of what this milestone does not yet do, or does with a disclosed shortcut.

## Source resolution

- **Photographs**: the public Library of Congress API served at most ~1024px on the long edge for
  the Jack Delano FSA/OWI color collection within the time available. A higher-resolution master may
  exist through LOC Duplication Services, but is not fetchable over plain HTTP. At 1920×1080 display,
  this sits inside the engine's own QC upscale budget (`max_scale: 1.6` for `photo`), so nothing in a
  rendered frame silently exceeds the project's own quality bar — but a future production pass should
  seek higher-resolution masters for anything shown large or held a long time.
- **Footage**: archive.org's "passenger_train" item (Prelinger Archives) tops out at 640×480 — the
  only master file available for that item, at any resolution, on the platform. To present it as true
  full-screen 16:9 (not pillarboxed 4:3), `tools/clipprep.py` center-crops to 16:9 and then applies a
  2x Lanczos upscale before extraction, so the final on-screen upscale factor stays modest (1.5x at
  1920px display) and is disclosed here rather than silently exceeding budget. This is interpolation,
  not added real detail. A production pass should source a higher-resolution film-scan restoration if
  one exists, rather than reuse this web-resolution transfer at length.
- One brief moment in `streamliner_approach_1940` (roughly its first few seconds) shows a visible
  double-exposure/ghosting artifact. This was confirmed to be present in the original archive.org
  source frame itself (checked directly, before any processing) — it is a characteristic of this
  particular 1940 compilation reel, not a defect introduced by this pipeline.

## Map

`map.js` draws a flat equirectangular projection with a cosine-latitude correction — a readable
schematic chart, explicitly not an attempt at full relief/terrain realism. This is a smaller scope
than the Rasheed History engine's `mapbake.py` (which bakes real terrain relief from elevation data).
The route itself is always disclosed on-screen as a schematic connector between real city
coordinates, never as actual track geometry — but the base map's terrain is flat-shaded by state
polygon, not relief-shaded.

## Locomotive specification confidence

The Santa Fe "Super Chief" locomotive shown in the locomotive-introduction frame is identified as an
EMD E-series diesel-electric in A1A-A1A configuration — accurate for the type and era, but the exact
sub-class (E1/E3/E6) of the specific unit in this 1943 photograph was not independently verified
against a roster, so the on-screen specs deliberately stay at the level of claim that is fully
supportable ("EMD," "diesel-electric," "A1A-A1A") rather than naming a specific sub-model.

## Scope not attempted this milestone

- Narration/voice-over sync (`window.EV`, `TEXTS(t)` exist in the engine but are not exercised here —
  the demo is silent, per the brief).
- The "technical/historical comparison" and "historical timeline" scene families, and dedicated
  opening/closing montage modules (the title card and closing diagram serve that role at small scale
  for this milestone only).
- Full production-scale asset sourcing (only enough real material was sourced to build the six
  required style frames and one real-footage demo — not a working set for a 20–30 minute film).
- Any audio (music, narration, sound design) — explicitly out of scope per the brief for milestone 1.

## What was not cut corners

- No AI-generated imagery was used anywhere.
- No placeholder, fake, or mismatched locomotive stands in for a real one.
- No missing-asset warnings or debug output appear in the rendered output.
- Every photograph, film frame, and drawing is a real, licensed, provenance-recorded primary source.
