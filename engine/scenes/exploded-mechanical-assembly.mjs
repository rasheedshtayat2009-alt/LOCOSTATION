// engine/scenes/exploded-mechanical-assembly.mjs
// Parts animate from an assembled (rest) position outward to an "exploded" spread position, with
// dashed connecting guide-lines trailing behind each part, then labels fade in once the parts have
// settled. Same honest-schematic disclaimer discipline as the other mechanical/engineering scenes.
//
// params:
//   duration  seconds (required)
//   title     headline, e.g. "AIR BRAKE VALVE — EXPLODED VIEW"
//   parts     [{label, shape:'rect'|'circle'|'cylinder', restX, restY, explodedX, explodedY, w, h}]
//             (required, >=1) — rest*/exploded* are normalized 0-1 canvas coords; w/h normalized
//             to canvas width (0-1) for rect/cylinder, w used as diameter fraction for circle
import { pageTemplate, RUNTIME_HELPERS_SRC } from './_shared.mjs';

export function buildPage(params = {}) {
  const { duration = 10, title = 'EXPLODED VIEW', parts = [] } = params;
  if (!parts.length) throw new Error('exploded-mechanical-assembly: params.parts must have at least one entry');

  const bodyScript = `
${RUNTIME_HELPERS_SRC}
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');
window.DUR = ${JSON.stringify(duration)};
const TITLE = ${JSON.stringify(title)};
const PARTS_N = ${JSON.stringify(parts)};

const PARTS = PARTS_N.map(p => ({
  ...p,
  rx: p.restX * W, ry: p.restY * H,
  ex: p.explodedX * W, ey: p.explodedY * H,
  w: (p.w || 0.08) * W, h: (p.h || 0.08) * H,
}));

const EXPLODE_T0 = 0.5, EXPLODE_D = Math.max(2.0, window.DUR * 0.35);
const LABEL_T0 = EXPLODE_T0 + EXPLODE_D + 0.3, LABEL_GAP = 0.25, LABEL_D = 0.45;

function drawPart(p, x, y, alpha) {
  ctx.save();
  ctx.globalAlpha = alpha;
  ctx.strokeStyle = COLORS.steelBlack;
  ctx.fillStyle = COLORS.industrialGray;
  ctx.lineWidth = 3;
  if (p.shape === 'circle') {
    const r = p.w / 2;
    ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fill(); ctx.stroke();
  } else if (p.shape === 'cylinder') {
    // a simple cylinder impression: a rect body + two ellipse caps
    ctx.beginPath();
    ctx.ellipse(x, y - p.h / 2, p.w / 2, p.w / 8, 0, 0, Math.PI * 2);
    ctx.fill(); ctx.stroke();
    ctx.fillRect(x - p.w / 2, y - p.h / 2, p.w, p.h);
    ctx.strokeRect(x - p.w / 2, y - p.h / 2, p.w, p.h);
    ctx.beginPath();
    ctx.ellipse(x, y + p.h / 2, p.w / 2, p.w / 8, 0, 0, Math.PI * 2);
    ctx.fill(); ctx.stroke();
  } else {
    ctx.fillRect(x - p.w / 2, y - p.h / 2, p.w, p.h);
    ctx.strokeRect(x - p.w / 2, y - p.h / 2, p.w, p.h);
  }
  ctx.restore();
}

window.render = function render(t) {
  ctx.fillStyle = COLORS.historicalIvory;
  ctx.fillRect(0, 0, W, H);

  ctx.textAlign = 'center';
  ctx.fillStyle = COLORS.steelBlack;
  ctx.font = '600 44px ' + FONTS.title;
  ctx.fillText(TITLE, W / 2, 110);
  ctx.fillStyle = COLORS.industrialGray;
  ctx.font = '500 22px ' + FONTS.mono;
  ctx.fillText('SCHEMATIC — ILLUSTRATIVE EXPLODED VIEW, NOT A MEASURED ENGINEERING DRAWING', W / 2, 150);

  const explodeP = easeOut(seg(t, EXPLODE_T0, EXPLODE_T0 + EXPLODE_D));

  // dashed connecting guide-lines, trailing from rest to current position
  PARTS.forEach(p => {
    const x = lerp(p.rx, p.ex, explodeP), y = lerp(p.ry, p.ey, explodeP);
    if (explodeP > 0.01) {
      ctx.save();
      ctx.strokeStyle = COLORS.warmCopper;
      ctx.globalAlpha = 0.6;
      ctx.lineWidth = 2;
      ctx.setLineDash([10, 8]);
      ctx.beginPath(); ctx.moveTo(p.rx, p.ry); ctx.lineTo(x, y); ctx.stroke();
      ctx.restore();
    }
  });

  // parts themselves
  PARTS.forEach(p => {
    const x = lerp(p.rx, p.ex, explodeP), y = lerp(p.ry, p.ey, explodeP);
    drawPart(p, x, y, 1);
  });

  // labels, one at a time, after the explosion has settled
  PARTS.forEach((p, i) => {
    const t0 = LABEL_T0 + i * LABEL_GAP;
    const lp = easeOut(seg(t, t0, t0 + LABEL_D));
    if (lp <= 0) return;
    const x = p.ex, y = p.ey;
    const labelY = y - p.h / 2 - 24;
    ctx.save();
    ctx.globalAlpha = lp;
    ctx.fillStyle = COLORS.steelBlack;
    ctx.font = '500 22px ' + FONTS.body;
    ctx.textAlign = 'center';
    ctx.fillText(p.label, x, labelY - (1 - lp) * 10);
    ctx.restore();
  });

  drawGrain(ctx, t, 0.03);
};

window.TEXTS = function TEXTS(t) {
  const out = [{ id: 'title', text: TITLE, x0: 0, y0: 80, x1: W, y1: 160 }];
  PARTS.forEach((p, i) => {
    const t0 = LABEL_T0 + i * LABEL_GAP;
    if (t >= t0 + LABEL_D) {
      const labelY = p.ey - p.h / 2 - 24;
      out.push({ id: 'part' + i, text: p.label, x0: p.ex - 160, y0: labelY - 30, x1: p.ex + 160, y1: labelY + 10 });
    }
  });
  return out;
};

window.READY = true;
`;

  return pageTemplate({ title: 'exploded-mechanical-assembly', bodyScript });
}
