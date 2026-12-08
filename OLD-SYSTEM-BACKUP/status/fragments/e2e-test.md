# First real end-to-end integration test (script → Director → render → QC)

This is the first run of the whole LOCOSTATION pipeline with **no hand-authored
scene_plan.json** — a plain-text script goes through the real Director
(`engine/director/composer.py`) to produce `scene_plan.json` automatically, and everything
downstream (render, assembly, audio mastering, QC) runs on that auto-generated plan. Every
prior example in this project (the 92s demo, every scene-type test render) was hand-assembled.
All artifacts are left in `projects/emd-ft-dieselization-test/` for independent inspection.

Topic: continuing the EMD FT / dieselization story from the steam-to-diesel demo, with new
narration content (the 1939 FT demonstration tour, how railroads evaluated it, early adopters,
real operating economics, and the postwar shift away from steam).

## 1. The script

`projects/emd-ft-dieselization-test/script.txt` — 624 words, 21 sentences (well-formed, no
accidental mid-sentence periods that would desync `script_parser.py`/`align.py`'s identical
sentence-splitting regex). Written as general, well-documented history (1939 EMD FT demonstrator
unit 103, the multi-railroad demonstration tour, Santa Fe and Great Northern as early adopters,
the real economic drivers — availability/servicing, multiple-unit control, fuel logistics — the
WWII order freeze, and the postwar dieselization wave). No invented specific statistics, dates,
or quotes; anything I wasn't confident of a precise figure for (tour length, exact mileage, exact
cost deltas) is written in general terms deliberately rather than with a fabricated precise
number.

## 2. Narration + forced alignment (real, not simulated)

- `espeak-ng -v en-us -s 150 -w narration.wav "$(cat script.txt)"` → `narration.wav`,
  **246.058s**.
- `python3 engine/alignment/align.py --script script.txt --audio narration.wav --out
  alignment.json` → real two-pass (sentence then word) forced alignment. **624/624 words**
  matched exactly (no placeholder/fallback timings), 21 sentences, monotonic non-overlapping
  timestamps, last word ends at 246.020s vs. real audio duration 246.058s.

## 3. Research: real asset acquisition (ia/loc/commons only, no credentialed sources touched)

**Result: 8 verified real assets** in `projects/emd-ft-dieselization-test/asset_manifest.json`
(2 photo, 6 video), all passing `licensing.validate_license()`. `research/SOURCES.jsonl` has 9
records (the 9th, an Internet Archive Santa Fe E1 press photo, is logged but correctly excluded
from the manifest — archive.org gave no license/rights field, so the system left it
unknown/unverified rather than guessing, per house rule).

New fetches this session (not reused from the demo):
- `ia:nps-video-stea-how-does-it-work-diesel-electric-engines` — NPS (Steamtown NHS) educational
  video on diesel-electric engines, explicit PD mark, 289 MB.
- `ia:nps-video-grca-grand-canyon-railway-steam-doubleheader-legacy-minute` — NPS "Legacy Minute"
  steam-doubleheader video, explicit PD mark, 85 MB.
- `ia:hoosier_line` (512kb derivative) — Prelinger Archives 1940s Monon Railroad promotional
  film, explicit PD license, 126 MB.
- `ia:ThisIsMy1940_2` (512kb derivative) — Prelinger Archives "This Is My Railroad" Part II
  (1940), Southern Pacific Railroad operations, explicit PD license, 47 MB.

Reused from `projects/steam-to-diesel-demo/` (already on disk, genuinely relevant, copied not
re-downloaded, per task instructions): `loc:fsac.1a34711` (Santa Fe EMD FT units being washed at
Argentine Yard, 1943), `loc:fsac.1a34807` (C&NW class H steam locomotive being steamed/washed at
Clinton, Iowa, 1943), `ia:CEP515` (steam train on the horizon, 1936), `ia:passenger_train`
(streamlined diesel-electric passenger train, 1940).

Rejected/excluded candidates (kept in SOURCES.jsonl for audit, not in the manifest): an Internet
Archive "Salute to American railroads... transition to diesel" 1948 PeriscopeFilm reel (148 MB
downloaded, then excluded — PeriscopeFilm items on archive.org routinely carry no
license/rights field, so this one was correctly marked unknown); an ATSF Super Chief E1 1930s
press photo (same reason).

