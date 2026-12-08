// engine/scenes/locomotive-spec-card.mjs
// Clean full-screen technical specification card (not a photo). Historical-Ivory background,
// IBM Plex Mono specs, Barlow Condensed headline, specs animate in one at a time (fade+slide),
// Warm Copper accent rule lines.
//
// params:
//   headline     locomotive name/class, e.g. "LMS Princess Coronation Class" (required)
//   subheadline  optional smaller line under the headline, e.g. "4-6-2 'Duchess'"
//   specs        [{ label, value }] list, e.g. [{label:'Wheel arrangement', value:'4-6-2'}, ...]
//   duration     seconds (required)
import { pageTemplate, RUNTIME_HELPERS_SRC } from './_shared.mjs';

export function buildPage(params = {}) {
  const { headline = '', subheadline = '', specs = [], duration = 6 } = params;

  const bodyScript = `
${RUNTIME_HELPERS_SRC}
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');
const HEADLINE = ${JSON.stringify(headline)};
const SUBHEADLINE = ${JSON.stringify(subheadline)};
const SPECS = ${JSON.stringify(specs)};
window.DUR = ${JSON.stringify(duration)};

// Timing: headline settles first, then each spec row fades+slides in, spaced out, restrained.
const HEAD_T0 = 0.0, HEAD_D = 0.5;
const ROW_T0 = 0.55, ROW_GAP = 0.32, ROW_D = 0.45;
const ROW_H = 72, ROWS_TOP = 430;
const MARGIN_L = 140, MARGIN_R = 140;

window.render = function render(t) {
  ctx.fillStyle = COLORS.historicalIvory;
  ctx.fillRect(0, 0, W, H);

  // top copper accent rule
  ctx.fillStyle = COLORS.warmCopper;
  ctx.fillRect(MARGIN_L, 170, W - MARGIN_L - MARGIN_R, 6);

  // headline: fade + slight upward slide
  const hp = easeOut(seg(t, HEAD_T0, HEAD_T0 + HEAD_D));
  ctx.save();
  ctx.globalAlpha = hp;
  ctx.fillStyle = COLORS.steelBlack;
  ctx.font = '600 92px ' + FONTS.title;
  ctx.textBaseline = 'alphabetic';
  ctx.fillText(HEADLINE, MARGIN_L, 300 - (1 - hp) * 24);
  if (SUBHEADLINE) {
    ctx.font = '500 34px ' + FONTS.body;
    ctx.fillStyle = COLORS.industrialGray;
    ctx.fillText(SUBHEADLINE, MARGIN_L, 350 - (1 - hp) * 18);
  }
  ctx.restore();

  // bottom copper accent rule
  const specsBottom = ROWS_TOP + SPECS.length * ROW_H + 20;
  ctx.fillStyle = COLORS.warmCopper;
  ctx.fillRect(MARGIN_L, Math.min(specsBottom, H - 110), W - MARGIN_L - MARGIN_R, 4);

  // specs: one at a time, fade + slide in from the left, restrained (no bounce/overshoot)
  SPECS.forEach((row, i) => {
    const t0 = ROW_T0 + i * ROW_GAP;
    const p = easeOut(seg(t, t0, t0 + ROW_D));
    if (p <= 0) return;
    const y = ROWS_TOP + i * ROW_H;
    const dx = (1 - p) * 46;
    ctx.save();
    ctx.globalAlpha = p;
    // thin copper tick to the left of each row
    ctx.fillStyle = COLORS.warmCopper;
    ctx.fillRect(MARGIN_L - dx, y + 8, 4, 34);
    ctx.font = '500 30px ' + FONTS.mono;
    ctx.fillStyle = COLORS.industrialGray;
    ctx.fillText(String(row.label || '').toUpperCase(), MARGIN_L + 26 - dx, y + 34);
    ctx.font = '500 34px ' + FONTS.mono;
    ctx.fillStyle = COLORS.steelBlack;
    ctx.textAlign = 'right';
    ctx.fillText(String(row.value ?? ''), W - MARGIN_R - dx, y + 34);
    ctx.textAlign = 'left';
    ctx.restore();
  });
};

window.TEXTS = function TEXTS(t) {
  const out = [];
  if (HEADLINE) out.push({ id: 'headline', text: HEADLINE, x0: 140, y0: 208, x1: 1400, y1: 300 });
  SPECS.forEach((row, i) => {
    const t0 = ROW_T0 + i * ROW_GAP;
    if (t >= t0 + ROW_D) out.push({ id: 'spec' + i, text: row.label + ': ' + row.value, x0: 140, y0: ROWS_TOP + i * ROW_H, x1: W - 140, y1: ROWS_TOP + i * ROW_H + ROW_H });
  });
  return out;
};

window.READY = true;
`;

  return pageTemplate({ title: 'locomotive-spec-card', bodyScript });
}
