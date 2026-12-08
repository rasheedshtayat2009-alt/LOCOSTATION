// engine/scenes/locomotive-comparison.mjs
// A split-screen (left/right, divided by a thin copper vertical rule) comparison of two
// locomotives. Each side shows a photo (coverFit) if given, otherwise a plain labeled panel, plus
// a short spec list that animates in with its own staggered timing -- the same stagger pattern as
// locomotive-spec-card.mjs, run independently on each side.
//
// params:
//   duration   seconds (required)
//   title      headline over both panels
//   locoA      { imagePath?, label?, name, specs: [{ label, value }] } (required)
//   locoB      { imagePath?, label?, name, specs: [{ label, value }] } (required)
import { pathToFileURL } from 'url';
import { pageTemplate, RUNTIME_HELPERS_SRC } from './_shared.mjs';

export function buildPage(params = {}) {
  const { duration = 10, title = '', locoA = {}, locoB = {} } = params;
  if (!locoA || !locoB) throw new Error('locomotive-comparison: params.locoA and params.locoB are required');
  const urlA = locoA.imagePath ? pathToFileURL(locoA.imagePath).href : null;
  const urlB = locoB.imagePath ? pathToFileURL(locoB.imagePath).href : null;

  const bodyScript = `
${RUNTIME_HELPERS_SRC}
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');
window.DUR = ${JSON.stringify(duration)};
const TITLE = ${JSON.stringify(title)};
const LOCO_A = ${JSON.stringify({ name: locoA.name || '', label: locoA.label || '', specs: locoA.specs || [] })};
const LOCO_B = ${JSON.stringify({ name: locoB.name || '', label: locoB.label || '', specs: locoB.specs || [] })};

const imgA = ${urlA ? `await loadImage(${JSON.stringify(urlA)})` : 'null'};
const imgB = ${urlB ? `await loadImage(${JSON.stringify(urlB)})` : 'null'};

const HEADER_H = 170;
const MID_X = W / 2;
const PANEL_TOP = HEADER_H, PANEL_BOTTOM = H;
const IMG_H = Math.round((PANEL_BOTTOM - PANEL_TOP) * 0.42);

const SPEC_T0 = 0.6, SPEC_GAP = 0.26, SPEC_D = 0.4, SPEC_ROW_H = 54;

function drawSide(side, loco, img) {
  const isLeft = side === 'left';
  const x0 = isLeft ? 0 : MID_X;
  const panelW = MID_X;
  const cx = x0 + panelW / 2;

  // image or plain labeled panel
  ctx.save();
  if (img) {
    // coverFit does not clip to its own (x,y,w,h) box -- it only guarantees the box is *covered*,
    // so the scaled image can overflow past the box in whichever dimension isn't the controlling
    // one. Unlike a full-bleed (0,0,W,H) call, this is a sub-region with other content (name/specs)
    // below it, so we must clip explicitly or the image bleeds over that text.
    ctx.beginPath();
    ctx.rect(x0 + 40, PANEL_TOP, panelW - 80, IMG_H);
    ctx.clip();
    coverFit(ctx, img, img.naturalWidth, img.naturalHeight, x0, PANEL_TOP, panelW, IMG_H, 0.5, 0.45, 1.0);
  } else {
    ctx.fillStyle = COLORS.industrialGray;
    ctx.fillRect(x0 + 40, PANEL_TOP, panelW - 80, IMG_H);
    ctx.textAlign = 'center';
    ctx.fillStyle = COLORS.historicalIvory;
    ctx.font = '600 30px ' + FONTS.title;
    ctx.fillText((loco.label || loco.name || '').toUpperCase(), cx, PANEL_TOP + IMG_H / 2);
  }
  ctx.strokeStyle = COLORS.warmCopper;
  ctx.lineWidth = 3;
  ctx.strokeRect(x0 + 40, PANEL_TOP, panelW - 80, IMG_H);
  ctx.restore();

  // name
  ctx.save();
  ctx.textAlign = 'center';
  ctx.fillStyle = COLORS.steelBlack;
  ctx.font = '600 38px ' + FONTS.title;
  ctx.fillText(loco.name || '', cx, PANEL_TOP + IMG_H + 56);
  ctx.fillStyle = COLORS.warmCopper;
  ctx.fillRect(cx - 50, PANEL_TOP + IMG_H + 74, 100, 4);
  ctx.restore();

  // specs, staggered, independent per side
  const specsTop = PANEL_TOP + IMG_H + 110;
  (loco.specs || []).forEach((row, i) => {
    const t0 = SPEC_T0 + i * SPEC_GAP;
    const p = easeOut(seg(window.__t, t0, t0 + SPEC_D));
    if (p <= 0) return;
    const y = specsTop + i * SPEC_ROW_H;
    const dx = (1 - p) * (isLeft ? -34 : 34);
    ctx.save();
    ctx.globalAlpha = p;
    ctx.fillStyle = COLORS.warmCopper;
    ctx.fillRect(x0 + 60 + dx, y, 4, 30);
    ctx.textAlign = 'left';
    ctx.font = '500 20px ' + FONTS.mono;
    ctx.fillStyle = COLORS.industrialGray;
    ctx.fillText(String(row.label || '').toUpperCase(), x0 + 80 + dx, y + 13);
    ctx.font = '500 26px ' + FONTS.mono;
    ctx.fillStyle = COLORS.steelBlack;
    ctx.fillText(String(row.value ?? ''), x0 + 80 + dx, y + 26 + 16);
    ctx.restore();
  });
}

window.render = function render(t) {
  window.__t = t;
  ctx.fillStyle = COLORS.historicalIvory;
  ctx.fillRect(0, 0, W, H);

  ctx.textAlign = 'center';
  ctx.fillStyle = COLORS.steelBlack;
  ctx.font = '600 44px ' + FONTS.title;
  ctx.fillText(TITLE, W / 2, 90);

  drawSide('left', LOCO_A, imgA);
  drawSide('right', LOCO_B, imgB);

  // central dividing rule
  ctx.save();
  ctx.strokeStyle = COLORS.warmCopper;
  ctx.lineWidth = 3;
  ctx.beginPath(); ctx.moveTo(MID_X, HEADER_H - 30); ctx.lineTo(MID_X, H - 20); ctx.stroke();
  ctx.restore();

  drawGrain(ctx, t, 0.03);
};

window.TEXTS = function TEXTS(t) {
  const out = [{ id: 'title', text: TITLE, x0: 0, y0: 40, x1: W, y1: 130 }];
  if (LOCO_A.name) out.push({ id: 'nameA', text: LOCO_A.name, x0: 0, y0: PANEL_TOP + IMG_H + 20, x1: MID_X, y1: PANEL_TOP + IMG_H + 90 });
  if (LOCO_B.name) out.push({ id: 'nameB', text: LOCO_B.name, x0: MID_X, y0: PANEL_TOP + IMG_H + 20, x1: W, y1: PANEL_TOP + IMG_H + 90 });
  return out;
};

window.READY = true;
`;

  return pageTemplate({ title: 'locomotive-comparison', bodyScript });
}
