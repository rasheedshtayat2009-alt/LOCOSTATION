// LOCOSTATION · railway route map (scene family 8)
// A real map — US state boundaries from the Census Bureau's public-domain cartographic boundary data — drawn as a
// clean industrial chart (not an attempt at full relief/terrain realism, which is out of scope for this milestone;
// see the limitations note in milestone1/). Real city coordinates; the route between them is drawn as a straight
// schematic connector and labelled as one, never presented as the actual right-of-way or track geometry. The camera
// moves to the city a narration cue would name; here (a silent demo) it simply travels the route once.
// p: { route: [{name, lon, lat}], highlightTo?: index (0..n, progress target), place?, date? }
import { X, W, H, T, clamp, seg, eo, lerp, rgba, txt, tw, fill, placeCard } from '../core.js';
import { apply as camApply, reset, preset } from '../camera.js';

// a flat equirectangular projection with a cosine correction at the map's own centre latitude — a readable schematic
// chart, not a precision navigational projection. Honest about that: a small note is drawn in the corner.
const BOUNDS = { lon0: -125, lon1: -66, lat0: 24, lat1: 50 };
const centerLat = (BOUNDS.lat0 + BOUNDS.lat1) / 2 * Math.PI / 180, cosC = Math.cos(centerLat);
function project(lon, lat, box) {
  const x = (lon - BOUNDS.lon0) * cosC, x1 = (BOUNDS.lon1 - BOUNDS.lon0) * cosC;
  const y = (BOUNDS.lat1 - lat), y1 = (BOUNDS.lat1 - BOUNDS.lat0);
  return [box.x + (x / x1) * box.w, box.y + (y / y1) * box.h];
}

let GEO = null, GEO_P = null;
function geoReady() { if (!GEO_P) GEO_P = fetch('assets/geo/us-states.json').then(r => r.json()).then(j => GEO = j); return GEO_P; }

function drawStates(box, a) {
  if (!GEO) return; X.save(); X.globalAlpha *= a;
  for (const f of GEO.features) {
    const polys = f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates;
    for (const poly of polys) for (const ring of poly) {
      X.beginPath(); ring.forEach(([lon, lat], i) => { const [x, y] = project(lon, lat, box); i ? X.lineTo(x, y) : X.moveTo(x, y); }); X.closePath();
      X.fillStyle = T.color.industrial; X.fill();
      X.strokeStyle = rgba(T.color.ivory, .3); X.lineWidth = 1.1; X.stroke();
    }
  }
  X.restore();
}

export default {
  async load(sc) { await geoReady(); },
  camera(sc) {
    const r = sc.p.route; if (!r || r.length < 2) return preset({ move: 'hold' }, sc.dur);
    const box = { x: W * .08, y: H * .1, w: W * .84, h: H * .8 };
    const a = project(r[0].lon, r[0].lat, box), b = project(r[r.length - 1].lon, r[r.length - 1].lat, box);
    const mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
    return preset(sc.cam || { move: 'push', focus: mid, z0: 1.0, z1: 1.1 }, sc.dur);
  },
  draw(u, sc, cam) {
    const p = sc.p, box = { x: W * .08, y: H * .1, w: W * .84, h: H * .8 };
    X.save(); X.setTransform(1, 0, 0, 1, 0, 0); camApply(cam, 1);
    drawStates(box, eo(seg(u, 0, .6)));
    const r = p.route || [];
    if (r.length > 1) {
      const pts = r.map(c => project(c.lon, c.lat, box));
      const prog = clamp(p.highlightTo != null ? p.highlightTo : seg(u, .3, sc.dur - .4));
      const kAll = eo(prog) * (r.length - 1);
      X.save(); X.strokeStyle = T.color.copper; X.lineWidth = 3.4; X.lineCap = 'round'; X.beginPath();
      pts.forEach(([x, y], i) => { if (i === 0) { X.moveTo(x, y); return; } const seg_k = clamp(kAll - (i - 1)); if (seg_k <= 0) return;
        const [px, py] = pts[i - 1]; X.lineTo(lerp(px, x, seg_k), lerp(py, y, seg_k)); }); X.stroke(); X.restore();
      r.forEach((c, i) => {
        const reach = i <= Math.floor(kAll) + .001; if (!reach) return;
        const [x, y] = pts[i], k = eo(seg(u, .25 + i * .08, .25 + i * .08 + .35));
        X.save(); X.globalAlpha *= k; X.beginPath(); X.arc(x, y, 6, 0, Math.PI * 2); X.fillStyle = T.color.copper; X.fill();
        X.beginPath(); X.arc(x, y, 10, 0, Math.PI * 2); X.strokeStyle = rgba(T.color.copper, .55); X.lineWidth = 1.6; X.stroke();
        // alternate the label above/below the marker so a tight cluster of stops doesn't overlap
        const above = c.labelAbove ?? (i % 2 === 1);
        const ly = above ? y - 16 : y + 24;
        X.save(); X.globalAlpha *= .85; const w0 = tw(c.name.toUpperCase(), { f: 'mono', s: 17, w: 600, ls: 1 });
        fill(x + 14, ly - 15, w0 + 10, 21, rgba(T.color.steel2, .8)); X.restore();
        txt(c.name.toUpperCase(), x + 18, ly, { f: 'mono', s: 17, w: 600, ls: 1, c: T.color.ivory });
        X.restore();
      });
    }
    reset(); X.restore();
    if (p.place && u > .2) placeCard(p.place, p.date, 56, 56, { a: eo(seg(u, .2, .5)) });
    // honesty notes, corner-fixed (not camera-applied): projection + schematic-route disclosure
    X.save(); X.globalAlpha = .82; X.font = `500 14px "${T.type.mono}"`; X.fillStyle = T.color.text2; X.letterSpacing = '0.6px';
    X.textAlign = 'right'; X.fillText('ROUTE SCHEMATIC · NOT TRACK GEOMETRY', W - T.layout.margin, H - T.layout.margin - 44);
    X.fillText('U.S. CENSUS BUREAU STATE BOUNDARIES', W - T.layout.margin, H - T.layout.margin - 22);
    X.restore();
  },
};
