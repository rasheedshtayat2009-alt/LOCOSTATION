# Limitations — "Sleepers: The Second Life" (rebuilt on the LOCOSTATION engine)

Honest, specific notes on where this episode falls short of a finished piece, carried forward from the prior
build where the gap still applies, and updated where the new engine changes the situation.

1. **No licensed moving footage.** As with the prior build, no openly licensed video of UK sleeper
   removal/renewal could be found (including BFI Player's "Hartlepool Sleeper Depot" newsreel, which covers
   exactly this subject but is licensed for on-site streaming only, not reuse). Every scene is a still
   photograph or document, not footage.
2. **S1 does not literally show a raised bed or a garden centre.** No licensed photo exists of a sleeper built
   into a raised bed, or sold at a garden centre. The opening instead shows a real pile of removed,
   creosote-blackened sleepers; the "raised bed" and "garden centre" specifics are carried by the narration
   alone.
3. **The plastic-sleeper shot is a lab specimen, not an installed sleeper.** What's shown is a real, directly
   relevant figure from a published, peer-reviewed feasibility study — mechanical test specimens of the
   material — correctly captioned as such, not implied to be a finished, in-track product.
4. **The hazardous-waste document is a substitute, not the ideal source.** The UK Environment Agency's own
   Regulatory Position Statements that most directly classified sleeper/pole waste (RPS 207, RPS 291) are
   withdrawn from gov.uk with no accessible archived copy from this network. The HSE's current (Nov 2025)
   biocide-renewal opinion is used instead — current, official, and it independently supports the same claim
   (creosote-treated material must go to "disposal as hazardous waste", railway sleepers named explicitly as
   the exception to the surface-water rule) — but it is a technical regulatory opinion, not a plain
   consumer-facing notice. The on-screen crop is two legible passages from page 22 of a 28-page document.
5. **Source photo resolution.** The seven Geograph photographs download at 640px wide (Geograph's standard
   public-reuse size). The new engine's `character.js` bare-photo mode prints each at a size tuned per shot
   (640–780px on the finished 1920×1080 frame): at most about a 1.2x upscale, within this project's own QC
   budget (`tokens.json: qc.max_upscale.photo = 1.6`) and well short of a full-bleed cover treatment. No photo
   was upscaled past that budget.
6. **No subagent research was taken on faith.** Every asset was personally opened and inspected (photographs
   viewed directly; the HSE PDF's actual railway-sleeper and hazardous-waste passages located, re-verified
   against a fresh `pdftotext` extraction of the real source document, and their on-screen highlight boxes
   measured pixel-by-pixel against the prepared image) before use.
7. **Audio sync.** Scene boundaries and the document scene's highlight timing are built from word-level
   forced-alignment of the real voice-over recording (`raw/transcript.json`, faster-whisper `small.en`),
   cross-checked against the recording's own pause structure — not estimated from the script text's word count.
   The rendered film was reviewed frame-by-frame against this timing (ten still frames spanning every scene,
   including both document highlight marks at the moments they should be mid-reveal and fully formed) and the
   mix was loudness-measured (-13.9 LUFS integrated, -2.8 dBFS true peak). No human listen-through of the final
   mix was possible in this environment (no audio playback device); a listen-through is recommended before this
   is treated as final for release.
