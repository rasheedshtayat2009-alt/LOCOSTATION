# LOCOSTATION Quality Report: final_video.mp4

## 1. AUTOMATED CHECKS -- PASS / FAIL

### Technical QC (file sanity, resolution/fps/aspect, black frames, loudness/peak)

[checks] wrote projects/emd-ft-dieselization-test/_tmp_base_quality_report.md
[checks] overall: PASS

### Audio quality (sample clipping, noise floor, dropouts)

# Audio Quality Report (beyond loudness): projects/emd-ft-dieselization-test/final_video.mp4

## Sample-level clipping

- PASS: no channel peak reaches 0 dB (peaks seen: [-0.859312, -0.859312])

## Noise floor / natural pauses

- INFO: 22 near-silent segment(s) detected (>= -50dB, >= 0.3s) -- consistent with natural pauses/breaths in narration or intentional quiet beats in music

## Dropout detection (long unexpected silence)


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

- INFO: engine/research/verify.py is present -- locomotive-model verification runs at asset-acquisition time (see research_report.md for this project), not duplicated here
- INFO: engine/research/licensing.py is present -- licensing validation runs at asset-acquisition time, not duplicated here

## Overall (hard-fail checks only; FLAG items need human review)

**PASS**

### Mechanical-scene parameter sanity

# Mechanical Plausibility Report (schema/range checks only)

- PASS: `s20-diesel-electric-locomotive` (engineering-cutaway) parameters are internally sane

## NOT AUTOMATED -- requires manual expert review: whether the depicted mechanism's kinematic relationship is physically correct for the real device named in the scene, and whether proportions/timing are historically representative. This script only checks parameter sanity, not domain correctness.

## Overall (schema/range checks only)
**PASS**

### Duplicate / near-duplicate asset detection

# Duplicate / Near-Duplicate Asset Report

Checked 8 asset(s) (images + video thumbnails), near-duplicate threshold = 6/64 bits.

## Exact duplicates
- PASS: none found

## Near-duplicates
- PASS: none found

### Visual consistency across scene cuts

# Visual Consistency Report (scene-cut continuity)

Checked 25 scene cut(s).

## Flagged cuts (large brightness/color jump -- may be intentional, review by eye)


### Narration-sync (scene duration vs. real forced-alignment timing)

