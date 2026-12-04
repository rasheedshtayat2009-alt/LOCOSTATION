Based on Kino-Montage (kino-montage) from Lemo-Opuscar, with techniques borrowed from Archive Light Table and Precise Mechanism.

# LOCOSTATION — Cinematic Railway Heritage — Style Prompt

> Real archival railway footage and photographs, treated naturally and held long enough to be read. A slow push-in finds the one detail that matters — a builder's plate, a gauge, a hand on a lever — then settles. Where the record calls for precision (a boiler, a valve gear, a coupling), the same object appears a second time as a clean 3D mechanism, matched in frame and angle to the photograph it dissolves from, so the machine explains itself without ever leaving the documentary's own calm.
> References (grammar only): restrained archival-footage documentary (long holds, measured push-ins, natural grading that respects the source); museum object photography (true proportions, true wear, a plate that states what something is); technical cutaway diagrams used sparingly, as an aid, not as a graphic style. Copy none of their shots, layouts or music, and never name them in the film.

## 1. Essence, and what it is not

1. **The record is the image.** Every shot is real archival film, a real photograph, or a 3D model built to the real object's drawings and measurements. Nothing is invented to look dramatic; nothing is redrawn to look stylish.
2. **Treated, not graded away.** Footage and photographs keep their own tonality — their grain, their damage, their period. Correction is light: dust and scratch reduction, a gentle level and white-balance pass, never a strong colour grade that would overwrite what the material actually looked like.
3. **The hold is the editor.** A frame earns its place by being worth looking at for several seconds, not by how fast it can be cut against the next one. There is no beat grid, no machine-pulse editing rhythm, no acceleration.
4. **Type informs, it does not perform.** Titles are set once, held, and removed; labels are quiet and attach to a real thing in frame. Nothing stacks, slams, or counts up for its own sake.
5. **The machine explains itself once, precisely.** When a mechanism needs to be understood, a single calm dissolve carries the viewer from the archival photograph of the part into a matched 3D view of the same part — same angle, same framing, same scale — and back. This is the style's one permitted piece of non-archival imagery, used sparingly, always anchored to a real object.

**Not Constructivist Montage**: no diagonal bands, no cut-out photomontage figures, no printed red-ink colour scheme, no machine-beat cutting or accelerating shot lengths — this style moves deliberately away from that poster-and-pulse grammar. **Not Swiss Motion Graphics**: no grid-driven kinetic type, no slide-style graphic system. **Not a dark tech keynote**: no glow, no neon accents, no product-launch pacing. **Not a vintage filter reel**: grain and vignette are a texture choice, not a costume — the material is never faked to look "older" than it already is. **Not Archive Light Table itself**: the object is not lying on a lit table under a loupe; it lives in its own archival frame and in the open 3D mechanism view, not inside a glass-and-light-table apparatus.

## 2. Materials & rendering

