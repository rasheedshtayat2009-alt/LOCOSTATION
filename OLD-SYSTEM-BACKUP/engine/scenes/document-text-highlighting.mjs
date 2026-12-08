// engine/scenes/document-text-highlighting.mjs
// Shows a document/page image fully visible (letterboxed/"contained", never cropped the way a
// photo is -- a document that loses its margin or a cut-off clause is a different kind of
// mistake than a cropped photo) with sequential semi-transparent copper highlight boxes appearing
// over author-specified regions at author-specified times, each with a small label, simulating
// "look at this specific passage." This performs NO OCR and makes no claim to have read the
// document -- it only draws a box at coordinates the caller supplies.
//
// params:
//   duration          seconds (required)
//   imagePath         absolute local file path to the document/page scan (required)
//   title             optional headline
//   highlightRegions  [{ x, y, w, h, label, showAtSeconds }] normalized 0-1 rect + time (required)
import { pathToFileURL } from 'url';
import { pageTemplate, RUNTIME_HELPERS_SRC } from './_shared.mjs';

export function buildPage(params = {}) {
  const { duration = 10, imagePath, title = '', highlightRegions = [] } = params;
  if (!imagePath) throw new Error('document-text-highlighting: params.imagePath is required');
  if (!Array.isArray(highlightRegions) || highlightRegions.length === 0) {
    throw new Error('document-text-highlighting: params.highlightRegions needs at least 1 entry');
  }
  const imageUrl = pathToFileURL(imagePath).href;

  const bodyScript = `
${RUNTIME_HELPERS_SRC}
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');
window.DUR = ${JSON.stringify(duration)};
const TITLE = ${JSON.stringify(title)};
const REGIONS = ${JSON.stringify(highlightRegions)};

const img = await loadImage(${JSON.stringify(imageUrl)});

// contain-fit: the whole document stays visible, letterboxed rather than cropped (the opposite
// choice from coverFit, deliberately -- see file header)
function containFit(mw, mh, x, y, w, h) {
  const s = Math.min(w / mw, h / mh);
  const dw = mw * s, dh = mh * s;
  const ox = x + (w - dw) / 2, oy = y + (h - dh) / 2;
  return { ox, oy, dw, dh };
}

const PAGE_TOP = TITLE ? 150 : 60, PAGE_BOTTOM = H - 60;
let FIT = null;

window.render = function render(t) {
  ctx.fillStyle = COLORS.steelBlack;
  ctx.fillRect(0, 0, W, H);

  FIT = containFit(img.naturalWidth, img.naturalHeight, 40, PAGE_TOP, W - 80, PAGE_BOTTOM - PAGE_TOP);
  ctx.save();
  ctx.fillStyle = COLORS.historicalIvory;
  ctx.fillRect(FIT.ox, FIT.oy, FIT.dw, FIT.dh);
  ctx.drawImage(img, FIT.ox, FIT.oy, FIT.dw, FIT.dh);
  ctx.strokeStyle = COLORS.industrialGray;
  ctx.lineWidth = 2;
  ctx.strokeRect(FIT.ox, FIT.oy, FIT.dw, FIT.dh);
  ctx.restore();

  if (TITLE) {
    ctx.save();
    ctx.textAlign = 'center';
    ctx.fillStyle = COLORS.historicalIvory;
    ctx.font = '600 38px ' + FONTS.title;
    ctx.fillText(TITLE, W / 2, 68);
    ctx.restore();
  }

  REGIONS.forEach((r, i) => {
    const showAt = r.showAtSeconds || 0;
    const p = easeOut(seg(t, showAt, showAt + 0.4));
    if (p <= 0) return;
    const rx = FIT.ox + r.x * FIT.dw;
    const ry = FIT.oy + r.y * FIT.dh;
    const rw = r.w * FIT.dw;
    const rh = r.h * FIT.dh;
    // a gentle pulse so a held highlight still reads as "live attention", not a static sticker
    const pulse = 0.22 + 0.06 * Math.sin((t - showAt) * 3.2);
    ctx.save();
    ctx.globalAlpha = p;
    ctx.fillStyle = COLORS.warmCopper;
    ctx.globalAlpha = p * Math.max(0.1, pulse);
    ctx.fillRect(rx, ry, rw, rh);
    ctx.globalAlpha = p;
    ctx.strokeStyle = COLORS.warmCopper;
    ctx.lineWidth = 3;
    ctx.strokeRect(rx, ry, rw, rh);

    if (r.label) {
      const labelY = ry > FIT.oy + 40 ? ry - 14 : ry + rh + 30;
      ctx.textAlign = 'left';
      ctx.font = '500 20px ' + FONTS.mono;
      const padX = 10, textW = ctx.measureText(r.label).width;
      ctx.fillStyle = 'rgba(16,24,32,0.82)';
      ctx.fillRect(rx, labelY - 24, textW + padX * 2, 30);
      ctx.fillStyle = COLORS.warmCopper;
      ctx.fillText(r.label, rx + padX, labelY - 3);
    }
    ctx.restore();
  });

  drawGrain(ctx, t, 0.04);
};

window.TEXTS = function TEXTS(t) {
  const out = [];
  if (TITLE) out.push({ id: 'title', text: TITLE, x0: 0, y0: 20, x1: W, y1: 90 });
  REGIONS.forEach((r, i) => {
    if (t >= (r.showAtSeconds || 0) && r.label) {
      out.push({ id: 'region' + i, text: r.label, x0: 0, y0: H - 60, x1: W, y1: H });
    }
  });
  return out;
};

window.READY = true;
`;

  return pageTemplate({ title: 'document-text-highlighting', bodyScript });
}
