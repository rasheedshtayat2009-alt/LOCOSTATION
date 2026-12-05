// engine/scenes/chapter-transition.mjs
// Short (2-4s) full-bleed Steel-Black card: a Barlow Condensed chapter title fades/slides in
// and settles, then holds. Simple, calm, reusable between any two scenes.
//
// params:
//   title     chapter title text (required)
//   kicker    optional small line above the title, e.g. "CHAPTER THREE" (IBM Plex Mono)
//   duration  seconds, 2-4 recommended (default 3)
import { pageTemplate, RUNTIME_HELPERS_SRC } from './_shared.mjs';

export function buildPage(params = {}) {
  const { title = '', kicker = '', duration = 3 } = params;

  const bodyScript = `
${RUNTIME_HELPERS_SRC}
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');
const TITLE = ${JSON.stringify(title)};
const KICKER = ${JSON.stringify(kicker)};
window.DUR = ${JSON.stringify(duration)};

const IN_T0 = 0.15, IN_D = 0.6;

window.render = function render(t) {
  ctx.fillStyle = COLORS.steelBlack;
  ctx.fillRect(0, 0, W, H);

  const p = easeOut(seg(t, IN_T0, IN_T0 + IN_D));
  const dy = (1 - p) * 34;

  if (KICKER) {
    ctx.save();
    ctx.globalAlpha = p;
    ctx.fillStyle = COLORS.warmCopper;
    ctx.font = '500 28px ' + FONTS.mono;
    ctx.textAlign = 'center';
    ctx.fillText(KICKER.toUpperCase(), W / 2, H / 2 - 70 + dy);
    ctx.restore();
  }

  ctx.save();
  ctx.globalAlpha = p;
  ctx.fillStyle = COLORS.historicalIvory;
  ctx.textAlign = 'center';
  fitFontSize(ctx, TITLE, W - 240, 110, FONTS.title);
  ctx.fillText(TITLE, W / 2, H / 2 + 30 + dy);
  ctx.restore();

  // a thin copper rule settling under the title, slightly after the title itself
  const rp = easeOut(seg(t, IN_T0 + 0.18, IN_T0 + IN_D + 0.18));
  const ruleW = 260 * rp;
  ctx.save();
  ctx.globalAlpha = rp;
  ctx.fillStyle = COLORS.warmCopper;
  ctx.fillRect(W / 2 - ruleW / 2, H / 2 + 60, ruleW, 4);
  ctx.restore();

  drawGrain(ctx, t, 0.03);
};

window.TEXTS = function TEXTS(t) {
  const out = [];
  if (t >= IN_T0 + IN_D) {
    if (KICKER) out.push({ id: 'kicker', text: KICKER, x0: 0, y0: H / 2 - 100, x1: W, y1: H / 2 - 50 });
    out.push({ id: 'title', text: TITLE, x0: 0, y0: H / 2 - 40, x1: W, y1: H / 2 + 60 });
  }
  return out;
};

window.READY = true;
`;

  return pageTemplate({ title: 'chapter-transition', bodyScript });
}