- **Two image sources only, used in sequence, never layered as a collage**: (1) archival footage and photographs, framed and held as shot; (2) a matched 3D mechanism view of the same object, used only to carry a dissolve forward from an archival still of that object.
- **Archival treatment** (light, reversible, documentary-first): dust/scratch reduction → a single gentle levels pass per source (black point / white point only, no S-curve punch) → natural white balance correction, never a colour-scheme regrade. Archive film keeps its own period frame rate and a touch of natural flicker; it is never smoothed into modern 60 fps motion.
- **Resolution honesty**: archival material is framed at or near its native resolution — crop and reframe before enlarging; a low-resolution source stays inside a smaller window rather than being upscaled to fill 1920×1080.
- **Grain**: one fine, fixed-seed grain layer over the whole frame, opacity in the `tokens.mjs` `motion.grainOpacity` range (0.04–0.08; default 0.06) — present so modern inserts and archival material read as one film stock, never heavy enough to look like a vintage filter.
- **Vignette**: mild corner falloff only (`motion.vignetteStrength` ≈ 0.18) — a nod to the printed photograph's edge, not a mood effect.
- **The 3D mechanism view**: built to the object's real dimensions and tolerances (gear counts, rod lengths, true proportions from drawings or measurements, in the manner of Precise Mechanism's engineered-not-sculpted geometry), lit with a single soft key and a weak fill — no stylised cel shading, no system-colour coding. Materials read as worn metal, not an anatomy-plate illustration: brushed steel, blued steel, oiled iron, brass highlights only where the real part would have them.
- **The matched dissolve** (borrowed in spirit from Archive Light Table's "object comes alive" move, built without its light-table apparatus): the archival photograph's camera angle, crop and approximate focal length are measured once; the 3D mechanism is framed to match within a few degrees and the same crop before the dissolve begins, so the cut reads as the object continuing, not as a scene change.
- **Caption plates**: a flat `industrialGray` or `steelBlack` card at low opacity (≈0.74–0.85) behind type set over footage, so technical labels stay legible without a hard box.

## 3. Colour logic

| Role | Value | Use |
|---|---|---|
| Steel Black | `#101820` | letterbox, deepest shadow, caption-plate ground, end-of-section holds |
| Industrial Gray | `#34434D` | secondary grounds, inactive/already-explained labels, plate borders |
| Historical Ivory | `#E7E2D6` | primary text on dark grounds, paper/print tone, the one "clean" surface in the frame |
| Warm Copper | `#C69A52` | sparing accent — an active label's leader and dot, a single underline, the mechanism view's warm highlight |
| Rust Accent | `#A84B32` | rarest mark — reserved for one critical callout per sequence (a failure point, a key date), never decorative |

- The archival image keeps its own natural tonality; the five tokens above live in the graphic layer (type, plates, leaders, the mechanism view's accent lighting) and are never used to regrade the footage itself.
- Warm Copper and Rust Accent are never both active in the same frame at full strength — Copper carries ordinary emphasis, Rust is held back for the one moment that needs it, so the palette stays calm rather than sliding toward a poster's hot/cold contrast.
- No red-and-black print scheme, no saturated hue blocks: this palette is metal, paper and two accents, not a graphic design system laid over the history.

## 4. Type & subtitles

| Use | Face | Notes |
|---|---|---|
| Important titles / headlines (chapter cards, locomotive names, place names) | Barlow Condensed, 600–700 | one measured line, Historical Ivory on Steel Black or over a quiet still; condensed so a long name never forces an oversized type size |
| Informational graphics / body / subtitle labels | Inter, 400–600 | subtitles, credit lines, map and diagram labels; 400 for running text, 600 for small label headers |
| Dates, measurements, specifications, technical labels | IBM Plex Mono, 400–500 | e.g. `No. 844 · 4-8-4 · BUILT 1944`, gauges, tonnages, dates; always set in caps-or-as-written numerals, never stylised |

- **Quiet hierarchy, not performance**: a headline appears once, holds at least `motion.holdMinSeconds` (≈2.2 s) past the point it is fully legible, and leaves cleanly — no slam, no letter-by-letter reveal, no counting animation.
- **Labels attach to real things**: a small dot and a short straight leader connect a technical label to the part or place it describes, in the manner of a museum object label — never floating free, never centred over the image as a banner.
- **Subtitles**: bottom-third, Inter over a low-opacity Steel Black plate, one language per line; hold ≥ max(1.8 s, speech + 0.6 s), matching the library's own readability floor.
- **Never**: all-caps aggressive display type, stacked diagonal type blocks, type used as a structural graphic element (a Kino-Montage move this style specifically avoids), drop shadows, outlines, or any treatment that calls attention to the lettering itself rather than to what it names.

## 5. Motion quality

- 24 fps, natural for archival sources; the 3D mechanism view renders on the same cadence so a dissolve between the two never reveals a frame-rate seam.
- **The push-in is the primary move**: a slow, continuous scale gain (`motion.pushInSpeed` ≈ 1.2 %/second, easing to a stop — `motion.pushInEase`), applied to find one detail and then hold. It is barely perceptible moment to moment; its presence is only felt across several seconds.
- **The hold is deliberate, not static filler**: even a still photograph carries the push-in, or a very slow natural film-grain flicker, so nothing on screen is a frozen graphic — but nothing moves quickly either.
- **The matched dissolve** runs over `motion.dissolveSeconds` (≈1.4 s), both images held in their matched framing through the cross-fade — no wipe, no spin, no zoom-through-the-lens effect.
- **No acceleration, no beat grid**: shot lengths are set by how long the material needs to be read, not by a tempo. This is the clearest way this style differs from Constructivist Montage, which times every cut to a BPM grid.
- What never moves fast: the camera (always a push-in or a held frame, never a whip pan or a slam), the type (fades and clean cuts only), the palette (no colour animates between frames).

## 6. Camera grammar

| Move | What it expresses | Can serve |
|---|---|---|
| slow push-in on a still or film frame | attention arriving at a detail | a builder's plate, a face in a work crew, a single instrument reading |
| static hold, very slow natural flicker only | letting the record speak for itself | an establishing photograph, a document, a timetable page |
| measured pan along a photograph or a long document | surveying real width (a train length, a ledger, a panorama) | a train formation, a works floor, a long table of figures |
| matched dissolve: archival photo → 3D mechanism, same framing | explaining how something works without leaving the documentary's calm | a valve gear, a coupling, a boiler cutaway, any part whose operation a still photo can't show |
| slow pull-back from the mechanism view back to archival material | returning the viewer from explanation to history | closing a technical aside, returning to the narrative line |

- Every move is smooth and monotone — no overshoot, no stepping, no handheld simulation. Camera parameters change on gentle eased curves, never cut mid-move.
- The camera never performs for its own sake: a push-in exists because there is something worth being pushed toward, not as a default "keep it alive" tic.

## 7. Sound palette

- **Score**: restrained orchestral and ambient — low strings, occasional solo brass or woodwind phrase, sparse piano or mallet percussion used as punctuation rather than a pulse. No ostinato ticking against a beat grid; no synthetic pads. Sampled from CC0/royalty-free orchestral libraries, mixed under the voice.
- **Industrial ambience**: real or recorded workshop and railway sound — distant steam, a rail joint, a shop floor — used as texture under narration, roughly 20 dB below the voice, never as a rhythmic element.
- **Foley is sparse and literal**: a lever, a stamp, a door — only where the image shows the action, never added to punctuate a cut that doesn't need it.
- **Narration**: measured, documentary cadence, one idea per sentence; levelled and compressed gently, mastered to about −14 LUFS with peaks limited, matching the library's own mix target.
- **No machine-beat foley layer**: unlike Constructivist Montage's slam/clank/stamp vocabulary locked to a BPM grid, this style's sound exists to support the image's own pace, not to drive an editing tempo.

## 8. Native moves

1. **The matched dissolve** (this style's signature move): an archival photograph of a locomotive part dissolves, in the same framing, into a precisely matched 3D mechanism view of that part in motion, then dissolves back — explanation without leaving the documentary register.
2. **The plate reads the object**: a technical label (IBM Plex Mono) attaches by a short leader to the real part or figure it names, exactly as a museum object label would, never as a floating graphic.
3. **The held frame carries the weight**: instead of cutting to the next idea, the style trusts a single well-chosen photograph, pushed into slowly, to hold the emotional or informational weight of a beat.
4. **Natural correction, never a costume**: footage keeps its own grain, period and damage; the only universal treatment is the one shared grain layer and vignette that unify archival and present-day material.
5. **The quiet return**: after a mechanism explanation, a slow pull-back hands the film back to the archival material — the technical aside never becomes the film's dominant register.

## 9. Pitfalls of the medium

- **Reaching for a strong colour grade**: the brief is "authentic archival footage/photos treated naturally" — a loud teal/orange or sepia-wash grade destroys the historical authenticity this style exists to protect. Keep correction to level and white balance only.
- **Drifting toward Constructivist Montage**: diagonal bands, red ink, cut-out photomontage figures, or any BPM-locked cutting rhythm belong to that style, not this one. If a cut wants to happen "on the beat," slow it down instead.
- **Aggressive typography**: stacked diagonal blocks, letter-by-letter slams, oversized shouting headlines — this style's type is quiet and condensed, not structural or theatrical.
- **Machine-beat editing**: shortening shots to build energy is the opposite of this style's intent; a sequence that wants more energy should instead find a better detail to push into, not a faster cut.
- **Upscaling low-resolution archive film to fill the frame**: it turns to mush; frame it smaller or crop tighter instead.
- **Overusing the mechanism dissolve**: it is the style's one signature move precisely because it is rare — once or twice a film, for the part that truly needs it, not as a default transition.
- **Grain or vignette read as a "filter"**: both should be nearly invisible on their own and only noticeable as consistency across cuts; if a frame "looks vintage" because of the treatment rather than because of its content, pull it back.

## 10. Range of variation

The agent decides per film: which photographs and footage carry the narrative, whether and how often the matched-dissolve mechanism move is used (a film about a single locomotive might use it twice; a broader history might use it once or not at all), the exact push-in speed within the restrained range the tokens define, how much workshop ambience versus score carries a given sequence, and the balance between held photographs and moving archival footage.

- Subjects that fit: locomotive and rolling-stock histories, railway infrastructure and engineering heritage, works and workshop histories, restoration projects, railway museum collections — any railway-history subject where the real record (film, photographs, drawings, measurements) is strong enough to carry the film on its own authority.
- What stays fixed regardless of subject: the five-colour palette, the three-typeface roles, the restrained grain and vignette range, the push-in-and-hold camera grammar, and the absence of machine-beat cutting or constructivist graphic language.