**Wikimedia Commons was effectively unreachable this session.** I found ~12 strong, clearly
relevant Commons candidates by search (explicit PD/CC0 EMD FT photos of Santa Fe, Great Northern,
Milwaukee Road, Northern Pacific units; the La Grange, Illinois EMD plant; a 1939 Electro-Motive
engine photo) — search queries succeeded, but every actual file *download* (`upload.wikimedia.org`)
and even plain API probes (`commons.wikimedia.org/w/api.php`) returned `HTTP 429 Too many
requests — please contact noc@wikimedia.org...` for the entire session, including on repeated
retries roughly 30 minutes apart. This reads as a real upstream rate-limit on this environment's
shared egress IP, not a bug in our code — in the same spirit as the already-documented
loc.gov/Google Patents flakiness in `IMPLEMENTATION_STATUS.md` §1, but newly observed for Commons
specifically. `loc.gov`'s own search endpoint was also blocked/timing out for every query I tried
this session (consistent with the documented behavior; only direct-by-id LOC fetches work, and I
had no new LOC ids to try beyond what the demo already found). **Net effect: this run's real
asset pool is 100% Internet Archive + reused Library of Congress material; zero new Commons
assets landed, despite good candidates existing.** This is an honest environmental limitation on
this test run, not a claim that Commons integration doesn't work.

### Bug found and fixed (engine/research/cli.py)

While fetching from Commons (before the rate-limit set in), the file-extension logic broke on a
real, new behavior from Wikimedia's API: `imageinfo`'s `url` field now has tracking query params
appended (`...Illinois.JPG?utm_source=commons.wikimedia.org&utm_campaign=imageinfo&utm_content=original`).
`cli.py`'s old `ext = Path(download_url).suffix or ".jpg"` doesn't know about query strings, so it
computed the extension as the garbage string `.org&utm_campaign=imageinfo&utm_content=original`
instead of `.JPG` — the downloaded bytes were a correct JPEG, but saved under that garbage
extension. Not fatal (ffprobe/the scene renderer read file content, not the extension), but a
real correctness bug, and not the honest `.jpg` every other example in this project uses. Fixed
by adding a `_url_ext()` helper (`urlsplit` to strip the query/fragment first, then validate the
result looks like a real short alphanumeric extension, falling back to the old default
otherwise) and using it at all 7 call sites in `cmd_fetch` (commons/nara/europeana/dpla/
pexels/pixabay — the `loc`/`google_patents` paths already had/needed their own handling). This is
a small, scoped fix to a genuine bug found during this test, not a rewrite.

## 4. The Director's real output

```
python3 engine/director/composer.py --script script.txt --alignment alignment.json \
  --assets asset_manifest.json --out scene_plan.json \
  --title "The FT That Changed Everything" --topic "..."
```

ran clean on the first attempt that used correct (absolute) `local_cache_path`s — see "real bug"
note below — producing **26 scenes** (21 narrated + 5 auto-inserted chapter-transitions) at
30fps/1920x1080, total scene duration **258.8s**, matching the 246.1s narration plus the 5×3s
chapter cards.

**Scene-type breakdown (honest, not curated after the fact):**

| Scene type | Count | Asset-backed? |
|---|---|---|
| `archival-photo` | 12 | yes — **all 12 use the same single asset**, `loc:fsac.1a34711` |
| `chapter-transition` (auto-inserted) | 5 | n/a (code-drawn) |
| `fullscreen-footage` | 3 | yes (2× the Grand Canyon steam video, 1× the 1936 steam-horizon video) |
| `historical-reconstruction` | 3 | no — code-drawn fallback |
| `mechanical-cutaway` | 2 | no — code-drawn fallback |
| `engineering-cutaway` | 1 | no — code-drawn (steam+diesel comparison rule) |

Of 21 narrated sentences: **15 (71%) landed on *some* real asset**, 6 (29%) fell back to an
honest code-drawn scene (no asset forced). That headline number looks good, but the real,
important finding is underneath it:

**Only 3 distinct real assets ever actually appear on screen** (one photo used 12 times, one
video used twice, one video used once), out of the 8 real assets in the manifest. I verified this
by re-running `asset_matcher.score_asset()` directly against all 21 sentences and the real
manifest:

```
sentence  best match                                              score  shared terms
 0  loc:fsac.1a34711          5   diesel-electric, electro-motive, emd
 1  loc:fsac.1a34711          3   diesel, one, unit            <- weak/generic tokens
 2  loc:fsac.1a34711          8   electro-motive, emd, ft, hundred, unit
 6  nps-grand-canyon-steam    2   service, steam               <- right at the floor
11  ia:CEP515                 2   great                         <- right at the floor
15  loc:fsac.1a34711          2   locomotives, one              <- right at the floor
18  nps-grand-canyon-steam    2   locomotive, steam             <- right at the floor
 8,12,13,16,17  NO MATCH (correctly fell back, nothing cleared MIN_MATCH_SCORE=2)
```

