// LOCOSTATION · engine core
// Deterministic Canvas-2D primitives shared by every scene: tokens, easing, seeded noise, text with QC registration,
// graded image drawing with an upscale/aspect guard, lift shadows, grain, a cinematic ground and vignette.
// Adapted from the Rasheed History Videos System engine (same primitives: text/QC registry, image guards, camera-
// agnostic drawing). Dropped: the lamp-lit desk metaphor, the felt-marker evidence ring and its red-only-for-evidence
// rule, the "historical paper" grade for photographs — none of those belong to a railway documentary. Kept and
// re-themed: the QC-registering text/image primitives, the lift-shadow/grain materials, the leader+label annotation
// (recoloured copper, for pointing at a part or a place, not marking evidence), the provenance chip (recut as a
// newsreel-style place/date card). Nothing in this file knows about a story.

export let T = null;                    // design tokens (engine/tokens.json)
export let W = 1920, H = 1080;
export let X = null;                    // current 2D context (transitions swap it for an offscreen buffer)
export let MAIN = null;
export const IMG = {}, META = {}, DATA = {};
export let FR = 0, TIME = 0;
export let OPTS = {};
export const setOpts = o => { OPTS = o || {}; };
export const setFrame = (t, fps) => { TIME = t; FR = Math.floor(t * fps); };
export const setCtx = c => { X = c; };

// ── maths & easing ──
export const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
export const seg = (t, a, b) => b === a ? (t >= b ? 1 : 0) : clamp((t - a) / (b - a));
export const lerp = (a, b, k) => a + (b - a) * k;
export const ei = k => k * k * k, eo = k => 1 - Math.pow(1 - k, 3);
export const eio = k => k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
export const ess = k => k * k * (3 - 2 * k);
export const eoq = k => 1 - Math.pow(1 - k, 5);
export function rnd(s) { return function () { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
export const hash = (n) => { let h = (n | 0) * 374761393; h = (h ^ (h >>> 13)) * 1274126177; return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };

// ── QC registry: every text, image and panel drawn while recording is logged with its screen box ──
let REC = null;
export const qcBegin = () => { REC = { texts: [], images: [], panels: [] }; };
export const qcEnd = () => { const r = REC; REC = null; return r; };
export const qcOn = () => !!REC;
let QC_MUTE = 0; export const qcMute = (f) => { QC_MUTE++; try { f(); } finally { QC_MUTE--; } };
function screenBox(x0, y0, x1, y1) {
  const m = X.getTransform(); const p = [[x0, y0], [x1, y0], [x0, y1], [x1, y1]].map(([x, y]) => [m.a * x + m.c * y + m.e, m.b * x + m.d * y + m.f]);
  const xs = p.map(q => q[0]), ys = p.map(q => q[1]); return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
}
const scaleOf = () => { const m = X.getTransform(); return Math.sqrt(Math.abs(m.a * m.d - m.b * m.c)); };
// edgeA(): 1 inside the title-safe frame, fading to 0 at the safe edge (40 px ramp) — a moving camera never cuts a label.
export function edgeA(x0, y0, x1, y1, ramp = 40) { const b = screenBox(x0, y0, x1, y1), s = T.layout.margin * .5;
  const d = Math.min(b[0] - s, b[1] - s, W - s - b[2], H - s - b[3]); return Math.max(0, Math.min(1, d / ramp)); }
const quad = (x0, y0, x1, y1) => { const m = X.getTransform(); return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]].map(([x, y]) => [m.a * x + m.c * y + m.e, m.b * x + m.d * y + m.f]); };
export function qcPanel(id, x, y, w, h, o = {}) { if (!REC || QC_MUTE) return; const b = screenBox(x, y, x + w, y + h); REC.panels.push({ id, box: b, layer: o.layer || 'panel', allowText: !!o.allowText }); }

// ── colour helpers ──
export function hexRgb(h) { h = h.replace('#', ''); return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)); }
export function rgba(h, a) { const [r, g, b] = hexRgb(h); return `rgba(${r},${g},${b},${a})`; }
export function lum(h) { const c = hexRgb(h).map(v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }); return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]; }
export const contrast = (a, b) => { const la = lum(a), lb = lum(b); return (Math.max(la, lb) + .05) / (Math.min(la, lb) + .05); };

