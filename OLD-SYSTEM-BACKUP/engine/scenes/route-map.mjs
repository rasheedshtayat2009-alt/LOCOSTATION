// engine/scenes/route-map.mjs
// An honest SCHEMATIC locator: plots real places by their approximate latitude/longitude on a
// plain regional crop, with no coastlines, state or national borders drawn (sidesteps any border
// accuracy question entirely) and an explicit "not to scale" label. This is deliberately NOT a
// precise terrain/basemap render (that needs real elevation/imagery tiles, out of scope for this
// demo) -- it only claims what it actually shows: the real relative position of named places.
//
// params:
//   duration    seconds (required)
//   title       heading, e.g. "TWO RAILROAD TOWNS, 1943"
//   bounds      { lonMin, lonMax, latMin, latMax } of the regional crop (required)
//   points      [{ label, sublabel, lat, lon, primary }] -- primary points get the copper mark,
//               reference-only points (for orientation) get a smaller gray dot
//   routeBetween [indexA, indexB] -- draw an animated line between these two points in `points`
import { pageTemplate, RUNTIME_HELPERS_SRC } from './_shared.mjs';

export function buildPage(params = {}) {
  const { duration = 8, title = '', bounds, points = [], routeBetween = null } = params;
  if (!bounds) throw new Error('route-map: params.bounds is required');

  const bodyScript = `
${RUNTIME_HELPERS_SRC}
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');
window.DUR = ${JSON.stringify(duration)};
const TITLE = ${JSON.stringify(title)};
const BOUNDS = ${JSON.stringify(bounds)};
const POINTS = ${JSON.stringify(points)};
const ROUTE = ${JSON.stringify(routeBetween)};

const MAP_L = 260, MAP_T = 220, MAP_R = W - 260, MAP_B = H - 160;

function project(lat, lon) {
  const x = MAP_L + (lon - BOUNDS.lonMin) / (BOUNDS.lonMax - BOUNDS.lonMin) * (MAP_R - MAP_L);
  const y = MAP_T + (BOUNDS.latMax - lat) / (BOUNDS.latMax - BOUNDS.latMin) * (MAP_B - MAP_T);
  return [x, y];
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
  ctx.fillText('APPROXIMATE LOCATIONS, PLOTTED BY LATITUDE/LONGITUDE — SCHEMATIC, NOT TO SCALE, NO BORDERS SHOWN', W / 2, 150);

  // map frame + a light reference grid (no coastline/borders -- see file header)
  ctx.save();
  ctx.strokeStyle = COLORS.industrialGray; ctx.lineWidth = 2;
  ctx.strokeRect(MAP_L, MAP_T, MAP_R - MAP_L, MAP_B - MAP_T);
  ctx.globalAlpha = 0.25;
  for (let i = 1; i < 6; i++) {
    const gx = MAP_L + (MAP_R - MAP_L) * (i / 6);
    ctx.beginPath(); ctx.moveTo(gx, MAP_T); ctx.lineTo(gx, MAP_B); ctx.stroke();
  }
  for (let i = 1; i < 4; i++) {
    const gy = MAP_T + (MAP_B - MAP_T) * (i / 4);
    ctx.beginPath(); ctx.moveTo(MAP_L, gy); ctx.lineTo(MAP_R, gy); ctx.stroke();
  }
  ctx.restore();

  const appear = easeOut(seg(t, 0, 0.8));

  // route line, drawn progressively
  if (ROUTE) {
    const a = POINTS[ROUTE[0]], b = POINTS[ROUTE[1]];
    if (a && b) {
      const [ax, ay] = project(a.lat, a.lon);
      const [bx, by] = project(b.lat, b.lon);
      const p = easeOut(seg(t, 1.0, Math.max(window.DUR * 0.6, 2.0)));
      ctx.save();
      ctx.strokeStyle = COLORS.warmCopper;
      ctx.lineWidth = 5;
      ctx.setLineDash([2, 10]); ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.moveTo(ax, ay);
      ctx.lineTo(lerp(ax, bx, p), lerp(ay, by, p));
      ctx.stroke();
      ctx.restore();
    }
  }

  POINTS.forEach((pt, i) => {
    const [x, y] = project(pt.lat, pt.lon);
    const delay = pt.primary ? 0 : 0.2 + i * 0.05;
    const p = easeOut(seg(t, delay, delay + 0.5));
    if (p <= 0) return;
    ctx.save();
    ctx.globalAlpha = p * appear;
    if (pt.primary) {
      ctx.fillStyle = COLORS.warmCopper;
      ctx.beginPath(); ctx.arc(x, y, 11, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = COLORS.steelBlack; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(x, y, 17, 0, Math.PI * 2); ctx.stroke();
    } else {
      ctx.fillStyle = COLORS.industrialGray;
      ctx.beginPath(); ctx.arc(x, y, 6, 0, Math.PI * 2); ctx.fill();
    }
    ctx.textAlign = 'left';
    ctx.fillStyle = COLORS.steelBlack;
    ctx.font = (pt.primary ? '600 26px ' : '500 20px ') + FONTS.body;
    ctx.fillText(pt.label, x + 20, y - (pt.primary ? 8 : 2));
    if (pt.sublabel) {
      ctx.font = '500 18px ' + FONTS.mono;
      ctx.fillStyle = COLORS.industrialGray;
      ctx.fillText(pt.sublabel, x + 20, y + 16);
    }
    ctx.restore();
  });

  drawGrain(ctx, t, 0.03);
};

window.TEXTS = function TEXTS(t) {
  const out = [{ id: 'title', text: TITLE, x0: 0, y0: 80, x1: W, y1: 160 }];
  POINTS.forEach((pt, i) => {
    const [x, y] = project(pt.lat, pt.lon);
    out.push({ id: 'pt' + i, text: pt.label, x0: x, y0: y - 30, x1: x + 260, y1: y + 20 });
  });
  return out;
};

window.READY = true;
`;

  return pageTemplate({ title: 'route-map', bodyScript });
}
