// engine/scenes/cinematic-closing-sequence.mjs
// An end-card sequence, reusing chapter-transition.mjs's title-card visual language (Steel-Black
// ground, Barlow Condensed title fading/sliding to a settle, thin copper rule) for consistency,
// then a short sequential-reveal credits list fades in below it, one line at a time.
//
// params:
//   title         film/episode title text (required)
//   subtitle      optional smaller line under the title
//   creditsLines  [string] credit lines, e.g. ["Written and produced by ...", "Archival sources: ..."]
//   duration      seconds (required)
import { pageTemplate, RUNTIME_HELPERS_SRC } from './_shared.mjs';

export function buildPage(params = {}) {
  const { title = '', subtitle = '', creditsLines = [], duration = 10 } = params;

  const bodyScript = `
${RUNTIME_HELPERS_SRC}
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');
const TITLE = ${JSON.stringify(title)};
const SUBTITLE = ${JSON.stringify(subtitle)};
const CREDITS = ${JSON.stringify(creditsLines)};
window.DUR = ${JSON.stringify(duration)};

// title settles first (same timing language as chapter-transition.mjs)
const IN_T0 = 0.15, IN_D = 0.6;
// then credits reveal one line at a time, starting shortly after the title settles
const CREDITS_T0 = IN_T0 + IN_D + 0.5;
const CREDITS_GAP = 0.4, CREDITS_D = 0.5;
const CREDITS_TOP = SUBTITLE ? H / 2 + 160 : H / 2 + 120;
const CREDITS_LH = 46;

window.render = function render(t) {
  ctx.fillStyle = COLORS.steelBlack;
  ctx.fillRect(0, 0, W, H);

  const p = easeOut(seg(t, IN_T0, IN_T0 + IN_D));
  const dy = (1 - p) * 34;

  // title + optional subtitle, shifted up a bit from screen centre to leave room for credits
  const titleY = CREDITS.length ? H / 2 - 70 : H / 2 + 30;

  ctx.save();
  ctx.globalAlpha = p;
  ctx.fillStyle = COLORS.historicalIvory;
  fitFontSize(ctx, TITLE, W - 240, 100, FONTS.title);
  ctx.textAlign = 'center';
  ctx.fillText(TITLE, W / 2, titleY + dy);
  ctx.restore();

  if (SUBTITLE) {
    ctx.save();
    ctx.globalAlpha = p;
    ctx.fillStyle = COLORS.warmCopper;
    ctx.font = '500 30px ' + FONTS.mono;
    ctx.textAlign = 'center';
    ctx.fillText(SUBTITLE.toUpperCase(), W / 2, titleY + 48 + dy);
    ctx.restore();
  }

  // thin copper rule settling under the title, slightly after the title itself
  const rp = easeOut(seg(t, IN_T0 + 0.18, IN_T0 + IN_D + 0.18));
  const ruleW = 260 * rp;
  const ruleY = titleY + (SUBTITLE ? 90 : 60);
  ctx.save();
  ctx.globalAlpha = rp;
  ctx.fillStyle = COLORS.warmCopper;
  ctx.fillRect(W / 2 - ruleW / 2, ruleY, ruleW, 4);
  ctx.restore();

  // credits: sequential reveal, one line at a time, fade only (calm, no slide -- these are
  // reading material, not a title moment)
  CREDITS.forEach((line, i) => {
    const t0 = CREDITS_T0 + i * CREDITS_GAP;
    const cp = easeOut(seg(t, t0, t0 + CREDITS_D));
    if (cp <= 0) return;
    ctx.save();
    ctx.globalAlpha = cp;
    ctx.fillStyle = COLORS.historicalIvory;
    ctx.font = '400 26px ' + FONTS.body;
    ctx.textAlign = 'center';
    ctx.fillText(line, W / 2, CREDITS_TOP + i * CREDITS_LH);
    ctx.restore();
  });

  drawGrain(ctx, t, 0.03);
};

window.TEXTS = function TEXTS(t) {
  const out = [];
  if (t >= IN_T0 + IN_D) {
    const titleY = CREDITS.length ? H / 2 - 70 : H / 2 + 30;
    out.push({ id: 'title', text: TITLE, x0: 0, y0: titleY - 90, x1: W, y1: titleY + 10 });
    if (SUBTITLE) out.push({ id: 'subtitle', text: SUBTITLE, x0: 0, y0: titleY + 20, x1: W, y1: titleY + 70 });
  }
  CREDITS.forEach((line, i) => {
    const t0 = CREDITS_T0 + i * CREDITS_GAP;
    if (t >= t0 + CREDITS_D) out.push({ id: 'credit' + i, text: line, x0: 0, y0: CREDITS_TOP + i * CREDITS_LH - 30, x1: W, y1: CREDITS_TOP + i * CREDITS_LH + 16 });
  });
  return out;
};

window.READY = true;
`;

  return pageTemplate({ title: 'cinematic-closing-sequence', bodyScript });
}