// ── text ──
const FAM = () => ({ display: T.type.display, label: T.type.label, mono: T.type.mono });
export function font(o = {}) { const f = FAM()[o.f || 'label'] || o.f; return `${o.it ? 'italic ' : ''}${o.w || 500} ${o.s || 24}px "${f}"`; }
export function tw(s, o = {}) { X.save(); X.font = font(o); X.letterSpacing = (o.ls || 0) + 'px'; const w = X.measureText(s).width; X.restore(); return w; }
export function txt(s, x, y, o = {}) {
  X.save(); X.font = font(o); X.fillStyle = o.c || T.color.text; X.globalAlpha *= (o.a ?? 1); X.textAlign = o.al || 'left'; X.textBaseline = 'alphabetic'; X.letterSpacing = (o.ls || 0) + 'px';
  if (o.shadow) { X.shadowColor = 'rgba(0,0,0,0.7)'; X.shadowBlur = o.shadow; }
  if (o.edge) { const w0 = X.measureText(s).width, sz = o.s || 24, x0 = o.al === 'right' ? x - w0 : o.al === 'center' ? x - w0 / 2 : x; X.globalAlpha *= edgeA(x0, y - sz * .82, x0 + w0, y + sz * .24); }
  if (X.globalAlpha > 0.003) X.fillText(s, x, y);
  const w = X.measureText(s).width; const ga = X.globalAlpha; X.restore();
  if (REC && !QC_MUTE && o.id && ga > 0.5) {
    const sz = o.s || 24, x0 = o.al === 'right' ? x - w : o.al === 'center' ? x - w / 2 : x;
    const b = screenBox(x0, y - sz * .82, x0 + w, y + sz * .24);
    REC.texts.push({ id: o.id, text: s, x0: b[0], y0: b[1], x1: b[2], y1: b[3], q: quad(x0, y - sz * .82, x0 + w, y + sz * .24), px: sz * scaleOf(), c: o.c || T.color.text, bg: o.bg || null, pass: !!o.pass, maxW: o.maxW ? o.maxW * scaleOf() : null, w: w * scaleOf() });
  }
  return w;
}
export function wrap(s, maxW, o) { const out = []; let line = ''; for (const tk of s.split(/(?<= )/)) { if (tw(line + tk, o) > maxW && line) { out.push(line.trimEnd()); line = tk.trimStart(); } else line += tk; } if (line) out.push(line.trimEnd()); return out; }
export function para(s, x, y, maxW, lh, o) { const L = wrap(s, maxW, o); L.forEach((l, i) => txt(l, x, y + i * lh, { ...o, id: o.id ? o.id + ':' + i : null })); return L.length; }

