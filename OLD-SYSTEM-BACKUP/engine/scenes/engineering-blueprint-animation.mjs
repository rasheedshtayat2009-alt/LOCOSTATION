// engine/scenes/engineering-blueprint-animation.mjs
// A "blueprint" aesthetic: a dark blue-gray ground close to Industrial Gray, white/copper
// line-drawing, where a simple locomotive side-profile silhouette draws itself stroke-by-stroke
// (progressive path reveal along the polyline's own length, not an instant draw or a fade-in),
// then annotation leader-lines and labels animate in one at a time.
//
// This is generated line art, not a real measured engineering drawing of any specific locomotive
// -- same honest-disclaimer discipline as engineering-cutaway.mjs: an on-screen label makes that
// explicit throughout.
//
// params:
//   duration       seconds (required)
//   title          headline, e.g. "LOCOMOTIVE PROFILE — BLUEPRINT VIEW"
//   viewLabel      smaller label under the title, e.g. "SIDE PROFILE, SCHEMATIC"
//   outlinePoints  [[x,y], ...] normalized 0-1 coords of a simple locomotive side-profile
//                  silhouette (required, >=2 points), drawn as an open polyline in that order
//   annotations    [{x, y, label}] normalized 0-1 coords + label text (optional)
import { pageTemplate, RUNTIME_HELPERS_SRC } from './_shared.mjs';

