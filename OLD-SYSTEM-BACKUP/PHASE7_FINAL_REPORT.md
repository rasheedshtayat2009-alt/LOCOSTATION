# LOCOSTATION — Phase 7 final implementation report

**Scope.** This report covers the improvement round launched by the user's "LOCOSTATION —
FINAL PRODUCTION SYSTEM IMPROVEMENTS & PRE-ACCEPTANCE VALIDATION" directive (Tasks #26–#35
in the project's task tracker; full detail per task is in `IMPLEMENTATION_STATUS.md` §9,
which this report summarizes rather than repeats). It is written to be read before the
user's own 5-minute script + recorded ElevenLabs voice-over is supplied for the official
acceptance test, as the directive itself requested.

**Governing constraint, honored throughout.** The directive was explicit that this round
must not restart the interrupted 20–30 minute production test (Task #20), create another
long demonstration video, or pick a new full documentary topic — only targeted component
tests and short validation renders were in scope. Every test described below and in
`IMPLEMENTATION_STATUS.md` §9 is exactly that: a scratch fixture, a disposable project copy,
or a brief (seconds-to-tens-of-seconds) render — never a full-length production run. The
leftover directory from Task #20, `projects/american-dieselization-full-production-test/`,
was left completely untouched for the entire round: not committed, not deleted, not edited.
This was re-confirmed via `git status --short` immediately before every single commit made
in this round (10 commits total, Tasks #26 through #35), with no exception.

## What was delivered

Ten tasks, each implemented, tested against real data (not mocks, where a real test was
possible), and documented with its actual measured results — not just a description of
intent. In dependency order:

1. **General internet-discovery adapter** (`engine/research/web.py`) — lets the orchestrating
   agent hand an already-found, already-license-read web asset through the same licensing
   gate every other source goes through. Documented honestly as agent-driven (this
   environment has no search/vision API credential), not a fully autonomous CV pipeline.
2. **Asset manifest schema extended** for traceability (`search_provider`, `video_start_seconds`/
   `video_end_seconds`, `reconstruction_status`, `reason_for_selection`, `visual_verification`,
   `entity_verification`) — all additive and optional, so every already-committed project
   still loads unchanged.
3. **Structured railway-entity extraction + strict identification** (`engine/director/
   railway_entities.py`) — categorizes manufacturer/railroad/locomotive-class/wheel-arrangement/
   component claims and gates them at exact/verified/disclosed-illustrative tiers only,
   closing the exact "a specific locomotive model must not be silently replaced by a similar
   one" gap the directive named. Wired into the Director so an unsupportable claim falls back
   to a non-asset scene type instead of showing unrelated footage.
4. **Visual verification workflow** (`extract-frame`/`set-visual-verification`) — lets a human
   or the orchestrating agent actually look at a real extracted video frame before recording
   a verification result, closing the one-shot-at-fetch-time gap in the original pipeline.
5. **Video content analysis** (`sample-frames`/`set-video-segment`, `ensure_playable_video()`)
   — finds exact in/out timestamps inside long archival footage instead of guessing an
   excerpt. Proven necessary, not just theoretically useful: a guessed 45–60s excerpt of a
   real cached asset showed the wrong era of equipment entirely; systematic frame sampling
   found the correct segment.
6. **Asset ranking overhaul** — licensing as a hard gate, richer scoring, deterministic tie-
   breaking by `asset_id` (fixing a real manifest-list-order-dependency bug found while testing
   task 5).
7. **Director improvements** — whole-script forecast pre-pass, tie-only continuity (never
   trading a real score advantage for visual variety, honoring the directive's own caution
   against "scene-type-count maximization"), and a fallback hierarchy that walks the full
   ranked candidate list instead of giving up after the single top candidate fails
   identification.
8. **QC improvements + bounded auto-correction** — found and fixed a serious, previously
   unknown bug where the text-overflow check had been an unconditional silent PASS for every
   scene in every project since it was written (a field-name mismatch); added a "trust but
   verify" check that independently re-derives the Director's strict-identification claims
   from disk; added a bounded auto-correction module for two safe, mechanical defect classes
   (text overflow, missing asset file) that never substitutes a different real asset and never
   claims success without re-running the real check.
9. **Regression test suite** (`engine/tests/regression_selftest.py`) — one command that runs
   every existing module self-test plus 6 new cross-module scenarios targeting exactly the
   failure modes the directive named (similar-locomotive confusion, misleading vague titles,
   licensing+identification gates composing together), plus a permanent guard for the text-
   overflow bug found in task 8. Verified the harness itself detects real failures via a
   deliberate break-and-restore check, not just a clean run.
10. **Resumable/checkpointed rendering** (`capture.mjs` chunking, new `run_production.py`) —
    a full production run can now be interrupted at any point (crash, OOM, timeout, Ctrl-C)
    and resumed with a single re-run of the same command, losing at most one chunk's worth of
    one scene's render, never the whole run. Verified with genuine `SIGTERM` interruptions
    (not simulated), confirming byte-level-equivalent output (SSIM 0.9998) after resume.

## Real bugs found and fixed this round

A recurring pattern, consistent with the directive's own "implement → test → inspect →
correct" discipline: building a genuine end-to-end test for a new feature repeatedly
surfaced a real, previously-undetected defect in existing code, not a hypothetical one.

- `asset_matcher.match_asset()`'s tie-break was dependent on incidental manifest list order,
  not deterministic — fixed with a stable `(-score, asset_id)` sort.
- `_text_overflow_driver.mjs` read the wrong field names (`box.x/y/w/h` instead of the
  contract's real `{x0,y0,x1,y1}`) and had never actually detected an overflow, for any
  scene, in this check's entire existence — fixed, and re-verified both real committed
  projects still pass with the corrected logic.
- `verify.py`'s `_KNOWN_VARIANTS` had no "Electro-Motive" ↔ "EMD" pairing, which the new
  identification-consistency QC check immediately exposed against the real committed
  `emd-ft-dieselization-test` project (3 scenes affected) — fixed and re-verified.
- `capture.mjs`'s checkpoint marker ignored `--fps`/`--size`/`--encoder`, so changing any of
  them without touching the input HTML would have silently reused a stale, wrongly-encoded
  output — fixed by hashing those settings in alongside the file content.
- `capture.mjs`'s checkpoint marker was based on file mtime+size, which would have forced a
  full re-render every time an orchestrator regenerates byte-identical HTML (exactly what
  `run_production.py` does on every resume) — fixed by hashing real file content instead.
- `run_production.py`'s own assemble-step staleness check was defeated by its own
  regenerated segment-list file (same content, fresh mtime every run) — the same class of
  bug as the one above, caught independently while testing this exact mechanism, fixed by
  excluding that regenerated file from the staleness comparison.

None of these were present in the user-facing deliverables reviewed before this round (the
`steam-to-diesel-demo` and `emd-ft-dieselization-test` committed projects) in a way that
produced visibly wrong output — they were latent defects in machinery that either hadn't
been exercised yet (the checkpoint/resume paths) or had been silently inert (the overflow
check) — but all are genuine, and all are now fixed and covered by a permanent regression
test or self-test assertion.

## What this round deliberately did not do

- **No long-form render.** Per the governing constraint, nothing in this round restarted or
  repeated a 20–30 minute production run. Every test used short scratch fixtures (seconds to
  tens of seconds) or disposable project copies.
- **No new full documentary topic was picked.** All real-data testing reused the two already-
  committed projects (`emd-ft-dieselization-test`, `steam-to-diesel-demo`) and scratch
  fixtures, never a new subject.
- **Task #21** (registering the `locostation-railway` style in `~/lemo-my-styles/`) remains
  pending — it is blocked on that other system's own human-approval gate, outside this
  project's control, and was correctly left untouched rather than worked around.
- **Credentialed research adapters** (NARA, Europeana, DPLA, Pexels, Pixabay — see
  `IMPLEMENTATION_STATUS.md` §10) remain implemented-but-unexercised pending their free API
  keys; this is unchanged from before this round and not a gap this round was scoped to close.
- **A post-render "re-render just the broken segment" auto-correction loop** was explicitly
  named as not built this round (the bounded auto-correction module in task 8 operates on
  `scene_plan.json` before the expensive final render, not after it) — documented honestly
  rather than silently assumed covered.

## Verification methodology

Every item above that could be tested against real data was: either the two real committed
projects (read-only, never modified), or a disposable scratch project/fixture built from real
production scene modules and, where relevant, real cached archival assets — never purely
synthetic or mocked inputs where a real one was available. Self-tests exist for every new
module (`railway_entities_selftest.py`, `asset_matcher_selftest.py`, and the extensions to
`ranking_selftest.py`/`verify_selftest.py`), and `engine/tests/regression_selftest.py` now
runs all of them plus the new cross-module scenarios as a single command:

```
cd engine && python3 -m tests.regression_selftest
```

This exits 0 only when every module self-test and every regression scenario genuinely
passes; its own failure-detection was verified with a deliberate break-and-restore check.

## Current state

All ten tasks (#26–#35) are complete, committed, and pushed to `origin/main`. The
`emd-ft-dieselization-test` and `steam-to-diesel-demo` committed projects are unmodified.
The interrupted Task #20 production-test directory is unmodified and untracked. The system
is ready for the user's own 5-minute script and recorded ElevenLabs voice-over for the
official acceptance test; no further improvements from this round's directive remain open.