// ── lines & shapes ──
export function line(x0, y0, x1, y1, c, w = 1, dash) { X.save(); X.strokeStyle = c || T.color.hair; X.lineWidth = w; X.lineCap = 'round'; if (dash) X.setLineDash(dash); X.beginPath(); X.moveTo(x0, y0); X.lineTo(x1, y1); X.stroke(); X.restore(); }
export function rect(x, y, w, h, c, lw = 1, dash) { X.save(); X.strokeStyle = c || T.color.hair; X.lineWidth = lw; if (dash) X.setLineDash(dash); X.strokeRect(x + .5, y + .5, w - 1, h - 1); X.restore(); }
export function fill(x, y, w, h, c) { X.fillStyle = c; X.fillRect(x, y, w, h); }
export function poly(pts, k = 1) {
  if (pts.length < 2) return; let L = 0; const d = []; for (let i = 1; i < pts.length; i++) { const l = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); d.push(l); L += l; }
  let rem = L * clamp(k); X.beginPath(); X.moveTo(pts[0][0], pts[0][1]);
  for (let i = 1; i < pts.length && rem > 0; i++) { const f = Math.min(1, rem / d[i - 1]); X.lineTo(lerp(pts[i - 1][0], pts[i][0], f), lerp(pts[i - 1][1], pts[i][1], f)); rem -= d[i - 1]; }
  return L;
}
// leader + label: a drafted line from a point to an elbow, then a caption — for pointing at a part, a place or a
// measurement. Copper by default (the one signal colour); rust is reserved for a single decisive emphasis per shot.
export function leader(px, py, ex, ey, k, label, o = {}) {
  if (k <= 0) return; X.save(); X.strokeStyle = o.c || T.color.copper; X.lineWidth = o.lw || 2; X.globalAlpha *= o.a ?? 1;
  const kk = eo(clamp(k / .6)); poly([[px, py], [ex, ey], [ex + (o.side || 1) * 26, ey]], kk); X.stroke(); X.restore();
  const ka = seg(k, .5, .8); if (ka <= 0 || !label) return;
  const side = o.side || 1, s = o.s || 24, tx = ex + side * 36;
  const w = tw(label, { s, w: 600, f: 'label' }); const bx = side > 0 ? tx - 10 : tx - w - 10;
  if (o.plate !== false) { X.save(); X.globalAlpha *= ka * (o.a ?? 1) * .82; fill(bx - 6, ey - s * .92, w + 22, s * 1.42, rgba(T.color.steel2, .88)); X.restore(); }
  txt(label, tx, ey + s * .25, { s, w: 600, f: 'label', al: side > 0 ? 'left' : 'right', a: ka * (o.a ?? 1), id: o.id, c: o.lc || T.color.copper_text });
  if (o.sub) txt(o.sub, tx, ey + s * 1.3, { s: 15, f: 'mono', c: T.color.text2, al: side > 0 ? 'left' : 'right', a: ka * (o.a ?? 1), id: o.id ? o.id + '.s' : null, shadow: 6 });
}
// place/date card: a small newsreel-style caption, not an evidence tag — used sparingly, once per scene at most.
export function placeCard(place, date, x, y, o = {}) {
  X.save(); X.globalAlpha *= o.a ?? 1;
  const label = date ? `${place} · ${date}` : place;
  const w = tw(label.toUpperCase(), { s: 17, f: 'mono', w: 500, ls: 1.1 });
  X.save(); X.globalAlpha *= .8; fill(x - 2, y - 17, w + 24, 26, rgba(T.color.steel2, .9)); X.save(); X.strokeStyle = rgba(T.color.copper, .5); X.lineWidth = 1; X.strokeRect(x - 1.5, y - 16.5, w + 23, 25); X.restore(); X.restore();
  txt(label.toUpperCase(), x + 10, y, { s: 17, f: 'mono', w: 500, ls: 1.1, c: T.color.copper_text, id: o.id });
  X.restore();
}

// ── images ──
export function img(id, sx, sy, sw, sh, dx, dy, dw, dh, o = {}) {
  const im = IMG[id]; if (!im) { fill(dx, dy, dw, dh, '#1a1a1a'); return; }
  X.save(); X.globalAlpha *= o.a ?? 1; if (o.filter) X.filter = o.filter;
  X.drawImage(im, sx, sy, sw, sh, dx, dy, dw, dh); X.restore();
  if (REC && !QC_MUTE && (o.a ?? 1) * X.globalAlpha > 0.2) {
    const m = META[id] || {}; const s = scaleOf(); const per = m.src_per_px || 1;
    REC.images.push({ id, box: screenBox(dx, dy, dx + dw, dy + dh), aspectErr: Math.abs((sw / sh) / (dw / dh) - 1), upscale: (dw * s) / (sw * per), max: m.max_scale || 1.6, kind: m.kind, status: m.status });
  }
}
export function cover(id, x, y, w, h, o = {}) {
  const im = IMG[id]; if (!im) return (px, py) => [x, y];
  const iw = im.width, ih = im.height, z = o.z || 1; let sw = iw, sh = iw * h / w; if (sh > ih) { sh = ih; sw = ih * w / h; } sw /= z; sh /= z;
  const sx = clamp((iw - sw) * (o.fx ?? .5), 0, iw - sw), sy = clamp((ih - sh) * (o.fy ?? .5), 0, ih - sh);
  img(id, sx, sy, sw, sh, x, y, w, h, o); const k = w / sw;
  return (px, py) => [x + (px - sx) * k, y + (py - sy) * k];
}
export function contain(id, x, y, w, h, o = {}) {
  const im = IMG[id]; if (!im) return { x, y, w, h, map: () => [x, y] };
  const k = Math.min(w / im.width, h / im.height), dw = im.width * k, dh = im.height * k, dx = x + (w - dw) * (o.ax ?? .5), dy = y + (h - dh) * (o.ay ?? .5);
  img(id, 0, 0, im.width, im.height, dx, dy, dw, dh, o); return { x: dx, y: dy, w: dw, h: dh, k, map: (px, py) => [dx + px * k, dy + py * k] };
}

