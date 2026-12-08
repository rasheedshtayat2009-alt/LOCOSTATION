// LOCOSTATION — Cinematic Railway Heritage
// Visual-identity tokens: the fixed palette, type and restrained motion/grain constants
// shared by every page this style renders. Values are pinned here, not re-typed per page.
//
// This is a documentary style about real railway history, not a stylised animation —
// every constant below is deliberately understated; see the one-line "why" on each.

export const colors = {
  steelBlack: '#101820',      // deepest ground / letterbox — reads as night-shop iron, not pure black (keeps shadow detail, avoids a "poster" crush)
  industrialGray: '#34434D',  // secondary ground, panels, inactive UI — a true workshop grey, never a saturated "tech" blue-grey
  historicalIvory: '#E7E2D6', // primary text / paper tone — an aged-paper warm off-white, not print-white, so it sits inside archival material instead of cutting through it
  warmCopper: '#C69A52',      // sparing accent for emphasis (a key word, a rule, an active label) — a metal tone, not a brand colour, so it reads as "the machine", not "the graphic design"
  rustAccent: '#A84B32',      // rarest accent, reserved for a single warning/critical mark per frame — kept scarce so it never competes with the copper accent or tips the palette into poster territory
};

export const fonts = {
  headline: {
    family: 'Barlow Condensed',
    weights: { regular: 400, semibold: 600, bold: 700 },
    files: {
      400: '../assets/fonts/BarlowCondensed-Regular.ttf',
      600: '../assets/fonts/BarlowCondensed-SemiBold.ttf',
      700: '../assets/fonts/BarlowCondensed-Bold.ttf',
    },
    use: 'important titles / headlines only — condensed so a long locomotive or place name sets in one measured line instead of forcing a shouting type size',
  },
  body: {
    family: 'Inter',
    weights: { regular: 400, semibold: 600 },
    files: {
      400: '../assets/fonts/Inter-Variable.ttf', // variable font; select weight via font-weight
      600: '../assets/fonts/Inter-Variable.ttf',
    },
    use: 'informational graphics / body copy / subtitle labels — a neutral humanist sans so information reads as information, not as a design flourish',
  },
  technical: {
    family: 'IBM Plex Mono',
    weights: { regular: 400, medium: 500 },
    files: {
      400: '../assets/fonts/IBMPlexMono-Regular.ttf',
      500: '../assets/fonts/IBMPlexMono-Medium.ttf',
    },
    use: 'dates, measurements, locomotive specifications and other technical labels — monospace reads as an instrument readout or a record plate, which keeps facts feeling sourced rather than designed',
  },
};

export const motion = {
  grainOpacity: 0.06,     // restrained film grain (0.04–0.08 target) — present enough to unify archival and present-day footage, never heavy enough to read as a "vintage filter" effect
  grainSize: 1.6,         // px scale of the grain texture — fine-grained so it sits as texture, not as visible dither/noise pattern
  pushInSpeed: 0.012,     // fractional scale gained per second on a push-in (≈1.2%/s) — a slow, almost-imperceptible creep, never a punch-in; documentary stillness over kinetic energy
  pushInEase: 'cubic-out', // eases to a stop rather than cutting on motion — a hold should feel settled, not interrupted
  holdMinSeconds: 2.2,    // minimum time any single composed frame/caption stays up — gives archival material room to be read, instead of a machine-beat cutting rhythm
  dissolveSeconds: 1.4,   // default cross-dissolve duration between an archival photo and its matched 3D mechanism view — slow enough to feel like a considered match-cut, not a wipe effect
  vignetteStrength: 0.18, // mild corner falloff (0–1) — echoes a printed photograph's edge without darkening the frame into a mood piece
};

export default { colors, fonts, motion };
