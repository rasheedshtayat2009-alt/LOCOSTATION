# Limitations — "Sleepers: The Second Life"

Honest, specific notes on where this trial episode falls short of a finished piece, matching the project's
standing disclosure practice from Milestone 1.

1. **Source photo resolution.** Every Geograph image used here downloads at 640px wide — Geograph's standard
   public-reuse size, not a restriction I imposed. Drawn full-screen at 1920×1080 that would be roughly a 3×
   upscale, well past this project's own QC budget (`tokens.json: qc.max_upscale.photo = 1.6`). Rather than
   either breaking that budget or discarding otherwise-strong, correctly-licensed photographs, I added an
   optional `box` sizing mode to `engine/scenes/photograph.js`: it sizes the image to its own resolution (like
   `document.js` already does for scanned pages) and presents it as a smaller plate on a dark ground, never
   upscaled past budget. The visible result is a deliberately smaller, "exhibit" look for most of this episode's
   photography, not the full-bleed cinematic cover used in the Milestone 1 demo — an honest trade for real,
   properly-licensed, lower-resolution source material instead of none, a fake crop, or a budget violation.
2. **No licensed moving footage.** Despite a genuine search (including BFI Player's "Hartlepool Sleeper Depot"
   newsreel, which shows exactly this subject but is licensed for on-site streaming only, not reuse), no openly
   licensed video of UK sleeper removal/renewal could be found. S5 ("every year, Britain's railway pulls up...")
   is a still photograph, not footage, unlike the Milestone 1 demo's footage scenes.
3. **S1 does not literally show a raised bed or a garden centre.** No licensed photo exists (checked on Geograph
   and Wikimedia Commons) of a sleeper actually built into a raised bed, or of sleepers for sale at a garden
   centre. The opening instead shows a real pile of removed, blackened, creosote-soaked sleepers — true to the
   texture the voice-over describes — while the "raised bed" and "garden centre" specifics are carried by the
   narration alone, not illustrated literally.
4. **The plastic-sleeper shot is a lab specimen, not an installed sleeper.** No openly-licensed photo exists of
   a recycled-plastic composite sleeper actually installed in UK track (these are a next step for the research,
   if the user wants it continued). What's shown is a real, directly relevant photograph from a published,
   peer-reviewed feasibility study — two lab-molded mechanical test specimens of the same material — correctly
   captioned as such in CREDITS.md, not implied to be a finished, in-track product.
5. **The hazardous-waste document is a substitute, not the ideal source.** The UK Environment Agency's own
   Regulatory Position Statements that most directly classified sleeper/pole waste (RPS 207, RPS 291) are
   withdrawn from gov.uk with no accessible archived copy from this network. The HSE's current (Nov 2025)
   biocide-renewal opinion is used instead — a real, current, official document that independently supports the
   same claim (it requires "disposal as hazardous waste" for creosote-treated material, railway sleepers named
   explicitly) — but it is a technical regulatory opinion, not a plain consumer-facing "this is hazardous waste"
   notice. The on-screen crop is one legible paragraph from page 22, not the whole 28-page document.
6. **No subagent research was taken on faith.** Every downloaded asset in `assets/raw/` was personally opened and
   inspected (images viewed directly; the PDF's actual sleeper/hazardous-waste pages located and rendered) before
   use, and the three gaps the first research pass left open were closed or honestly left closed by a second,
   personal search — not guessed.
7. **Audio sync.** Scene cuts are placed against word-level forced-alignment timing of the real voice-over
   recording (`assets/raw/transcript.json`, faster-whisper `small.en`), cross-checked against the recording's own
   pause structure (`ffmpeg silencedetect`) — not estimated from the script text's word count alone. No manual
   listen-through of the final mix was possible in this environment (no audio playback); sync should be verified
   by ear before this is treated as final.
