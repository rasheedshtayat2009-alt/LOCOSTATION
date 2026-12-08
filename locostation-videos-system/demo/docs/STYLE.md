# LOCOSTATION — visual & sound style

A direct adaptation of the Rasheed History Videos System (Lemo-Opuscar engine) for railway-history
documentaries. Same contract (`window.render(t)`, `TEXTS`, `QC`, `EV`), same 1920×1080 @ 24fps frame,
same token-driven architecture (`engine/tokens.json`) — new palette, new locomotive-card variant, new
sound palette. Nothing here is a black-and-white-only look: real colour footage and photographs stay
in colour; only genuinely black-and-white archival sources are rendered in black and white.

## Palette (`engine/tokens.json` → `color`)

| Role | Token | Hex |
|---|---|---|
| Steel Black (background) | `black` | `#101820` |
| Industrial Navy (panel/desk) | `charcoal` / `panel` / `desk` | `#243B53` / `#161F28` / `#1B262F` |
| Historical Ivory (paper, primary text) | `paper` / `text` | `#F1E9DC` |
| Industrial Steel Gray (secondary text, hairlines) | `text2` / `faint` / `hair` | `#9BA7AE` / `#5C6973` / `#34434D` |
| Warm Copper (accent, headings) | `yellow` | `#D9A441` |
| Rust Accent (route lines, verdict/emphasis) | `red` / `red_text` | `#A84B32` / `#C97A5E` |
| Paper ink (documents) | `ink` / `ink2` | `#1B1A17` / `#5B5548` |

Grade: `photo_black` / `photo_white` give archival photography a slightly warm, slightly lifted black
rather than a true digital black, consistent with the paper/ink grading used on documents.

## Type

- **Newsreader** (display serif) — titles, names, slugs.
- **IBM Plex Sans Condensed** (label) — map/scale labels, tags.
- **IBM Plex Mono** (mono) — tab labels on index cards, timecodes.
- **Courier Prime** (typewriter) — typed index-card body text, document captions.
- **Oswald** (band) — wide-letterspaced section bands.

## Scene inventory used in this acceptance test

| Scene type | Module | Used for |
|---|---|---|
| `typography` | `typography.js` | Bumper / closing cards |
| `character` | `character.js` (`loco` variant) | Locomotive introduction: print + typed data-plate card + name plate |
| `footage` | `footage.js` | Real moving archive film, colour and B&W, with its own soundtrack |
| `parallax` | `parallax.js` | Layered photographic animation from a single still |
| `map` / `atlas` | `map.js` + `tools/mapbake.py` | Real baked terrain map with route line and city labels |
| `document` | `document.js` | Primary-source document reveal with calibrated highlight marks |
| `reconstruction` | `reconstruction.js` | Honestly labelled schematic explaining a mechanism from the document |

### The locomotive data-plate (`character.js` → `locoCard`)

Renders a typed index card as a shed foreman's data plate: `model` as the header line, then whichever
of `builder / year / wheels / power / speed / weight / tractive_effort` are supplied, followed by any
verbatim `rows: [[label, value], …]` from a specific cited source. **Only show what the narration
uses** — the card's fixed-height layout (`indexCard`, `engine/scenes/common.js`) holds five rows
cleanly; a sixth will overflow the card (see `docs/ADAPTATION.md` for the bug this caused and its fix).

## Sound palette (`tools/foley.py`, `audio/mix.py`)

Railway-specific foley events: `wheel`, `steam`, `diesel`, `brake`, `points`, `horn`, `bell`, alongside
the generic set (`paper`, `tick`, `type`, `marker`, `pen`, `draw`, `chapter`). Archive footage's own
soundtrack is mixed in under `p.sound: 'bed' | 'full' | 'off'` exactly as in the source engine. Score
motion (`travel` / `pulse` / `tension` / `still`) is chosen per section from what the section shows,
unchanged from the source engine's logic — `map` scenes read as `travel`, `document`/`footage` as
`pulse`, etc. (`audio/mix.py`'s `WEIGHT` table).
