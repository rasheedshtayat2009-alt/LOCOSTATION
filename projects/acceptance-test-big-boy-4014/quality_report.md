# Scene-Plan / Asset QC Report

## (1) Missing-asset detection

- PASS: every referenced asset resolves to a real file

## (2) Repeated-footage detection

- FLAG: asset `commons:File:Union Pacific Big Boy 4000 1941.JPG` is used in 3 scenes (s06-union-pacific-faced, s12-union-pacific-needed, s40-then-twenty-thirteen) -- confirm this repetition is a deliberate motif, not accidental over-reliance on one shot
- FLAG: asset `commons:File:Big Boy 4014 In Operation.jpg` is used in 4 scenes (s14-twenty-big-boy, s33-yet-despite-its, s47-twenty-five-big, s51-modern-locomotives-may) -- confirm this repetition is a deliberate motif, not accidental over-reliance on one shot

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