// ── materials: grain, lift shadow, cinematic ground, vignette, light filmic grade ──
let GRAIN = [];
export function buildMaterials() {
  GRAIN = []; for (let g = 0; g < T.grain.tiles; g++) { const c = document.createElement('canvas'); c.width = c.height = 256; const gx = c.getContext('2d'); const d = gx.createImageData(256, 256); const r = rnd(g * 131 + 17);
    for (let i = 0; i < d.data.length; i += 4) { const v = 128 + (r() + r() + r() - 1.5) * 100; d.data[i] = d.data[i + 1] = d.data[i + 2] = v; d.data[i + 3] = 255; } gx.putImageData(d, 0, 0); GRAIN.push(c); }
}
export function grain(x, y, w, h, amt) { if (!GRAIN.length || amt <= 0) return; X.save(); X.beginPath(); X.rect(x, y, w, h); X.clip(); X.globalCompositeOperation = 'overlay'; X.globalAlpha *= amt;
  const g = GRAIN[FR % GRAIN.length], ox = (FR * 37) % 256, oy = (FR * 91) % 256; for (let gy = y - oy; gy < y + h; gy += 256) for (let gx = x - ox; gx < x + w; gx += 256) X.drawImage(g, gx, gy); X.restore(); }
// a light filmic contrast curve — the only "grade" the engine applies. It never tints colour footage or photographs
// toward sepia/paper, and never desaturates them; it only lifts blacks a touch and rolls off the highlights.
export function filmic(x, y, w, h, o = {}) {
  const gr = T.grade; X.save(); X.beginPath(); X.rect(x, y, w, h); X.clip();
  if (gr.lift > 0) { X.globalCompositeOperation = 'lighter'; X.globalAlpha = gr.lift * (o.a ?? 1); fill(x, y, w, h, '#0a0a0a'); }
  if (gr.warmth > 0) { X.globalCompositeOperation = 'overlay'; X.globalAlpha = gr.warmth * .4 * (o.a ?? 1); fill(x, y, w, h, 'rgba(200,150,90,1)'); }
  X.restore();
}
export function liftShadow(x, y, w, h, elev = .12, a = 1) {
  const [lx, ly] = T.light.key_dir; const off = 5 + elev * 48, blur = 8 + elev * 56;
  X.save(); X.globalAlpha *= a; X.shadowColor = T.light.shadow_rgba; X.shadowBlur = blur; X.shadowOffsetX = -lx * off; X.shadowOffsetY = -ly * off; X.fillStyle = '#000'; X.fillRect(x, y, w, h); X.restore();
  X.save(); X.globalAlpha *= a * .45; X.shadowColor = 'rgba(0,0,0,0.5)'; X.shadowBlur = 3; X.shadowOffsetX = -lx * 1.5; X.shadowOffsetY = -ly * 1.5; X.fillStyle = '#000'; X.fillRect(x, y, w, h); X.restore();
}
// the cinematic ground every scene starts from: steel black, a very faint cool pool, fine grain. No desk, no lamp.
export function ground(cx = W * .5, cy = H * .46, r = 1400, a = .6) {
  X.save(); X.setTransform(1, 0, 0, 1, 0, 0); fill(0, 0, W, H, T.color.steel); X.restore(); X.save(); X.globalAlpha *= a;
  const g = X.createRadialGradient(cx, cy, 0, cx, cy, r); g.addColorStop(0, T.light.pool); g.addColorStop(1, 'rgba(0,0,0,0)'); X.fillStyle = g; X.fillRect(cx - r, cy - r, r * 2, r * 2); X.restore();
}
export function vignette(a = T.light.vignette) { const g = X.createRadialGradient(W / 2, H * .48, H * .35, W / 2, H / 2, W * .72); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, `rgba(0,0,0,${a})`); X.save(); X.fillStyle = g; X.fillRect(0, 0, W, H); X.restore(); }
export function flash(k, x = 0, y = 0, w = W, h = H) { if (k <= 0) return; X.save(); X.globalAlpha = Math.min(T.motion.flash_cap, k); fill(x, y, w, h, '#fff'); X.restore(); }
export function highlight(x, y, w, h, k, c) { if (k <= 0) return; X.save(); X.globalCompositeOperation = 'multiply'; X.fillStyle = c || rgba(T.color.copper, .55);
  const ww = w * eo(clamp(k)); X.beginPath(); X.moveTo(x, y + 2); X.lineTo(x + ww, y); X.lineTo(x + ww, y + h - 1); X.lineTo(x, y + h); X.closePath(); X.fill(); X.restore(); }
