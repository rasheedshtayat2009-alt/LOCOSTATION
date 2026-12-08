# LOCOSTATION — Cinematic Railway Heritage

Visual identity for the LOCOSTATION documentary channel (railway and locomotive engineering history).
This is a **provisional, milestone-1 style** — not yet registered as a finished, reusable style. See the
STOP notice in `milestone1/README.md`.

## What this style is for

Railway and locomotive history, told as a premium industrial documentary: the texture of real steel,
real film grain, real archival paper — never a slideshow, never an "AI explainer" look. The camera is
calm. The typography is restrained. The subject is always a specific, correctly identified locomotive,
place and year — never a generic train standing in for the real one.

What it is explicitly not: Rasheed History's "crime-investigation desk" (evidence rings, authenticity
tag chips, halftone backdrops, index cards) and Opuscar kino-montage's constructivist aggression (red
diagonal bands, rapid-cut collage wipes). Both are named directly in `CHANGES.md`.

## Palette

| Role | Hex | Use |
|---|---|---|
| Steel Black | `#101820` | ground / background |
| Steel Black 2 | `#0B1116` | deeper ground, gate surrounds |
| Industrial Gray | `#34434D` | map fill, structural panels |
| Historical Ivory | `#E7E2D6` | primary text, line art |
| Warm Copper | `#C69A52` | accents, rules, route lines, kickers |
| Rust Accent | `#A84B32` | secondary accent, drive-pin highlights |

No sepia tint, no desaturation, no colourisation. Colour photographs and colour footage keep their own
colour; black-and-white material keeps its own silver. The only grade applied is a light filmic lift/
rolloff (`core.js: filmic()`) — never a tint.

## Typography

- **Barlow Condensed** (titles, names, display) — confident, condensed, never decorative.
- **Inter** (body/informational text, captions).
- **IBM Plex Mono** (technical readouts: specs, place/date cards, measurements, honesty notes).

All three are OFL-licensed Google Fonts, bundled locally under `demo/fonts/` with their `OFL-*.txt`
licenses alongside.

## Shot grammar

- A photograph or document is shown full-bleed or as a plate in frame — never behind a decorative border,
  never covered in graphics. A caption, when used, is one short line.
- Camera movement is restrained: a slow push, a held frame, a measured pan. No whip-zooms, no constant
  motion, no repeated stock shots.
- Real footage is scrubbed frame-by-frame from an extracted JPEG sequence at its own cutting — it is
  never generated, interpolated, or sped up for effect.
- An engineering explanation is a true schematic of the specific mechanism it names (a slider-crank for
  steam, a generator-to-traction-motor chain for diesel-electric) — never a generic wheel-and-piston loop
  reused for something it doesn't depict.
- A map uses real boundary data and real city coordinates; a route between them is a labelled schematic
  connector, never presented as actual track geometry.
- Transitions are mostly hard cuts. A dissolve is used sparingly, to mark a real turn in the material
  (into a title card, into a map, into a closing diagram) — never as a default.

## Scene families (this milestone)

1. Full-screen footage (`footage.js`, `mode:'full'`)
2. Historical photograph (`photograph.js`)
3. Locomotive introduction + specs (`locomotive.js`)
4. Archival film presentation (`footage.js`, `mode:'gate'`) — built, not yet used in a style frame
5. Photographic parallax (`photograph.js`, `layers`) — built, not yet exercised
6. Document / engineering drawing presentation (`document.js`)
7. Geographic railway map (`map.js`)
8. Concept-specific engineering explanation (`mechanism.js`)
9. Chapter / title card (`chapter.js`)

Families not yet built (deferred past milestone 1, per the brief's "small, excellent library" principle):
technical/historical comparison, historical timeline, cinematic opening/closing montage as their own
dedicated modules (the demo's title card and final diagram currently serve that role at small scale).
