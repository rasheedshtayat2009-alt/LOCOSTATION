// engine/scenes/historical-reconstruction.mjs
// For situations with NO surviving footage/photo: this scene exists specifically to implement
// this project's "last resort, clearly labeled" fallback rule (see the research module's fallback
// chain, which flags "recommend_ai_reconstruction_disclosure" when nothing archival can be found
// at all). The on-screen disclaimer is the MOST important part of this component -- large,
// persistent for the whole scene, high-contrast, impossible to miss -- not a small corner caption
// like other scenes' source captions. If imagePath is given (e.g. a modern reference/preservation
// photo standing in to illustrate an undocumented past scene), the SAME prominent disclaimer still
// shows; this scene never presents reconstructed/non-archival imagery as if it were real archival
// material.
//
// params:
//   duration            seconds (required)
//   title               headline, e.g. "THE 1939 DEMONSTRATION RUN"
//   reconstructionLabel what's being illustrated, e.g. "ARTIST'S ILLUSTRATION OF THE SCENE DESCRIBED"
//   imagePath           optional reference/illustration image (absolute local file path)
//   description         optional one or two sentences of context, shown as body text
import { pathToFileURL } from 'url';
import { pageTemplate, RUNTIME_HELPERS_SRC } from './_shared.mjs';

const DISCLAIMER = 'ILLUSTRATIVE HISTORICAL RECONSTRUCTION — NOT AN ARCHIVAL IMAGE';

export function buildPage(params = {}) {
  const {
    duration = 8,
    title = '',
    reconstructionLabel = '',
    imagePath = null,
    description = '',
  } = params;
  const imageUrl = imagePath ? pathToFileURL(imagePath).href : null;

  const bodyScript = `
${RUNTIME_HELPERS_SRC}
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');
window.DUR = ${JSON.stringify(duration)};
const TITLE = ${JSON.stringify(title)};
const RECON_LABEL = ${JSON.stringify(reconstructionLabel)};
const DESCRIPTION = ${JSON.stringify(description)};
const DISCLAIMER = ${JSON.stringify(DISCLAIMER)};

const img = ${imageUrl ? `await loadImage(${JSON.stringify(imageUrl)})` : 'null'};

const BAR_H = 96;

function wrapText(text, maxWidth, font) {
  ctx.save(); ctx.font = font;
  const words = String(text).split(/\\s+/);
  const lines = [];
  let line = '';
  for (const w of words) {
    const test = line ? line + ' ' + w : w;
    if (ctx.measureText(test).width > maxWidth && line) {
      lines.push(line);
      line = w;
    } else {
      line = test;
    }
  }
  if (line) lines.push(line);
  ctx.restore();
  return lines;
}

window.render = function render(t) {
  ctx.fillStyle = COLORS.steelBlack;
  ctx.fillRect(0, 0, W, H);

  // the illustration area (if any), desaturated-feeling via a steady overlay tint so it never
  // reads as a crisp, confident archival photograph even visually
  if (img) {
    ctx.save();
    coverFit(ctx, img, img.naturalWidth, img.naturalHeight, 0, BAR_H, W, H - BAR_H * 2, 0.5, 0.5, 1.0);
    ctx.fillStyle = 'rgba(16,24,32,0.38)';
    ctx.fillRect(0, BAR_H, W, H - BAR_H * 2);
    ctx.restore();
  } else {
    // no image at all: a plain neutral field, so the disclaimer + text carry the whole scene
    ctx.save();
    ctx.fillStyle = COLORS.industrialGray;
    ctx.globalAlpha = 0.35;
    ctx.fillRect(0, BAR_H, W, H - BAR_H * 2);
    ctx.restore();
  }

  drawVignette(ctx, 0.35);
  drawGrain(ctx, t, 0.05);

  // top disclaimer bar -- persistent for the whole scene, high-contrast, large
  ctx.save();
  ctx.fillStyle = COLORS.rustAccent;
  ctx.fillRect(0, 0, W, BAR_H);
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillStyle = COLORS.historicalIvory;
  ctx.font = '700 32px ' + FONTS.title;
  ctx.fillText(DISCLAIMER, W / 2, BAR_H / 2);
  ctx.restore();

  // bottom disclaimer bar -- repeated, so it is visible regardless of what's framed in a cutdown
  ctx.save();
  ctx.fillStyle = COLORS.rustAccent;
  ctx.fillRect(0, H - BAR_H, W, BAR_H);
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillStyle = COLORS.historicalIvory;
  ctx.font = '700 28px ' + FONTS.title;
  ctx.fillText(DISCLAIMER, W / 2, H - BAR_H / 2);
  ctx.restore();

  // title + reconstruction label + description, in the middle band, over the (tinted) illustration
  const midY = BAR_H + (H - BAR_H * 2) * 0.5;
  ctx.save();
  ctx.textAlign = 'center';
  if (TITLE) {
    ctx.fillStyle = COLORS.historicalIvory;
    fitFontSize(ctx, TITLE, W - 200, 52, FONTS.title, '600');
    ctx.fillText(TITLE, W / 2, midY - 60);
  }
  if (RECON_LABEL) {
    ctx.fillStyle = COLORS.warmCopper;
    ctx.font = '500 26px ' + FONTS.mono;
    ctx.fillText(RECON_LABEL.toUpperCase(), W / 2, midY);
  }
  if (DESCRIPTION) {
    const lines = wrapText(DESCRIPTION, W * 0.6, '400 24px ' + FONTS.body);
    ctx.fillStyle = COLORS.historicalIvory;
    ctx.font = '400 24px ' + FONTS.body;
    lines.forEach((line, i) => {
      ctx.fillText(line, W / 2, midY + 50 + i * 32);
    });
  }
  ctx.restore();
};

window.TEXTS = function TEXTS(t) {
  return [
    { id: 'disclaimer-top', text: DISCLAIMER, x0: 0, y0: 0, x1: W, y1: BAR_H },
    { id: 'disclaimer-bottom', text: DISCLAIMER, x0: 0, y0: H - BAR_H, x1: W, y1: H },
    { id: 'title', text: TITLE, x0: W * 0.2, y0: H * 0.35, x1: W * 0.8, y1: H * 0.45 },
  ];
};

window.READY = true;
`;

  return pageTemplate({ title: 'historical-reconstruction', bodyScript });
}
