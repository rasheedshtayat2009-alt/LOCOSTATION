// engine/scenes/historical-timeline.mjs
// A horizontal animated timeline bar on a Historical-Ivory ground: the bar draws itself left to
// right, copper tick marks appear at each event's position as the draw-in reaches it, with year
// labels (IBM Plex Mono, technical/data convention) and event labels (Inter) fading up in turn.
//
// params:
//   duration     seconds (required)
//   events       [{ year, label }] (required) — sorted by year if not already
//   rangeStart   earliest year shown on the axis (defaults to min event year)
//   rangeEnd     latest year shown on the axis (defaults to max event year)
import { pageTemplate, RUNTIME_HELPERS_SRC } from './_shared.mjs';

export function buildPage(params = {}) {
  const { duration = 10, events = [], rangeStart, rangeEnd } = params;
  if (!events.length) throw new Error('historical-timeline: params.events must have at least one entry');
  const sorted = [...events].sort((a, b) => a.year - b.year);
  const rStart = rangeStart != null ? rangeStart : sorted[0].year;
  const rEnd = rangeEnd != null ? rangeEnd : sorted[sorted.length - 1].year;

  const bodyScript = `
${RUNTIME_HELPERS_SRC}
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');
window.DUR = ${JSON.stringify(duration)};
const EVENTS = ${JSON.stringify(sorted)};
const RANGE_START = ${JSON.stringify(rStart)};
const RANGE_END = ${JSON.stringify(rEnd)};

const AXIS_L = 160, AXIS_R = W - 160, AXIS_Y = H * 0.56;
const DRAW_T0 = 0.3, DRAW_D = Math.max(2.0, window.DUR * 0.4);

function yearX(year) {
  const span = Math.max(1, RANGE_END - RANGE_START);
  return AXIS_L + clamp((year - RANGE_START) / span, 0, 1) * (AXIS_R - AXIS_L);
}

window.render = function render(t) {
  ctx.fillStyle = COLORS.historicalIvory;
  ctx.fillRect(0, 0, W, H);

  ctx.textAlign = 'center';
  ctx.fillStyle = COLORS.steelBlack;
  ctx.font = '600 44px ' + FONTS.title;
  ctx.fillText('TIMELINE', W / 2, 110);
  ctx.fillStyle = COLORS.industrialGray;
  ctx.font = '500 20px ' + FONTS.mono;
  ctx.fillText(RANGE_START + ' — ' + RANGE_END, W / 2, 150);

  // the bar itself draws in left-to-right
  const drawP = easeOut(seg(t, DRAW_T0, DRAW_T0 + DRAW_D));
  const barEndX = lerp(AXIS_L, AXIS_R, drawP);

  ctx.save();
  ctx.strokeStyle = COLORS.industrialGray;
  ctx.lineWidth = 3;
  ctx.globalAlpha = 0.5;
  ctx.beginPath(); ctx.moveTo(AXIS_L, AXIS_Y); ctx.lineTo(AXIS_R, AXIS_Y); ctx.stroke();
  ctx.restore();

  ctx.save();
  ctx.strokeStyle = COLORS.warmCopper;
  ctx.lineWidth = 5;
  ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(AXIS_L, AXIS_Y); ctx.lineTo(barEndX, AXIS_Y); ctx.stroke();
  ctx.restore();

  // each event: appears once the draw-in line has reached its x position, staggered a touch so
  // closely-spaced events don't all pop at once.
  EVENTS.forEach((ev, i) => {
    const ex = yearX(ev.year);
    const reachFrac = (ex - AXIS_L) / Math.max(1, AXIS_R - AXIS_L);
    const reachT = DRAW_T0 + reachFrac * DRAW_D;
    const p = easeOut(seg(t, reachT, reachT + 0.45));
    if (p <= 0) return;

    ctx.save();
    ctx.globalAlpha = p;

    // copper tick mark, rising up from the bar
    const tickH = lerp(0, 34, p);
    ctx.strokeStyle = COLORS.warmCopper;
    ctx.lineWidth = 4;
    ctx.beginPath(); ctx.moveTo(ex, AXIS_Y); ctx.lineTo(ex, AXIS_Y - tickH); ctx.stroke();
    ctx.fillStyle = COLORS.warmCopper;
    ctx.beginPath(); ctx.arc(ex, AXIS_Y, 7, 0, Math.PI * 2); ctx.fill();

    // year, IBM Plex Mono, above the tick
    ctx.textAlign = 'center';
    ctx.fillStyle = COLORS.steelBlack;
    ctx.font = '500 26px ' + FONTS.mono;
    const dy = (1 - p) * 10;
    ctx.fillText(String(ev.year), ex, AXIS_Y - tickH - 16 - dy);

    // event label, Inter, below the axis, alternating slightly so adjacent labels don't collide
    const below = AXIS_Y + 50 + (i % 2) * 44;
    ctx.font = '500 24px ' + FONTS.body;
    ctx.fillStyle = COLORS.industrialGray;
    ctx.fillText(ev.label, ex, below + dy);

    // connector from axis down to an offset label (only needed for the second row)
    if (i % 2 === 1) {
      ctx.strokeStyle = COLORS.industrialGray;
      ctx.lineWidth = 2;
      ctx.globalAlpha = p * 0.5;
      ctx.beginPath(); ctx.moveTo(ex, AXIS_Y + 8); ctx.lineTo(ex, below - 20); ctx.stroke();
    }
    ctx.restore();
  });

  drawGrain(ctx, t, 0.03);
};

window.TEXTS = function TEXTS(t) {
  const out = [{ id: 'range', text: RANGE_START + '-' + RANGE_END, x0: 0, y0: 80, x1: W, y1: 160 }];
  EVENTS.forEach((ev, i) => {
    const ex = yearX(ev.year);
    const reachFrac = (ex - AXIS_L) / Math.max(1, AXIS_R - AXIS_L);
    const reachT = DRAW_T0 + reachFrac * DRAW_D;
    if (t >= reachT + 0.45) {
      const below = AXIS_Y + 50 + (i % 2) * 44;
      out.push({ id: 'ev' + i, text: ev.year + ': ' + ev.label, x0: ex - 160, y0: AXIS_Y - 80, x1: ex + 160, y1: below + 20 });
    }
  });
  return out;
};

window.READY = true;
`;

  return pageTemplate({ title: 'historical-timeline', bodyScript });
}
