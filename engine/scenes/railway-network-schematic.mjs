// engine/scenes/railway-network-schematic.mjs
// A clean TOPOLOGICAL schematic of a rail network -- subway-map style abstraction (45-degree
// "elbow" line routing between nodes, not real geography), explicitly distinct from route-map.mjs
// (which plots real latitude/longitude on a bounded regional crop). Lines draw themselves in
// progressively; each station's node appears, then its label fades in a beat later.
//
// params:
//   duration   seconds (required)
//   title      headline, e.g. "THE TRUNK LINE AND ITS BRANCHES"
//   stations   [{ label, x, y }] normalized 0-1 position within the diagram area (required)
//   lines      [{ from, to }] indices into `stations` (required)
import { pageTemplate, RUNTIME_HELPERS_SRC } from './_shared.mjs';

export function buildPage(params = {}) {
  const { duration = 8, title = '', stations = [], lines = [] } = params;
  if (!Array.isArray(stations) || stations.length < 2) {
    throw new Error('railway-network-schematic: params.stations needs at least 2 entries');
  }

  const bodyScript = `
${RUNTIME_HELPERS_SRC}
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');
window.DUR = ${JSON.stringify(duration)};
const TITLE = ${JSON.stringify(title)};
const STATIONS = ${JSON.stringify(stations)};
const LINES = ${JSON.stringify(lines)};

const DIAG_L = 300, DIAG_T = 230, DIAG_R = W - 300, DIAG_B = H - 150;

function project(s) {
  return [DIAG_L + s.x * (DIAG_R - DIAG_L), DIAG_T + s.y * (DIAG_B - DIAG_T)];
}

// Subway-map "elbow" routing: travel diagonally (45deg) for as long as both axes still have
// distance to cover, then finish with a single straight run on whichever axis remains -- the
// standard transit-diagram convention, never a literal straight geographic line.
function elbowPoints(ax, ay, bx, by) {
  const dx = bx - ax, dy = by - ay;
  const diag = Math.min(Math.abs(dx), Math.abs(dy));
  const ex = ax + Math.sign(dx) * diag;
  const ey = ay + Math.sign(dy) * diag;
  if (Math.abs(dx) < 0.01 || Math.abs(dy) < 0.01) return [[ax, ay], [bx, by]];
  return [[ax, ay], [ex, ey], [bx, by]];
}

function pathLength(pts) {
  let len = 0;
  for (let i = 1; i < pts.length; i++) len += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
  return len;
}

// draws only the first (p * total length) of a polyline -- how each rail line "draws itself in"
function drawPartial(pts, p) {
  if (p <= 0) return;
  const total = pathLength(pts);
  let remaining = total * clamp(p, 0, 1);
  ctx.beginPath();
  ctx.moveTo(pts[0][0], pts[0][1]);
  for (let i = 1; i < pts.length; i++) {
    const segLen = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
    if (remaining >= segLen) {
      ctx.lineTo(pts[i][0], pts[i][1]);
      remaining -= segLen;
    } else {
      const f = segLen > 0 ? remaining / segLen : 0;
      ctx.lineTo(lerp(pts[i - 1][0], pts[i][0], f), lerp(pts[i - 1][1], pts[i][1], f));
      remaining = 0;
      break;
    }
  }
  ctx.stroke();
}

// timing: lines draw in with a light stagger, overlapping rather than one after another (a real
// network's branches are being laid out, not a single slow trace)
const LINE_T0 = 0.5, LINE_SPAN = Math.max(window.DUR * 0.55, 2.2);
function lineTiming(i) {
  const delay = LINE_T0 + (LINES.length > 1 ? i * (LINE_SPAN * 0.35 / LINES.length) : 0);
  const dur = LINE_SPAN * 0.65;
  return [delay, delay + dur];
}
// a station's node appears once the earliest line touching it has started drawing (or, for an
// unconnected station, by its own index order)
function stationDelay(i) {
  let best = 0.25 + i * 0.06;
  LINES.forEach((ln, li) => {
    if (ln.from === i || ln.to === i) {
      const [t0] = lineTiming(li);
      best = Math.min(best === undefined ? t0 : best, t0);
    }
  });
  return Math.max(0.15, best - 0.1);
}

window.render = function render(t) {
  ctx.fillStyle = COLORS.historicalIvory;
  ctx.fillRect(0, 0, W, H);

  ctx.textAlign = 'center';
  ctx.fillStyle = COLORS.steelBlack;
  ctx.font = '600 44px ' + FONTS.title;
  ctx.fillText(TITLE, W / 2, 110);
  ctx.fillStyle = COLORS.industrialGray;
  ctx.font = '500 20px ' + FONTS.mono;
  ctx.fillText('SCHEMATIC DIAGRAM — TOPOLOGICAL ONLY, NOT TO SCALE, NOT A GEOGRAPHIC MAP', W / 2, 150);

  ctx.save();
  ctx.strokeStyle = COLORS.industrialGray;
  ctx.lineWidth = 2;
  ctx.globalAlpha = 0.3;
  ctx.strokeRect(DIAG_L, DIAG_T, DIAG_R - DIAG_L, DIAG_B - DIAG_T);
  ctx.restore();

  // rail lines, drawn progressively as elbow-routed polylines
  LINES.forEach((ln, i) => {
    const a = STATIONS[ln.from], b = STATIONS[ln.to];
    if (!a || !b) return;
    const [ax, ay] = project(a);
    const [bx, by] = project(b);
    const pts = elbowPoints(ax, ay, bx, by);
    const [t0, t1] = lineTiming(i);
    const p = easeOut(seg(t, t0, t1));
    if (p <= 0) return;
    ctx.save();
    ctx.strokeStyle = COLORS.warmCopper;
    ctx.lineWidth = 7;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    drawPartial(pts, p);
    ctx.restore();
  });

  // station nodes + labels
  STATIONS.forEach((s, i) => {
    const [x, y] = project(s);
    const nodeDelay = stationDelay(i);
    const np = easeOut(seg(t, nodeDelay, nodeDelay + 0.35));
    if (np <= 0) return;
    ctx.save();
    ctx.globalAlpha = np;
    ctx.fillStyle = COLORS.historicalIvory;
    ctx.beginPath(); ctx.arc(x, y, 13, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = COLORS.steelBlack;
    ctx.lineWidth = 5;
    ctx.beginPath(); ctx.arc(x, y, 13, 0, Math.PI * 2); ctx.stroke();
    ctx.fillStyle = COLORS.rustAccent;
    ctx.beginPath(); ctx.arc(x, y, 5, 0, Math.PI * 2); ctx.fill();
    ctx.restore();

    const labelDelay = nodeDelay + 0.3;
    const lp = easeOut(seg(t, labelDelay, labelDelay + 0.4));
    if (lp <= 0) return;
    ctx.save();
    ctx.globalAlpha = lp;
    ctx.textAlign = s.x > 0.5 ? 'right' : 'left';
    ctx.fillStyle = COLORS.steelBlack;
    ctx.font = '600 24px ' + FONTS.body;
    const dx = s.x > 0.5 ? -22 : 22;
    ctx.fillText(s.label, x + dx, y - 18 + (1 - lp) * 8);
    ctx.restore();
  });

  drawGrain(ctx, t, 0.03);
};

window.TEXTS = function TEXTS(t) {
  const out = [{ id: 'title', text: TITLE, x0: 0, y0: 80, x1: W, y1: 160 }];
  STATIONS.forEach((s, i) => {
    const [x, y] = project(s);
    out.push({ id: 'station' + i, text: s.label, x0: x - 20, y0: y - 40, x1: x + 220, y1: y });
  });
  return out;
};

window.READY = true;
`;

  return pageTemplate({ title: 'railway-network-schematic', bodyScript });
}