This is exactly the bag-of-words matcher's documented limitation (`asset_matcher.py`'s own
docstring): the Santa Fe FT roundhouse photo's subject text is so rich in exactly the vocabulary
my script repeats ("diesel", "EMD", "Electro-Motive", "FT", "Santa Fe") that it out-scores every
other real asset on almost any sentence mentioning the FT at all, including sentences about the
demonstration tour, mountain grades, multiple-unit control, and the postwar order wave — none of
which it actually depicts. The newly-fetched Hoosier Line / Southern Pacific / NPS
diesel-electric-explainer videos never won a single sentence, because their captions use
different vocabulary (railroad names, "educational video") that doesn't overlap enough with my
narration text, even where a human would judge them thematically reasonable. Several of the
matches that *did* win are right at `MIN_MATCH_SCORE=2` on essentially generic shared words
("one", "great", "steam") — the same "right at the floor, topically related but not
unit-specific" pattern already flagged honestly in the single-sentence Director test recorded in
`IMPLEMENTATION_STATUS.md` §4, now reproduced at full-script scale. `scene_plan_checks.py`'s
repeated-footage check correctly flagged the 12× reuse (see QC section below) — this is the
system's own honesty mechanism working as designed, not a hidden problem.

This is a real, reportable finding about the Director's current matcher, not something to "fix"
by rewriting the script to game it — per the task's explicit instruction, I did not touch
`asset_matcher.py`/`scene_selector.py` to improve this number after the fact.

One real bug found and fixed in my own test setup (not in Director code): when I copied 4 assets
from the demo project's cache for reuse, I wrote their `local_cache_path` as a path relative to
`/home/user/locostation` (`projects/steam-to-diesel-demo/...`) instead of absolute. `composer.py`
correctly used that string as-is in an `ffmpeg -i <path>` subprocess call, which failed with "No
such file or directory" because ffmpeg's cwd didn't match. This was my mistake in the ad-hoc
reuse script, not a Director bug — fixed by rewriting those 4 `local_cache_path` values to
absolute paths in `SOURCES.jsonl` and regenerating the manifest, after which `composer.py` and
the later `ensure_playable_video()` transcode step (which also ran for real — `ia:CEP515`'s mpeg2
needed and got transcoded to a web-safe h264 clip) worked cleanly.

## 5. Rendering + assembly (real, full build)

- `engine/scenes/build_page.mjs` + `engine/render/capture.mjs` built and rendered **all 26
  scenes** to `render/segments/*.mp4` at 1920x1080/30fps — no failures, no skipped scenes.
- `engine/render/assemble.mjs` concatenated all 26 into `render/assembled_silent.mp4`
  (258.867s), verifying matching codec/resolution/fps across every segment first.
