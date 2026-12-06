# LOCOSTATION Quality Report: final_video.mp4

## 1. AUTOMATED CHECKS -- PASS / FAIL

### Technical QC (file sanity, resolution/fps/aspect, black frames, loudness/peak)

[checks] wrote /home/user/locostation/projects/acceptance-test-big-boy-4014/_tmp_base_quality_report.md
[checks] overall: PASS

### Audio quality (sample clipping, noise floor, dropouts)

# Audio Quality Report (beyond loudness): /home/user/locostation/projects/acceptance-test-big-boy-4014/final_video.mp4

## Sample-level clipping

- PASS: no channel peak reaches 0 dB (peaks seen: [-0.905987, -0.861391, -0.861391])

## Noise floor / natural pauses


## Dropout detection (long unexpected silence)

- PASS: no long silence (>= 1.5s) found -- no obvious dropout

## Overall (hard-fail checks only; FLAG items need human review)

**PASS**

### Scene-plan / asset checks (missing assets, repeated footage, aspect ratio, text overflow)

# Scene-Plan / Asset QC Report

## (1) Missing-asset detection

- PASS: every referenced asset resolves to a real file

## (2) Repeated-footage detection


## (3) Aspect-ratio sanity

- PASS: no extreme aspect-ratio mismatches found for full-bleed scene types

## (4) Text-overflow detection

- PASS: all exposed text boxes stay within the safe frame

## (5) Locomotive-model / licensing verification availability

- INFO: engine/research/verify.py is present -- locomotive-model and historical-period verification (via --claimed-model/--claimed-period at `research.cli fetch` time) run at asset-acquisition time, not duplicated here; see each asset's notes field in asset_manifest.json for the actual verified/unverifiable result per claim checked
- INFO: engine/research/licensing.py is present -- licensing validation runs at asset-acquisition time, not duplicated here

## (6) Strict-identification consistency (independent re-verification)

- PASS: independently re-verified 3 strict-category claim(s) against each scene's actual currently-assigned asset -- all still support their claim

## Overall (hard-fail checks only; FLAG items need human review)

**PASS**

### Mechanical-scene parameter sanity

# Mechanical Plausibility Report (schema/range checks only)

- PASS: `s36-instead-using-steam` (engineering-cutaway) parameters are internally sane
- PASS: `s37-by-end-nineteen` (engineering-cutaway) parameters are internally sane

## NOT AUTOMATED -- requires manual expert review: whether the depicted mechanism's kinematic relationship is physically correct for the real device named in the scene, and whether proportions/timing are historically representative. This script only checks parameter sanity, not domain correctness.

## Overall (schema/range checks only)
**PASS**

### Duplicate / near-duplicate asset detection

# Duplicate / Near-Duplicate Asset Report

Checked 7 asset(s) (images + video thumbnails), near-duplicate threshold = 6/64 bits.

## Exact duplicates
- PASS: none found

## Near-duplicates
- PASS: none found

### Visual consistency across scene cuts

# Visual Consistency Report (scene-cut continuity)

Checked 51 scene cut(s).

## Flagged cuts (large brightness/color jump -- may be intentional, review by eye)


### Narration-sync (scene duration vs. real forced-alignment timing)

