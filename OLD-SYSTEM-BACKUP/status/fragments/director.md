# Intelligent Documentary Director — status

New module: `engine/director/`. Turns a plain-text script + a real forced-alignment JSON
(`engine/alignment/align.py`) + a real `asset_manifest.json` (`engine/research/manifest.py`) into
an automatically-generated `scene_plan.json`, in exactly the hand-written format every example in
this project has used so far (`projects/steam-to-diesel-demo/scene_plan.json`). This closes the
one remaining piece listed in `IMPLEMENTATION_STATUS.md` §4/§10 ("the system cannot yet go from
script + VO to a finished film automatically").

## Files built

- `engine/director/script_parser.py` — splits a script into sentences using the *identical*
  regex algorithm as `align.py`'s own `split_sentences()` (deliberately duplicated, documented in
  the module docstring), so sentence text matches 1:1 against the alignment JSON's `sentences`
  field.
- `engine/director/entity_extractor.py` — deterministic regex/keyword extractor: years/decades,
  candidate proper-noun phrases (capitalized multi-word runs + a small hand-curated
  railroad/manufacturer fragment list + bare all-caps abbreviation tokens), and a one-of-six
  subject tag per sentence via keyword-hit counting with a fixed tie-break priority. The module
  docstring is explicit that this is NOT NLP/NER and will miss/mis-tag things a real model would
  catch.
- `engine/director/scene_selector.py` — a fixed, commented priority list of rules mapping
  (entities, subject tag, duration, matched-asset-type) to one of 7 scene types:
  `engineering-cutaway`, `route-map`, `historical-timeline`, `mechanical-cutaway`,
  `archival-photo`, `fullscreen-footage`, `historical-reconstruction` (always-valid final
  fallback). The docstring lists which of the other 18 scene types are deliberately NOT wired in
  for v1 and why (mostly: they need real structured data — outline geometry, numeric specs,
  callout coordinates — that this heuristic has no honest way to invent from prose).
- `engine/director/asset_matcher.py` — bag-of-words text-overlap scoring of a sentence (+
  extracted entities, + a small alias table like EMD↔Electro-Motive) against each asset's
  `subject`/`title` fields. Returns `None` (no match) below a documented `MIN_MATCH_SCORE=2`
  threshold rather than ever forcing the best-available-but-weak match — this was exercised for
  real (see below): one real sentence in the test script scored too low on every asset and
  correctly fell back to a code-drawn scene instead of being given an irrelevant photo.
- `engine/director/composer.py` — main entry point / CLI
  (`python3 composer.py --script --alignment --assets --out [--title] [--topic] [--use-llm]`).
  Wires the above together, builds exact per-scene-type params, assigns stable `s01-<slug>` ids,
  writes honest `verification_status` strings (asset-matched + heuristic score, or no-match +
  code-drawn-fallback, plus a "NEEDS MANUAL REVIEW" suffix when extraction found nothing at all),
  varies `panDirection`/`cameraMove` round-robin across consecutive photo/video scenes
  (visual-diversity discipline), and auto-inserts a `chapter-transition` scene whenever the
  subject tag crosses between the four "chapter-worthy" categories (engineering/mechanical,
  geography/route, people/labor, chronology/history). Also transcodes matched video assets that
  aren't in a browser-playable codec (detected via `ffprobe`, e.g. the demo's raw `.mpg` files)
  into a short web-safe mp4 before handing a `videoPath` to any scene, caching the result by
  asset id.
- `engine/director/llm_assist.py` — the optional `--use-llm` enhancement: calls the Anthropic API
  (model `claude-sonnet-5-5`, falling back to `claude-sonnet-4-5` on rejection) for entity/
  subject-tag extraction only, never for asset matching or timing. Every failure mode (no key, no
  `anthropic` package, network/auth error, bad response shape) is caught and falls back to the
  deterministic path; this is enforced in two places (`llm_assist.llm_extract()` itself returns
  `None` rather than raising, and `composer.maybe_llm_extract()` wraps the call in `try/except`
  as a second line of defense).

## Real end-to-end test (not fabricated — every command below was actually run)

