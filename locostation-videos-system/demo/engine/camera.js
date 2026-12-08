// Rasheed History · camera
// One camera per scene, in the scene's own "set" coordinates (a 1920×1080 world unless the scene says otherwise).
// The camera looks at (x, y) with zoom z and roll r; every layer is drawn through apply(cam, depth) so marks, labels and
// pictures always share the same world → screen mapping (no hand-typed screen coordinates for things that move).
// Moves are keyframes with monotone cubic interpolation (no overshoot, no stepping), plus an optional slow drift so a hold never freezes dead.
import { X, W, H, T, clamp, lerp, ess } from './core.js';

function monotone(ts, vs) { // Fritsch–Carlson tangents
  const n = ts.length, d = [], m = new Array(n).fill(0);
  for (let i = 0; i < n - 1; i++) d.push((vs[i + 1] - vs[i]) / Math.max(1e-6, ts[i + 1] - ts[i]));
  for (let i = 1; i < n - 1; i++) m[i] = d[i - 1] * d[i] <= 0 ? 0 : (d[i - 1] + d[i]) / 2;
  if (n > 1) { m[0] = 0; m[n - 1] = 0; }   // ease in and out of the first and last key
  for (let i = 0; i < n - 1; i++) { if (d[i] === 0) { m[i] = m[i + 1] = 0; continue; } const a = m[i] / d[i], b = m[i + 1] / d[i], s = a * a + b * b; if (s > 9) { const t = 3 / Math.sqrt(s); m[i] = t * a * d[i]; m[i + 1] = t * b * d[i]; } }
  return t => { if (t <= ts[0]) return vs[0]; if (t >= ts[n - 1]) return vs[n - 1]; let i = 0; while (t > ts[i + 1]) i++;
    const h = ts[i + 1] - ts[i], u = (t - ts[i]) / h, u2 = u * u, u3 = u2 * u;
    return (2 * u3 - 3 * u2 + 1) * vs[i] + (u3 - 2 * u2 + u) * h * m[i] + (-2 * u3 + 3 * u2) * vs[i + 1] + (u3 - u2) * h * m[i + 1]; };
}

export class Camera {
  // keys: [{t, x, y, z, r}] — t local to the scene; zoom interpolates in log space (a push reads as constant speed)
  constructor(keys, o = {}) {
    keys = keys.slice().sort((a, b) => a.t - b.t); const ts = keys.map(k => k.t);
    this.fx = monotone(ts, keys.map(k => k.x)); this.fy = monotone(ts, keys.map(k => k.y));
    this.fz = monotone(ts, keys.map(k => Math.log(k.z ?? 1))); this.fr = monotone(ts, keys.map(k => k.r ?? 0));
    this.drift = o.drift ?? T.motion.drift; this.seed = o.seed ?? 1;
  }
  at(t) { const d = this.drift; return { x: this.fx(t) + Math.sin(t * .23 + this.seed) * 1920 * d * .25, y: this.fy(t) + Math.cos(t * .19 + this.seed * 2) * 1080 * d * .2, z: Math.exp(this.fz(t)) * (1 + d * .5 * Math.sin(t * .11 + this.seed)), r: this.fr(t) }; }
}

// set the context transform for a layer at `depth` (1 = the reference plane; < 1 farther, > 1 nearer).
// Farther layers move and scale less — 2.5D parallax with one camera.
export function apply(c, depth = 1, ctx = X) {
  const z = 1 + (c.z - 1) * depth, ox = (c.x - W / 2) * depth, oy = (c.y - H / 2) * depth;
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.translate(W / 2, H / 2); if (c.r) ctx.rotate(c.r); ctx.scale(z, z); ctx.translate(-W / 2 - ox, -H / 2 - oy);
}
export function w2s(c, p, depth = 1) { const z = 1 + (c.z - 1) * depth, ox = (c.x - W / 2) * depth, oy = (c.y - H / 2) * depth; let x = (p[0] - W / 2 - ox) * z, y = (p[1] - H / 2 - oy) * z;
  if (c.r) { const cs = Math.cos(c.r), sn = Math.sin(c.r); [x, y] = [x * cs - y * sn, x * sn + y * cs]; } return [x + W / 2, y + H / 2]; }
export const reset = (ctx = X) => ctx.setTransform(1, 0, 0, 1, 0, 0);

// Named moves → keys. spec: {move, from, to, focus:[x,y], to_focus:[x,y], z0, z1, ease_in, hold}
// Every move starts and ends on a key so scenes can be cut anywhere; dur = scene length.
export function preset(spec = {}, dur = 5) {
  const f = spec.focus || [W / 2, H / 2], f2 = spec.to_focus || f, a = spec.start ?? 0, b = spec.end ?? dur;
  switch (spec.move || 'drift') {
    case 'push': return new Camera([{ t: a, x: f[0], y: f[1], z: spec.z0 ?? 1 }, { t: b, x: f2[0], y: f2[1], z: spec.z1 ?? 1.08 }], spec);
    case 'pull': return new Camera([{ t: a, x: f[0], y: f[1], z: spec.z0 ?? 1.12 }, { t: b, x: f2[0], y: f2[1], z: spec.z1 ?? 1 }], spec);
    case 'pan': case 'track': return new Camera([{ t: a, x: f[0], y: f[1], z: spec.z0 ?? 1.05 }, { t: b, x: f2[0], y: f2[1], z: spec.z1 ?? spec.z0 ?? 1.05 }], spec);
    case 'keys': return new Camera(spec.keys, spec);
    case 'hold': return new Camera([{ t: 0, x: f[0], y: f[1], z: spec.z0 ?? 1 }], { ...spec, drift: 0 });
    default: return new Camera([{ t: 0, x: f[0], y: f[1], z: spec.z0 ?? 1 }, { t: dur, x: f[0], y: f[1], z: (spec.z0 ?? 1) * 1.02 }], spec);
  }
}
