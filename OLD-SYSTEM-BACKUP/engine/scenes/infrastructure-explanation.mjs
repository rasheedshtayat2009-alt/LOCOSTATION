// engine/scenes/infrastructure-explanation.mjs
// Explains a piece of railway infrastructure (water tower, turntable, signal, yard layout, ...)
// either over a real archival photo (callouts pointing at real features, via coverFit) or, if
// diagramMode is set, over a simple generated schematic -- in which case it carries the same
// honest "SCHEMATIC — FOR ILLUSTRATION" disclaimer as engineering-cutaway.mjs/route-map.mjs,
// because a generated diagram is never presented as a measured drawing of one specific structure.
// Callouts animate in sequentially, each with a leader line from its point to its label.
//
// params:
//   duration       seconds (required)
//   title          headline, e.g. "ANATOMY OF A WATER TOWER"
//   imagePath      absolute local file path to a real photo (required unless diagramMode)
//   diagramMode    true to draw a simple generated schematic instead of a photo
//   calloutPoints  [{ x, y, label, description }] normalized 0-1 position of the feature (required)
import { pathToFileURL } from 'url';
import { pageTemplate, RUNTIME_HELPERS_SRC } from './_shared.mjs';

export function buildPage(params = {}) {
  const { duration = 10, title = '', imagePath = null, diagramMode = false, calloutPoints = [] } = params;
  if (!diagramMode && !imagePath) {
    throw new Error('infrastructure-explanation: params.imagePath is required unless diagramMode is true');
  }
  if (!Array.isArray(calloutPoints) || calloutPoints.length === 0) {
    throw new Error('infrastructure-explanation: params.calloutPoints needs at least 1 entry');
  }
  const imageUrl = imagePath ? pathToFileURL(imagePath).href : null;

  const bodyScript = `
${RUNTIME_HELPERS_SRC}
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');
window.DUR = ${JSON.stringify(duration)};
const TITLE = ${JSON.stringify(title)};
const DIAGRAM_MODE = ${JSON.stringify(!!diagramMode)};
const CALLOUTS = ${JSON.stringify(calloutPoints)};

const img = ${imageUrl ? `await loadImage(${JSON.stringify(imageUrl)})` : 'null'};

// A plain generated schematic stand-in when there is no photo: a simple structural silhouette
// (a tank on a frame) -- deliberately crude/abstract so nobody could mistake it for a measured
// drawing of one real structure. Only used when diagramMode is set.
function drawSchematic() {
  ctx.save();
  ctx.strokeStyle = COLORS.steelBlack;
  ctx.lineWidth = 6;
  const baseY = H * 0.86, topY = H * 0.28, cx = W / 2, legSpan = 260, tankW = 420, tankH = 220;
  // support legs
  [-1, 1].forEach(side => {
    ctx.beginPath();
    ctx.moveTo(cx + side * legSpan / 2, baseY);
    ctx.lineTo(cx + side * legSpan / 4, topY + tankH);
    ctx.stroke();
  });
  ctx.beginPath();
  ctx.moveTo(cx - legSpan / 4, topY + tankH + 40); ctx.lineTo(cx + legSpan / 4, topY + tankH + 40); ctx.stroke();
  // tank body
  ctx.strokeRect(cx - tankW / 2, topY, tankW, tankH);
  ctx.beginPath(); ctx.moveTo(cx - tankW / 2, topY + 30); ctx.lineTo(cx + tankW / 2, topY + 30); ctx.stroke();
  ctx.restore();
}

// timing: callouts appear one at a time, each getting a settled hold before the next starts
const CALLOUT_T0 = 0.8, CALLOUT_GAP = Math.max(0.8, (window.DUR - 1.2) / Math.max(1, CALLOUTS.length));

window.render = function render(t) {
  ctx.fillStyle = COLORS.steelBlack;
  ctx.fillRect(0, 0, W, H);

  if (DIAGRAM_MODE) {
    ctx.fillStyle = COLORS.historicalIvory;
    ctx.fillRect(0, 0, W, H);
    drawSchematic();
  } else {
    const zoom = lerp(1.0, 1.04, clamp(t / Math.max(window.DUR, 1e-6), 0, 1));
    coverFit(ctx, img, img.naturalWidth, img.naturalHeight, 0, 0, W, H, 0.5, 0.45, zoom);
    drawVignette(ctx, 0.4);
  }

  // header
  ctx.save();
  ctx.fillStyle = 'rgba(16,24,32,0.55)';
  ctx.fillRect(0, 0, W, 110);
  ctx.textAlign = 'center';
  ctx.fillStyle = COLORS.historicalIvory;
  ctx.font = '600 42px ' + FONTS.title;
  ctx.fillText(TITLE, W / 2, 68);
  ctx.restore();

  if (DIAGRAM_MODE) {
    ctx.textAlign = 'center';
    ctx.fillStyle = COLORS.industrialGray;
    ctx.font = '500 19px ' + FONTS.mono;
    ctx.fillText('SCHEMATIC — FOR ILLUSTRATION, NOT A MEASURED DRAWING OF ONE STRUCTURE', W / 2, H - 36);
  }

  // callouts: sequential leader line + pulsing marker + label card
  CALLOUTS.forEach((c, i) => {
    const t0 = CALLOUT_T0 + i * CALLOUT_GAP;
    const p = easeOut(seg(t, t0, t0 + 0.5));
    if (p <= 0) return;
    const px = c.x * W, py = c.y * H;
    const labelSide = c.x > 0.5 ? -1 : 1;
    const lx = px + labelSide * 170, ly = py - 60;

    ctx.save();
    ctx.globalAlpha = p;
    // marker
    ctx.fillStyle = COLORS.warmCopper;
    ctx.beginPath(); ctx.arc(px, py, 9, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = COLORS.historicalIvory; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(px, py, 9, 0, Math.PI * 2); ctx.stroke();
    // leader line
    ctx.strokeStyle = COLORS.warmCopper;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(px, py);
    ctx.lineTo(lerp(px, lx, p), lerp(py, ly, p));
    ctx.stroke();

    if (p > 0.7) {
      const cardP = easeOut(seg(t, t0 + 0.3, t0 + 0.6));
      ctx.globalAlpha = cardP;
      const cardW = 300, padX = 18;
      const cardX = labelSide > 0 ? lx - 10 : lx - cardW + 10;
      ctx.fillStyle = 'rgba(16,24,32,0.78)';
      ctx.fillRect(cardX, ly - 34, cardW, c.description ? 86 : 44);
      ctx.strokeStyle = COLORS.warmCopper; ctx.lineWidth = 2;
      ctx.strokeRect(cardX, ly - 34, cardW, c.description ? 86 : 44);
      ctx.textAlign = 'left';
      ctx.fillStyle = COLORS.historicalIvory;
      ctx.font = '600 22px ' + FONTS.body;
      ctx.fillText(c.label || '', cardX + padX, ly - 8);
      if (c.description) {
        ctx.font = '500 17px ' + FONTS.mono;
        ctx.fillStyle = COLORS.warmCopper;
        wrapFillText(c.description, cardX + padX, ly + 18, cardW - padX * 2, 21);
      }
    }
    ctx.restore();
  });

  drawGrain(ctx, t, 0.04);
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
  const out = [{ id: 'title', text: TITLE, x0: 0, y0: 0, x1: W, y1: 110 }];
  CALLOUTS.forEach((c, i) => {
    out.push({ id: 'callout' + i, text: c.label + (c.description ? ': ' + c.description : ''), x0: c.x * W - 150, y0: c.y * H - 90, x1: c.x * W + 150, y1: c.y * H - 20 });
  });
  return out;
};

window.READY = true;
`;

  return pageTemplate({ title: 'infrastructure-explanation', bodyScript });
}