- `engine/audio/mix.py --video assembled_silent.mp4 --out final_video.mp4 --narration
  narration.wav` — **real narration muxed in** (not a music bed): two-pass loudnorm mastering
  measured the premix at -20.81 LUFS and corrected it to **-15.40 LUFS integrated, peak -1.0
  dBTP** (within the script's own 1.5 LU tolerance of the -14 LUFS target; no clipping), then
  muxed the mastered audio onto the video (`-c:v copy`, AAC 256k).

## 6. Final duration (real, not padded/trimmed)

`ffprobe` on `final_video.mp4`: **258.866667s = 4 min 19s**. This lands inside the requested
3–5 minute range, driven entirely by the real narration length (246.06s) plus 5×3s auto-inserted
chapter cards (15s) — no artificial padding or trimming was applied to hit a target number.

## 7. Full QC report (honest, not summarized away)

`python3 engine/qc/qc_report.py --video final_video.mp4 --scene-plan scene_plan.json
--asset-manifest asset_manifest.json --project-root . --segments-dir render/segments
--alignment alignment.json --out quality_report.md` — full report saved at
`projects/emd-ft-dieselization-test/quality_report.md`. This is also the **first real exercise
of `narration_sync.py` against genuine production data** (it had previously only run against a
synthetic fixture, per `IMPLEMENTATION_STATUS.md` §6).

**Overall automated hard-fail verdict: PASS** (section 1, all 7 checkers: technical QC,
audio quality, scene-plan/asset checks, mechanical plausibility, dedup, visual consistency,
narration-sync).

**Section 1 — PASS/FAIL, all PASS:**
- Technical QC (file sanity, resolution/fps/aspect, black frames, loudness/peak): PASS.
- Audio quality (sample clipping, noise floor, dropouts): PASS (no clipping; 22 near-silent
  segments, consistent with natural narration pauses).
- Scene-plan/asset checks: PASS (every asset resolves to a real file; no extreme aspect-ratio
  mismatch; no text overflow in any of the 26 rendered scenes — a real Playwright probe, not a
  stub).
- Mechanical-scene parameter sanity: PASS (schema/range only, as documented).
- Duplicate/near-duplicate asset detection: PASS (0 exact, 0 near-duplicates across the 8
  manifest assets).
- Visual consistency: PASS-level (flag-only checker; its findings are below).
- Narration-sync: **20 of 21 narrated scenes PASS** (exact/near-exact duration match against the
  real alignment); 1 FLAG (below).

**Section 2 — FLAGGED for manual review (none hidden):**
- One long silence (≥1.5s at ≤-45dB) at 245.7s — worth a glance, but expected: it falls right
  around where the last narrated sentence's audio ends against the video's own slightly longer
  tail.
- `loc:fsac.1a34711` used in 12 of 26 scenes — the over-matching finding from §4 above, caught
  by the system's own repeated-footage check exactly as designed.
- Two `mechanical-cutaway` scenes (`s11-railroad-officials-who`, `s23-none-made-diesel`) have no
  `componentLabels` — composer.py's param-builder for this scene type only ever sets
  `duration`/`title`, never labels, so this FLAG fires every time this scene type is Director-
  selected; a real, reproducible (if minor) gap between what the Director builds and what the
  scene type can display.
- 8 scene-cut brightness/color-balance jumps flagged — expected given the mix of real archival
  photo/footage against code-drawn graphic scenes (historical-reconstruction, mechanical-cutaway,
  engineering-cutaway, chapter cards), which have very different default brightness/palette; a
  human would likely call these intentional, not defects.
- 1 narration-sync FLAG: `s15-great-northern-running` (sentence: "The Great Northern, running
  trains across the Cascade and Rocky Mountain ranges...") — matched to `ia:CEP515`, whose real
  source clip is only 8.89s, shorter than this sentence's 11.08s narration. `composer.py`'s own
  documented behavior (cap the scene to the source's length rather than freeze on the last frame)
  produced a 8.84s scene against an 11.08s narration window — a genuine, honestly-flagged
  real-world collision between two already-documented, deliberate design choices (never
  guessed/hidden by either side).

**Section 3 — not automatable** (listed verbatim by `qc_report.py`, unchanged): final subjective
narration-pacing judgment; true kinematic/engineering correctness of the one `engineering-cutaway`
scene; historical-period/locomotive-model verification beyond what research-time `verify.py`
already covers; final licensing sign-off for medium/low-confidence assets (none here — all 8 are
"high" confidence); whether the repeated-asset motif and the brightness-jump flags are
intentional.

## Summary

The full automatic pipeline (script → real narration → real forced alignment → real research →
Director-generated scene plan → full render/assembly/audio-mastering → full QC) ran end to end
with no hand-authored scene plan, and the automated hard-fail QC suite passes outright. The two
most important honest findings are: (1) Wikimedia Commons was unreachable for the entire session
from this network (rate-limited), so this run's real coverage is Internet-Archive-heavy with no
new Commons assets, despite good candidates existing; and (2) the Director's bag-of-words asset
matcher, when a script repeats a few strong keywords ("EMD", "FT", "diesel", "Electro-Motive",
"Santa Fe") many times, converges on reusing a single strongly-matching asset across most
matched scenes rather than spreading usage across the available pool — a real, reproducible
limitation of the current matcher (documented in its own code, now demonstrated at full-script
scale and correctly caught by the project's own repeated-footage QC check, not hidden by it).
One real bug was found and fixed during this test (`engine/research/cli.py`'s file-extension
computation breaking on Wikimedia's new query-string-bearing URLs); one real mistake in my own
test setup (a relative vs. absolute cache path) was found and fixed the same way.

## Artifacts (all under `projects/emd-ft-dieselization-test/`)

- `script.txt`, `narration.wav`, `alignment.json`
- `research/SOURCES.jsonl`, `asset_manifest.json` (also copied to project root), `CREDITS.md`
  (also copied to project root)
- `scene_plan.json`
- `render/pages/*.html`, `render/segments/*.mp4` (26), `render/assembled_silent.mp4`
- `final_video.mp4` (258.87s, -15.40 LUFS)
- `quality_report.md`