- PASS: all 48 narrated scene(s) matched and duration-checked against the alignment output with no issues
- PASS: scene s01-may-twenty-nineteen -- duration 8.00s matches aligned narration duration 8.00s (exact/near-exact, sentence #0)
- PASS: scene s02-its-enormous-driving -- duration 10.20s matches aligned narration duration 10.20s (exact/near-exact, sentence #1)
- PASS: scene s03-was-union-pacific -- duration 8.40s matches aligned narration duration 8.40s (exact/near-exact, sentence #2)
- PASS: scene s04-but-understanding-why -- duration 5.60s matches aligned narration duration 5.60s (exact/near-exact, sentence #3)
- PASS: scene s06-union-pacific-faced -- duration 5.28s matches aligned narration duration 5.28s (exact/near-exact, sentence #4)
- PASS: scene s07-heavy-freight-trains -- duration 5.88s matches aligned narration duration 5.88s (exact/near-exact, sentence #5)
- PASS: scene s08-farther-east-another -- duration 4.96s matches aligned narration duration 4.96s (exact/near-exact, sentence #6)
- PASS: scene s09-mountain-gradients-increased -- duration 4.52s matches aligned narration duration 4.52s (exact/near-exact, sentence #7)
- PASS: scene s10-longer-heavier-trains -- duration 10.68s matches aligned narration duration 10.68s (exact/near-exact, sentence #8)
- PASS: scene s12-union-pacific-needed -- duration 8.68s matches aligned narration duration 8.68s (exact/near-exact, sentence #9)
- PASS: scene s13-working-with-american -- duration 8.24s matches aligned narration duration 8.24s (exact/near-exact, sentence #10)
- PASS: scene s14-twenty-big-boy -- duration 3.84s matches aligned narration duration 3.84s (exact/near-exact, sentence #11)
- PASS: scene s15-five-more-followed -- duration 5.76s matches aligned narration duration 5.76s (exact/near-exact, sentence #12)
- PASS: scene s16-their-most-distinctive -- duration 4.72s matches aligned narration duration 4.72s (exact/near-exact, sentence #13)
- PASS: scene s17-four-leading-wheels -- duration 2.84s matches aligned narration duration 2.84s (exact/near-exact, sentence #14)
- PASS: scene s18-behind-them-were -- duration 3.56s matches aligned narration duration 3.56s (exact/near-exact, sentence #15)
- PASS: scene s19-another-four-wheels -- duration 3.80s matches aligned narration duration 3.80s (exact/near-exact, sentence #16)
- PASS: scene s20-but-placing-sixteen -- duration 6.52s matches aligned narration duration 6.52s (exact/near-exact, sentence #17)
- PASS: scene s21-completely-rigid-frame -- duration 4.76s matches aligned narration duration 4.76s (exact/near-exact, sentence #18)
- PASS: scene s22-solution-was-articulation -- duration 2.68s matches aligned narration duration 2.68s (exact/near-exact, sentence #19)
- PASS: scene s23-front-engine-could -- duration 12.96s matches aligned narration duration 12.96s (exact/near-exact, sentence #20)
- PASS: scene s24-created-another-challenge -- duration 2.32s matches aligned narration duration 2.32s (exact/near-exact, sentence #21)
- PASS: scene s25-steam-still-needed -- duration 5.08s matches aligned narration duration 5.08s (exact/near-exact, sentence #22)
- PASS: scene s26-engineers-incorporated-flexible -- duration 9.52s matches aligned narration duration 9.52s (exact/near-exact, sentence #23)
- PASS: scene s27-inside-boiler-heat -- duration 4.76s matches aligned narration duration 4.76s (exact/near-exact, sentence #24)
- PASS: scene s28-steam-entered-cylinders -- duration 4.84s matches aligned narration duration 4.84s (exact/near-exact, sentence #25)
- PASS: scene s29-connecting-rods-transformed -- duration 7.08s matches aligned narration duration 7.08s (exact/near-exact, sentence #26)
- PASS: scene s30-each-driving-wheel -- duration 8.00s matches aligned narration duration 8.00s (exact/near-exact, sentence #27)
- PASS: scene s31-tender-carried-water -- duration 4.16s matches aligned narration duration 4.16s (exact/near-exact, sentence #28)
- PASS: scene s32-its-original-configuration -- duration 7.44s matches aligned narration duration 7.44s (exact/near-exact, sentence #29)
- PASS: scene s33-yet-despite-its -- duration 7.64s matches aligned narration duration 7.64s (exact/near-exact, sentence #30)
- PASS: scene s34-steam-locomotives-required -- duration 8.00s matches aligned narration duration 8.00s (exact/near-exact, sentence #31)
- PASS: scene s35-diesel-electric-locomotives -- duration 3.60s matches aligned narration duration 3.60s (exact/near-exact, sentence #32)
- PASS: scene s36-instead-using-steam -- duration 10.40s matches aligned narration duration 10.40s (exact/near-exact, sentence #33)
- PASS: scene s37-by-end-nineteen -- duration 6.88s matches aligned narration duration 6.88s (exact/near-exact, sentence #34)
- PASS: scene s38-number-forty-fourteen -- duration 7.92s matches aligned narration duration 7.92s (exact/near-exact, sentence #35)
- PASS: scene s39-it-was-preserved -- duration 10.32s matches aligned narration duration 10.32s (exact/near-exact, sentence #36)
- PASS: scene s40-then-twenty-thirteen -- duration 6.12s matches aligned narration duration 6.12s (exact/near-exact, sentence #37)
- PASS: scene s42-it-was-transported -- duration 8.64s matches aligned narration duration 8.64s (exact/near-exact, sentence #38)
- PASS: scene s44-restoration-involved-separating -- duration 12.48s matches aligned narration duration 12.48s (exact/near-exact, sentence #39)
- PASS: scene s45-january-twenty-nineteen -- duration 8.80s matches aligned narration duration 8.80s (exact/near-exact, sentence #40)
- PASS: scene s46-may-number-forty -- duration 10.56s matches aligned narration duration 10.56s (exact/near-exact, sentence #41)
- PASS: scene s47-twenty-five-big -- duration 5.40s matches aligned narration duration 5.40s (exact/near-exact, sentence #42)
- PASS: scene s48-only-number-forty -- duration 4.44s matches aligned narration duration 4.44s (exact/near-exact, sentence #43)
- PASS: scene s49-its-survival-represents -- duration 5.00s matches aligned narration duration 5.00s (exact/near-exact, sentence #44)
- PASS: scene s50-it-preserves-entire -- duration 10.76s matches aligned narration duration 10.76s (exact/near-exact, sentence #45)
- PASS: scene s51-modern-locomotives-may -- duration 10.04s matches aligned narration duration 10.04s (exact/near-exact, sentence #46)
- PASS: scene s52-more-than-eight -- duration 9.32s matches aligned narration duration 9.32s (exact/near-exact, sentence #47)

## 2. AUTOMATED CHECKS -- FLAGGED FOR MANUAL REVIEW

### Audio quality (sample clipping, noise floor, dropouts)

- FLAG: no near-silence (-50dB, 0.3s+) detected anywhere in the track -- fine for a continuous music bed, but check if this is a narration track that should have breaths/pauses

### Scene-plan / asset checks (missing assets, repeated footage, aspect ratio, text overflow)

- FLAG: asset `commons:File:Union Pacific Big Boy 4000 1941.JPG` is used in 3 scenes (s06-union-pacific-faced, s12-union-pacific-needed, s40-then-twenty-thirteen) -- confirm this repetition is a deliberate motif, not accidental over-reliance on one shot
- FLAG: asset `commons:File:Big Boy 4014 In Operation.jpg` is used in 4 scenes (s14-twenty-big-boy, s33-yet-despite-its, s47-twenty-five-big, s51-modern-locomotives-may) -- confirm this repetition is a deliberate motif, not accidental over-reliance on one shot

### Mechanical-scene parameter sanity

- FLAG: `s02-its-enormous-driving` has no componentLabels -- a cutaway with nothing labeled may not be informative
- FLAG: `s03-was-union-pacific` has no componentLabels -- a cutaway with nothing labeled may not be informative
- FLAG: `s16-their-most-distinctive` has no componentLabels -- a cutaway with nothing labeled may not be informative
- FLAG: `s17-four-leading-wheels` has no componentLabels -- a cutaway with nothing labeled may not be informative
- FLAG: `s18-behind-them-were` has no componentLabels -- a cutaway with nothing labeled may not be informative
- FLAG: `s19-another-four-wheels` has no componentLabels -- a cutaway with nothing labeled may not be informative
- FLAG: `s20-but-placing-sixteen` has no componentLabels -- a cutaway with nothing labeled may not be informative
- FLAG: `s23-front-engine-could` has no componentLabels -- a cutaway with nothing labeled may not be informative
- FLAG: `s25-steam-still-needed` has no componentLabels -- a cutaway with nothing labeled may not be informative
- FLAG: `s26-engineers-incorporated-flexible` has no componentLabels -- a cutaway with nothing labeled may not be informative
- FLAG: `s27-inside-boiler-heat` has no componentLabels -- a cutaway with nothing labeled may not be informative
- FLAG: `s28-steam-entered-cylinders` has no componentLabels -- a cutaway with nothing labeled may not be informative
- FLAG: `s29-connecting-rods-transformed` has no componentLabels -- a cutaway with nothing labeled may not be informative
- FLAG: `s30-each-driving-wheel` has no componentLabels -- a cutaway with nothing labeled may not be informative
- FLAG: `s31-tender-carried-water` has no componentLabels -- a cutaway with nothing labeled may not be informative
- FLAG: `s34-steam-locomotives-required` has no componentLabels -- a cutaway with nothing labeled may not be informative
- FLAG: `s35-diesel-electric-locomotives` has no componentLabels -- a cutaway with nothing labeled may not be informative
- FLAG: `s44-restoration-involved-separating` has no componentLabels -- a cutaway with nothing labeled may not be informative
- FLAG: `s45-january-twenty-nineteen` has no componentLabels -- a cutaway with nothing labeled may not be informative
- FLAG: `s49-its-survival-represents` has no componentLabels -- a cutaway with nothing labeled may not be informative
- FLAG: `s50-it-preserves-entire` has no componentLabels -- a cutaway with nothing labeled may not be informative

### Visual consistency across scene cuts

- FLAG: `s01-may-twenty-nineteen` -> `s02-its-enormous-driving`: brightness delta 172.5/255, color-balance delta 8.6/255
- FLAG: `s03-was-union-pacific` -> `s04-but-understanding-why`: brightness delta 170.6/255, color-balance delta 8.6/255
- FLAG: `s05-chapter-geography-route` -> `s06-union-pacific-faced`: brightness delta 76.8/255, color-balance delta 15.3/255
- FLAG: `s07-heavy-freight-trains` -> `s08-farther-east-another`: brightness delta 60.2/255, color-balance delta 6.7/255
- FLAG: `s11-chapter-engineering-mechanical` -> `s12-union-pacific-needed`: brightness delta 75.2/255, color-balance delta 15.2/255
- FLAG: `s12-union-pacific-needed` -> `s13-working-with-american`: brightness delta 119.1/255, color-balance delta 16.0/255
- FLAG: `s13-working-with-american` -> `s14-twenty-big-boy`: brightness delta 129.5/255, color-balance delta 22.3/255
- FLAG: `s15-five-more-followed` -> `s16-their-most-distinctive`: brightness delta 172.6/255, color-balance delta 8.6/255
- FLAG: `s20-but-placing-sixteen` -> `s21-completely-rigid-frame`: brightness delta 170.6/255, color-balance delta 8.6/255
- FLAG: `s22-solution-was-articulation` -> `s23-front-engine-could`: brightness delta 173.7/255, color-balance delta 8.8/255
- FLAG: `s23-front-engine-could` -> `s24-created-another-challenge`: brightness delta 171.5/255, color-balance delta 8.7/255
- FLAG: `s24-created-another-challenge` -> `s25-steam-still-needed`: brightness delta 173.7/255, color-balance delta 8.8/255
- FLAG: `s31-tender-carried-water` -> `s32-its-original-configuration`: brightness delta 170.6/255, color-balance delta 8.5/255
- FLAG: `s33-yet-despite-its` -> `s34-steam-locomotives-required`: brightness delta 121.8/255, color-balance delta 23.1/255
- FLAG: `s37-by-end-nineteen` -> `s38-number-forty-fourteen`: brightness delta 169.1/255, color-balance delta 8.4/255
- FLAG: `s39-it-was-preserved` -> `s40-then-twenty-thirteen`: brightness delta 61.9/255, color-balance delta 7.4/255
- FLAG: `s40-then-twenty-thirteen` -> `s41-chapter-chronology-history`: brightness delta 69.8/255, color-balance delta 15.5/255
- FLAG: `s43-chapter-engineering-mechanical` -> `s44-restoration-involved-separating`: brightness delta 193.3/255, color-balance delta 31.2/255
- FLAG: `s45-january-twenty-nineteen` -> `s46-may-number-forty`: brightness delta 170.2/255, color-balance delta 8.5/255
- FLAG: `s48-only-number-forty` -> `s49-its-survival-represents`: brightness delta 172.7/255, color-balance delta 8.6/255
- FLAG: `s50-it-preserves-entire` -> `s51-modern-locomotives-may`: brightness delta 123.5/255, color-balance delta 21.5/255

## 3. NOT AUTOMATABLE -- REQUIRES MANUAL EXPERT REVIEW

- Final subjective judgment on whether narration timing *feels* right against picture (the automated narration-sync check below verifies numeric alignment against a forced-alignment timestamp file when one is supplied, but not editorial pacing judgment).
- True kinematic/engineering correctness of any mechanical diagram (see mechanical_plausibility.py's own scope note -- only parameter sanity is automated).
- Historical-period and locomotive-model verification for any asset not already verified at research time (automated where engine/research/verify.py has run on an asset; otherwise this report says so explicitly rather than skipping silently).
- Final confirmation of licensing/rights for any asset marked 'medium' or lower confidence by the research module (e.g. inferred patent-publication reasoning) -- a human should sign off before commercial publication.
- Whether visual-diversity/repetition is a *deliberate* motif vs. an accidental defect (this report flags repeated assets; a human decides which).
- Whether a flagged brightness/color jump at a scene cut is an intentional stylistic choice (e.g. archival footage vs. a title card) vs. an unintended grading mismatch.

## Overall

**Automated hard-fail checks: PASS**

This verdict covers section 1 only. Section 2 items and all of section 3 require a human decision before this project is considered release-ready.