export function buildPage(params = {}) {
  const {
    duration = 10,
    title = 'LOCOMOTIVE PROFILE — BLUEPRINT VIEW',
    viewLabel = 'SIDE PROFILE',
    outlinePoints = [],
    annotations = [],
  } = params;
  if (outlinePoints.length < 2) throw new Error('engineering-blueprint-animation: params.outlinePoints needs at least 2 points');

  const bodyScript = `
${RUNTIME_HELPERS_SRC}
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');
window.DUR = ${JSON.stringify(duration)};
const TITLE = ${JSON.stringify(title)};
const VIEW_LABEL = ${JSON.stringify(viewLabel)};
const POINTS_N = ${JSON.stringify(outlinePoints)};
const ANNOTATIONS = ${JSON.stringify(annotations)};

// drawing area for the blueprint outline (normalized 0-1 maps into this box)
const BOX_L = 220, BOX_T = 300, BOX_R = W - 220, BOX_B = H - 220;
function toCanvas(nx, ny) { return [lerp(BOX_L, BOX_R, nx), lerp(BOX_T, BOX_B, ny)]; }

const PTS = POINTS_N.map(([nx, ny]) => toCanvas(nx, ny));

// cumulative arc length along the polyline, used to draw a progressive stroke reveal
const segLens = [];
let totalLen = 0;
for (let i = 1; i < PTS.length; i++) {
  const dx = PTS[i][0] - PTS[i - 1][0], dy = PTS[i][1] - PTS[i - 1][1];
  const l = Math.hypot(dx, dy);
  segLens.push(l);
  totalLen += l;
}

function pointAtLength(len) {
  let remaining = clamp(len, 0, totalLen);
  for (let i = 0; i < segLens.length; i++) {
    if (remaining <= segLens[i] || i === segLens.length - 1) {
      const f = segLens[i] > 0 ? remaining / segLens[i] : 0;
      return [lerp(PTS[i][0], PTS[i + 1][0], clamp(f, 0, 1)), lerp(PTS[i][1], PTS[i + 1][1], clamp(f, 0, 1))];
    }
    remaining -= segLens[i];
  }
  return PTS[PTS.length - 1];
}

const DRAW_T0 = 0.5, DRAW_D = Math.max(2.5, window.DUR * 0.4);
const ANNO_T0 = DRAW_T0 + DRAW_D + 0.3, ANNO_GAP = 0.55, ANNO_D = 0.5;

window.render = function render(t) {
  // dark blue-gray blueprint ground, composed only from the existing palette tokens (never an
  // invented off-palette hex): Steel Black as the base, with a thin Industrial Gray wash over it
  // to lift it just enough to read as "blueprint ground" rather than night-black.
  ctx.fillStyle = COLORS.steelBlack;
  ctx.fillRect(0, 0, W, H);
  ctx.save();
  ctx.globalAlpha = 0.5;
  ctx.fillStyle = COLORS.industrialGray;
  ctx.fillRect(0, 0, W, H);
  ctx.restore();

  // faint blueprint grid (procedural, restrained)
  ctx.save();
  ctx.strokeStyle = COLORS.historicalIvory;
  ctx.globalAlpha = 0.06;
  ctx.lineWidth = 1;
  for (let x = 0; x <= W; x += 60) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
  for (let y = 0; y <= H; y += 60) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
  ctx.restore();

  ctx.textAlign = 'center';
  ctx.fillStyle = COLORS.historicalIvory;
  ctx.font = '600 44px ' + FONTS.title;
  ctx.fillText(TITLE, W / 2, 110);
  ctx.fillStyle = COLORS.warmCopper;
  ctx.font = '500 22px ' + FONTS.mono;
  ctx.fillText(VIEW_LABEL + ' — SCHEMATIC, ILLUSTRATIVE ONLY, NOT A MEASURED ENGINEERING DRAWING', W / 2, 150);

  // ground line under the profile
  ctx.save();
  ctx.strokeStyle = COLORS.historicalIvory;
  ctx.globalAlpha = 0.25;
  ctx.lineWidth = 2;
  ctx.beginPath(); ctx.moveTo(BOX_L - 40, BOX_B); ctx.lineTo(BOX_R + 40, BOX_B); ctx.stroke();
  ctx.restore();

  // progressive stroke-by-stroke outline reveal
  const drawP = easeOut(seg(t, DRAW_T0, DRAW_T0 + DRAW_D));
  const revealLen = totalLen * drawP;
  if (revealLen > 0) {
    ctx.save();
    ctx.strokeStyle = COLORS.historicalIvory;
    ctx.lineWidth = 4;
    ctx.lineJoin = 'round';
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(PTS[0][0], PTS[0][1]);
    let acc = 0;
    for (let i = 1; i < PTS.length; i++) {
      const segLen = segLens[i - 1];
      if (acc + segLen <= revealLen) {
        ctx.lineTo(PTS[i][0], PTS[i][1]);
        acc += segLen;
      } else {
        const [px, py] = pointAtLength(revealLen);
        ctx.lineTo(px, py);
        break;
      }
    }
    ctx.stroke();
    ctx.restore();

    // a small copper "pen tip" marker at the current drawing point, while actively drawing
    if (drawP < 1) {
      const [hx, hy] = pointAtLength(revealLen);
      ctx.save();
      ctx.fillStyle = COLORS.warmCopper;
      ctx.beginPath(); ctx.arc(hx, hy, 7, 0, Math.PI * 2); ctx.fill();
      ctx.restore();
    }
  }

  // annotations: leader line + label, one at a time, after the outline has finished drawing
  ANNOTATIONS.forEach((a, i) => {
    const t0 = ANNO_T0 + i * ANNO_GAP;
    const p = easeOut(seg(t, t0, t0 + ANNO_D));
    if (p <= 0) return;
    const [ax, ay] = toCanvas(a.x, a.y);
    const labelX = ax + (ax < W / 2 ? -220 : 220);
    const labelY = ay - 60;
    const lx = lerp(ax, labelX, p), ly = lerp(ay, labelY, p);
    ctx.save();
    ctx.globalAlpha = p;
    ctx.strokeStyle = COLORS.warmCopper;
    ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(lx, ly); ctx.stroke();
    ctx.fillStyle = COLORS.warmCopper;
    ctx.beginPath(); ctx.arc(ax, ay, 5, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = COLORS.historicalIvory;
    ctx.font = '500 22px ' + FONTS.body;
    ctx.textAlign = ax < W / 2 ? 'right' : 'left';
    ctx.fillText(a.label, lx + (ax < W / 2 ? -10 : 10), ly);
    ctx.restore();
  });
  ctx.textAlign = 'left';

  drawGrain(ctx, t, 0.03);
};

window.TEXTS = function TEXTS(t) {
  const out = [
    { id: 'title', text: TITLE, x0: 0, y0: 80, x1: W, y1: 160 },
  ];
  ANNOTATIONS.forEach((a, i) => {
    const t0 = ANNO_T0 + i * ANNO_GAP;
    if (t >= t0 + ANNO_D) {
      const [ax, ay] = toCanvas(a.x, a.y);
      out.push({ id: 'anno' + i, text: a.label, x0: ax - 240, y0: ay - 90, x1: ax + 240, y1: ay - 20 });
    }
  });
  return out;
};

window.READY = true;
`;

  return pageTemplate({ title: 'engineering-blueprint-animation', bodyScript });
}