1. Used the project's own real fixture, `engine/alignment/test_fixtures/test_script.txt` (the EMD
   FT 1939 demonstration-tour script, 4 sentences, 73 words).
2. Generated real narration: `espeak-ng -v en-us -s 150 -w narration.wav "$(cat script.txt)"`
   (33.655s, confirmed via `ffprobe`).
3. Ran the real alignment pipeline: `python3 engine/alignment/align.py --script script.txt --audio
   narration.wav --out alignment.json` — produced real monotonic sentence timings (e.g. sentence 1
   spans 0.0–9.44s, sentence 4 spans 27.0–33.64s).
4. Ran the real asset source: `projects/steam-to-diesel-demo/asset_manifest.json` (7 real records,
   files on disk under that project's `cache/`).
5. Ran composer.py end to end:
   ```
   python3 engine/director/composer.py --script script.txt --alignment alignment.json \
     --assets projects/steam-to-diesel-demo/asset_manifest.json --out scene_plan.json \
     --title "The FT Demonstrator" --topic "EMD FT 1939 demonstration tour"
   ```
   Result (7 scenes, real decisions, not hand-tuned afterward):
   - S1 ("...Electro-Motive sent a single demonstrator...diesel power could replace steam.") →
     `engineering-cutaway` (steam+diesel comparison rule fires, overriding a real asset match that
     *was* found — the EMD FT photo, score 6 — because a fabricated numeric comparison would be
     less honest than the existing schematic).
   - auto-inserted `chapter-transition` ("THE ROUTE") — subject tag changed engineering→geography.
   - S2 ("The locomotive, numbered 103, pulled test trains...") → `fullscreen-footage` using
     `ia:CEP515` (a real 1936 steam-train clip, matched score 2 on "locomotive"/"steam" — honestly
     generic, not unit-specific, which is exactly the heuristic's documented limitation).
   - auto-inserted `chapter-transition` ("THE PEOPLE") — geography→people/labor.
   - S3 ("Railroad officials watched carefully, timing runs and checking fuel costs...") → no
     asset cleared the match threshold → `historical-reconstruction` (honest code-drawn fallback,
     narration text shown as body copy, on-screen "ILLUSTRATIVE RECONSTRUCTION" disclaimer).
   - auto-inserted `chapter-transition` ("THE TIMELINE") — people/labor→chronology/history.
   - S4 ("Within two years, the FT had convinced most major railroads...") → `archival-photo`
     using `loc:fsac.1a34711` (real EMD FT photo, score 7 via the EMD/Electro-Motive/FT alias
     matches). Amusingly, the real photo's own nose number plate reads "103" — a genuine
     coincidence the matcher had no way to know about, not something it reasoned about.
6. Ran the real QC tool against the output:
   ```
   python3 engine/qc/scene_plan_checks.py scene_plan.json \
     projects/steam-to-diesel-demo/asset_manifest.json \
     --project-root projects/steam-to-diesel-demo
   ```
   Result: **PASS** on all 4 automated checks (missing-asset, repeated-footage, aspect-ratio,
   text-overflow); section 5 correctly reports that `verify.py`/`licensing.py` exist and run at
   acquisition time rather than silently skipping.
7. Actually built and rendered 7 scenes total (not just validated JSON) via the real pipeline:
   `node engine/scenes/build_page.mjs <type> <params.json> out.html` then
   `node engine/render/capture.mjs out.html out.mp4 --fps 10`, then extracted a frame with
   `ffmpeg -vf select=eq(n\,N)` and viewed it:
   - The 4 scene types the real pipeline actually produced for this script
     (`engineering-cutaway`, `fullscreen-footage`, `historical-reconstruction`, `archival-photo`)
     — all rendered correctly and looked right (schematic diagram, real archival film grain,
     disclaimer-labeled reconstruction card with real narration text, real EMD FT photo with a
     caption built only from the asset's own real `date`/`title` metadata fields).
   - 3 more scene types this selector can produce but that this particular 4-sentence script
     didn't happen to trigger (`route-map`, `historical-timeline`, `mechanical-cutaway`), smoke-
     tested with synthetic sentences through the same `select_scene_type`/`_build_params` code
     path, then also built+rendered+frame-inspected the same way.
   - **Found and fixed a real bug this way**: `historical-timeline` with a single extracted year
     placed that event's tick mark at the exact left edge of the axis (`rangeStart==rangeEnd==`
     that year collapses `yearX()` to `AXIS_L`), and since the scene's own code center-aligns the
     label text on that x, the label bled off the left edge of the canvas. Not an engine/scenes
     bug — a param-construction issue on the composer side. Fixed in `composer.py`'s
     `_build_params()` by widening `rangeStart`/`rangeEnd` to ±5 years around a lone event so it
     lands away from the edge; re-rendered and confirmed the label now sits correctly centered on
     the axis.
   - One pre-existing, unrelated cosmetic note (not introduced by the Director): at one specific
     frame, `mechanical-cutaway`'s "DRIVING WHEEL" label text transiently overlaps a wheel spoke
     line mid-rotation — a normal animation-timing artifact of that existing scene module, not a
     param bug, and not something I changed.

## Optional LLM-assisted path — what was and wasn't tested

- `--use-llm` with `ANTHROPIC_API_KEY` unset: confirmed it logs a clear notice and falls through
  to the deterministic path with no crash, identical output to not passing the flag at all.
- `--use-llm` with a deliberately invalid key: confirmed the real HTTPS call went out (reached
  the Anthropic API through the environment's proxy, got a real `401 AuthenticationError` back for
  both `claude-sonnet-5-5` and the `claude-sonnet-4-5` fallback), was caught, logged per-sentence,
  and the pipeline completed normally on the deterministic path with no crash and no partial/
  corrupt output.
- **Not tested**: a real successful LLM call (no working API key was requested/available in this
  environment, and this path is explicitly optional polish per the task, not a blocking
  requirement — I did not request a credential for it since the core deliverable is fully
  functional and tested offline). If a key is added later, the only thing not yet verified is
  that the model actually returns usable JSON for entity/subject-tag extraction; the plumbing,
  model-id fallback, and (most importantly) the failure-to-fallback guarantee are verified.

## Honest limitations (please don't read this module as more capable than it is)

- Entity extraction is regex/keyword-based, not NLP. It will miss proper nouns that aren't
  capitalized-multi-word, has no disambiguation (a bare "FT" token is indistinguishable from an
  accidental all-caps token), and subject-tagging is single-label keyword-count with ties broken
  by a fixed priority order, not real sentence understanding. All documented in the module
  docstring, not just here.
- Scene-type coverage is 7 of the project's 25 real scene types. The other 18 are explicitly
  listed as unwired in `scene_selector.py`'s docstring, mostly because they need real structured
  data (specific numeric specs, outline/callout geometry) this heuristic cannot honestly
  synthesize from prose — rather than fabricate that data to hit more scene types, v1 stays
  narrower and honest.
- `route-map` depends on a small, explicitly-incomplete hardcoded gazetteer (9 US cities); any
  place name outside it is simply not recognized (by design — no invented coordinates).
- The steam-vs-diesel comparison rule is a literal keyword pair ("steam" AND "diesel" both
  present), not a general two-entity-comparison detector.
- Asset matching is bag-of-words text overlap over metadata only — no image understanding, no
  semantic/embedding search. It will sometimes pick a generically-relevant asset over a more
  specific one (seen for real in the test above: a generic steam clip for a sentence about a
  specific numbered locomotive) rather than fail — a known, documented trade-off of the threshold
  design (fail to no-match only when *nothing* clears the floor, not when the best match merely
  isn't unit-specific).
- Chapter-insertion and pan/camera-move variety are simple fixed heuristics (tag-change triggers
  a card; round-robin rotation of a short direction list), not learned pacing or editing
  judgment.

## Where the test artifacts live

Script/audio/alignment/scene_plan/rendered clips+frames from this test run are in the sandbox
scratch directory (`/tmp/claude-0/s/378459229859/scratchpad/director_test/`), not committed to
the repo — nothing in `projects/steam-to-diesel-demo/` was modified. `engine/director/` itself
(the actual deliverable) is new, uncommitted, real code at the paths listed above.