- PASS: scene s01-autumn-nineteen-thirty -- duration 12.84s matches aligned narration duration 12.84s (exact/near-exact, sentence #0)
- PASS: scene s02-it-was-demonstrator -- duration 11.80s matches aligned narration duration 11.80s (exact/near-exact, sentence #1)
- PASS: scene s03-railroads-era-knew -- duration 11.28s matches aligned narration duration 11.28s (exact/near-exact, sentence #2)
- PASS: scene s04-electro-motive-did -- duration 4.72s matches aligned narration duration 4.72s (exact/near-exact, sentence #3)
- PASS: scene s06-it-sent-demonstrator -- duration 15.24s matches aligned narration duration 15.24s (exact/near-exact, sentence #4)
- PASS: scene s07-tour-lasted-more -- duration 16.24s matches aligned narration duration 16.24s (exact/near-exact, sentence #5)
- PASS: scene s09-steam-locomotives-were -- duration 13.72s matches aligned narration duration 13.72s (exact/near-exact, sentence #6)
- PASS: scene s10-ft-by-contrast -- duration 13.64s matches aligned narration duration 13.64s (exact/near-exact, sentence #7)
- PASS: scene s11-railroad-officials-who -- duration 13.32s matches aligned narration duration 13.32s (exact/near-exact, sentence #8)
- PASS: scene s12-mountain-grades-particular -- duration 11.44s matches aligned narration duration 11.44s (exact/near-exact, sentence #9)
- PASS: scene s14-santa-fe-was -- duration 19.32s matches aligned narration duration 19.32s (exact/near-exact, sentence #10)
- PASS: scene s17-other-railroads-watched -- duration 6.52s matches aligned narration duration 6.52s (exact/near-exact, sentence #12)
- PASS: scene s18-economics-behind-these -- duration 4.36s matches aligned narration duration 4.36s (exact/near-exact, sentence #13)
- PASS: scene s20-diesel-electric-locomotive -- duration 13.16s matches aligned narration duration 13.16s (exact/near-exact, sentence #14)
- PASS: scene s21-multiple-unit-control -- duration 9.92s matches aligned narration duration 9.92s (exact/near-exact, sentence #15)
- PASS: scene s22-fuel-oil-could -- duration 8.40s matches aligned narration duration 8.40s (exact/near-exact, sentence #16)
- PASS: scene s23-none-made-diesel -- duration 3.16s matches aligned narration duration 3.16s (exact/near-exact, sentence #17)
- PASS: scene s24-outbreak-second-world -- duration 14.32s matches aligned narration duration 14.32s (exact/near-exact, sentence #18)
- PASS: scene s25-but-once-war -- duration 12.40s matches aligned narration duration 12.40s (exact/near-exact, sentence #19)
- PASS: scene s26-through-late-nineteen -- duration 19.16s matches aligned narration duration 19.16s (exact/near-exact, sentence #20)

## 2. AUTOMATED CHECKS -- FLAGGED FOR MANUAL REVIEW

### Audio quality (sample clipping, noise floor, dropouts)

- FLAG: 1 long silence(s) (>= 1.5s at <= -45dB) at: 245.7s -- verify these are intentional (e.g. a deliberate beat between chapters), not a dropped narration/music cue

### Scene-plan / asset checks (missing assets, repeated footage, aspect ratio, text overflow)

- FLAG: asset `loc:fsac.1a34711` is used in 12 scenes (s01-autumn-nineteen-thirty, s02-it-was-demonstrator, s03-railroads-era-knew, s04-electro-motive-did, s06-it-sent-demonstrator, s07-tour-lasted-more, s10-ft-by-contrast, s12-mountain-grades-particular, s14-santa-fe-was, s21-multiple-unit-control, s25-but-once-war, s26-through-late-nineteen) -- confirm this repetition is a deliberate motif, not accidental over-reliance on one shot

### Mechanical-scene parameter sanity

- FLAG: `s11-railroad-officials-who` has no componentLabels -- a cutaway with nothing labeled may not be informative
- FLAG: `s23-none-made-diesel` has no componentLabels -- a cutaway with nothing labeled may not be informative

### Visual consistency across scene cuts

- FLAG: `s08-chapter-engineering-mechanical` -> `s09-steam-locomotives-were`: brightness delta 62.1/255, color-balance delta 23.4/255
- FLAG: `s10-ft-by-contrast` -> `s11-railroad-officials-who`: brightness delta 158.4/255, color-balance delta 14.1/255
- FLAG: `s11-railroad-officials-who` -> `s12-mountain-grades-particular`: brightness delta 156.3/255, color-balance delta 13.8/255
- FLAG: `s15-great-northern-running` -> `s16-chapter-people-labor`: brightness delta 76.3/255, color-balance delta 15.8/255
- FLAG: `s19-chapter-engineering-mechanical` -> `s20-diesel-electric-locomotive`: brightness delta 192.4/255, color-balance delta 31.2/255
- FLAG: `s20-diesel-electric-locomotive` -> `s21-multiple-unit-control`: brightness delta 156.8/255, color-balance delta 14.8/255
- FLAG: `s22-fuel-oil-could` -> `s23-none-made-diesel`: brightness delta 173.0/255, color-balance delta 8.6/255
- FLAG: `s23-none-made-diesel` -> `s24-outbreak-second-world`: brightness delta 129.4/255, color-balance delta 7.7/255

### Narration-sync (scene duration vs. real forced-alignment timing)

- FLAG: scene s15-great-northern-running -- duration 8.84s vs. aligned narration duration 11.08s (off by 2.24s, 20%) -- matched sentence #11 (exact/near-exact); likely fine if this is lead-in/settle time, worth a glance otherwise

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
