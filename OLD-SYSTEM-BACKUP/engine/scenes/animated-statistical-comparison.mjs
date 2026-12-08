// engine/scenes/animated-statistical-comparison.mjs
// An animated grouped (paired) bar chart: two series compared across several categories, bars
// growing in from the baseline, IBM Plex Mono value labels, small legend. Stays within the
// project's fixed token palette (warmCopper / rustAccent accents, industrialGray neutral) --
// no invented chart colors. If the caller doesn't mark the figures as independently sourced,
// this always captions them "illustrative figures" so it never implies false precision (same
// honesty discipline as route-map.mjs / engineering-cutaway.mjs).
//
// params:
//   duration      seconds (required)
//   title         headline, e.g. "AVERAGE DAYS IN SHOP PER YEAR"
//   categories    [{ label, valueA, valueB, unit }] (required)
//   seriesALabel  legend label for the "A" series, e.g. "STEAM"
//   seriesBLabel  legend label for the "B" series, e.g. "DIESEL-ELECTRIC"
//   sourced       boolean -- true only if valueA/valueB are independently sourced figures; when
//                 false/omitted the chart is captioned "ILLUSTRATIVE FIGURES" on screen
import { pageTemplate, RUNTIME_HELPERS_SRC } from './_shared.mjs';

export function buildPage(params = {}) {
  const {
    duration = 8, title = '', categories = [],
    seriesALabel = 'SERIES A', seriesBLabel = 'SERIES B', sourced = false,
  } = params;
  if (!Array.isArray(categories) || categories.length === 0) {
    throw new Error('animated-statistical-comparison: params.categories needs at least 1 entry');
  }

  const bodyScript = `
${RUNTIME_HELPERS_SRC}
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');
window.DUR = ${JSON.stringify(duration)};
const TITLE = ${JSON.stringify(title)};
const CATS = ${JSON.stringify(categories)};
const LABEL_A = ${JSON.stringify(seriesALabel)};
const LABEL_B = ${JSON.stringify(seriesBLabel)};
const SOURCED = ${JSON.stringify(!!sourced)};

const PLOT_L = 220, PLOT_R = W - 140, PLOT_T = 260, PLOT_B = H - 190;
const maxVal = Math.max(1, ...CATS.map(c => Math.max(c.valueA || 0, c.valueB || 0))) * 1.15;
const groupW = (PLOT_R - PLOT_L) / CATS.length;
const barW = Math.min(96, groupW * 0.32);
const barGap = 14;

function barX(groupCx, which) {
  return which === 'A' ? groupCx - barGap / 2 - barW : groupCx + barGap / 2;
}

// stagger: both bars of a category grow together, categories staggered left to right
const BAR_T0 = 0.5, BAR_DUR = 0.6, BAR_GAP = Math.max(0.18, (window.DUR * 0.55) / Math.max(1, CATS.length));

window.render = function render(t) {
  ctx.fillStyle = COLORS.historicalIvory;
  ctx.fillRect(0, 0, W, H);

  ctx.textAlign = 'center';
  ctx.fillStyle = COLORS.steelBlack;
  ctx.font = '600 44px ' + FONTS.title;
  ctx.fillText(TITLE, W / 2, 100);
  ctx.fillStyle = COLORS.industrialGray;
  ctx.font = '500 20px ' + FONTS.mono;
  ctx.fillText(SOURCED ? 'FIGURES AS SOURCED — SEE DOCUMENTATION' : 'ILLUSTRATIVE FIGURES, FOR COMPARISON ONLY', W / 2, 136);

  // legend
  const legendY = 180;
  ctx.textAlign = 'left';
  ctx.font = '500 22px ' + FONTS.body;
  ctx.fillStyle = COLORS.warmCopper;
  ctx.fillRect(W / 2 - 210, legendY - 16, 22, 22);
  ctx.fillStyle = COLORS.steelBlack;
  ctx.fillText(LABEL_A, W / 2 - 178, legendY + 1);
  ctx.fillStyle = COLORS.rustAccent;
  ctx.fillRect(W / 2 + 20, legendY - 16, 22, 22);
  ctx.fillStyle = COLORS.steelBlack;
  ctx.fillText(LABEL_B, W / 2 + 52, legendY + 1);

  // baseline
  ctx.strokeStyle = COLORS.industrialGray;
  ctx.lineWidth = 2;
  ctx.beginPath(); ctx.moveTo(PLOT_L - 30, PLOT_B); ctx.lineTo(PLOT_R + 30, PLOT_B); ctx.stroke();

  CATS.forEach((c, i) => {
    const groupCx = PLOT_L + groupW * (i + 0.5);
    const t0 = BAR_T0 + i * BAR_GAP;
    const p = easeOut(seg(t, t0, t0 + BAR_DUR));

    const hA = (c.valueA || 0) / maxVal * (PLOT_B - PLOT_T);
    const hB = (c.valueB || 0) / maxVal * (PLOT_B - PLOT_T);
    const curA = hA * p, curB = hB * p;

    ctx.fillStyle = COLORS.warmCopper;
    ctx.fillRect(barX(groupCx, 'A'), PLOT_B - curA, barW, curA);
    ctx.fillStyle = COLORS.rustAccent;
    ctx.fillRect(barX(groupCx, 'B'), PLOT_B - curB, barW, curB);

    if (p > 0.55) {
      const labelP = easeOut(seg(t, t0 + BAR_DUR * 0.55, t0 + BAR_DUR * 0.55 + 0.25));
      ctx.save();
      ctx.globalAlpha = labelP;
      ctx.textAlign = 'center';
      ctx.font = '500 24px ' + FONTS.mono;
      ctx.fillStyle = COLORS.steelBlack;
      const unit = c.unit ? (' ' + c.unit) : '';
      ctx.fillText(String(c.valueA ?? ''), barX(groupCx, 'A') + barW / 2, PLOT_B - curA - 16);
      ctx.fillText(String(c.valueB ?? ''), barX(groupCx, 'B') + barW / 2, PLOT_B - curB - 16);
      ctx.restore();
    }

    // category label + unit, under the baseline
    ctx.textAlign = 'center';
    ctx.fillStyle = COLORS.steelBlack;
    ctx.font = '600 24px ' + FONTS.body;
    ctx.fillText(c.label || '', groupCx, PLOT_B + 42);
    if (c.unit) {
      ctx.font = '500 18px ' + FONTS.mono;
      ctx.fillStyle = COLORS.industrialGray;
      ctx.fillText(c.unit, groupCx, PLOT_B + 68);
    }
  });

  drawGrain(ctx, t, 0.03);
};

window.TEXTS = function TEXTS(t) {
  const out = [{ id: 'title', text: TITLE, x0: 0, y0: 70, x1: W, y1: 150 }];
  CATS.forEach((c, i) => {
    const groupCx = PLOT_L + groupW * (i + 0.5);
    out.push({ id: 'cat' + i, text: c.label + ': ' + LABEL_A + ' ' + c.valueA + ', ' + LABEL_B + ' ' + c.valueB, x0: groupCx - groupW / 2, y0: PLOT_B + 20, x1: groupCx + groupW / 2, y1: PLOT_B + 80 });
  });
  return out;
};

window.READY = true;
`;

  return pageTemplate({ title: 'animated-statistical-comparison', bodyScript });
}
