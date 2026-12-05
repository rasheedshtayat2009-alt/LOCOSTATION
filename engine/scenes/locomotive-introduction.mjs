// engine/scenes/locomotive-introduction.mjs
// A "hero introduction" for one named locomotive: a cinematic photo push-in (coverFit + a slow
// zoom, same register as archival-photo.mjs), then an identity card slides in from the right edge
// carrying name/builder/year/key spec. The photo-led sibling of locomotive-spec-card.mjs (a pure
// data card, no photo) -- this scene keeps the photo on screen throughout rather than replacing it.
//
// params:
//   duration    seconds (required)
//   imagePath   absolute local file path to the locomotive photo (required)
//   name        locomotive name/class/road number, e.g. "Santa Fe EMD FT No. 103"
//   builder     e.g. "Electro-Motive Division, General Motors"
//   yearBuilt   e.g. "1943"
//   keySpec     a single headline spec, e.g. "1,350 hp per unit (4-unit set)"
//   caption     optional technical lower-third label
import { pathToFileURL } from 'url';
import { pageTemplate, RUNTIME_HELPERS_SRC } from './_shared.mjs';

export function buildPage(params = {}) {
  const { duration = 8, imagePath, name = '', builder = '', yearBuilt = '', keySpec = '', caption = '' } = params;
  if (!imagePath) throw new Error('locomotive-introduction: params.imagePath is required');
  const imageUrl = pathToFileURL(imagePath).href;

  const bodyScript = `
${RUNTIME_HELPERS_SRC}
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');
window.DUR = ${JSON.stringify(duration)};
const NAME = ${JSON.stringify(name)};
const BUILDER = ${JSON.stringify(builder)};
const YEAR = ${JSON.stringify(yearBuilt)};
const KEY_SPEC = ${JSON.stringify(keySpec)};
const CAPTION = ${JSON.stringify(caption)};

const img = await loadImage(${JSON.stringify(imageUrl)});

const CARD_T0 = Math.min(1.1, window.DUR * 0.2);
const CARD_SLIDE_D = 0.7;
const CARD_W = 620;
const ROW_FONT = '500 27px ' + FONTS.mono, ROW_LINE_H = 32;

function wrapLines(text, maxWidth, font) {
  ctx.font = font;
  const words = String(text).split(' ');
  const lines = []; let line = '';
  for (const w of words) {
    const test = line ? line + ' ' + w : w;
    if (ctx.measureText(test).width > maxWidth && line) { lines.push(line); line = w; }
    else line = test;
  }
  if (line) lines.push(line);
  return lines;
}

// Precompute each row's wrapped line count up front so rows stack with real (not assumed) height
// -- a long builder name that wraps to two lines must push the next row down, never overlap it.
const ROWS_RAW = [
  { label: 'BUILDER', value: BUILDER },
  { label: 'YEAR BUILT', value: YEAR },
  { label: 'KEY SPEC', value: KEY_SPEC },
].filter(r => r.value);
let cumY = 340;
const ROWS = ROWS_RAW.map(r => {
  const lines = wrapLines(r.value, CARD_W - 150, ROW_FONT);
  const y = cumY;
  cumY += 32 + lines.length * ROW_LINE_H + 26;
  return { ...r, lines, y };
});
const ROW_T0 = CARD_T0 + 0.55, ROW_GAP = 0.3, ROW_D = 0.4;

window.render = function render(t) {
  ctx.fillStyle = COLORS.steelBlack;
  ctx.fillRect(0, 0, W, H);

  // cinematic push-in on the photo, continues for the whole duration
  const zoom = lerp(1.0, 1.1, easeInOut(clamp(t / Math.max(window.DUR, 1e-6), 0, 1)));
  coverFit(ctx, img, img.naturalWidth, img.naturalHeight, 0, 0, W, H, 0.5, 0.45, zoom);
  drawVignette(ctx, 0.42);

  // identity card: slides in from the right edge, settles, stays
  const slideP = easeOut(seg(t, CARD_T0, CARD_T0 + CARD_SLIDE_D));
  if (slideP > 0) {
    const cardX = W - CARD_W + (1 - slideP) * CARD_W;
    ctx.save();
    ctx.fillStyle = 'rgba(16,24,32,0.72)';
    ctx.fillRect(cardX, 0, CARD_W, H);
    ctx.fillStyle = COLORS.warmCopper;
    ctx.fillRect(cardX, 0, 6, H);

    const textX = cardX + 70;
    ctx.textAlign = 'left';
    ctx.fillStyle = COLORS.historicalIvory;
    ctx.font = '600 58px ' + FONTS.title;
    wrapFillText(NAME, textX, 220, CARD_W - 130, 62);

    ctx.fillStyle = COLORS.warmCopper;
    ctx.fillRect(textX, 260, 90, 5);

    ROWS.forEach((row, i) => {
      const rt0 = ROW_T0 + i * ROW_GAP;
      const p = easeOut(seg(t, rt0, rt0 + ROW_D));
      if (p <= 0) return;
      const y = row.y;
      const dx = (1 - p) * 30;
      ctx.save();
      ctx.globalAlpha = p;
      ctx.font = '500 19px ' + FONTS.mono;
      ctx.fillStyle = COLORS.warmCopper;
      ctx.fillText(row.label, textX + dx, y);
      ctx.font = ROW_FONT;
      ctx.fillStyle = COLORS.historicalIvory;
      row.lines.forEach((ln, li) => ctx.fillText(ln, textX + dx, y + 32 + li * ROW_LINE_H));
      ctx.restore();
    });
    ctx.restore();
  }

  drawGrain(ctx, t, 0.04);
  drawLowerThirdCaption(ctx, CAPTION);
};

function wrapFillText(text, x, y, maxWidth, lineHeight) {
  const words = String(text).split(' ');
  let line = '', yy = y;
  for (const w of words) {
    const test = line ? line + ' ' + w : w;
    if (ctx.measureText(test).width > maxWidth && line) {
      ctx.fillText(line, x, yy);
      line = w; yy += lineHeight;
    } else line = test;
  }
  if (line) ctx.fillText(line, x, yy);
}

window.TEXTS = function TEXTS(t) {
  const out = [];
  if (NAME) out.push({ id: 'name', text: NAME, x0: W - 620, y0: 160, x1: W, y1: 280 });
  ROWS.forEach((row, i) => out.push({ id: 'row' + i, text: row.label + ': ' + row.value, x0: W - 550, y0: 320 + i * 58, x1: W - 30, y1: 320 + (i + 1) * 58 }));
  if (CAPTION) out.push({ id: 'caption', text: CAPTION, x0: 0, y0: H - 90, x1: W, y1: H - 90 + 64 });
  return out;
};

window.READY = true;
`;

  return pageTemplate({ title: 'locomotive-introduction', bodyScript });
}
