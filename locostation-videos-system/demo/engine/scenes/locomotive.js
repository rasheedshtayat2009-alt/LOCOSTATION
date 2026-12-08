// LOCOSTATION · locomotive introduction & technical specification (scene family 6)
// A real photograph or footage frame of the locomotive, its name set beside it, a small set of true specifications
// read out as mono figures, and — where the narration gives a wheel arrangement — an accurate Whyte-notation wheel
// diagram (the right count of leading, driving and trailing wheels; never a generic wheel-and-piston animation
// standing in for a different class).
// p: { photo: id, fx?, fy?, name, role?, wheel?: '4-8-4', specs?: [{label, value}], place?, date? }
import { X, W, H, T, clamp, seg, eo, lerp, rgba, line, placeCard, plate, tw } from '../core.js';
import { apply as camApply, reset, preset } from '../camera.js';
import { namePlate, specRow } from './common.js';

// draws a Whyte-notation wheel arrangement (e.g. "4-8-4"): leading / driving / trailing wheel counts, driving wheels
// larger and linked by a rod line, all on one running-gear baseline — a true schematic, not decoration.
function wheelDiagram(cx, cy, scale, notation, k) {
  const groups = notation.split('-').map(Number); if (groups.length < 2) return;
  const counts = groups, nGroups = counts.length;
  // every interior group is a driving-wheel set (middle group for 0-8-0; two sets for an articulated 4-8-8-4);
  // the first and last groups are the leading and trailing trucks, whether or not they carry wheels (a 0 is drawn as a gap).
  const isDrv = gi => nGroups >= 3 ? (gi > 0 && gi < nGroups - 1) : gi === nGroups - 1;
  const rSmall = 13 * scale, rBig = 23 * scale, gap = 10 * scale;
  const widths = counts.map((n, i) => { const r = isDrv(i) ? rBig : rSmall; return n > 0 ? n * (r * 2 + gap) - gap : r; });
  const groupGap = 34 * scale, total = widths.reduce((a, b) => a + b, 0) + groupGap * (nGroups - 1);
  let x = cx - total / 2;
  const base = cy + rBig * .3;
  X.save(); X.globalAlpha *= k;
  line(cx - total / 2 - 6 * scale, base, cx + total / 2 + 6 * scale, base, rgba(T.color.ivory, .5), 2 * scale);
  counts.forEach((n, gi) => {
    const isDriving = isDrv(gi);
    const r = isDriving ? rBig : rSmall;
    const centers = [];
    for (let i = 0; i < n; i++) { const wx = x + r + i * (r * 2 + gap); centers.push(wx); X.save(); X.translate(wx, base - r + (isDriving ? 0 : rBig - rSmall));
      X.beginPath(); X.arc(0, 0, r, 0, Math.PI * 2); X.strokeStyle = isDriving ? T.color.copper_text : rgba(T.color.ivory, .7); X.lineWidth = 2.2 * scale; X.stroke();
      X.beginPath(); X.moveTo(-r * .55, 0); X.lineTo(r * .55, 0); X.moveTo(0, -r * .55); X.lineTo(0, r * .55); X.strokeStyle = isDriving ? rgba(T.color.copper_text, .6) : rgba(T.color.ivory, .4); X.lineWidth = 1.3 * scale; X.stroke();
      X.restore(); }
    if (isDriving && centers.length > 1) { X.save(); X.strokeStyle = rgba(T.color.rust_text, .8); X.lineWidth = 2.4 * scale; X.beginPath();
      centers.forEach((wx, i) => i === 0 ? X.moveTo(wx, base - r * .72) : X.lineTo(wx, base - r * .72)); X.stroke(); X.restore(); }
    x += widths[gi] + groupGap;
  });
  X.restore();
}

export default {
  camera(sc) { return preset(sc.cam || { move: 'push', focus: [W * (sc.p.fx ?? .42), H * (sc.p.fy ?? .5)], z0: 1.0, z1: 1.08 }, sc.dur); },
  draw(u, sc, cam) {
    const p = sc.p;
    X.save(); X.setTransform(1, 0, 0, 1, 0, 0); camApply(cam, 1); plate(p.photo, 0, 0, W, H, { fx: p.fx, fy: p.fy }); reset(); X.restore();
    // a dark gradient floor so the name and specs stay legible over the photograph
    X.save(); const g = X.createLinearGradient(0, H * .62, 0, H); g.addColorStop(0, 'rgba(10,14,17,0)'); g.addColorStop(1, 'rgba(10,14,17,.86)'); X.fillStyle = g; X.fillRect(0, H * .6, W, H * .4); X.restore();
    if (p.place && u > .2) placeCard(p.place, p.date, 56, 56, { a: eo(seg(u, .2, .5)) });
    namePlate(p.name, p.role, u, { at: .35, id: sc.id + '.name' });
    // columns are spaced by the actual width of each value (mono, 30px) plus a fixed gutter, so a long value
    // (e.g. "DIESEL-ELECTRIC") never runs into the next column — never a fixed pitch that only fits short figures.
    const specs = p.specs || [];
    const sy = H - T.layout.margin - 40 - 70; let sx = T.layout.margin;
    specs.forEach((s, i) => { specRow(s.label, s.value, sx, sy, u, { at: .7 + i * .12, id: sc.id + '.s' + i }); sx += Math.max(230, tw(s.value, { f: 'mono', s: 30, w: 500 }) + 56); });
    if (p.wheel) {
      const k = eo(seg(u, .55, 1.0)); wheelDiagram(W - 300, H - 150, 1, p.wheel, k);
      X.save(); X.globalAlpha *= eo(seg(u, .7, 1.0));
      X.font = `500 15px "${T.type.mono}"`; X.fillStyle = T.color.text2; X.textAlign = 'center'; X.letterSpacing = '1.6px';
      X.fillText(`WHEEL ARRANGEMENT · ${p.wheel}`, W - 300, H - 85); X.restore();
    }
  },
};
