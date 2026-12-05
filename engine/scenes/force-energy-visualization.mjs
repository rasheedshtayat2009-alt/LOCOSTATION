// engine/scenes/force-energy-visualization.mjs
// An animated horizontal bar comparison (e.g. tractive-effort comparison between locomotives):
// bars grow in from zero, value labels set in IBM Plex Mono (the project's "measured data"
// convention). Honesty discipline: unless a bar is explicitly marked sourced (params.barData[i]
// .sourced === true), the scene always shows an "ILLUSTRATIVE COMPARISON — VALUES NOT INDEPENDENTLY
// VERIFIED" disclaimer, so a generated comparison is never mistaken for a sourced, citable figure.
//
// params:
//   duration  seconds (required)
//   title     headline, e.g. "TRACTIVE EFFORT COMPARED"
//   label     smaller sub-label under the title, e.g. "STARTING TRACTIVE EFFORT, SELECTED CLASSES"
//   barData   [{label, value, maxValue, unit, sourced?}] (required, >=1) — maxValue is the shared
//             scale ceiling for the bar group (if omitted, derived from the largest value present)
import { pageTemplate, RUNTIME_HELPERS_SRC } from './_shared.mjs';

export function buildPage(params = {}) {
  const { duration = 8, title = 'FORCE COMPARISON', label = '', barData = [] } = params;
  if (!barData.length) throw new Error('force-energy-visualization: params.barData must have at least one entry');
  const impliedMax = Math.max(...barData.map(b => b.maxValue || b.value || 1));
  const allSourced = barData.every(b => b.sourced === true);

  const bodyScript = `
${RUNTIME_HELPERS_SRC}
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');
window.DUR = ${JSON.stringify(duration)};
const TITLE = ${JSON.stringify(title)};
const SUBLABEL = ${JSON.stringify(label)};
const BARS = ${JSON.stringify(barData)};
const SCALE_MAX = ${JSON.stringify(impliedMax)};
const ALL_SOURCED = ${JSON.stringify(allSourced)};

const MARGIN_L = 420, MARGIN_R = 160;
const TRACK_L = MARGIN_L, TRACK_R = W - MARGIN_R;
const ROW_H = 92, ROWS_TOP = 280;

const GROW_T0 = 0.4, GROW_GAP = 0.25, GROW_D = 0.9;

window.render = function render(t) {
  ctx.fillStyle = COLORS.historicalIvory;
  ctx.fillRect(0, 0, W, H);

  ctx.textAlign = 'center';
  ctx.fillStyle = COLORS.steelBlack;
  ctx.font = '600 44px ' + FONTS.title;
  ctx.fillText(TITLE, W / 2, 110);
  if (SUBLABEL) {
    ctx.fillStyle = COLORS.industrialGray;
    ctx.font = '500 24px ' + FONTS.body;
    ctx.fillText(SUBLABEL, W / 2, 150);
  }
  ctx.fillStyle = ALL_SOURCED ? COLORS.industrialGray : COLORS.rustAccent;
  ctx.font = '500 20px ' + FONTS.mono;
  ctx.fillText(
    ALL_SOURCED ? 'VALUES AS SOURCED — SEE PROJECT CREDITS' : 'ILLUSTRATIVE COMPARISON — VALUES NOT INDEPENDENTLY VERIFIED',
    W / 2, 182
  );

  BARS.forEach((bar, i) => {
    const y = ROWS_TOP + i * ROW_H;
    const t0 = GROW_T0 + i * GROW_GAP;
    const p = easeOut(seg(t, t0, t0 + GROW_D));

    // row label, right-aligned, Inter
    ctx.textAlign = 'right';
    ctx.fillStyle = COLORS.steelBlack;
    ctx.font = '500 26px ' + FONTS.body;
    ctx.fillText(bar.label, MARGIN_L - 30, y + 34);

    // track (full-scale, faint)
    ctx.save();
    ctx.fillStyle = COLORS.industrialGray;
    ctx.globalAlpha = 0.15;
    ctx.fillRect(TRACK_L, y, TRACK_R - TRACK_L, 44);
    ctx.restore();

    if (p <= 0) return;
    const frac = clamp((bar.value || 0) / Math.max(1e-6, bar.maxValue || SCALE_MAX), 0, 1);
    const barW = (TRACK_R - TRACK_L) * frac * p;

    ctx.save();
    ctx.fillStyle = bar.sourced ? COLORS.warmCopper : COLORS.rustAccent;
    ctx.globalAlpha = 0.92;
    ctx.fillRect(TRACK_L, y, barW, 44);
    ctx.restore();

    // value label, IBM Plex Mono, following the bar's growing tip
    ctx.save();
    ctx.globalAlpha = p;
    ctx.fillStyle = COLORS.steelBlack;
    ctx.font = '500 26px ' + FONTS.mono;
    ctx.textAlign = 'left';
    const valText = Math.round((bar.value || 0) * p).toLocaleString() + (bar.unit ? ' ' + bar.unit : '');
    ctx.fillText(valText, TRACK_L + barW + 18, y + 32);
    ctx.restore();
  });

  drawGrain(ctx, t, 0.03);
};

window.TEXTS = function TEXTS(t) {
  const out = [{ id: 'title', text: TITLE, x0: 0, y0: 80, x1: W, y1: 200 }];
  BARS.forEach((bar, i) => {
    const y = ROWS_TOP + i * ROW_H;
    const t0 = GROW_T0 + i * GROW_GAP;
    if (t >= t0 + GROW_D) out.push({ id: 'bar' + i, text: bar.label + ': ' + bar.value + (bar.unit ? ' ' + bar.unit : ''), x0: MARGIN_L - 400, y0: y, x1: W - MARGIN_R, y1: y + 44 });
  });
  return out;
};

window.READY = true;
`;

  return pageTemplate({ title: 'force-energy-visualization', bodyScript });
}