// a photograph or frame, graded lightly, with a thin frame line only when asked — full bleed is the default.
export function plate(id, x, y, w, h, o = {}) {
  X.save(); X.globalAlpha *= o.a ?? 1;
  if (o.shadow) liftShadow(x, y, w, h, o.elev ?? .07, .85);
  const mp = cover(id, x, y, w, h, { fx: o.fx, fy: o.fy, z: o.z });
  filmic(x, y, w, h, o); grain(x, y, w, h, o.grain ?? T.grain.photo);
  if (o.border) rect(x, y, w, h, o.borderC || rgba(T.color.copper, .25), 1);
  X.restore(); qcPanel(o.qid || id, x, y, w, h, { layer: 'image' });
  return mp;
}
// a printed/drawn object (document, engineering drawing) presented as a plate in frame, not lying on a desk: a soft
// shadow to lift it off the ground, its own scan or drawing, fine grain. Returns the mapping source px → local.
export function printObj(id, x, y, w, o = {}) {
  const im = IMG[id]; if (!im) return null; const sx = o.sx || 0, sy = o.sy || 0, sw = o.sw || im.width, sh = o.sh || im.height; const h = w * sh / sw;
  X.save(); X.globalAlpha *= o.a ?? 1; X.translate(x, y); if (o.rot) X.rotate(o.rot);
  if (o.shadow !== false) liftShadow(0, 0, w, h, o.elev ?? .06, 1);
  img(id, sx, sy, sw, sh, 0, 0, w, h, {}); filmic(0, 0, w, h, o); grain(0, 0, w, h, T.grain.photo * .8);
  if (o.border !== false) rect(0, 0, w, h, rgba(T.color.ivory, .12), 1);
  X.restore(); qcPanel(o.qid || id, x, y, w, h, { layer: 'print', allowText: true });
  const k = w / sw; return { w, h, k, map: (px, py) => [(px - sx) * k, (py - sy) * k] };
}

// ── assets ──
function load(src) { return new Promise(r => { const i = new Image(); i.onload = () => r(i); i.onerror = () => { console.warn('missing', src); r(null); }; i.src = src; }); }
export async function boot(canvas) {
  MAIN = canvas.getContext('2d'); X = MAIN; W = canvas.width; H = canvas.height;
  T = await (await fetch('engine/tokens.json')).json();
  const man = await (await fetch('assets/manifest.json')).json();
  const L = [];
  for (const [k, m] of Object.entries(man)) { META[k] = m; L.push(load(m.file).then(i => IMG[k] = i)); }
  const fams = [`500 20px "${T.type.display}"`, `700 20px "${T.type.display}"`, `400 20px "${T.type.label}"`, `600 20px "${T.type.label}"`, `400 20px "${T.type.mono}"`, `500 20px "${T.type.mono}"`];
  for (const f of fams) L.push(document.fonts.load(f));
  await Promise.all(L); buildMaterials();
}
export async function loadJSON(k, url) { DATA[k] = await (await fetch(url)).json(); return DATA[k]; }
